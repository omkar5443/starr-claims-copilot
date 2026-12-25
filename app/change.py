"""Versioned rules: the change request applies to admissions on or after CUTOFF."""
from app import pipeline as p
CUTOFF="2027-01-01"
def run(f,lines,m,flags,network,day_text=False):
    adm=f.get("admission_date") or ""
    new=adm>=CUTOFF
    day=new and (day_text or adm==f.get("discharge_date"))
    kind="daycare" if day else "inpatient"
    used=[{**l,"rate":0} for l in lines] if day else lines  # no room-rent proportion
    dec,amt,rows=p.adjudicate(f,used,m,flags,.15 if new and network is False else 0)
    for r,l in zip(rows,lines): r["rate"]=l.get("rate")
    rows.append({"desc":"Claim type: "+kind})
    if new and network is None:
        dec="query"; rows.append({"desc":"Network status unknown: officer must set it"})
    return dec,amt,rows,kind
