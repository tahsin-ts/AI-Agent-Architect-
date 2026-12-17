"""12 checks for Q2-Q4. Run: python3 test_validate.py"""
import unittest
from netcfg import ConfigError, parse, diff, acl_entries, first_match
from site47 import RUNNING, IPAM, A, B, C
from mock_model import (MockConfigModel, with_, GUEST_BAD, GUEST_OK,
                        PORTS)
from validate import check, risk
from pipeline import run_intent

rules = lambda f: sorted({r for r, s, m in f})
quiet = lambda m: None

class Parse(unittest.TestCase):
    def test_01_stanzas_and_acl(self):
        cfg = parse(RUNNING)
        self.assertEqual(len(cfg), 11)
        self.assertEqual(len(acl_entries(cfg, "POS-IN")), 2)
    def test_02_duplicate_stanza_rejected(self):
        with self.assertRaises(ConfigError):
            parse("vlan 10\nvlan 10\n")
    def test_03_diff_lists_changed_only(self):
        d = diff(parse(RUNNING), parse(with_(PORTS)))
        self.assertEqual(list(d), [f"interface Gi1/0/{p}"
                                   for p in (20, 21, 22)])
    def test_04_first_match_and_implicit_deny(self):
        e = acl_entries(parse(RUNNING), "POS-IN")
        self.assertEqual(first_match(e, "tcp", "10.47.120.7",
                         "10.200.5.9", 443), ("permit", 10))
        self.assertEqual(first_match([], "tcp", "1.1.1.1",
                         "2.2.2.2", 22), ("deny", "implicit"))

class Gate(unittest.TestCase):
    def test_05_doing_nothing_fails_intent(self):
        self.assertEqual(rules(check(RUNNING, RUNNING, B, IPAM)[1]),
                         ["INTENT"])
    def test_06_bad_guest_config(self):
        f = check(RUNNING, with_(GUEST_BAD + PORTS), A, IPAM)[1]
        self.assertEqual(rules(f), ["ACL_FINAL_DENY", "ACL_SHADOW",
                                    "INTENT", "IP_CONFLICT"])
    def test_07_good_guest_is_medium(self):
        ch, f = check(RUNNING, with_(GUEST_OK + PORTS), A, IPAM)
        self.assertEqual((f, risk(ch)[1]), ([], "MEDIUM"))
    def test_08_out_of_scope_hostname(self):
        cand = RUNNING.replace("br47-sw1", "br47-sw1-new")
        self.assertEqual(rules(check(RUNNING, cand, C, IPAM)[1]),
                         ["OUT_OF_SCOPE"])
    def test_09_unknown_stanza_rejected(self):
        f = check(RUNNING, with_("snmp-server community x\n"), B,
                  IPAM)[1]
        self.assertIn("SYNTAX", rules(f))

class Loop(unittest.TestCase):
    def setUp(self):
        self.m = MockConfigModel()
        self.r = {it["id"]: run_intent(it, self.m, RUNNING, IPAM,
                                       log=quiet) for it in (A, B, C)}
    def test_10_a_ready_after_two(self):
        self.assertEqual((self.r["A"]["verdict"],
                          self.r["A"]["attempts"]), ("ready", 2))
    def test_11_b_low_first_time(self):
        self.assertEqual(self.r["B"]["risk"][1], "LOW")
        self.assertEqual(self.r["B"]["attempts"], 1)
    def test_12_c_escalates_no_progress(self):
        self.assertEqual((self.r["C"]["verdict"], self.r["C"]["why"]),
                         ("escalate", "no progress"))

if __name__ == "__main__":
    import runner, sys
    runner.run(sys.modules[__name__])
