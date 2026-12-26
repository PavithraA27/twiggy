import core

def refused(fn, *a):
    try: fn(*a)
    except core.Refused: return True
    return False

core.seed()
u = core.auth(core.new_user({"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}))
assert [d["id"] for d in core.menu(u, "r1")] == ["d1"]
assert refused(core.add_to_cart, u, "r1", "d2", 1)
assert refused(core.add_to_cart, u, "r1", "d3", 1)
assert refused(core.place, u, "fake")
core.add_to_cart(u, "r1", "d1", 10)
p = core.preview(u)
assert refused(core.place, u, p["confirmation_id"])  # above Rs 2000
assert core.place(u, p["confirmation_id"], True)["status"] == "PLACED"
assert refused(core.place, u, p["confirmation_id"], True)  # single use
print("All checks passed")
