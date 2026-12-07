"""Pull external Gemini drafts and compile bounded RUBICON proposals. Never counts as a film review."""
import base64,json,os,re,subprocess
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,build_opener,HTTPRedirectHandler
from cinema.spiral_runner import call,blob,REPO
from cinema.spiral import digest
REG="Hawkar-usls/janus-meta-registry"
ORIGIN="Hawkar-usls/Janus-Demiurge"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def large_tree(repo,h,recursive=False):
    if repo not in (REG,REPO,ORIGIN) or not re.fullmatch("(?:[a-f0-9]{40}|[a-f0-9]{64})",h):raise ValueError("tree scope")
    url="https://api.github.com/repos/"+repo+"/git/trees/"+h+("?recursive=1" if recursive else "")
    with build_opener(NoRedirect()).open(Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"JANUS-CINEMA-R22"}),timeout=25) as r:raw=r.read(16000001)
    if len(raw)>16000000:raise ValueError("tree bound")
    return json.loads(raw)
def tree(repo,h):
    d=large_tree(repo,h)
    if d.get("truncated"):raise ValueError("incomplete tree")
    return d["tree"]
def compile_doc(doc,pin):
    r=subprocess.run(["node","-e","const c=require('./rubicon.cjs');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(c.compileRubicon(d.doc,d.pin)))"],input=json.dumps({"doc":doc,"pin":pin}),text=True,capture_output=True,check=True,timeout=15)
    return json.loads(r.stdout)
def checked(doc,i):
    a=doc["archivist_receipt"];raw=json.loads(blob(ORIGIN,a["commit"],a["path"],a["blob"]));d=dict(raw);h=d.pop("receipt_sha256")
    if a["repository"]!=ORIGIN or h!=digest(d) or h!=a["receipt_sha256"] or d.get("status")!="DRAFT_READY_FOR_SEMANTIC_REVIEW" or d["film_id"]!=i or d["paid_budget"]!=0 or d["provider_calls"]!=1 or d["free_gate"]["billing_enabled"] is not False:raise ValueError("external receipt")
    original=dict(doc);original.pop("archivist_receipt");original["status"]=d["document"]["status"]
    if original!=d["document"] or doc["film"]["catalog_id"]!=i or doc["review"]["full_film_viewed"] is not False or doc["status"]!="EXTERNAL_DRAFT_ARCHIVED__SEMANTIC_HOLD":raise ValueError("draft mismatch")
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    token=os.environ["CINEMA_WRITE_TOKEN"];head=call(REPO+"/git/ref/heads/main")["object"]["sha"]
    p=json.loads(blob(REPO,head,".janus/CINEMA_SPIRAL.json"));c=p["catalog_pin"];ids={r["id"] for r in json.loads(blob(c["repository"],c["commit"],c["path"]))["films"]};assert len(ids)==1202
    pin=p["rubicon"];Path("rubicon.cjs").write_bytes(blob(pin["repository"],pin["commit"],pin["path"],pin["blob"]))
    # Real compiler smoke test on synthetic data only.
    fixture={"id":"CINEMA_TEST","janus_optional_analogies":{"status":"PROPOSED_NOT_IMPLEMENTED","entries":[{"id":"TEST","target":"Memory Cortex","ru":"Тестовая гипотеза","en":"Test hypothesis","test":{"ru":"Контроль","en":"Control"}}]}}
    assert compile_doc(fixture,{"repository":REG,"commit":"a"*40,"blob":"b"*40,"path":"data/TEST.json"})["status"]=="COMPILED_PROPOSALS"
    rh=call(REG+"/git/ref/heads/main")["object"]["sha"];rt=call(REG+"/git/commits/"+rh)["tree"]["sha"];dt=[x["sha"] for x in tree(REG,rt) if x["path"]=="data" and x["type"]=="tree"]
    if len(dt)!=1:raise ValueError("registry tree")
    files=[x for x in tree(REG,dt[0]) if x["type"]=="blob" and re.fullmatch(r"CINEMA_GEMINI_[0-9]+_E1\.json",x["path"])]
    if len(files)>len(ids):raise ValueError("catalog bound")
    ct=call(REPO+"/git/commits/"+head)["tree"]["sha"]
    existing=large_tree(REPO,ct,True)
    if existing.get("truncated"):raise ValueError("intake tree incomplete")
    paths={x["path"] for x in existing["tree"] if x["type"]=="blob"}
    done=0
    for f in sorted(files,key=lambda f:int(f["path"].split("_")[2])):
        i=int(f["path"].split("_")[2])
        if i not in ids:raise ValueError("catalog id")
        path="drafts/GEMINI/"+str(i)+"/1.json"
        if path in paths:continue
        try:
            old=json.loads(blob(REPO,call(REPO+"/git/ref/heads/main")["object"]["sha"],path))
            if old["archive"]["blob"]!=f["sha"]:raise ValueError("immutable conflict")
            continue
        except HTTPError as e:
            if e.code!=404:raise
        a={"repository":REG,"commit":rh,"path":"data/"+f["path"],"blob":f["sha"]};doc=json.loads(blob(REG,rh,a["path"],a["blob"]));checked(doc,i)
        plan=compile_doc(doc,a)
        d={"schema":"janus.cinema.gemini.intake.v1","film_id":i,"epoch":1,"archive":a,"external_receipt":doc["archivist_receipt"],"rubicon":plan,"status":"PROPOSAL_QUEUE__SEMANTIC_AND_IMPLEMENTATION_HOLD","full_film_viewed":False,"native_training":False,"native_admission":False,"paid_budget":0}
        d["receipt_sha256"]=digest(d);raw=(json.dumps(d,ensure_ascii=False,indent=2)+"\n").encode()
        result=call(REPO+"/contents/"+path,"PUT",{"branch":"main","message":"CINEMA Gemini draft "+str(i)+" Rubicon proposal queue","content":base64.b64encode(raw).decode()},token)
        print("INTAKE",i,result["commit"]["sha"],plan["status"]);done+=1
        if done>=4:break
    print("GEMINI_INTAKE",json.dumps({"archives":len(files),"compiled_new":done,"compiler_smoke":True,"native_admission":False}))
if __name__=="__main__":main()
