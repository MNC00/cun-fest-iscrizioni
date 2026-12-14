import asyncio
import json
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

if sys.argv[1:] != ["--traffico"]:
    raise SystemExit("Uso: python -I -B browser-tests\\traffico.py --traffico")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server_isolato as ambiente


NUMERO = 50
TIMEOUT = 30


async def fase(porta, metodo, corpi):
    connessioni = await asyncio.gather(
        *(asyncio.wait_for(asyncio.open_connection("127.0.0.1", porta), timeout=TIMEOUT) for _ in corpi),
        return_exceptions=True,
    )
    errori_connessione = [str(c) for c in connessioni if isinstance(c, BaseException)]
    if errori_connessione:
        for connessione in connessioni:
            if not isinstance(connessione, BaseException):
                connessione[1].close()
                await connessione[1].wait_closed()
        raise RuntimeError(f"Connessioni iniziali fallite: {errori_connessione}")

    in_volo = 0
    picco = 0

    async def richiesta(connessione, corpo):
        nonlocal in_volo, picco
        reader, writer = connessione
        iniziata = time.perf_counter()
        inviata = False

        async def esegui():
            nonlocal in_volo, picco, inviata
            dati = b"" if corpo is None else json.dumps(corpo).encode("utf-8")
            intestazioni = (
                f"{metodo} /iscriviti HTTP/1.1\r\n"
                "Host: 127.0.0.1\r\nConnection: close\r\n"
                f"Content-Type: application/json\r\nContent-Length: {len(dati)}\r\n\r\n"
            ).encode("ascii")
            writer.write(intestazioni + dati)
            await writer.drain()
            in_volo += 1
            inviata = True
            picco = max(picco, in_volo)
            header = await reader.readuntil(b"\r\n\r\n")
            righe = header.decode("iso-8859-1").split("\r\n")
            status = int(righe[0].split()[1])
            campi = {}
            for riga in righe[1:]:
                if ":" in riga:
                    nome, valore = riga.split(":", 1)
                    campi[nome.lower()] = valore.strip()
            if "content-length" not in campi:
                raise ValueError("Risposta senza Content-Length")
            lunghezza = int(campi["content-length"])
            if lunghezza > 1_000_000:
                raise ValueError("Risposta troppo grande")
            risposta = await reader.readexactly(lunghezza)
            if status != 200:
                raise ValueError(f"HTTP {status}: {risposta.decode('utf-8', errors='replace')[:500]}")
            if metodo == "GET":
                if b'referente_email' not in risposta:
                    raise ValueError("La risposta non contiene il modulo atteso")
                return None
            contenuto = json.loads(risposta)
            if (
                contenuto.get("status") != "ok"
                or contenuto.get("avviso_email") is not None
                or not isinstance(contenuto.get("partecipanti_ids"), list)
                or len(contenuto["partecipanti_ids"]) != 1
            ):
                raise ValueError(f"Risposta iscrizione inattesa: {contenuto}")
            return contenuto["partecipanti_ids"][0]

        try:
            valore = await asyncio.wait_for(esegui(), timeout=TIMEOUT)
            return {"secondi": time.perf_counter() - iniziata, "id": valore}
        except (Exception, asyncio.CancelledError) as exc:
            return {"secondi": time.perf_counter() - iniziata, "errore": f"{type(exc).__name__}: {exc}"}
        finally:
            if inviata:
                in_volo -= 1
            writer.close()

    risultati = await asyncio.gather(
        *(richiesta(connessione, corpo) for connessione, corpo in zip(connessioni, corpi))
    )
    return picco, risultati


def stampa_fase(nome, picco, risultati):
    riuscite = [r for r in risultati if "errore" not in r]
    entro_cinque = sum(r["secondi"] <= 5 for r in riuscite)
    tempi = sorted(r["secondi"] for r in risultati)
    print(
        f"{nome}: picco={picco}, riuscite={len(riuscite)}/{NUMERO}, "
        f"entro 5s={entro_cinque}/{NUMERO}, "
        f"p95={tempi[47]:.3f}s, massimo={tempi[-1]:.3f}s",
        flush=True,
    )
    for indice, risultato in enumerate(risultati, 1):
        if "errore" in risultato:
            print(f"  richiesta {indice}: {risultato['errore']}", flush=True)
    return picco == NUMERO and len(riuscite) == NUMERO and entro_cinque >= 48


async def prova(porta):
    prefisso = f"traffico-{uuid.uuid4().hex}"
    email = [f"{prefisso}-{i}@example.org" for i in range(NUMERO)]
    corpi = [
        {
            "referente": {"nome": f"Persona{i}", "cognome": "Prova", "email": indirizzo},
            "partecipanti": [{
                "nome": f"Persona{i}", "cognome": "Prova", "genere": "non_indicato",
                "data_arrivo": "2030-08-01", "data_partenza": "2030-08-01",
                "pasto_arrivo": "nessuno", "pasto_partenza": "nessuno",
                "flag_cun_fest": True,
            }],
        }
        for i, indirizzo in enumerate(email)
    ]
    picco_get, aperture = await fase(porta, "GET", [None] * NUMERO)
    ok_get = stampa_fase("Aperture", picco_get, aperture)
    picco_post, invii = await fase(porta, "POST", corpi)
    ok_post = stampa_fase("Invii", picco_post, invii)
    with ambiente.database.SessionLocal() as db:
        salvati = (
            db.query(ambiente.Famiglia.email, ambiente.Partecipante.id)
            .join(ambiente.Partecipante)
            .filter(ambiente.Famiglia.email.in_(email))
            .all()
        )
    ids_risposti = [r["id"] for r in invii if "errore" not in r]
    ok_salvati = (
        len(salvati) == NUMERO
        and {r.email for r in salvati} == set(email)
        and len({r.id for r in salvati}) == NUMERO
        and set(ids_risposti) == {r.id for r in salvati}
        and len(ids_risposti) == NUMERO
    )
    print(f"Iscrizioni distinte salvate: {len(salvati)}/{NUMERO}; verifica completa: {ok_salvati}", flush=True)
    return ok_get and ok_post and ok_salvati


def main():
    if ambiente.directory_temporanea is None:
        raise RuntimeError("Database temporaneo non attivato")
    with ambiente.engine.connect() as prima, ambiente.engine.connect() as seconda:
        if prima.connection.driver_connection is seconda.connection.driver_connection:
            raise RuntimeError("Le connessioni al database non sono distinte")

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    porta = listener.getsockname()[1]
    server = ambiente.uvicorn.Server(
        ambiente.uvicorn.Config(ambiente.main.app, log_level="warning", access_log=False)
    )
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]})
    thread.start()
    try:
        scadenza = time.monotonic() + 15
        while not server.started:
            if not thread.is_alive() or time.monotonic() >= scadenza:
                raise RuntimeError("Il server locale non si è avviato")
            time.sleep(0.05)
        print("Ambiente locale pronto; database temporaneo con connessioni distinte.", flush=True)
        return asyncio.run(prova(porta))
    finally:
        server.should_exit = True
        thread.join()
        listener.close()
        ambiente.engine.dispose()
        ambiente.directory_temporanea.cleanup()


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
