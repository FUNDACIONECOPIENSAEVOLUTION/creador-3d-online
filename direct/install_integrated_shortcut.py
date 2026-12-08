"""Install separate integrated desktop shortcut, preserving old shortcut."""
import pathlib, subprocess, sys
from install_linux_shortcut import quote
def main():
 root=pathlib.Path(__file__).resolve().parent
 desktop=pathlib.Path(subprocess.check_output(["xdg-user-dir","DESKTOP"],text=True).strip())
 data="[Desktop Entry]\nType=Application\nName=EcoBlend Studio Integral\nExec="+quote(sys.executable)+" "+quote(root/"studio_launcher_integrated_linux.py")+"\nIcon=applications-graphics\nTerminal=true\nCategories=Graphics;Engineering;\n"
 for folder in (desktop,pathlib.Path.home()/".local/share/applications"):
  folder.mkdir(parents=True,exist_ok=True)
  target=folder/"ecoblend-integral.desktop"
  if target.exists() and target.read_text()!=data: raise SystemExit("Existing shortcut preserved: "+str(target))
  target.write_text(data);target.chmod(0o755);print(target)
if __name__=="__main__": main()
