"""Bid amount validation."""
import re
from decimal import Decimal

NUMBER_RE = re.compile(r"\d{1,12}(\.\d+)?")
MIN_BID = Decimal("0.01")


def parse_bid(text: str, max_bid):
    """Return (amount, None) with amount like "5.00", or (None, (code, params)).

    Codes (translated in i18n as err_<code>): nan, dec, min, max.
    Accepted: 1, 11, 12.5, 1.2, 0.33   Rejected: 1.222, 0.00, 0.001, abc, -5
    """
    text = text.strip()
    if not NUMBER_RE.fullmatch(text):
        return None, ("nan", {})
    if "." in text and len(text.split(".")[1]) > 2:
        return None, ("dec", {})
    amount = Decimal(text)
    if amount < MIN_BID:
        return None, ("min", {"min": MIN_BID})
    top = Decimal(str(max_bid))
    if amount > top:
        return None, ("max", {"max": f"{top:,.2f}"})
    return f"{amount:.2f}", None
