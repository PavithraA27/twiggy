# Twiggy MCP
Food ordering backend and MCP server (Python, FastAPI, SQLite).

## Run
    pip install -r requirements.txt
    python test_core.py
    uvicorn server:app --port 8000

## Test token
    curl -X POST localhost:8000/api/eval/token -H "Content-Type: application/json" \
      -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'

Connect MCP Inspector to `http://localhost:8000/mcp` (Streamable HTTP) with header `Authorization: Bearer <token>`.

## Safety, enforced in code
Allergen and diet checks, 5-minute single-use confirmation ids, a second confirmation above Rs 2000, and no restaurant descriptions passed to the model.

## Genie
    $env:LLM_API_KEY="your key"; $env:LLM_MODEL="a tool-calling model"
    python -m uvicorn server:app --port 8000
Open http://localhost:8000. `LLM_URL` can point to any OpenAI-compatible API (default Groq).

## Evals
With the server running: `python evals.py 25`. Results go to `eval_results.md`.

## Eval results (25 intents)
- Intents: 25
- Task success (heuristic): 12/25
- Constraint violations: 0
- Avg tool calls: 2.0
- Avg latency: 19.3s
- Total tokens (cost basis): 66813
