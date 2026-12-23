"""Turn a person's limits into a deterministic pass over the catalog.

Matching uses only stored distances, prices, and labels. Narrative text is
added later and can be discarded without changing which homes remain.
"""

from app.catalog import (
    AMENITY_LABELS,
    INDUSTRY_LABELS,
    LISTINGS,
    SERVICE_LABELS,
    get_listing,
)

LEVELS = ["low", "moderate", "high"]
MARKETS = ["limited", "moderate", "strong"]

PRIORITY_LABELS = {
    "distance": "Distance",
    "walkability": "Walkability",
    "services": "Services",
    "amenities": "Amenities",
    "work": "Work prospects",
    "pollution": "Pollution",
    "crime": "Crime",
    "price": "Price",
}

SELECTABLE_PRIORITIES = [
    "distance",
    "walkability",
    "services",
    "amenities",
    "work",
    "pollution",
    "crime",
]


class FilterError(ValueError):
    """The answers for a priority cannot be applied."""


def detail_sequence(selected):
    """Amenities, then services, then price, then the remaining pick order."""
    unknown = [key for key in selected if key not in SELECTABLE_PRIORITIES]
    if unknown:
        raise FilterError(f"Unknown priorities: {', '.join(unknown)}")
    if not selected:
        raise FilterError("Pick at least one priority.")
    sequence = []
    if "amenities" in selected:
        sequence.append("amenities")
    if "services" in selected:
        sequence.append("services")
    sequence.append("price")
    for key in selected:
        if key not in sequence:
            sequence.append(key)
    return sequence


def _norm(text):
    return " ".join(text.strip().lower().split())


def resolve_location(text):
    """Map free text to a city, or to a neighborhood inside one city.

    Returns a dict, or raises FilterError when the catalog has no single match.
    """
    raw = _norm(text or "")
    if not raw:
        raise FilterError("Enter a city or neighborhood to start.")

    neighborhoods = []
    cities = []
    for item in LISTINGS:
        neighborhood_label = _norm(f"{item['neighborhood']}, {item['city']}")
        neighborhood_plain = _norm(f"{item['neighborhood']} {item['city']}")
        if raw in {neighborhood_label, neighborhood_plain, _norm(item["neighborhood"])}:
            key = (item["neighborhood"], item["city"])
            if key not in neighborhoods:
                neighborhoods.append(key)
        city_forms = {
            _norm(item["city"]),
            _norm(f"{item['city']}, {item['state']}"),
            _norm(f"{item['city']} {item['state']}"),
        }
        if raw in city_forms:
            key = (item["city"], item["state"], item["metro"])
            if key not in cities:
                cities.append(key)

    # "Capitol Hill" matches both a neighborhood fragment and must not
    # collapse to a city. Prefer an exact city match over a neighborhood
    # fragment only when the text is the city itself.
    exact_neighborhoods = [
        pair for pair in neighborhoods if _norm(pair[0]) == raw or _norm(f"{pair[0]}, {pair[1]}") == raw or _norm(f"{pair[0]} {pair[1]}") == raw
    ]
    city_named = [item for item in cities if _norm(item[0]) == raw or raw.startswith(_norm(item[0]) + " ")]

    if raw in {_norm(city) for city, _state, _metro in cities} or any(
        raw == _norm(f"{city}, {state}") or raw == _norm(f"{city} {state}")
        for city, state, _metro in cities
    ):
        city, state, metro = city_named[0] if city_named else cities[0]
        return {
            "city": city,
            "state": state,
            "metro": metro,
            "neighborhood": None,
            "label": city,
        }

    if len(exact_neighborhoods) > 1:
        options = [f"{name}, {city}" for name, city in exact_neighborhoods]
        raise FilterError(
            f"That neighborhood is in more than one city. Choose one: {', '.join(options)}."
        )
    if len(exact_neighborhoods) == 1:
        name, city = exact_neighborhoods[0]
        sample = next(
            item for item in LISTINGS if item["neighborhood"] == name and item["city"] == city
        )
        return {
            "city": city,
            "state": sample["state"],
            "metro": sample["metro"],
            "neighborhood": name,
            "label": f"{name}, {city}",
        }

    known = ", ".join(sorted({item["city"] for item in LISTINGS}))
    raise FilterError(f"No catalog location matches that. Try one of: {known}.")


def ids_for_location(location):
    """Ids in a city, narrowed to a neighborhood when one was chosen."""
    found = []
    for item in LISTINGS:
        if item["city"] != location["city"]:
            continue
        if location["neighborhood"] and item["neighborhood"] != location["neighborhood"]:
            continue
        found.append(item["id"])
    return found


def _level_ok(value, max_level):
    return LEVELS.index(value) <= LEVELS.index(max_level)


def _market_ok(value, min_market):
    return MARKETS.index(value) >= MARKETS.index(min_market)


def listing_matches(listing, criteria):
    """True when every stored limit is met. Missing limits are not applied."""
    amenities = criteria.get("amenities")
    if amenities:
        for name in amenities["names"]:
            miles = listing["amenities"].get(name)
            if miles is None or miles > amenities["max_miles"]:
                return False

    services = criteria.get("services")
    if services:
        for name in services["names"]:
            miles = listing["services"].get(name)
            if miles is None or miles > services["max_miles"]:
                return False

    price = criteria.get("price")
    if price:
        if listing["price"] < price["min"] or listing["price"] > price["max"]:
            return False
        if price["type"] != "either" and listing["type"] != price["type"]:
            return False

    walkability = criteria.get("walkability")
    if walkability and listing["walk_score"] < walkability["min_score"]:
        return False

    crime = criteria.get("crime")
    if crime and not _level_ok(listing["crime"], crime["max_level"]):
        return False

    pollution = criteria.get("pollution")
    if pollution and not _level_ok(listing["pollution"], pollution["max_level"]):
        return False

    work = criteria.get("work")
    if work:
        if not _market_ok(listing["job_market"], work["min_market"]):
            return False
        if work["industries"] and not set(work["industries"]).intersection(listing["industries"]):
            return False

    distance = criteria.get("distance")
    if distance and listing["downtown_miles"] > distance["max_miles"]:
        return False

    return True


def filter_ids(criteria, pool_ids):
    """Ids from the pool that satisfy every limit collected so far."""
    matched = []
    for listing_id in pool_ids:
        listing = get_listing(listing_id)
        if listing and listing_matches(listing, criteria):
            matched.append(listing_id)
    return matched


def _fmt_miles(value):
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:g}"


def _fmt_money(value):
    return f"${int(value):,}"


def normalize_answers(priority, answers):
    """Validate one priority's form and return the stored limit."""
    answers = answers or {}
    if priority == "amenities":
        return _distance_group(answers, AMENITY_LABELS, "amenity")
    if priority == "services":
        return _distance_group(answers, SERVICE_LABELS, "service")
    if priority == "price":
        return _price(answers)
    if priority == "walkability":
        score = _number(answers.get("min_score"), "Minimum walk score")
        if score < 0 or score > 100:
            raise FilterError("Walk score must be between 0 and 100.")
        return {"min_score": score}
    if priority == "crime":
        return {"max_level": _choice(answers.get("max_level"), LEVELS, "Crime level")}
    if priority == "pollution":
        return {"max_level": _choice(answers.get("max_level"), LEVELS, "Pollution level")}
    if priority == "work":
        industries = answers.get("industries") or []
        if isinstance(industries, str):
            industries = [industries]
        unknown = [name for name in industries if name not in INDUSTRY_LABELS]
        if unknown:
            raise FilterError(f"Unknown industries: {', '.join(unknown)}")
        if not industries:
            raise FilterError("Pick at least one industry.")
        return {
            "industries": list(industries),
            "min_market": _choice(answers.get("min_market"), MARKETS, "Job market"),
        }
    if priority == "distance":
        miles = _number(answers.get("max_miles"), "Maximum miles")
        if miles <= 0 or miles > 40:
            raise FilterError("Distance must be between 0 and 40 miles.")
        return {"max_miles": miles}
    raise FilterError(f"Unknown priority: {priority}")


def _distance_group(answers, labels, noun):
    names = answers.get("names") or []
    if isinstance(names, str):
        names = [names]
    unknown = [name for name in names if name not in labels]
    if unknown:
        raise FilterError(f"Unknown {noun}: {', '.join(unknown)}")
    if not names:
        raise FilterError(f"Pick at least one {noun}.")
    miles = _number(answers.get("max_miles"), "Maximum distance")
    if miles <= 0 or miles > 30:
        raise FilterError("Maximum distance must be between 0 and 30 miles.")
    return {"names": list(names), "max_miles": miles}


def _price(answers):
    low_raw = answers.get("min", 0)
    if low_raw is None or low_raw == "":
        low_raw = 0
    low = _number(low_raw, "Minimum price")
    high = _number(answers.get("max"), "Maximum price")
    if low < 0 or high < 0:
        raise FilterError("Price cannot be negative.")
    if low > high:
        raise FilterError("Minimum price must be less than or equal to the maximum.")
    if high > 5_000_000:
        raise FilterError("Maximum price must be $5,000,000 or less.")
    home_type = answers.get("type") or "either"
    if home_type not in {"house", "apartment", "either"}:
        raise FilterError("Type must be house, apartment, or either.")
    return {"min": low, "max": high, "type": home_type}


def _number(value, label):
    if value is None or value == "":
        raise FilterError(f"{label} is required.")
    try:
        return float(value)
    except (TypeError, ValueError):
        raise FilterError(f"{label} must be a number.")


def _choice(value, allowed, label):
    if value not in allowed:
        raise FilterError(f"{label} must be one of: {', '.join(allowed)}.")
    return value


def confirm_sentence(priority, criterion):
    """Sentence shown before the model pass for distance limits."""
    miles = _fmt_miles(criterion["max_miles"])
    if priority == "amenities":
        names = ", ".join(AMENITY_LABELS[name] for name in criterion["names"])
        return f"Confirm maximum distance of {miles} miles to these amenities: {names}."
    if priority == "services":
        names = ", ".join(SERVICE_LABELS[name] for name in criterion["names"])
        return f"Confirm maximum distance of {miles} miles to these services: {names}."
    return ""


def summarize_criterion(priority, criterion):
    """One short line for the side rail."""
    if priority == "amenities":
        names = ", ".join(AMENITY_LABELS[name] for name in criterion["names"])
        return f"{names} within {_fmt_miles(criterion['max_miles'])} mi"
    if priority == "services":
        names = ", ".join(SERVICE_LABELS[name] for name in criterion["names"])
        return f"{names} within {_fmt_miles(criterion['max_miles'])} mi"
    if priority == "price":
        kind = "Homes" if criterion["type"] == "either" else criterion["type"].capitalize() + "s"
        return f"{kind} {_fmt_money(criterion['min'])}–{_fmt_money(criterion['max'])}"
    if priority == "walkability":
        return f"Walk score at least {int(criterion['min_score'])}"
    if priority == "crime":
        return f"Crime {criterion['max_level']} or better"
    if priority == "pollution":
        return f"Pollution {criterion['max_level']} or better"
    if priority == "work":
        names = ", ".join(INDUSTRY_LABELS[name] for name in criterion["industries"])
        return f"{names}; market {criterion['min_market']} or stronger"
    if priority == "distance":
        return f"Within {_fmt_miles(criterion['max_miles'])} mi of downtown"
    return ""


def _fact_lines(listing, criteria):
    lines = []
    amenities = criteria.get("amenities")
    if amenities:
        parts = [
            f"{AMENITY_LABELS[name]} { _fmt_miles(listing['amenities'][name]) } mi"
            for name in amenities["names"]
        ]
        lines.append({
            "key": "amenities",
            "label": "Amenities",
            "ok": True,
            "text": f"{', '.join(parts)} (max {_fmt_miles(amenities['max_miles'])} mi)",
        })
    services = criteria.get("services")
    if services:
        parts = [
            f"{SERVICE_LABELS[name]} { _fmt_miles(listing['services'][name]) } mi"
            for name in services["names"]
        ]
        lines.append({
            "key": "services",
            "label": "Services",
            "ok": True,
            "text": f"{', '.join(parts)} (max {_fmt_miles(services['max_miles'])} mi)",
        })
    price = criteria.get("price")
    if price:
        lines.append({
            "key": "price",
            "label": "Price",
            "ok": True,
            "text": f"{_fmt_money(listing['price'])} {listing['type']} inside {_fmt_money(price['min'])}–{_fmt_money(price['max'])}",
        })
    if criteria.get("walkability"):
        lines.append({
            "key": "walkability",
            "label": "Walkability",
            "ok": True,
            "text": f"Walk score {listing['walk_score']} (minimum {int(criteria['walkability']['min_score'])})",
        })
    if criteria.get("crime"):
        lines.append({
            "key": "crime",
            "label": "Crime",
            "ok": True,
            "text": f"Crime {listing['crime']} (limit {criteria['crime']['max_level']})",
        })
    if criteria.get("pollution"):
        lines.append({
            "key": "pollution",
            "label": "Pollution",
            "ok": True,
            "text": f"Pollution {listing['pollution']} (limit {criteria['pollution']['max_level']})",
        })
    if criteria.get("work"):
        names = ", ".join(INDUSTRY_LABELS[name] for name in listing["industries"])
        lines.append({
            "key": "work",
            "label": "Work prospects",
            "ok": True,
            "text": f"Job market {listing['job_market']}: {names}",
        })
    if criteria.get("distance"):
        lines.append({
            "key": "distance",
            "label": "Distance",
            "ok": True,
            "text": f"{_fmt_miles(listing['downtown_miles'])} mi from downtown (max {_fmt_miles(criteria['distance']['max_miles'])})",
        })
    return lines


def build_cards(listing_ids, criteria):
    """Card payloads for homes that already matched. Facts come from the catalog."""
    cards = []
    for listing_id in listing_ids:
        listing = get_listing(listing_id)
        cards.append({
            "id": listing["id"],
            "address": listing["address"],
            "place": f"{listing['neighborhood']}, {listing['city']}",
            "price": listing["price"],
            "price_label": _fmt_money(listing["price"]),
            "type": listing["type"],
            "beds": listing["beds"],
            "baths": listing["baths"],
            "sqft": listing["sqft"],
            "year": listing["year"],
            "walk_score": listing["walk_score"],
            "blurb": listing["blurb"],
            "lines": _fact_lines(listing, criteria),
            "note": "",
        })
    return cards


def fallback_note(card, focus):
    """Catalog sentence used when the model is off or its note is discarded."""
    if focus and focus != "all":
        for line in card["lines"]:
            if line["key"] == focus:
                return f"{card['address']}: {line['text']}."
    if card["lines"]:
        joined = "; ".join(line["text"] for line in card["lines"])
        return f"{card['address']} meets the kept limits. {joined}."
    return card["blurb"]


def fallback_overview(location_label, priority, criterion):
    """One-sentence restatement of the limit that was just applied."""
    if priority == "all":
        return f"Homes still in the search for {location_label}, with every kept limit on the card."
    summary = summarize_criterion(priority, criterion) if criterion else PRIORITY_LABELS.get(priority, "")
    return f"In {location_label}, this pass keeps homes for {PRIORITY_LABELS.get(priority, priority).lower()}: {summary}."


def suggestion_targets(location):
    """Other catalog places to offer when the current list is empty.

    Neighborhood searches offer other neighborhoods in the city first, then
    other cities. City searches offer the other city in the same metro first.
    """
    targets = []
    seen = set()

    def add(resolved):
        if resolved["label"] == location["label"]:
            return
        if resolved["label"] in seen:
            return
        seen.add(resolved["label"])
        targets.append(resolved)

    if location["neighborhood"]:
        for item in LISTINGS:
            if item["city"] == location["city"] and item["neighborhood"] != location["neighborhood"]:
                add(resolve_location(f"{item['neighborhood']}, {item['city']}"))

    for city in metro_other_cities(location["metro"], location["city"]):
        add(resolve_location(city))

    for city in sorted({item["city"] for item in LISTINGS}):
        add(resolve_location(city))
    return targets


def metro_other_cities(metro, city):
    from app.catalog import METRO_CITIES

    return [name for name in METRO_CITIES.get(metro, []) if name != city]


def allowed_fact_text(cards, criterion, location_label):
    """All numbers the model is allowed to repeat."""
    chunks = [location_label, str(criterion)]
    for card in cards:
        chunks.append(card["address"])
        chunks.append(card["place"])
        chunks.append(card["price_label"])
        chunks.append(str(card["beds"]))
        chunks.append(str(card["baths"]))
        chunks.append(str(card["sqft"]))
        chunks.append(str(card["year"]))
        chunks.append(str(card["walk_score"]))
        chunks.append(card["blurb"])
        for line in card["lines"]:
            chunks.append(line["text"])
    return "\n".join(chunks)
