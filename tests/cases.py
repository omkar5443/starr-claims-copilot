M=lambda plan,age:{"plan":plan,"age":age,"sum_insured":500000,"start_date":"2022-01-01"}
def case(name,plan,age,adm,dis,net,lines,want):
    f={"admission_date":adm,"discharge_date":dis,"total_billed":sum(l[2] for l in lines)}
    return name,f,[{"desc":c,"category":c,"amount":a,"rate":r} for c,r,a in lines],M(plan,age),net,want
ROOM=[("room",10000,10000),("surgeon",0,20000)]
PHARM=[("pharmacy",0,50000)]
CASES=[
 case("day-care, no room cap","Smart",40,"2027-01-05","2027-01-05",True,ROOM,30000),
 case("non-network senior, 30% cap","Senior",65,"2027-01-05","2027-01-08",False,PHARM,35000),
 case("non-network smart 61+","Smart",61,"2027-01-05","2027-01-08",False,PHARM,37500),
 case("day-care and non-network","Smart",40,"2027-02-01","2027-02-01",False,ROOM,25500),
 case("day before cut-off","Smart",40,"2026-12-31","2027-01-02",False,PHARM,50000),
 case("on cut-off date","Smart",40,"2027-01-01","2027-01-03",False,PHARM,42500),
]
