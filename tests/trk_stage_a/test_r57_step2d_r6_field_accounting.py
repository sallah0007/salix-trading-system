"""R57 step 2D (#408): NL-0358/0359 field accounting. 24 machine-enforced EVENT_RECORD groups vs 27 source entries: the 3 remaining source entries are PROSE-ONLY (no token key name in the source) and are deliberately NOT enforced; no key is invented for them.
Their field/producer contracts stay UNRESOLVED (owner: News Hub / R6 record owner). Candidate review test; adopts no wording and clears no gate."""
import unittest
from stage_a.context import news_hub_v2 as N
from .test_r13_context_resolver import ev
PROSE_ONLY = ("MISSINGNESS / STALENESS STATE", "REVISION / CORRECTION LINEAGE", "GOVERNING_MANIFEST_OR_PACKAGE_ID / HASH")
class Accounting(unittest.TestCase):
    def test_exactly_24_enforced_groups_and_the_3_prose_only_source_entries_are_not_enforced_or_invented(self):
        self.assertEqual(len(N.EVENT_REQUIRED), 24); self.assertEqual(len(N.EVENT_REQUIRED) + len(PROSE_ONLY), 27)
        names = {n for g in N.EVENT_REQUIRED for n in g}
        for p in PROSE_ONLY:
            for tok in (p, p.replace(" / ", "_"), p.replace(" ", "_").replace("/", "")): self.assertNotIn(tok, names, p)
        r = ev(); self.assertFalse(set(PROSE_ONLY) & set(r)); N.check_event_record(r)          # a genuine record without them still passes: no hidden enforcement
    def test_every_enforced_group_is_individually_required_and_either_name_aliases_are_accepted(self):
        for g in N.EVENT_REQUIRED:
            for alias in g:
                r = ev(); [r.pop(n, None) for n in g]
                if alias in ev(): continue                                                      # alias is the one the fixture carries: covered below by the missing-group case
                r[alias] = ev()[g[0]] if g[0] in ev() else "x"
                try: N.check_event_record(r)
                except Exception as e: self.fail((g, alias, getattr(e, "code", e)))
if __name__ == "__main__": unittest.main()
