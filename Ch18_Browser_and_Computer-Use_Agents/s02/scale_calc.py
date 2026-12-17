# Scale and cost of the production click at 1x, 3x and 10x. [S] simulated week, [A] assumed, [D] derived.
import json
week = json.load(open("out/week.json"))
clicks = sum(week["production"].values())                 # 2,400 a week [S]
SHOTS, CALL_S, PRICE, SHOT_MS = 3, 2.5, 0.004, 46        # shots/click, s/model call, $/call [A]; ms/shot (perf.py, 2x display)
IMG_TOKENS = 1280 * 800 // 750                            # [A] tokens for one 1280x800 image
click_s = CALL_S + SHOTS * SHOT_MS / 1000 + 1.0           # + 1 s redraw wait budget [A]
print(f"clicks/week {clicks} [S]; {click_s:.1f} s per click [D]; ~{IMG_TOKENS} image tokens per call [A]")
print(f"{'x':>3} {'clicks/wk':>10} {'peak/h':>7} {'desktops':>9} {'$/month':>8}")
for x in (1, 3, 10):
    c = clicks * x; peak = 3 * c / 50                     # 5 days x 10 h, peak 3x mean [A]
    print(f"{x:>3} {c:>10} {peak:>7.0f} {peak * click_s / 3600:>9.2f} {c * PRICE * 4.33:>8.0f}")
