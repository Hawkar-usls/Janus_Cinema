import unittest,json
from cinema.rashomon import resolve,baseline,score,calibrate
def r(v,root,verified=True):return {"value":v,"root":root,"verified":verified}
CAL=[([r("A","one")],"B"),([r("B","a"),r("B","b")],"B"),([r("A","a"),r("B","b")],"A"),([r("C","a"),r("C","b")],"C")]
# Disjoint authored synthetic fixtures, not independent empirical evidence.
TEST=[([r("X","copy")]*8+[r("Y","real")],"Y"),([r("M","1"),r("M","2")],"M"),([r("N","1"),r("O","1")],"N"),([r("P","1",False),r("P","2",False)],"Q"),([r("Q","3")],"Q"),([r("R","4"),r("R","5"),r("R","6")],"R"),([r("S","7")]*9+[r("T","8"),r("T","9")],"T"),([r("U","1",False),r("V","2"),r("V","3")],"V")]
def exam():
    fit=calibrate(CAL)
    result=score(lambda x:resolve(x,fit["threshold"])["value"],TEST)
    control=score(baseline,TEST)
    return {"evidence_class":"AUTHORED_SYNTHETIC_HELDOUT","calibration":fit,"candidate":result,"baseline":control,"native_training":False,"independent_snap":False,"gs_delta":None}
class Tests(unittest.TestCase):
    def test_repetition(self):self.assertIsNone(resolve([r("A","one")]*100)["value"])
    def test_conflicting_roots(self):self.assertIsNone(resolve([r("A","one"),r("B","one"),r("A","two")])["value"])
    def test_disagreement(self):self.assertIsNone(resolve([r("A","one"),r("A","two"),r("B","three")])["value"])
    def test_unverified(self):self.assertIsNone(resolve([r("A","one",False),r("A","two",False)])["value"])
    def test_consistent(self):self.assertEqual(resolve([r("A","one"),r("A","two")])["value"],"A")
    def test_calibration(self):self.assertEqual(calibrate(CAL)["threshold"],2)
    def test_exam(self):
        e=exam();self.assertEqual(e["candidate"]["wrong"],0);self.assertGreater(e["baseline"]["wrong"],0);self.assertGreater(e["candidate"]["correct"],0)
if __name__=="__main__":
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="exam":print(json.dumps(exam(),indent=2))
    else:unittest.main()
