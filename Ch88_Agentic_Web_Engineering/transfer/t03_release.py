REQUIRED = {"currency", "tax_mode", "locale", "pinned"}
DECIMALS = {"GBP": 2, "EUR": 2, "USD": 2, "JPY": 0}
SITES = {                                      # one validated config per regional site
    "uk":    {"currency": "GBP", "tax_mode": "inclusive", "locale": "en-GB", "pinned": "4.2"},
    "us-ca": {"currency": "USD", "tax_mode": "exclusive", "locale": "en-US", "pinned": "4.2"},
    "jp":    {"currency": "JPY", "tax_mode": "inclusive", "locale": "ja-JP", "pinned": "4.2"},
}

def validate(cfg):
    missing = REQUIRED - cfg.keys()
    return f"missing {sorted(missing)}" if missing else (
        None if cfg["currency"] in DECIMALS else f"unknown currency {cfg['currency']}")

def total_v43(net, cfg, rate=0.10):            # shared checkout component, new version under test
    total = net if cfg["tax_mode"] == "inclusive" else net * (1 + rate)
    return round(total, 2)                     # the bug: always two decimals

def config_matrix(component, sites, net=1234.567):
    """Run the shared component against every site's config, not just the primary storefront."""
    fails = {}
    for site, cfg in sites.items():
        if (err := validate(cfg)):
            fails[site] = err; continue
        t = component(net, cfg)
        if round(t, DECIMALS[cfg["currency"]]) != t:
            fails[site] = f"total {t} has more decimals than {cfg['currency']} allows"
    return fails

fails = config_matrix(total_v43, SITES)
for site, cfg in SITES.items():   # deployment isolation: a failing site keeps its pinned version
    plan = f"stay on {cfg['pinned']} ({fails[site]})" if site in fails else "wave 1: 4.3"
    print(f"{site:6} {plan}")
