//! Interactive prototype. No daemon, startup registration, arbitrary shell or remote transport.
use std::io::{self, Write};
use std::process::Command;
use std::path::Path;

#[derive(Debug, PartialEq)]
enum Action { Viewer, Panel, Exit, Help }
fn parse(s: &str) -> Option<Action> {
    match s.trim().to_lowercase().as_str() {
        "visor" | "abre visor" => Some(Action::Viewer),
        "panel" | "abre ecoblend" => Some(Action::Panel),
        "salir" | "apagar" => Some(Action::Exit),
        "ayuda" => Some(Action::Help),
        _ => None
    }
}
#[cfg(windows)]
fn open_local(url: &str) -> io::Result<()> {
    // Fixed targets only. Never interpolate model output into a shell.
    if !matches!(url, "http://127.0.0.1:8787/" | "http://127.0.0.1:8788/") {
        return Err(io::Error::new(io::ErrorKind::PermissionDenied,"URL denied"));
    }
    Command::new("explorer.exe").arg(url).spawn().map(|_| ())
}
#[cfg(not(windows))]
fn open_local(_: &str) -> io::Result<()> {
    Err(io::Error::new(io::ErrorKind::Unsupported,"Windows adapter only"))
}
fn consult(query: &str) -> io::Result<()> {
    if query.is_empty() || query.chars().count()>1000 {
        return Err(io::Error::new(io::ErrorKind::InvalidInput,"Consulta invalida"));
    }
    // Explicit local configuration; paths never originate from the model.
    let python=std::env::var_os("ECOIA_PYTHON").ok_or_else(||io::Error::new(io::ErrorKind::NotFound,"Configure ECOIA_PYTHON"))?;
    let direct=std::env::var_os("ECOIA_DIRECT").ok_or_else(||io::Error::new(io::ErrorKind::NotFound,"Configure ECOIA_DIRECT"))?;
    let script=Path::new(&direct).join("ecoia_local_tools.py");
    if !Path::new(&python).is_absolute() || !script.is_absolute() || !script.is_file() {
        return Err(io::Error::new(io::ErrorKind::NotFound,"Ruta local no valida"));
    }
    let status=Command::new(python).arg("-I").arg("-c")
        .arg("import runpy,sys,pathlib; p=pathlib.Path(sys.argv.pop(1));sys.path.insert(0,str(p.parent));runpy.run_path(str(p),run_name='__main__')")
        .arg(script).arg(query).status()?;
    if !status.success(){return Err(io::Error::other("Herramienta local no completada"));}
    Ok(())
}
fn main() -> io::Result<()> {
    println!("ECOIA | Sesion local experimental. Comandos: visor, panel, ayuda, salir; consulta: <instruccion>.");
    loop {
        print!("ECOIA> "); io::stdout().flush()?;
        let mut s=String::new();
        if io::stdin().read_line(&mut s)?==0 {break;}
        match parse(&s) {
            Some(Action::Exit)=>break,
            Some(Action::Help)=>println!("visor | panel | salir"),
            Some(Action::Viewer)=>if let Err(e)=open_local("http://127.0.0.1:8788/"){eprintln!("{e}")},
            Some(Action::Panel)=>if let Err(e)=open_local("http://127.0.0.1:8787/"){eprintln!("{e}")},
            None=>{if let Some(query)=s.trim().strip_prefix("consulta:"){if let Err(e)=consult(query.trim()){eprintln!("{e}");}}else{println!("Orden no reconocida. Use consulta: para tareas de inspeccion.");}}
        }
    }
    // This prototype starts no model or service and owns no long-running child.
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn commands(){assert_eq!(parse(" Abre visor "),Some(Action::Viewer));assert_eq!(parse("apagar"),Some(Action::Exit));}
    #[test] fn denies_unknown(){assert_eq!(parse("visor & powershell"),None);assert_eq!(parse("delete files"),None);}
}
