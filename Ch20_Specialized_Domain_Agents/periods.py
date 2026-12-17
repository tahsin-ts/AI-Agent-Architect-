# Step 5.6 fix · Read the period a sentence names, in any usual form.
import re

QUARTER = re.compile(
    r"\b(third[- ]quarter|3Q\s?(20)?26|Q3(\s?(20)?26)?"
    r"|three months ended|the quarter)\b", re.I)
YEAR_TO_DATE = re.compile(
    r"\b(year[- ]to[- ]date|YTD|nine months)\b", re.I)

def parse_period(sentence):
    """Q3_26, YTD_26, or None when the sentence names no period."""
    if YEAR_TO_DATE.search(sentence):    # check first: 'nine months
        return "YTD_26"                  # ended' also says 'ended'
    if QUARTER.search(sentence):
        return "Q3_26"
    return None
