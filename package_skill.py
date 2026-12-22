import hashlib, re, subprocess, sys, zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
src = root / "sial-operations-intelligence"
v = sys.argv[1]
if not re.fullmatch(r"\d+\.\d+\.\d+",v) or f"Versión {v}." not in (src/"SKILL.md").read_text("utf8"):
    raise SystemExit("Revisar versión")
subprocess.run([sys.executable,"-B","-m","unittest","discover","tests"],cwd=src,check=True)
out=root/"dist"/f"{src.name}-v{v}.zip"
files=subprocess.check_output(["git","ls-files","-z","--",src.name],cwd=root).decode().split("\0")[:-1]
if not files or any(Path(f).suffix not in {".ttf",".md",".py",".css",".svg",".png",".txt",".yaml",".json"} or (f.endswith(".json") and Path(f).name not in {"demo.json","approved.json"}) for f in files):
    raise SystemExit("Revisar archivos versionados")
with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(root/f,f)
with (out.parent/"SHA256SUMS").open("a",encoding="ascii") as log:
    log.write(hashlib.sha256(out.read_bytes()).hexdigest()+"  "+out.name+"\n")
