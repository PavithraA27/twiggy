# Architecture

    Browser (index.html) -> genie.py -> /mcp (server.py) -> core.py -> SQLite
    MCP clients ------------------------^

- `core.py`: data loading, users and tokens, search, cart, orders and all safety rules.
- `server.py`: FastAPI routes and the 8 MCP tools (Streamable HTTP, bearer token per user).
- `genie.py`: the chat agent. It calls an LLM, runs the tools through `/mcp` and streams events to the page.
- `evals.py`: runs sample intents and reports success, violations, tool calls, latency and tokens.

## Safety, enforced in code
- Dishes that break the user's diet or allergens are hidden and cannot be added.
- `place_order` needs an unexpired, single-use confirmation id for the unchanged cart.
- Orders above Rs 2000 need a second confirmation.
- Restaurant descriptions are never sent to the model.

## Limits
- The user's location is approximated by the centre of their city.
- Chat history is held in memory. On free hosting, accounts and orders are lost on restart.
- The free LLM tier has rate limits, so chat replies can fail.

## AI assistance
The code was written with the help of an AI assistant (Claude).
