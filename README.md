# Twiggy MCP
Food ordering backend and MCP server (Python, FastAPI, SQLite).

## Run
    pip install -r requirements.txt
    python test_core.py
    uvicorn server:app --port 8000

## Test token
    curl -X POST localhost:8000/api/eval/token -H "Content-Type: application/json" \
      -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'

Connect MCP Inspector to `http://localhost:8000/mcp` (Streamable HTTP) with header `Authorization: Bearer <token>`.

## Safety, enforced in code
Allergen and diet checks, 5-minute single-use confirmation ids, a second confirmation above Rs 2000, and no restaurant descriptions passed to the model.

## Status
`data/sample.json` is made-up sample data. Genie web agent and evals are not built yet.
