import os
import socket
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
traffico = "--traffico" in sys.argv
directory_temporanea = tempfile.TemporaryDirectory(prefix="cun-test-traffico-") if traffico else None
system_root = os.environ.get("SYSTEMROOT")
os.environ.clear()
if system_root:
    os.environ["SYSTEMROOT"] = system_root
os.environ.update({
    "DATABASE_URL": "sqlite://",
    "SECRET_KEY": "chiave-fittizia-per-test",
    "PYTHON_DOTENV_DISABLED": "1",
})
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import dotenv

dotenv.load_dotenv = lambda *args, **kwargs: False

original_connect = socket.socket.connect
original_connect_ex = socket.socket.connect_ex
original_getaddrinfo = socket.getaddrinfo


def connect_solo_loopback(sock, address):
    if not isinstance(address, tuple) or address[0] not in ("127.0.0.1", "::1"):
        raise PermissionError("Connessioni esterne vietate nell'app di prova")
    return original_connect(sock, address)


def connect_ex_solo_loopback(sock, address):
    if not isinstance(address, tuple) or address[0] not in ("127.0.0.1", "::1"):
        raise PermissionError("Connessioni esterne vietate nell'app di prova")
    return original_connect_ex(sock, address)


def risolvi_solo_loopback(host, *args, **kwargs):
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise PermissionError("Risoluzione esterna vietata nell'app di prova")
    return original_getaddrinfo(host, *args, **kwargs)


class PopenBloccato(subprocess.Popen):
    def __init__(self, *args, **kwargs):
        raise PermissionError("Processi esterni vietati nell'app di prova")


def blocca_datagrammi(*args, **kwargs):
    raise PermissionError("Datagrammi vietati nell'app di prova")


socket.socket.connect = connect_solo_loopback
socket.socket.connect_ex = connect_ex_solo_loopback
socket.getaddrinfo = risolvi_solo_loopback
socket.socket.sendto = blocca_datagrammi
subprocess.Popen = PopenBloccato

import uvicorn
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import URL
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import auth, database, main
from app.models import (
    Base, EdificioStanze, Edizione, Famiglia, Operatore, Pagamento, Partecipante,
    PeriodoEvento, PianoStanze, PreferenzaStanzaNucleo, Stanza, Tariffa,
)


@compiles(JSONB, "sqlite")
def jsonb_sqlite(element, compiler, **kwargs):
    return "JSON"


if directory_temporanea:
    engine = create_engine(
        URL.create("sqlite", database=str(Path(directory_temporanea.name) / "prova.sqlite")),
        connect_args={"check_same_thread": False, "timeout": 30},
        pool_size=50,
        max_overflow=0,
    )
else:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@event.listens_for(engine, "connect")
def abilita_vincoli(connessione, _):
    connessione.execute("PRAGMA foreign_keys=ON")


Base.metadata.create_all(engine)
database.SessionLocal = sessionmaker(bind=engine, autoflush=False)


def email_simulata(**kwargs):
    email = kwargs.get("email", "")
    if not email.endswith("@example.org"):
        raise ValueError("Il destinatario deve essere fittizio")


main.invia_conferma_nucleo = email_simulata
main.invia_annullamento = email_simulata
main.invia_annullamento_nucleo = email_simulata
main.invia_aggiornamento_prezzo = email_simulata

with database.SessionLocal() as db:
    edizione = Edizione(anno=2030, stato="attiva")
    storico_stanze = Edizione(anno=2029, stato="chiusa")
    piano_storico = PianoStanze(
        edificio=EdificioStanze(edizione=storico_stanze, nome="Copia fittizia", zona_giovani=True),
        nome="Piano fittizio",
    )
    db.add_all([
        EdificioStanze(edizione=storico_stanze, nome="Alloggio fittizio"),
        Stanza(piano=piano_storico, nome="Stanza fittizia", capienza=4),
    ])
    famiglia = Famiglia(
        edizione=edizione,
        referente_nome="Annullamento",
        referente_cognome="Prova",
        email="annullamento@example.org",
    )
    db.add_all([
        Operatore(
            username="operatore-fittizio",
            password_hash=auth.hash_password("accesso-fittizio"),
            attivo=True,
        ),
        Operatore(
            username="admin-fittizio",
            password_hash=auth.hash_password("accesso-fittizio"),
            attivo=True,
            is_admin=True,
        ),
        Partecipante(
            famiglia=famiglia,
            nome="Annullamento",
            cognome="Prova",
            token_annullamento="a" * 32,
        ),
        *[
            PeriodoEvento(
                edizione=edizione,
                tipo_evento=evento,
                data_inizio=date(2030, 8, 1),
                data_fine=date(2030, 8, 5),
            )
            for evento in ("precun", "campo_famiglie", "cun_fest", "pranzo_cun")
        ],
        *[
            Tariffa(
                edizione=edizione,
                tipo_evento=evento,
                prezzo_notte=10,
                prezzo_colazione=5,
                prezzo_pranzo=10,
                prezzo_cena=10,
                attivo=True,
            )
            for evento in ("precun", "campo_famiglie", "cun_fest", "pranzo_cun")
        ],
    ])
    famiglia_legacy = Famiglia(
        edizione=edizione,
        referente_nome="Storico",
        referente_cognome="Prova",
        email="storico@example.org",
    )
    db.add(Partecipante(
        famiglia=famiglia_legacy,
        nome="StoricoNessuno",
        cognome="Prova",
        data_arrivo=date(2030, 8, 2),
        data_partenza=date(2030, 8, 3),
        pasto_arrivo="colazione",
        pasto_partenza="nessuno",
        flag_cun_fest=True,
    ))
    famiglia_stanza = Famiglia(
        edizione=edizione,
        referente_nome="Stanza",
        referente_cognome="Prova",
        email="stanza@example.org",
    )
    db.add_all([
        Partecipante(
            famiglia=famiglia_stanza,
            nome="StanzaLegacy",
            cognome="Prova",
            data_arrivo=date(2030, 8, 2),
            data_partenza=date(2030, 8, 3),
            pasto_arrivo="colazione",
            pasto_partenza="pranzo",
            flag_cun_fest=True,
            note="Nota precedente fittizia",
            preferenza_stanza="Preferenza personale fittizia",
        ),
        PreferenzaStanzaNucleo(famiglia=famiglia_stanza, testo="Preferenza comune fittizia"),
    ])
    nucleo_camere = Famiglia(
        edizione=edizione, referente_nome="NucleoCamere", referente_cognome="Prova",
        email="nucleocamere@example.org",
    )
    singolo_camera = Famiglia(
        edizione=edizione, referente_nome="SingoloCamera", referente_cognome="Prova",
        email="singolocamera@example.org",
    )
    piano_camere = PianoStanze(edificio=EdificioStanze(edizione=edizione, nome="Alloggio fittizio"), nome="Primo")
    db.add_all([
        Partecipante(
            famiglia=nucleo_camere, nome="CamereAlfa", cognome="Prova", genere="M",
            data_nascita=date(2005, 1, 1), data_arrivo=date(2030, 8, 2), data_partenza=date(2030, 8, 4),
            flag_cun_fest=True, stato_iscrizione="Attiva", note="Forse vicino a qualcosa?",
            preferenza_stanza="Qualunque, oppure no.",
        ),
        Partecipante(
            famiglia=nucleo_camere, nome="CamereBeta", cognome="Prova", genere="F",
            data_nascita=date(2006, 1, 1), data_arrivo=date(2030, 8, 2), data_partenza=date(2030, 8, 4),
            flag_cun_fest=True, stato_iscrizione="Attiva",
        ),
        Partecipante(
            famiglia=singolo_camera, nome="CamereGamma", cognome="Prova", genere="F",
            data_nascita=date(2004, 1, 1), data_arrivo=date(2030, 8, 2), data_partenza=date(2030, 8, 4),
            flag_cun_fest=True, stato_iscrizione="Attiva",
        ),
        Stanza(piano=piano_camere, nome="Test101", capienza=3, zona_giovani=True),
        PreferenzaStanzaNucleo(famiglia=nucleo_camere, testo="Preferenza camere fittizia"),
    ])
    for nome, evento, stato in (
        ("RicercaAlfa", "cun_fest", "Pagato"),
        ("RicercaBeta", "precun", "Non_pagato"),
    ):
        nucleo = Famiglia(
            edizione=edizione,
            referente_nome=nome,
            referente_cognome="Prova",
            email=f"{nome.lower()}@example.org",
        )
        partecipante = Partecipante(
            famiglia=nucleo,
            nome=nome,
            cognome="Prova",
            data_arrivo=date(2030, 8, 4),
            data_partenza=date(2030, 8, 5),
            pasto_arrivo="pranzo",
            pasto_partenza="colazione",
            flag_cun_fest=evento == "cun_fest",
            flag_precun=evento == "precun",
        )
        db.add(Pagamento(
            partecipante=partecipante,
            importo_dovuto=50,
            importo_pagato=50 if stato == "Pagato" else 0,
            stato=stato,
        ))
    for referente_token, altro_token in (("b" * 32, "c" * 32), ("d" * 32, "e" * 32)):
        nucleo = Famiglia(
            edizione=edizione,
            referente_nome="Referente",
            referente_cognome="Prova",
            email=f"nucleo-{referente_token[0]}@example.org",
        )
        db.add_all([
            Partecipante(
                famiglia=nucleo,
                nome="Referente",
                cognome="Prova",
                token_annullamento=referente_token,
            ),
            Partecipante(
                famiglia=nucleo,
                nome="Altro",
                cognome="Prova",
                token_annullamento=altro_token,
            ),
        ])
    if "--senza-edizione-attiva" in sys.argv:
        edizione.stato = "chiusa"
    db.commit()


@main.app.get("/__test/partecipanti/{partecipante_id}")
def partecipante_di_prova(partecipante_id: int):
    with database.SessionLocal() as db:
        partecipante = db.get(Partecipante, partecipante_id)
        if partecipante is None:
            raise HTTPException(status_code=404, detail="Partecipante di prova non trovato")
        return {
            "nome": partecipante.nome,
            "flag_cena_ristorante_domenica": partecipante.flag_cena_ristorante_domenica,
        }


@main.app.get("/__test/conteggi-iscrizioni")
def conteggi_iscrizioni_di_prova():
    with database.SessionLocal() as db:
        return {
            "nuclei": db.query(Famiglia).count(),
            "partecipanti": db.query(Partecipante).count(),
            "preferenze": db.query(PreferenzaStanzaNucleo).count(),
        }


if __name__ == "__main__":
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    print(f"PORTA_TEST={listener.getsockname()[1]}", flush=True)
    config = uvicorn.Config(main.app, log_level="warning", access_log=False)
    uvicorn.Server(config).run(sockets=[listener])
