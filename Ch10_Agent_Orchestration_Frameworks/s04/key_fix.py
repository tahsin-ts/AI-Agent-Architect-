# Step 5.6: the release 1.4 nodes that reorder from a backup vendor.
# The bug was the key: one per run, so the second PO of a run got
# the first PO back from the ERP. The fix: one key per revision.
BACKUP = {"laptop": ("Contoso", 1490), "monitor": ("Contoso", 325),
          "server": ("Northwind", 8150), "license": ("Fabrikam", 99)}

def key_v14(thread, s):
    return f"{thread}:po"                  # the bug: one key a run

def key_fix(thread, s):
    return f"{thread}:po:{s['rev']}"       # the fix: one a revision

def make_issue_po(erp, key, log):
    def issue_po(s, ctx):
        k = key(ctx.thread, s)
        po = erp.create_po(s["vendor"], s["item"], s["qty"],
                           s["amount"], k)
        log.append(f"issue_po thread={ctx.thread} rev={s['rev']} "
                   f"vendor={s['vendor']} key={k} -> {po} "
                   f"(ERP vendor {erp.vendor_of(po)}, "
                   f"{erp.status[po]})")
        return {"po": po}
    return issue_po

def reorder(s, ctx):                       # vendor cancelled: switch
    vendor, unit = BACKUP[s["item"]]
    return {"vendor": vendor, "amount": unit * s["qty"],
            "rev": s["rev"] + 1}
