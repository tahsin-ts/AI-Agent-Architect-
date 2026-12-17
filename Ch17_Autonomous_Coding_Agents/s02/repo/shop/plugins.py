import json, os
from shop.billing import tax

def pricing_hook(*args):
    """Calls the tax function named in config.json; ops can switch it without a deploy."""
    with open(os.path.join(os.path.dirname(__file__), "config.json")) as f:
        name = json.load(f)["pricing_hook"]
    return getattr(tax, name)(*args)
