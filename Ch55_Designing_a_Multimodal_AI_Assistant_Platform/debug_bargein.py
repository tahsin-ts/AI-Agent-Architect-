"""Scenario 03 debugging exercise: after rollout the agent kept stopping itself mid-sentence on some calls.
Seeded simulation of 2,000 calls. The echo canceller only removes the agent's voice if its reference audio
lines up with what comes back on the line within 40 ms. [S]"""
import random

CARRIERS = {"carrier A": 20, "carrier B": 30, "carrier C (VoIP)": 140}   # [A] jitter-buffer delay, ms
SPEAKER = 0.25                                  # [A] share of calls on a speakerphone (loud echo)
ALIGN_OK = 40                                   # [A] the canceller works if reference is off by <= 40 ms

def run(ref_after_buffer, self_check, seed=5, show=True):
    rng = random.Random(seed)
    stats = {c: [0, 0] for c in CARRIERS}          # calls, calls with a false stop
    shown = 0
    for i in range(2000):
        car = rng.choice(list(CARRIERS))
        speaker = rng.random() < SPEAKER
        misalign = 0 if ref_after_buffer else CARRIERS[car]
        stats[car][0] += 1
        leak = speaker and misalign > ALIGN_OK
        if leak and self_check:
            leak = False                            # heard words match what the agent is playing: not the caller
        if leak:
            stats[car][1] += 1
            if show and shown < 2:
                shown += 1
                call = f"call-{1000 + i}"
                print(f"  {call} {car} speakerphone=yes ref_offset={misalign}ms")
                print(f"  {call} agent playing: 'The factory charge for the AH-200 is 3.8 kilograms of'")
                print(f"  {call} vad: speech 0.42 s during playback -> barge-in, playback stopped at 1.1 s")
                print(f"  {call} asr heard: 'factory charge for the AH-200 is'")
                print(f"  {call} agent: 'Sorry, go ahead.'  caller: 'I didn't say anything.'")
    for car, (n, bad) in stats.items():
        print(f"  {car:17} {n:4} calls  false stops on {bad:3} ({bad / n:.1%})")
    tot = sum(b for _, b in stats.values()); n = sum(a for a, _ in stats.values())
    print(f"  all              {n:4} calls  false stops on {tot:3} ({tot / n:.1%})")

print("== rollout week: reference taken before the jitter buffer")
run(False, False)
print("== fix: reference taken after the jitter buffer, plus a self-echo check")
run(True, True, show=False)
