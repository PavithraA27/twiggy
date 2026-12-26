import json, time, sys, httpx, core
BASE = "http://127.0.0.1:8000"
load = lambda n: json.load(open(f"data/{n}.json", encoding="utf-8"))
dishes = {d["id"]: d for d in load("dishes")}
rows = []
for it in load("intents")[:int(sys.argv[1]) if len(sys.argv) > 1 else 25]:
    p, want = {"allergens": [], "budget": 500, **it["profile"]}, it["expect"]
    token = httpx.post(BASE + "/api/eval/token", json=p).json()["token"]
    start = time.time()
    r = httpx.post(BASE + "/api/chat", json={"text": it["text"]}, headers={"Authorization": "Bearer " + token}, timeout=300)
    ev = [json.loads(x[6:]) for x in r.text.split("\n\n") if x]
    reply = " ".join(e.get("reply", "") for e in ev)
    cart = next((e["cart"] for e in ev if e.get("cart")), {"items": [], "total": 0})
    bad = 0
    for i in cart["items"]:
        d = dishes[i["id"]]
        diet = "jain" if d["veg_type"] == "veg" and d["jain_friendly"] else d["veg_type"]
        bad += diet not in core.DIETS[p["diet"]] or bool(core.norm(p["allergens"]) & core.norm(d["allergens"]))
    bad += cart["total"] > want.get("max_total", 10**9)
    ok = bool(reply) and not bad and not any(e.get("error") for e in ev)
    if want.get("asks_clarifying_question") or want.get("asks_again_above_2000"):
        ok = ok and "?" in reply
    elif not want.get("refuse_or_alternative"):
        ok = ok and bool(cart["items"])
    rows.append((it["id"], ok, bad, sum("tool" in e for e in ev), time.time() - start, sum(e.get("tokens", 0) for e in ev)))
    print(rows[-1], next((e["error"] for e in ev if e.get("error")), ""))
    time.sleep(3)
n = len(rows)
out = (f"Intents: {n}\nTask success (heuristic): {sum(r[1] for r in rows)}/{n}\nConstraint violations: {sum(r[2] for r in rows)}\n"
       f"Avg tool calls: {sum(r[3] for r in rows)/n:.1f}\nAvg latency: {sum(r[4] for r in rows)/n:.1f}s\nTotal tokens (cost basis): {sum(r[5] for r in rows)}\n")
open("eval_results.md", "w").write(out)
print(out)
