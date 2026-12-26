import core

def refused(fn, *a):
    try: fn(*a)
    except core.Refused: return True
    return False

core.seed()
u = core.auth(core.new_user({"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}))
safe = core.menu(u, "R001")
assert safe and not any("Lemon Rice (Regular)" == d["name"] and d["id"] == "D0010" for d in safe)
assert refused(core.add_to_cart, u, "R001", "D0010", 1)  # peanut
assert refused(core.add_to_cart, u, "R001", "D0002", 1)  # nonveg
assert refused(core.place, u, "fake")
core.add_to_cart(u, "R001", "D0005", 8)
p = core.preview(u)
assert refused(core.place, u, p["confirmation_id"])  # above Rs 2000
assert core.place(u, p["confirmation_id"], True)["status"] == "PLACED"
assert refused(core.place, u, p["confirmation_id"], True)
print("All checks passed")
