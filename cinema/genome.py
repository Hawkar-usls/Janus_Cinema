"""R1.4 cultural genome: immutable lineage, measured utility, bounded composition."""
import hashlib,json,re,unittest
from cinema.rashomon import resolve
from cinema.skill_coverage import exact
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def build(rashomon,seven,previous=None):
    if rashomon.get("schema")!="janus.cinema.r11.result.v1" or seven.get("schema")!="janus.cinema.r13.result.v1":raise ValueError("receipt schema")
    r=dict(seven);h=r.pop("receipt_sha256",None)
    if h!=digest(r):raise ValueError("seven receipt hash")
    e=rashomon["mechanism_exam"];s=seven["exam"]
    for exam in (e,s):
        if exam.get("native_training") is not False or exam.get("independent_snap") is not False:raise ValueError("unexpected evidence class")
    if previous is not None:
        if previous.get("genome_sha256")!=digest({k:v for k,v in previous.items() if k!="genome_sha256"}):raise ValueError("parent genome")
    nodes=[{"id":"RASHOMON","film_id":1048,"receipt_sha256":digest(rashomon),"capabilities":["evidence_gate"],"observed":{"wrong_before":e["baseline"]["wrong"],"wrong_after":e["candidate"]["wrong"],"abstain_after":e["candidate"]["abstain"],"total":e["candidate"]["total"]}},{"id":"SKILL_COVERAGE","film_id":1015,"receipt_sha256":h,"capabilities":["budgeted_team"],"observed":{"optimal_before":s["baseline"]["optimal_or_correct_hold"],"optimal_after":s["candidate"]["optimal_or_correct_hold"],"total":s["candidate"]["total"]}}]
    g={"schema":"janus.cinema.genome.v1","parent_sha256":None if previous is None else previous["genome_sha256"],"nodes":nodes,"evidence_class":"SYNTHETIC_CANDIDATE_ONLY","native_admission":False,"gs_delta":None}
    g["genome_sha256"]=digest(g);return g
def propose(genome,required):
    # Typed composition search over verified local primitives; never execute arbitrary model text.
    if genome.get("genome_sha256")!=digest({k:v for k,v in genome.items() if k!="genome_sha256"}):raise ValueError("genome hash")
    if not isinstance(required,list) or len(set(required))!=len(required) or not set(required)<={"evidence_gate","budgeted_team"}:raise ValueError("capability")
    order=[x["id"] for x in genome["nodes"] if set(x["capabilities"])&set(required)]
    return {"schema":"janus.cinema.composition.v1","genome_sha256":genome["genome_sha256"],"operations":order,"status":"CANDIDATE","forecast":{"kind":"HEURISTIC_NOT_CALIBRATED","expected_benefit":"reduce false dispatch and meet budget" if len(order)==2 else "single capability","probability":None},"native_admission":False}
def run(plan,inputs):
    ops=plan.get("operations")
    if ops not in (["RASHOMON"],["SKILL_COVERAGE"],["RASHOMON","SKILL_COVERAGE"]):raise ValueError("operation allowlist")
    if "RASHOMON" in ops:
        r=resolve(inputs["reports"])
        if ops==["RASHOMON"]:return r
        if r["status"]!="SUPPORTED_CANDIDATE" or r["value"]!="dispatch":return {"status":"HOLD","reason":"EVIDENCE_GATE"}
    return exact(inputs["required"],inputs["agents"],inputs["budget"])
def retina_gate(manifest):
    # This checks metadata only: verified rights and actual coverage remain external evidence.
    if not isinstance(manifest,dict) or manifest.get("rights_verified") is not True or not manifest.get("rights_receipt") or not re.fullmatch("[a-f0-9]{64}",str(manifest.get("media_sha256",""))):return "HOLD_MEDIA_RIGHTS_OR_IDENTITY"
    return "HOLD_ACTUAL_MEDIA_COVERAGE_VERIFIER_REQUIRED"
def home_gate(evidence):
    # No runtime admission from self-reported flags.
    return {"status":"HOLD","required":["independent SNAP receipt with authenticated source","retention and transfer exam","HOME runtime actuator receipt"],"native_admission":False,"gs_delta":None}
class Tests(unittest.TestCase):
    def setUp(self):
        self.g={"nodes":[{"id":"RASHOMON","capabilities":["evidence_gate"]},{"id":"SKILL_COVERAGE","capabilities":["budgeted_team"]}]};self.g["genome_sha256"]=digest(self.g)
        self.p=propose(self.g,["budgeted_team","evidence_gate"])
        self.inputs={"required":["x"],"agents":[{"id":"a","cost":1,"skills":["x"]}],"budget":1,"reports":[{"root":"a","value":"dispatch","verified":True},{"root":"b","value":"dispatch","verified":True}]}
    def test_order(self):self.assertEqual(self.p["operations"],["RASHOMON","SKILL_COVERAGE"])
    def test_run(self):self.assertEqual(run(self.p,self.inputs)["status"],"COVERED")
    def test_hold(self):
        self.inputs["reports"]*=0;self.assertEqual(run(self.p,self.inputs)["status"],"HOLD")
    def test_unknown(self):
        with self.assertRaises(ValueError):run({"operations":["shell"]},self.inputs)
    def test_tamper(self):
        self.g["nodes"]=[] 
        with self.assertRaises(ValueError):propose(self.g,["evidence_gate"])
    def test_retina(self):self.assertEqual(retina_gate({}),"HOLD_MEDIA_RIGHTS_OR_IDENTITY")
    def test_home(self):self.assertFalse(home_gate({"independent_snap":True})["native_admission"])
if __name__=="__main__":unittest.main()
