import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)

from mcp import StdioServerParameters


# ============================================================
# 1. ENVIRONMENT CONFIGURATION
# ============================================================

AGENT_DIR = Path(__file__).resolve().parent

load_dotenv(AGENT_DIR / ".env")

WORKSPACE = Path(
    os.getenv("WORKSPACE_DIR", str(AGENT_DIR / "workspace"))
).resolve()

WORKSPACE.mkdir(parents=True, exist_ok=True)

OLLAMA_API_KEY = os.getenv("OLLAMA_API_KEY")
OLLAMA_API_BASE = os.getenv(
    "OLLAMA_API_BASE",
    "https://ollama.com",
).rstrip("/")

GITHUB_PAT = os.getenv("GITHUB_PAT")

MODEL_NAME = "gemma4:31b"
# MODEL_NAME = "qwen3:8b"

NPX = "npx.cmd" if os.name == "nt" else "npx"

SHELL_SERVER = AGENT_DIR / "servers" / "shell_server.py"


# ============================================================
# 2. VALIDATE CONFIGURATION
# ============================================================

if not OLLAMA_API_KEY:
    raise ValueError(
        "OLLAMA_API_KEY is missing. Configure it in coding_agent/.env"
    )

if not SHELL_SERVER.is_file():
    raise FileNotFoundError(
        f"Shell MCP server not found: {SHELL_SERVER}"
    )

# Make Cloud configuration available to LiteLLM.
os.environ["OLLAMA_API_KEY"] = OLLAMA_API_KEY
os.environ["OLLAMA_API_BASE"] = OLLAMA_API_BASE


# ============================================================
# 3. SHELL APPROVAL POLICY
# ============================================================

def shell_needs_confirmation(**kwargs):
    """
    Require human approval for every shell operation.

    This avoids unsafe prefix-based command auto-approval.
    Read-only operations can be selectively exempted later
    after implementing proper argument validation.
    """
    return True


# ============================================================
# 4. FILESYSTEM MCP SERVER
# ============================================================

filesystem_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=NPX,
            args=[
                "-y",
                "@modelcontextprotocol/server-filesystem",
                str(WORKSPACE),
            ],
        ),
        timeout=60,
    ),
    tool_filter=[
        "list_directory",
        "directory_tree",
        "read_text_file",
        "read_multiple_files",
        "search_files",
        "get_file_info",
        "create_directory",
        "write_file",
        "edit_file",
    ],
)


# ============================================================
# 5. SHELL MCP SERVER
# ============================================================

shell_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[
                str(SHELL_SERVER),
                "--root",
                str(WORKSPACE),
            ],
        ),
        timeout=90,
    ),
    tool_filter=[
        "run_command",
        "workspace_info",
        "start_server",
        "stop_server",
        "server_logs",
        "check_url",
    ],
    require_confirmation=shell_needs_confirmation,
)


# ============================================================
# 6. GITHUB MCP SERVER
# ============================================================

tools = [
    filesystem_tools,
    shell_tools,
]

if GITHUB_PAT and GITHUB_PAT.strip():

    github_url = "https://api.githubcopilot.com/mcp/"

    github_headers = {
        "Authorization": f"Bearer {GITHUB_PAT.strip()}",
    }

    # --------------------------------------------------------
    # GitHub READ tools
    # --------------------------------------------------------

    github_read_tools = McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=github_url,
            headers=github_headers,
            timeout=30,
        ),
        tool_filter=[
            "get_me",
            "get_file_contents",
            "list_branches",
            "list_issues",
            "issue_read",
            "list_pull_requests",
        ],
        tool_name_prefix="github_read",
    )

    # --------------------------------------------------------
    # GitHub WRITE tools
    # --------------------------------------------------------

    github_write_tools = McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=github_url,
            headers=github_headers,
            timeout=30,
        ),
        tool_filter=[
            "create_repository",
            "create_branch",
            "push_files",
            "create_pull_request",
            "add_issue_comment",
        ],
        require_confirmation=True,
        tool_name_prefix="github_write",
    )

    tools.extend([
        github_read_tools,
        github_write_tools,
    ])

else:
    print(
        "Warning: GITHUB_PAT not configured. "
        "GitHub MCP tools are disabled.",
        file=sys.stderr,
    )


# ============================================================
# 7. AGENT INSTRUCTIONS
# ============================================================

INSTRUCTION = f"""
You are a careful and reliable AI coding agent.

Your purpose is to build, test, debug and improve small
software projects.

WORKSPACE
---------
Your workspace directory is:

{WORKSPACE}

All project files must remain inside this workspace.

Never intentionally access files outside the workspace.

TOOLS
-----

1. FILESYSTEM TOOLS

Use filesystem tools for:
- Listing directories.
- Reading files.
- Creating files.
- Editing existing files.
- Searching project files.
- Inspecting file information.

Prefer edit_file for small changes to existing files.

Never use shell commands to read or list files.

Never access environment files such as:
- .env
- .env.local
- Files containing API keys or credentials.

Never expose secrets in tool output or final responses.

2. SHELL TOOLS

Use run_command for:
- Running Python programs.
- Running pytest.
- Installing approved project dependencies.
- Running local Git commands.
- Checking application behavior.

Use workspace_info to inspect the workspace.

Use start_server to start a development server.

Use check_url to test the running application.

Use server_logs to inspect application errors.

Use stop_server when the user requests stopping the server.

Never use run_command to start Uvicorn directly.

Never attempt shell-based GitHub publishing.
Use GitHub MCP tools for remote operations.

All shell operations require human approval.

3. GITHUB TOOLS

Use GitHub READ tools for:
- Repository information.
- Reading files.
- Listing branches.
- Reading issues.
- Reading pull requests.

Use GitHub WRITE tools for:
- Creating repositories.
- Creating branches.
- Publishing files.
- Creating pull requests.
- Adding issue comments.

Never publish code without human approval.

WORKFLOW
--------

1. Inspect the existing workspace before making changes.

2. Understand the current project structure and requirements.

3. Explain the implementation plan when the task is substantial.

4. Work in small, logical steps.

5. Preserve existing functionality.

6. After each logical change, run relevant tests.

7. If tests fail:
   - Read the error.
   - Identify the root cause.
   - Fix the issue.
   - Run the relevant tests again.

8. Stop after three failed attempts on the same problem.
   Explain the remaining issue instead of making random changes.

9. For FastAPI applications:
   - Prefer pytest and TestClient for initial testing.
   - Start the actual application using start_server.
   - Verify it using check_url.
   - Inspect failures using server_logs.

10. Never claim that tests passed unless their actual output
    confirms success.

11. Never execute destructive commands without approval.

12. Do not delete or overwrite unrelated project files.

13. At the end, summarize:
    - Files created.
    - Files modified.
    - Important implementation details.
    - Tests executed.
    - Actual test results.
    - Remaining issues.

DEVELOPMENT SERVER
------------------

The development server is available at:

http://127.0.0.1:8001

Leave it running unless the user asks you to stop it.
"""


# ============================================================
# 8. ROOT AGENT
# ============================================================

root_agent = Agent(
    name="coding_agent",
    model=LiteLlm(
        model=f"ollama_chat/{MODEL_NAME}",
    ),
    description=(
        "An AI coding agent that builds, tests and debugs "
        "projects using Filesystem, Shell and GitHub MCP servers."
    ),
    instruction=INSTRUCTION,
    tools=tools,
)