import os,time,hashlib,requests,xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
URL=os.getenv("CORE_URL","https://d1zpa9eaxy19y4.cloudfront.net/core")
NS="http://starrhealth.example/core/v1"
token=None
def post(op,**kw):
    body="".join(f"<{k}>{escape(str(v))}</{k}>" for k,v in kw.items())
    x=f'<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body><{op} xmlns="{NS}">{body}</{op}></soap:Body></soap:Envelope>'
    r=requests.post(URL,data=x.encode(),timeout=30,headers={"Content-Type":"text/xml; charset=utf-8","SOAPAction":f'"{NS}/{op}"'})
    try: tree=ET.fromstring(r.content)
    except ET.ParseError: raise RuntimeError(f"{op}: HTTP {r.status_code} {r.text[:200]}")
    out={e.tag.split('}')[-1]:(e.text or "").strip() for e in tree.iter()}
    if "Fault" in out or r.status_code>=400: raise RuntimeError(f"{op}: "+" ".join(v for v in out.values() if v))
    return out
def call(op,**kw):
    global token
    for i in range(4):
        try:
            if not token: token=post("Login",Username=os.getenv("CORE_USER","sandbox"),Password=os.getenv("CORE_PASSWORD","starr-sandbox"))["SessionToken"]
            return post(op,SessionToken=token,**kw)
        except (RuntimeError,requests.RequestException) as e:
            if "SESSION_EXPIRED" in str(e): token=None
            elif "POLICY_NOT_FOUND" in str(e) or "INVALID_REQUEST" in str(e) or i==3: raise
            if i==3: raise
            time.sleep(2**i)
def member(policy):
    try: p=call("GetPolicy",PolicyNumber=policy)
    except RuntimeError as e:
        if "POLICY_NOT_FOUND" in str(e): return None
        raise
    return {"plan":p["Plan"],"sum_insured":p["SumInsured"],"start_date":p["FirstPolicyStartDate"][:10],"age":p["Age"],"name":p["MemberName"]}
def submit(cid,decision,amount,remarks):
    rid=hashlib.sha256(f"{cid}|{decision}|{amount}".encode()).hexdigest()[:32]
    sent=call("SubmitClaimDecision",ClaimId=cid,Decision=decision.upper(),PayableAmount=amount,Remarks=remarks,RequestId=rid)
    now=call("GetClaimStatus",ClaimId=cid)
    return f"core ref {sent.get('ReferenceNumber')}, status {now.get('Status')}, amount {now.get('PayableAmount')}"
if __name__=="__main__": print(member("STH2400074"))
