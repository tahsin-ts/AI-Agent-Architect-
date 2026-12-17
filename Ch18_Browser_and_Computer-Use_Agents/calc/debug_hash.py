# Scenario 05 debugging exercise. Release 2.0 decided "the click did something" by comparing a hash
# of the whole screenshot before and after. Page 19 has a blinking cursor in the notes box and a
# clock in the header, and the chat panel covers Continue. Screens here are text grids, not images.
import hashlib

def screen(t, page=19, panel=True):
    cursor = "|" if (t // 500) % 2 == 0 else " "               # blinks every 500 ms
    clock = f"{9 + t // 60000:02d}:{(t // 1000) % 60:02d}"     # header clock, seconds shown
    rows = [f"HEADER Claims portal   {clock}", f"PAGE {page}/24  Notes: [{cursor}        ]",
            "BUTTON Continue" + ("  << covered by CHAT PANEL" if panel else "")]
    return rows

MASK = {0: (23, 28), 1: (20, 21)}            # row: (from, to) columns to blank before hashing

def h(rows, masked):
    if masked:
        rows = [r[:MASK[i][0]] + "#" * (MASK[i][1] - MASK[i][0]) + r[MASK[i][1]:] if i in MASK else r
                for i, r in enumerate(rows)]
    return hashlib.sha1("\n".join(rows).encode()).hexdigest()[:8]

if __name__ == "__main__":
    for masked in (False, True):
        print(f"== release {'2.0.1 masked hash' if masked else '2.0 whole-screen hash'}")
        same = 0
        for k in range(5):
            t0 = k * 1700; before, after = screen(t0), screen(t0 + 1300)   # click, then 1.3 s later
            changed = h(before, masked) != h(after, masked); same += not changed
            print(f"   click {k + 1}: before {h(before, masked)}  after {h(after, masked)}  "
                  f"-> {'changed, keep going' if changed else 'NO CHANGE, start recovery'}")
        print(f"   clicks seen as 'no change': {same}/5")
