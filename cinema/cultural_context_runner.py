import os,json,base64
from urllib.error import HTTPError
from cinema.spiral_runner import blob,call
from cinema.cultural_context import graph,retrieve
REPO="Hawkar-usls/Janus_Cinema"
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    head=os.environ["GITHUB_SHA"];state=json.loads(blob(REPO,head,"state/SPIRAL.json"));g=graph(state)
    doc={"graph":g,"context_example":retrieve(g,"Memory Cortex",256),"scope":"CULTURAL_MEMORY_PROJECTION_NOT_NATIVE_HRAIN_INVOCATION"}
    path="memory/"+g["graph_sha256"]+".json";token=os.environ["CINEMA_WRITE_TOKEN"]
    try:old=json.loads(blob(REPO,call(REPO+"/git/ref/heads/main")["object"]["sha"],path))
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    if old is not None:
        if old!=doc:raise ValueError("immutable conflict")
        print("ALREADY_ARCHIVED");return
    raw=(json.dumps(doc,indent=2,ensure_ascii=False)+"\n").encode()
    result=call(REPO+"/contents/"+path,"PUT",{"branch":"main","message":"CINEMA R1.5 cultural context graph","content":base64.b64encode(raw).decode()},token)
    print("CONTEXT_ARCHIVED",path,result["commit"]["sha"])
if __name__=="__main__":main()
