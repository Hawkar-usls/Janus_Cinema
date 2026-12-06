"""Single-film R1.3 bounded archive relay, real compiler, reviewed template exam."""
import base64,json,os,re
from urllib.error import HTTPError
from cinema.spiral_runner import call,blob,main as refresh
from cinema.spiral import digest
from cinema.test_skill_coverage import exam
REPO="Hawkar-usls/Janus_Cinema";REG="Hawkar-usls/janus-meta-registry";ARCH="data/CINEMA_SEVEN_SAMURAI_E1.json";REVIEW="reviews/SOURCE_STUDY/1015/1.json";RESULT="receipts/R13_SEVEN_SAMURAI.json"
def head(repo):return call(repo+"/git/ref/heads/main")["object"]["sha"]
def create(path,doc,token):
    raw=(json.dumps(doc,indent=2,ensure_ascii=False)+"\n").encode()
    return call(REPO+"/contents/"+path,"PUT",{"branch":"main","message":"CINEMA R1.3 "+path,"content":base64.b64encode(raw).decode()},token)["commit"]["sha"]
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    token=os.environ["CINEMA_WRITE_TOKEN"];h=head(REPO)
    try:old=json.loads(blob(REPO,h,RESULT))
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    if old:print("ALREADY_DELIVERED");return
    rh="88f1172f4823e3a68f090357bbff010c47a866c7" # verified immutable archive from automatic registry relay
    try:archive=call(REG+"/contents/"+ARCH+"?ref="+rh)
    except HTTPError as e:
        if e.code==404:print("HOLD_ARCHIVE_PENDING");return
        raise
    if archive["sha"]!="6bd2b0760c72cdd01afe0cfeeb095b55a295972c":raise ValueError("archive blob pin")
    doc=json.loads(blob(REG,rh,ARCH,archive["sha"]))
    if doc.get("id")!="CINEMA_SEVEN_SAMURAI_E1" or doc.get("film",{}).get("catalog_id")!=1015 or not doc.get("archivist_receipt") or doc["review"]["full_film_viewed"] is not False:raise ValueError("archive identity")
    try:review=json.loads(blob(REPO,h,REVIEW))
    except HTTPError as e:
        if e.code!=404:raise
        review=None
    if review is None:
        state=json.loads(blob(REPO,h,"state/SPIRAL.json"));v=dict(state);oldhash=v.pop("state_sha256")
        if digest(v)!=oldhash or state["source_study"]["next_film_id"]!=1015 or state["source_study"]["epoch"]!=1 or doc["review"]["experience_refs"]!=["spiral:"+oldhash]:raise ValueError("projector mismatch")
        review={"schema":"janus.cinema.review.v1","film_id":1015,"epoch":1,"mode":"SOURCE_STUDY","parent_sha256":None,"experience_refs":doc["review"]["experience_refs"],"archive":{"repository":REG,"commit":rh,"path":ARCH,"blob":archive["sha"]},"origin":"AUTOMATIC_ARCHIVE_PULL__REVIEWED_RULE","full_film_viewed":False}
        h=create(REVIEW,review,token)
    elif review["archive"]["blob"]!=archive["sha"]:raise ValueError("archive conflict")
    # Recover from completed review creation or another harmless head advance.
    h=head(REPO)
    live=json.loads(blob(REPO,h,REVIEW))
    if digest(live)!=digest(review):raise ValueError("review changed")
    os.environ["GITHUB_SHA"]=h
    refresh()
    h=head(REPO);state=json.loads(blob(REPO,h,"state/SPIRAL.json"))
    plans=[x for x in state["rubicon_plans"] if x["film_id"]==1015 and x["epoch"]==1 and x["mode"]=="SOURCE_STUDY"]
    if len(plans)!=1 or plans[0]["plan"]["status"]!="COMPILED_PROPOSALS":raise ValueError("RUBICON HOLD")
    candidates=plans[0]["plan"]["candidates"]
    if len(candidates)!=1 or candidates[0]["mechanism_id"]!="CINEMA_SEVEN_SAMURAI_E1.SKILL_COVERAGE" or candidates[0]["template"]!="cost-risk-routing":raise ValueError("template not admitted")
    result={"schema":"janus.cinema.r13.result.v1","archive":review["archive"],"archivist_receipt":doc["archivist_receipt"],"review_sha256":digest(review),"rubicon_proposal":candidates[0],"materializer":"REVIEWED_AUTHORED_TEMPLATE__NOT_AUTONOMOUS_CODE_GENERATION","mechanism":"cinema/skill_coverage.py","cross_film":"RASHOMON gating before skill coverage","exam":exam(),"state_sha256":state["state_sha256"],"native_admission":False,"paid_budget":0,"run_id":os.environ["GITHUB_RUN_ID"]}
    result["receipt_sha256"]=digest(result)
    print("DELIVERED",create(RESULT,result,token))
if __name__=="__main__":main()
