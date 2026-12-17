# Step 5.6: the fix. `from .tax import x` inside package
# shop.billing means shop.billing.tax, not a module "tax".


def resolve_from_fixed(mod, node, is_pkg=False):
    """Absolute module for a from-import in module `mod`."""
    if node.level == 0:
        return node.module
    parts = mod.split(".")
    if not is_pkg:                    # a module: its package
        parts = parts[:-1]
    if node.level > 1:                # each extra dot: up one
        parts = parts[:len(parts) - (node.level - 1)]
    base = ".".join(parts)
    return f"{base}.{node.module}" if node.module else base
