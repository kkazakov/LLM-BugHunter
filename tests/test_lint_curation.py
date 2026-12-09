"""`curation: uncited` is the grounding state for a hunt-* class whose technique
is never disclosed on its own, so `report_count` cannot be satisfied (#312).

The state must be explicit and mutually exclusive with a count: a class that
declares both is asserting a corpus and denying one at the same time. Any other
`curation` value is a typo that would silently restore the old behavior, so it
fails closed here.

Provenance lives in the trailing `## Provenance` body section, so these tests
drive `parse_provenance` on a body and assert that only the FINAL section counts
— prose that mentions `sources:` earlier in a skill cannot satisfy the gate.
"""
import importlib.util
import os
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LS = os.path.join(_REPO, "scripts", "lint_skills.py")
_spec = importlib.util.spec_from_file_location("lint_skills", _LS)
lint_skills = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lint_skills)

SOURCES = "github, hackerone_public"


def body(**bullets):
    lines = ["# Skill", "", "## Provenance", ""]
    lines += [f"- {k}: {v}" for k, v in bullets.items()]
    return "\n".join(lines) + "\n"


class GroundingCurationTests(unittest.TestCase):
    def grounding(self, name, **bullets):
        return lint_skills.grounding_errors(name, lint_skills.parse_provenance(body(**bullets)))

    def test_uncited_class_needs_no_count(self):
        self.assertEqual(
            self.grounding("hunt-ntlm-info", sources=SOURCES, curation="uncited"),
            [],
        )

    def test_uncited_class_must_not_also_assert_a_count(self):
        errors = self.grounding(
            "hunt-misc", sources=SOURCES, curation="uncited", report_count="225"
        )
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("conflict", errors[0])
        self.assertIn("report_count: 225", errors[0])

    def test_unknown_curation_state_fails_closed(self):
        errors = self.grounding(
            "hunt-misc", sources=SOURCES, curation="unverified", report_count="225"
        )
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("not a known state", errors[0])

    def test_counted_class_still_requires_an_integer_count(self):
        self.assertEqual(self.grounding("hunt-xss", sources=SOURCES, report_count="29"), [])
        self.assertIn(
            "non-negative integer",
            " ".join(self.grounding("hunt-xss", sources=SOURCES, report_count="many")),
        )

    def test_hunt_class_with_neither_state_is_still_an_error(self):
        errors = self.grounding("hunt-xss", sources=SOURCES)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("missing `report_count`", errors[0])

    def test_curation_is_not_required_for_non_hunt_skills(self):
        self.assertEqual(self.grounding("osint-methodology", sources=SOURCES), [])

    def test_sources_are_required_even_when_uncited(self):
        errors = self.grounding("hunt-misc", curation="uncited")
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("missing `sources`", errors[0])

    def test_provenance_mentioned_outside_the_final_section_does_not_count(self):
        text = (
            "# Skill\n\n"
            "Example frontmatter from an older bundle:\n\n"
            "```yaml\nsources: community\nreport_count: 12\n```\n\n"
            "## Provenance\n\n"
            "- sources: github, hackerone_public\n"
            "- report_count: 29\n"
        )
        self.assertEqual(
            lint_skills.parse_provenance(text),
            {"sources": "github, hackerone_public", "report_count": "29"},
        )

    def test_only_the_last_provenance_section_wins(self):
        text = (
            "## Provenance\n\n- sources: stale\n- report_count: 1\n\n"
            "## Provenance\n\n- sources: fresh\n"
        )
        self.assertEqual(lint_skills.parse_provenance(text), {"sources": "fresh"})

    def test_body_without_a_provenance_section_declares_nothing(self):
        self.assertEqual(lint_skills.parse_provenance("# Skill\n\nNo provenance here.\n"), {})


if __name__ == "__main__":
    unittest.main()
