//! Validates local rectangular CAD component schedule, not structural design.
//! TSV: BOX id x y z width depth height; OPEN id host x y z width depth height.
//! All coordinates integer millimetres. Output normalized TSV only after validation.
use std::{collections::{BTreeMap,BTreeSet},io::{self,BufRead}};
#[derive(Clone,Debug)]
struct Box3{p:[i64;3],s:[i64;3]}
fn parse_geom(v:&[&str])->Result<Box3,String>{
 if v.len()!=6{return Err("expected six dimensions".into());}
 let n=v.iter().map(|x|x.parse::<i64>().map_err(|_|"integer mm required".to_string())).collect::<Result<Vec<_>,_>>()?;
 if n[..3].iter().any(|x|!(-1000000..=1000000).contains(x))||n[3..].iter().any(|x|!(1..=100000).contains(x)){return Err("dimension outside supported range".into());}
 Ok(Box3{p:[n[0],n[1],n[2]],s:[n[3],n[4],n[5]]})
}
fn overlap(a:&Box3,b:&Box3)->bool{(0..3).all(|i|a.p[i]<b.p[i]+b.s[i]&&b.p[i]<a.p[i]+a.s[i])}
fn valid_open(h:&Box3,o:&Box3)->bool{
 // Rectangular through-opening along exactly one horizontal axis.
 (0..2).any(|axis|(0..3).all(|i|if i==axis{o.p[i]<=h.p[i]&&o.p[i]+o.s[i]>=h.p[i]+h.s[i]}else{o.p[i]>=h.p[i]&&o.p[i]+o.s[i]<=h.p[i]+h.s[i]})&&o.s[1-axis]<h.s[1-axis]&&o.s[2]<h.s[2])
}
fn id(s:&str)->bool{!s.is_empty()&&s.len()<=64&&s.as_bytes()[0].is_ascii_alphabetic()&&s.bytes().all(|x|x.is_ascii_alphanumeric()||x==b'_')}
fn validate(lines:&[String])->Result<Vec<String>,String>{
 let mut vertical=BTreeSet::new();let mut cuts=BTreeMap::<String,i64>::new();let mut grids=BTreeSet::new();let mut levels=BTreeMap::<String,i64>::new();let mut assignments=BTreeMap::<String,String>::new();let mut structural=BTreeSet::new();let mut boxes=BTreeMap::new();let mut opens:Vec<(String,String,Box3)>=Vec::new();let mut ids=BTreeSet::new();let mut rows=Vec::new();
 for l in lines{
 if l.trim().is_empty()||l.starts_with('#'){continue;}
 let v:Vec<_>=l.split('\t').collect();
 if v.first()==Some(&"CUT"){if v.len()!=3||!id(v[1]){return Err("invalid cut record".into());}let z=v[2].parse::<i64>().map_err(|_|"invalid cut elevation")?;if !(-1000000..=1000000).contains(&z)||cuts.insert(v[1].into(),z).is_some()||cuts.len()>20{return Err("invalid or duplicate cut elevation".into());}rows.push(l.clone());continue;}
 if v.first()==Some(&"AT"){if v.len()!=3||!id(v[1])||!id(v[2])||assignments.insert(v[1].into(),v[2].into()).is_some(){return Err("invalid or duplicate level assignment".into());}rows.push(l.clone());continue;}
 if v.len()<2||!id(v[1])||!ids.insert(v[1].to_string()){return Err("invalid or duplicate id".into());}
 match v[0]{
 "VCUT" if v.len()==4=>{let pos=v[3].parse::<i64>().map_err(|_|"invalid vertical cut coordinate")?;if !["X","Y"].contains(&v[2])||!(-1000000..=1000000).contains(&pos)||!vertical.insert((v[2].to_string(),pos))||vertical.len()>20{return Err("invalid or duplicate vertical cut".into());}},
 "GRID" if v.len()==4=>{let pos=v[3].parse::<i64>().map_err(|_|"invalid grid coordinate")?;if !["X","Y"].contains(&v[2])||!(-1000000..=1000000).contains(&pos)||!grids.insert((v[2].to_string(),pos)){return Err("invalid or duplicate grid axis".into());}},
 "LEVEL" if v.len()==3=>{let z=v[2].parse::<i64>().map_err(|_|"invalid level elevation")?;if !(-1000000..=1000000).contains(&z)||levels.values().any(|&x|x==z){return Err("invalid or duplicate elevation".into());}levels.insert(v[1].into(),z);},
 "BOX" if v.len()==8=>{boxes.insert(v[1].to_string(),parse_geom(&v[2..])?);},
 "FOUNDATION" | "COLUMN" | "BEAM" | "SLAB" if v.len()==8=>{structural.insert(v[1].to_string());boxes.insert(v[1].to_string(),parse_geom(&v[2..])?);},
 "OPEN" if v.len()==9=>{opens.push((v[1].into(),v[2].into(),parse_geom(&v[3..])?));},
 _=>return Err("invalid record".into())
 } rows.push(l.clone());
 }
 for level in cuts.keys(){if !levels.contains_key(level){return Err("cut level missing".into());}}
 for (component,level) in &assignments {if !boxes.contains_key(component)||!levels.contains_key(level){return Err("unknown component or level".into());}}
 if boxes.is_empty(){return Err("no components".into());}
 for (i,(_,host,o)) in opens.iter().enumerate(){
 if structural.contains(host){return Err("structural openings require separate specialist design".into());}
 let h=boxes.get(host).ok_or("opening host missing")?;
 if !valid_open(h,o){return Err("opening outside host or not through".into());}
 if opens[..i].iter().any(|(_,other,p)|other==host&&overlap(o,p)){return Err("overlapping openings".into());}
 }
 Ok(rows)
}
fn run()->Result<(),String>{
 let lines=io::stdin().lock().lines().take(2001).collect::<Result<Vec<_>,_>>().map_err(|e|e.to_string())?;
 if lines.len()>2000{return Err("record limit exceeded".into());}
 for row in validate(&lines)?{println!("{row}");}Ok(())
}
fn main(){if let Err(e)=run(){eprintln!("{e}");std::process::exit(2);}}
#[cfg(test)]mod tests{use super::*;
fn lines(a:&[&str])->Vec<String>{a.iter().map(|x|x.to_string()).collect()}
#[test]fn valid(){assert!(validate(&lines(&["BOX\tWall\t0\t0\t0\t8000\t200\t2600","OPEN\tDoor\tWall\t1000\t-1\t0\t900\t202\t2100"])).is_ok());}
#[test]fn missing(){assert!(validate(&lines(&["BOX\tWall\t0\t0\t0\t8000\t200\t2600","OPEN\tDoor\tOther\t1000\t-1\t0\t900\t202\t2100"])).is_err());}
#[test]fn outside(){assert!(validate(&lines(&["BOX\tWall\t0\t0\t0\t8000\t200\t2600","OPEN\tDoor\tWall\t7900\t-1\t0\t900\t202\t2100"])).is_err());}
#[test]fn structural(){assert!(validate(&lines(&["FOUNDATION\tF1\t0\t0\t-500\t1000\t1000\t500","COLUMN\tC1\t0\t0\t0\t300\t300\t2600"])).is_ok());}
#[test]fn no_structural_cut(){assert!(validate(&lines(&["COLUMN\tC1\t0\t0\t0\t300\t300\t2600","OPEN\tO1\tC1\t-1\t50\t50\t302\t100\t100"])).is_err());}
#[test]fn levels(){assert!(validate(&lines(&["LEVEL\tL0\t0","BOX\tWall\t0\t0\t0\t8000\t200\t2600","AT\tWall\tL0"])).is_ok());assert!(validate(&lines(&["BOX\tWall\t0\t0\t0\t8000\t200\t2600","AT\tWall\tMissing"])).is_err());}
#[test]fn grids(){let wall="BOX\tWall\t0\t0\t0\t8000\t200\t2600";assert!(validate(&lines(&[wall,"GRID\tA\tX\t0","GRID\tB\tY\t0"])).is_ok());assert!(validate(&lines(&[wall,"GRID\tA\tX\t0","GRID\tB\tX\t0"])).is_err());assert!(validate(&lines(&[wall,"GRID\tA\tZ\t0"])).is_err());}
#[test]fn cuts(){let w="BOX\tWall\t0\t0\t0\t8000\t200\t2600";assert!(validate(&lines(&[w,"LEVEL\tL0\t0","CUT\tL0\t1200"])).is_ok());assert!(validate(&lines(&[w,"CUT\tMissing\t1200"])).is_err());assert!(validate(&lines(&[w,"LEVEL\tL0\t0","CUT\tL0\t1200","CUT\tL0\t1300"])).is_err());}
#[test]fn vertical_cuts(){let w="BOX\tWall\t0\t0\t0\t8000\t200\t2600";assert!(validate(&lines(&[w,"VCUT\tAA\tX\t1000","VCUT\tBB\tY\t100"])).is_ok());assert!(validate(&lines(&[w,"VCUT\tAA\tZ\t100"])).is_err());assert!(validate(&lines(&[w,"VCUT\tAA\tX\t100","VCUT\tBB\tX\t100"])).is_err());}
#[test]fn fractional(){assert!(parse_geom(&["0","0","0","1.5","200","2600"]).is_err());}
}
