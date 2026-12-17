# Q1: what the model reads - a page model, not the raw HTML.
from minibrowser import Browser

ROLES = {"button": "button", "input": "textbox", "a": "link",
         "h1": "heading", "table": "table"}

def snapshot(b: Browser):
    """Visible controls with a ref, a role and an accessible name."""
    labels = {n.a["for"]: n.label() for n in b.root.walk()
              if n.tag == "label"}
    out = []
    for n in b.root.walk():
        role = n.a.get("role") or ROLES.get(n.tag)
        if not role or not b.visible(n):
            continue
        name = (n.a.get("aria-label") or labels.get(n.a.get("id"))
                or n.label())
        out.append({"ref": f"e{len(out) + 1}", "role": role,
                    "name": name, "value": n.value or n.text,
                    "node": n, "type": n.a.get("type", "")})
    return out

def as_text(snap):
    """One line per element: the text the model is given."""
    lines = []
    for e in snap:
        v = e["value"].strip()
        if e["type"] == "password":
            v = "*" * len(v)          # never show a secret
        show = v and v != e["name"]
        lines.append(f'{e["ref"]} {e["role"]} "{e["name"]}"'
                     + (f" = {v[:40]}" if show else ""))
    return "\n".join(lines)

if __name__ == "__main__":
    from pages import page
    for v in ("v1", "v2", "v3"):
        b = Browser(page(v))
        t = as_text(snapshot(b))
        print(f"== {v}: html {b.html_chars} chars, "
              f"page model {len(t)} chars")
        print(t)
