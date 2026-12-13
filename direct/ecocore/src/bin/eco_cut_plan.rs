//! Deterministic first-fit decreasing cutting plan; not a proof of optimality.
//! Input TSV: STOCK group stock_mm kerf_mm trim_each_end_mm
//! CUT group piece_id length_mm quantity. Integer micrometres internally.
use std::{collections::{BTreeMap,BTreeSet},io::{self,BufRead}};
#[derive(Clone,Copy)]
struct Stock{length:i64,kerf:i64,trim:i64}
fn dimension(s:&str)->Result<i64,String>{
 let n=s.parse::<f64>().map_err(|_|"invalid mm")?;
 if !n.is_finite()||n<0.0||n>100000.0{return Err("dimension outside range".into());}
 let u=n*1000.0;if (u-u.round()).abs()>0.00001{return Err("maximum three decimal places".into());}Ok(u.round() as i64)
}
fn id(s:&str)->bool{!s.is_empty()&&s.len()<=128&&s.bytes().all(|c|c.is_ascii_alphanumeric()||c==b'_')}
fn plan(lines:&[String])->Result<String,String>{
 let mut stocks=BTreeMap::<String,Stock>::new();
 let mut pieces=BTreeMap::<String,Vec<(i64,String,usize)>>::new();
 let mut ids=BTreeSet::new();let mut total=0usize;
 for l in lines{
 if l.trim().is_empty()||l.starts_with('#'){continue;}
 let v:Vec<_>=l.split('\t').collect();
 if v.len()!=5||!id(v[1]){return Err("invalid record".into());}
 match v[0]{
 "STOCK"=>{let s=Stock{length:dimension(v[2])?,kerf:dimension(v[3])?,trim:dimension(v[4])?};
 if s.length<=2*s.trim||stocks.insert(v[1].into(),s).is_some(){return Err("invalid or duplicate stock".into());}},
 "CUT"=>{if !id(v[2])||!ids.insert(v[2].to_string()){return Err("invalid or duplicate piece id".into());}
 let len=dimension(v[3])?;let qty=v[4].parse::<usize>().map_err(|_|"invalid quantity")?;
 if len==0||qty==0||qty>10000||total+qty>10000{return Err("invalid quantity or length limit".into());}total+=qty;
 for i in 1..=qty{pieces.entry(v[1].into()).or_default().push((len,v[2].into(),i));}},
 _=>return Err("unknown record".into())
 }}
 if total==0{return Err("no cuts".into());}
 let mut out=String::from("group\tbar\tpiece_id\tcopy\tlength_mm\tkerf_mm\tremaining_mm\n");
 for (group,mut cuts) in pieces{
 let s=stocks.get(&group).ok_or("missing stock group")?;
 let usable=s.length-2*s.trim;let mut bars:Vec<i64>=Vec::new();
 cuts.sort_by(|a,b|b.0.cmp(&a.0).then(a.1.cmp(&b.1)).then(a.2.cmp(&b.2)));
 for (len,piece,copy) in cuts{
 let need=len+s.kerf;if need>usable{return Err(format!("piece exceeds usable stock: {piece}"));}
 let index=match bars.iter().position(|&r|r>=need){Some(i)=>i,None=>{bars.push(usable);bars.len()-1}};
 bars[index]-=need;
 out.push_str(&format!("{group}\t{}\t{piece}\t{copy}\t{:.3}\t{:.3}\t{:.3}\n",index+1,len as f64/1000.,s.kerf as f64/1000.,bars[index] as f64/1000.));
 }}
 Ok(out)
}
fn main(){let result=io::stdin().lock().lines().take(20001).collect::<Result<Vec<_>,_>>().map_err(|e|e.to_string()).and_then(|l|if l.len()>20000{Err("record limit".into())}else{plan(&l)});match result{Ok(s)=>print!("{s}"),Err(e)=>{eprintln!("{e}");std::process::exit(2);}}}
#[cfg(test)]mod tests{use super::*;
 fn run(s:&str)->Result<String,String>{plan(&s.lines().map(str::to_string).collect::<Vec<_>>())}
 #[test]fn packs(){let s=run("STOCK\tA\t6000\t3\t10\nCUT\tA\tP1\t2000\t2\nCUT\tA\tP2\t1900\t1").unwrap();assert!(s.contains("A\t1\tP2\t1\t1900.000\t3.000\t71.000"));}
 #[test]fn reject_overlength(){assert!(run("STOCK\tA\t6000\t3\t10\nCUT\tA\tP\t5980\t1").is_err());}
 #[test]fn separate_groups(){let s=run("STOCK\tA\t6000\t3\t0\nSTOCK\tB\t6000\t3\t0\nCUT\tA\tP\t1000\t1\nCUT\tB\tQ\t1000\t1").unwrap();assert!(s.contains("A\t1\tP")&&s.contains("B\t1\tQ"));}
}
