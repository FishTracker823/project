"""Catalog filters and the keep-or-drop session, without a model call."""

import os
import unittest

os.environ["PORCHLIGHT_DISABLE_LLM"] = "1"

from app.filters import detail_sequence, filter_ids, resolve_location  # noqa: E402
from app.llm import text_is_grounded  # noqa: E402
from app.session import SearchSession  # noqa: E402


class FilterTests(unittest.TestCase):
    def test_sequence_keeps_spec_order(self):
        sequence = detail_sequence(["crime", "walkability", "amenities"])
        self.assertEqual(sequence, ["amenities", "price", "crime", "walkability"])

    def test_price_still_runs_when_it_was_not_picked(self):
        self.assertEqual(detail_sequence(["crime"]), ["price", "crime"])

    def test_austin_amenity_distance(self):
        location = resolve_location("Austin")
        matched = filter_ids(
            {"amenities": {"names": ["grocery", "park", "cafe"], "max_miles": 0.5}},
            _ids(location),
        )
        self.assertEqual(matched, ["aus-hp-1", "aus-hp-2"])

    def test_capitol_hill_needs_a_city(self):
        with self.assertRaises(Exception):
            resolve_location("Capitol Hill")
        found = resolve_location("Capitol Hill, Seattle")
        self.assertEqual(found["city"], "Seattle")

    def test_grounding_rejects_new_numbers(self):
        allowed = "Walk score 91 and grocery 0.2 mi"
        self.assertTrue(text_is_grounded("Walk score 91, grocery 0.2 mi.", allowed))
        self.assertFalse(text_is_grounded("About 9.9 miles from downtown.", allowed))


class SessionTests(unittest.TestCase):
    def test_keep_loop_then_choose(self):
        session = SearchSession()
        session.set_priorities(["amenities", "crime"])
        session.set_location("Austin")
        session.submit_detail({"names": ["grocery", "park", "cafe"], "max_miles": 0.5})
        self.assertEqual(session.stage, "confirm")
        session.confirm_distance(False)
        self.assertEqual(session.stage, "collect")
        session.submit_detail({"names": ["grocery", "park", "cafe"], "max_miles": 0.5})
        session.confirm_distance(True)
        self.assertEqual([card["id"] for card in session.view()["results"]], ["aus-hp-1", "aus-hp-2"])
        session.keep(["aus-hp-2"])
        self.assertEqual(session.sequence[session.index], "price")
        session.submit_detail({"min": 0, "max": 500000, "type": "apartment"})
        self.assertEqual([card["id"] for card in session.cards], ["aus-hp-2"])
        session.keep(["aus-hp-2"])
        session.submit_detail({"max_level": "low"})
        session.keep(["aus-hp-2"])
        self.assertEqual(session.stage, "review")
        session.keep(["aus-hp-2"])
        self.assertEqual(session.stage, "choose")
        session.choose("aus-hp-2")
        self.assertEqual(session.stage, "done")
        self.assertEqual(session.chosen_id, "aus-hp-2")

    def test_empty_list_suggests_round_rock_first(self):
        session = SearchSession()
        session.set_priorities(["walkability"])
        session.set_location("Austin")
        session.submit_detail({"min": 0, "max": 320000, "type": "either"})
        self.assertEqual(session.stage, "results")
        self.assertEqual(session.cards, [])
        self.assertEqual(session.view()["suggestions"][0]["label"], "Round Rock")
        session.relocate("Round Rock")
        self.assertEqual(session.stage, "choose")
        self.assertIn("aus-rr-2", [card["id"] for card in session.cards])


def _ids(location):
    from app.filters import ids_for_location

    return ids_for_location(location)


if __name__ == "__main__":
    unittest.main()
