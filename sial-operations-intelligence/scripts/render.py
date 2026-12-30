"""Renderiza el corte en un perfil temporal aislado del navegador del operador."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from operations import time
from standard import document


def browser_path():
    configured = os.getenv("SIAL_CHROME")
    if configured:
        if not Path(configured).is_file():
            raise ValueError("SIAL_CHROME debe apuntar al ejecutable del navegador")
        return configured
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.getenv(key):
            for part in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
                candidates.append(Path(os.environ[key])/part)
    for path in candidates:
        if path.is_file():
            return str(path)
    raise ValueError("No se encontró Chrome, Edge o Chromium. Configura SIAL_CHROME.")


def publish(report, output, previous=None):
    from quality import layout,evidence
    from transport import reconcile
    reconcile(report)
    evidence(report)
    from review import review
    review(report)
    executive, full = document(report,previous)
    layout(report,executive,full)
    folder = output.resolve()/report["day"]/time(report["cut"]).strftime("%Y%m%d-%H%M%S-%f")
    if folder.exists():
        raise FileExistsError("El corte ya existe. Conservarlo y elegir otra carpeta.")
    folder.parent.mkdir(parents=True,exist_ok=True)
    publish_daily(folder, executive, full, report)


def publish_daily(folder,executive,full,report):
    import pymupdf
    chrome=browser_path()
    with tempfile.TemporaryDirectory(dir=folder.parent,ignore_cleanup_errors=True) as tmp:
        root=Path(tmp)
        page=root/'summary.html'
        page.write_text(executive,encoding='utf8')
        raw=root/'raw.pdf'
        with pymupdf.open() as result:
            for attempt in range(4):
                raw = print_page(chrome, root, page, attempt)
                with pymupdf.open(raw) as pdf:
                    if len(pdf)==1:
                        result.insert_pdf(pdf)
                        break
                    import re
                    page.write_text(re.sub(r'size:1600px [0-9]+px',f'size:1600px {int(pdf[0].rect.height*2.8)}px',page.read_text('utf8')),encoding='utf8')
                raw.unlink()
            if len(result)!=1:
                raise ValueError("Matriz demasiado larga. Revisar el corte antes de publicar.")
            sheet=result[0]
            blocks=sheet.get_text('blocks')
            bottom=max(b[3] for b in blocks)+24
            if bottom>sheet.rect.height or "crossdocking" not in sheet.get_text().lower():
                raise ValueError("Resumen incompleto")
            sheet.set_cropbox(pymupdf.Rect(0,0,sheet.rect.width,bottom))
            stage=root/'report'
            stage.mkdir()
            result.save(stage/'reporte.pdf')
            scale=min(2,30000/bottom)
            from quality import visual
            image=sheet.get_pixmap(matrix=pymupdf.Matrix(scale,scale))
            visual(sheet,image,report)
            image.save(stage/'ejecutivo.png')
        (stage/'detalle.html').write_text(full,encoding='utf8')
        (stage/'corte.json').write_text(json.dumps(report,ensure_ascii=False),'utf8')
        folder.parent.mkdir(parents=True,exist_ok=True)
        if folder.exists():
            raise FileExistsError(folder)
        stage.rename(folder)
        print(folder)

def print_page(chrome, root, page, attempt):
    """Cada intento usa un perfil privado y un PDF distinto."""
    import pymupdf
    for n in range(2):
        suffix = f"{attempt}-{n}"
        raw = root / f"raw-{suffix}.pdf"
        args = [chrome, "--headless", "--no-first-run", "--disable-background-networking",
                "--user-data-dir="+str(root/("profile-"+suffix)), "--no-pdf-header-footer",
                "--print-to-pdf="+str(raw), page.as_uri()]
        if n:
            args[1:2] = ["--headless=new", "--disable-gpu", "--disable-extensions"]
        try:
            subprocess.run(args, check=True, timeout=55, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            pass
        try:
            with pymupdf.open(raw) as pdf:
                if not pdf.is_repaired and len(pdf) and "Crossdocking" in pdf[-1].get_text():
                    return raw
                if not pdf.is_repaired and len(pdf)>1:
                    return raw
        except (OSError, RuntimeError, ValueError):
            pass
    raise ValueError("No se obtuvo un PDF íntegro tras dos intentos en perfiles separados")
