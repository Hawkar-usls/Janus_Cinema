"""Absolute Cinema coverage projector; never upgrades source study to full intellectual cycle."""
import json,base64,os,re,unittest
from urllib.error import HTTPError
from cinema.spiral import digest,validate_catalog
from cinema.spiral_runner import call,blob,REPO
STAGES=("BEETLE","RETINA","SAMURAI","TACHYON","MEMORY_CORTEX","RUBICON","AUTODIDACT","SNAP","NIMB")
def project(rows,queue,spiral):
    ids=validate_catalog(rows);records=queue.get("records",{});plans=spiral.get("rubicon_plans",[])
    by_id={}
    for p in plans:
        if p["film_id"] not in ids:raise ValueError("unknown film")
        if p["epoch"]==1 and p["mode"]=="SOURCE_STUDY":by_id[p["film_id"]]=p
    result=[]
    for r in rows:
        i=r["id"];q=records.get(str(i),{});p=by_id.get(i);s={k:"PENDING" for k in STAGES}
        if q.get("state")=="SOURCE_FETCHED":s["BEETLE"]="SOURCE_FETCHED"
        elif q:s["BEETLE"]="HOLD_SOURCE"
        s["RETINA"]="HOLD_LAWFUL_FULL_MEDIA"
        if p:
            s["BEETLE"]="SOURCE_STUDY_ARCHIVED"
            s["SAMURAI"]="PARTIAL_SOURCE_STUDY"
            s["TACHYON"]="UNVERIFIED_CAUSAL_ANALYSIS"
            s["MEMORY_CORTEX"]="PARTIAL_BILINGUAL_ARCHIVE"
            s["RUBICON"]="PROPOSAL_ONLY" if p["plan"]["status"]=="COMPILED_PROPOSALS" else "HOLD_PROPOSAL"
            s["NIMB"]="PARTIAL_REVIEW_LINEAGE"
        result.append({"film_id":i,"title":r["title"],"stages":s,"full_cycle_complete":False,"source_review_sha256":p["review_sha256"] if p else None})
    return {"schema":"janus.cinema.absolute.coverage.v1","catalog_count":len(ids),"source_fetched":sum(records.get(str(i),{}).get("state")=="SOURCE_FETCHED" for i in ids),"source_studies":len(by_id),"full_view_verified":spiral["full_view"]["completed_this_epoch"] if spiral["full_view"]["epoch"]==1 else len(ids),"full_intellectual_cycles":0,"full_epoch":1,"next_full_epoch_allowed":False,"stage_counts":{k:{v:sum(x["stages"][k]==v for x in result) for v in sorted({x["stages"][k] for x in result})} for k in STAGES},"films":result,"scope":"CONSERVATIVE_PROJECTION__NO_FULL_STAGE_ADMISSION_IMPLEMENTED"}
def checked(d,key):
    h=d.pop(key)
    if digest(d)!=h:raise ValueError("digest")
    d[key]=h
    return d
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    token=os.environ["CINEMA_WRITE_TOKEN"];head=call(REPO+"/git/ref/heads/main")["object"]["sha"]
    spec=json.loads(blob(REPO,head,".janus/ABSOLUTE_CINEMA.json"));p=spec["catalog"];rows=json.loads(blob(p["repository"],p["commit"],p["path"]))["films"]
    if len(rows)!=p["count"]:raise ValueError("catalog count")
    s=checked(json.loads(blob(REPO,head,"state/SPIRAL.json")),"state_sha256")
    try:q=checked(json.loads(blob(REPO,head,"state/SOURCE_QUEUE.json")),"state_sha256")
    except HTTPError as e:
        if e.code!=404:raise
        q={"records":{}}
    d=project(rows,q,s);d["source_head"]=head;d["state_sha256"]=digest(d)
    path="state/ABSOLUTE_CINEMA.json"
    try:
        old=call(REPO+"/contents/"+path+"?ref="+head,token=token)
        prev=json.loads(blob(REPO,head,path,old["sha"]))
        if all(prev.get(k)==v for k,v in d.items() if k not in ("source_head","state_sha256")):print("UNCHANGED");return
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    body={"message":"ABSOLUTE CINEMA coverage checkpoint","branch":"main","content":base64.b64encode((json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n").encode()).decode()}
    if old:body["sha"]=old["sha"]
    if call(REPO+"/git/ref/heads/main")["object"]["sha"]!=head:raise ValueError("stale source head")
    r=call(REPO+"/contents/"+path,"PUT",body,token);print("COVERAGE",json.dumps({k:v for k,v in d.items() if k!="films"}),r["commit"]["sha"])
class Tests(unittest.TestCase):
    def test_no_fake_complete(self):
        q={"records":{"1":{"state":"SOURCE_FETCHED"}}};s={"full_view":{"epoch":1,"completed_this_epoch":0},"rubicon_plans":[{"film_id":1,"epoch":1,"mode":"SOURCE_STUDY","review_sha256":"a"*64,"plan":{"status":"COMPILED_PROPOSALS"}}]}
        d=project([{"id":1,"title":"a"},{"id":2,"title":"b"}],q,s)
        self.assertEqual(d["source_studies"],1);self.assertEqual(d["full_intellectual_cycles"],0);self.assertFalse(d["next_full_epoch_allowed"]);self.assertEqual(d["films"][0]["stages"]["RUBICON"],"PROPOSAL_ONLY")
    def test_no_source_no_review(self):
        d=project([{"id":1,"title":"a"}],{"records":{}},{"full_view":{"epoch":1,"completed_this_epoch":0},"rubicon_plans":[]})
        self.assertEqual(d["films"][0]["stages"]["BEETLE"],"PENDING")
if __name__=="__main__":main()
