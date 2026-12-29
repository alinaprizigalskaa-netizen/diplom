import unittest
from ranking import analyze, ranks, delta, sample, small, large, F


class Checks(unittest.TestCase):
    def setUp(self):
        self.f = sample(small)

    def test_score(self):
        r = analyze(self.f)
        self.assertEqual(r["score"], dict(A=F(4,5), B=F(11,15), C=F(1,2), D=F(1,6)))

    def test_extended(self):
        self.assertEqual(analyze(sample(large))["order"][:5], list("BGACE"))

    def test_equal(self):
        self.assertEqual(ranks(dict(A=9,B=9)),dict(A=F(1,2),B=F(1,2)))

    def test_single(self):
        self.assertEqual(analyze(sample(dict(A=small["A"])))["score"], {})

    def test_reset(self):
        self.f[3]["reset"] = "new"
        with self.assertRaisesRegex(ValueError, "reset"):
            analyze(self.f)

    def test_local(self):
        self.assertEqual(delta(["a",50,2500],["b",70,3000]), "restart")

    def test_gap(self):
        self.f[4]["t"] += 16
        with self.assertRaisesRegex(ValueError, "interval"):
            analyze(self.f)

    def test_eviction(self):
        self.f[6]["dealloc"] += 1
        with self.assertRaisesRegex(ValueError, "eviction"):
            analyze(self.f)

    def test_partial(self):
        self.f[1]["complete"] = False
        with self.assertRaisesRegex(ValueError, "incomplete"):
            analyze(self.f)

    def test_idle(self):
        r = analyze(sample(dict(A=([0]*6,0))))
        self.assertIsNone(r["time_coverage"])
        self.assertEqual(r["excluded"]["A"],"idle")

    def test_decrease(self):
        self.f[-1]["rows"]["A"][2] = 0
        self.assertEqual(analyze(self.f)["excluded"]["A"],"decrease")

    def test_new(self):
        f = sample({k:([0]*5+[t],1) for k,t in zip("ABCDEF",[30,25,20,15,10,150])})
        for row in f[:5]:
            del row["rows"]["F"]
        r = analyze(f)
        self.assertEqual(r["excluded"], {"F":"missing"})
        self.assertEqual(r["time_coverage"],0.4)
        self.assertEqual(r["key_coverage"],5/6)

    def test_scope(self):
        self.f[2]["scope"] = "other"
        with self.assertRaisesRegex(ValueError, "scope"):
            analyze(self.f)

    def test_threshold(self):
        self.assertEqual(analyze(self.f)["persistence"]["D"],F(5,6))

    def test_tiebreak(self):
        self.assertEqual(analyze(self.f,(4,4,2))["order"][0],"A")


if __name__ == "__main__":
    unittest.main()
