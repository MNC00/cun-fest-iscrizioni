import os
import unittest
from datetime import date
from unittest.mock import patch

import httpx
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.eliminazione_edizioni import (
    CancellazioneNonDisponibileError, InventarioNonValidoError, esegui_cancellazione,
    inventario_edizione, prepara_cancellazione, risolvi_cancellazione,
)
from app.models import (
    AssegnazioneStanza, CancellazioneEdizione, CancellazioneFile, EdificioStanze,
    Edizione, Famiglia, IndisponibilitaStanze, LogEvento,
    OperazioneEdizione, Operatore, Pagamento, Partecipante, PeriodoEvento,
    PianoStanze, PreferenzaStanzaNucleo, RicevutaPagamento, RicevutaPartecipante,
    SistemazionePartecipante, Stanza, Tariffa,
)
from app.storage_service import StorageServiceError


@compiles(JSONB, "sqlite")
def _jsonb_sqlite(element, compiler, **kwargs):
    return "JSON"


def richiesta(username=None):
    headers = []
    if username:
        token = create_session_token(username, is_admin=True)
        headers.append((b"cookie", f"{SESSION_COOKIE_NAME}={token}".encode()))
    return Request({
        "type": "http", "method": "GET", "path": "/edizioni", "raw_path": b"/edizioni",
        "query_string": b"", "scheme": "http", "server": ("test", 80),
        "headers": headers, "router": main.app.router, "app": main.app,
    })


class InventarioEdizioneTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (
            Edizione, Famiglia, OperazioneEdizione, Partecipante, Pagamento,
            PeriodoEvento, Tariffa, RicevutaPagamento, RicevutaPartecipante,
            LogEvento, Operatore, CancellazioneEdizione, CancellazioneFile,
            PreferenzaStanzaNucleo, EdificioStanze, PianoStanze, Stanza,
            IndisponibilitaStanze, AssegnazioneStanza, SistemazionePartecipante,
        ):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)

        self.chiusa = Edizione(anno=2026, stato="chiusa")
        self.altra = Edizione(anno=2027, stato="attiva")
        self.famiglia = Famiglia(
            edizione=self.chiusa, referente_nome="Ada", referente_cognome="Esempio",
            email="ada@example.org",
        )
        self.altra_famiglia = Famiglia(
            edizione=self.altra, referente_nome="Leo", referente_cognome="Esempio",
            email="leo@example.org",
        )
        self.partecipante = Partecipante(famiglia=self.famiglia, nome="Ada", cognome="Esempio")
        self.altro_partecipante = Partecipante(famiglia=self.altra_famiglia, nome="Leo", cognome="Esempio")
        self.pagamento = Pagamento(partecipante=self.partecipante, importo_dovuto=10)
        self.ricevuta = RicevutaPagamento(
            famiglia=self.famiglia, nome_file_originale="fittizio.pdf",
            storage_path="famiglia_fittizia/ricevuta-fittizia.pdf",
        )
        self.altra_ricevuta = RicevutaPagamento(
            famiglia=self.altra_famiglia, nome_file_originale="fittizio.pdf",
            storage_path="famiglia_altra/ricevuta-fittizia.pdf",
        )
        self.periodo = PeriodoEvento(edizione=self.chiusa, tipo_evento="cun_fest")
        self.tariffa = Tariffa(edizione=self.chiusa, tipo_evento="cun_fest")
        self.operazione = OperazioneEdizione(
            edizione=self.chiusa, tipo="invio_fittizio", stato="conclusa",
            riferimento_tecnico="riferimento-fittizio",
        )
        self.db.add_all([
            self.pagamento, self.ricevuta, self.altra_ricevuta, self.altro_partecipante,
            RicevutaPartecipante(ricevuta=self.ricevuta, partecipante=self.partecipante),
            self.periodo, self.tariffa, self.operazione,
        ])
        self.db.flush()
        self.log_destinato = LogEvento(
            oggetto_tipo="partecipante", oggetto_id=self.partecipante.id,
            azione="fittizio", dettagli={"valore": "fittizio"},
        )
        self.log_altro = LogEvento(
            oggetto_tipo="partecipante", oggetto_id=self.altro_partecipante.id, azione="fittizio",
        )
        self.log_ambiguo = LogEvento(
            oggetto_tipo="operatore", oggetto_id=self.partecipante.id, azione="fittizio",
        )
        self.db.add_all([self.log_destinato, self.log_altro, self.log_ambiguo])
        self.db.add(Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True))
        self.db.add(Operatore(username="revocato-fittizio", password_hash="fittizio", attivo=False, is_admin=True))
        self.db.add(Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False))
        self.db.commit()

    def test_inventario_isola_edizione_e_log_per_tipo_e_identificativo(self):
        risultato = inventario_edizione(self.db, self.chiusa.id)
        self.assertEqual(risultato.famiglie, (self.famiglia.id,))
        self.assertEqual(risultato.partecipanti, (self.partecipante.id,))
        self.assertEqual(risultato.pagamenti, (self.pagamento.id,))
        self.assertEqual(risultato.ricevute, ((self.ricevuta.id, self.ricevuta.storage_path),))
        self.assertEqual(risultato.periodi, (self.periodo.id,))
        self.assertEqual(risultato.tariffe, (self.tariffa.id,))
        self.assertEqual(risultato.operazioni, (self.operazione.id,))
        self.assertEqual(risultato.log, (self.log_destinato.id,))

    def test_blocca_edizioni_non_chiuse_e_operazioni_incerto_o_in_corso(self):
        with self.assertRaises(InventarioNonValidoError):
            inventario_edizione(self.db, self.altra.id)
        for stato in ("in_corso", "incerta"):
            self.operazione.stato = stato
            self.db.flush()
            with self.subTest(stato=stato), self.assertRaises(InventarioNonValidoError):
                inventario_edizione(self.db, self.chiusa.id)

    def test_blocca_collegamento_ricevuta_a_famiglia_diversa(self):
        self.db.add(RicevutaPartecipante(ricevuta=self.ricevuta, partecipante=self.altro_partecipante))
        self.db.flush()
        with self.assertRaises(InventarioNonValidoError):
            inventario_edizione(self.db, self.chiusa.id)

    def test_blocca_assegnazioni_tra_edizioni(self):
        edificio = EdificioStanze(edizione=self.chiusa, nome="A")
        stanza = Stanza(piano=PianoStanze(edificio=edificio, nome="1"), nome="101", capienza=2)
        self.db.add(AssegnazioneStanza(
            partecipante=self.altro_partecipante, stanza=stanza, notte=date(2026, 8, 1)
        ))
        self.db.flush()
        with self.assertRaises(InventarioNonValidoError):
            inventario_edizione(self.db, self.chiusa.id)

    def test_cancellazione_selettiva_dei_dati_stanze(self):
        edificio = EdificioStanze(edizione=self.chiusa, nome="A")
        piano = PianoStanze(edificio=edificio, nome="1")
        stanza = Stanza(piano=piano, nome="101", capienza=2)
        altro_edificio = EdificioStanze(edizione=self.altra, nome="A")
        altra_stanza = Stanza(piano=PianoStanze(edificio=altro_edificio, nome="1"), nome="101", capienza=2)
        self.db.add_all([
            AssegnazioneStanza(partecipante=self.partecipante, stanza=stanza, notte=date(2026, 8, 1)),
            AssegnazioneStanza(partecipante=self.altro_partecipante, stanza=altra_stanza, notte=date(2027, 8, 1)),
            IndisponibilitaStanze(piano=piano, notte=date(2026, 8, 2)),
            IndisponibilitaStanze(stanza=altra_stanza, notte=date(2027, 8, 2)),
            SistemazionePartecipante(partecipante=self.partecipante, dorme_altrove=True),
            SistemazionePartecipante(partecipante=self.altro_partecipante, dorme_altrove=True),
            PreferenzaStanzaNucleo(famiglia=self.famiglia, testo="Richiesta fittizia"),
            PreferenzaStanzaNucleo(famiglia=self.altra_famiglia, testo="Altra richiesta fittizia"),
        ])
        self.db.commit()
        edizione_id, altra_stanza_id = self.chiusa.id, altra_stanza.id
        inventario = inventario_edizione(self.db, edizione_id)
        self.assertEqual(len(inventario.assegnazioni), 1)
        self.assertEqual(len(inventario.indisponibilita), 1)
        self.assertEqual(len(inventario.preferenze_stanza), 1)
        html = main.edizioni_cancellazione_pagina(edizione_id, richiesta("admin-fittizio"), self.db).body.decode()
        self.assertIn("Edifici: 1", html)
        self.assertIn("assegnazioni: 1", html)
        self.assertIn("preferenze comuni: 1", html)
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione"),
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
        self.db.expire_all()
        self.assertIsNone(self.db.get(Edizione, edizione_id))
        self.assertIsNotNone(self.db.get(Stanza, altra_stanza_id))
        for modello in (AssegnazioneStanza, IndisponibilitaStanze, SistemazionePartecipante, PreferenzaStanzaNucleo):
            self.assertEqual(self.db.query(modello).count(), 1)

    def test_nuovi_dati_stanze_cambiano_impronta_della_cancellazione(self):
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.db.add(PreferenzaStanzaNucleo(famiglia=self.famiglia, testo="Richiesta fittizia"))
            self.db.commit()
            with self.assertRaises(CancellazioneNonDisponibileError):
                esegui_cancellazione(self.db, edizione_id, "admin-fittizio")
            elimina.assert_not_called()

    def test_blocca_percorsi_ambigui(self):
        for percorso in ("../altra", "/assoluto", "cartella/%2e%2e/file", "file?altro=1", "file\\altro"):
            self.ricevuta.storage_path = percorso
            self.db.flush()
            with self.subTest(percorso=percorso), self.assertRaises(InventarioNonValidoError):
                inventario_edizione(self.db, self.chiusa.id)

    def test_completamento_elimina_solo_edizione_e_log_attribuibili(self):
        edizione_id, famiglia_id = self.chiusa.id, self.famiglia.id
        altra_id, altro_log, log_ambiguo = self.altra.id, self.log_altro.id, self.log_ambiguo.id
        log_eliminato = self.log_destinato.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
        elimina.assert_called_once_with("famiglia_fittizia/ricevuta-fittizia.pdf", "configurazione-fittizia")
        self.db.expire_all()
        self.assertIsNone(self.db.get(Edizione, edizione_id))
        self.assertIsNone(self.db.get(Famiglia, famiglia_id))
        self.assertIsNone(self.db.get(LogEvento, log_eliminato))
        self.assertIsNotNone(self.db.get(Edizione, altra_id))
        self.assertIsNotNone(self.db.get(LogEvento, altro_log))
        self.assertIsNotNone(self.db.get(LogEvento, log_ambiguo))
        self.assertEqual(self.db.query(CancellazioneEdizione).count(), 0)
        self.assertEqual(self.db.query(CancellazioneFile).count(), 0)

    def test_errore_dopo_un_successo_conserva_dati_e_richiede_attestazione(self):
        seconda = RicevutaPagamento(
            famiglia=self.famiglia, nome_file_originale="altro-fittizio.pdf",
            storage_path="famiglia_fittizia/secondo-fittizio.pdf",
        )
        self.db.add(seconda)
        self.db.commit()
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione", side_effect=[None, StorageServiceError("errore simulato")]) as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.assertFalse(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            self.assertEqual(elimina.call_count, 2)
            self.assertIsNotNone(self.db.get(Edizione, edizione_id))
            self.assertEqual(self.db.query(RicevutaPagamento).filter_by(famiglia_id=self.famiglia.id).count(), 2)
            file = self.db.query(CancellazioneFile).order_by(CancellazioneFile.id).all()
            self.assertEqual([r.stato for r in file], ["eliminato", "incerta"])
            html = main.edizioni_cancellazione_pagina(edizione_id, richiesta("admin-fittizio"), self.db).body.decode()
            self.assertIn("errore simulato", html)
            self.assertIn("secondo-fittizio.pdf", html)
            self.assertNotIn("Edizione e file Storage registrati eliminati", html)
            with self.assertRaises(CancellazioneNonDisponibileError):
                esegui_cancellazione(self.db, edizione_id, "admin-fittizio")
            with self.assertRaises(CancellazioneNonDisponibileError):
                risolvi_cancellazione(self.db, edizione_id, "admin-fittizio", file[1].id, "non_avvenuto", None)
            risolvi_cancellazione(self.db, edizione_id, "admin-fittizio", file[1].id, "non_avvenuto", "confermo")
            elimina.side_effect = None
            self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            self.assertEqual(elimina.call_count, 3)

    def test_operazione_concorrente_non_ripete_file(self):
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")

            def richiesta_concorrente(*args):
                with self.assertRaises(CancellazioneNonDisponibileError):
                    esegui_cancellazione(self.db, edizione_id, "admin-fittizio")

            elimina.side_effect = richiesta_concorrente
            self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            elimina.assert_called_once()

    def test_errore_database_annulla_dati_e_conserva_esiti_file(self):
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            with patch.object(self.db, "delete", side_effect=SQLAlchemyError("errore simulato")):
                self.assertFalse(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            self.db.expire_all()
            self.assertIsNotNone(self.db.get(Edizione, edizione_id))
            self.assertEqual(self.db.query(CancellazioneFile).one().stato, "eliminato")
            self.assertEqual(self.db.query(CancellazioneEdizione).one().stato, "bloccata")
            self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            elimina.assert_called_once()

    def test_interruzione_durante_file_resta_persistente_e_richiede_verifica(self):
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione", side_effect=KeyboardInterrupt),
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            with self.assertRaises(KeyboardInterrupt):
                esegui_cancellazione(self.db, edizione_id, "admin-fittizio")
        self.db.close()
        self.db = Session(self.engine)
        self.addCleanup(self.db.close)
        self.assertIsNotNone(self.db.get(Edizione, edizione_id))
        self.assertEqual(self.db.query(CancellazioneEdizione).one().stato, "in_corso")
        file = self.db.query(CancellazioneFile).one()
        self.assertEqual(file.stato, "in_corso")
        with patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"):
            with self.assertRaises(CancellazioneNonDisponibileError):
                esegui_cancellazione(self.db, edizione_id, "admin-fittizio")
            with self.assertRaises(CancellazioneNonDisponibileError):
                risolvi_cancellazione(self.db, edizione_id, "revocato-fittizio", file.id, "avvenuto", "confermo")
            self.db.rollback()
            with self.assertRaises(HTTPException):
                main.edizioni_cancellazione_risolvi(
                    edizione_id, richiesta("admin-fittizio"), "token-non-valido",
                    "avvenuto", "confermo", file.id, self.db,
                )
            risolvi_cancellazione(self.db, edizione_id, "admin-fittizio", file.id, "avvenuto", "confermo")
            with patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina:
                self.assertTrue(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
                elimina.assert_not_called()

    def test_riepilogo_distinguibile_e_protetto(self):
        duplicata = Edizione(anno=2026, stato="chiusa")
        self.db.add(duplicata)
        self.db.commit()
        admin = richiesta("admin-fittizio")
        html = main.edizioni_cancellazione_pagina(self.chiusa.id, admin, self.db).body.decode()
        self.assertIn(f"ID {self.chiusa.id}", html)
        self.assertIn("2026", html)
        self.assertIn("Google Drive", html)
        self.assertIn("rimborsi", html)
        self.assertEqual(main.edizioni_cancellazione_pagina(self.chiusa.id, richiesta(), self.db).status_code, 303)
        for username in ("revocato-fittizio", "operatore-fittizio"):
            with self.subTest(username=username), self.assertRaises(HTTPException) as errore:
                main.edizioni_cancellazione_pagina(self.chiusa.id, richiesta(username), self.db)
            self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException):
            main.edizioni_cancellazione_pagina(self.altra.id, admin, self.db)

    def test_conferma_e_autorizzazione_negate_senza_operazioni_esterne(self):
        token = crea_token_edizioni("admin-fittizio")
        bozza = Edizione(anno=2028, stato="bozza")
        self.db.add(bozza)
        self.db.commit()
        with (
            patch.object(main, "prepara_cancellazione") as prepara,
            patch.object(main, "esegui_cancellazione") as esegui,
        ):
            for anno, token_utente in (("2027", token), ("", token), ("2026", "non-valido")):
                with self.subTest(anno=anno), self.assertRaises(HTTPException):
                    main.edizioni_cancella(self.chiusa.id, richiesta("admin-fittizio"), anno, token_utente, self.db)
            with self.assertRaises(HTTPException):
                main.edizioni_cancella(self.altra.id, richiesta("admin-fittizio"), "2027", token, self.db)
            with self.assertRaises(HTTPException):
                main.edizioni_cancella(bozza.id, richiesta("admin-fittizio"), "2028", token, self.db)
            with self.assertRaises(HTTPException):
                main.edizioni_cancella(self.chiusa.id, richiesta("revocato-fittizio"), "2026", token, self.db)
            prepara.assert_not_called()
            esegui.assert_not_called()

    def test_richiesta_mostra_esito_di_errore_senza_successo(self):
        with patch.object(main, "prepara_cancellazione", side_effect=StorageServiceError("errore simulato")):
            pagina = main.edizioni_cancella(
                self.chiusa.id, richiesta("admin-fittizio"), "2026", crea_token_edizioni("admin-fittizio"), self.db,
            )
        self.assertEqual(pagina.status_code, 409)
        self.assertIn("errore simulato", pagina.body.decode())
        self.assertNotIn("Edizione e file Storage registrati eliminati", pagina.body.decode())

    def test_incoerenza_blocca_la_richiesta_prima_della_cancellazione_dei_file(self):
        self.db.add(RicevutaPartecipante(ricevuta=self.ricevuta, partecipante=self.altro_partecipante))
        self.db.commit()
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            pagina = main.edizioni_cancella(
                self.chiusa.id, richiesta("admin-fittizio"), "2026", crea_token_edizioni("admin-fittizio"), self.db,
            )
        self.assertEqual(pagina.status_code, 409)
        elimina.assert_not_called()
        self.assertEqual(self.db.query(CancellazioneEdizione).count(), 0)
        self.assertIsNotNone(self.db.get(RicevutaPagamento, self.ricevuta.id))

    def test_post_completo_mostra_avviso_sui_limiti(self):
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione"),
        ):
            pagina = main.edizioni_cancella(
                self.chiusa.id, richiesta("admin-fittizio"), "2026", crea_token_edizioni("admin-fittizio"), self.db,
            )
        html = pagina.body.decode()
        self.assertIn("Edizione e file Storage registrati eliminati", html)
        for avviso in ("Drive", "backup", "esportazioni", "messaggi", "Registri non attribuibili", "rimborsi"):
            self.assertIn(avviso, html)

    def test_versionamento_cambiato_prima_della_finalizzazione_conserva_dati(self):
        edizione_id = self.chiusa.id
        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", side_effect=[
                "configurazione-fittizia", "configurazione-fittizia", StorageServiceError("stato non valido")
            ]),
            patch("app.eliminazione_edizioni.elimina_file_edizione") as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.assertFalse(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            elimina.assert_called_once()
        self.assertIsNotNone(self.db.get(Edizione, edizione_id))
        self.assertEqual(self.db.query(CancellazioneFile).one().stato, "eliminato")
        self.assertEqual(self.db.query(CancellazioneEdizione).one().stato, "bloccata")

    def test_versionamento_cambiato_tra_file_blocca_il_secondo(self):
        seconda = RicevutaPagamento(
            famiglia=self.famiglia, nome_file_originale="altro-fittizio.pdf",
            storage_path="famiglia_fittizia/secondo-fittizio.pdf",
        )
        self.db.add(seconda)
        self.db.commit()
        edizione_id = self.chiusa.id
        richiesta_http = httpx.Request("GET", "https://esempio.invalid")
        disabled = httpx.Response(200, json={"id": "bucket-fittizio", "versioning_status": "DISABLED"}, request=richiesta_http)
        enabled = httpx.Response(200, json={"id": "bucket-fittizio", "versioning_status": "ENABLED"}, request=richiesta_http)
        eliminato = httpx.Response(200, json={"message": "Successfully deleted"}, request=richiesta_http)
        with (
            patch.dict(os.environ, {
                "SUPABASE_URL": "https://esempio.invalid",
                "SUPABASE_SERVICE_ROLE_KEY": "chiave-fittizia",
                "SUPABASE_STORAGE_BUCKET": "bucket-fittizio",
            }, clear=True),
            patch("app.storage_service.httpx.get", side_effect=[disabled, disabled, disabled, enabled]),
            patch("app.storage_service.httpx.delete", return_value=eliminato) as elimina,
        ):
            prepara_cancellazione(self.db, edizione_id, "admin-fittizio")
            self.assertFalse(esegui_cancellazione(self.db, edizione_id, "admin-fittizio"))
            elimina.assert_called_once()
        self.assertIsNotNone(self.db.get(Edizione, edizione_id))
        self.assertEqual(
            [r.stato for r in self.db.query(CancellazioneFile).order_by(CancellazioneFile.id)],
            ["eliminato", "incerta"],
        )


if __name__ == "__main__":
    unittest.main()
