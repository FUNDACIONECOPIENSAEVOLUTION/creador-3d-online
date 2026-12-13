//! Conceptual MEP route geometry preflight; not hydraulic, electrical or fire certification.
//! Input: TSV, one segment per line: system, id, x1,y1,z1,x2,y2,z2,outer_diameter_m
use std::{collections::{BTreeMap,BTreeSet},io::{self,BufRead}};
const SYSTEMS:&[&str]=&["electric","data","cold_water","hot_water","sanitary","stormwater","gas","fire_water","fire_alarm","ventilation","grounding","irrigation","electric_conduit","electric_conductor","smoke_extract","emergency_lighting","sanitary_vent"];
#[derive(Debug)]
struct Segment {system:String,id:String,a:[f64;3],b:[f64;3],diameter:f64}
fn parse(s:&str)->Result<Segment,String>{
 let p:Vec<_>=s.split('\t').collect();
 if p.len()!=9 || !SYSTEMS.contains(&p[0]) || p[1].is_empty() || p[1].len()>64 || !p[1].bytes().all(|c|c.is_ascii_alphanumeric()||c==b'_'||c==b'-'){return Err("invalid system or identifier".into());}
 let v:Vec<f64>=p[2..].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid number".to_string())).collect::<Result<_,_>>()?;
 if v.iter().any(|x|!x.is_finite()||x.abs()>10000.) || v[6]<=0. || v[6]>5. {return Err("invalid geometry".into());}
 let r=Segment{system:p[0].into(),id:p[1].into(),a:[v[0],v[1],v[2]],b:[v[3],v[4],v[5]],diameter:v[6]};
 if length(&r)<0.000001{return Err("zero length".into());} Ok(r)
}
fn length(s:&Segment)->f64{(0..3).map(|i|(s.a[i]-s.b[i]).powi(2)).sum::<f64>().sqrt()}
// Conservative broad-phase overlap; candidate only, not a confirmed clash.
fn candidate(a:&Segment,b:&Segment)->bool{
 let r=(a.diameter+b.diameter)/2.;
 (0..3).all(|i|a.a[i].min(a.b[i])<=b.a[i].max(b.b[i])+r && b.a[i].min(b.b[i])<=a.a[i].max(a.b[i])+r)
}
fn run()->Result<(),String>{
 let args:Vec<_>=std::env::args().skip(1).collect();
 if !args.is_empty() && args!=["--validated-tsv"] {return Err("usage: eco_mep [--validated-tsv]".into());}
 let mut routes=Vec::new();let mut ids=BTreeSet::new();let mut totals=BTreeMap::<String,f64>::new();
 for (index,line) in io::stdin().lock().lines().enumerate(){
  if index>=10000{return Err("input line limit".into());}
  let line=line.map_err(|e|e.to_string())?;
  if line.len()>4096{return Err("input row limit".into());}
  if line.trim().is_empty()||line.starts_with('#'){continue;}
  if routes.len()>=2000{return Err("segment limit".into());}
  let s=parse(&line)?;
  if !ids.insert(s.id.clone()){return Err("duplicate identifier".into());}
  *totals.entry(s.system.clone()).or_default()+=length(&s);routes.push(s);
 }
 if routes.is_empty(){return Err("no segments".into());}
 if !args.is_empty(){
  for s in &routes {println!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",s.system,s.id,s.a[0],s.a[1],s.a[2],s.b[0],s.b[1],s.b[2],s.diameter);}
  return Ok(());
 }
 println!("status=conceptual_preflight engineering_verified=false");
 for (k,v) in totals{println!("length_m\t{k}\t{v:.3}");}
 let mut count=0;
 for i in 0..routes.len(){for j in i+1..routes.len(){
  if routes[i].system!=routes[j].system && candidate(&routes[i],&routes[j]){
   count+=1;if count<=100{println!("candidate_overlap\t{}\t{}",routes[i].id,routes[j].id);}
  }
 }}
 println!("candidate_count={count}");
 println!("candidate_details_truncated={}",count>100);
 println!("scope=segment_aabb_cross_system_only;host_penetrations_and_connections_not_validated");Ok(())
}
fn main(){if let Err(e)=run(){eprintln!("{e}");std::process::exit(2);}}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn length_3d(){let s=parse("cold_water\tW1\t0\t0\t0\t3\t4\t0\t0.02").unwrap();assert_eq!(length(&s),5.);}
 #[test]fn rejects_unknown(){assert!(parse("unknown\tW1\t0\t0\t0\t3\t4\t0\t0.02").is_err());}
 #[test]fn rejects_zero(){assert!(parse("gas\tG1\t0\t0\t0\t0\t0\t0\t0.02").is_err());}
 #[test]fn crossing(){let a=parse("electric\tE1\t0\t0\t0\t2\t0\t0\t0.02").unwrap();let b=parse("cold_water\tW1\t1\t-1\t0\t1\t1\t0\t0.02").unwrap();assert!(candidate(&a,&b));}
 #[test]fn separated(){let a=parse("electric\tE1\t0\t0\t0\t2\t0\t0\t0.02").unwrap();let b=parse("cold_water\tW1\t1\t-1\t1\t1\t1\t1\t0.02").unwrap();assert!(!candidate(&a,&b));}
}
