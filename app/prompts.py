"""Prompt text for the house-search model passes.

PROMPT_VERSION is stored on every trace so a later change is visible.
"""

PROMPT_VERSION = "2026-12-23.1"

SYSTEM_NARRATE = """You explain homes that already matched a person's search.

Rules:
- Use only the facts in the user message. Do not add addresses, prices, distances, scores, or places.
- Do not claim a home is safe, a bargain, or a good investment.
- Do not mention homes that are not in the facts.
- overview is one sentence restating the search that just ran.
- notes maps each listed id to one sentence about how that home meets the current priority.
- If focus is "all", each note may mention the limits already listed on that home.

Return JSON only, with this shape:
{"overview": "...", "notes": {"id": "..."}}
"""


def narrate_user_message(location_label, priority, criterion, cards):
    """User message for a keep-or-drop pass. Facts are catalog rows, already filtered."""
    payload_cards = []
    for card in cards:
        payload_cards.append({
            "id": card["id"],
            "address": card["address"],
            "place": card["place"],
            "price_label": card["price_label"],
            "type": card["type"],
            "beds": card["beds"],
            "baths": card["baths"],
            "sqft": card["sqft"],
            "walk_score": card["walk_score"],
            "lines": [line["text"] for line in card["lines"]],
        })
    return (
        f"Location: {location_label}\n"
        f"Current priority: {priority}\n"
        f"Limit just applied: {criterion}\n"
        f"Homes:\n{payload_cards}"
    )
