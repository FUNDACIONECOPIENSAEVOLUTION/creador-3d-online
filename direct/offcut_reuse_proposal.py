"""Read-only offcut allocation proposal from revision-bound CAD and measured stock.
No reservations, consumption, or purchases. Explicit grade/batch eligibility required.
"""
import argparse, json, sqlite3
from pathlib import Path
from decimal import Decimal
from cad_cut_plan import prepare, read_json, digest

def um(n):
    d=Decimal(str(n))*1000
    if not d.is_finite() or d<0 or d!=d.to_integral_value():raise ValueError("Invalid dimension")
    return int(d)

def propose(data,groups,config,stock):
    rules={g["id"]:g for g in config["groups"]}
    available={}
    for row in stock:
        if row["status"]!="available":continue
        if row["id"] in available:raise ValueError("Duplicate stock")
        if type(row["measured_um"]) is not int or row["measured_um"]<=0:raise ValueError("Invalid physical length")
        available[row["id"]]=row
    cuts=[]
    for line in data.splitlines():
        v=line.split("\t")
        if v[0]=="CUT":
            if v[4]!="1":raise ValueError("Expected individual CAD pieces")
            cuts.append((v[1],v[2],um(v[3])))
    assignments=[];unmatched=[];used={}
    for group,piece,length in sorted(cuts,key=lambda x:(-x[2],x[0],x[1])):
        stock_mm,kerf,trim,signature=groups[group]
        rule=rules[group]
        grade=rule.get("required_grade")
        batches=rule.get("approved_batches")
        if not isinstance(grade,str) or not grade.strip() or not isinstance(batches,list) or not batches or not all(isinstance(b,str) and b.strip() for b in batches):
            raise ValueError("Explicit material grade and approved batches required: "+group)
        need=length+um(kerf)
        options=[]
        for ident,row in available.items():
            if row["material_grade"]!=grade or row["batch"] not in batches or row["profile"]!=signature:continue
            prev=used.get(ident)
            if prev and prev["group"]!=group:continue
            remaining=prev["remaining_um"] if prev else row["measured_um"]-2*um(trim)
            if remaining>=need:options.append((remaining-need,ident))
        if not options:
            unmatched.append(dict(group=group,piece_id=piece,length_um=length))
            continue
        left,ident=min(options)
        used[ident]=dict(group=group,remaining_um=left)
        assignments.append(dict(group=group,piece_id=piece,offcut_id=ident,length_um=length,kerf_um=um(kerf),remaining_um=left))
    return dict(schema=1,scope="read_only_reuse_proposal",inventory_reserved=False,engineering_verified=False,optimality_proven=False,assignments=assignments,unmatched=unmatched,stock_used=[dict(offcut_id=k,**v) for k,v in sorted(used.items())])

def main():
    p=argparse.ArgumentParser()
    for name in ("job","config","database","output"):p.add_argument(name,type=Path)
    a=p.parse_args()
    if a.output.exists():raise ValueError("Output must be new")
    config_hash=digest(a.config);snapshot_hash=digest(a.job/"coordination_snapshot.json")
    config=read_json(a.config)
    data,groups=prepare(a.job,config)
    if not a.database.is_file() or a.database.is_symlink():raise ValueError("Missing physical inventory")
    db=sqlite3.connect(a.database.resolve().as_uri()+"?mode=ro",uri=True,timeout=15)
    try:
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        stock=[dict(r) for r in db.execute("SELECT * FROM offcuts WHERE status='available' ORDER BY id")]
    finally:db.close()
    report=propose(data,groups,config,stock)
    if digest(a.config)!=config_hash or digest(a.job/"coordination_snapshot.json")!=snapshot_hash:raise ValueError("Inputs changed")
    report.update(config_sha256=config_hash,source_snapshot_sha256=snapshot_hash)
    with a.output.open("x",encoding="utf8") as f:json.dump(report,f,indent=2,allow_nan=False)
if __name__=="__main__":main()
