import json,sys,time
from app import pipeline as p,core
from dotenv import load_dotenv; load_dotenv()
idx={c["claim_id"]:c for c in json.load(open("pack/claims_index.json"))}
gold=json.load(open("pack/gold_set_20.json"))[:int((sys.argv+["20"])[1])]
ok=err=hit=0
for g in gold:
    c=idx[g["claim_id"]]; t=time.time()
    docs=[{**p.read(im),"file":n,"page":k} for n in c["files"] for k,im in p.pages(f"pack/claims/{c['claim_id']}/{n}")]
    f,_,lines=p.merge(docs); m=core.member(c["policy_number"])
    dec,amt,_=p.adjudicate(f,lines,m,p.fraud(docs,f,lines))
    ok+=dec==g["decision"]; err+=abs(amt-g["payable_amount"])
    hit+=sum(str(f.get(k)).lower()==str(g[k]).lower() for k in ("patient_name","admission_date","discharge_date","diagnosis","total_billed"))
    print(g["claim_id"],dec,amt,"expected",g["decision"],g["payable_amount"],f"{time.time()-t:.0f}s")
n=len(gold); print(f"decision {ok/n:.0%} | amount MAE {err/n:.0f} | field accuracy {hit/(5*n):.0%}")
