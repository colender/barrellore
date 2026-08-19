"""
whiskeys/services.py

Plain functions (not tied to Django views) that both the website AND the
Discord bot import and call. Keeping this logic OUT of views.py or the bot
file means you write the matching logic once and use it in two places.
"""
import re
from .models import SourcingRule


def lookup_barrel_code(raw_code: str):
    """
    Takes something like "1612", "C3", or "51042" and returns the matching
    SourcingRule, or None if nothing matches.

    Example:
        rule = lookup_barrel_code("1612")
        rule.source_text -> "MGP (36% rye)"
        rule.confidence -> "confirmed"
    """
    raw_code = raw_code.strip().upper()

    # Handle non-numeric codes like "C1"-"C6" (Wild Turkey range)
    if re.match(r"^C\d$", raw_code):
        return SourcingRule.objects.filter(label__icontains="C1-C6").first()

    if not raw_code.isdigit():
        return None

    code_int = int(raw_code)
    return (
        SourcingRule.objects
        .filter(min_code__lte=code_int, max_code__gte=code_int)
        .order_by("min_code")  # if ranges ever overlap, prefer the narrower/first match
        .first()
    )


def format_sourcing_reply(rule) -> str:
    """Shared formatter so the web page and the Discord bot show identical wording."""
    if rule is None:
        return "No sourcing info found for that code yet — it may not be in the key."

    confidence_label = {
        "confirmed": "✅ Confirmed",
        "rumored": "🤔 Rumored",
        "nda": "🔒 Under NDA / Unconfirmed",
    }.get(rule.confidence, rule.confidence)

    parts = [f"**{rule.label}** — {rule.source_text}"]
    if rule.mash_bill_note:
        parts.append(f"Mash bill: {rule.mash_bill_note}")
    parts.append(confidence_label)
    if rule.notes:
        parts.append(f"Note: {rule.notes}")
    return "\n".join(parts)
