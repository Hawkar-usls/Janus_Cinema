"""Cloud-only bridge. Verify immutable Git object IDs, compile proposals, publish bounded state."""
import base64,hashlib,json,os,re,subprocess
from pathlib import Path
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import quote
from urllib.error import HTTPError
from cinema.spiral import validate,next_film,digest
REPO="Hawkar-usls/Janus_Cinema"; API="https://api.github.com/repos/"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def call(path,method="GET",body=None,token=None):
    headers={"User-Agent":"JANUS-CINEMA-SPIRAL","Accept":"application/vnd.github+json"}
    if method=="GET" and path.startswith(REPO+"/"):
        token=token or os.environ.get("CINEMA_WRITE_TOKEN")
        headers["Cache-Control"]="no-cache"
    if token:headers["Authorization"]="Bearer "+token
    if body is not None:headers["Content-Type"]="application/json"
    with build_opener(NoRedirect()).open(Request(API+path,headers=headers,method=method,data=json.dumps(body).encode() if body is not None else None),timeout=30) as r:raw=r.read(2000001)
    if len(raw)>2000000:raise ValueError("response bound")
    return json.loads(raw)
def blob(repo,commit,path,expected=None):
    d=call(repo+"/contents/"+quote(path,safe="/")+"?ref="+commit)
    raw=base64.b64decode(d["content"],validate=False)
    fn=hashlib.sha256 if len(commit)==64 else hashlib.sha1
    got=fn(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if got!=d["sha"] or d["path"]!=path or (expected is not None and expected!=got):raise ValueError("blob identity")
    return raw
def main():
    head=os.environ["GITHUB_SHA"]
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main" or not re.fullmatch("[a-f0-9]{64}",head):raise ValueError("runtime scope")
    p=json.loads(blob(REPO,head,".janus/CINEMA_SPIRAL.json"));c=p["catalog_pin"]
    cat=json.loads(blob(c["repository"],c["commit"],c["path"]))
    rows=cat["films"]
    if len(rows)!=c["count"]:raise ValueError("catalog count")
    tree=call(REPO+"/git/trees/"+head+"?recursive=1")
    if tree.get("truncated"):raise ValueError("truncated")
    paths=sorted(x["path"] for x in tree["tree"] if re.fullmatch(r"reviews/(SOURCE_STUDY|FULL_VIEW)/[0-9]+/[0-9]+\.json",x["path"]) and x["type"]=="blob")
    reviews=[]
    for path in paths:
        r=json.loads(blob(REPO,head,path));expected=f"reviews/{r['mode']}/{r['film_id']}/{r['epoch']}.json"
        if path!=expected:raise ValueError("path identity")
        reviews.append(r)
    validate(rows,reviews)
    pin=p["rubicon"];Path("rubicon.cjs").write_bytes(blob(pin["repository"],pin["commit"],pin["path"],pin["blob"]))
    plans=[]
    for r in reviews:
        a=r["archive"];doc=json.loads(blob(a["repository"],a["commit"],a["path"],a["blob"]))
        if r["film_id"]==2008 and doc.get("id")=="SAMURAI":pass
        elif doc.get("film",{}).get("catalog_id")!=r["film_id"] or doc.get("review",{}).get("epoch")!=r["epoch"]:raise ValueError("archive review mismatch")
        out=subprocess.run(["node","-e","const c=require('./rubicon.cjs');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(c.compileRubicon(d.doc,d.source)))"],input=json.dumps({"doc":doc,"source":a}),text=True,capture_output=True,check=True,timeout=15)
        plan=json.loads(out.stdout)
        plans.append({"film_id":r["film_id"],"epoch":r["epoch"],"mode":r["mode"],"review_sha256":digest(r),"plan":plan})
    state={"schema":"janus.cinema.spiral.state.v1","source_study":next_film(rows,reviews,"SOURCE_STUDY"),"full_view":next_film(rows,reviews,"FULL_VIEW"),"review_count":len(reviews),"rubicon_plans":plans,"native_admission":False,"paid_budget":0,"execution_scope":"ARCHIVE_VALIDATION_AND_PROPOSAL_COMPILATION_ONLY"}
    state["state_sha256"]=digest(state)
    path="state/SPIRAL.json";token=os.environ["CINEMA_WRITE_TOKEN"]
    try:old=call(REPO+"/contents/"+path,token=token)
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    if old:
        raw=base64.b64decode(old["content"])
        if hashlib.sha256(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=old["sha"]:raise ValueError("state blob")
        if json.loads(raw)==state:print("UNCHANGED_STATE");return
    # Do not publish stale review head after a concurrent change.
    current=call(REPO+"/git/ref/heads/main")["object"]["sha"]
    if current!=head:raise ValueError("source head moved")
    body={"message":"CINEMA spiral: refresh derived ledger and Rubicon proposals","branch":"main","content":base64.b64encode((json.dumps(state,indent=2,ensure_ascii=False)+"\n").encode()).decode()}
    if old:body["sha"]=old["sha"]
    result=call(REPO+"/contents/"+path,"PUT",body,token)
    print("STATE_WRITTEN",result["commit"]["sha"],state["state_sha256"])
if __name__=="__main__":main()
