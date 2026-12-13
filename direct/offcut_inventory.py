"""Local physical offcut register. Forecasts never become stock without explicit inspection."""
import argparse, hashlib, json, re, sqlite3
from decimal import Decimal
from pathlib import Path

def positive_um(value):
    n=Decimal(str(value))
    if not n.is_finite() or not 0<n<=100000 or n*1000!=(n*1000).to_integral_value():
        raise ValueError("Length must be positive mm, maximum three decimal places")
    return int(n*1000)

def label(value):
    if not isinstance(value,str) or not value.strip() or len(value)>200:
        raise ValueError("Required identification")
    return value.strip()

def connect(path):
    db=sqlite3.connect(path,timeout=15)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS offcuts(
      id TEXT PRIMARY KEY, plan_sha256 TEXT NOT NULL, profile TEXT NOT NULL,
      predicted_um INTEGER NOT NULL, measured_um INTEGER NOT NULL CHECK(measured_um>0),
      material_grade TEXT NOT NULL, batch TEXT NOT NULL, location TEXT NOT NULL,
      inspector TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('available','reserved','consumed','rejected')),
      project TEXT, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS events(
      seq INTEGER PRIMARY KEY, offcut_id TEXT NOT NULL REFERENCES offcuts(id),
      action TEXT NOT NULL, actor TEXT NOT NULL, project TEXT, at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    """)
    return db

def receive(db,folder,ident,measured,grade,batch,location,actor):
    if not re.fullmatch(r"[0-9a-f]{64}",ident):raise ValueError("Invalid candidate id")
    plan=folder/"cut_plan.tsv"
    candidates=folder/"offcut_candidates.json"
    if any(p.is_symlink() or not p.is_file() or p.stat().st_size>10000000 for p in (plan,candidates)):
        raise ValueError("Invalid source files")
    # Canonical text hash matches adapter output on Windows and Linux.
    sha=hashlib.sha256(plan.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
    data=json.loads(candidates.read_text(encoding="utf-8"))
    if data.get("schema")!=1 or data.get("source_plan_sha256")!=sha:raise ValueError("Plan mismatch")
    matches=[x for x in data["offcuts"] if x["id"]==ident]
    if len(matches)!=1 or matches[0]["status"]!="planned_unverified":raise ValueError("Unknown candidate")
    item=matches[0]
    predicted=positive_um(item["length_mm"]);actual=positive_um(measured)
    if actual>predicted:raise ValueError("Measured length exceeds planned length; reconcile manually")
    profile=json.dumps(item["profile_identity"],sort_keys=True,allow_nan=False)
    actor=label(actor)
    with db:
        db.execute("INSERT INTO offcuts(id,plan_sha256,profile,predicted_um,measured_um,material_grade,batch,location,inspector,status) VALUES(?,?,?,?,?,?,?,?,?,'available')",
          (ident,sha,profile,predicted,actual,label(grade),label(batch),label(location),actor))
        db.execute("INSERT INTO events(offcut_id,action,actor) VALUES(?,'receive',?)",(ident,actor))

def transition(db,ident,action,project,actor):
    project=label(project);actor=label(actor)
    with db:
        if action=="reserve":
            cur=db.execute("UPDATE offcuts SET status='reserved',project=? WHERE id=? AND status='available'",(project,ident))
        elif action=="release":
            cur=db.execute("UPDATE offcuts SET status='available',project=NULL WHERE id=? AND status='reserved' AND project=?",(ident,project))
        elif action=="consume":
            cur=db.execute("UPDATE offcuts SET status='consumed' WHERE id=? AND status='reserved' AND project=?",(ident,project))
        else:raise ValueError("Invalid action")
        if cur.rowcount!=1:raise ValueError("Unavailable offcut or wrong reservation")
        db.execute("INSERT INTO events(offcut_id,action,actor,project) VALUES(?,?,?,?)",(ident,action,actor,project))

def split_consumed(db,ident,project,actor,used_mm,loss_mm,remaining_mm,location):
    """Record measured partial consumption and a single inspected child offcut atomically."""
    project=label(project);actor=label(actor);location=label(location)
    used=positive_um(used_mm)
    def nonnegative(value):
        n=Decimal(str(value))
        if n==0:return 0
        return positive_um(value)
    loss=nonnegative(loss_mm)
    remainder=positive_um(remaining_mm)
    child=hashlib.sha256(("eco-offcut-child-v1:"+ident).encode()).hexdigest()
    with db:
        # Acquire write lock before reading the reserved parent.
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT plan_sha256,profile,measured_um,material_grade,batch FROM offcuts WHERE id=? AND status='reserved' AND project=?",(ident,project)).fetchone()
        if row is None:raise ValueError("Parent is not reserved for this project")
        sha,profile,measured,grade,batch=row
        if used+loss+remainder!=measured:raise ValueError("Physical material balance mismatch")
        cur=db.execute("UPDATE offcuts SET status='consumed' WHERE id=? AND status='reserved' AND project=?",(ident,project))
        if cur.rowcount!=1:raise ValueError("Reservation changed")
        db.execute("INSERT INTO offcuts(id,plan_sha256,profile,predicted_um,measured_um,material_grade,batch,location,inspector,status) VALUES(?,?,?,?,?,?,?,?,?,'available')",(child,sha,profile,remainder,remainder,grade,batch,location,actor))
        db.execute("CREATE TABLE IF NOT EXISTS offcut_splits(parent_id TEXT PRIMARY KEY REFERENCES offcuts(id),child_id TEXT UNIQUE NOT NULL REFERENCES offcuts(id),used_um INTEGER NOT NULL,loss_um INTEGER NOT NULL,remaining_um INTEGER NOT NULL,project TEXT NOT NULL,actor TEXT NOT NULL)")
        db.execute("INSERT INTO offcut_splits VALUES(?,?,?,?,?,?,?)",(ident,child,used,loss,remainder,project,actor))
        db.execute("INSERT INTO events(offcut_id,action,actor,project) VALUES(?,'split_consume',?,?)",(ident,actor,project))
        db.execute("INSERT INTO events(offcut_id,action,actor,project) VALUES(?,'split_receive',?,?)",(child,actor,project))
    return child

def main():
    p=argparse.ArgumentParser();p.add_argument("database",type=Path)
    sub=p.add_subparsers(dest="action",required=True)
    r=sub.add_parser("receive");r.add_argument("folder",type=Path);r.add_argument("id");r.add_argument("measured_mm");r.add_argument("grade");r.add_argument("batch");r.add_argument("location");r.add_argument("actor")
    for name in ("reserve","release","consume"):
        s=sub.add_parser(name);s.add_argument("id");s.add_argument("project");s.add_argument("actor")
    s=sub.add_parser("split");s.add_argument("id");s.add_argument("project");s.add_argument("actor");s.add_argument("used_mm");s.add_argument("loss_mm");s.add_argument("remaining_mm");s.add_argument("location")
    sub.add_parser("list")
    a=p.parse_args();db=connect(a.database)
    try:
        if a.action=="receive":receive(db,a.folder,a.id,a.measured_mm,a.grade,a.batch,a.location,a.actor)
        elif a.action=="split":print(split_consumed(db,a.id,a.project,a.actor,a.used_mm,a.loss_mm,a.remaining_mm,a.location))
        elif a.action=="list":
            db.row_factory=sqlite3.Row
            print(json.dumps([dict(r) for r in db.execute("SELECT * FROM offcuts ORDER BY id")],indent=2))
        else:transition(db,a.id,a.action,a.project,a.actor)
    finally:db.close()
if __name__=="__main__":main()
