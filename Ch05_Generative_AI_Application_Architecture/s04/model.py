# Mock streaming model for the trip planner. No real model: it streams a fixed 324-token
# itinerary, first token after 0.45 s and then one token every 18 ms, like the real planner's
# measured pace. `speed` scales every wait (tests use 0.05). `pause_at` adds a silent gap (a tool
# call) before that token; `fail_at` raises an error before that token.
import asyncio, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ITINERARY = open(os.path.join(HERE, "itinerary.md")).read()
TOKENS = [t for t in re.split(r"(\s+|\*\*|\||\[|\]|\(|\))", ITINERARY) if t]

class ModelError(Exception):
    pass

class MockModel:
    FIRST_TOKEN_S, PER_TOKEN_S = 0.45, 0.018

    def __init__(self, speed=1.0, pause_at=None, pause_s=0.0, fail_at=None):
        self.speed, self.pause_at, self.pause_s, self.fail_at = speed, pause_at, pause_s, fail_at
        self.calls = self.generated = 0

    async def stream(self):
        self.calls += 1
        await asyncio.sleep(self.FIRST_TOKEN_S * self.speed)
        for i, tok in enumerate(TOKENS):
            if i == self.pause_at:
                await asyncio.sleep(self.pause_s * self.speed)
            if i == self.fail_at:
                raise ModelError("upstream model stopped mid-answer")
            self.generated += 1                    # every generated token is billed
            yield tok
            await asyncio.sleep(self.PER_TOKEN_S * self.speed)
