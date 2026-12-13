"""Local CAD-to-cut-plan adapter. Explicit approved stock groups; no fabrication approval."""
import argparse, csv, hashlib, io, json, math, re, subprocess
from pathlib import Path
from decimal import Decimal, ROUND_CEILING

def digest(path):
    if path.is_symlink() or not path.is_file(): raise ValueError("Missing or linked input: "+path.name)
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def read_json(path,limit=5000000):
    if path.is_symlink() or path.stat().st_size>limit: raise ValueError("Invalid JSON input")
    return json.loads(path.read_text(encoding="utf-8"))

def mm(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=100000:
        raise ValueError("Invalid dimension")
    return Decimal(str(value))

def identity(row,kind):
    keys=("profile","material","outer_width_mm","outer_height_mm","wall_mm","catalog_ref","catalog_provenance") if kind=="tube" else ("family","material","width_mm","height_mm","web_mm","flange_mm")
    return json.dumps([kind]+[row[k] for k in keys],sort_keys=True,allow_nan=False)

def prepare(job,config):
    snap=read_json(job/"coordination_snapshot.json")
    if snap.get("schema")!=1: raise ValueError("Unsupported snapshot")
    hashes=snap["sha256"]
    for name in ("cad_meshes.json","demo.FCStd","demo.glb"):
        if digest(job/name)!=hashes.get(name): raise ValueError("CAD snapshot mismatch: "+name)
    # Curved stock requires forming allowances; never silently omit it from procurement.
    if any(name in hashes or (job/name).exists() for name in ("tube_bends.json","tube_helices.json")):
        raise ValueError("Curved tube fabrication requires a separate forming plan; linear cut plan refused")
    if "glass_panels.json" in hashes or (job/"glass_panels.json").exists():
        raise ValueError("Glass panels require a separate sheet fabrication plan")
    if "anchor_plates.json" in hashes or (job/"anchor_plates.json").exists():
        raise ValueError("Anchor plates require a separate sheet fabrication plan")
    if "fasteners.json" in hashes or (job/"fasteners.json").exists():
        raise ValueError("Fasteners require a separate purchased-component schedule")
    if "upvc_roofs.json" in hashes or (job/"upvc_roofs.json").exists():
        raise ValueError("UPVC roofs require a separate sheet and accessory schedule")
    if "upvc_fixings.json" in hashes or (job/"upvc_fixings.json").exists():
        raise ValueError("Roof fixing kits require a purchased-component schedule")
    if "upvc_ridges.json" in hashes or (job/"upvc_ridges.json").exists():
        raise ValueError("UPVC ridge caps require a separate accessory schedule")
    if "upvc_flashings.json" in hashes or (job/"upvc_flashings.json").exists():
        raise ValueError("UPVC flashings require a separate accessory schedule")
    if "upvc_gutters.json" in hashes or (job/"upvc_gutters.json").exists():
        raise ValueError("Rainwater gutters require a separate drainage accessory schedule")
    if "rainwater_downpipes.json" in hashes or (job/"rainwater_downpipes.json").exists():
        raise ValueError("Rainwater downpipes require a separate drainage purchasing schedule")
    if "rainwater_elbows.json" in hashes or (job/"rainwater_elbows.json").exists():
        raise ValueError("Rainwater elbows require a separate drainage accessory schedule")
    if "rainwater_fittings.json" in hashes or (job/"rainwater_fittings.json").exists():
        raise ValueError("Rainwater fittings require a separate drainage accessory schedule")
    pieces={}
    for name,kind,scope in (("tube_profiles.json","tube","explicit_hollow_profile_geometry"),("open_profiles.json","open","ideal_open_profile_geometry")):
        if name not in hashes:
            if (job/name).exists(): raise ValueError("Unbound report: "+name)
            continue
        if digest(job/name)!=hashes[name]: raise ValueError("Report hash mismatch: "+name)
        report=read_json(job/name)
        if report.get("scope")!=scope: raise ValueError("Wrong report scope")
        for row in report["profiles"]:
            ident=row["id"]
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",ident) or ident in pieces: raise ValueError("Invalid component ID")
            pieces[ident]=(identity(row,kind),mm(row["length_mm"]))
    if not pieces: raise ValueError("No profile components")
    used=set();groups=set();records=[];details={}
    if config.get("schema")!=1: raise ValueError("Invalid configuration schema")
    for g in config["groups"]:
        key=g["id"]
        if not re.fullmatch(r"[A-Za-z0-9_]{1,128}",key) or key in groups: raise ValueError("Invalid group")
        groups.add(key)
        if g.get("compatibility_confirmed") is not True: raise ValueError("Explicit stock compatibility review required")
        stock,kerf,trim=(mm(g[k]) for k in ("stock_mm","kerf_mm","trim_each_end_mm"))
        if any(v!=v.quantize(Decimal(".001")) for v in (stock,kerf,trim)): raise ValueError("Stock dimensions require at most three decimals")
        if stock<=2*trim: raise ValueError("Invalid stock length")
        ids=g["piece_ids"]
        if not isinstance(ids,list) or not ids: raise ValueError("Empty group")
        signatures=set()
        records.append(f"STOCK\t{key}\t{stock}\t{kerf}\t{trim}")
        for ident in ids:
            if ident in used or ident not in pieces: raise ValueError("Duplicate or unknown piece: "+ident)
            used.add(ident)
            sig,length=pieces[ident];signatures.add(sig)
            # Round upward only to the planner resolution, not a manufacturing allowance.
            length=length.quantize(Decimal(".001"),rounding=ROUND_CEILING)
            if length<=0: raise ValueError("Invalid component length")
            records.append(f"CUT\t{key}\t{ident}\t{length}\t1")
        if len(signatures)!=1: raise ValueError("Incompatible profiles in group "+key)
        details[key]=(stock,kerf,trim,next(iter(signatures)))
    if used!=set(pieces): raise ValueError("Unassigned CAD components")
    return "\n".join(records)+"\n",details

def main():
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path);p.add_argument("config",type=Path)
    p.add_argument("planner",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    if a.output.exists(): raise ValueError("Output must be new")
    config=read_json(a.config)
    config_hash=digest(a.config)
    snapshot_hash=digest(a.job/"coordination_snapshot.json")
    data,groups=prepare(a.job,config)
    result=subprocess.run([str(a.planner.resolve())],input=data.encode(),capture_output=True,check=True,timeout=60).stdout.decode("utf-8")
    bars={};net=Decimal(0);kerfs=Decimal(0)
    per_group={g:dict(piece_mm=Decimal(0),kerf_mm=Decimal(0),pieces=0) for g in groups}
    expected={v[2]:(v[1],Decimal(v[3])) for line in data.splitlines() if (v:=line.split('\t'))[0]=='CUT'}
    seen=set()
    for row in csv.DictReader(io.StringIO(result),delimiter="\t"):
        key=(row["group"],int(row["bar"]))
        ident=row["piece_id"]
        if ident in seen or ident not in expected or expected[ident]!=(row["group"],Decimal(row["length_mm"])) or row["copy"]!="1" or key[1]<1: raise ValueError("Planner piece mismatch")
        seen.add(ident)
        stock,kerf,trim,_=groups[key[0]]
        length=Decimal(row["length_mm"])
        remaining=Decimal(row["remaining_mm"])
        if Decimal(row["kerf_mm"])!=kerf or remaining!=bars.get(key,stock-2*trim)-length-kerf or remaining<0: raise ValueError("Per-bar balance mismatch")
        bars[key]=remaining
        g=per_group[key[0]]
        g["piece_mm"]+=length;g["kerf_mm"]+=kerf;g["pieces"]+=1
        net+=Decimal(row["length_mm"]);kerfs+=Decimal(row["kerf_mm"])
    if seen!=set(expected): raise ValueError("Planner omitted components")
    purchased=sum(groups[g][0] for g,b in bars)
    trims=sum(2*groups[g][2] for g,b in bars)
    remainder=sum(bars.values())
    if not bars or purchased!=net+kerfs+trims+remainder: raise ValueError("Cut material balance mismatch")
    if digest(a.config)!=config_hash or digest(a.job/"coordination_snapshot.json")!=snapshot_hash: raise ValueError("Inputs changed")
    plan_hash=hashlib.sha256(result.encode("utf-8")).hexdigest()
    group_rows=[]
    offcuts=[]
    threshold=mm(config.get("minimum_reusable_mm",0))
    for group,(stock,kerf,trim,signature) in sorted(groups.items()):
        selected=sorted((bar,left) for (g,bar),left in bars.items() if g==group)
        if not selected: raise ValueError("Empty output group")
        g=per_group[group]
        gross=stock*len(selected)
        remaining=sum(left for _,left in selected)
        reusable=sum((left for _,left in selected if left>0 and left>=threshold),Decimal(0))
        group_rows.append(dict(group=group,profile_identity=json.loads(signature),bars=len(selected),pieces=g["pieces"],purchased_mm=str(gross),piece_mm=str(g["piece_mm"]),kerf_mm=str(g["kerf_mm"]),trim_mm=str(2*trim*len(selected)),remaining_mm=str(remaining),potentially_reusable_mm=str(reusable),utilization_pct=str((100*g["piece_mm"]/gross).quantize(Decimal(".01")))))
        for bar,left in selected:
            if left>0:
                ident=hashlib.sha256(f"{snapshot_hash}:{config_hash}:{plan_hash}:{group}:{bar}".encode()).hexdigest()
                offcuts.append(dict(id=ident,group=group,bar=bar,length_mm=str(left),profile_identity=json.loads(signature),status="planned_unverified",reuse_candidate=left>=threshold))
    a.output.mkdir(parents=False,exist_ok=False)
    (a.output/"cut_input.tsv").write_text(data,encoding="utf-8")
    (a.output/"cut_plan.tsv").write_text(result,encoding="utf-8")
    (a.output/"cut_groups.json").write_text(json.dumps(group_rows,indent=2),encoding="utf-8")
    (a.output/"offcut_candidates.json").write_text(json.dumps(dict(schema=1,inventory_verified=False,source_plan_sha256=plan_hash,offcuts=offcuts),indent=2),encoding="utf-8")
    summary=dict(schema=1,scope="linear_cut_planning_only",engineering_verified=False,optimality_proven=False,source_snapshot_sha256=snapshot_hash,config_sha256=config_hash,bar_count=len(bars),purchased_mm=str(purchased),piece_mm=str(net),kerf_mm=str(kerfs),trim_mm=str(trims),remaining_mm=str(remainder))
    (a.output/"cut_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary))
if __name__=="__main__":main()
