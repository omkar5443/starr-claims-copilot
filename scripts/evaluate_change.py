from app import pipeline as p,change
from tests.cases import CASES
old=new=0
for name,f,lines,m,net,want in CASES:
    b=p.adjudicate(f,lines,m,[])[1]; a=change.run(f,lines,m,[],net)[1]
    old+=b==want; new+=a==want; print(f"| {name} | {want} | {b} | {a} |")
print(f"Correct before {old}/{len(CASES)}, after {new}/{len(CASES)}")
