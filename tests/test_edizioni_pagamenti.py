import unittest
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException, Request
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import main
from app.models import (
    Edizione, Famiglia, OperazioneEdizione, Pagamento, Partecipante, PeriodoEvento,
    RicevutaPagamento, RicevutaPartecipante,
)


class PagamentiEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (
            Edizione, Famiglia, OperazioneEdizione, Partecipante, Pagamento,
            PeriodoEvento, RicevutaPagamento, RicevutaPartecipante,
        ):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        attiva = Edizione(anno=2027, stato="attiva")
        chiusa = Edizione(anno=2026, stato="chiusa")
        famiglia_attiva = Famiglia(
            edizione=attiva, referente_nome="Anna", referente_cognome="Esempio",
            email="a@example.org", token_ricevute="token-attivo-fittizio",
        )
        famiglia_chiusa = Famiglia(
            edizione=chiusa, referente_nome="Luca", referente_cognome="Esempio",
            email="b@example.org", token_ricevute="token-storico-fittizio",
        )
        partecipante_attivo = Partecipante(famiglia=famiglia_attiva, nome="Anna", cognome="Esempio")
        partecipante_chiuso = Partecipante(famiglia=famiglia_chiusa, nome="Luca", cognome="Esempio")
        self.pagamento_attivo = Pagamento(partecipante=partecipante_attivo, importo_dovuto=50)
        self.pagamento_storico = Pagamento(partecipante=partecipante_chiuso, importo_dovuto=30)
        self.ricevuta_attiva = RicevutaPagamento(
            famiglia=famiglia_attiva, nome_file_originale="fittizio.pdf", storage_path="attivo-fittizio"
        )
        self.ricevuta_storica = RicevutaPagamento(
            famiglia=famiglia_chiusa, nome_file_originale="fittizio.pdf", storage_path="storico-fittizio",
            drive_file_id="drive-fittizio",
        )
        self.db.add_all([
            self.pagamento_attivo, self.pagamento_storico, self.ricevuta_attiva, self.ricevuta_storica,
            RicevutaPartecipante(ricevuta=self.ricevuta_attiva, partecipante=partecipante_attivo),
            RicevutaPartecipante(ricevuta=self.ricevuta_storica, partecipante=partecipante_chiuso),
            RicevutaPartecipante(ricevuta=self.ricevuta_storica, partecipante=partecipante_attivo),
        ])
        self.db.commit()

    def test_lista_non_mostra_pagamenti_o_ricevute_storiche(self):
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main.templates, "TemplateResponse") as pagina,
        ):
            main.pagamenti_lista(request=object(), stato="tutti", evento="tutti", db=self.db)
        contesto = pagina.call_args.kwargs["context"]
        self.assertEqual([p.id for p in contesto["pagamenti"]], [self.pagamento_attivo.id])
        ricevute = contesto["ricevute_per_partecipante"][self.pagamento_attivo.partecipante_id]
        self.assertEqual([r.id for r in ricevute], [self.ricevuta_attiva.id])

    def test_identificativi_storici_non_accedono_ai_file_o_modificano_dati(self):
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "scarica_file") as scarica,
            patch.object(main, "elimina_file") as elimina,
            patch.object(main, "carica_ricevuta_drive") as drive,
        ):
            for route in (
                main.scarica_ricevuta, main.riprova_copia_ricevuta_drive,
                main.verifica_ricevuta, main.elimina_ricevuta,
            ):
                with self.subTest(route=route.__name__), self.assertRaises(HTTPException) as errore:
                    route(self.ricevuta_storica.id, request=object(), db=self.db)
                self.assertEqual(errore.exception.status_code, 404)
            with self.assertRaises(HTTPException) as errore:
                main.segna_pagamento_pagato(
                    self.pagamento_storico.id, request=object(), metodo="fittizio",
                    data_pagamento=date(2027, 8, 1), note="", db=self.db,
                )
            self.assertEqual(errore.exception.status_code, 404)
            scarica.assert_not_called()
            elimina.assert_not_called()
            drive.assert_not_called()
        self.assertEqual(self.ricevuta_storica.storage_path, "storico-fittizio")
        self.assertEqual(self.ricevuta_storica.drive_file_id, "drive-fittizio")
        self.assertNotEqual(self.pagamento_storico.stato, "Pagato")
        self.assertEqual(main._ricevuta_edizione_attiva(self.db, self.ricevuta_attiva.id).id, self.ricevuta_attiva.id)

    def test_vecchio_link_ricevute_non_mostra_ne_carica_file(self):
        with patch.object(main, "carica_file") as carica:
            with self.assertRaises(HTTPException) as errore:
                main.ricevute_pagina("token-storico-fittizio", request=object(), db=self.db)
            self.assertEqual(errore.exception.status_code, 404)
            upload = main.ricevute_upload(
                "token-storico-fittizio", request=object(), partecipante_ids=[],
                note="", file=[], db=self.db,
            )
            with self.assertRaises(HTTPException) as errore:
                upload.send(None)
            self.assertEqual(errore.exception.status_code, 404)
            carica.assert_not_called()

    def test_invio_multiplo_conserva_successo_e_segnala_file_incerto(self):
        class FileFittizio:
            def __init__(self, nome):
                self.filename = nome

            async def read(self):
                return b"contenuto fittizio"

        file_fittizi = [
            FileFittizio("primo.pdf"),
            FileFittizio("secondo.pdf"),
            FileFittizio("terzo.txt"),
        ]
        riferimenti = []

        def storage_fittizio(path, contenuto, content_type):
            op = self.db.query(OperazioneEdizione).filter_by(riferimento_tecnico=path).one()
            self.assertEqual(op.stato, "in_corso")
            riferimenti.append(path)
            if len(riferimenti) == 2:
                raise main.StorageServiceError("errore simulato")

        with (
            patch.object(main, "carica_file", side_effect=storage_fittizio),
            patch.object(main, "carica_ricevuta_drive", return_value="drive-fittizio") as drive,
            patch.object(main, "_cartella_drive_configurata", return_value="cartella-fittizia"),
            patch.object(main.templates, "TemplateResponse") as pagina,
        ):
            upload = main.ricevute_upload(
                "token-attivo-fittizio", request=object(),
                partecipante_ids=[self.pagamento_attivo.partecipante_id],
                note="", file=file_fittizi, db=self.db,
            )
            with self.assertRaises(StopIteration):
                upload.send(None)
        risultati = pagina.call_args.kwargs["context"]["risultati"]
        self.assertIn("Caricata e registrata", risultati[0]["esito"])
        self.assertIn("incerto", risultati[1]["esito"])
        self.assertIn("Non caricato", risultati[2]["esito"])
        self.assertEqual(len(set(riferimenti)), 2)
        self.assertEqual(self.db.query(RicevutaPagamento).filter_by(storage_path=riferimenti[0]).count(), 1)
        self.assertEqual(self.db.query(RicevutaPagamento).filter_by(storage_path=riferimenti[1]).count(), 0)
        self.assertEqual(self.db.query(OperazioneEdizione).filter_by(riferimento_tecnico=riferimenti[1]).one().stato, "incerta")
        self.assertTrue(drive.call_args.kwargs["riferimento_tecnico"])
        bozza = Edizione(anno=2028, stato="bozza")
        self.db.add(PeriodoEvento(
            edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2028, 8, 1)
        ))
        self.db.commit()
        with (
            patch.object(main, "_richiedi_admin_attuale", return_value=("admin-fittizio", None)),
            patch.object(main, "_verifica_token_bozza"),
            self.assertRaises(HTTPException) as errore,
        ):
            main.edizioni_attiva(bozza.id, object(), "token-fittizio", "confermo", self.db)
        self.assertEqual(errore.exception.status_code, 409)

    def test_eliminazione_incerta_conserva_il_riferimento_e_blocca_nuovi_tentativi(self):
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "elimina_file", side_effect=main.StorageServiceError("errore simulato")) as elimina,
            patch.object(main, "scarica_file") as scarica,
        ):
            risposta = main.elimina_ricevuta(self.ricevuta_attiva.id, object(), self.db)
            self.assertIn("incerta", risposta.headers["location"])
            self.assertIsNotNone(self.db.get(RicevutaPagamento, self.ricevuta_attiva.id))
            self.assertEqual(self.db.query(OperazioneEdizione).one().stato, "incerta")
            with self.assertRaises(HTTPException) as errore:
                main.riprova_copia_ricevuta_drive(self.ricevuta_attiva.id, object(), self.db)
            self.assertEqual(errore.exception.status_code, 409)
            elimina.assert_called_once()
            scarica.assert_not_called()

    def test_copia_drive_incerta_non_rimuove_la_ricevuta_ne_permette_retry(self):
        class FileFittizio:
            filename = "prova.pdf"

            async def read(self):
                return b"contenuto fittizio"

        with (
            patch.object(main, "carica_file"),
            patch.object(main, "carica_ricevuta_drive", side_effect=main.DriveServiceError("errore simulato")),
            patch.object(main, "_cartella_drive_configurata", return_value="cartella-fittizia"),
            patch.object(main.templates, "TemplateResponse") as pagina,
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "scarica_file") as scarica,
        ):
            upload = main.ricevute_upload(
                "token-attivo-fittizio", object(),
                partecipante_ids=[self.pagamento_attivo.partecipante_id],
                note="", file=[FileFittizio()], db=self.db,
            )
            with self.assertRaises(StopIteration):
                upload.send(None)
            risultato = pagina.call_args.kwargs["context"]["risultati"][0]
            self.assertIn("copia Drive incerta", risultato["esito"])
            ricevuta = self.db.query(RicevutaPagamento).filter_by(nome_file_originale="prova.pdf").one()
            operazione = self.db.query(OperazioneEdizione).filter_by(tipo="caricamento_drive").one()
            self.assertEqual(operazione.stato, "incerta")
            self.assertEqual(operazione.oggetto_id, ricevuta.id)
            with self.assertRaises(HTTPException) as errore:
                main.riprova_copia_ricevuta_drive(ricevuta.id, object(), self.db)
            self.assertEqual(errore.exception.status_code, 409)
            scarica.assert_not_called()

    def test_risoluzione_rifiuta_collegamenti_a_un_altro_nucleo(self):
        ricevuta = self.ricevuta_attiva
        self.db.add(RicevutaPartecipante(
            ricevuta=ricevuta, partecipante_id=self.pagamento_storico.partecipante_id
        ))
        operazione = OperazioneEdizione(
            edizione_id=ricevuta.famiglia.edizione_id, tipo="caricamento_storage",
            riferimento_tecnico=ricevuta.storage_path, oggetto_tipo="famiglia",
            oggetto_id=ricevuta.famiglia_id, stato="incerta",
        )
        self.db.add(operazione)
        self.db.commit()
        with (
            patch.object(main, "_richiedi_admin_attuale", return_value=("admin-fittizio", None)),
            patch.object(main, "_verifica_token_bozza"),
            self.assertRaises(HTTPException) as errore,
        ):
            main.edizioni_risolvi_operazione(
                operazione.id, object(), "token-fittizio", "avvenuto", "confermo", self.db
            )
        self.assertEqual(errore.exception.status_code, 409)
        self.assertEqual(operazione.stato, "incerta")

    def test_pagine_mostrano_gli_esiti_e_nascondono_retry_incerto(self):
        request = Request({
            "type": "http", "method": "GET", "path": "/pagamenti", "raw_path": b"/pagamenti",
            "query_string": b"", "scheme": "http", "server": ("test", 80),
            "headers": [], "router": main.app.router, "app": main.app,
        })
        ricevuta = self.ricevuta_attiva
        ricevuta.drive_copia_stato = "errore"
        self.db.add(OperazioneEdizione(
            edizione_id=ricevuta.famiglia.edizione_id, tipo="caricamento_drive",
            riferimento_tecnico="riferimento-fittizio", oggetto_tipo="ricevuta_pagamento",
            oggetto_id=ricevuta.id, stato="incerta",
        ))
        self.db.commit()
        with patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"):
            pagina = main.pagamenti_lista(request, "tutti", "tutti", self.db).body.decode()
        self.assertIn("Operazione da verificare", pagina)
        self.assertNotIn(f"/pagamenti/ricevute/{ricevuta.id}/drive-retry", pagina)
        pagina = main._mostra_ricevute(
            "token-attivo-fittizio", request, ricevuta.famiglia, self.db,
            [{"nome": "<prova>.pdf", "esito": "Esito incerto"}],
        ).body.decode()
        self.assertIn("&lt;prova&gt;.pdf", pagina)
        self.assertIn("Esito incerto", pagina)


if __name__ == "__main__":
    unittest.main()
