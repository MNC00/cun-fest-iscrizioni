import json
import os
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.models import (
    AssegnazioneStanza, Base, EdificioStanze, Edizione, Famiglia, Operatore,
    Partecipante, PeriodoEvento, PianoStanze, Stanza,
)
from app.schemas import RichiestaAssegnazioniStanze


PORTA_TEST = os.environ.get("CUN_TEST_POSTGRES_PORT")


@unittest.skipUnless(PORTA_TEST, "PostgreSQL locale temporaneo non configurato")
class ConcorrenzaStanzePostgresTests(unittest.TestCase):
    def test_assegnazioni_conferme_e_attivazione_concorrenti(self):
        porta = int(PORTA_TEST)
        if not 1 <= porta <= 65535:
            self.fail("Porta di test non valida")
        engine = create_engine(
            f"postgresql+psycopg2://cun_test:solo-dati-inventati@127.0.0.1:{porta}/cun_test",
            connect_args={"connect_timeout": 5, "sslmode": "disable"},
        )
        self.addCleanup(engine.dispose)
        with engine.connect() as connessione:
            identita = connessione.execute(text("SELECT current_database(), current_user")).one()
            self.assertEqual(tuple(identita), ("cun_test", "cun_test"))
            oggetti = connessione.execute(text(
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'S')"
            )).scalar_one()
            self.assertEqual(oggetti, 0, "Il database temporaneo deve essere vuoto")
        migrazione = (Path(__file__).resolve().parents[1] / "sql" / "alter_stanze_verifica_edifici.sql").read_text(encoding="utf-8")
        alter = migrazione.split("BEGIN;", 1)[1].rsplit("COMMIT;", 1)[0]
        with engine.connect() as connessione:
            transazione = connessione.begin()
            try:
                connessione.exec_driver_sql("CREATE TABLE public.edifici_stanze (id INTEGER PRIMARY KEY, nome TEXT NOT NULL)")
                connessione.exec_driver_sql("INSERT INTO public.edifici_stanze VALUES (1, 'Edificio inventato')")
                connessione.exec_driver_sql(alter)
                self.assertEqual(connessione.exec_driver_sql(
                    "SELECT nome, richiede_verifica FROM public.edifici_stanze"
                ).one(), ("Edificio inventato", False))
            finally:
                transazione.rollback()
        Base.metadata.create_all(engine)

        with Session(engine) as db:
            attiva = Edizione(anno=2030, stato="attiva")
            bozza = Edizione(anno=2031, stato="bozza")
            famiglia_a = Famiglia(
                edizione=attiva, referente_nome="Alfa", referente_cognome="Prova", email="alfa@example.org",
            )
            famiglia_b = Famiglia(
                edizione=attiva, referente_nome="Beta", referente_cognome="Prova", email="beta@example.org",
            )
            persone = [
                Partecipante(
                    famiglia=famiglia, nome=nome, cognome="Prova", genere=genere,
                    data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 3),
                    stato_iscrizione="Attiva",
                )
                for famiglia, nome, genere in (
                    (famiglia_a, "UltimoAlfa", "M"),
                    (famiglia_b, "UltimoBeta", "M"),
                    (famiglia_a, "NucleoAlfa", "M"),
                    (famiglia_a, "NucleoBeta", "F"),
                    (famiglia_b, "Nuova", "F"),
                    (famiglia_a, "Sopravvenuto", "M"),
                    (famiglia_b, "NonIndicato", "non_indicato"),
                    (famiglia_b, "Attivazione", "M"),
                    (famiglia_a, "Verifica", "M"),
                    (famiglia_b, "Disponibilita", "M"),
                )
            ]
            piano = PianoStanze(edificio=EdificioStanze(edizione=attiva, nome="Edificio fittizio"), nome="Primo")
            stanze = [
                Stanza(piano=piano, nome="Ultimo posto", capienza=1),
                Stanza(piano=piano, nome="Condivisione", capienza=5),
                Stanza(piano=piano, nome="Attivazione", capienza=1),
                Stanza(piano=piano, nome="Indisponibile", capienza=1),
                Stanza(piano=PianoStanze(
                    edificio=EdificioStanze(edizione=attiva, nome="Copia A", richiede_verifica=True), nome="Piano",
                ), nome="Stanza", capienza=1),
                Stanza(piano=PianoStanze(
                    edificio=EdificioStanze(edizione=attiva, nome="Copia B", richiede_verifica=True), nome="Piano",
                ), nome="Stanza", capienza=1),
            ]
            db.add_all(persone + stanze + [
                Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
                PeriodoEvento(edizione=attiva, tipo_evento="cun_fest",
                              data_inizio=date(2030, 8, 1), data_fine=date(2030, 8, 3)),
                PeriodoEvento(edizione=bozza, tipo_evento="cun_fest",
                              data_inizio=date(2031, 8, 1), data_fine=date(2031, 8, 3)),
            ])
            db.commit()
            ids = [p.id for p in persone]
            stanze_ids = [s.id for s in stanze]
            edifici_copiati_ids = [stanze[4].piano.edificio.id, stanze[5].piano.edificio.id]
            attiva_id, bozza_id = attiva.id, bozza.id

        username = "admin-fittizio"
        request = SimpleNamespace(cookies={
            SESSION_COOKIE_NAME: create_session_token(username, is_admin=True),
        })
        token = crea_token_edizioni(username)

        def payload(persona_ids, stanza_id, conferma=None, arrivo="2030-08-01", partenza="2030-08-02"):
            return RichiestaAssegnazioniStanze(
                token=token, conferma=conferma,
                intervalli=[
                    {"partecipante_id": persona_id, "stanza_id": stanza_id,
                     "arrivo": arrivo, "partenza": partenza}
                    for persona_id in persona_ids
                ],
            )

        def assegna(richiesta, db):
            try:
                return main.assegna_stanze(richiesta, request, db)
            except HTTPException as exc:
                db.rollback()
                return exc

        originale = main._edizione_stanze_scrittura
        locale = threading.local()

        def concorrenti(azione_a, azione_b, attivazione_prima=False):
            edizione_bloccata = threading.Event()
            rilascia = threading.Event()
            pid_pronto = threading.Event()
            pid_b = []

            def blocca_con_pausa(db):
                edizione = originale(db)
                aspetta_se_necessario()
                return edizione

            def aspetta_se_necessario():
                if getattr(locale, "pausa", False):
                    edizione_bloccata.set()
                    if not rilascia.wait(15):
                        raise TimeoutError("Attesa di prova scaduta")

            def periodo_con_pausa(periodo):
                valido = periodo_originale(periodo)
                aspetta_se_necessario()
                return valido

            def esegui_a():
                locale.pausa = True
                with Session(engine) as db:
                    return azione_a(db)

            def esegui_b():
                with Session(engine) as db:
                    pid_b.append(db.execute(text("SELECT pg_backend_pid()")).scalar_one())
                    pid_pronto.set()
                    return azione_b(db)

            periodo_originale = main._periodo_edizione_valido
            campo = "_periodo_edizione_valido" if attivazione_prima else "_edizione_stanze_scrittura"
            funzione = periodo_con_pausa if attivazione_prima else blocca_con_pausa
            with patch.object(main, campo, side_effect=funzione):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    futuro_a = executor.submit(esegui_a)
                    try:
                        self.assertTrue(edizione_bloccata.wait(10), "La prima richiesta non ha preso il blocco")
                        futuro_b = executor.submit(esegui_b)
                        self.assertTrue(pid_pronto.wait(10), "La seconda richiesta non è partita")
                        scadenza = time.monotonic() + 10
                        attesa_blocco = False
                        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as controllo:
                            while time.monotonic() < scadenza:
                                stato = controllo.execute(text(
                                    "SELECT wait_event_type FROM pg_stat_activity WHERE pid = :pid"
                                ), {"pid": pid_b[0]}).scalar_one_or_none()
                                if stato == "Lock":
                                    attesa_blocco = True
                                    break
                                if futuro_b.done():
                                    break
                                time.sleep(0.05)
                        self.assertTrue(attesa_blocco, "La seconda transazione non ha atteso un blocco")
                    finally:
                        rilascia.set()
                    return futuro_a.result(timeout=15), futuro_b.result(timeout=15)

        prima, seconda = concorrenti(
            lambda db: assegna(payload([ids[0]], stanze_ids[0]), db),
            lambda db: assegna(payload([ids[1]], stanze_ids[0]), db),
        )
        self.assertEqual(prima["status"], "ok")
        self.assertIsInstance(seconda, HTTPException)
        self.assertEqual(seconda.status_code, 409)
        with Session(engine) as db:
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(stanza_id=stanze_ids[0]).count(), 1)
            stesso_nucleo = assegna(payload(ids[2:4], stanze_ids[1]), db)
            self.assertEqual(stesso_nucleo["status"], "ok")
            richiesta_mista = payload([ids[4]], stanze_ids[1])
            avviso = assegna(richiesta_mista, db)
            self.assertEqual(avviso.status_code, 409)
            conferma_vecchia = json.loads(avviso.body)["conferma"]

        prima, seconda = concorrenti(
            lambda db: assegna(payload([ids[5]], stanze_ids[1]), db),
            lambda db: assegna(payload([ids[4]], stanze_ids[1], conferma_vecchia), db),
        )
        self.assertEqual(prima["status"], "ok")
        self.assertEqual(seconda.status_code, 409)
        nuova_conferma = json.loads(seconda.body)["conferma"]
        self.assertNotEqual(conferma_vecchia, nuova_conferma)
        with Session(engine) as db:
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(partecipante_id=ids[4]).count(), 0)
            self.assertEqual(assegna(payload([ids[4]], stanze_ids[1], nuova_conferma), db)["status"], "ok")
            non_indicato = assegna(payload([ids[6]], stanze_ids[1]), db)
            self.assertEqual(non_indicato.status_code, 409)
            self.assertIn("valutare", " ".join(json.loads(non_indicato.body)["avvisi"]))

        prima, seconda = concorrenti(
            lambda db: main.salva_indisponibilita_stanze(
                request, "stanza", stanze_ids[3], date(2030, 8, 1), date(2030, 8, 1),
                "indisponibile", token, db,
            ),
            lambda db: assegna(payload([ids[7]], stanze_ids[3]), db),
        )
        self.assertEqual(prima.status_code, 303)
        self.assertIsInstance(seconda, HTTPException)
        self.assertEqual(seconda.status_code, 409)
        self.assertIn("indisponibile", seconda.detail)
        with Session(engine) as db:
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(stanza_id=stanze_ids[3]).count(), 0)

        prima, seconda = concorrenti(
            lambda db: main.verifica_edificio_stanze(request, edifici_copiati_ids[0], token, db),
            lambda db: assegna(payload([ids[8]], stanze_ids[4]), db),
        )
        self.assertEqual(prima.status_code, 303)
        self.assertEqual(seconda["status"], "ok")

        prima, seconda = concorrenti(
            lambda db: main.salva_indisponibilita_stanze(
                request, "stanza", stanze_ids[5], date(2030, 8, 1), date(2030, 8, 1),
                "indisponibile", token, db,
            ),
            lambda db: main.verifica_edificio_stanze(request, edifici_copiati_ids[1], token, db),
        )
        self.assertEqual(prima.status_code, 303)
        self.assertEqual(seconda.status_code, 303)
        with Session(engine) as db:
            bloccata = assegna(payload([ids[9]], stanze_ids[5]), db)
            self.assertIsInstance(bloccata, HTTPException)
            self.assertEqual(bloccata.status_code, 409)
            self.assertIn("indisponibile", bloccata.detail)
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(stanza_id=stanze_ids[5]).count(), 0)

        prima, seconda = concorrenti(
            lambda db: assegna(payload([ids[7]], stanze_ids[2]), db),
            lambda db: main.edizioni_attiva(bozza_id, request, token, "confermo", db),
        )
        self.assertEqual(prima["status"], "ok")
        self.assertEqual(seconda.status_code, 303)
        with Session(engine) as db:
            self.assertEqual(db.get(Edizione, attiva_id).stato, "chiusa")
            self.assertEqual(db.get(Edizione, bozza_id).stato, "attiva")
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(
                partecipante_id=ids[7], stanza_id=stanze_ids[2],
            ).count(), 1)
            storica = assegna(payload([ids[7]], stanze_ids[2]), db)
            self.assertIsInstance(storica, HTTPException)
            self.assertEqual(storica.status_code, 404)
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(stanza_id=stanze_ids[2]).count(), 1)

            seconda_attiva = db.get(Edizione, bozza_id)
            prossima = Edizione(anno=2032, stato="bozza")
            nuovo = Partecipante(
                famiglia=Famiglia(edizione=seconda_attiva, referente_nome="Nuovo",
                                  referente_cognome="Prova", email="nuovo@example.org"),
                nome="Nuovo", cognome="Prova", genere="M", stato_iscrizione="Attiva",
                data_arrivo=date(2031, 8, 1), data_partenza=date(2031, 8, 3),
            )
            nuova_stanza = Stanza(
                piano=PianoStanze(edificio=EdificioStanze(edizione=seconda_attiva, nome="Nuovo"), nome="Primo"),
                nome="Prova", capienza=1,
            )
            db.add_all([nuovo, nuova_stanza, PeriodoEvento(
                edizione=prossima, tipo_evento="cun_fest",
                data_inizio=date(2032, 8, 1), data_fine=date(2032, 8, 3),
            )])
            db.commit()
            nuovo_id, nuova_stanza_id, prossima_id = nuovo.id, nuova_stanza.id, prossima.id

        prima, seconda = concorrenti(
            lambda db: main.edizioni_attiva(prossima_id, request, token, "confermo", db),
            lambda db: assegna(payload([nuovo_id], nuova_stanza_id,
                                      arrivo="2031-08-01", partenza="2031-08-02"), db),
            attivazione_prima=True,
        )
        self.assertEqual(prima.status_code, 303)
        self.assertIsInstance(seconda, HTTPException)
        self.assertIn(seconda.status_code, (404, 409))
        with Session(engine) as db:
            self.assertEqual(db.get(Edizione, bozza_id).stato, "chiusa")
            self.assertEqual(db.get(Edizione, prossima_id).stato, "attiva")
            self.assertEqual(db.query(AssegnazioneStanza).filter_by(partecipante_id=nuovo_id).count(), 0)
