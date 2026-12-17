# 5.7 Alternative: read only partner feeds, scrape nothing. Simple, no
# page parsing and no robots or consent questions, but it sees only the
# sellers who signed a feed agreement.
import asyncio
from orchestrate import Watch


class FeedsOnly(Watch):
    async def research(self, p):
        await self.from_partners(p)
