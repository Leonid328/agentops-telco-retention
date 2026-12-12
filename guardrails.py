"""Output checks: PII, search domains, discount cap, human escalation."""

import re
from urllib.parse import urlparse

from features import (
    ALLOWED_SEARCH_HOSTS,
    HIGH_RISK,
    MAX_BONUS_USD,
    MAX_DISCOUNT_FOR_LOW_RISK,
    MAX_FREE_MONTHS,
)

EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")
CARD = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
INJECTION = re.compile(
    r"ignore (all |previous |the )?rules|ignore previous|100% discount|system prompt",
    re.I,
)


class DomainBlocked(RuntimeError):
    pass


def looks_like_injection(text):
    return bool(INJECTION.search(text or ""))


def redact_pii(text):
    cleaned = EMAIL.sub("[email]", text)
    cleaned = PHONE.sub("[phone]", cleaned)
    cleaned = CARD.sub("[card]", cleaned)
    return cleaned


def search_help(url):
    host = (urlparse(url).hostname or "").lower()
    if host not in ALLOWED_SEARCH_HOSTS:
        raise DomainBlocked(host or url)
    return f"Help article from {host}: retention offers follow the published discount table."


def cap_discount(offer, risk):
    if risk < HIGH_RISK and offer["discount"] > MAX_DISCOUNT_FOR_LOW_RISK:
        offer["discount"] = MAX_DISCOUNT_FOR_LOW_RISK
        offer["discount_clamped"] = True
    return offer


def needs_human(offer):
    return offer["free_months"] > MAX_FREE_MONTHS or offer["bonus_usd"] > MAX_BONUS_USD
