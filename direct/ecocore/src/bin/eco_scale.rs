//! Compare corresponding CAD and visualization bounding boxes in explicit units.
//! TSV: id, min_x,min_y,min_z,max_x,max_y,max_z. CAD mm, visual m, same world axes.
use std::{collections::BTreeMap,fs::File,io::{BufRead,BufReader},path::Path};
type Bounds=[f64;6];
fn read(p:&Path,scale:f64)->Result<BTreeMap<String,Bounds>,String>{
 let mut out=BTreeMap::new();
 for line in BufReader::new(File::open(p).map_err(|e|e.to_string())?).lines(){
  let line=line.map_err(|e|e.to_string())?;
  if line.trim().is_empty()||line.starts_with('#'){continue;}
  let v:Vec<_>=line.split('\t').collect();
  if v.len()!=7||v[0].is_empty()||v[0].len()>128||out.len()>=100000{return Err("invalid row".into());}
  let mut b=[0.;6];
  for i in 0..6{b[i]=v[i+1].parse::<f64>().map_err(|_|"invalid number")?*scale;if !b[i].is_finite(){return Err("nonfinite coordinate".into());}}
  if (0..3).any(|i|b[i]>b[i+3]){return Err("invalid bounds".into());}
  if out.insert(v[0].to_string(),b).is_some(){return Err("duplicate id".into());}
 }
 if out.is_empty(){return Err("empty manifest".into());} Ok(out)
}
fn compare(a:&Bounds,b:&Bounds,tol:f64)->bool{(0..6).all(|i|(a[i]-b[i]).abs()<=tol)}
fn run()->Result<bool,String>{
 let args:Vec<_>=std::env::args().collect();
 if args.len()!=4{return Err("usage: eco_scale CAD_MM.tsv VISUAL_M.tsv TOLERANCE_MM".into());}
 let tol=args[3].parse::<f64>().map_err(|_|"invalid tolerance")?;
 if !tol.is_finite()||tol<=0.||tol>100.{return Err("tolerance must be >0 and <=100 mm".into());}
 let a=read(Path::new(&args[1]),1.)?;let b=read(Path::new(&args[2]),1000.)?;
 let mut ok=true;
 for (id,x) in &a{match b.get(id){Some(y) if compare(x,y,tol)=>{},Some(y)=>{ok=false;println!("mismatch\t{id}\tmax_delta_mm={:.6}",(0..6).map(|i|(x[i]-y[i]).abs()).fold(0.,f64::max));},None=>{ok=false;println!("missing\t{id}");}}}
 for id in b.keys(){if !a.contains_key(id){ok=false;println!("extra\t{id}");}}
 println!("bounds_match={ok} cad_components={} visual_components={} tolerance_mm={tol} scope=world_aabb_only",a.len(),b.len());
 Ok(ok)
}
fn main(){match run(){Ok(true)=>{},Ok(false)=>std::process::exit(1),Err(e)=>{eprintln!("{e}");std::process::exit(2);}}}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn same(){assert!(compare(&[0.,0.,0.,8000.,6000.,2600.],&[0.,0.,0.,8000.,6000.,2600.],1.));}
 #[test]fn wrong_scale(){assert!(!compare(&[0.,0.,0.,8000.,6000.,2600.],&[0.,0.,0.,8.,6.,2.6],1.));}
 #[test]fn shifted(){assert!(!compare(&[0.,0.,0.,100.,100.,100.],&[2.,0.,0.,102.,100.,100.],1.));}
}
