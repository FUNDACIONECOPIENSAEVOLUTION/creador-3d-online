//! Single-storey collision primitive. Units: metres. Not a physics engine.
#[derive(Clone, Copy, Debug)]
pub struct Rect { pub min_x:f64, pub min_z:f64, pub max_x:f64, pub max_z:f64 }
impl Rect {
    pub fn valid(&self)->bool {
        [self.min_x,self.min_z,self.max_x,self.max_z].iter().all(|v|v.is_finite())
        && self.min_x<=self.max_x && self.min_z<=self.max_z
    }
}
pub fn blocked(x:f64,z:f64,r:f64,floor:Rect,walls:&[Rect])->bool {
    if !x.is_finite() || !z.is_finite() || !r.is_finite() || r<=0.0 || !floor.valid() {
        return true;
    }
    if x<floor.min_x+r || x>floor.max_x-r || z<floor.min_z+r || z>floor.max_z-r {
        return true;
    }
    walls.iter().any(|b| {
        if !b.valid() { return true; }
        let dx=x-x.clamp(b.min_x,b.max_x);
        let dz=z-z.clamp(b.min_z,b.max_z);
        dx*dx+dz*dz<=r*r
    })
}
pub fn slide(mut x:f64,mut z:f64,dx:f64,dz:f64,r:f64,floor:Rect,walls:&[Rect])->Option<(f64,f64)> {
    if blocked(x,z,r,floor,walls) || !dx.is_finite() || !dz.is_finite() {return None;}
    let n=(dx.hypot(dz)/0.05).ceil().max(1.0);
    if n>100.0 {return None;}
    for _ in 0..n as usize {
        if !blocked(x+dx/n,z,r,floor,walls) {x+=dx/n;}
        if !blocked(x,z+dz/n,r,floor,walls) {z+=dz/n;}
    }
    Some((x,z))
}
#[cfg(test)]
mod tests {
    use super::*;
    const FLOOR:Rect=Rect{min_x:0.,min_z:0.,max_x:8.,max_z:6.};
    const WALLS:[Rect;2]=[
        Rect{min_x:3.9,min_z:0.,max_x:4.1,max_z:2.5},
        Rect{min_x:3.9,min_z:3.4,max_x:4.1,max_z:6.}
    ];
    #[test] fn wall_blocks(){assert!(slide(3.,1.,2.,0.,0.22,FLOOR,&WALLS).unwrap().0<3.69);}
    #[test] fn doorway_passes(){assert!(slide(3.,2.95,2.,0.,0.22,FLOOR,&WALLS).unwrap().0>4.9);}
    #[test] fn boundary_blocks(){assert!(blocked(0.1,2.,0.22,FLOOR,&WALLS));}
    #[test] fn wall_slides(){let (x,z)=slide(3.6,1.,0.6,0.6,0.22,FLOOR,&WALLS).unwrap();assert!(x<3.69&&z>1.5);}
    #[test] fn invalid_blocks(){assert!(blocked(f64::NAN,2.,0.22,FLOOR,&WALLS));}
}
