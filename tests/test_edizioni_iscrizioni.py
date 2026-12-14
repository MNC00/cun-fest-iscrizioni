import unittest
import os
from datetime import date
from unittest.mock import patch

import httpx
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import main
from app.models import Edizione, Famiglia, OperazioneEdizione, Pagamento, Partecipante, PeriodoEvento, PreferenzaStanzaNucleo
from app.schemas import IscrizioneFamigliaRequest


class IscrizioniEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, OperazioneEdizione, Partecipante, Pagamento, PeriodoEvento, PreferenzaStanzaNucleo):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.attiva = Edizione(anno=2027, stato="attiva")
        self.chiusa = Edizione(anno=2026, stato="chiusa")
        self.famiglia_attiva = Famiglia(
            edizione=self.attiva, referente_nome="Anna", referente_cognome="Esempio", email="stesso@example.org"
        )
        self.famiglia_chiusa = Famiglia(
            edizione=self.chiusa, referente_nome="Anna", referente_cognome="Esempio", email="stesso@example.org"
        )
        self.solo_storica = Famiglia(
            edizione=self.chiusa, referente_nome="Luca", referente_cognome="Esempio", email="storico@example.org"
        )
        self.partecipante_storico = Partecipante(
            famiglia=self.famiglia_chiusa, nome="Anna", cognome="Esempio"
        )
        self.db.add_all([
            Partecipante(famiglia=self.famiglia_attiva, nome="Anna", cognome="Esempio"),
            self.partecipante_storico,
            self.solo_storica,
            PeriodoEvento(
                edizione=self.attiva, tipo_evento="cun_fest",
                data_inizio=date(2027, 8, 1), data_fine=date(2027, 8, 3),
            ),
        ])
        self.db.commit()

    def payload(self, email=None):
        partecipanti = [{
            "nome": "Luca", "cognome": "Esempio", "genere": "M", "flag_cun_fest": True,
            "data_arrivo": date(2027, 8, 1), "data_partenza": date(2027, 8, 2),
        }]
        if email:
            return IscrizioneFamigliaRequest(famiglia_esistente_email=email, partecipanti=partecipanti)
        return IscrizioneFamigliaRequest(
            referente={"nome": "Nuova", "cognome": "Esempio", "email": "nuova@example.org"},
            partecipanti=partecipanti,
        )

    def iscrivi(self, payload):
        with (
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo"),
        ):
            return main.iscriviti(payload, self.db)

    def test_iscrizione_e_ricerca_nucleo_usano_solo_edizione_attiva(self):
        risposta = self.iscrivi(self.payload("stesso@example.org"))
        self.assertEqual(risposta["famiglia_id"], self.famiglia_attiva.id)
        self.assertEqual(len(self.famiglia_chiusa.partecipanti), 1)
        risposta = self.iscrivi(self.payload())
        self.assertEqual(self.db.get(Famiglia, risposta["famiglia_id"]).edizione_id, self.attiva.id)
        with self.assertRaises(HTTPException) as errore:
            self.iscrivi(self.payload("storico@example.org"))
        self.assertEqual(errore.exception.status_code, 404)
        self.assertEqual(len(self.solo_storica.partecipanti), 0)

    def test_estensione_conserva_preferenze_comuni_precedenti(self):
        self.db.add(PreferenzaStanzaNucleo(famiglia_id=self.famiglia_attiva.id, testo="Prima richiesta"))
        self.db.commit()
        payload = self.payload("stesso@example.org")
        payload.preferenza_stanza_nucleo = "Seconda richiesta"
        self.iscrivi(payload)
        self.iscrivi(self.payload("stesso@example.org"))
        preferenze = self.db.query(PreferenzaStanzaNucleo).filter_by(
            famiglia_id=self.famiglia_attiva.id
        ).order_by(PreferenzaStanzaNucleo.id).all()
        self.assertEqual([p.testo for p in preferenze], ["Prima richiesta", "Seconda richiesta"])

    def test_iscrizione_con_email_incerta_resta_registrata_e_bloccante(self):
        with (
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo", side_effect=main.EmailServiceError("errore simulato")),
        ):
            risposta = main.iscriviti(self.payload(), self.db)
        famiglia = self.db.get(Famiglia, risposta["famiglia_id"])
        operazione = self.db.query(OperazioneEdizione).one()
        self.assertEqual(famiglia.edizione_id, self.attiva.id)
        self.assertEqual(operazione.stato, "incerta")
        self.assertEqual(operazione.oggetto_id, famiglia.id)
        self.assertIn("esito dell'email", risposta["avviso_email"])

    def test_conferma_non_inviata_conserva_iscrizione_senza_blocco_incerto(self):
        for fase in ("contesto", "invio"):
            with (
                self.subTest(fase=fase),
                patch.object(main, "calcola_prezzo_partecipante"),
                patch.object(main, "sincronizza_pagamento"),
                patch.object(main, "_contesto_email_partecipante", return_value={}) as contesto,
                patch.object(main, "invia_conferma_nucleo") as invia,
            ):
                if fase == "contesto":
                    contesto.side_effect = ValueError("errore fittizio di preparazione")
                else:
                    invia.side_effect = main.EmailNonInviataError("configurazione fittizia assente")
                risposta = main.iscriviti(self.payload(), self.db)
                famiglia = self.db.get(Famiglia, risposta["famiglia_id"])
                self.assertEqual(len(famiglia.partecipanti), 1)
                operazione = self.db.query(OperazioneEdizione).filter_by(oggetto_id=famiglia.id).one()
                self.assertEqual(operazione.stato, "conclusa")
                self.assertEqual(operazione.esito_accertato, "non_avvenuto")
                self.assertIn("non è stata inviata", risposta["avviso_email"])
                self.assertNotIn("incerto", risposta["avviso_email"])
                self.assertEqual(invia.call_count, 0 if fase == "contesto" else 1)

    def test_percorso_email_completo_con_gmail_simulato(self):
        ambiente = {
            "GMAIL_SENDER_EMAIL": "mittente@example.org", "GMAIL_CLIENT_ID": "id-fittizio",
            "GMAIL_CLIENT_SECRET": "segreto-fittizio", "GMAIL_REFRESH_TOKEN": "refresh-fittizio",
            "BASE_URL": "https://cunfest.example.org",
        }
        for risposta_invio, stato in (
            (httpx.Response(200, json={"id": "messaggio-fittizio"}), "conclusa"),
            (httpx.ReadTimeout("timeout fittizio"), "incerta"),
        ):
            with (
                self.subTest(stato=stato),
                patch.dict(os.environ, ambiente, clear=True),
                patch.object(main, "calcola_prezzo_partecipante"),
                patch("app.email_service.httpx.post", side_effect=[
                    httpx.Response(200, json={"access_token": "token-fittizio"}), risposta_invio,
                ]) as post,
            ):
                risposta = main.iscriviti(self.payload(), self.db)
                famiglia = self.db.get(Famiglia, risposta["famiglia_id"])
                self.assertEqual(len(famiglia.partecipanti), 1)
                self.assertTrue(famiglia.token_ricevute)
                operazione = self.db.query(OperazioneEdizione).filter_by(oggetto_id=famiglia.id).one()
                self.assertEqual(operazione.stato, stato)
                self.assertEqual(post.call_count, 2)
                if stato == "conclusa":
                    self.assertIsNone(risposta["avviso_email"])
                else:
                    self.assertIn("esito dell'email", risposta["avviso_email"])

    def test_percorso_email_senza_configurazione_non_effettua_invio(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(main, "calcola_prezzo_partecipante"),
            patch("app.email_service.httpx.post") as post,
        ):
            risposta = main.iscriviti(self.payload(), self.db)
        post.assert_not_called()
        self.assertIn("non è stata inviata", risposta["avviso_email"])
        self.assertEqual(len(self.db.get(Famiglia, risposta["famiglia_id"]).partecipanti), 1)
        self.assertEqual(self.db.query(OperazioneEdizione).one().esito_accertato, "non_avvenuto")

    def test_ricalcolo_registra_email_prima_dell_invio_e_segnala_esito_incerto(self):
        partecipante = self.famiglia_attiva.partecipanti[0]

        def invio_fittizio(**argomenti):
            operazione = self.db.query(OperazioneEdizione).one()
            self.assertEqual(operazione.stato, "in_corso")
            self.assertEqual(operazione.oggetto_id, partecipante.id)
            self.assertEqual(argomenti["riferimento_tecnico"], operazione.riferimento_tecnico)
            raise main.EmailServiceError("errore simulato")

        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_aggiornamento_prezzo", side_effect=invio_fittizio),
        ):
            risposta = main.ricalcola_prezzo(partecipante.id, request=object(), db=self.db)
        operazione = self.db.query(OperazioneEdizione).one()
        self.assertEqual(operazione.tipo, "aggiornamento_prezzo")
        self.assertEqual(operazione.stato, "incerta")
        self.assertIn("incerto", risposta.headers["location"])

    def test_annullamento_email_incerta_resta_registrato(self):
        partecipante = self.famiglia_attiva.partecipanti[0]
        log_fittizio = object()
        aggiungi = self.db.add

        def invio_fittizio(**argomenti):
            operazione = self.db.query(OperazioneEdizione).one()
            self.assertEqual(operazione.stato, "in_corso")
            self.assertEqual(argomenti["riferimento_tecnico"], operazione.riferimento_tecnico)
            raise main.EmailServiceError("errore simulato")

        with (
            patch.object(main, "LogEvento", return_value=log_fittizio),
            patch.object(self.db, "add", side_effect=lambda oggetto: (
                None if oggetto is log_fittizio else aggiungi(oggetto)
            )),
            patch.object(main, "invia_annullamento", side_effect=invio_fittizio),
        ):
            ok, avviso = main._esegui_annullamento(
                self.db, partecipante, self.famiglia_attiva, "singola", "operatore-fittizio"
            )
        self.assertTrue(ok)
        self.assertIn("incerto", avviso)
        self.assertEqual(partecipante.stato_iscrizione, "Annullata")
        self.assertEqual(self.db.query(OperazioneEdizione).one().stato, "incerta")

    def test_dashboard_e_richieste_dirette_escludono_i_dati_storici(self):
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "_richiedi_operatore_attuale", return_value=("operatore-fittizio", None)),
            patch.object(main.templates, "TemplateResponse") as pagina,
        ):
            main.dashboard(request=object(), msg=None, evento="tutti", stato="attivi", db=self.db)
            contesto = pagina.call_args.kwargs["context"]
            self.assertEqual([f.id for f in contesto["famiglie"]], [self.famiglia_attiva.id])
            self.assertEqual(contesto["totale_partecipanti"], 1)
            for route in (
                main.modifica_iscrizione_form,
                main.annulla_iscrizione_operatore_form,
                main.ricalcola_prezzo,
            ):
                with self.subTest(route=route.__name__), self.assertRaises(HTTPException) as errore:
                    route(self.partecipante_storico.id, request=object(), db=self.db)
                self.assertEqual(errore.exception.status_code, 404)
            with self.assertRaises(HTTPException) as errore:
                main.modifica_iscrizione_submit(
                    self.partecipante_storico.id, request=object(), fascia_prezzo="Altro", db=self.db
                )
            self.assertEqual(errore.exception.status_code, 404)
            with self.assertRaises(HTTPException) as errore:
                main.annulla_iscrizione_operatore_submit(
                    self.partecipante_storico.id, request=object(), azione="singola", db=self.db
                )
            self.assertEqual(errore.exception.status_code, 404)
            self.assertNotEqual(self.partecipante_storico.stato_iscrizione, "Annullata")

    def test_scritture_iscrizione_bloccano_edizione_prima_di_caricare_partecipante(self):
        richieste = (
            lambda: main.modifica_iscrizione_submit(
                9999, request=object(), fascia_prezzo="Altro", db=self.db,
            ),
            lambda: main.annulla_iscrizione_operatore_submit(
                9999, request=object(), azione="singola", db=self.db,
            ),
            lambda: main.annulla_self_service_submit(
                "token-fittizio-inesistente", request=object(), azione="singola", db=self.db,
            ),
        )
        for richiesta in richieste:
            istruzioni = []

            def registra(_connessione, _cursore, statement, _parametri, _contesto, _esegui_molti):
                istruzioni.append(statement.lower())

            event.listen(self.engine, "before_cursor_execute", registra)
            try:
                with (
                    self.subTest(richiesta=richiesta),
                    patch.object(main, "_richiedi_operatore_attuale", return_value=("operatore-fittizio", None)),
                    patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
                    self.assertRaises(HTTPException) as errore,
                ):
                    richiesta()
                self.assertEqual(errore.exception.status_code, 404)
                edizione = next(i for i, sql in enumerate(istruzioni) if "from edizioni" in sql)
                partecipante = next(i for i, sql in enumerate(istruzioni) if "from partecipanti" in sql)
                self.assertLess(edizione, partecipante)
            finally:
                event.remove(self.engine, "before_cursor_execute", registra)

    def test_senza_edizione_attiva_nessuna_iscrizione(self):
        self.attiva.stato = "chiusa"
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.iscrivi(self.payload())
        self.assertEqual(errore.exception.status_code, 409)
        self.assertFalse(self.db.query(Famiglia).filter_by(email="nuova@example.org").first())


if __name__ == "__main__":
    unittest.main()
