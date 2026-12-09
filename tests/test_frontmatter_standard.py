"""Every skill's frontmatter must be portable: exactly `name` + `description`.

The bundle ships to harnesses that validate frontmatter against a CLOSED field
set (omp's `agent-plugins` provider, strict Agent Skills validators), so a
provenance key like `sources:` or `report_count:` in YAML makes the skill fail to
load there. Provenance lives in a trailing `## Provenance` body section instead
(see `scripts/lint_skills.py:parse_provenance`).

This is the regression gate for that contract. Stdlib only — no PyYAML in CI, so
the scalar checks below re-implement the strict-YAML failures that matter:
an unquoted value containing `: ` (read as a nested mapping), an unclosed quote,
a comment marker (` #`) in an unquoted scalar, and a block key / list item that
our lenient regex parser would silently drop.
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(REPO, "skills")

ALLOWED_KEYS = {"name", "description"}
# Keys that used to live in frontmatter and must never come back.
BANNED_KEYS = {"sources", "report_count", "curation", "version", "triggers"}
MAX_DESC = 1024

KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
# YAML indicators that turn a plain scalar into something else when unquoted.
INDICATORS = set("-?:,[]{}#&*!|>'\"%@`")


def skill_dirs():
    return sorted(
        os.path.join(SKILLS_DIR, d)
        for d in os.listdir(SKILLS_DIR)
        if os.path.isfile(os.path.join(SKILLS_DIR, d, "SKILL.md"))
    )


def split_frontmatter_lines(raw):
    """Return (frontmatter_lines, error_or_None)."""
    if not raw.startswith("---"):
        return [], "file must start with '---'"
    lines = raw.split("\n")
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], None
    return [], "frontmatter opened with '---' but never closed"


def unquote(value):
    """Return (inner_value, quoted) for a single-line YAML scalar."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1], True
    return value, False


def scalar_errors(key, value):
    """Strict-YAML problems with one `key: value` frontmatter line."""
    errs = []
    if not value:
        return [f"`{key}` has an empty value"]
    inner, quoted = unquote(value)
    if quoted:
        if value[0] in inner:
            errs.append(f"`{key}` is quoted with {value[0]} but contains an unescaped "
                        f"{value[0]} inside the value")
        return errs
    if value[0] in INDICATORS:
        errs.append(f"`{key}` starts with the YAML indicator {value[0]!r} — quote the value")
    if ": " in value:
        errs.append(f"`{key}` is unquoted and contains ': ' — quote the value "
                    "(strict YAML parsers read it as a nested mapping)")
    if " #" in value:
        errs.append(f"`{key}` is unquoted and contains ' #' — quote the value "
                    "(strict YAML parsers read it as a comment)")
    return errs


class FrontmatterStandardTests(unittest.TestCase):
    def test_bundle_is_not_empty(self):
        self.assertGreater(len(skill_dirs()), 0)

    def test_frontmatter_is_name_and_description_only(self):
        for skill_dir in skill_dirs():
            name = os.path.basename(skill_dir)
            with self.subTest(skill=name):
                with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as fh:
                    raw = fh.read()
                fm_lines, err = split_frontmatter_lines(raw)
                self.assertIsNone(err, f"{name}: {err}")

                keys = []
                for line in fm_lines:
                    if not line.strip() or line.lstrip().startswith("#"):
                        continue
                    m = KEY_RE.match(line)
                    self.assertIsNotNone(
                        m, f"{name}: stray frontmatter line {line!r} — frontmatter must be "
                           "flat `key: value` lines")
                    keys.append(m.group(1))

                self.assertEqual(set(keys), ALLOWED_KEYS,
                                 f"{name}: frontmatter keys {sorted(set(keys))} != "
                                 f"{sorted(ALLOWED_KEYS)}")
                banned = BANNED_KEYS & set(keys)
                self.assertEqual(banned, set(),
                                 f"{name}: provenance keys {sorted(banned)} must live in the "
                                 "trailing `## Provenance` body section, not frontmatter")

    def test_frontmatter_scalars_are_strict_yaml_safe(self):
        for skill_dir in skill_dirs():
            name = os.path.basename(skill_dir)
            with self.subTest(skill=name):
                with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as fh:
                    raw = fh.read()
                fm_lines, err = split_frontmatter_lines(raw)
                self.assertIsNone(err, f"{name}: {err}")
                problems = []
                for line in fm_lines:
                    m = KEY_RE.match(line)
                    if not m:
                        continue
                    problems += scalar_errors(m.group(1), m.group(2).strip())
                self.assertEqual(problems, [], f"{name}: {problems}")

    def test_description_fits_the_1024_char_cap(self):
        for skill_dir in skill_dirs():
            name = os.path.basename(skill_dir)
            with self.subTest(skill=name):
                with open(os.path.join(skill_dir, "SKILL.md"), encoding="utf-8") as fh:
                    raw = fh.read()
                fm_lines, err = split_frontmatter_lines(raw)
                self.assertIsNone(err, f"{name}: {err}")
                desc = ""
                for line in fm_lines:
                    m = KEY_RE.match(line)
                    if m and m.group(1) == "description":
                        desc = unquote(m.group(2).strip())[0]
                self.assertTrue(desc, f"{name}: missing `description`")
                self.assertLessEqual(
                    len(desc), MAX_DESC,
                    f"{name}: description is {len(desc)} chars > {MAX_DESC} "
                    "(Codex and strict Agent Skills loaders reject it)")

    def test_scalar_error_detector_catches_the_known_failure_modes(self):
        self.assertTrue(scalar_errors("description", "Hunting skill: use when hunting"))
        self.assertTrue(scalar_errors("description", '"unterminated'))
        self.assertTrue(scalar_errors("description", "value # trailing comment"))
        self.assertTrue(scalar_errors("description", "- not a scalar"))
        self.assertEqual(scalar_errors("description", '"Hunting skill: use when hunting"'), [])
        self.assertEqual(scalar_errors("description", "Hunting skill for xss"), [])


if __name__ == "__main__":
    unittest.main()
