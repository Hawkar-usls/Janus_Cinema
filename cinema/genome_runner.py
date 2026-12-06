"""Build first cultural genome from immutable prior receipts, no admission."""
import base64,json,os
from urllib.error import HTTPError
from cinema.spiral_runner import blob,call
from cinema.genome import build,propose,home_gate,retina_gate,digest
REPO="Hawkar-usls/Janus_Cinema"
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    h=os.environ["GITHUB_SHA"];token=os.environ["CINEMA_WRITE_TOKEN"]
    a=json.loads(blob(REPO,h,"receipts/R11_RASHOMON.json","3d7f031b340ffc4a2583facc1defffb0cf2c4519dfdc42437ddec9b0092232fe"))
    b=json.loads(blob(REPO,h,"receipts/R13_SEVEN_SAMURAI.json","451a234069f1eff14fd11052e16975392d7294be8b01dd809e76db4d026bbba2"))
    g=build(a,b)
    doc={"schema":"janus.cinema.genome.receipt.v1","genome":g,"composition":propose(g,["evidence_gate","budgeted_team"]),"home":home_gate({}),"retina":retina_gate({}),"paid_budget":0,"native_training":False,"independent_snap":False}
    doc["receipt_sha256"]=digest(doc)
    path="genome/"+g["genome_sha256"]+".json"
    try:old=json.loads(blob(REPO,call(REPO+"/git/ref/heads/main")["object"]["sha"],path))
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    if old is not None:
        if old!=doc:raise ValueError("genome conflict")
        print("ALREADY_ARCHIVED",path);return
    raw=(json.dumps(doc,indent=2,ensure_ascii=False)+"\n").encode()
    result=call(REPO+"/contents/"+path,"PUT",{"branch":"main","message":"CINEMA R1.4 immutable genome candidate","content":base64.b64encode(raw).decode()},token)
    print("GENOME_ARCHIVED",path,result["commit"]["sha"])
if __name__=="__main__":main()
