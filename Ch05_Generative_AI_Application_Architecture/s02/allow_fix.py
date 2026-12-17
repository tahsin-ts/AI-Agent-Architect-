# Step 5.6: Breaker.allow() before and after the fix.
from resilience import Breaker

class BuggyBreaker(Breaker):
    """Release 3.4: allow() rewritten to "tidy" the probe logic."""
    def allow(self, now):
        if self.state == "open" and now - self.opened >= self.cool:
            self._to("half_open", now)
        return self.state == "closed"     # bug: refuses the probe too

class FixedBreaker(Breaker):
    """Release 3.5: whoever moves it to half_open is the probe."""
    def allow(self, now):
        if self.state == "open" and now - self.opened >= self.cool:
            self._to("half_open", now)
            return True
        return self.state == "closed"
