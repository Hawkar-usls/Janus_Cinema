"""Pull central receipts without sharing provider credentials or cross-repository write tokens."""
import hashlib,json,os,re,base64
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from cinema.test_rashomon import exam
REPO="Hawkar-usls/Janus_Cinema"
SRC="https://raw.githubusercontent.com/Hawkar-usls/Janus-Demiurge/janus/key-observation-history/key-history/metabolism/cinema-r11-1048.json"
DEST="https://api.github.com/repos/"+REPO+"/contents/receipts/R11_RASHOMON.json"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def canon(d):return json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def verify(r):
    d=dict(r);digest=d.pop("receipt_sha256",None)
    if hashlib.sha256(canon(d)).hexdigest()!=digest or d.get("schema")!="janus.key.cinema.r11.receipt.v1" or d.get("film",{}).get("id")!=1048 or d.get("paid_budget")!=0 or d.get("provider_calls")!=0:raise ValueError("receipt identity")
    return digest
def request(url,method="GET",body=None,token=None):
    headers={"User-Agent":"JANUS-CINEMA-R1.1","Accept":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    if body:headers["Content-Type"]="application/json"
    with build_opener(NoRedirect()).open(Request(url,method=method,data=canon(body) if body else None,headers=headers),timeout=20) as f:
        raw=f.read(600001)
    if len(raw)>600000:raise ValueError("bound")
    return json.loads(raw)
def main():
    if os.environ.get("GITHUB_REPOSITORY")!=REPO or os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("scope")
    token=os.environ["CINEMA_WRITE_TOKEN"]
    try:r=request(SRC)
    except HTTPError as e:
        if e.code==404:print("HOLD_CENTRAL_RECEIPT_PENDING");return
        raise
    digest=verify(r)
    doc={"schema":"janus.cinema.r11.result.v1","source_url":SRC,"source_receipt_sha256":digest,"receipt":r,"mechanism_exam":exam(),"relay":"AUTOMATIC_PULL","native_admission":False}
    try:old=request(DEST,token=token)
    except HTTPError as e:
        if e.code!=404:raise
        old=None
    if old:
        raw=base64.b64decode(old["content"])
        oid=hashlib.sha256(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        if oid!=old["sha"]:raise ValueError("blob mismatch")
        if json.loads(raw)["source_receipt_sha256"]!=digest:raise ValueError("immutable receipt conflict")
        print("ALREADY_DELIVERED");return
    payload=base64.b64encode(json.dumps(doc,indent=2,ensure_ascii=False).encode()+b"\n").decode()
    result=request(DEST,"PUT",{"message":"CINEMA R1.1 automatic KEY receipt and mechanism exam","content":payload,"branch":"main"},token)
    commit=result["commit"]["sha"]
    if not re.fullmatch("[0-9a-f]{64}",commit):raise ValueError("sha256 receipt missing")
    print("DELIVERED "+commit)
if __name__=="__main__":main()
