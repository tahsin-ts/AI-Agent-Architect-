"""6 checks for the Step 5.7 alternative. python3 test_templates.py"""
import unittest
from netcfg import parse
from site47 import RUNNING, IPAM, A, B, C, P, R, D
from templates import MockSlotModel, render
from validate import check

def errors(it):
    cand = render(RUNNING, MockSlotModel().pick(it))
    return [f for f in check(RUNNING, cand, it, IPAM)[1]
            if f[1] == "ERROR"], cand

class Templates(unittest.TestCase):
    def test_01_guest_segment_passes_gate(self):
        self.assertEqual(errors(A)[0], [])
    def test_02_permit_goes_before_final_deny(self):
        acl = parse(errors(B)[1])["ip access-list POS-IN"]
        self.assertEqual(acl[-1], "20 deny ip any any")
        self.assertTrue(acl[1].startswith("15 permit"))
    def test_03_qos_leaves_management_alone(self):
        err, cand = errors(C)
        self.assertEqual(err, [])
        self.assertEqual(parse(cand)["interface Vlan10"],
                         parse(RUNNING)["interface Vlan10"])
    def test_04_port_and_route_pass(self):
        self.assertEqual(errors(P)[0] + errors(R)[0], [])
    def test_05_no_template_for_rate_limit(self):
        self.assertIsNone(MockSlotModel().pick(D))
    def test_06_unknown_template_refused(self):
        with self.assertRaises(KeyError):
            render(RUNNING, ("delete_all", {}))

if __name__ == "__main__":
    import runner, sys
    runner.run(sys.modules[__name__])
