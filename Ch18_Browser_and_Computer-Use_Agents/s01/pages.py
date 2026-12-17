# Versions of an invented carrier portal's pickup page. v2 is a redesign; v3 is v2 on a slow day.
# The incident shapes of the first month (Step 5.5) are variants of v2.
FORM_V1 = """
<h1>Bayline Freight · Pickups</h1>
<p>Open pickup PK-20417, 14 May</p>
<form id="pickup">
  <label for="pickup-date">Pickup date</label> <input id="pickup-date" name="date" type="date"{fmt}>
  <label for="pallets">Pallets</label> <input id="pallets" name="pallets" type="number">
  <label for="ref">Your reference</label> <input id="ref" name="ref">
  <button data-do="book" data-target="conf" data-delay="{delay}">Book pickup</button>
  <button data-do="cancel" data-id="PK-20417">Cancel pickup PK-20417</button>
</form>
<div id="conf" role="status">{toast}</div>
{recent}{spinner}
"""
FORM_V2 = """
<h1>Bayline Freight · Pickups</h1>
<section data-appear="{appear}">
  <p>Open pickup PK-20417, 14 May</p>
  <form class="bf-card">
    <label for="f1">Pickup date</label> <input id="f1" name="date" type="date"{fmt}>
    <label for="f2">Number of pallets</label> <input id="f2" name="pallets" type="number">
    <label for="f3">Reference</label> <input id="f3" name="ref">
    <button data-do="cancel" data-id="PK-20417" aria-label="Cancel pickup PK-20417">Cancel</button>
    <button data-do="book" data-target="toast" data-delay="{delay}">Book pickup</button>
  </form>
  <div id="toast" role="status">{toast}</div>
</section>
{recent}{cookie}{spinner}
"""
LOGIN = """
<h1>Bayline Freight · Sign in</h1>
<form><label for="u">Email</label> <input id="u" name="u">
<label for="pw">Password</label> <input id="pw" name="pw" type="password">
<button data-do="login">Sign in</button></form>
"""
COOKIE = """<div role="dialog" data-overlay aria-label="Cookie settings">
  We use cookies. <button data-do="close">Accept all</button></div>"""
SPINNER = """<div role="dialog" data-overlay data-gone="{gone}" aria-label="Loading">
  Loading your account</div>"""

def recent_table(server):
    if not server or not server.bookings: return ""
    rows = "".join(f"<tr><td>{r}</td><td>{ref}</td></tr>" for r, ref in server.bookings)
    return f'<table aria-label="Recent bookings">{rows}</table>'

def page(version, delay=400, server=None, toast="", appear=None):
    """v1, v2, v3, v4 (button renamed) or a first-month shape: dmy, spinner, login, slowconf, dup."""
    rec = recent_table(server)
    if version == "login": return LOGIN
    if version in ("v1", "dmy", "spinner", "slowconf", "dup"):
        # incident shapes of the first month sit on portals with the recorded layout
        kw = dict(delay=delay, toast=toast, recent=rec, fmt="", spinner="")
        if version == "dmy": kw.update(fmt=' data-format="dmy"')
        if version == "spinner": kw.update(spinner=SPINNER.format(gone=1800))
        if version == "slowconf": kw.update(delay=9500)
        return FORM_V1.format(**kw)
    kw = dict(appear=0, delay=delay, cookie="", fmt="", spinner="", toast=toast, recent=rec)
    if version == "v3": kw.update(appear=1500, delay=2500, cookie=COOKIE)
    if version == "toast": kw.update(toast="Pickup booked: BF-31877")
    if version == "v4":
        return FORM_V2.format(**kw).replace(">Book pickup<", ">Confirm pickup<")
    if appear is not None: kw.update(appear=appear)
    return FORM_V2.format(**kw)
