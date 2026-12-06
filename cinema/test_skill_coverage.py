import itertools,json,unittest
from cinema.skill_coverage import exact,greedy,synthesize
def a(i,c,*s):return {"id":i,"cost":c,"skills":list(s)}
CAL=[(["a","b"],[a("x",2,"a"),a("y",2,"b"),a("z",3,"a","b")],3),(["a","b","c"],[a("x",2,"a","b"),a("y",3,"a","b","c")],3)]
TEST=[(["a","b","c"],[a("cheap",2,"a","b"),a("whole",4,"a","b","c"),a("tail",3,"c")],4),(["a","b"],[a("a",2,"a"),a("b",2,"b")],4),(["a","b"],[a("x",1,"a")],2),(["x","y","z"],[a("a",2,"x","y"),a("b",2,"y","z"),a("c",3,"x","z")],4),(["a"],[a("x",4,"a")],3),(["a","b","c"],[a("a",1,"a"),a("b",1,"b"),a("c",1,"c"),a("d",4,"a","b","c")],3)]
def oracle(required,agents,budget):
    costs=[]
    for k in range(len(agents)+1):
        for group in itertools.combinations(agents,k):
            c=sum(x["cost"] for x in group);s={v for x in group for v in x["skills"]}
            if c<=budget and set(required)<=s:costs.append(c)
    return min(costs) if costs else None
def score(fn,cases):
    good=holds=regret=0
    for required,agents,budget in cases:
        expected=oracle(required,agents,budget);r=fn(required,agents,budget)
        if r["status"]=="HOLD":holds+=1;good+=expected is None
        else:
            chosen=[x for x in agents if x["id"] in r["team"]];cost=sum(x["cost"] for x in chosen);skills={s for x in chosen for s in x["skills"]}
            assert cost==r["cost"] and cost<=budget and set(required)<=skills and expected is not None
            good+=cost==expected;regret+=cost-expected
    return {"optimal_or_correct_hold":good,"hold":holds,"cost_regret":regret,"total":len(cases)}
def exam():
    methods={"exact":exact,"greedy":greedy};cal={k:score(v,CAL) for k,v in methods.items()};choice=max(cal,key=lambda k:(cal[k]["optimal_or_correct_hold"],-cal[k]["cost_regret"],k=="exact"))
    return {"calibration":cal,"selected":choice,"candidate":score(methods[choice],TEST),"baseline":score(greedy,TEST),"evidence_class":"AUTHORED_SYNTHETIC_HOLDOUT","native_training":False,"independent_snap":False,"gs_delta":None}
class Tests(unittest.TestCase):
    def test_optimal(self):self.assertEqual(score(exact,TEST)["optimal_or_correct_hold"],len(TEST))
    def test_control(self):self.assertLess(score(greedy,TEST)["optimal_or_correct_hold"],len(TEST))
    def test_budget(self):self.assertEqual(exact(["a"],[a("x",3,"a")],2)["status"],"HOLD")
    def test_duplicate(self):
        with self.assertRaises(ValueError):exact(["a"],[a("x",1,"a"),a("x",2,"a")],2)
    def test_synthesis_hold(self):
        reports=[{"root":"same","value":"dispatch","verified":True}]*8
        self.assertEqual(synthesize(["a"],[a("x",1,"a")],1,reports)["status"],"HOLD")
    def test_synthesis_pass(self):
        reports=[{"root":i,"value":"dispatch","verified":True} for i in ("r1","r2")]
        self.assertEqual(synthesize(["a"],[a("x",1,"a")],1,reports)["status"],"COVERED")
    def test_calibration(self):self.assertEqual(exam()["selected"],"exact")
if __name__=="__main__":unittest.main()
