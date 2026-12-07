"""Fair bounded acquisition queue; metadata and content digests, never claims a review."""
import base64,hashlib,json,os,re,time
from html.parser import HTMLParser
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from cinema.spiral_runner import call,blob,REPO
from cinema.spiral import digest,validate_catalog
HOST="https://www.janusfilms.com";UA="JANUS-Cinema-Source-Study";PATH="state/SOURCE_QUEUE.json"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def get(url,limit):
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":UA}),timeout=15) as r:
        raw=r.read(limit+1)
        if len(raw)>limit:raise ValueError("body bound")
        return raw
class Titles(HTMLParser):
    def __init__(self):super().__init__();self.active=False;self.title=[]
    def handle_starttag(self,tag,attrs):
        if tag=="title":self.active=True
    def handle_endtag(self,tag):
        if tag=="title":self.active=False
    def handle_data(self,data):
        if self.active:self.title.append(data)
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main" or os.environ.get("GITHUB_RUN_ATTEMPT")!="1":raise ValueError("scope")
    token=os.environ["CINEMA_WRITE_TOKEN"];head=call(REPO+"/git/ref/heads/main")["object"]["sha"]
    p=json.loads(blob(REPO,head,".janus/CINEMA_SPIRAL.json"))["catalog_pin"];rows=json.loads(blob(p["repository"],p["commit"],p["path"]))["films"];ids=validate_catalog(rows)
    if len(ids)!=p["count"]:raise ValueError("catalog")
    try:
        old=call(REPO+"/contents/"+PATH+"?ref="+head,token=token);raw=base64.b64decode(old["content"]);state=json.loads(raw)
        if hashlib.sha256(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=old["sha"]:raise ValueError("state pin")
        prev=state.pop("state_sha256")
        if digest(state)!=prev or state["catalog_pin"]!=p:raise ValueError("state digest")
    except HTTPError as e:
        if e.code!=404:raise
        old=None;state={"schema":"janus.cinema.source_queue.v1","catalog_pin":p,"records":{},"last_run":None}
    records=state["records"]
    if any(int(k) not in ids for k in records):raise ValueError("unknown record")
    if state["last_run"]==os.environ["GITHUB_RUN_ID"]:return
    robot=RobotFileParser()
    try:robot.parse(get(HOST+"/robots.txt",65536).decode("utf-8",errors="replace").splitlines())
    except HTTPError as e:
        if e.code==404:robot.parse(["User-agent: *","Disallow:"])
        else:raise
    pending=[r for r in rows if records.get(str(r["id"]),{}).get("state")!="SOURCE_FETCHED"]
    pending.sort(key=lambda r:(records.get(str(r["id"]),{}).get("attempts",0),r["id"]))
    batch=[]
    for r in pending[:8]:
        key=str(r["id"]);url=HOST+"/films/"+key
        if r["source_url"]!=url:raise ValueError("catalog URL")
        attempt=records.get(key,{}).get("attempts",0)+1
        rec={"film_id":r["id"],"source_url":url,"attempts":attempt,"state":"HOLD","full_film_viewed":False,"native_review":False}
        if not robot.can_fetch(UA,url):rec["reason"]="ROBOTS_DENIED"
        else:
            try:
                raw=get(url,524288);p2=Titles();p2.feed(raw.decode("utf-8",errors="replace"));title=" ".join(" ".join(p2.title).split())
                if not title or "janus films" not in title.casefold():raise ValueError("page identity")
                rec.update(state="SOURCE_FETCHED",page_title=title[:300],source_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),scope="SOURCE_ACQUISITION_ONLY")
            except (OSError,ValueError) as e:rec["reason"]=type(e).__name__+(":"+str(e.code) if isinstance(e,HTTPError) else "")
            time.sleep(1)
        records[key]=rec;batch.append(rec)
    state.update(last_run=os.environ["GITHUB_RUN_ID"],catalog_count=len(ids),source_fetched=sum(r["state"]=="SOURCE_FETCHED" for r in records.values()),last_batch=batch,scope="ACQUISITION_ONLY__NOT_SEMANTIC_REVIEW__NO_FULL_VIEW",paid_budget=0)
    state["state_sha256"]=digest(state);body={"message":"CINEMA fair source queue checkpoint","branch":"main","content":base64.b64encode((json.dumps(state,ensure_ascii=False,separators=(",",":"))+"\n").encode()).decode()}
    if old:body["sha"]=old["sha"]
    result=call(REPO+"/contents/"+PATH,"PUT",body,token)
    print("SOURCE_QUEUE",json.dumps({"source_fetched":state["source_fetched"],"catalog_count":len(ids),"batch":batch,"commit":result["commit"]["sha"]}))
if __name__=="__main__":main()
