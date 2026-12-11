import unittest
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import main
from app.models import Edizione, Famiglia, OperazioneEdizione, Partecipante


class ComunicazioniEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, OperazioneEdizione, Partecipante):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        attiva = Edizione(anno=2027, stato="attiva")
        chiusa = Edizione(anno=2026, stato="chiusa")
        famiglia_attiva = Famiglia(
            edizione=attiva, referente_nome="Anna", referente_cognome="Esempio", email="attivo@example.org"
        )
        famiglia_chiusa = Famiglia(
            edizione=chiusa, referente_nome="Luca", referente_cognome="Esempio", email="storico@example.org"
        )
        self.attivo = Partecipante(
            famiglia=famiglia_attiva, nome="Anna", cognome="Esempio", token_annullamento="token-attivo-fittizio"
        )
        self.storico = Partecipante(
            famiglia=famiglia_chiusa, nome="Luca", cognome="Esempio", token_annullamento="token-storico-fittizio"
        )
        self.db.add_all([self.attivo, self.storico])
        self.db.commit()

    def test_vecchio_link_non_mostra_ne_annulla_iscrizione(self):
        with (
            patch.object(main, "invia_annullamento") as invia,
            patch.object(main, "invia_annullamento_nucleo") as invia_nucleo,
        ):
            with self.assertRaises(HTTPException) as errore:
                main.annulla_self_service_form("token-storico-fittizio", object(), self.db)
            self.assertEqual(errore.exception.status_code, 404)
            self.assertIn("non più disponibile", errore.exception.detail)
            with self.assertRaises(HTTPException) as errore:
                main.annulla_self_service_submit(
                    "token-storico-fittizio", request=object(), azione="singola",
                    nuovo_referente_nome="", nuovo_referente_cognome="",
                    nuovo_referente_email="", nuovo_referente_telefono="", db=self.db,
                )
            self.assertEqual(errore.exception.status_code, 404)
            invia.assert_not_called()
            invia_nucleo.assert_not_called()
        self.assertNotEqual(self.storico.stato_iscrizione, "Annullata")

    def test_comunicazione_simulata_esclude_destinatari_storici(self):
        log_fittizio = object()
        aggiungi = self.db.add
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "invia_comunicazione_massa") as invia,
            patch.object(main.templates, "TemplateResponse"),
            patch.object(main, "LogEvento", return_value=log_fittizio),
            patch.object(self.db, "add", side_effect=lambda oggetto: (
                None if oggetto is log_fittizio else aggiungi(oggetto)
            )),
        ):
            main.comunicazioni_submit(
                request=object(), azione="invia", provenienza="", stato_iscrizione="",
                tipo_evento=[], combinazione_eventi="qualsiasi", oggetto="Prova",
                testo_libero="Messaggio inventato", db=self.db,
            )
        invia.assert_called_once()
        self.assertEqual(invia.call_args.kwargs["email"], "attivo@example.org")
        self.assertNotEqual(invia.call_args.kwargs["email"], "storico@example.org")
        operazioni = self.db.query(OperazioneEdizione).all()
        self.assertEqual({o.tipo for o in operazioni}, {"comunicazione_email"})
        self.assertTrue(all(o.stato == "conclusa" for o in operazioni))
        email = next(o for o in operazioni if o.tipo == "comunicazione_email")
        self.assertEqual(invia.call_args.kwargs["riferimento_tecnico"], email.riferimento_tecnico)

    def test_comunicazione_incerta_resta_bloccante_e_avvisa_operatore(self):
        self.db.add(Partecipante(famiglia=self.attivo.famiglia, nome="Pietro", cognome="Esempio"))
        self.db.commit()
        riferimenti = []

        def invio_fittizio(**argomenti):
            operazioni = self.db.query(OperazioneEdizione).all()
            self.assertEqual(len(operazioni), 2)
            self.assertIn(argomenti["riferimento_tecnico"], [o.riferimento_tecnico for o in operazioni])
            riferimenti.append(argomenti["riferimento_tecnico"])
            raise main.EmailServiceError("errore simulato")

        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "invia_comunicazione_massa", side_effect=invio_fittizio),
            patch.object(main.templates, "TemplateResponse") as pagina,
        ):
            main.comunicazioni_submit(
                request=object(), azione="invia", provenienza="", stato_iscrizione="",
                tipo_evento=[], combinazione_eventi="qualsiasi", oggetto="Prova",
                testo_libero="Messaggio inventato", db=self.db,
            )
        operazioni = self.db.query(OperazioneEdizione).all()
        self.assertEqual(len(set(riferimenti)), 2)
        self.assertTrue(all(o.stato == "incerta" for o in operazioni))
        self.assertIn("incerto", pagina.call_args.kwargs["context"]["risultato"])


if __name__ == "__main__":
    unittest.main()
