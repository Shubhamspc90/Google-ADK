import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import (
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from mcp import StdioServerParameters


load_dotenv()

github_token = os.getenv("GITHUB_TOKEN")
ollama_api_base = os.getenv("OLLAMA_API_BASE")
ollama_api_key = os.getenv("OLLAMA_API_KEY")
if not github_token:
    raise ValueError("Add GITHUB_TOKEN to your .env file.")

folder = Path(__file__).parent.joinpath("files").resolve()
folder.mkdir(exist_ok=True)


root_agent = Agent(
    name="github_publisher",
    model=LiteLlm(
        model="ollama_chat/gemma4:31b",
        api_base=ollama_api_base,
        api_key=ollama_api_key,
    ),  
        instruction=f"""
                 You have access to filesystem and GitHub MCP servers.
                 Use their tools to manage local files and handle GitHub workflows.
                 Local files are located in {folder}. Use absolute paths for filesystem operations.
            """,
    tools=[
        # Read files from the local machine.
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="npx",
                    args=[
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        str(folder),
                    ],
                )
            )
        ),

        # Github MCP Server
        McpToolset(
            connection_params=StreamableHTTPConnectionParams(
                url="https://api.githubcopilot.com/mcp/",
                headers={
                    "Authorization": f"Bearer {github_token}",
                }
            )
        )
        
    ]
)
