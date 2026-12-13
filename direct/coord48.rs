use std::io::{self,BufRead};
fn main(){
    let mut seg:Vec<(String,[i64;6])>=Vec::new();
    for line in io::stdin().lock().lines(){
        let line=line.unwrap();
        let mut fields=line.split_whitespace();
        let k=fields.next().unwrap().to_string();
        let xyz:[i64;6]=fields.map(|v|v.parse::<i64>().unwrap()).collect::<Vec<_>>().try_into().unwrap();
        for (i,(h,b)) in seg.iter().enumerate(){
            if *h!=k && (0..3).all(|j|xyz[j].min(xyz[j+3])<=b[j].max(b[j+3]) && b[j].min(b[j+3])<=xyz[j].max(xyz[j+3])){
                println!("{} {}",i,seg.len());
            }
        }
        seg.push((k,xyz));
    }
}