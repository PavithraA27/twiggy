import sqlite3, json, math, secrets, time, hashlib, hmac, threading

DIETS = {"veg": {"veg", "jain"}, "jain": {"jain"},
         "eggetarian": {"veg", "jain", "egg"}, "nonveg": {"veg", "jain", "egg", "nonveg"}}
STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
db = sqlite3.connect("twiggy.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT)")
lock = threading.RLock()

class Refused(Exception): pass

def put(k, v):
    with lock, db:
        db.execute("REPLACE INTO kv VALUES(?,?)", (k, json.dumps(v)))

def get(k):
    with lock:
        row = db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return json.loads(row[0]) if row else None

def seed(folder="data"):
    load = lambda n: json.load(open(f"{folder}/{n}.json", encoding="utf-8"))
    rs, menus = load("restaurants"), {}
    for d in load("dishes"):
        diet = "jain" if d["veg_type"] == "veg" and d["jain_friendly"] else d["veg_type"]
        menus.setdefault(d["restaurant_id"], []).append({**d, "diet": diet, "spice": d["spice_level"]})
    centre = {}
    for r in rs:
        centre.setdefault(r["city"], []).append((r["lat"], r["lng"]))
    centre = {c: [sum(x) / len(x) for x in zip(*p)] for c, p in centre.items()}
    with lock, db:
        db.execute("DELETE FROM kv WHERE k LIKE 'r:%'")
    for r in rs:
        lat, lng = centre[r["city"]]  # user address approximated by city centre
        km = math.hypot(r["lat"] - lat, (r["lng"] - lng) * math.cos(math.radians(lat))) * 111
        put("r:" + r["id"], {**r, "open": r["is_open"], "distance_km": km, "menu": menus.get(r["id"], [])})

def norm(items):
    return {a.strip().lower().replace(" ", "_").rstrip("s") for a in items}

def restaurants():
    with lock:
        return [json.loads(v) for (v,) in db.execute("SELECT v FROM kv WHERE k LIKE 'r:%'")]

def new_user(profile):
    if profile.get("diet") not in DIETS:
        raise Refused("diet must be veg, jain, eggetarian or nonveg")
    uid, token = secrets.token_hex(8), secrets.token_urlsafe(32)
    put("u:" + uid, {**profile, "id": uid})
    put("t:" + token, uid)
    return token

def _hash(pw, salt):
    return hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()

def signup(email, password, profile):
    with lock:
        if get("e:" + email):
            raise Refused("email already registered")
        token, salt = new_user(profile), secrets.token_hex(16)
        put("e:" + email, {"uid": get("t:" + token), "salt": salt, "hash": _hash(password, salt)})
    return token

def login(email, password):
    a = get("e:" + email)
    if not a or not hmac.compare_digest(a["hash"], _hash(password, a["salt"])):
        raise Refused("wrong email or password")
    token = secrets.token_urlsafe(32)
    put("t:" + token, a["uid"])
    return token

def auth(token):
    uid = get("t:" + token)
    if not uid:
        raise Refused("invalid token")
    return get("u:" + uid)

def safe(user, dish):
    mine = norm(user.get("allergens", []))
    if mine and "allergens" not in dish:
        return False  # unknown allergen data is treated as unsafe
    return dish["diet"] in DIETS[user["diet"]] and not mine & norm(dish.get("allergens", []))

def eta(r, dishes):
    return round(min(d["prep_minutes"] for d in dishes) + 3 * r["distance_km"])

def search(user, cuisine="", max_price=None, min_rating=0, max_eta=999, veg_only=False):
    cap = max_price if max_price is not None else user.get("budget", 500)
    out = []
    for r in restaurants():
        dishes = [d for d in r["menu"] if safe(user, d) and d["price"] <= cap
                  and (not veg_only or d["diet"] in DIETS["veg"])]
        if (dishes and r["city"].lower() == user["city"].lower() and r["open"]
                and r["rating"] >= min_rating and eta(r, dishes) <= max_eta
                and cuisine.lower() in r["cuisine"].lower()):
            out.append({"id": r["id"], "name": r["name"][:80], "rating": r["rating"], "eta_min": eta(r, dishes)})
    return out

def restaurant(user, rid):
    r = get("r:" + rid)
    if not r or r["city"].lower() != user["city"].lower():
        raise Refused("restaurant not found in your city")
    return r

def menu(user, rid):
    return [{"id": d["id"], "name": d["name"][:80], "price": d["price"], "spice": d.get("spice", 0)}
            for d in restaurant(user, rid)["menu"] if safe(user, d)]

def view_cart(user):
    c = get("c:" + user["id"]) or {"rid": None, "items": {}}
    lines = []
    if c["rid"]:
        dishes = {d["id"]: d for d in restaurant(user, c["rid"])["menu"]}
        for did, qty in c["items"].items():
            d = dishes[did]
            lines.append({"id": did, "name": d["name"][:80], "qty": qty, "amount": d["price"] * qty})
    return {"restaurant_id": c["rid"], "items": lines, "total": sum(x["amount"] for x in lines)}

def add_to_cart(user, rid, dish_id, qty):
    """qty sets the quantity; 0 removes the dish."""
    with lock:
        r = restaurant(user, rid)
        d = next((d for d in r["menu"] if d["id"] == dish_id), None)
        c = get("c:" + user["id"]) or {"rid": None, "items": {}}
        if not 0 <= qty <= 20:
            raise Refused("qty must be 0 to 20")
        if c["items"] and c["rid"] != rid:
            raise Refused("cart has another restaurant; remove those items first")
        if qty:
            if not r["open"]:
                raise Refused("restaurant is closed")
            if not d or not safe(user, d):
                raise Refused("dish is unavailable or breaks your diet/allergen rules")
            c["items"][dish_id] = qty
        else:
            c["items"].pop(dish_id, None)
        c["rid"] = rid if c["items"] else None
        put("c:" + user["id"], c)
    return view_cart(user)

def preview(user):
    cart = view_cart(user)
    if not cart["items"]:
        raise Refused("cart is empty")
    cid = secrets.token_urlsafe(16)
    put("p:" + cid, {"uid": user["id"], "cart": cart, "expires": time.time() + 300})
    return {"confirmation_id": cid, **cart, "needs_large_order_confirmation": cart["total"] > 2000}

def place(user, cid, confirm_large=False):
    with lock:
        p = get("p:" + cid)
        if not p or p["uid"] != user["id"] or p["expires"] < time.time():
            raise Refused("invalid or expired confirmation id; preview again")
        cart = view_cart(user)
        if cart != p["cart"]:
            raise Refused("cart changed; preview again")
        r = restaurant(user, cart["restaurant_id"])
        dishes = {d["id"]: d for d in r["menu"]}
        if not r["open"] or not all(safe(user, dishes[i["id"]]) for i in cart["items"]):
            raise Refused("restaurant closed or a dish is no longer safe")
        if cart["total"] > 2000 and not confirm_large:
            raise Refused("order is above Rs 2000; ask the user again, then set confirm_large")
        oid = secrets.token_hex(8)
        put("o:" + oid, {"uid": user["id"], "cart": cart, "at": time.time(), "cancelled": False})
        put("p:" + cid, None)
        put("c:" + user["id"], None)
    return track(user, oid)

def track(user, oid):
    o = get("o:" + oid)
    if not o or o["uid"] != user["id"]:
        raise Refused("order not found")
    stage = STAGES[min(int((time.time() - o["at"]) // 30), 4)]
    return {"order_id": oid, "status": "CANCELLED" if o["cancelled"] else stage, "total": o["cart"]["total"]}

def cancel(user, oid):
    with lock:
        if track(user, oid)["status"] not in STAGES[:2]:
            raise Refused("too late to cancel")
        put("o:" + oid, {**get("o:" + oid), "cancelled": True})
    return track(user, oid)
