//! Explicit local CLI orchestration; synthetic fixture only.
use std::{path::{Path,PathBuf},process::{Command,Stdio,ExitStatus},fs,time::{SystemTime,UNIX_EPOCH,Instant,Duration},thread};
fn bounded(cmd:&mut Command,seconds:u64)->Result<ExitStatus,String>{
 let mut child=cmd.spawn().map_err(|e|e.to_string())?;let start=Instant::now();
 loop{match child.try_wait(){Ok(Some(s))=>return Ok(s),Ok(None)=>{},Err(e)=>{let _=child.kill();let _=child.wait();return Err(e.to_string());}}
 if start.elapsed()>=Duration::from_secs(seconds){let _=child.kill();let _=child.wait();return Err("Stage timeout; inspect logs".into());}
 thread::sleep(Duration::from_millis(200));}
}
fn file(p:&Path)->Result<(),String>{
 if !p.is_file() || fs::metadata(p).map_err(|e|e.to_string())?.len()==0 {return Err(format!("Missing file: {}",p.display()));} Ok(())
}
fn invoke(exe:&Path,args:&[&std::ffi::OsStr],out:&Path,log:&str)->Result<(),String>{
 let f=fs::File::create(out.join(log)).map_err(|e|e.to_string())?;
 let err=f.try_clone().map_err(|e|e.to_string())?;
 let status=bounded(Command::new(exe).args(args).env("ECO_FACTORY_OUT",out).stdin(Stdio::null()).stdout(f).stderr(err),600)?;
 if !status.success(){return Err(format!("Stage failed: {log} ({status})"));}Ok(())
}
fn run()->Result<(),String>{
 let args:Vec<_>=std::env::args_os().collect();
 if args.len()!=5 && args.len()!=6 && args.len()!=7 && args.len()!=8{return Err("usage: eco_factory FREECADCMD BLENDER DIRECT_DIR PROJECTS_DIR [HOUSE_SPEC_TSV [MEP_SPEC_TSV [CLEARANCE_SPEC_TSV]]]".into());}
 let paths:Vec<PathBuf>=args[1..5].iter().map(|p|fs::canonicalize(p).map_err(|e|e.to_string())).collect::<Result<_,_>>()?;
 let cad=&paths[0];let blender=&paths[1];let direct=&paths[2];let projects=&paths[3];
 let spec=if args.len()>=6{Some(fs::canonicalize(&args[5]).map_err(|e|e.to_string())?)}else{None};
 let mep=if args.len()>=7{Some(fs::canonicalize(&args[6]).map_err(|e|e.to_string())?)}else{None};
 let clearance=if args.len()==8{Some(fs::canonicalize(&args[7]).map_err(|e|e.to_string())?)}else{None};
 if let Some(p)=&clearance{file(p)?;if fs::metadata(p).map_err(|e|e.to_string())?.len()>1000000{return Err("Clearance input too large".into());}}
 let cad_script=direct.join(if spec.is_some(){"factory_house_spec.py"}else{"factory_cad_demo.py"});let blend_script=direct.join("factory_blender_demo.py");
 let mut scale=std::env::current_exe().map_err(|e|e.to_string())?;scale.set_file_name(if cfg!(windows){"eco_scale.exe"}else{"eco_scale"});
 for p in [cad,blender,&cad_script,&blend_script,&scale]{file(p)?;}
 let mut validator=scale.clone();validator.set_file_name(if cfg!(windows){"eco_house_spec.exe"}else{"eco_house_spec"});
 if let Some(p)=&spec{file(p)?;file(&validator)?;}
 let mut mep_validator=scale.clone();mep_validator.set_file_name(if cfg!(windows){"eco_mep.exe"}else{"eco_mep"});
 if let Some(p)=&mep{file(p)?;file(&mep_validator)?;}
 let id=SystemTime::now().duration_since(UNIX_EPOCH).map_err(|e|e.to_string())?.as_millis();
 let out=projects.join(format!("factory-staging-{id}-{}",std::process::id()));
 fs::create_dir(&out).map_err(|e|e.to_string())?;
 // CAD adapter expects the output directory empty. Logs are stored beside it.
 let logs=projects.join(format!("factory-logs-{id}-{}",std::process::id()));fs::create_dir(&logs).map_err(|e|e.to_string())?;
 let log=fs::File::create(logs.join("cad.log")).map_err(|e|e.to_string())?;
 let err=log.try_clone().map_err(|e|e.to_string())?;
 let mut command=Command::new(cad);
 command.arg(&cad_script).env("ECO_FACTORY_OUT",&out).stdin(Stdio::null()).stdout(log).stderr(err);
 if let Some(p)=&spec{command.env("ECO_HOUSE_SPEC",p).env("ECO_HOUSE_VALIDATOR",&validator);}
 command.env_remove("ECO_MEP_SPEC").env_remove("ECO_MEP_VALIDATOR").env_remove("ECO_MEP_CLEARANCE_SPEC");
 if let Some(p)=&clearance{command.env("ECO_MEP_CLEARANCE_SPEC",p);}
 if let Some(p)=&mep{command.env("ECO_MEP_SPEC",p).env("ECO_MEP_VALIDATOR",&mep_validator);}
 let status=bounded(&mut command,600)?;
 if !status.success(){return Err(format!("CAD failed; see {}",logs.display()));}
 for name in ["demo.FCStd","demo.step","cad_meshes.json","cad_mm.tsv"]{file(&out.join(name))?;}
 if spec.is_some(){file(&out.join("quantities.csv"))?;file(&out.join("source_mm.tsv"))?;}
 if mep.is_some(){for n in ["mep_source_m.tsv","mep_preflight.txt","mep_components.csv","mep_host_clashes.json"]{file(&out.join(n))?;}}
 if clearance.is_some(){for n in ["mep_clearance_source.tsv","mep_clearance.json"]{file(&out.join(n))?;}}
 use std::ffi::OsStr;
 invoke(blender,&[OsStr::new("--background"),OsStr::new("--factory-startup"),OsStr::new("--disable-autoexec"),OsStr::new("--python-exit-code"),OsStr::new("1"),OsStr::new("--python"),blend_script.as_os_str()],&out,"blender.log")?;
 for name in ["demo.blend","demo.glb","visual_m.tsv"]{let p=out.join(name);file(&p)?;if fs::metadata(&p).map_err(|e|e.to_string())?.len()==0{return Err("Empty output".into());}}
 let a=out.join("cad_mm.tsv");let b=out.join("visual_m.tsv");
 invoke(&scale,&[a.as_os_str(),b.as_os_str(),OsStr::new("1")],&out,"scale.log")?;
 let label=if mep.is_some(){"mep_bounds_pass_coordination_review_pending"}else if spec.is_some(){"explicit_schedule_bounds_pass"}else{"synthetic_bounds_pass"};
 fs::write(out.join("acceptance.txt"),format!("status={label}\nengineering_verified=false\ntolerance_mm=1\nscope=world_aabb_only\n")).map_err(|e|e.to_string())?;
 let published=projects.join(format!("job-construction-{id}-{}",std::process::id()));
 if published.exists(){return Err("Publication target already exists".into());}
 fs::rename(&out,&published).map_err(|e|e.to_string())?;
 println!("status={label} engineering_verified=false project={}",published.display());Ok(())
}
fn main(){if let Err(e)=run(){eprintln!("{e}");std::process::exit(1);}}
