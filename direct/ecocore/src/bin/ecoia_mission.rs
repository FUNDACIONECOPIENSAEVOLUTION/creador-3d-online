//! Local architecture mission preflight. No remote transport or engine execution.
use std::path::Path;
fn dimensions(w:f64,d:f64,h:f64)->bool {
    [w,d,h].iter().all(|v|v.is_finite()) && (1.0..=100.0).contains(&w) && (1.0..=100.0).contains(&d) && (2.0..=6.0).contains(&h)
}
fn source_kind(p:&Path)->Option<&'static str>{
    match p.extension()?.to_str()?.to_ascii_lowercase().as_str(){
        "pdf"=>Some("pdf"), "dxf"=>Some("dxf"), "png"|"jpg"|"jpeg"=>Some("image"),
        "step"|"stp"|"fcstd"=>Some("cad"), "blend"|"glb"|"gltf"|"obj"|"fbx"=>Some("model"),
        "geojson"|"kml"=>Some("map"), _=>None
    }
}
fn main(){
    let a:Vec<String>=std::env::args().collect();
    if a.len()!=5 {eprintln!("Usage: ecoia_mission SOURCE WIDTH_M DEPTH_M HEIGHT_M");std::process::exit(2);}
    let p=Path::new(&a[1]);
    let v:Vec<f64>=a[2..].iter().filter_map(|s|s.parse().ok()).collect();
    if v.len()!=3 || !dimensions(v[0],v[1],v[2]) || !p.is_absolute() || !p.is_file() || source_kind(p).is_none(){
        eprintln!("Invalid local source or dimensions");std::process::exit(2);
    }
    println!("source_kind={} width_m={} depth_m={} height_m={} area_m2={} status=preflight_only geometry_verified=false",source_kind(p).unwrap(),v[0],v[1],v[2],v[0]*v[1]);
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn valid(){assert!(dimensions(8.,6.,2.6));}
 #[test] fn invalid(){assert!(!dimensions(f64::NAN,6.,2.6));assert!(!dimensions(8.,6.,0.));}
 #[test] fn types(){assert_eq!(source_kind(Path::new("plan.PDF")),Some("pdf"));assert_eq!(source_kind(Path::new("script.exe")),None);}
}
