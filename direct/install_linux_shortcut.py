#!/usr/bin/env python3
"""Install a local desktop shortcut, without changing the stable launcher."""
import pathlib, subprocess, shlex, sys, os
root=pathlib.Path(__file__).resolve().parent
def quote(s):
    return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')+'"'
def main():
    wrapper=root/'freecad_linux.sh'
    wrapper.chmod(wrapper.stat().st_mode | 0o100)
    desktop=pathlib.Path(subprocess.check_output(['xdg-user-dir','DESKTOP'],text=True).strip())
    appdir=pathlib.Path.home()/'.local/share/applications'
    data='[Desktop Entry]\nType=Application\nName=EcoBlend Studio\nComment=Local CAD and 3D studio\nExec='+quote(sys.executable)+' '+quote(root/'studio_launcher_linux.py')+'\nIcon=applications-graphics\nTerminal=true\nCategories=Graphics;Engineering;\n'
    for folder in (desktop,appdir):
        folder.mkdir(parents=True,exist_ok=True)
        target=folder/'ecoblend-studio.desktop'
        if target.exists() and target.read_text()!=data:
            raise SystemExit('Existing shortcut differs; preserved: '+str(target))
        target.write_text(data)
        target.chmod(0o755)
        print(target)
if __name__=='__main__': main()
