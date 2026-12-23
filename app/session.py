"""Server-side search session for one person's keep-or-drop loop.

Stages follow the assignment order:
1 priorities, 2 location, 3 per-priority limits and keep/drop,
4 shortlist with every priority, 5 choose or move to a nearby location.
"""

import uuid

from app.catalog import location_choices
from app.filters import (
    PRIORITY_LABELS,
    FilterError,
    build_cards,
    confirm_sentence,
    detail_sequence,
    fallback_note,
    filter_ids,
    ids_for_location,
    normalize_answers,
    resolve_location,
    suggestion_targets,
    summarize_criterion,
)
from app.llm import llm_enabled, narrate

NEEDS_CONFIRM = {"amenities", "services"}

STEP_TITLES = {
    "amenities": "Amenities nearby",
    "services": "Services nearby",
    "price": "Price range",
    "distance": "Distance",
    "walkability": "Walkability",
    "work": "Work prospects",
    "pollution": "Pollution",
    "crime": "Crime",
}


class SearchError(Exception):
    """A request that should be shown to the person using the search."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class SearchSession:
    """One house search, from the first priority through a chosen home."""

    def __init__(self):
        self.id = uuid.uuid4().hex
        self.stage = "priorities"
        self.selected = []
        self.sequence = []
        self.index = 0
        self.location = None
        self.criteria = {}
        self.pending = None
        self.pool_ids = []
        self.match_ids = []
        self.cards = []
        self.suggestions = []
        self.chosen_id = None
        self.message = ""
        self.llm = _empty_llm()

    def view(self):
        """JSON the page renders. Cards already include catalog facts."""
        step = self._step()
        return {
            "id": self.id,
            "stage": self.stage,
            "step": step,
            "lead": self._lead(),
            "selected": list(self.selected),
            "sequence": [
                {"key": key, "label": PRIORITY_LABELS[key], "code": self._code_for(key)}
                for key in self.sequence
            ],
            "location": self.location,
            "summary": self._summary(),
            "message": self.message,
            "form": self._form(),
            "confirm": self._confirm(),
            "results": self.cards if self.stage in {"results", "review", "choose", "done"} else [],
            "suggestions": self.suggestions if self._show_suggestions() else [],
            "chosen_id": self.chosen_id,
            "pool_count": len(self.pool_ids),
            "llm": self.llm,
            "llm_available": llm_enabled(),
            "cities": location_choices(),
            "can_drop": bool(self.criteria),
        }

    def set_priorities(self, priorities):
        """Step 1. Price is inserted later even when it was not selected."""
        self._reset_message()
        try:
            self.sequence = detail_sequence(list(priorities))
        except FilterError as exc:
            raise SearchError(str(exc)) from exc
        self.selected = [key for key in priorities if key in PRIORITY_LABELS and key != "price"]
        self.stage = "location"

    def set_location(self, text):
        """Step 2. The pool becomes every catalog home in that place."""
        self._reset_message()
        try:
            self.location = resolve_location(text)
        except FilterError as exc:
            raise SearchError(str(exc)) from exc
        self.criteria = {}
        self.pending = None
        self.index = 0
        self.chosen_id = None
        self.pool_ids = ids_for_location(self.location)
        self.match_ids = list(self.pool_ids)
        self.cards = []
        self.suggestions = []
        self.llm = _empty_llm()
        if not self.pool_ids:
            raise SearchError("That location has no homes in the catalog.")
        self.stage = "collect"

    def submit_detail(self, answers):
        """Step 3 collect. Amenities and services stop for a distance confirmation."""
        self._reset_message()
        self._require_stage("collect")
        priority = self._current()
        try:
            self.pending = normalize_answers(priority, answers)
        except FilterError as exc:
            raise SearchError(str(exc)) from exc
        if priority in NEEDS_CONFIRM:
            self.stage = "confirm"
            return
        self._run_current()

    def confirm_distance(self, confirmed):
        """Step 3.1.2 / 3.2 confirmation. Declining returns to the form."""
        self._reset_message()
        self._require_stage("confirm")
        if not confirmed:
            self.stage = "collect"
            self.message = "Distance was not confirmed. Adjust it and try again."
            return
        self._run_current()

    def keep(self, keep_ids):
        """Keep a subset of the current results and move to the next priority."""
        self._reset_message()
        self._require_stage("results", "review")
        if self.stage == "review":
            self._keep_review(keep_ids)
            return
        valid = [listing_id for listing_id in keep_ids if listing_id in self.match_ids]
        if not valid:
            raise SearchError("Keep at least one home, or say that none of them work.")
        self.pool_ids = valid
        self._advance()

    def none(self):
        """The person rejected every remaining home. Offer a new location."""
        self._reset_message()
        self._require_stage("results", "review", "choose")
        self.pool_ids = []
        self.match_ids = []
        self.cards = []
        self.message = "Nothing in this list was kept."
        self._enter_relocate()

    def loosen(self):
        """Drop the priority just applied and continue with the previous pool."""
        self._reset_message()
        self._require_stage("results")
        priority = self._current()
        self.criteria.pop(priority, None)
        self.pending = None
        self.message = f"{PRIORITY_LABELS[priority]} was removed from the search."
        self._advance()

    def edit(self):
        """Return to the form for the priority currently on screen."""
        self._reset_message()
        self._require_stage("results", "confirm")
        priority = self._current()
        self.criteria.pop(priority, None)
        self.stage = "collect"

    def review_keep(self, keep_ids):
        """Step 4. The kept homes become the step 5 list."""
        self.keep(keep_ids)

    def choose(self, listing_id):
        """Step 5. End the loop on one home."""
        self._reset_message()
        self._require_stage("choose")
        if listing_id not in self.pool_ids:
            raise SearchError("That home is not on the current list.")
        self.chosen_id = listing_id
        self.cards = [card for card in self.cards if card["id"] == listing_id]
        self.stage = "done"

    def relocate(self, text):
        """Step 5.1 / 5.3. Apply the same limits in a new catalog location."""
        self._reset_message()
        self._require_stage("relocate", "choose", "results")
        try:
            self.location = resolve_location(text)
        except FilterError as exc:
            raise SearchError(str(exc)) from exc
        self.pool_ids = filter_ids(self.criteria, ids_for_location(self.location))
        self.match_ids = list(self.pool_ids)
        if not self.pool_ids:
            self.cards = []
            self.message = f"No homes in {self.location['label']} meet the same priorities."
            self._enter_relocate()
            return
        self._present("all")
        self.stage = "choose"
        self.suggestions = []
        self.message = f"Same priorities, now in {self.location['label']}."

    def drop_last(self):
        """Remove the newest limit and search the current place again."""
        self._reset_message()
        self._require_stage("relocate", "choose")
        if not self.criteria:
            raise SearchError("There is no priority left to drop.")
        priority = next(reversed(self.criteria))
        self.criteria.pop(priority)
        self.pool_ids = filter_ids(self.criteria, ids_for_location(self.location))
        self.match_ids = list(self.pool_ids)
        self.message = f"Dropped {PRIORITY_LABELS[priority]}."
        if not self.pool_ids:
            self.cards = []
            self._enter_relocate()
            return
        self._present("all")
        self.stage = "choose"
        self.suggestions = []

    def _run_current(self):
        priority = self._current()
        self.criteria[priority] = self.pending
        self.match_ids = filter_ids(self.criteria, self.pool_ids)
        self._present(priority)
        self.stage = "results"
        if not self.match_ids:
            self.suggestions = self._build_suggestions()
        else:
            self.suggestions = []

    def _show_suggestions(self):
        if self.stage == "relocate":
            return True
        return self.stage == "results" and not self.cards

    def _advance(self):
        self.index += 1
        self.pending = None
        self.match_ids = []
        if not self.pool_ids:
            self.cards = []
            self._enter_relocate()
            return
        if self.index >= len(self.sequence):
            self._present("all")
            self.stage = "review"
            return
        self.cards = []
        self.llm = _empty_llm()
        self.stage = "collect"

    def _keep_review(self, keep_ids):
        valid = [listing_id for listing_id in keep_ids if listing_id in self.pool_ids]
        if not valid:
            raise SearchError("Keep at least one home, or say that none of them work.")
        self.pool_ids = valid
        self.match_ids = list(valid)
        self.cards = [card for card in self.cards if card["id"] in valid]
        for card in self.cards:
            if not card["note"]:
                card["note"] = fallback_note(card, "all")
        self.stage = "choose"

    def _enter_relocate(self):
        self.stage = "relocate"
        self.suggestions = self._build_suggestions()
        self.llm = _empty_llm()

    def _build_suggestions(self):
        """Nearby places first. Places with no matches sink to the bottom."""
        rows = []
        for rank, target in enumerate(suggestion_targets(self.location)):
            count = len(filter_ids(self.criteria, ids_for_location(target)))
            rows.append({
                "label": target["label"],
                "city": target["city"],
                "neighborhood": target["neighborhood"],
                "count": count,
                "note": _suggestion_note(target["label"], count),
                "rank": rank,
            })
        rows.sort(key=lambda row: (row["count"] == 0, row["rank"]))
        for row in rows:
            del row["rank"]
        return rows

    def _present(self, focus):
        self.cards = build_cards(self.match_ids if focus != "all" else self.pool_ids, self.criteria)
        if focus == "all":
            self.match_ids = list(self.pool_ids)
        result = narrate(
            self.location["label"],
            focus,
            self.criteria.get(focus, self.criteria),
            self.cards,
        )
        for card in self.cards:
            card["note"] = result["notes"].get(card["id"]) or fallback_note(card, focus)
        self.llm = {
            "mode": result["mode"],
            "overview": result["overview"],
            "latency_ms": result["latency_ms"],
            "purpose": result["purpose"],
            "prompt_version": result["prompt_version"],
            "error": result["error"],
        }

    def _current(self):
        if self.index >= len(self.sequence):
            raise SearchError("There is no priority left to answer.")
        return self.sequence[self.index]

    def _require_stage(self, *stages):
        if self.stage not in stages:
            raise SearchError(f"This action is not available during {self.stage}.")

    def _reset_message(self):
        self.message = ""

    def _code_for(self, priority):
        if priority == "amenities":
            return "3.1"
        if priority == "services":
            return "3.2"
        if priority == "price":
            return "3.3"
        extras = [key for key in self.sequence if key not in {"amenities", "services", "price"}]
        return f"3.{4 + extras.index(priority)}"

    def _step(self):
        if self.stage == "priorities":
            return {"code": "1", "title": "What matters in a home?"}
        if self.stage == "location":
            return {"code": "2", "title": "Where should the search start?"}
        if self.stage in {"collect", "confirm", "results"}:
            priority = self._current()
            title = STEP_TITLES[priority]
            if self.stage == "confirm":
                title = "Confirm the distance"
            elif self.stage == "results":
                title = f"Keep or remove · {title}"
            return {"code": self._code_for(priority), "title": title, "priority": priority}
        if self.stage == "review":
            return {"code": "4", "title": "Suggestions with every priority"}
        if self.stage == "relocate":
            return {"code": "5.1", "title": "Nothing left in this location"}
        if self.stage == "choose":
            return {"code": "5", "title": "Choose a home or start somewhere new"}
        return {"code": "5", "title": "You chose a home"}

    def _lead(self):
        if self.stage == "priorities":
            return (
                "Pick the priorities to ask about. Amenities and services are asked first "
                "when you select them. A price range always comes next. Then each remaining "
                "priority, in the order you picked them."
            )
        if self.stage == "location":
            return "Start in one catalog city or neighborhood. Nearby places are offered only if this list runs out."
        if self.stage == "collect":
            return _collect_lead(self._current())
        if self.stage == "confirm":
            return "The search does not run until you confirm this distance."
        if self.stage == "results":
            if not self.cards:
                return "No catalog home in the current pool meets this limit."
            return "These homes meet every limit so far. Keep the ones you want. Remove the rest."
        if self.stage == "review":
            return "Each suggestion lists every priority you kept. Remove any home that should not go forward."
        if self.stage == "relocate":
            return "The same priorities can be applied in a nearby catalog location. You can also drop the last limit."
        if self.stage == "choose":
            return "Choose one home, or start again in a new location with the same priorities."
        return "The search stops here. You can start over with different priorities."

    def _form(self):
        if self.stage != "collect":
            return None
        priority = self._current()
        return {
            "priority": priority,
            "label": PRIORITY_LABELS[priority],
            "answers": self.pending or {},
        }

    def _confirm(self):
        if self.stage != "confirm" or not self.pending:
            return None
        priority = self._current()
        return {"text": confirm_sentence(priority, self.pending), "priority": priority}

    def _summary(self):
        rows = []
        if self.location:
            rows.append({"label": "Location", "value": self.location["label"]})
        for key, criterion in self.criteria.items():
            rows.append({"label": PRIORITY_LABELS[key], "value": summarize_criterion(key, criterion)})
        return rows


def _collect_lead(priority):
    leads = {
        "amenities": "Which amenities need to be near the home? Set the maximum distance, then confirm it.",
        "services": "Which services need to be near the home? Set the maximum distance, then confirm it.",
        "price": "What price range, and should the list be houses, apartments, or either?",
        "distance": "How far from downtown is acceptable? This catalog measures that distance in miles.",
        "walkability": "What is the lowest walk score you will accept?",
        "work": "Which industries should the local job market include, and how strong should that market be?",
        "pollution": "What is the highest pollution level you will accept?",
        "crime": "What is the highest crime level you will accept?",
    }
    return leads[priority]


def _suggestion_note(label, count):
    if count == 1:
        return f"{label} has 1 home that meets the same priorities."
    if count == 0:
        return f"{label} has no home that meets the same priorities."
    return f"{label} has {count} homes that meet the same priorities."


def _empty_llm():
    return {
        "mode": "catalog",
        "overview": "",
        "latency_ms": 0,
        "purpose": "",
        "prompt_version": "",
        "error": "",
    }


SESSIONS = {}


def create_session():
    """Start a new search and keep it in memory."""
    session = SearchSession()
    SESSIONS[session.id] = session
    return session


def get_session(session_id):
    """Return a live search, or raise if this process has forgotten it."""
    session = SESSIONS.get(session_id)
    if session is None:
        raise SearchError("This search is no longer on the server. Start again.", status=404)
    return session
