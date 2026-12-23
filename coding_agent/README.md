# MCP Coding Agent

A small AI-powered coding agent built using Google ADK,
Ollama Cloud, and three Model Context Protocol (MCP) servers.

The agent can create, read, edit, test, debug and publish
small software projects using a dedicated workspace.

---

## Architecture

The agent uses three MCP servers:

| Server | Transport | Purpose | Approval |
|---|---|---|---|
| Filesystem MCP | Local, stdio | Read, write and edit project files | No |
| Safe Shell MCP | Local, stdio | Run Python, pytest, pip and Git commands | Yes |
| GitHub MCP | Remote, HTTP | Repositories, branches, issues and PRs | Reads: No / Writes: Yes |

### AI Model

- Provider: Ollama Cloud
- Model: gemma4:31b
- API Base: https://ollama.com

### Technology Stack

- Python
- Google ADK
- LiteLLM
- Ollama Cloud
- Model Context Protocol
- FastAPI
- Uvicorn
- Pytest
- GitHub MCP

---

## Project Structure

```text
coding_agent/
│
├── __init__.py
├── agent.py
├── .env
├── .env.example
│
├── servers/
│   └── shell_server.py
│
├── workspace/
│
├── list_tools.py
├── requirements.txt
└── README.md