from pathlib import Path
import argparse, datetime, hashlib, re, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parent
NAME = "sial-operations-intelligence"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def manifest(tag):
    entries = {}
    for line in git("ls-tree", "-rz", tag, "--", NAME).split(b"\0"):
        if not line:
            continue
        meta, path = line.split(b"\t", 1)
        mode, kind, oid = meta.split()
        if mode != b"100644" or kind != b"blob":
            raise SystemExit("Entrada no admitida")
        entries[Path(path.decode()).relative_to(NAME)] = oid.decode()
    if Path("SKILL.md") not in entries:
        raise SystemExit("Versión sin SKILL.md")
    return entries


def files(folder):
    result = {}
    for p in folder.rglob("*"):
        if p.is_symlink():
            raise SystemExit("Revisar enlaces locales")
        if p.is_file() and not ("__pycache__" in p.parts and p.suffix == ".pyc"):
            data = p.read_bytes()
            result[p.relative_to(folder)] = hashlib.sha1(
                b"blob %d\0" % len(data) + data).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.home()/".agents"/"skills")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    tags = [t for t in git("tag","--sort=-version:refname").decode().splitlines()
            if re.fullmatch(r"v\d+\.\d+\.\d+",t)]
    if not tags or git("rev-parse", "HEAD") != git("rev-list","-1",tags[0]):
        raise SystemExit("Usa un clon limpio de la última etiqueta estable")
    tag = tags[0]
    expected = manifest(tag)
    base = args.root.expanduser().resolve()
    dest = base/NAME
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        raise SystemExit("Revisar destino antes de instalar")
    current = files(dest) if dest.exists() else None
    previous = None
    if current is not None:
        previous = next((t for t in tags if manifest(t)==current), None)
        if not previous:
            raise SystemExit("Cambios locales o versión desconocida. Se conservó la instalación.")
    print(previous or "Sin instalar", "->", tag, dest)
    if args.check:
        return
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base.parent) as tmp:
        stage = Path(tmp)/NAME
        for path, oid in expected.items():
            target = stage/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(git("cat-file","blob",oid))
        if files(stage)!=expected:
            raise SystemExit("Copia incompleta")
        subprocess.run([sys.executable,"-B","-m","unittest","discover","tests"],cwd=stage,check=True)
        if current == expected:
            print("Ya actualizada")
            return
        backup = base.parent/("backup-"+NAME+"-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        if current is not None:
            if files(dest)!=current:
                raise SystemExit("El destino cambió durante la prueba")
            dest.rename(backup)
            print("Respaldo",backup)
        try:
            stage.rename(dest)
            if files(dest)!=expected:
                raise RuntimeError("Verificación fallida")
        except Exception:
            if dest.exists() and not stage.exists():
                dest.rename(stage)
            if backup.exists():
                backup.rename(dest)
            raise
    print("Instalada y verificada",tag)


if __name__ == "__main__":
    main()
