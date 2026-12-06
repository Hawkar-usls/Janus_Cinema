"""R1.5 cultural context graph. Source-pinned records, never a native training claim."""
import json,hashlib,unittest,re
from cinema.spiral import digest
def graph(state):
    d=dict(state);h=d.pop("state_sha256",None)
    if h!=digest(d):raise ValueError("spiral hash")
    nodes=[];seen=set()
    for entry in state["rubicon_plans"]:
        p=entry["plan"]
        if p["status"]!="COMPILED_PROPOSALS":continue
        for c in p["candidates"]:
            key=c["key"]
            if key in seen:raise ValueError("duplicate")
            seen.add(key)
            node={"id":key,"film_id":entry["film_id"],"epoch":entry["epoch"],"review_sha256":entry["review_sha256"],"source":p["source"],"organ":c["organ"],"hypothesis":c["hypothesis"],"exam":c["exam"],"authority":"PROPOSAL_ONLY"}
            node["node_sha256"]=digest(node);nodes.append(node)
    nodes.sort(key=lambda n:n["id"])
    links=[{"from":a["id"],"to":b["id"],"relation":"SHARED_TARGET_NOT_EQUIVALENT"} for i,a in enumerate(nodes) for b in nodes[i+1:] if a["film_id"]!=b["film_id"] and a["organ"]==b["organ"]]
    g={"schema":"janus.cinema.context_graph.v1","source_state_sha256":h,"nodes":nodes,"links":links,"native_admission":False}
    g["graph_sha256"]=digest(g);return g
def retrieve(g,organ,budget=256):
    if type(budget) is not int or not 64<=budget<=4096:raise ValueError("budget")
    if digest({k:v for k,v in g.items() if k!="graph_sha256"})!=g["graph_sha256"]:raise ValueError("graph hash")
    out=[];used=0
    for n in sorted(g["nodes"],key=lambda x:(-x["epoch"],x["id"])):
        if n["organ"]!=organ:continue
        text=n["hypothesis"]["en"];cost=len(text.encode("utf-8"))
        if cost+used<=budget:
            out.append({"text":text,"node_sha256":n["node_sha256"],"film_id":n["film_id"],"authority":"PROPOSAL_ONLY"});used+=cost
    return {"fragments":out,"content_bytes":used,"content_budget":budget,"format_overhead_not_in_budget":True,"source_graph_sha256":g["graph_sha256"],"native_call":False}
class Tests(unittest.TestCase):
    def sample(self):
        state={"rubicon_plans":[{"film_id":i,"epoch":1,"review_sha256":"a"*64,"plan":{"status":"COMPILED_PROPOSALS","source":{"blob":"b"*40},"candidates":[{"key":str(i),"organ":"Memory Cortex","hypothesis":{"en":"Keep records."},"exam":{"en":"Check history."}}]}} for i in (1,2)]}
        state["state_sha256"]=digest(state);return state
    def test_graph(self):
        g=graph(self.sample());self.assertEqual(len(g["nodes"]),2);self.assertEqual(len(g["links"]),1)
    def test_retrieve(self):
        r=retrieve(graph(self.sample()),"Memory Cortex",64);self.assertEqual(len(r["fragments"]),2);self.assertLessEqual(r["content_bytes"],64)
    def test_tamper(self):
        d=self.sample();d["rubicon_plans"]=[]
        with self.assertRaises(ValueError):graph(d)
    def test_no_authority(self):
        g=graph(self.sample());self.assertFalse(g["native_admission"]);self.assertTrue(all(n["authority"]=="PROPOSAL_ONLY" for n in g["nodes"]))
if __name__=="__main__":unittest.main()
