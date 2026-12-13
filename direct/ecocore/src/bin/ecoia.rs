//! Interactive prototype. No daemon, startup registration, arbitrary shell or remote transport.
use std::io::{self, Write};
use std::process::Command;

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
fn main() -> io::Result<()> {
    println!("ECOIA | Sesion local experimental. Comandos: visor, panel, ayuda, salir.");
    loop {
        print!("ECOIA> "); io::stdout().flush()?;
        let mut s=String::new();
        if io::stdin().read_line(&mut s)?==0 {break;}
        match parse(&s) {
            Some(Action::Exit)=>break,
            Some(Action::Help)=>println!("visor | panel | salir"),
            Some(Action::Viewer)=>if let Err(e)=open_local("http://127.0.0.1:8788/"){eprintln!("{e}")},
            Some(Action::Panel)=>if let Err(e)=open_local("http://127.0.0.1:8787/"){eprintln!("{e}")},
            None=>println!("Orden no reconocida. No se ejecuto nada.")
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
