import os,json,sqlite3,threading,time,uuid,secrets,html,shutil,urllib.request
from dotenv import load_dotenv; load_dotenv()
from fastapi import FastAPI,HTTPException,Form,UploadFile,Depends
from fastapi.responses import HTMLResponse,FileResponse,RedirectResponse
from fastapi.security import HTTPBasic,HTTPBasicCredentials
from app import pipeline as p,core,change
app=FastAPI(); os.makedirs("data",exist_ok=True)
def q(sql,*a):
    with sqlite3.connect("data/db.sqlite",timeout=30) as c: return c.execute(sql,a).fetchall()
q("create table if not exists claims(id text primary key,cid text,policy text,status text,result text,tries int default 0,created real,done real)")
q("create table if not exists audit(ts real,id text,actor text,event text)")
q("create table if not exists bills(bill text,cid text)")
q("update claims set status='queued' where status='processing'")
if "network" not in [c[1] for c in q("pragma table_info(claims)")]: q("alter table claims add column network int")
def log(i,who,e): q("insert into audit values(?,?,?,?)",time.time(),i,who,e)
def work():
    while True:
        r=q("select id,cid,policy,tries from claims where status='queued' order by created limit 1")
        if not r: time.sleep(1); continue
        i,cid,pol,tries=r[0]; q("update claims set status='processing' where id=?",i)
        try:
            docs=[]
            for n in sorted(os.listdir(f"data/{i}")):
                for pg,img in p.pages(f"data/{i}/{n}"): docs.append({**p.read(img),"file":n,"page":pg})
            log(i,"system",str([(d["file"],d["type"],d.get("patient_name"),d.get("age")) for d in docs])); f,src,lines=p.merge(docs); flags=p.fraud(docs,f,lines)
            for b in {d["bill_no"] for d in docs if d["type"]=="bill" and d.get("bill_no")}:
                if q("select 1 from bills where bill=? and cid!=?",str(b),cid): flags.append("duplicate_bill")
                q("insert into bills values(?,?)",str(b),cid)
            m=core.member(pol)
            if m: m={**m,"accident":any(d.get("accident") for d in docs)}
            n=q("select network from claims where id=?",i)[0][0]; day=any(d.get("day_care") is True for d in docs)
            dec,amt,rows,kind=change.run(f,lines,m,flags,None if n is None else bool(n),day)
            res={"decision":dec,"payable_amount":amt,"fields":f,"fraud_flags":sorted(set(flags)),"sources":src,"lines":rows,"claim_type":kind,"raw_lines":lines,"day_text":day}
            q("update claims set status='ready',result=?,done=? where id=?",json.dumps(res),time.time(),i); log(i,"system",f"{dec} {amt}")
        except Exception as e:
            q("update claims set status=?,tries=tries+1 where id=?","failed" if tries>=2 else "queued",i); log(i,"system",f"error {e}"); time.sleep(5)
threading.Thread(target=work,daemon=True).start()
def add(cid,pol,files,network=None):
    i=uuid.uuid4().hex; os.makedirs(f"data/{i}")
    for n,(name,stream) in enumerate(files):
        with open(f"data/{i}/{n:02d}_{os.path.basename(name)}","wb") as o: shutil.copyfileobj(stream,o)
    q("insert into claims(id,cid,policy,status,created,network) values(?,?,?,'queued',?,?)",i,cid,pol,time.time(),network); return i
def officer(c:HTTPBasicCredentials=Depends(HTTPBasic())):
    pw=os.getenv("WORKBENCH_PASSWORD")
    if not pw or not secrets.compare_digest(c.password.encode(),pw.encode()): raise HTTPException(401,headers={"WWW-Authenticate":"Basic"})
    return c.username
def hook():
    if os.getenv("EVAL_ENABLED")!="1": raise HTTPException(404)
@app.post("/api/eval/claims",dependencies=[Depends(hook)])
def ev(b:dict):
    if not all(u.startswith(("http://","https://")) for u in b["files"]): raise HTTPException(400)
    fs=[(u.split("?")[0].split("/")[-1],urllib.request.urlopen(u,timeout=60)) for u in b["files"]]
    return {"status_url":os.getenv("PUBLIC_URL","")+f"/api/eval/claims/{add(b['claim_id'],b['policy_number'],fs,b.get('network'))}"}
@app.get("/api/eval/claims/{i}",dependencies=[Depends(hook)])
def st(i:str):
    r=q("select status,result from claims where id=?",i)
    if not r: raise HTTPException(404)
    res=json.loads(r[0][1]) if r[0][1] else None
    if res: res["fields"]={k:(__import__("re").sub(r"\s*\([A-Z]\d[^)]*\)","",str(v)) if k=="diagnosis" else v) for k,v in res["fields"].items() if k!="age"}
    return {"status":r[0][0],"result":res and {k:res[k] for k in ("decision","payable_amount","fields","fraud_flags")}|{"claim_type":res.get("claim_type","inpatient")}}
e=lambda x:html.escape(str(x))
def page(body): return HTMLResponse("<meta name=viewport content='width=device-width'><style>body{font:15px system-ui;max-width:900px;margin:2em auto;padding:0 1em}td{border-bottom:1px solid #ddd;padding:6px}</style>"+body)
@app.get("/")
def home(u=Depends(officer)):
    rows="".join(f"<tr><td><a href=/claim/{i}>{e(c)}</a><td>{s}" for i,c,s in q("select id,cid,status from claims order by created desc"))
    tat=q("select avg(done-created) from claims where done is not null")[0][0] or 0
    return page(f"<h2>Claims queue</h2>Average turnaround: {tat:.0f}s<form method=post action=/upload enctype=multipart/form-data><input name=cid placeholder='Claim ID' required> <input name=policy placeholder=Policy required> <input type=file name=files multiple required><button>Upload</button></form><table>{rows}</table>")
@app.post("/upload")
def up(files:list[UploadFile],cid:str=Form(),policy:str=Form(),u=Depends(officer)):
    add(cid,policy,[(f.filename,f.file) for f in files]); return RedirectResponse("/",303)
@app.get("/file/{i}/{n}")
def file(i:str,n:str,u=Depends(officer)):
    if not i.isalnum() or n.startswith("."): raise HTTPException(404)
    return FileResponse(f"data/{i}/{os.path.basename(n)}")
@app.get("/claim/{i}")
def claim(i:str,u=Depends(officer)):
    s,res=q("select status,result from claims where id=?",i)[0]; r=json.loads(res or "{}")
    link=lambda f,pg:f"<a target=_blank href='/file/{i}/{e(f)}#page={pg}'>source p{pg}</a>"
    fl="".join(f"<tr><td>{e(k)}<td>{e(v)}<td>{link(*r['sources'][k])}" for k,v in r.get("fields",{}).items())
    ln="".join(f"<tr><td>{e(l['desc'])}<td>{l.get('amount','')}<td>{l.get('payable','')}<td>{e(l.get('reason',''))} {l.get('clause','')}<td>{link(l['file'],l['page']) if 'file' in l else ''}" for l in r.get("lines",[]))
    log_="".join(f"<li>{e(a)}: {e(b)}" for a,b in q("select actor,event from audit where id=?",i))
    return page(f"<a href=/>Queue</a> | <a href='/claim/{i}/chat'>Ask about this claim</a><h2>{s}: {r.get('decision','')} ₹{r.get('payable_amount','')}</h2>Claim type: {e(r.get('claim_type','inpatient'))}<form method=post action='/claim/{i}/network'>Network hospital: <select name=network><option value=1>yes<option value=0>no</select><button>Set and recalculate</button></form>Flags: {e(r.get('fraud_flags',[]))}<table>{fl}</table><table>{ln}</table><form method=post><select name=decision><option>approve<option>partial<option>reject<option>query</select> <input name=amount type=number min=0 required> <input name=reason placeholder=Reason required><button>Record decision</button></form><ul>{log_}</ul>")
@app.post("/claim/{i}")
def decide(i:str,decision:str=Form(),amount:float=Form(),reason:str=Form(),u=Depends(officer)):
    log(i,u,f"officer {decision} {amount}: {reason}")
    try: log(i,"system",core.submit(q("select cid from claims where id=?",i)[0][0],decision,amount,reason))
    except Exception as e: log(i,"system",f"core push failed: {e}")
    return RedirectResponse(f"/claim/{i}",303)

@app.post("/claim/{i}/network")
def set_network(i:str,network:int=Form(),u=Depends(officer)):
    s,res,pol=q("select status,result,policy from claims where id=?",i)[0]
    q("update claims set network=? where id=?",network,i); log(i,u,f"network set to {bool(network)}")
    if s=="ready":
        r=json.loads(res); m=core.member(pol)
        lines=r.get("raw_lines") or [l for l in r["lines"] if "file" in l]
        if m: m={**m,"accident":False}
        dec,amt,rows,kind=change.run(r["fields"],lines,m,r["fraud_flags"],bool(network),r.get("day_text",False))
        r.update(decision=dec,payable_amount=amt,lines=rows,claim_type=kind)
        q("update claims set result=? where id=?",json.dumps(r),i); log(i,"system",f"recalculated {dec} {amt}")
    return RedirectResponse(f"/claim/{i}",303)

from app import chat  # registers the officer chat routes
