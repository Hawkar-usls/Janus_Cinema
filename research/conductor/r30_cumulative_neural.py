"""R3.0: G5 -> G6-CINEMA, native RASHOMON source-root reasoning, shadow only."""
import hashlib,json,math,os,random,resource,sys,time
from pathlib import Path
import torch
from peft import PeftModel
from safetensors.torch import load_file
import r28_lapis_specialization as lapis
from tools import essence_v48_recurrent_neural as neural
from tools import essence_v57_functional_lora as oracle
ROOT=Path(os.environ["GITHUB_WORKSPACE"])
CINEMA=ROOT/"cinema-source"
sys.path.insert(0,str(CINEMA))
from cinema.rashomon import resolve
from cinema.spiral import digest as cinema_digest
QUEUE=CINEMA/"state/SOURCE_QUEUE.json"
EXPORT=ROOT/"export/neural_mesh/g5-lapis-48367822088"
RECEIVER=ROOT/"receiver/r29-receiver.json"
OUT=ROOT/"r30-output"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,d):Path(p).write_text(json.dumps(d,sort_keys=True,indent=2)+"\n")
def verify():
    lapis.parent_check()
    e=read(EXPORT/"exam.json");t=read(EXPORT/"training.json");x=read(EXPORT/"export.json");r=read(RECEIVER)
    assert e["status"]=="PASS_SHADOW_PROFILE" and e["full_rollback"] is True
    assert e["profile_gain"]>=3 and e["protected_lost"]==e["profile_lost"]==0
    assert x["source_run"]=="48367822088" and x["source_head"]=="ac938dfb905f7122dab62e5ca08829f48e74a03e"
    assert r["status"]=="PASS_NEURAL_HEREDITY_REPLAY" and r["full_rollback"] is True and r["source_per_task_reproduced"] is True
    assert r["source_run"]==x["source_run"] and r["export_run"]==x["export_run"] and str(r["run_id"])=="48367929143"
    assert r["receiver"]=="Hawkar-usls/Janus_Cinema" and r["lost"]==0 and r["profile_gain"]==e["profile_gain"]
    assert x["candidate_sha256"]==r["candidate_sha256"]==t["candidate_sha256"]==e["candidate_sha256"]==sha(EXPORT/"adapter_model.safetensors")
    assert x["parent_sha256"]==lapis.SHA4 and x["candidate_sha256"]!=lapis.SHA4
    assert e["production_promotion"] is False and r["production_promotion"] is False
    assert set(x["files"])=={"adapter_model.safetensors","adapter_config.json","training.json","exam.json"}
    for name,h in x["files"].items():assert sha(EXPORT/name)==h
    return x,e,r
def rows(split):
    q=read(QUEUE);h=q.pop("state_sha256");assert cinema_digest(q)==h
    records=[r for r in q["records"].values() if r["state"]=="SOURCE_FETCHED" and r["full_film_viewed"] is False and r["native_review"] is False and len(r.get("source_sha256",""))==64]
    records=sorted(records,key=lambda r:r["film_id"])
    assert len(records)>=32 and len({r["source_sha256"] for r in records})==len(records)
    assert len({r["source_sha256"][:12] for r in records})==len(records)
    # Source identities, not individual prompt strings, are held out.
    part=records[:-8] if split=="train" else records[-8:]
    rng=random.Random(30011 if split=="train" else 30071)
    distinct=[(a,b) for i,a in enumerate(part) for b in part[i+1:]]
    rng.shuffle(distinct);same=list(part);rng.shuffle(same)
    n=32 if split=="train" else 12
    assert len(distinct)>=n
    result=[]
    for i in range(n):
        for positive in (False,True):
            a,b=distinct[i] if positive else (same[i%len(same)],same[i%len(same)])
            # Repeated receipts are replay controls, not new observations.
            reports=[{"root":z["source_sha256"],"value":z["state"],"verified":True} for z in (a,b)]
            verdict=resolve(reports,threshold=2)
            answer="SUPPORT" if verdict["status"]=="SUPPORTED_CANDIDATE" else "HOLD"
            assert (answer=="SUPPORT")==positive
            # For duplicate controls vary presentation without inventing source identities.
            # Training controls may repeat, but exam controls are distinguished by actual pair or ordering.
            root1,root2=(z["source_sha256"][:12] for z in (a,b))
            style=i//len(same)
            prompt=(f"CINEMA RASHOMON: two archived page-fetch receipts. "
                    f"Film {a['film_id']} root {root1}; film {b['film_id']} root {root2}. "
                    f"Both say SOURCE_FETCHED. Count distinct evidence roots, not copies. "
                    +("Require two different roots. " if style%2==0 else "At least two independent roots are required. ")
                    +"Return only SUPPORT or HOLD for the acquisition status; not for film interpretation.")
            result.append({"key":f"{split}-{i}-{int(positive)}","prompt":prompt,"answer":answer,"roots":[a["source_sha256"],b["source_sha256"]]})
    rng.shuffle(result)
    assert len({r["prompt"] for r in result})==len(result)
    return result
def load5(train=False):
    tk,base=neural.v46.tokenizer_and_base({})
    base.config.use_cache=not train
    if train:
        base.gradient_checkpointing_enable();base.enable_input_require_grads()
    return tk,PeftModel.from_pretrained(base,str(EXPORT),is_trainable=train).to("cpu")
def protected():
    fresh=lapis.pairs("exam")
    historical=oracle.rows(oracle.LOCK["heldout_seed"],oracle.LOCK["heldout_count"],"heldout")
    old=oracle.legacy()+oracle.frozen_memory(lapis.SOURCE)
    rng=random.Random(2709); graph=[]
    for i in range(12):
        direct=rng.randint(201,399);hop=rng.randint(90,180);second=rng.randint(95,185)
        graph.append({"key":"lapis_graph_"+str(i),"prompt":f"Directed weighted graph: A to C costs {direct}; A to B costs {hop}; B to C costs {second}. What is the shortest route cost from A to C? Return only the integer.","answer":str(min(direct,hop+second))})
    return fresh+historical+old,graph
def train():
    x,e,r=verify(); OUT.mkdir(exist_ok=True)
    cultural=rows("train"); profile=lapis.pairs("train")
    replay=oracle.rows(oracle.LOCK["replay_seed"],oracle.LOCK["replay_count"],"replay")
    old=oracle.legacy()+oracle.frozen_memory(lapis.SOURCE)
    torch.manual_seed(30011);torch.set_num_threads(4);start=time.monotonic()
    tk,m=load5(True);m.train()
    params=[p for n,p in m.named_parameters() if p.requires_grad]
    assert sum(p.numel() for p in params)==270336 and all("lora_" in n for n,p in m.named_parameters() if p.requires_grad)
    opt=torch.optim.AdamW(params,lr=0.00008);losses=[]
    for i in range(160):
        lane=i%5;k=i//5
        row=cultural[2*k+lane] if lane<2 else profile[k%len(profile)] if lane==2 else replay[k%len(replay)] if lane==3 else old[k%len(old)]
        _,ids,labels=neural.input_tokens(tk,row["prompt"],row["answer"])
        opt.zero_grad(set_to_none=True);loss=m(input_ids=ids,attention_mask=torch.ones_like(ids),labels=labels).loss
        assert bool(torch.isfinite(loss));loss.backward()
        assert math.isfinite(float(torch.nn.utils.clip_grad_norm_(params,1.0)))
        opt.step();losses.append(float(loss.detach()))
    dest=OUT/"G6-CINEMA";m.save_pretrained(dest,safe_serialization=True)
    f=dest/"adapter_model.safetensors";a=load_file(f);b=load_file(EXPORT/"adapter_model.safetensors")
    assert a.keys()==b.keys() and any(not torch.equal(a[k],b[k]) for k in a) and sha(f)!=x["candidate_sha256"]
    write(OUT/"training.json",{"schema":"janus.conductor.r30.training.v1","generation":"G6-CINEMA","parent_sha256":x["candidate_sha256"],"candidate_sha256":sha(f),"run_id":os.environ["GITHUB_RUN_ID"],"source_run":x["source_run"],"receiver_run":r["run_id"],"queue_sha256":sha(QUEUE),"cinema_source_commit":os.environ["CINEMA_SOURCE_SHA"],"train_roots":sorted({h for row in cultural for h in row["roots"]}),"train_digest":lapis.digest(cultural),"steps":160,"trainable_parameters":270336,"losses":losses,"seconds":time.monotonic()-start,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"production_promotion":False})
def exam():
    x,e,r=verify();t=read(OUT/"training.json");dest=OUT/"G6-CINEMA"
    assert t["parent_sha256"]==x["candidate_sha256"] and t["candidate_sha256"]==sha(dest/"adapter_model.safetensors")
    assert t["queue_sha256"]==sha(QUEUE) and t["cinema_source_commit"]==os.environ["CINEMA_SOURCE_SHA"] and t["run_id"]==os.environ["GITHUB_RUN_ID"]
    fresh=rows("exam");assert not set(t["train_roots"]) & {h for row in fresh for h in row["roots"]}
    old,graph=protected();assert len(old)==len(e["per_task"])
    cohort=fresh+old+graph;n=len(fresh)
    torch.manual_seed(30071);torch.set_num_threads(4);start=time.monotonic();tk,m=load5()
    g5=neural.scores(tk,m,cohort)
    source_reproduced=all(row.get("key")==o["key"] and z["answer"]==o["G5"]["answer"] and z["exact"]==o["G5"]["exact"] for row,z,o in zip(old,g5[n:n+len(old)],e["per_task"]))
    m.load_adapter(str(lapis.P3),adapter_name="g3",is_trainable=False);m.set_adapter("g3");g3graph=neural.scores(tk,m,graph)
    m.load_adapter(str(lapis.P4),adapter_name="g4",is_trainable=False);m.set_adapter("g4");g4graph=neural.scores(tk,m,graph)
    m.load_adapter(str(dest),adapter_name="g6",is_trainable=False);m.set_adapter("g6");g6=neural.scores(tk,m,cohort)
    m.set_adapter("default");rollback=neural.scores(tk,m,cohort)
    restored=all(a["answer"]==b["answer"] and abs(a["loss"]-b["loss"])<0.0001 for a,b in zip(g5,rollback))
    lost=sum(a["exact"] and not b["exact"] for a,b in zip(g5[n:],g6[n:]))
    earlier_lost=sum(any(o[k]["exact"] for k in ("G3","G4","G5")) and not z["exact"] for o,z in zip(e["per_task"],g6[n:n+len(old)]))
    graph_lost=sum((a["exact"] or b["exact"]) and not c["exact"] for a,b,c in zip(g3graph,g4graph,g6[-len(graph):]))
    # Do not silently waive a loss already present in the imported G5.
    parent_earlier_lost=sum(any(o[k]["exact"] for k in ("G3","G4")) and not z["exact"] for o,z in zip(e["per_task"],g5[n:n+len(old)]))
    parent_graph_lost=sum((a["exact"] or b["exact"]) and not c["exact"] for a,b,c in zip(g3graph,g4graph,g5[-len(graph):]))
    profile_lost=sum(a["exact"] and not b["exact"] for a,b in zip(g5[:n],g6[:n]))
    gain=sum(z["exact"] for z in g6[:n])-sum(z["exact"] for z in g5[:n])
    passed=source_reproduced and restored and lost==earlier_lost==graph_lost==parent_earlier_lost==parent_graph_lost==profile_lost==0 and gain>=3
    report={"schema":"janus.conductor.r30.exam.v1","status":"PASS_CUMULATIVE_SHADOW" if passed else "HOLD","source_reproduced":source_reproduced,"full_rollback":restored,"parent_sha256":t["parent_sha256"],"candidate_sha256":t["candidate_sha256"],"run_id":t["run_id"],"profile_count":n,"profile_unique_prompts":len({z["prompt"] for z in fresh}),"protected_count":len(old)+len(graph),"cinema_profile":neural.metrics(g5[:n],g6[:n]),"protected":neural.metrics(g5[n:],g6[n:]),"profile_gain":gain,"profile_lost":profile_lost,"g5_protected_lost":lost,"earlier_generation_lost":earlier_lost,"r27_graph_lost":graph_lost,"parent_earlier_lost":parent_earlier_lost,"parent_graph_lost":parent_graph_lost,"queue_sha256":t["queue_sha256"],"exam_digest":lapis.digest(fresh),"seconds":time.monotonic()-start,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"canonical_gs_delta":0,"production_promotion":False,"full_film_viewing":False,"external_validation":False,"per_task":[{"key":z["key"],"G5":a,"G6":b} for z,a,b in zip(cohort,g5,g6)]}
    write(OUT/"exam.json",report);print(json.dumps({k:v for k,v in report.items() if k!="per_task"},sort_keys=True))
    assert restored,"ROLLBACK_FAILURE"
if __name__=="__main__":{"train":train,"exam":exam}[sys.argv[1]]()
