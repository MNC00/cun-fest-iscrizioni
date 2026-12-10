import os
import subprocess
import sys
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.indirizzi_pubblici import url_base_https


def adesso():
    return datetime.now(timezone.utc)


def nella_finestra(istante):
    if istante.utcoffset() is None:
        raise ValueError("Il timestamp deve includere il fuso orario")
    locale = istante.astimezone(ZoneInfo("Europe/Rome"))
    return (locale.month, locale.day) <= (8, 30) and 8 <= locale.hour < 22


class NessunRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def richiedi(url):
    try:
        destinazione = url_base_https(url) + "/"
    except ValueError:
        return 1
    richiesta = Request(destinazione, headers={"Cache-Control": "no-cache"})
    opener = build_opener(NessunRedirect())
    if not nella_finestra(adesso()):
        return 2
    try:
        with opener.open(richiesta, timeout=60) as risposta:
            return 0 if 200 <= risposta.status < 300 else 1
    except (HTTPError, URLError, HTTPException, OSError):
        return 1


def esegui(url):
    if not nella_finestra(adesso()):
        print("Fuori dalla finestra prevista: nessuna richiesta a Render.")
        return 0
    try:
        destinazione = url_base_https(url)
    except ValueError as errore:
        print(str(errore), file=sys.stderr)
        return 1
    try:
        risultato = subprocess.run(
            [sys.executable, "-I", "-B", __file__, "--richiesta", destinazione],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=65,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Contatto Render non riuscito: tempo massimo superato.", file=sys.stderr)
        return 1
    except OSError:
        print("Contatto Render non riuscito: impossibile avviare il controllo.", file=sys.stderr)
        return 1
    if risultato.returncode == 2:
        print("Finestra terminata: nessuna richiesta a Render.")
        return 0
    if risultato.returncode != 0:
        print("Contatto Render non riuscito: errore o risposta HTTP non valida.", file=sys.stderr)
        return 1
    print("Contatto Render completato; non verifica la disponibilità dell'app o del database.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--richiesta":
        sys.exit(richiedi(sys.argv[2]))
    if len(sys.argv) != 1:
        sys.exit("Argomenti non validi")
    sys.exit(esegui(os.environ.get("CUN_FEST_URL", "")))
