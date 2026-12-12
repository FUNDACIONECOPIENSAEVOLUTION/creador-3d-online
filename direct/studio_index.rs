// EcoBlend: exact vertex indexing, no external dependencies.
use std::collections::HashMap;
use std::io::{self, Read, Write};
fn main() -> io::Result<()> {
    let mut data = Vec::new();
    io::stdin().take(64*1024*1024+1).read_to_end(&mut data)?;
    if data.len()>64*1024*1024 || data.len()%72!=0 { std::process::exit(2); }
    let mut seen: HashMap<&[u8],u16> = HashMap::with_capacity((data.len()/24).min(65536));
    let mut vertices = Vec::with_capacity(data.len());
    let mut indices = Vec::with_capacity(data.len()/12);
    for v in data.chunks_exact(24) {
        let id = match seen.get(v) {
            Some(&n) => n,
            None => {
                if seen.len()>=65536 { std::process::exit(3); }
                let n = seen.len() as u16;
                seen.insert(v,n);
                vertices.extend_from_slice(v);
                n
            }
        };
        indices.extend_from_slice(&id.to_le_bytes());
    }
    let stdout = io::stdout();
    let mut out = stdout.lock();
    out.write_all(&vertices)?;
    out.write_all(&indices)?;
    out.flush()
}