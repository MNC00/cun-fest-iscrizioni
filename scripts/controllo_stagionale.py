import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo


MAX_RISPOSTA = 1024 * 1024


def adesso():
    return datetime.now(timezone.utc)


def in_periodo(istante):
    if istante.utcoffset() is None:
        raise ValueError("Il timestamp deve includere il fuso orario")
    data = istante.astimezone(ZoneInfo("Europe/Rome")).date()
    return (data.month, data.day) <= (8, 30)


def url_iscrizione(url):
    try:
        parti = urlsplit(url)
        if (
            parti.scheme != "https"
            or not parti.hostname
            or parti.username is not None
            or parti.password is not None
            or parti.path not in ("", "/")
            or parti.query
            or parti.fragment
            or any(carattere.isspace() for carattere in url)
        ):
            raise ValueError
        _ = parti.port
    except ValueError:
        raise ValueError("Indicare l'URL HTTPS base dell'app, senza credenziali, percorso o parametri") from None
    return f"{url.rstrip('/')}/iscriviti"


class NessunRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class FormIscrizione(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nel_form = False
        self.form_completo = False
        self.html_completo = False

    def handle_starttag(self, tag, attrs):
        if tag == "form" and dict(attrs).get("id") == "form-iscrizione":
            self.nel_form = True

    def handle_endtag(self, tag):
        if tag == "form" and self.nel_form:
            self.form_completo = True
            self.nel_form = False
        if tag == "html":
            self.html_completo = True


def controlla_pagina(url):
    richiesta = Request(url, headers={"Cache-Control": "no-cache", "Pragma": "no-cache"})
    try:
        with build_opener(NessunRedirect()).open(richiesta, timeout=60) as risposta:
            if risposta.status != 200:
                return False
            lunghezza = risposta.getheader("Content-Length")
            corpo = risposta.read(MAX_RISPOSTA + 1)
        if len(corpo) > MAX_RISPOSTA:
            return False
        if lunghezza is not None and int(lunghezza) != len(corpo):
            return False
        parser = FormIscrizione()
        parser.feed(corpo.decode("utf-8", errors="strict"))
        parser.close()
        return parser.form_completo and parser.html_completo
    except (HTTPError, URLError, HTTPException, OSError, UnicodeError, ValueError):
        return False


def esegui(url, evento="schedule", conferma_fuori_stagione=False):
    try:
        destinazione = url_iscrizione(url)
    except ValueError as errore:
        print(str(errore), file=sys.stderr)
        return 1

    deroga = evento == "workflow_dispatch" and conferma_fuori_stagione is True
    for tentativo in range(1, 4):
        if not in_periodo(adesso()) and not deroga:
            if tentativo == 1:
                if evento == "workflow_dispatch":
                    print("Fuori stagione: conferma esplicita necessaria.", file=sys.stderr)
                    return 1
                print("Fuori dal periodo attivo: nessun controllo eseguito.")
                return 0
            print("Periodo terminato prima del completamento del controllo.", file=sys.stderr)
            return 1
        try:
            risultato = subprocess.run(
                [sys.executable, "-I", "-S", "-B", __file__, "--richiesta", destinazione],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
                check=False,
            )
            if risultato.returncode == 0:
                print("Controllo della pagina completato.")
                return 0
            motivo = "risposta non verificabile"
        except subprocess.TimeoutExpired:
            motivo = "tempo massimo superato"
        except OSError:
            motivo = "impossibile avviare il controllo locale"
        print(f"Controllo non riuscito ({motivo}): tentativo {tentativo} di 3.", file=sys.stderr)
        if tentativo < 3:
            time.sleep(20)
    return 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--richiesta":
        sys.exit(0 if controlla_pagina(sys.argv[2]) else 1)
    if len(sys.argv) != 1:
        sys.exit("Argomenti non validi")
    conferma = os.environ.get("CUN_FEST_CONFERMA_FUORI_STAGIONE", "")
    if conferma not in ("", "false", "true"):
        sys.exit("Valore di conferma fuori stagione non valido")
    sys.exit(esegui(
        os.environ.get("CUN_FEST_URL", ""),
        evento=os.environ.get("GITHUB_EVENT_NAME", "schedule"),
        conferma_fuori_stagione=conferma == "true",
    ))
