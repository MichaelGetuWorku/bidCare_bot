"""Bid amount validation."""
import re
from decimal import Decimal

NUMBER_RE = re.compile(r"\d{1,12}(\.\d+)?")
MIN_BID = Decimal("0.01")


def parse_bid(text: str, max_bid) -> tuple[str | None, str | None]:
    """Return (amount, None) with amount as a 2-decimal string like "5.00",
    or (None, friendly_error_message).

    Accepted: 1, 11, 12.5, 1.2, 0.33 ...   Rejected: 1.222, 0.00, 0.001, abc, -5
    """
    text = text.strip()
    if not NUMBER_RE.fullmatch(text):
        return None, "That doesn't look like a valid amount. Type a number like 5, 12.5 or 0.33."
    if "." in text and len(text.split(".")[1]) > 2:
        return None, "Please use at most 2 decimal places (like 1.25, not 1.222)."
    amount = Decimal(text)
    if amount < MIN_BID:
        return None, f"The bid must be at least {MIN_BID} ETB."
    top = Decimal(str(max_bid))
    if amount > top:
        return None, f"The highest bid allowed for this item is {top:,.2f} ETB."
    return f"{amount:.2f}", None
