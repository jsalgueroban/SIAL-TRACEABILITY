"""Reserva cooperativa local. Nunca manipula Chrome."""
import argparse
import json
import os
from pathlib import Path
import re
import time
import uuid


def reserve(path, action, owner, now=None):
    if not re.fullmatch("[a-f0-9]{32}", owner):
        raise ValueError("Identificador de ejecución inválido")
    now = time.time() if now is None else now
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as guard:
        guard.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(guard.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(guard, fcntl.LOCK_EX)
        state = path.with_suffix(".state")
        record = json.loads(state.read_text()) if state.exists() else {}
        same = record.get("owner") == owner
        if action == "release":
            if not same:
                return "NOT_OWNER"
            state.unlink()
            return "RELEASED"
        if action != "claim":
            raise ValueError("Acción inválida")
        if not same and record.get("until", 0) > now:
            return "BUSY"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(dict(owner=owner, until=now+600)))
        tmp.replace(state)
        return "CLAIMED"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["start","claim","release"])
    parser.add_argument("owner",nargs="?")
    args=parser.parse_args()
    if args.action=="start":
        print(uuid.uuid4().hex)
    else:
        result=reserve(Path.home()/".sial-operations"/"chrome.guard",args.action,args.owner or "")
        print(result)
        raise SystemExit(0 if result in ("CLAIMED","RELEASED") else 2)
