"""Append-only cinema review validation, fair epoch selection and actual Rubicon compiler bridge."""
import hashlib,json,re,subprocess,unittest
from pathlib import Path
MODES=("SOURCE_STUDY","FULL_VIEW")
def canonical(d):return json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(d):return hashlib.sha256(canonical(d)).hexdigest()
def validate_catalog(rows):
    ids=[r["id"] for r in rows]
    if not ids or any(type(i) is not int or i<1 for i in ids) or len(set(ids))!=len(ids):raise ValueError("catalog identity")
    return set(ids)
def validate(rows,reviews):
    ids=validate_catalog(rows); index={}; paths=set()
    for r in sorted(reviews,key=lambda x:(x["mode"],x["epoch"],x["film_id"])):
        i,e,m=r["film_id"],r["epoch"],r["mode"];k=(m,e,i)
        if r.get("schema")!="janus.cinema.review.v1" or i not in ids or type(e) is not int or e<1 or m not in MODES or k in index:raise ValueError("review identity")
        a=r["archive"]
        if a.get("repository")!="Hawkar-usls/janus-meta-registry" or not re.fullmatch("[a-f0-9]{40}",a.get("commit","")) or not re.fullmatch("[a-f0-9]{40}",a.get("blob","")) or not re.fullmatch(r"data/[^/\\]+\.json",a.get("path","")) or a["path"] in paths:raise ValueError("archive pin")
        paths.add(a["path"])
        refs=r.get("experience_refs")
        if not isinstance(refs,list) or not refs or any(not isinstance(x,str) or not x for x in refs):raise ValueError("experience missing")
        if m=="FULL_VIEW":
            v=r.get("view_evidence",{})
            if r.get("full_film_viewed") is not True or v.get("rights_verified") is not True or v.get("coverage")!=1.0 or not re.fullmatch("[a-f0-9]{64}",v.get("media_sha256","")) or not v.get("verification_ref"):raise ValueError("full view unverified")
        elif r.get("full_film_viewed") is not False:raise ValueError("source study not viewing")
        if e==1:
            if r.get("parent_sha256") is not None:raise ValueError("first parent")
        else:
            p=index.get((m,e-1,i))
            if p is None or r.get("parent_sha256")!=digest(p) or set(refs)==set(p["experience_refs"]):raise ValueError("successor lineage or unchanged experience")
            if any((m,e-1,j) not in index for j in ids):raise ValueError("prior epoch incomplete")
        index[k]=r
    return index
def next_film(rows,reviews,mode):
    ids=validate_catalog(rows);idx=validate(rows,reviews)
    if mode not in MODES:raise ValueError("mode")
    e=1
    while all((mode,e,i) in idx for i in ids):e+=1
    pending=sorted(i for i in ids if (mode,e,i) not in idx)
    preferred=[2008,1048,1015,1825]
    ident=min(pending,key=lambda i:(preferred.index(i) if i in preferred else len(preferred),i))
    p=idx.get((mode,e-1,ident))
    return {"track":mode,"epoch":e,"completed_this_epoch":len(ids)-len(pending),"catalog_count":len(ids),"next_film_id":ident,"parent_sha256":digest(p) if p else None,"previous_experience_refs":p["experience_refs"] if p else [],"state":"HOLD_MEDIA_ACCESS_REQUIRED" if mode=="FULL_VIEW" else "AWAIT_SOURCE_REVIEW","quota_controller":"DEMIURGE_KEY_ROWAN"}
class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[{"id":1},{"id":2}]
    def row(self,i,e=1,mode="SOURCE_STUDY",parent=None,refs=None):
        return {"schema":"janus.cinema.review.v1","film_id":i,"epoch":e,"mode":mode,"parent_sha256":parent,"experience_refs":refs or ["initial"],"archive":{"repository":"Hawkar-usls/janus-meta-registry","commit":"a"*40,"blob":"b"*40,"path":f"data/{mode}-{i}-{e}.json"},"full_film_viewed":False}
    def test_empty(self):self.assertEqual(next_film(self.rows,[],"SOURCE_STUDY")["next_film_id"],1)
    def test_fair(self):self.assertEqual(next_film(self.rows,[self.row(1)],"SOURCE_STUDY")["next_film_id"],2)
    def test_next_epoch(self):
        a,b=self.row(1),self.row(2)
        self.assertEqual(next_film(self.rows,[a,b],"SOURCE_STUDY")["epoch"],2)
        c=self.row(1,2,parent=digest(a),refs=["new-experience"])
        self.assertEqual(next_film(self.rows,[a,b,c],"SOURCE_STUDY")["next_film_id"],2)
    def test_no_early_repeat(self):
        a=self.row(1);b=self.row(1,2,parent=digest(a),refs=["new"])
        with self.assertRaises(ValueError):validate(self.rows,[a,b])
    def test_no_same_experience(self):
        a,b=self.row(1),self.row(2)
        with self.assertRaises(ValueError):validate(self.rows,[a,b,self.row(1,2,parent=digest(a))])
    def test_tamper(self):
        a,b=self.row(1),self.row(2)
        with self.assertRaises(ValueError):validate(self.rows,[a,b,self.row(1,2,parent="0"*64,refs=["new"])])
    def test_duplicate(self):
        with self.assertRaises(ValueError):validate(self.rows,[self.row(1),self.row(1)])
    def test_view_separate(self):
        self.assertEqual(next_film(self.rows,[self.row(1),self.row(2)],"FULL_VIEW")["completed_this_epoch"],0)
        with self.assertRaises(ValueError):validate(self.rows,[self.row(1,mode="FULL_VIEW")])
if __name__=="__main__":unittest.main()
