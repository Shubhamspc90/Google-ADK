# TecOrb Cafe Agent

A Google ADK agent that helps customers place and manage orders from the
TecOrb Cafe menu. It uses Ollama Cloud through LiteLLM.

## Requirements

- Python 3.10 or newer
- Google ADK
- LiteLLM
- An Ollama Cloud API key

Install the Python packages:

```powershell
python -m pip install google-adk litellm
```

Set the Ollama environment variables before starting the agent:

```powershell
$env:OLLAMA_API_KEY = "your-ollama-api-key"
$env:OLLAMA_API_BASE = "https://ollama.com"
```

The `.env_example` file lists these variables as a reference. Keep API keys
out of source control.

## Run

From the repository root, start an interactive session with:

```powershell
adk run TecOrb_Cafe_Agent
```

## Agent capabilities

- Greets customers by their saved name.
- Saves customer name and dietary preference.
- Adds menu items to the current order and reports the total in INR.
- Removes one occurrence of a requested item and reports the updated order
  and total. Repeated items can be removed with repeated requests.
- Reports today's special when needed.
- Avoids suggesting non-vegetarian items to customers marked vegetarian.

If a requested item is not on the menu, or is not in the current order, the
agent leaves the order unchanged and explains the issue.

## Menu

Prices are in INR. The menu is defined in `agent.py`; the agent's menu
description is generated from that definition.

| Item | Price | Type |
|---|---:|---|
| Paneer roll | Rs 120 | Vegetarian |
| Veg sandwich | Rs 90 | Vegetarian |
| Masala dosa | Rs 100 | Vegetarian |
| Chicken roll | Rs 150 | Non-vegetarian |
| Egg sandwich | Rs 100 | Non-vegetarian |
| Cold coffee | Rs 80 | Vegetarian |

Today's default special is masala dosa with free cold coffee.

## State and order behavior

- Customer name and dietary preference are stored in user-scoped state.
- The order is stored in session-scoped state, so a session represents one
  order.
- The default special is stored in app-scoped state and shared across users.
- Adding the same item more than once creates multiple order entries.
- Each removal request removes one matching entry; it does not clear all
  matching entries.
