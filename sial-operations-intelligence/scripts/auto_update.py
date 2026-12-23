"""Comprobación previa al reporte, sin sesiones ni datos operativos."""
from contextlib import contextmanager
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

URL = "https://github.com/jsalgueroban/SIAL-TRACEABILITY.git"
SKILL = Path(__file__).resolve().parents[1]
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def version(folder):
    text = (folder / "SKILL.md").read_text("utf-8-sig")
    match = re.search(r"^Versión ([0-9]+\.[0-9]+\.[0-9]+)\.", text, re.M)
    if not match:
        raise ValueError("Versión local desconocida")
    return "v" + match[1]


def newest(refs):
    pairs = {}
    for line in refs.splitlines():
        oid, ref = line.split()
        tag = ref.removeprefix("refs/tags/")
        match = TAG.fullmatch(tag)
        if match and ref.startswith("refs/tags/"):
            pairs[tuple(map(int, match.groups()))] = (tag, oid)
    if not pairs:
        raise ValueError("Sin etiquetas estables")
    return pairs[max(pairs)]


@contextmanager
def exclusive(root):
    # El SO libera el bloqueo al terminar el proceso, incluso si se interrumpe.
    with (root.parent / ".sial-traceability.lock").open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def git(cwd, *args, timeout=15):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never",
               GIT_ASKPASS="", SSH_ASKPASS="")
    return subprocess.check_output(
        ["git", "-c", "credential.interactive=false", "-c", "http.followRedirects=false", *args],
        cwd=cwd, env=env, timeout=timeout, stdin=subprocess.DEVNULL,
        stderr=subprocess.PIPE, encoding="utf-8", errors="replace").strip()


def update(folder=SKILL):
    root = folder.parent
    with exclusive(root):
        current = version(folder)
        tag, oid = newest(git(root, "ls-remote", "--refs", "--tags", URL))
        if tuple(map(int, tag[1:].split("."))) <= tuple(map(int, current[1:].split("."))):
            return "VIGENTE " + current
        temp = Path("D:/Cache/Temp") if os.name == "nt" else None
        with tempfile.TemporaryDirectory(dir=temp if temp and temp.is_dir() else None) as work:
            repo = Path(work) / "release"
            git(work, "clone", "--no-checkout", "--branch", "main", URL, str(repo), timeout=60)
            if git(repo, "rev-parse", "refs/tags/"+tag) != oid:
                raise ValueError("Etiqueta modificada durante la consulta")
            git(repo, "merge-base", "--is-ancestor", "refs/tags/"+current, "refs/tags/"+tag)
            git(repo, "merge-base", "--is-ancestor", "refs/tags/"+tag, "origin/main")
            git(repo, "switch", "--detach", "refs/tags/"+tag)
            if git(repo, "status", "--porcelain") or version(repo / folder.name) != tag:
                raise ValueError("Versión inconsistente")
            # El instalador valida que la copia sea conocida, prueba en staging,
            # comprueba de nuevo el destino y lo respalda antes de reemplazarlo.
            command = [sys.executable, "-B", "install.py", "--root", str(root)]
            for flags in (["--check"], [], ["--check"]):
                subprocess.run(command+flags, cwd=repo, stdin=subprocess.DEVNULL, check=True)
            if version(folder) != tag:
                raise ValueError("No se pudo verificar la versión activa")
            return "ACTUALIZADA "+current+" -> "+tag


def main():
    try:
        print(update())
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        if not (SKILL / "SKILL.md").is_file():
            raise SystemExit("Revisar instalación antes de continuar") from exc
        print("SIN ACTUALIZAR ·", type(exc).__name__, "· versión instalada", version(SKILL))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
