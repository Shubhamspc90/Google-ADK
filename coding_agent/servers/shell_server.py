import argparse
import atexit
import logging
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time

from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

from mcp.server import MCPServer


# ============================================================
# 1. CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
)

logger = logging.getLogger("safe-shell")

MAX_OUTPUT_CHARS = 8000

DEFAULT_TIMEOUT_SECONDS = 60
MAX_TIMEOUT_SECONDS = 300

SERVER_PORT = 8001

SERVER_URL = f"http://127.0.0.1:{SERVER_PORT}"

LOG_FILE = Path(tempfile.gettempdir()) / "coding-agent-server.log"

ALLOWED_PROGRAMS = {
    "python",
    "pytest",
    "pip",
    "git",
}

BLOCKED_GIT_COMMANDS = {
    "push",
    "remote",
    "reset",
    "clean",
    "rebase",
    "filter-branch",
    "submodule",
}

BLOCKED_PIP_COMMANDS = {
    "uninstall",
    "download",
}

BLOCKED_SHELL_TOKENS = {
    ";",
    "&&",
    "||",
    "|",
    ">",
    "<",
    ">>",
    "<<",
}


# ============================================================
# 2. MCP SERVER
# ============================================================

mcp = MCPServer(
    "safe-shell",
    instructions=(
        "A restricted local command execution server. "
        "Commands are limited to approved programs and "
        "require human confirmation through the host agent."
    ),
)


# ============================================================
# 3. WORKSPACE
# ============================================================

ROOT = None

_server = None


def configure_workspace(path: str):
    global ROOT

    ROOT = Path(path).resolve()

    ROOT.mkdir(
        parents=True,
        exist_ok=True,
    )


def ensure_workspace():
    if ROOT is None:
        raise RuntimeError("Workspace has not been configured.")

    return ROOT


def truncate_output(value: str) -> str:

    if len(value) <= MAX_OUTPUT_CHARS:
        return value

    return (
        value[:MAX_OUTPUT_CHARS]
        + "\n\n[Output truncated]"
    )


# ============================================================
# 4. COMMAND VALIDATION
# ============================================================

def validate_command(command: str):

    if not command or not command.strip():
        raise ValueError("Command cannot be empty.")

    try:
        parts = shlex.split(
            command,
            posix=(os.name != "nt"),
        )
    except ValueError as exc:
        raise ValueError(
            f"Invalid command syntax: {exc}"
        ) from exc

    if not parts:
        raise ValueError("No executable provided.")

    if len(parts) > 100:
        raise ValueError("Too many command arguments.")

    # Reject shell operators and control characters.
    for token in parts:

        if token in BLOCKED_SHELL_TOKENS:
            raise ValueError(
                f"Shell operator is not allowed: {token}"
            )

        if any(ord(char) < 32 for char in token):
            raise ValueError(
                "Control characters are not allowed."
            )

    executable = Path(parts[0]).name.lower()

    if executable.endswith(".exe"):
        executable = executable[:-4]

    if executable.endswith(".cmd"):
        executable = executable[:-4]

    if executable not in ALLOWED_PROGRAMS:
        raise ValueError(
            f"Program is not allowed: {executable}"
        )

    arguments = parts[1:]

    if not arguments:
        raise ValueError(
            "A command argument is required."
        )

    # --------------------------------------------------------
    # Git restrictions
    # --------------------------------------------------------

    if executable == "git":

        first_argument = arguments[0].lower()

        if first_argument in BLOCKED_GIT_COMMANDS:
            raise ValueError(
                f"Git command is blocked: {first_argument}"
            )

        if first_argument.startswith("-"):
            raise ValueError(
                "Git global options are not allowed."
            )

        for argument in arguments:

            if argument in {
                "-C",
                "--git-dir",
                "--work-tree",
                "-c",
                "--config-env",
            }:
                raise ValueError(
                    f"Git option is not allowed: {argument}"
                )

    # --------------------------------------------------------
    # pip restrictions
    # --------------------------------------------------------

    if executable == "pip":

        if arguments[0].lower() in BLOCKED_PIP_COMMANDS:
            raise ValueError(
                f"pip operation is blocked: {arguments[0]}"
            )

    # --------------------------------------------------------
    # Python restrictions
    # --------------------------------------------------------

    if executable == "python":

        if arguments[0] in {
            "-m",
            "-c",
            "-",
        }:
            if arguments[0] == "-":
                raise ValueError(
                    "Reading Python code from stdin is not allowed."
                )

    return executable, arguments


# ============================================================
# 5. EXECUTE COMMAND
# ============================================================

@mcp.tool()
def run_command(
    command: str,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> str:
    """
    Execute an approved command inside the workspace.

    Supported programs:
    python, pytest, pip and git.

    All commands require human approval.
    """

    workspace = ensure_workspace()

    if not isinstance(timeout, int):
        raise ValueError("Timeout must be an integer.")

    if not 1 <= timeout <= MAX_TIMEOUT_SECONDS:
        raise ValueError(
            f"Timeout must be between 1 and {MAX_TIMEOUT_SECONDS} seconds."
        )

    executable, arguments = validate_command(command)

    # Use the current Python interpreter.
    if executable == "python":
        executable_path = sys.executable

    elif executable == "pytest":
        executable_path = sys.executable
        arguments = ["-m", "pytest", *arguments]

    elif executable == "pip":
        executable_path = sys.executable
        arguments = ["-m", "pip", *arguments]

    else:
        executable_path = executable

    try:

        result = subprocess.run(
            [executable_path, *arguments],
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            check=False,
        )

        stdout = result.stdout or ""
        stderr = result.stderr or ""

        output = (
            f"Exit code: {result.returncode}\n\n"
            f"STDOUT:\n{stdout}\n\n"
            f"STDERR:\n{stderr}"
        )

        return truncate_output(output)

    except subprocess.TimeoutExpired:
        return (
            f"Command timed out after {timeout} seconds."
        )

    except FileNotFoundError:
        return (
            f"Executable not found: {executable_path}"
        )

    except OSError as exc:
        logger.exception("Command execution failed.")

        return (
            f"Command execution error: {exc}"
        )


# ============================================================
# 6. WORKSPACE INFORMATION
# ============================================================

@mcp.tool()
def workspace_info() -> str:
    """Return the configured workspace information."""

    workspace = ensure_workspace()

    return (
        f"Workspace: {workspace}\n"
        f"Exists: {workspace.exists()}\n"
        f"Is directory: {workspace.is_dir()}"
    )


# ============================================================
# 7. DEVELOPMENT SERVER
# ============================================================

def server_running():

    if _server is None:
        return False

    return _server.poll() is None


def wait_for_server(timeout: int = 20):

    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:

        if not server_running():
            return False

        try:

            request = Request(
                SERVER_URL,
                method="GET",
            )

            with urlopen(
                request,
                timeout=1,
            ):
                return True

        except HTTPError:
            # HTTP errors still prove that the server is responding.
            return True

        except (URLError, OSError):
            time.sleep(0.25)

    return False


@mcp.tool()
def start_server(
    module: str,
) -> str:
    """
    Start a Uvicorn development server.

    Example:
    module='app:app'

    Human approval is required.
    """

    global _server

    workspace = ensure_workspace()

    if server_running():
        return (
            f"Server is already running at {SERVER_URL}"
        )

    # Validate the Python module reference.
    if not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_]*",
        module,
    ):
        raise ValueError(
            "Invalid module reference. Example: app:app"
        )

    module_name = module.split(":")[0]

    module_path = workspace.joinpath(
        *module_name.split(".")
    )

    if not (
        module_path.with_suffix(".py").is_file()
        or module_path.is_dir()
        and (module_path / "__init__.py").is_file()
    ):
        raise FileNotFoundError(
            f"Application module not found in workspace: {module}"
        )

    log_handle = open(
        LOG_FILE,
        "w",
        encoding="utf-8",
    )

    try:

        _server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                module,
                "--host",
                "127.0.0.1",
                "--port",
                str(SERVER_PORT),
            ],
            cwd=workspace,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            shell=False,
            creationflags=(
                subprocess.CREATE_NEW_PROCESS_GROUP
                if os.name == "nt"
                else 0
            ),
        )

    finally:
        log_handle.close()

    if wait_for_server():

        return (
            f"Server started successfully.\n"
            f"URL: {SERVER_URL}\n"
            f"PID: {_server.pid}"
        )

    logs = read_server_logs()

    stop_server_process()

    return (
        "Server failed to become ready.\n\n"
        f"Logs:\n{logs}"
    )


# ============================================================
# 8. SERVER LOGS
# ============================================================

def read_server_logs():

    if not LOG_FILE.exists():
        return "No server logs available."

    try:

        content = LOG_FILE.read_text(
            encoding="utf-8",
            errors="replace",
        )

        return truncate_output(content)

    except OSError as exc:
        return f"Unable to read logs: {exc}"


@mcp.tool()
def server_logs() -> str:
    """Read development server logs."""

    return read_server_logs()


# ============================================================
# 9. CHECK LOCAL URL
# ============================================================

@mcp.tool()
def check_url(
    path: str = "/",
) -> str:
    """
    Send a GET request to the local development server.

    Example:
    path='/'
    """

    if not path.startswith("/") or path.startswith("//"):
        raise ValueError(
            "Only local absolute paths are allowed."
        )

    parsed = urlsplit(path)

    if parsed.scheme or parsed.netloc:
        raise ValueError(
            "External URLs are not allowed."
        )

    if "\\" in path:
        raise ValueError(
            "Backslashes are not allowed in URL paths."
        )

    if any(ord(char) < 32 for char in path):
        raise ValueError(
            "Control characters are not allowed."
        )

    if not server_running():
        return "Development server is not running."

    try:

        request = Request(
            f"{SERVER_URL}{path}",
            method="GET",
        )

        with urlopen(
            request,
            timeout=10,
        ) as response:

            body = response.read(
                MAX_OUTPUT_CHARS
            ).decode(
                "utf-8",
                errors="replace",
            )

            return (
                f"HTTP Status: {response.status}\n\n"
                f"Response:\n{body}"
            )

    except HTTPError as exc:

        body = exc.read(
            MAX_OUTPUT_CHARS
        ).decode(
            "utf-8",
            errors="replace",
        )

        return (
            f"HTTP Status: {exc.code}\n\n"
            f"Response:\n{body}"
        )

    except URLError as exc:
        return f"Request failed: {exc}"

    except OSError as exc:
        return f"Request error: {exc}"


# ============================================================
# 10. STOP SERVER
# ============================================================

def stop_server_process():

    global _server

    if _server is None:
        return "No development server is running."

    if _server.poll() is not None:
        _server = None
        return "Development server has already stopped."

    try:

        if os.name == "nt":

            subprocess.run(
                [
                    "taskkill",
                    "/PID",
                    str(_server.pid),
                    "/T",
                    "/F",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                shell=False,
            )

        else:

            _server.terminate()

            try:
                _server.wait(timeout=5)

            except subprocess.TimeoutExpired:
                _server.kill()

        _server.wait(timeout=5)

        return "Development server stopped."

    except (
        subprocess.TimeoutExpired,
        OSError,
    ) as exc:

        return (
            f"Unable to stop server cleanly: {exc}"
        )

    finally:
        _server = None


@mcp.tool()
def stop_server() -> str:
    """Stop the running development server."""

    return stop_server_process()


# ============================================================
# 11. CLEANUP
# ============================================================

def cleanup():

    if _server is not None:
        stop_server_process()


atexit.register(cleanup)


# ============================================================
# 12. ENTRY POINT
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--root",
        required=True,
        help="Workspace directory",
    )

    args = parser.parse_args()

    configure_workspace(args.root)

    logger.info(
        "Starting safe-shell MCP server. Workspace: %s",
        ROOT,
    )

    mcp.run()