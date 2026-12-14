import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.models import Edizione, Famiglia, Operatore, OperazioneEdizione, Partecipante, PeriodoEvento, Tariffa
from app.operazioni_edizione import EdizioneNonAttivaError, registra_operazione
from app.schemas import IscrizioneFamigliaRequest


PORTA_TEST = os.environ.get("CUN_TEST_POSTGRES_PORT")
DATABASE_TEST = os.environ.get("CUN_TEST_POSTGRES_DB", "cun_test")


@unittest.skipUnless(PORTA_TEST, "PostgreSQL temporaneo non configurato")
class AttivazioneConcorrentePostgresTests(unittest.TestCase):
    def test_due_attivazioni_lasciano_una_sola_edizione_attiva(self):
        porta = int(PORTA_TEST)
        if not 1 <= porta <= 65535:
            self.fail("Porta del database di test non valida")
        if DATABASE_TEST not in (
            "cun_test", "cun_test_concorrenza", "cun_test_concorrenza_2",
            "cun_test_concorrenza_3", "cun_test_concorrenza_4",
        ):
            self.fail("Nome del database di test non valido")
        engine = create_engine(
            f"postgresql+psycopg2://cun_test:solo-dati-inventati@127.0.0.1:{porta}/{DATABASE_TEST}",
            connect_args={"connect_timeout": 5, "sslmode": "disable"},
        )
        self.addCleanup(engine.dispose)
        with Session(engine) as db:
            self.assertEqual(db.query(Edizione).count(), 0, "Il database di prova deve essere vuoto")
            self.assertEqual(db.query(Operatore).count(), 0, "Il database di prova deve essere vuoto")
            attiva = Edizione(anno=2026, stato="attiva")
            bozza_a = Edizione(anno=2027, stato="bozza")
            bozza_b = Edizione(anno=2028, stato="bozza")
            db.add_all([
                attiva,
                Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
                PeriodoEvento(
                    edizione=bozza_a, tipo_evento="cun_fest",
                    data_inizio=date(2027, 8, 1), data_fine=date(2027, 8, 2),
                ),
                PeriodoEvento(
                    edizione=bozza_b, tipo_evento="cun_fest",
                    data_inizio=date(2028, 8, 1), data_fine=date(2028, 8, 2),
                ),
            ])
            db.commit()
            id_a, id_b = bozza_a.id, bozza_b.id

        request = SimpleNamespace(cookies={
            SESSION_COOKIE_NAME: create_session_token("admin-fittizio", is_admin=True)
        })
        token = crea_token_edizioni("admin-fittizio")
        barriera = threading.Barrier(3, timeout=15)
        originale = main._bozza_modificabile

        def blocca_bozza(db, edizione_id):
            bozza = originale(db, edizione_id)
            barriera.wait()
            return bozza

        def attiva_bozza(edizione_id):
            with Session(engine) as db:
                try:
                    return main.edizioni_attiva(edizione_id, request, token, "confermo", db).status_code
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code

        with Session(engine) as blocco:
            blocco.query(Edizione).filter_by(stato="attiva").with_for_update().one()
            with patch.object(main, "_bozza_modificabile", side_effect=blocca_bozza):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    future_a = executor.submit(attiva_bozza, id_a)
                    future_b = executor.submit(attiva_bozza, id_b)
                    try:
                        barriera.wait()
                    finally:
                        blocco.commit()
                    esiti = [future_a.result(timeout=15), future_b.result(timeout=15)]

        self.assertIn(303, esiti)
        self.assertTrue(all(esito in (303, 409) for esito in esiti), esiti)
        with Session(engine) as db:
            self.assertEqual(db.query(Edizione).filter_by(stato="attiva").count(), 1)
            self.assertEqual(db.query(Edizione).filter_by(anno=2026).one().stato, "chiusa")

            attiva_id = db.query(Edizione).filter_by(stato="attiva").one().id
            bozza = Edizione(anno=2029, stato="bozza")
            db.add(PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2029, 8, 1)
            ))
            db.commit()
            bozza_id = bozza.id

        controllo_avviato = threading.Event()

        def segnala_bozza(db, edizione_id):
            risultato = originale(db, edizione_id)
            controllo_avviato.set()
            return risultato

        with Session(engine) as registrazione:
            operazione = registra_operazione(registrazione, attiva_id, "invio_fittizio")
            operazione_id = operazione.id
            with patch.object(main, "_bozza_modificabile", side_effect=segnala_bozza):
                with ThreadPoolExecutor(max_workers=1) as executor:
                    futuro = executor.submit(attiva_bozza, bozza_id)
                    self.assertTrue(controllo_avviato.wait(timeout=15))
                    registrazione.commit()
                    self.assertEqual(futuro.result(timeout=15), 409)

        with Session(engine) as db:
            self.assertEqual(db.get(Edizione, attiva_id).stato, "attiva")
            operazione = db.get(OperazioneEdizione, operazione_id)
            operazione.stato = "conclusa"
            db.commit()
            self.assertEqual(main.edizioni_attiva(bozza_id, request, token, "confermo", db).status_code, 303)
            with self.assertRaises(EdizioneNonAttivaError):
                registra_operazione(db, attiva_id, "invio_fittizio")

        with Session(engine) as db:
            bozza = Edizione(anno=2030, stato="bozza")
            db.add(PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2030, 8, 1)
            ))
            db.commit()
            nuova_bozza_id = bozza.id

        email_avviata = threading.Event()
        termina_email = threading.Event()
        payload = IscrizioneFamigliaRequest(
            referente={"nome": "Anna", "cognome": "Esempio", "email": "anna@example.org"},
            partecipanti=[{"nome": "Anna", "cognome": "Esempio", "genere": "F", "flag_solo_pranzo_cun": True}],
        )

        def email_simulata(**kwargs):
            email_avviata.set()
            if not termina_email.wait(timeout=15):
                raise TimeoutError("Test email simulata scaduto")

        def iscrivi():
            with Session(engine) as db:
                return main.iscriviti(payload, db)

        with (
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo", side_effect=email_simulata),
        ):
            with ThreadPoolExecutor(max_workers=1) as executor:
                futuro = executor.submit(iscrivi)
                try:
                    self.assertTrue(email_avviata.wait(timeout=15))
                    with Session(engine) as db:
                        with self.assertRaises(HTTPException) as errore:
                            main.edizioni_attiva(nuova_bozza_id, request, token, "confermo", db)
                        self.assertEqual(errore.exception.status_code, 409)
                finally:
                    termina_email.set()
                self.assertEqual(futuro.result(timeout=15)["status"], "ok")
        with Session(engine) as db:
            self.assertEqual(
                db.query(OperazioneEdizione).filter_by(tipo="conferma_iscrizione").one().stato,
                "conclusa",
            )
            self.assertEqual(main.edizioni_attiva(nuova_bozza_id, request, token, "confermo", db).status_code, 303)

        with Session(engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            famiglia = Famiglia(
                edizione=attiva, referente_nome="Sara", referente_cognome="Esempio",
                email="sara@example.org", token_ricevute="token-prova-fittizio",
            )
            partecipante = Partecipante(famiglia=famiglia, nome="Sara", cognome="Esempio")
            bozza = Edizione(anno=2031, stato="bozza")
            db.add_all([partecipante, PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2031, 8, 1)
            )])
            db.commit()
            partecipante_id, bozza_id, attiva_id = partecipante.id, bozza.id, attiva.id

        upload_avviato = threading.Event()
        termina_upload = threading.Event()

        class FileFittizio:
            filename = "prova.pdf"

            async def read(self):
                return b"contenuto fittizio"

        def storage_simulato(*args):
            upload_avviato.set()
            if not termina_upload.wait(timeout=15):
                raise TimeoutError("Test caricamento simulato scaduto")

        def carica():
            with Session(engine) as db:
                upload = main.ricevute_upload(
                    "token-prova-fittizio", object(), [partecipante_id], "", [FileFittizio()], db
                )
                try:
                    upload.send(None)
                except StopIteration:
                    return
                raise AssertionError("Il caricamento simulato non è terminato")

        with (
            patch.object(main, "carica_file", side_effect=storage_simulato),
            patch.object(main, "carica_ricevuta_drive", return_value="drive-fittizio"),
            patch.object(main, "_cartella_drive_configurata", return_value="cartella-fittizia"),
            patch.object(main.templates, "TemplateResponse"),
        ):
            with ThreadPoolExecutor(max_workers=1) as executor:
                futuro = executor.submit(carica)
                try:
                    self.assertTrue(upload_avviato.wait(timeout=15))
                    with Session(engine) as db:
                        with self.assertRaises(HTTPException) as errore:
                            main.edizioni_attiva(bozza_id, request, token, "confermo", db)
                        self.assertEqual(errore.exception.status_code, 409)
                finally:
                    termina_upload.set()
                futuro.result(timeout=15)
        with Session(engine) as db:
            self.assertEqual(db.query(OperazioneEdizione).filter_by(tipo="caricamento_storage").one().stato, "conclusa")
            self.assertEqual(db.query(OperazioneEdizione).filter_by(tipo="caricamento_drive").one().stato, "conclusa")
            self.assertEqual(main.edizioni_attiva(bozza_id, request, token, "confermo", db).status_code, 303)

        with Session(engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            famiglia = Famiglia(
                edizione=attiva, referente_nome="Luca", referente_cognome="Esempio",
                email="luca@example.org", token_ricevute="token-interruzione-fittizio",
            )
            partecipante = Partecipante(famiglia=famiglia, nome="Luca", cognome="Esempio")
            bozza = Edizione(anno=2032, stato="bozza")
            db.add_all([partecipante, PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2032, 8, 1)
            )])
            db.commit()
            partecipante_id, bozza_id, attiva_id = partecipante.id, bozza.id, attiva.id

        with (
            patch.object(main, "carica_file", side_effect=RuntimeError("interruzione simulata")),
            Session(engine) as db,
        ):
            upload = main.ricevute_upload(
                "token-interruzione-fittizio", object(), [partecipante_id], "", [FileFittizio()], db
            )
            with self.assertRaisesRegex(RuntimeError, "interruzione simulata"):
                upload.send(None)
        with Session(engine) as db:
            operazioni = (
                db.query(OperazioneEdizione)
                .filter(OperazioneEdizione.edizione_id == attiva_id)
                .all()
            )
            self.assertEqual(len(operazioni), 2)
            self.assertTrue(all(o.stato == "in_corso" for o in operazioni))
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza_id, request, token, "confermo", db)
            self.assertEqual(errore.exception.status_code, 409)
            for operazione in operazioni:
                main.edizioni_risolvi_operazione(
                    operazione.id, request, token, "non_avvenuto", "confermo", db
                )
            self.assertEqual(main.edizioni_attiva(bozza_id, request, token, "confermo", db).status_code, 303)

        with Session(engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            edizione_precedente_id = attiva.id
            self.assertEqual(main.edizioni_crea_bozza(request, 2033, token, db).status_code, 303)
            bozza = db.query(Edizione).filter_by(anno=2033, stato="bozza").one()
            bozza_id = bozza.id
            self.assertEqual(main.edizioni_salva_periodo(
                bozza_id, "pranzo_cun", request, token, date(2033, 8, 1), None, db
            ).status_code, 303)
        payload = IscrizioneFamigliaRequest(
            referente={"nome": "Giulia", "cognome": "Esempio", "email": "giulia@example.org"},
            partecipanti=[{"nome": "Giulia", "cognome": "Esempio", "genere": "F", "flag_solo_pranzo_cun": True}],
        )
        with (
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo", side_effect=main.EmailServiceError("errore simulato")),
            Session(engine) as db,
        ):
            risposta = main.iscriviti(payload, db)
            self.assertIn("esito dell'email", risposta["avviso_email"])
            famiglia_id = risposta["famiglia_id"]
            famiglia = db.get(Famiglia, famiglia_id)
            self.assertEqual(famiglia.edizione_id, edizione_precedente_id)
            self.assertIsNone(famiglia.partecipanti[0].prezzo_netto)
            operazione = (
                db.query(OperazioneEdizione)
                .filter_by(edizione_id=edizione_precedente_id, tipo="conferma_iscrizione")
                .one()
            )
            self.assertEqual(operazione.stato, "incerta")
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza_id, request, token, "confermo", db)
            self.assertEqual(errore.exception.status_code, 409)
            main.edizioni_risolvi_operazione(
                operazione.id, request, token, "non_avvenuto", "confermo", db
            )
            self.assertEqual(main.edizioni_attiva(bozza_id, request, token, "confermo", db).status_code, 303)

        with (
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo"),
            patch.object(main.templates, "TemplateResponse") as pagina,
            Session(engine) as db,
        ):
            nuova_iscrizione = main.iscriviti(payload, db)
            self.assertNotEqual(nuova_iscrizione["famiglia_id"], famiglia_id)
            self.assertEqual(db.get(Famiglia, nuova_iscrizione["famiglia_id"]).edizione_id, bozza_id)
            main.edizioni_storico(edizione_precedente_id, request, db)
            iscrizioni = pagina.call_args.kwargs["context"]["iscrizioni"]
            self.assertEqual([r.email for r in iscrizioni], ["giulia@example.org"])
            partecipante_id = db.get(Famiglia, nuova_iscrizione["famiglia_id"]).partecipanti[0].id
            attiva = db.get(Edizione, bozza_id)
            nuova_bozza = Edizione(anno=2034, stato="bozza")
            db.add_all([
                Tariffa(edizione=attiva, tipo_evento="pranzo_cun", prezzo_pranzo=25, attivo=True),
                PeriodoEvento(
                    edizione=nuova_bozza, tipo_evento="pranzo_cun", data_inizio=date(2034, 8, 1)
                ),
            ])
            db.commit()
            nuova_bozza_id = nuova_bozza.id

        calcolo_avviato = threading.Event()
        continua_calcolo = threading.Event()
        email_avviata = threading.Event()
        termina_email = threading.Event()
        attivazione_avviata = threading.Event()
        sincronizza_originale = main.sincronizza_pagamento

        def sincronizza_e_attendi(partecipante, db):
            sincronizza_originale(partecipante, db)
            calcolo_avviato.set()
            if not continua_calcolo.wait(timeout=15):
                raise TimeoutError("Test calcolo simulato scaduto")

        def attendi_email(**kwargs):
            email_avviata.set()
            if not termina_email.wait(timeout=15):
                raise TimeoutError("Test email simulata scaduto")

        def segnala_attivazione(db, edizione_id):
            bozza = originale(db, edizione_id)
            attivazione_avviata.set()
            return bozza

        def ricalcola():
            with Session(engine) as db:
                return main.ricalcola_prezzo(partecipante_id, request, db).status_code

        with (
            patch.object(main, "get_current_operatore_username", return_value="admin-fittizio"),
            patch.object(main, "sincronizza_pagamento", side_effect=sincronizza_e_attendi),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_aggiornamento_prezzo", side_effect=attendi_email),
            patch.object(main, "_bozza_modificabile", side_effect=segnala_attivazione),
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                futuro_calcolo = executor.submit(ricalcola)
                try:
                    self.assertTrue(calcolo_avviato.wait(timeout=15))
                    with Session(engine) as db:
                        self.assertIsNone(db.get(Partecipante, partecipante_id).prezzo_netto)
                    futuro_attivazione = executor.submit(attiva_bozza, nuova_bozza_id)
                    self.assertTrue(attivazione_avviata.wait(timeout=15))
                    continua_calcolo.set()
                    self.assertTrue(email_avviata.wait(timeout=15))
                    self.assertEqual(futuro_attivazione.result(timeout=15), 409)
                finally:
                    continua_calcolo.set()
                    termina_email.set()
                self.assertEqual(futuro_calcolo.result(timeout=15), 303)
        with Session(engine) as db:
            partecipante = db.get(Partecipante, partecipante_id)
            self.assertEqual(partecipante.prezzo_netto, 25)
            self.assertEqual(partecipante.pagamenti[0].importo_dovuto, 25)
            self.assertEqual(partecipante.famiglia.edizione_id, bozza_id)
            self.assertEqual(main.edizioni_attiva(nuova_bozza_id, request, token, "confermo", db).status_code, 303)


if __name__ == "__main__":
    unittest.main()
