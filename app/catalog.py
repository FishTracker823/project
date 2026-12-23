"""Fixed catalog of homes used as the only source of listings.

The model may explain these rows. It is not asked to invent addresses or prices.
"""

AMENITIES = [
    "grocery",
    "park",
    "gym",
    "cafe",
    "school",
    "restaurant",
    "library",
    "trail",
]

SERVICES = [
    "hospital",
    "urgent_care",
    "pharmacy",
    "transit",
    "daycare",
    "bank",
]

AMENITY_LABELS = {
    "grocery": "Grocery",
    "park": "Park",
    "gym": "Gym",
    "cafe": "Cafe",
    "school": "School",
    "restaurant": "Restaurant",
    "library": "Library",
    "trail": "Trail",
}

SERVICE_LABELS = {
    "hospital": "Hospital",
    "urgent_care": "Urgent care",
    "pharmacy": "Pharmacy",
    "transit": "Transit",
    "daycare": "Daycare",
    "bank": "Bank",
}

INDUSTRIES = ["tech", "healthcare", "education", "finance", "trades", "hospitality"]

INDUSTRY_LABELS = {
    "tech": "Tech",
    "healthcare": "Healthcare",
    "education": "Education",
    "finance": "Finance",
    "trades": "Trades",
    "hospitality": "Hospitality",
}

METRO_CITIES = {
    "Austin": ["Austin", "Round Rock"],
    "Denver": ["Denver", "Aurora"],
    "Chicago": ["Chicago", "Evanston"],
    "Seattle": ["Seattle", "Bellevue"],
}

# id, address, neighborhood, city, state, metro, price, type, beds, baths, sqft,
# year, walk, crime, pollution, job_market, industries, downtown_miles, blurb
_ROWS = [
    ("aus-hp-1", "1402 Avenue G", "Hyde Park", "Austin", "TX", "Austin", 689000, "house", 3, 2, 1680, 1938, 88, "low", "moderate", "strong", "tech,education", 2.1, "1930s bungalow on a tree-lined block."),
    ("aus-hp-2", "807 W 32nd St", "Hyde Park", "Austin", "TX", "Austin", 429000, "apartment", 2, 2, 1040, 2016, 91, "low", "moderate", "strong", "tech,education", 2.3, "Courtyard apartment a short walk from shops."),
    ("aus-sc-1", "1608 S Congress Ave", "South Congress", "Austin", "TX", "Austin", 925000, "house", 3, 2, 1540, 1948, 93, "moderate", "moderate", "strong", "tech,hospitality", 1.6, "Cottage a block off the main strip."),
    ("aus-sc-2", "2101 Annie St", "South Congress", "Austin", "TX", "Austin", 510000, "apartment", 1, 1, 740, 2008, 84, "moderate", "moderate", "strong", "tech,hospitality", 1.9, "Small apartment above street-level retail."),
    ("aus-rr-1", "18 Main St", "Old Town", "Round Rock", "TX", "Austin", 465000, "house", 3, 2, 1820, 1994, 42, "low", "low", "moderate", "tech,healthcare", 18.0, "Brick house with a garage on a quiet street."),
    ("aus-rr-2", "2400 S Mays St", "Teravista", "Round Rock", "TX", "Austin", 310000, "apartment", 2, 2, 1100, 2014, 58, "low", "low", "moderate", "healthcare,tech", 16.5, "Apartment near a grocery and a clinic."),
    ("den-hl-1", "3524 Navajo St", "Highlands", "Denver", "CO", "Denver", 780000, "house", 3, 2, 1600, 1908, 82, "low", "low", "strong", "tech,healthcare", 2.8, "Brick bungalow near the commercial strip."),
    ("den-hl-2", "2530 W 32nd Ave", "Highlands", "Denver", "CO", "Denver", 475000, "apartment", 2, 1, 920, 2018, 79, "low", "low", "strong", "tech", 3.1, "Newer walk-up with a small balcony."),
    ("den-ch-1", "1200 N Pennsylvania St", "Capitol Hill", "Denver", "CO", "Denver", 399000, "apartment", 1, 1, 680, 1962, 95, "moderate", "moderate", "strong", "tech,education", 0.8, "Compact apartment close to downtown."),
    ("den-ch-2", "640 Clarkson St", "Capitol Hill", "Denver", "CO", "Denver", 890000, "house", 4, 2, 2100, 1898, 90, "moderate", "moderate", "strong", "tech", 1.1, "Large older house divided by the original plan."),
    ("den-au-1", "15100 E Colfax Ave", "Centretech", "Aurora", "CO", "Denver", 410000, "house", 3, 2, 1700, 1972, 48, "moderate", "high", "moderate", "healthcare,trades", 9.5, "Ranch house with a driveway and yard."),
    ("den-au-2", "9800 E Girard Ave", "Del Mar", "Aurora", "CO", "Denver", 285000, "apartment", 2, 1, 860, 1986, 61, "high", "high", "moderate", "trades,healthcare", 8.2, "Garden apartment set back from a busy road."),
    ("chi-lp-1", "2140 N Fremont St", "Lincoln Park", "Chicago", "IL", "Chicago", 975000, "house", 4, 3, 2400, 1890, 92, "low", "moderate", "strong", "finance,healthcare", 3.2, "Townhouse facing a residential street."),
    ("chi-lp-2", "1960 N Lincoln Ave", "Lincoln Park", "Chicago", "IL", "Chicago", 540000, "apartment", 2, 2, 1180, 2004, 89, "low", "moderate", "strong", "finance,education", 3.0, "Mid-rise apartment near shops and the park."),
    ("chi-ls-1", "2815 N Milwaukee Ave", "Logan Square", "Chicago", "IL", "Chicago", 365000, "apartment", 2, 1, 900, 1922, 86, "moderate", "moderate", "strong", "education,trades", 5.1, "Two-flat apartment above a corner store."),
    ("chi-ls-2", "2300 N Kedzie Blvd", "Logan Square", "Chicago", "IL", "Chicago", 720000, "house", 3, 2, 1760, 1910, 80, "moderate", "moderate", "moderate", "trades,education", 5.4, "Greystone with a front garden."),
    ("chi-ev-1", "820 Judson Ave", "Ridgeville", "Evanston", "IL", "Chicago", 610000, "house", 3, 2, 1680, 1924, 74, "low", "low", "moderate", "education,healthcare", 12.0, "House on a shaded block near schools."),
    ("chi-ev-2", "1600 Sherman Ave", "Davis Street", "Evanston", "IL", "Chicago", 340000, "apartment", 1, 1, 700, 1970, 77, "low", "low", "moderate", "education", 11.2, "Small apartment by the Davis Street shops."),
    ("sea-ba-1", "5515 22nd Ave NW", "Ballard", "Seattle", "WA", "Seattle", 910000, "house", 3, 2, 1620, 1926, 84, "low", "low", "strong", "tech,trades", 6.2, "Craftsman a few blocks from the main avenue."),
    ("sea-ba-2", "2030 NW 56th St", "Ballard", "Seattle", "WA", "Seattle", 620000, "apartment", 2, 2, 990, 2019, 88, "low", "low", "strong", "tech", 6.0, "New apartment near restaurants and transit."),
    ("sea-ch-1", "410 Broadway E", "Capitol Hill", "Seattle", "WA", "Seattle", 575000, "apartment", 1, 1, 640, 1928, 96, "moderate", "moderate", "strong", "tech,healthcare", 1.4, "Studio-sized one-bedroom in a walkable core."),
    ("sea-fr-1", "3510 Fremont Ave N", "Fremont", "Seattle", "WA", "Seattle", 845000, "house", 3, 2, 1580, 1918, 83, "low", "low", "strong", "tech", 4.1, "House near the water and local shops."),
    ("sea-be-1", "10800 NE 8th St", "Downtown Bellevue", "Bellevue", "WA", "Seattle", 1150000, "house", 4, 3, 2600, 2006, 52, "low", "low", "strong", "tech", 10.4, "Large house with a garage near offices."),
    ("sea-be-2", "500 108th Ave NE", "Crossroads", "Bellevue", "WA", "Seattle", 690000, "apartment", 2, 2, 1120, 2012, 64, "low", "moderate", "strong", "tech,healthcare", 9.8, "Apartment tower a drive from downtown Seattle."),
]

_AMENITY_MILES = {
    "aus-hp-1": (0.3, 0.2, 1.1, 0.2, 0.5, 0.4, 0.6, 1.4),
    "aus-hp-2": (0.2, 0.4, 0.6, 0.3, 0.8, 0.3, 0.5, 1.6),
    "aus-sc-1": (0.4, 0.7, 0.5, 0.1, 1.2, 0.1, 1.1, 0.8),
    "aus-sc-2": (0.6, 0.9, 0.4, 0.2, 1.4, 0.2, 1.0, 0.9),
    "aus-rr-1": (1.4, 0.8, 2.2, 1.6, 0.9, 1.5, 1.8, 2.5),
    "aus-rr-2": (0.9, 1.1, 1.4, 0.8, 1.2, 0.7, 2.0, 3.0),
    "den-hl-1": (0.4, 0.3, 0.7, 0.3, 0.6, 0.4, 0.9, 1.1),
    "den-hl-2": (0.3, 0.5, 0.4, 0.2, 0.8, 0.3, 1.0, 1.3),
    "den-ch-1": (0.2, 0.4, 0.3, 0.1, 0.7, 0.2, 0.4, 1.8),
    "den-ch-2": (0.3, 0.5, 0.6, 0.2, 0.5, 0.3, 0.6, 1.5),
    "den-au-1": (1.2, 0.9, 1.8, 1.4, 0.7, 1.1, 2.2, 2.4),
    "den-au-2": (0.8, 1.3, 1.1, 0.9, 1.0, 0.6, 1.7, 2.8),
    "chi-lp-1": (0.3, 0.2, 0.8, 0.3, 0.4, 0.4, 0.7, 0.5),
    "chi-lp-2": (0.2, 0.3, 0.5, 0.2, 0.6, 0.3, 0.5, 0.4),
    "chi-ls-1": (0.2, 0.4, 0.6, 0.2, 0.5, 0.2, 0.8, 1.2),
    "chi-ls-2": (0.4, 0.3, 0.9, 0.4, 0.6, 0.5, 0.7, 1.0),
    "chi-ev-1": (0.6, 0.4, 1.2, 0.7, 0.3, 0.8, 0.5, 0.9),
    "chi-ev-2": (0.3, 0.5, 0.8, 0.2, 0.6, 0.3, 0.4, 1.1),
    "sea-ba-1": (0.4, 0.3, 0.7, 0.3, 0.5, 0.4, 0.8, 0.6),
    "sea-ba-2": (0.3, 0.4, 0.5, 0.2, 0.7, 0.2, 0.6, 0.8),
    "sea-ch-1": (0.2, 0.3, 0.4, 0.1, 0.8, 0.1, 0.5, 1.4),
    "sea-fr-1": (0.3, 0.2, 0.8, 0.3, 0.6, 0.4, 0.9, 0.3),
    "sea-be-1": (1.1, 0.8, 1.4, 0.9, 1.3, 0.7, 1.6, 2.2),
    "sea-be-2": (0.4, 0.7, 0.5, 0.3, 1.1, 0.4, 1.2, 1.9),
}

_SERVICE_MILES = {
    "aus-hp-1": (2.4, 0.8, 0.3, 0.4, 0.7, 0.5),
    "aus-hp-2": (2.6, 1.0, 0.4, 0.2, 0.9, 0.4),
    "aus-sc-1": (1.8, 0.6, 0.5, 0.2, 1.1, 0.3),
    "aus-sc-2": (2.0, 0.7, 0.8, 0.3, 1.3, 0.4),
    "aus-rr-1": (3.5, 1.6, 1.2, 4.0, 1.1, 1.4),
    "aus-rr-2": (4.2, 1.1, 0.6, 2.8, 0.8, 0.9),
    "den-hl-1": (2.2, 0.9, 0.4, 0.5, 0.6, 0.4),
    "den-hl-2": (2.4, 0.7, 0.3, 0.4, 0.8, 0.3),
    "den-ch-1": (1.2, 0.5, 0.3, 0.2, 0.9, 0.3),
    "den-ch-2": (1.4, 0.6, 0.4, 0.3, 0.7, 0.4),
    "den-au-1": (2.8, 1.5, 1.1, 3.2, 1.0, 1.3),
    "den-au-2": (3.4, 1.2, 0.7, 2.5, 0.9, 0.8),
    "chi-lp-1": (1.6, 0.7, 0.4, 0.3, 0.5, 0.4),
    "chi-lp-2": (1.5, 0.6, 0.3, 0.2, 0.6, 0.3),
    "chi-ls-1": (2.1, 0.8, 0.4, 0.3, 0.5, 0.4),
    "chi-ls-2": (2.3, 0.9, 0.5, 0.4, 0.6, 0.5),
    "chi-ev-1": (1.8, 0.9, 0.5, 0.4, 0.4, 0.6),
    "chi-ev-2": (1.4, 0.6, 0.3, 0.2, 0.7, 0.3),
    "sea-ba-1": (2.5, 0.8, 0.4, 0.3, 0.6, 0.5),
    "sea-ba-2": (2.6, 0.7, 0.3, 0.2, 0.8, 0.4),
    "sea-ch-1": (1.3, 0.5, 0.3, 0.1, 0.9, 0.3),
    "sea-fr-1": (2.0, 0.8, 0.4, 0.5, 0.6, 0.4),
    "sea-be-1": (1.6, 1.1, 0.8, 1.4, 1.2, 0.7),
    "sea-be-2": (1.8, 0.9, 0.4, 0.6, 1.0, 0.4),
}


def _listing_from_row(row):
    (
        id_,
        address,
        neighborhood,
        city,
        state,
        metro,
        price,
        type_,
        beds,
        baths,
        sqft,
        year,
        walk,
        crime,
        pollution,
        job_market,
        industries,
        downtown_miles,
        blurb,
    ) = row
    amenities = dict(zip(AMENITIES, _AMENITY_MILES[id_]))
    services = dict(zip(SERVICES, _SERVICE_MILES[id_]))
    return {
        "id": id_,
        "address": address,
        "neighborhood": neighborhood,
        "city": city,
        "state": state,
        "metro": metro,
        "price": price,
        "type": type_,
        "beds": beds,
        "baths": baths,
        "sqft": sqft,
        "year": year,
        "walk_score": walk,
        "crime": crime,
        "pollution": pollution,
        "job_market": job_market,
        "industries": industries.split(","),
        "downtown_miles": downtown_miles,
        "blurb": blurb,
        "amenities": amenities,
        "services": services,
    }


LISTINGS = [_listing_from_row(row) for row in _ROWS]
BY_ID = {item["id"]: item for item in LISTINGS}


def get_listing(listing_id):
    """Return one catalog home, or None."""
    return BY_ID.get(listing_id)


def all_cities():
    """Unique city names in catalog order."""
    seen = []
    for item in LISTINGS:
        if item["city"] not in seen:
            seen.append(item["city"])
    return seen


def location_choices():
    """Labels a person can type: cities and neighborhood, city pairs."""
    choices = []
    seen = set()
    for item in LISTINGS:
        for label in (item["city"], f"{item['neighborhood']}, {item['city']}"):
            if label not in seen:
                seen.add(label)
                choices.append(label)
    return choices
