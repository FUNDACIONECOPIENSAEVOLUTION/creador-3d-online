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
// Flight boundary at the start/end: (axis, coordinate, transverse min/max).
#[derive(Clone)]
struct Flight { p:[i64;3], direction:String, width:i64, run:i64, lower:String, upper:String }
fn touches_landing(f:&Flight,g:&Box3,end:bool)->bool{
 let axis=if f.direction.starts_with('X'){0}else{1};
 let other=1-axis;
 let positive=f.direction.ends_with('+');
 let coordinate=f.p[axis]+if end{if positive{f.run}else{-f.run}}else{0};
 // Landing must be outside the flight footprint and cover its entire width.
 let landing_face=if positive==end{g.p[axis]}else{g.p[axis]+g.s[axis]};
 coordinate==landing_face && g.p[other]<=f.p[other] && g.p[other]+g.s[other]>=f.p[other]+f.width
}
// Expand straight/sloped rail assemblies into the existing TUBE grammar.
// RAILING id material x1 y1 z1 x2 y2 z2 height max_spacing rail_d rail_wall post_d post_wall rail_ref post_ref
fn expand_railings(lines:&[String])->Result<Vec<String>,String>{
 let mut out=Vec::new();let mut assembly_ids=BTreeSet::new();
 // RAILINFILL assembly_id material diameter wall max_center_spacing bottom_offset catalog_ref
 let mut infills=BTreeMap::<String,(String,f64,f64,f64,f64,String)>::new();
 // RAILGLASS assembly_id thickness bottom top side_clearance
 let mut glass=BTreeMap::<String,(f64,f64,f64,f64)>::new();
 for l in lines{
 let v:Vec<_>=l.split('\t').collect();
 if v.first()!=Some(&"RAILGLASS"){continue;}
 if v.len()!=6||!id(v[1]){return Err("invalid glass infill record".into());}
 let n=v[2..6].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid glass dimension")).collect::<Result<Vec<_>,_>>()?;
 if n.iter().any(|x|!x.is_finite())||!(1.0..=100.0).contains(&n[0])||n[1]<0.0||n[2]<=n[1]||n[3]<0.0||glass.insert(v[1].into(),(n[0],n[1],n[2],n[3])).is_some(){return Err("invalid or duplicate glass infill".into());}
 }
 // RAILCROSS assembly_id material diameter wall elevation catalog_ref
 let mut crosses=BTreeMap::<String,Vec<(String,f64,f64,f64,String)>>::new();
 for l in lines{
 let v:Vec<_>=l.split('\t').collect();
 if v.first()!=Some(&"RAILCROSS"){continue;}
 if v.len()!=7||!id(v[1])||!id(v[2])||!id(v[6]){return Err("invalid rail cross member".into());}
 let n=v[3..6].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid cross member dimensions")).collect::<Result<Vec<_>,_>>()?;
 let (d,t,z)=(n[0],n[1],n[2]);
 if n.iter().any(|x|!x.is_finite())||d<=0.0||t<=0.0||2.0*t>=d||z<d/2.0{return Err("invalid cross member section or elevation".into());}
 let list=crosses.entry(v[1].into()).or_default();
 if list.len()>=20||list.iter().any(|(_,od,_,oz,_)|(z-oz).abs()<(d+od)/2.0){return Err("overlapping or excessive cross members".into());}
 list.push((v[2].into(),d,t,z,v[6].into()));
 }
 for list in crosses.values_mut(){list.sort_by(|a,b|a.3.total_cmp(&b.3));}
 for l in lines{
 let v:Vec<_>=l.split('\t').collect();
 if v.first()!=Some(&"RAILINFILL"){continue;}
 if v.len()!=8||!id(v[1])||!id(v[2])||!id(v[7]){return Err("invalid railing infill record".into());}
 let n=v[3..7].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid infill dimension")).collect::<Result<Vec<_>,_>>()?;
 if n.iter().any(|x|!x.is_finite())||n[0]<=0.0||n[1]<=0.0||2.0*n[1]>=n[0]||n[2]<=n[0]||n[2]>10000.0||n[3]<0.0||infills.insert(v[1].into(),(v[2].into(),n[0],n[1],n[2],n[3],v[7].into())).is_some(){return Err("invalid or duplicate railing infill".into());}
 }
 for l in lines{
 let v:Vec<_>=l.split('\t').collect();
 if v.first()==Some(&"RAILINFILL")||v.first()==Some(&"RAILCROSS")||v.first()==Some(&"RAILGLASS"){continue;}
 if v.first()==Some(&"ARCRAIL"){
 // ARCRAIL id material cx cy cz radius start sweep rise height spacing rail_d rail_wall post_d post_wall rail_ref post_ref
 if v.len()!=18||v[1].len()>48||!id(v[1])||!id(v[2])||!id(v[16])||!id(v[17])||!assembly_ids.insert(v[1].to_string()){return Err("invalid arc railing record".into());}
 let n=v[3..16].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid arc railing parameter")).collect::<Result<Vec<_>,_>>()?;
 let (cx,cy,cz,r,start,sweep,rise,height,spacing,rd,rt,pd,pt)=(n[0],n[1],n[2],n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10],n[11],n[12]);
 if n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||r<=rd.max(pd)||r>100000.0||!(0.0..360.0).contains(&start)||!(1.0..=720.0).contains(&sweep.abs())||rise<0.0||rise>100000.0||(rise==0.0&&sweep.abs()>360.0)||!(100.0..=5000.0).contains(&height)||!(10.0..=10000.0).contains(&spacing)||rd<=0.0||pd<=0.0||rt<=0.0||pt<=0.0||2.0*rt>=rd||2.0*pt>=pd{return Err("invalid arc railing geometry".into());}
 if glass.contains_key(v[1]){return Err("curved glass panels not supported".into());}
 let arc=r*sweep.abs().to_radians();
 let intervals=(arc/spacing).ceil() as usize;
 let closed=rise==0.0&&sweep.abs()==360.0;
 if intervals==0||intervals>200||(closed&&intervals<3)||2.0*r*(sweep.abs().to_radians()/(2.0*intervals as f64)).sin()<pd{return Err("invalid arc railing post spacing".into());}
 let name=v[1];let mat=v[2];let rail_ref=v[16];let post_ref=v[17];
 let top=cz+height;
 if rise==0.0{out.push(format!("BENDTUBE\t{name}_Rail\t{mat}\t{cx}\t{cy}\t{top}\t{r}\t{rd}\t{rt}\t{start}\t{sweep}\t{rail_ref}"));}
 else{out.push(format!("HELIXTUBE\t{name}_Rail\t{mat}\t{cx}\t{cy}\t{top}\t{r}\t{rd}\t{rt}\t{start}\t{sweep}\t{rise}\t{rail_ref}"));}
 if let Some(list)=crosses.get(name){
 for (i,(cm,d,t,z,reference)) in list.iter().enumerate(){
 if *z+(*d+rd)/2.0>height{return Err("cross member overlaps upper rail".into());}
 let top=cz+z;
 if rise==0.0{out.push(format!("BENDTUBE\t{name}_Cross{i:02}\t{cm}\t{cx}\t{cy}\t{top}\t{r}\t{d}\t{t}\t{start}\t{sweep}\t{reference}"));}
 else{out.push(format!("HELIXTUBE\t{name}_Cross{i:02}\t{cm}\t{cx}\t{cy}\t{top}\t{r}\t{d}\t{t}\t{start}\t{sweep}\t{rise}\t{reference}"));}
 }
 }
 if let Some((im,diam,wall,max_gap,bottom,reference))=infills.get(name){
 let sub=(arc/intervals as f64/max_gap).ceil() as usize;
 if sub>200||intervals*sub>1000||*bottom>=height||*bottom+0.1>height{return Err("invalid arc infill count or height".into());}
 let total=intervals*sub;
 let chord=2.0*r*(sweep.abs().to_radians()/(2.0*total as f64)).sin();
 if sub>1&&(chord<*diam||chord<(*diam+pd)/2.0){return Err("overlapping arc infill".into());}
 for j in 1..total{
 if j%sub==0{continue;}
 let f=j as f64/total as f64;let ang=(start+f*sweep).to_radians();
 let x=cx+r*ang.cos();let y=cy+r*ang.sin();let z=cz+f*rise;
 out.push(format!("TUBE\t{name}_Fill{j:04}\tROUND\t{im}\t{x}\t{y}\t{}\t{x}\t{y}\t{}\t{diam}\t{diam}\t{wall}\t{reference}",z+bottom,z+height));
 }
 }
  let count=if closed{intervals}else{intervals+1};
 for i in 0..count{
 let f=i as f64/intervals as f64;
 let ang=(start+f*sweep).to_radians();
 let x=cx+r*ang.cos();let y=cy+r*ang.sin();let z=cz+f*rise;
 out.push(format!("TUBE\t{name}_Post{i:03}\tROUND\t{mat}\t{x}\t{y}\t{z}\t{x}\t{y}\t{}\t{pd}\t{pd}\t{pt}\t{post_ref}",z+height));
 }
 if out.len()>2000{return Err("expanded record limit exceeded".into());}
 continue;
 }
 if v.first()!=Some(&"RAILING"){out.push(l.clone());continue;}
 if v.len()!=17||v[1].len()>48||!id(v[1])||!id(v[2])||!id(v[15])||!id(v[16])||!assembly_ids.insert(v[1].to_string()){return Err("invalid railing record".into());}
 let n=v[3..15].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid railing dimensions")).collect::<Result<Vec<_>,_>>()?;
 if n.iter().any(|x|!x.is_finite())||n[..6].iter().any(|x|x.abs()>1000000.0){return Err("invalid railing coordinates".into());}
 let (height,spacing,rd,rt,pd,pt)=(n[6],n[7],n[8],n[9],n[10],n[11]);
 let horizontal=(n[3]-n[0]).hypot(n[4]-n[1]);
 if !(100.0..=100000.0).contains(&horizontal)||!(100.0..=5000.0).contains(&height)||!(10.0..=10000.0).contains(&spacing)||rd<=0.0||pd<=0.0||rt<=0.0||pt<=0.0||2.0*rt>=rd||2.0*pt>=pd{return Err("invalid railing section or dimensions".into());}
 let intervals=(horizontal/spacing).ceil() as usize;
 if intervals>200||horizontal/(intervals as f64)<pd{return Err("too many or overlapping railing posts".into());}
 let name=v[1];let mat=v[2];let rail_ref=v[15];let post_ref=v[16];
 out.push(format!("TUBE\t{name}_Rail\tROUND\t{mat}\t{}\t{}\t{}\t{}\t{}\t{}\t{rd}\t{rd}\t{rt}\t{rail_ref}",n[0],n[1],n[2]+height,n[3],n[4],n[5]+height));
 if let Some(list)=crosses.get(name){
 for (i,(cm,d,t,z,reference)) in list.iter().enumerate(){
 if *z+(*d+rd)/2.0>height{return Err("cross member overlaps upper rail".into());}
 out.push(format!("TUBE\t{name}_Cross{i:02}\tROUND\t{cm}\t{}\t{}\t{}\t{}\t{}\t{}\t{d}\t{d}\t{t}\t{reference}",n[0],n[1],n[2]+z,n[3],n[4],n[5]+z));
 }
 }
 if let Some((im,diam,wall,max_gap,bottom,reference))=infills.get(name){
 let sub=(horizontal/intervals as f64/max_gap).ceil() as usize;
 if sub>200||intervals*sub>1000||*bottom+0.1>height{return Err("invalid infill count or height".into());}
 let total=intervals*sub;let gap=horizontal/total as f64;
 if sub>1&&(gap<*diam||gap<(*diam+pd)/2.0){return Err("overlapping infill".into());}
 for j in 1..total{
 if j%sub==0{continue;}
 let f=j as f64/total as f64;
 let x=n[0]+f*(n[3]-n[0]);let y=n[1]+f*(n[4]-n[1]);let z=n[2]+f*(n[5]-n[2]);
 out.push(format!("TUBE\t{name}_Fill{j:04}\tROUND\t{im}\t{x}\t{y}\t{}\t{x}\t{y}\t{}\t{diam}\t{diam}\t{wall}\t{reference}",z+bottom,z+height));
 }
 }
 if let Some((thick,bottom,top,clear))=glass.get(name){
 if infills.contains_key(name)||crosses.contains_key(name){return Err("glass and metal infill require separate connection design".into());}
 let slope=(n[5]-n[2])/horizontal;
 if *top>height-rd/2.0*(1.0+slope*slope).sqrt(){return Err("glass overlaps upper rail".into());}
 let setback=pd/2.0+clear;
 let span=horizontal/intervals as f64;
 if span<=2.0*setback{return Err("no clear glass span".into());}
 for i in 0..intervals{
 let f0=(i as f64*span+setback)/horizontal;
 let f1=((i+1) as f64*span-setback)/horizontal;
 let x0=n[0]+f0*(n[3]-n[0]);let y0=n[1]+f0*(n[4]-n[1]);let z0=n[2]+f0*(n[5]-n[2])+bottom;
 let x1=n[0]+f1*(n[3]-n[0]);let y1=n[1]+f1*(n[4]-n[1]);let z1=n[2]+f1*(n[5]-n[2])+bottom;
 out.push(format!("GLASSPANEL\t{name}_Glass{i:03}\t{x0}\t{y0}\t{z0}\t{x1}\t{y1}\t{z1}\t{}\t{thick}",top-bottom));
 }
 }
  for i in 0..=intervals{
 let f=i as f64/intervals as f64;
 let x=n[0]+f*(n[3]-n[0]);let y=n[1]+f*(n[4]-n[1]);let z=n[2]+f*(n[5]-n[2]);
 out.push(format!("TUBE\t{name}_Post{i:03}\tROUND\t{mat}\t{x}\t{y}\t{z}\t{x}\t{y}\t{}\t{pd}\t{pd}\t{pt}\t{post_ref}",z+height));
 }
 if out.len()>2000{return Err("expanded record limit exceeded".into());}
 }
 if glass.keys().any(|k|!assembly_ids.contains(k)){return Err("glass assembly missing".into());}
 if crosses.keys().any(|k|!assembly_ids.contains(k)){return Err("cross member assembly missing".into());}
 if infills.keys().any(|k|!assembly_ids.contains(k)){return Err("infill assembly missing".into());}
 for l in &out {let v:Vec<_>=l.split('\t').collect();if v.len()>1&&assembly_ids.contains(v[1]){return Err("railing assembly id collision or unsupported assembly reference".into());}}
 Ok(out)
}
fn validate(lines:&[String])->Result<Vec<String>,String>{
 let expanded=expand_railings(lines)?;
 if expanded.len()>2000{return Err("expanded record limit exceeded".into());}
 validate_expanded(&expanded)
}
fn validate_expanded(lines:&[String])->Result<Vec<String>,String>{
 let mut gutter_ids=BTreeSet::<String>::new();let mut gutter_caps=BTreeMap::<(String,String),f64>::new();
 let mut gutter_geometry=BTreeMap::<String,(f64,f64,f64,f64,f64)>::new();
 let mut gutter_outlets=BTreeMap::<String,Vec<(f64,f64,f64,f64)>>::new();
 let mut bracket_hosts=BTreeMap::<String,(f64,f64,f64)>::new();
 let mut brackets=BTreeMap::<String,Vec<(f64,f64,f64,f64)>>::new();
 let mut upvc_ids=BTreeSet::<String>::new();let mut upvc_colors=BTreeMap::<String,String>::new();
 let mut tubes=BTreeSet::<String>::new();let mut links=Vec::<(String,String,String)>::new();let mut linked=BTreeSet::new();let mut flights=BTreeMap::<String,Flight>::new();let mut landings=BTreeMap::<String,Box3>::new();let mut headroom=BTreeMap::<String,i64>::new();let mut stairs=BTreeSet::<String>::new();let mut stair_ends=Vec::<(String,String,i64,i64)>::new();let mut vertical=BTreeSet::new();let mut cuts=BTreeMap::<String,i64>::new();let mut grids=BTreeSet::new();let mut levels=BTreeMap::<String,i64>::new();let mut assignments=BTreeMap::<String,String>::new();let mut structural=BTreeSet::new();let mut boxes=BTreeMap::new();let mut opens:Vec<(String,String,Box3)>=Vec::new();let mut ids=BTreeSet::new();let mut rows=Vec::new();
 for l in lines{
 if l.trim().is_empty()||l.starts_with('#'){continue;}
 let v:Vec<_>=l.split('\t').collect();
 if v.first()==Some(&"GUTTEROUTLET"){
 // GUTTEROUTLET gutter_id station outer_d wall drop
 if v.len()!=6||!id(v[1]){return Err("invalid gutter outlet reference".into());}
 let n=v[2..6].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid outlet dimension")).collect::<Result<Vec<_>,_>>()?;
 let (s,d,t,h)=(n[0],n[1],n[2],n[3]);
 if n.iter().any(|x|!x.is_finite())||s<=0.0||d<1.0||d>1000.0||t<=0.0||2.0*t>=d||h<1.0||h>1000.0{return Err("invalid gutter outlet geometry".into());}
 let list=gutter_outlets.entry(v[1].into()).or_default();
 if list.len()>=20||list.iter().any(|(os,od,_,_)|(s-os).abs()<=(d+od)/2.0){return Err("overlapping or excessive gutter outlets".into());}
 list.push((s,d,t,h));rows.push(l.clone());continue;
 }
 if v.first()==Some(&"GUTTERBRACKET"){
 if v.len()!=6||!id(v[1]){return Err("invalid gutter bracket reference".into());}
 let n=v[2..6].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid bracket dimension")).collect::<Result<Vec<_>,_>>()?;
 let (s,b,t,cl)=(n[0],n[1],n[2],n[3]);
 if n.iter().any(|x|!x.is_finite())||s<=0.0||!(1.0..=500.0).contains(&b)||!(0.1..=50.0).contains(&t)||!(0.0..=50.0).contains(&cl){return Err("invalid bracket geometry".into());}
 let list=brackets.entry(v[1].into()).or_default();
 if list.len()>=200||list.iter().any(|(os,ob,_,_)|(s-os).abs()<=(b+ob)/2.0){return Err("overlapping or excessive gutter brackets".into());}
 list.push((s,b,t,cl));rows.push(l.clone());continue;
 }
 if v.first()==Some(&"GUTTERCAP"){
 if v.len()!=4||!id(v[1])||!["START","END"].contains(&v[2]){return Err("invalid gutter cap reference".into());}
 let t=v[3].parse::<f64>().map_err(|_|"invalid cap thickness")?;
 if !(0.1..=20.0).contains(&t)||gutter_caps.insert((v[1].into(),v[2].into()),t).is_some(){return Err("invalid or duplicate gutter cap".into());}
 rows.push(l.clone());continue;
 }
 if v.first()==Some(&"UPVCCOLOR"){if v.len()!=3||!id(v[1])||v[2].len()!=6||!v[2].bytes().all(|b|b.is_ascii_hexdigit())||upvc_colors.insert(v[1].into(),v[2].into()).is_some(){return Err("invalid or duplicate UPVC color".into());}rows.push(l.clone());continue;}
 if v.first()==Some(&"STAIRLINK"){if v.len()!=4||!v[1..].iter().all(|x|id(x))||v[1]==v[3]||!linked.insert((v[1].to_string(),v[2].to_string(),v[3].to_string())){return Err("invalid or duplicate stair link".into());}links.push((v[1].into(),v[2].into(),v[3].into()));rows.push(l.clone());continue;}
 if v.first()==Some(&"HEADROOM"){if v.len()!=3||!id(v[1]){return Err("invalid headroom record".into());}let h=v[2].parse::<i64>().map_err(|_|"invalid headroom height")?;if !(1..=10000).contains(&h)||headroom.insert(v[1].into(),h).is_some(){return Err("invalid or duplicate headroom requirement".into());}rows.push(l.clone());continue;}
 if v.first()==Some(&"CUT"){if v.len()!=3||!id(v[1]){return Err("invalid cut record".into());}let z=v[2].parse::<i64>().map_err(|_|"invalid cut elevation")?;if !(-1000000..=1000000).contains(&z)||cuts.insert(v[1].into(),z).is_some()||cuts.len()>20{return Err("invalid or duplicate cut elevation".into());}rows.push(l.clone());continue;}
 if v.first()==Some(&"AT"){if v.len()!=3||!id(v[1])||!id(v[2])||assignments.insert(v[1].into(),v[2].into()).is_some(){return Err("invalid or duplicate level assignment".into());}rows.push(l.clone());continue;}
 if v.len()<2||!id(v[1])||!ids.insert(v[1].to_string()){return Err("invalid or duplicate id".into());}
 match v[0]{
 "VCUT" if v.len()==4=>{let pos=v[3].parse::<i64>().map_err(|_|"invalid vertical cut coordinate")?;if !["X","Y"].contains(&v[2])||!(-1000000..=1000000).contains(&pos)||!vertical.insert((v[2].to_string(),pos))||vertical.len()>20{return Err("invalid or duplicate vertical cut".into());}},
 "GRID" if v.len()==4=>{let pos=v[3].parse::<i64>().map_err(|_|"invalid grid coordinate")?;if !["X","Y"].contains(&v[2])||!(-1000000..=1000000).contains(&pos)||!grids.insert((v[2].to_string(),pos)){return Err("invalid or duplicate grid axis".into());}},
 "LEVEL" if v.len()==3=>{let z=v[2].parse::<i64>().map_err(|_|"invalid level elevation")?;if !(-1000000..=1000000).contains(&z)||levels.values().any(|&x|x==z){return Err("invalid or duplicate elevation".into());}levels.insert(v[1].into(),z);},
 "UPVCFLASH" if v.len()==14=>{
 // UPVCFLASH id WALL|EDGE x y z azimuth_deg slope_deg span stock_length lap flange return_height thickness
 let n=v[3..14].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid flashing dimension")).collect::<Result<Vec<_>,_>>()?;
 let (az,slope,span,l,lap,w,h,t)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10]);
 if !["WALL","EDGE"].contains(&v[2])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||az.abs()>360.0||slope.abs()>75.0||!(1.0..=100000.0).contains(&span)||!(1.0..=12000.0).contains(&l)||lap<0.0||lap>=l||w<=0.0||w>2000.0||h<=0.0||h>2000.0||t<=0.0||t>20.0||t>=w.min(h)||1.0+((span-l).max(0.0)/(l-lap)).ceil()>500.0{return Err("invalid flashing geometry or coverage".into());}
 upvc_ids.insert(v[1].into());tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "RAINFITTING" if v.len()==13=>{
 // RAINFITTING id COUPLING|REDUCER material x1 y1 z1 x2 y2 z2 outer_d1 outer_d2 wall
 let n=v[4..13].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid fitting dimension")).collect::<Result<Vec<_>,_>>()?;
 let (d1,d2,t)=(n[6],n[7],n[8]);
 let length=((n[3]-n[0]).powi(2)+(n[4]-n[1]).powi(2)+(n[5]-n[2]).powi(2)).sqrt();
 if !["COUPLING","REDUCER"].contains(&v[2])||!id(v[3])||n.iter().any(|x|!x.is_finite())||n[..6].iter().any(|x|x.abs()>1000000.0)||!(1.0..=2000.0).contains(&length)||!(1.0..=2000.0).contains(&d1)||!(1.0..=2000.0).contains(&d2)||t<=0.0||2.0*t>=d1.min(d2)||(v[2]=="COUPLING"&&d1!=d2)||(v[2]=="REDUCER"&&d1==d2){return Err("invalid rain fitting geometry".into());}
 upvc_ids.insert(v[1].into());tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "UPVCGUTTER" if v.len()==14=>{
 gutter_ids.insert(v[1].into());
 // UPVCGUTTER id ROUND|RECT x y z azimuth slope_pct span stock_length joint_gap width depth thickness
 let n=v[3..14].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid gutter dimension")).collect::<Result<Vec<_>,_>>()?;
 let (az,slope,span,l,gap,w,h,t)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10]);
 if !["ROUND","RECT"].contains(&v[2])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||az.abs()>360.0||slope.abs()>20.0||!(1.0..=100000.0).contains(&span)||!(1.0..=12000.0).contains(&l)||gap<0.0||gap>20.0||gap>=l||!(10.0..=2000.0).contains(&w)||!(5.0..=1000.0).contains(&h)||t<=0.0||t>20.0||2.0*t>=w||t>=h||(v[2]=="ROUND"&&(h-w/2.0).abs()>0.000001){return Err("invalid gutter geometry".into());}
 let count=((span+gap)/(l+gap)).ceil();
 if count>500.0||span-(count-1.0)*(l+gap)<0.1{return Err("invalid gutter coverage or final piece".into());}
 if v[2]=="RECT"{gutter_geometry.insert(v[1].into(),(span,l,gap,w,t));}
 bracket_hosts.insert(v[1].into(),(span,l,gap));
 upvc_ids.insert(v[1].into());tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "UPVCFOLD" if v.len()==16=>{
 // UPVCFOLD id HIP|VALLEY x y z azimuth slope span stock_length lap left_run left_height right_run right_height thickness
 let n=v[3..16].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid roof fold dimension")).collect::<Result<Vec<_>,_>>()?;
 let (az,slope,span,l,lap,lr,lh,rr,rh,t)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10],n[11],n[12]);
 if !["HIP","VALLEY"].contains(&v[2])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||az.abs()>360.0||slope.abs()>75.0||(v[2]=="VALLEY"&&slope==0.0)||!(1.0..=100000.0).contains(&span)||!(1.0..=12000.0).contains(&l)||lap<0.0||lap>=l||!(1.0..=2000.0).contains(&lr)||!(1.0..=2000.0).contains(&rr)||lh<=0.0||rh<=0.0||lh>3.0*lr||rh>3.0*rr||t<=0.0||t>20.0||1.0+((span-l).max(0.0)/(l-lap)).ceil()>500.0{return Err("invalid roof fold geometry or coverage".into());}
 upvc_ids.insert(v[1].into());tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "UPVCRIDGE" if v.len()==13=>{
 // UPVCRIDGE id x y z span stock_length lap left_run left_drop right_run right_drop thickness
 let n=v[2..13].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid ridge dimension")).collect::<Result<Vec<_>,_>>()?;
 let (span,l,lap,lr,ld,rr,rd,t)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10]);
 if n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||!(1.0..=100000.0).contains(&span)||!(1.0..=12000.0).contains(&l)||lap<0.0||lap>=l||!(1.0..=2000.0).contains(&lr)||!(1.0..=2000.0).contains(&rr)||ld<=0.0||rd<=0.0||ld>lr*3.0||rd>rr*3.0||t<=0.0||t>20.0||1.0+((span-l).max(0.0)/(l-lap)).ceil()>500.0{return Err("invalid ridge geometry or coverage".into());}
 upvc_ids.insert(v[1].into());tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "UPVCFIX" if v.len()==16=>{
 upvc_ids.insert(v[1].into());
 // UPVCFIX id SELFDRILL|THROUGH material x y z screw_d screw_length head_af head_h washer_od washer_h cap_od cap_h nut_h
 let n=v[4..16].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid roofing kit dimension")).collect::<Result<Vec<_>,_>>()?;
 let (d,l,af,h,wo,wh,co,ch,nh)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10],n[11]);
 if !id(v[3])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||d<=0.0||d>50.0||l<=0.0||l>500.0||af<=d||af>100.0||h<=0.0||wo<=d||wh<=0.0||co<=wo||co<=af*2.0/3.0_f64.sqrt()||ch<h||co>200.0||l<=wh+nh||!((v[2]=="SELFDRILL"&&nh==0.0)||(v[2]=="THROUGH"&&nh>0.0&&nh<=50.0)){return Err("invalid roofing kit geometry".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "UPVCROOF" if v.len()==17=>{
 upvc_ids.insert(v[1].into());
 // UPVCROOF id x y z run rise span sheet_width sheet_length side_lap end_lap thickness min_slope_pct rib_height rib_pitch crest_width
 let n=v[2..17].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid UPVC roof dimension")).collect::<Result<Vec<_>,_>>()?;
 let (run,rise,span,w,l,sl,el,t,min_slope,rh,rp,cw)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9],n[10],n[11],n[12],n[13],n[14]);
 let slope_length=run.hypot(rise);
 if n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||run<=0.0||rise<=0.0||span<=0.0||run>100000.0||rise>100000.0||span>100000.0||w<=0.0||l<=0.0||sl<0.0||el<0.0||sl>=w||el>=l||t<=0.0||t>20.0||min_slope<=0.0||100.0*rise/run<min_slope||rh<=t||rp<=0.0||cw<=0.0||cw>=rp/2.0||w/rp>100.0{return Err("invalid UPVC roof geometry or minimum slope".into());}
 let cols=(1.0+((span-w).max(0.0)/(w-sl)).ceil()) as usize;
 let courses=(1.0+((slope_length-l).max(0.0)/(l-el)).ceil()) as usize;
 if cols.saturating_mul(courses)>500{return Err("UPVC sheet count exceeds limit".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "FASTENER" if v.len()==13=>{
 // FASTENER id BOLT|NUT|WASHER material x y z diameter length outer_size head_height roll_deg bore
 let n=v[4..13].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid fastener dimension")).collect::<Result<Vec<_>,_>>()?;
 let (d,l,s,h,roll,b)=(n[3],n[4],n[5],n[6],n[7],n[8]);
 if !id(v[3])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||!(0.5..=500.0).contains(&d)||s<=d||s>1000.0||roll.abs()>360.0{return Err("invalid fastener dimensions".into());}
 let valid=match v[2]{
 "BOLT"=>(0.5..=5000.0).contains(&l)&&(0.1..=500.0).contains(&h)&&b==0.0,
 "NUT"|"WASHER"=>l==0.0&&(0.1..=500.0).contains(&h)&&b>=d&&b<s,
 _=>false};
 if !valid{return Err("invalid fastener kind or bore".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "ANCHORPLATE" if v.len()==13=>{
 // ANCHORPLATE id material cx cy bottom_z width depth thickness hole_d pitch_x pitch_y roll_deg
 let n=v[3..13].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid anchor plate dimension")).collect::<Result<Vec<_>,_>>()?;
 let (w,h,t,d,px,py,roll)=(n[3],n[4],n[5],n[6],n[7],n[8],n[9]);
 if !id(v[2])||n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||!(1.0..=10000.0).contains(&w)||!(1.0..=10000.0).contains(&h)||!(0.1..=1000.0).contains(&t)||d<=0.0||px<=d||py<=d||px+d>=w||py+d>=h||roll.abs()>360.0{return Err("invalid anchor plate geometry or hole clearance".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "GLASSPANEL" if v.len()==10=>{
 let n=v[2..10].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid glass geometry")).collect::<Result<Vec<_>,_>>()?;
 let span=(n[3]-n[0]).hypot(n[4]-n[1]);
 if n.iter().any(|x|!x.is_finite())||n[..6].iter().any(|x|x.abs()>1000000.0)||!(1.0..=10000.0).contains(&span)||!(1.0..=5000.0).contains(&n[6])||!(1.0..=100.0).contains(&n[7]){return Err("invalid glass panel dimensions".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "PROFILE" if v.len()==15=>{
 // PROFILE id family material x1 y1 z1 x2 y2 z2 width height web flange roll_deg
 let n=v[4..15].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid open profile dimension")).collect::<Result<Vec<_>,_>>()?;
 let (w,h,tw,tf,roll)=(n[6],n[7],n[8],n[9],n[10]);
 if n.iter().any(|x|!x.is_finite())||n[..6].iter().any(|x|x.abs()>1000000.0)||!["I","H","U","C","L","T"].contains(&v[2])||!id(v[3])||w<=0.0||h<=0.0||w>10000.0||h>10000.0||tw<=0.0||tf<=0.0||tw>=w||tf>=h||(["I","H","U","C"].contains(&v[2])&&2.0*tf>=h)||roll.abs()>360.0{return Err("invalid open profile geometry".into());}
 let length=((n[3]-n[0]).powi(2)+(n[4]-n[1]).powi(2)+(n[5]-n[2]).powi(2)).sqrt();
 if !(0.1..=100000.0).contains(&length){return Err("invalid profile length".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "HELIXTUBE" if v.len()==13=>{
 // HELIXTUBE id material cx cy cz radius diameter wall start_deg sweep_deg rise catalog_ref
 let n=v[3..12].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid helix parameter")).collect::<Result<Vec<_>,_>>()?;
 let (r,d,t,start,sweep,rise)=(n[3],n[4],n[5],n[6],n[7],n[8]);
 let turns=sweep.abs()/360.0;
 if n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||!id(v[2])||!id(v[12])||d<=0.0||d>10000.0||t<=0.0||2.0*t>=d||r<=d||r>100000.0||!(0.0..360.0).contains(&start)||!(1.0..=720.0).contains(&sweep.abs())||rise<=0.0||rise>100000.0||rise/turns<2.0*d||((r*sweep.to_radians()).powi(2)+rise.powi(2)).sqrt()>100000.0{return Err("invalid helical tube geometry".into());}
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "BENDTUBE"|"RAINELBOW" if (v[0]=="BENDTUBE"&&v.len()==12)||(v[0]=="RAINELBOW"&&v.len()==14)=>{
 // BENDTUBE id material cx cy cz center_radius outer_d wall start_deg sweep_deg catalog_ref
 let n=v[3..11].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid bend parameter")).collect::<Result<Vec<_>,_>>()?;
 let (radius,d,t,start,sweep)=(n[3],n[4],n[5],n[6],n[7]);
 if n.iter().any(|x|!x.is_finite())||n[..3].iter().any(|x|x.abs()>1000000.0)||!id(v[2])||!id(v[11])||d<=0.0||d>10000.0||t<=0.0||2.0*t>=d||radius<=d/2.0||radius>100000.0||!(0.0..360.0).contains(&start)||sweep.abs()<0.1||sweep.abs()>360.0||radius*sweep.abs().to_radians()>100000.0{return Err("invalid circular tube bend".into());}
 if v[0]=="RAINELBOW"{
 let az=v[12].parse::<f64>().map_err(|_|"invalid elbow azimuth")?;
 let tilt=v[13].parse::<f64>().map_err(|_|"invalid elbow tilt")?;
 if !az.is_finite()||!tilt.is_finite()||az.abs()>360.0||tilt.abs()>180.0||sweep.abs()>180.0||d>2000.0||v[11]!="Custom"{return Err("invalid rainwater elbow orientation or dimensions".into());}
 upvc_ids.insert(v[1].into());
 }
 tubes.insert(v[1].into());structural.insert(v[1].into());
 },
 "TUBE"|"DOWNPIPE" if v.len()==14=>{
 // TUBE id shape material x1 y1 z1 x2 y2 z2 outer_w outer_h wall catalog_ref
 let n=v[4..13].iter().map(|x|x.parse::<f64>().map_err(|_|"invalid tube dimension")).collect::<Result<Vec<_>,_>>()?;
 if n.iter().any(|x|!x.is_finite())||n[..6].iter().any(|x|x.abs()>1000000.0)||!["ROUND","SQUARE","RECT"].contains(&v[2])||!id(v[3])||!id(v[13])||n[6]<=0.0||n[7]<=0.0||n[6]>10000.0||n[7]>10000.0||n[8]<=0.0||2.0*n[8]>=n[6].min(n[7])||(["ROUND","SQUARE"].contains(&v[2])&&n[6]!=n[7]){return Err("invalid hollow profile".into());}
 let length=((n[3]-n[0]).powi(2)+(n[4]-n[1]).powi(2)+(n[5]-n[2]).powi(2)).sqrt();
 if !(0.1..=100000.0).contains(&length){return Err("invalid tube length".into());}
 if v[0]=="DOWNPIPE"{
 if v[13]!="Custom"||n[5]>=n[2]||n[6]>2000.0||n[7]>2000.0{return Err("downpipe requires explicit dimensions and descending axis".into());}
 upvc_ids.insert(v[1].into());structural.insert(v[1].into());
 }
 tubes.insert(v[1].into());
 },
 "CURVEDSTAIR" if v.len()==13=>{
 let n=v[2..11].iter().map(|x|x.parse::<i64>().map_err(|_|"invalid curved stair parameter")).collect::<Result<Vec<_>,_>>()?;
 let (inner,outer,start,sweep,rise,count)=(n[3],n[4],n[5],n[6],n[7],n[8]);
 if n[..3].iter().any(|x|!(-1000000..=1000000).contains(x))||!(1..=100000).contains(&inner)||!(1..=100000).contains(&outer)||outer<=inner||outer-inner>10000||!(0..360).contains(&start)||!(-360..=360).contains(&sweep)||sweep==0||!(1..=2000).contains(&rise)||!(2..=100).contains(&count)||rise*count>100000||!id(v[11])||!id(v[12])||v[11]==v[12]{return Err("invalid curved stair dimensions".into());}
 stairs.insert(v[1].into());stair_ends.push((v[11].into(),v[12].into(),n[2],n[2]+rise*count));
 },
 "STAIR" if v.len()==12=>{
 let xyz=v[2..5].iter().map(|x|x.parse::<i64>().map_err(|_|"invalid stair origin")).collect::<Result<Vec<_>,_>>()?;
 let dims=v[6..10].iter().map(|x|x.parse::<i64>().map_err(|_|"invalid stair dimensions")).collect::<Result<Vec<_>,_>>()?;
 let (width,tread,rise,count)=(dims[0],dims[1],dims[2],dims[3]);
 if xyz.iter().any(|x|!(-1000000..=1000000).contains(x))||!["X+","X-","Y+","Y-"].contains(&v[5])||!(1..=10000).contains(&width)||!(1..=2000).contains(&tread)||!(1..=2000).contains(&rise)||!(2..=100).contains(&count)||!id(v[10])||!id(v[11])||v[10]==v[11]||tread*count>100000||rise*count>100000{return Err("invalid stair parameters".into());}
 flights.insert(v[1].into(),Flight{p:[xyz[0],xyz[1],xyz[2]],direction:v[5].into(),width,run:tread*count,lower:v[10].into(),upper:v[11].into()});
 stairs.insert(v[1].into());stair_ends.push((v[10].into(),v[11].into(),xyz[2],xyz[2]+rise*count));
 },
 "LANDING" if v.len()==8=>{let g=parse_geom(&v[2..])?;landings.insert(v[1].into(),g.clone());structural.insert(v[1].into());boxes.insert(v[1].into(),g);},
 "BOX" if v.len()==8=>{boxes.insert(v[1].to_string(),parse_geom(&v[2..])?);},
 "FOUNDATION" | "COLUMN" | "BEAM" | "SLAB" if v.len()==8=>{structural.insert(v[1].to_string());boxes.insert(v[1].to_string(),parse_geom(&v[2..])?);},
 "OPEN" if v.len()==9=>{opens.push((v[1].into(),v[2].into(),parse_geom(&v[3..])?));},
 _=>return Err("invalid record".into())
 } rows.push(l.clone());
 }
 for (key,list) in &brackets{
 let &(span,l,gap)=bracket_hosts.get(key).ok_or("gutter bracket host missing")?;
 for &(s,b,_,_) in list{
 let start=(s/(l+gap)).floor()*(l+gap);
 let end=(start+l).min(span);
 if s-b/2.0<=start||s+b/2.0>=end{return Err("bracket crosses gutter end or joint".into());}
 if let Some(outlets)=gutter_outlets.get(key){
 if outlets.iter().any(|(os,d,_,_)|(s-os).abs()<=(b+d)/2.0){return Err("bracket overlaps outlet".into());}
 }
 }
 }
 for (key,list) in &gutter_outlets{
 let &(span,l,gap,w,wall)=gutter_geometry.get(key).ok_or("outlets require existing rectangular gutter")?;
 for &(s,d,_,_) in list{
 let start=(s/(l+gap)).floor()*(l+gap);
 let end=(start+l).min(span);
 if d>=w-2.0*wall||s-d/2.0<=start||s+d/2.0>=end{return Err("outlet intersects gutter edge or joint".into());}
 }
 }
 if gutter_caps.keys().any(|(k,_)|!gutter_ids.contains(k)){return Err("gutter cap host missing".into());}
 if upvc_colors.keys().any(|k|!upvc_ids.contains(k)){return Err("UPVC color target missing".into());}
 for stair in headroom.keys(){if !stairs.contains(stair){return Err("headroom stair missing".into());}}
 for level in cuts.keys(){if !levels.contains_key(level){return Err("cut level missing".into());}}
 for (component,level) in &assignments {if (!boxes.contains_key(component)&&!tubes.contains(component))||!levels.contains_key(level){return Err("unknown component or level".into());}}
 for (ident,g) in &landings {let level=assignments.get(ident).ok_or("landing requires level assignment")?;if levels.get(level)!=Some(&(g.p[2]+g.s[2])){return Err("landing top elevation mismatch".into());}}
 for (lower,upper,start,end) in &stair_ends{if levels.get(lower)!=Some(start)||levels.get(upper)!=Some(end){return Err("stair endpoint elevation mismatch".into());}}
 for (a,l,b) in &links{
 let first=flights.get(a).ok_or("incoming flight missing")?;
 let second=flights.get(b).ok_or("outgoing flight missing")?;
 let landing=landings.get(l).ok_or("linked landing missing")?;
 let level=assignments.get(l).ok_or("linked landing level missing")?;
 if &first.upper!=level||&second.lower!=level||!touches_landing(first,landing,true)||!touches_landing(second,landing,false){return Err("stair link elevation or boundary discontinuity".into());}
 }
 if boxes.is_empty()&&stairs.is_empty()&&tubes.is_empty(){return Err("no components".into());}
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
#[test]fn stairs(){let a="LEVEL\tL0\t0";let b="LEVEL\tL1\t3000";assert!(validate(&lines(&[a,b,"STAIR\tS1\t0\t0\t0\tX+\t1000\t280\t150\t20\tL0\tL1"])).is_ok());assert!(validate(&lines(&[a,b,"STAIR\tS1\t0\t0\t0\tX+\t1000\t280\t150\t19\tL0\tL1"])).is_err());}
#[test]fn landings(){let l="LEVEL\tMid\t1500";let p="LANDING\tLanding1\t2800\t0\t1300\t1000\t1000\t200";assert!(validate(&lines(&[l,p,"AT\tLanding1\tMid"])).is_ok());assert!(validate(&lines(&[l,p])).is_err());assert!(validate(&lines(&["LEVEL\tMid\t1600",p,"AT\tLanding1\tMid"])).is_err());}
#[test]fn stair_links(){
 let data=lines(&["LEVEL\tLow\t0","LEVEL\tMid\t1500","LEVEL\tHigh\t3000","STAIR\tA\t0\t0\t0\tX+\t1000\t280\t150\t10\tLow\tMid","LANDING\tL\t2800\t0\t1300\t1000\t2200\t200","AT\tL\tMid","STAIR\tB\t2800\t1200\t1500\tX-\t1000\t280\t150\t10\tMid\tHigh","STAIRLINK\tA\tL\tB"]);
 assert!(validate(&data).is_ok());let mut bad=data.clone();bad[6]=bad[6].replace("2800\t1200","2799\t1200");assert!(validate(&bad).is_err());
}
#[test]fn curved_stairs(){
 let a="LEVEL\tLow\t0";let b="LEVEL\tHigh\t3000";
 assert!(validate(&lines(&[a,b,"CURVEDSTAIR\tArc\t0\t0\t0\t500\t1500\t0\t360\t150\t20\tLow\tHigh"])).is_ok());
 assert!(validate(&lines(&[a,b,"CURVEDSTAIR\tArc\t0\t0\t0\t1500\t500\t0\t360\t150\t20\tLow\tHigh"])).is_err());
 assert!(validate(&lines(&[a,b,"CURVEDSTAIR\tArc\t0\t0\t0\t500\t1500\t0\t720\t150\t20\tLow\tHigh"])).is_err());
}
#[test]fn hollow_profiles(){assert!(validate(&lines(&["TUBE\tP1\tROUND\tSteel\t0\t0\t0\t0\t0\t3000\t48.3\t48.3\t2.6\tCustom"])).is_ok());assert!(validate(&lines(&["TUBE\tP1\tROUND\tSteel\t0\t0\t0\t0\t0\t3000\t48.3\t48.3\t25\tCustom"])).is_err());}
#[test]fn open_profiles(){
 for k in ["I","H","U","C","L","T"]{
 let row=format!("PROFILE\tP1\t{k}\tSteel\t0\t0\t0\t0\t0\t3000\t100\t200\t6\t10\t90");
 assert!(validate(&[row.clone()]).is_ok());
 assert!(validate(&[row.replace("\t6\t10\t90","\t100\t10\t90")]).is_err());
 }
}
#[test]fn tube_bends(){
 assert!(validate(&lines(&["BENDTUBE\tB1\tSteel\t0\t0\t0\t300\t48.3\t2.6\t0\t-90\tCustom"])).is_ok());
 assert!(validate(&lines(&["BENDTUBE\tB1\tSteel\t0\t0\t0\t20\t48.3\t2.6\t0\t90\tCustom"])).is_err());
}
#[test]fn tube_helix(){
 assert!(validate(&lines(&["HELIXTUBE\tH1\tSteel\t0\t0\t0\t1000\t48.3\t2.6\t0\t360\t3000\tCustom"])).is_ok());
 assert!(validate(&lines(&["HELIXTUBE\tH1\tSteel\t0\t0\t0\t1000\t48.3\t2.6\t0\t720\t50\tCustom"])).is_err());
}
#[test]fn railing_expansion(){
 let row="RAILING\tR1\tSteel\t0\t0\t0\t3000\t0\t1500\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let result=validate(&lines(&[row])).unwrap();
 assert_eq!(result.len(),5);
 assert!(result.iter().any(|r|r.starts_with("TUBE\tR1_Post003\t")));
 assert!(validate(&lines(&[row,"TUBE\tR1_Rail\tROUND\tSteel\t0\t0\t0\t0\t0\t1000\t40\t40\t2\tCustom"])).is_err());
}
#[test]fn arc_railing_expansion(){
 let ring="ARCRAIL\tRing\tSteel\t0\t0\t0\t1000\t0\t360\t0\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let rows=validate(&lines(&[ring])).unwrap();
 assert_eq!(rows.len(),7);
 assert!(rows[0].starts_with("BENDTUBE\tRing_Rail\t"));
 let helix="ARCRAIL\tSpiral\tSteel\t0\t0\t0\t1000\t0\t-360\t3000\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let rows=validate(&lines(&[helix])).unwrap();
 assert_eq!(rows.len(),8);
 assert!(rows[0].starts_with("HELIXTUBE\tSpiral_Rail\t"));
}
#[test]fn railing_infill(){
 let rail="RAILING\tR1\tSteel\t0\t0\t0\t3000\t0\t0\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let fill="RAILINFILL\tR1\tSteel\t20\t1.5\t100\t100\tCustom";
 let rows=validate(&lines(&[rail,fill])).unwrap();
 assert_eq!(rows.iter().filter(|r|r.starts_with("TUBE\tR1_Fill")).count(),27);
 assert!(validate(&lines(&[rail,fill,fill])).is_err());
 assert!(validate(&lines(&[fill])).is_err());
}
#[test]fn railing_cross_members(){
 let rail="RAILING\tR1\tSteel\t0\t0\t0\t3000\t0\t0\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let cross="RAILCROSS\tR1\tSteel\t32\t2\t100\tCustom";
 let rows=validate(&lines(&[rail,cross])).unwrap();
 assert_eq!(rows.len(),6);
 assert!(rows.iter().any(|r|r.starts_with("TUBE\tR1_Cross00\t")));
 assert!(validate(&lines(&[rail,cross,cross])).is_err());
 assert!(validate(&lines(&[cross])).is_err());
 let arc="ARCRAIL\tR1\tSteel\t0\t0\t0\t1000\t0\t180\t0\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 assert!(validate(&lines(&[arc,cross])).unwrap().iter().any(|r|r.starts_with("BENDTUBE\tR1_Cross00\t")));
}
#[test]fn railing_glass(){
 let rail="RAILING\tR1\tSteel\t0\t0\t0\t3000\t0\t1500\t1000\t1200\t48.3\t2.6\t40\t2\tCustom\tCustom";
 let glass="RAILGLASS\tR1\t12\t100\t900\t10";
 let rows=validate(&lines(&[rail,glass])).unwrap();
 assert_eq!(rows.iter().filter(|r|r.starts_with("GLASSPANEL\tR1_Glass")).count(),3);
 assert!(validate(&lines(&[glass])).is_err());
 assert!(validate(&lines(&[rail,glass,glass])).is_err());
}
#[test]fn anchor_plates(){
 let good="ANCHORPLATE\tA1\tSteel\t0\t0\t0\t150\t150\t10\t14\t100\t100\t45";
 assert!(validate(&lines(&[good])).is_ok());
 assert!(validate(&lines(&[&good.replace("\t100\t100\t45","\t140\t100\t45")])).is_err());
}
#[test]fn fastener_dimensions(){
 let bolt="FASTENER\tB1\tBOLT\tSteel\t0\t0\t0\t12\t60\t19\t8\t0\t0";
 let nut="FASTENER\tN1\tNUT\tSteel\t0\t0\t0\t12\t0\t19\t10\t0\t12";
 let washer="FASTENER\tW1\tWASHER\tSteel\t0\t0\t0\t12\t0\t24\t2\t0\t13";
 assert!(validate(&lines(&[bolt,nut,washer])).is_ok());
 assert!(validate(&lines(&[&washer.replace("\t13","\t25")])).is_err());
}
#[test]fn upvc_long_sheets_and_kits(){
 let roof="UPVCROOF\tR1\t0\t0\t0\t11000\t2200\t3000\t1070\t11800\t70\t200\t2.5\t15\t37\t250\t40";
 assert!(validate(&lines(&[roof])).is_ok());
 let short=roof.replace("11800","5900");
 assert!(validate(&lines(&[&short])).is_ok());
 let kit="UPVCFIX\tK1\tSELFDRILL\tSteel\t0\t0\t0\t6.3\t76.2\t10\t4\t16\t2\t24\t8\t0";
 assert!(validate(&lines(&[kit])).is_ok());
 assert!(validate(&lines(&[&kit.replace("SELFDRILL","THROUGH")])).is_err());
}
#[test]fn upvc_colors(){
 let roof="UPVCROOF\tR1\t0\t0\t0\t5000\t1000\t3000\t1070\t5900\t70\t200\t2.5\t15\t37\t250\t40";
 let color="UPVCCOLOR\tR1\tA34B35";
 assert!(validate(&lines(&[roof,color])).is_ok());
 assert!(validate(&lines(&[roof,color,color])).is_err());
 assert!(validate(&lines(&[roof,"UPVCCOLOR\tR2\tFFFFFF"])).is_err());
 assert!(validate(&lines(&[roof,"UPVCCOLOR\tR1\tZZZZZZ"])).is_err());
}
#[test]fn upvc_ridge(){
 let ridge="UPVCRIDGE\tR1\t0\t0\t3000\t8000\t1000\t100\t200\t40\t200\t60\t2.5";
 assert!(validate(&lines(&[ridge,"UPVCCOLOR\tR1\tA34B35"])).is_ok());
 assert!(validate(&lines(&[&ridge.replace("\t1000\t100\t","\t1000\t1000\t")])).is_err());
}
#[test]fn upvc_flashing(){
 let wall="UPVCFLASH\tF1\tWALL\t0\t0\t3000\t90\t0\t5000\t1000\t100\t200\t150\t2.5";
 assert!(validate(&lines(&[wall,"UPVCCOLOR\tF1\t39704A"])).is_ok());
 assert!(validate(&lines(&[&wall.replace("WALL","EDGE")])).is_ok());
 assert!(validate(&lines(&[&wall.replace("\t1000\t100\t","\t1000\t1000\t")])).is_err());
}
#[test]fn upvc_fold(){
 let hip="UPVCFOLD\tH1\tHIP\t0\t0\t3000\t45\t20\t5000\t1000\t100\t200\t40\t250\t60\t2.5";
 assert!(validate(&lines(&[hip,"UPVCCOLOR\tH1\t39704A"])).is_ok());
 let valley=hip.replace("HIP","VALLEY");
 assert!(validate(&lines(&[&valley])).is_ok());
 assert!(validate(&lines(&[&valley.replace("\t45\t20\t","\t45\t0\t")])).is_err());
}
#[test]fn upvc_gutters(){
 let round="UPVCGUTTER\tG1\tROUND\t0\t0\t3000\t90\t-0.5\t8000\t3000\t3\t150\t75\t3";
 assert!(validate(&lines(&[round,"UPVCCOLOR\tG1\tE8E8DF"])).is_ok());
 assert!(validate(&lines(&[&round.replace("ROUND","RECT")])).is_ok());
 assert!(validate(&lines(&[&round.replace("\t150\t75\t3","\t150\t50\t3")])).is_err());
}
#[test]fn downpipe_geometry(){
 let pipe="DOWNPIPE\tD1\tROUND\tPVC\t0\t0\t3000\t0\t0\t0\t110\t110\t3\tCustom";
 assert!(validate(&lines(&[pipe,"UPVCCOLOR\tD1\tE8E8DF"])).is_ok());
 assert!(validate(&lines(&[&pipe.replace("ROUND","RECT")])).is_ok());
 assert!(validate(&lines(&[&pipe.replace("\t0\t0\t3000\t0\t0\t0","\t0\t0\t0\t0\t0\t3000")])).is_err());
}
#[test]fn rainwater_elbow(){
 let elbow="RAINELBOW\tE1\tPVC\t0\t0\t3000\t150\t110\t3\t0\t90\tCustom\t45\t90";
 assert!(validate(&lines(&[elbow,"UPVCCOLOR\tE1\tE8E8DF"])).is_ok());
 assert!(validate(&lines(&[&elbow.replace("\t45\t90","\t45\t181")])).is_err());
}
#[test]fn rain_fitting_dimensions(){
 let coupling="RAINFITTING\tC1\tCOUPLING\tPVC\t0\t0\t3000\t0\t0\t2900\t116\t116\t3";
 let reducer="RAINFITTING\tR1\tREDUCER\tPVC\t0\t0\t2900\t0\t0\t2800\t116\t86\t3";
 assert!(validate(&lines(&[coupling,reducer,"UPVCCOLOR\tC1\tE8E8DF"])).is_ok());
 assert!(validate(&lines(&[&coupling.replace("COUPLING","REDUCER")])).is_err());
 assert!(validate(&lines(&[&reducer.replace("\t86\t3","\t86\t44")])).is_err());
}
#[test]fn gutter_cap_refs(){
 let gutter="UPVCGUTTER\tG1\tROUND\t0\t0\t3000\t90\t-0.5\t8000\t3000\t3\t150\t75\t3";
 let cap="GUTTERCAP\tG1\tSTART\t3";
 assert!(validate(&lines(&[gutter,cap,"GUTTERCAP\tG1\tEND\t3"])).is_ok());
 assert!(validate(&lines(&[gutter,cap,cap])).is_err());
 assert!(validate(&lines(&[cap])).is_err());
}
#[test]fn gutter_outlet_refs(){
 let g="UPVCGUTTER\tG1\tRECT\t0\t0\t3000\t90\t-0.5\t8000\t3000\t3\t150\t75\t3";
 let o="GUTTEROUTLET\tG1\t1500\t110\t3\t80";
 assert!(validate(&lines(&[g,o])).is_ok());
 assert!(validate(&lines(&[g,o,o])).is_err());
 assert!(validate(&lines(&[o])).is_err());
 assert!(validate(&lines(&[&g.replace("RECT","ROUND"),o])).is_err());
 assert!(validate(&lines(&[g,&o.replace("1500","3000")])).is_err());
}
#[test]fn gutter_bracket_refs(){
 let g="UPVCGUTTER\tG1\tRECT\t0\t0\t3000\t90\t-0.5\t8000\t3000\t3\t150\t75\t3";
 let b="GUTTERBRACKET\tG1\t500\t30\t3\t1";
 assert!(validate(&lines(&[g,b])).is_ok());
 assert!(validate(&lines(&[&g.replace("RECT","ROUND"),b])).is_ok());
 assert!(validate(&lines(&[g,b,b])).is_err());
 assert!(validate(&lines(&[b])).is_err());
 assert!(validate(&lines(&[g,&b.replace("\t500\t","\t3000\t")])).is_err());
 assert!(validate(&lines(&[g,b,"GUTTEROUTLET\tG1\t500\t110\t3\t80"])).is_err());
}
#[test]fn fractional(){assert!(parse_geom(&["0","0","0","1.5","200","2600"]).is_err());}
}
