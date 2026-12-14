import unittest
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException

from app import main
from app.calcolo import CalcoloPrezzoError
from app.models import Edizione, Famiglia, OperazioneEdizione, Partecipante
from app.schemas import IscrizioneFamigliaRequest


class FakeSession:
    def __init__(self):
        self.entities = []
        self.next_family_id = 1
        self.next_participant_id = 1
        self.commit_count = 0

    def add(self, entity):
        if isinstance(entity, Famiglia) and entity.id is None:
            entity.id = self.next_family_id
            self.next_family_id += 1
        elif isinstance(entity, Partecipante) and entity.id is None:
            entity.id = self.next_participant_id
            self.next_participant_id += 1
        self.entities.append(entity)

    def flush(self):
        pass

    def commit(self):
        self.commit_count += 1

    def rollback(self):
        pass


def payload_famiglia() -> IscrizioneFamigliaRequest:
    partecipanti = [
        {
            "nome": nome,
            "cognome": "Rossi",
            "genere": "non_indicato",
            "data_arrivo": date(2026, 8, 1),
            "data_partenza": date(2026, 8, 2),
            "flag_cun_fest": True,
        }
        for nome in ("Anna", "Luca")
    ]
    return IscrizioneFamigliaRequest(
        referente={"nome": "Anna", "cognome": "Rossi", "email": "famiglia@example.org"},
        partecipanti=partecipanti,
    )


class SignupFlowTests(unittest.TestCase):
    def setUp(self):
        blocco = patch.object(
            main, "_edizione_attiva_con_blocco", return_value=Edizione(id=1, anno=2026, stato="attiva")
        )
        blocco.start()
        self.addCleanup(blocco.stop)
        registro = patch.object(
            main, "registra_operazione",
            side_effect=lambda *args: OperazioneEdizione(riferimento_tecnico="riferimento-fittizio"),
        )
        registro.start()
        self.addCleanup(registro.stop)

    def test_signup_calculates_prices_syncs_payments_and_sends_one_family_email(self):
        db = FakeSession()
        with (
            patch.object(main, "ottieni_periodo_evento", return_value=(date(2026, 8, 1), date(2026, 8, 2))),
            patch.object(main, "calcola_prezzo_partecipante") as calcola,
            patch.object(main, "sincronizza_pagamento") as sincronizza,
            patch.object(
                main,
                "_contesto_email_partecipante",
                side_effect=lambda p, _db: {"nome": p.nome, "hasPrezzo": p.prezzo_netto is not None},
            ),
            patch.object(main, "invia_conferma_nucleo") as invia,
        ):
            def calcola_prezzo(partecipante, _db):
                partecipante.prezzo_netto = 100
                return {"prezzo_netto": 100}

            calcola.side_effect = calcola_prezzo
            risposta = main.iscriviti(payload_famiglia(), db)

        self.assertEqual(risposta["status"], "ok")
        self.assertEqual(calcola.call_count, 2)
        self.assertEqual(sincronizza.call_count, 4)
        invia.assert_called_once()
        self.assertEqual(invia.call_args.kwargs["email"], "famiglia@example.org")
        self.assertEqual([c["nome"] for c in invia.call_args.kwargs["contesti"]], ["Anna", "Luca"])
        self.assertTrue(all(c["hasPrezzo"] for c in invia.call_args.kwargs["contesti"]))

    def test_api_rifiuta_genere_mancante_o_non_valido_senza_salvare(self):
        rotta = next(
            r for r in main.app.routes
            if getattr(r, "path", None) == "/iscriviti" and "POST" in getattr(r, "methods", set())
        )
        for valore in (None, "altro"):
            with self.subTest(valore=valore):
                payload = payload_famiglia().model_dump(mode="json")
                if valore is None:
                    del payload["partecipanti"][1]["genere"]
                else:
                    payload["partecipanti"][1]["genere"] = valore
                _, errori = rotta.body_field.validate(payload, {}, loc=("body",))
                self.assertTrue(errori)
                self.assertEqual(errori[0]["loc"], ("body", "partecipanti", 1, "genere"))

    def test_iscrizione_conserva_genere_e_preferenze(self):
        db = FakeSession()
        payload = payload_famiglia()
        payload.partecipanti[0].genere = "F"
        payload.partecipanti[0].preferenza_stanza = "Preferenza fittizia"
        payload.preferenza_stanza_nucleo = "Preferenza comune fittizia"
        with (
            patch.object(main, "ottieni_periodo_evento", return_value=(date(2026, 8, 1), date(2026, 8, 2))),
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo"),
        ):
            main.iscriviti(payload, db)
        partecipanti = [e for e in db.entities if isinstance(e, Partecipante)]
        preferenze = [e for e in db.entities if isinstance(e, main.PreferenzaStanzaNucleo)]
        self.assertEqual((partecipanti[0].genere, partecipanti[0].preferenza_stanza), ("F", "Preferenza fittizia"))
        self.assertEqual([p.genere for p in partecipanti], ["F", "non_indicato"])
        self.assertEqual([p.testo for p in preferenze], ["Preferenza comune fittizia"])

    def test_missing_tariff_does_not_abort_other_family_members(self):
        db = FakeSession()
        with (
            patch.object(main, "ottieni_periodo_evento", return_value=(date(2026, 8, 1), date(2026, 8, 2))),
            patch.object(main, "calcola_prezzo_partecipante") as calcola,
            patch.object(main, "sincronizza_pagamento"),
            patch.object(
                main,
                "_contesto_email_partecipante",
                side_effect=lambda p, _db: {"nome": p.nome, "hasPrezzo": p.prezzo_netto is not None},
            ),
            patch.object(main, "invia_conferma_nucleo") as invia,
        ):
            def calcola_prezzo(partecipante, _db):
                if partecipante.nome == "Anna":
                    raise CalcoloPrezzoError("Tariffa non trovata")
                partecipante.prezzo_netto = 100
                return {"prezzo_netto": 100}

            calcola.side_effect = calcola_prezzo
            main.iscriviti(payload_famiglia(), db)

        invia.assert_called_once()
        contesti = invia.call_args.kwargs["contesti"]
        self.assertEqual([c["hasPrezzo"] for c in contesti], [False, True])

    @patch.object(main, "invia_annullamento_nucleo")
    def test_operator_can_cancel_remaining_family_from_cancelled_head(self, invia):
        db = FakeSession()
        famiglia = Famiglia(
            referente_nome="Anna", referente_cognome="Rossi", email="famiglia@example.org"
        )
        referente = Partecipante(nome="Anna", cognome="Rossi", stato_iscrizione="Annullata")
        altro = Partecipante(nome="Luca", cognome="Rossi", stato_iscrizione="Da_calcolare")
        referente.famiglia = famiglia
        altro.famiglia = famiglia
        famiglia.partecipanti = [referente, altro]

        ok, errore = main._esegui_annullamento(
            db, referente, famiglia, "nucleo", operatore_label="operatore"
        )

        self.assertTrue(ok)
        self.assertIsNone(errore)
        self.assertEqual(altro.stato_iscrizione, "Annullata")
        invia.assert_called_once_with(
            email="famiglia@example.org", nomi=["Luca Rossi"],
            riferimento_tecnico="riferimento-fittizio",
        )


class FakeOperatorSession(FakeSession):
    def __init__(self, partecipante):
        super().__init__()
        self.partecipante = partecipante

    def query(self, *args):
        return self

    def options(self, *args):
        return self

    def filter(self, *args):
        return self

    def first(self):
        return self.partecipante


class DateIscrizioneTests(unittest.TestCase):
    def setUp(self):
        blocco = patch.object(
            main, "_edizione_attiva_con_blocco", return_value=Edizione(id=1, anno=2026, stato="attiva")
        )
        blocco.start()
        self.addCleanup(blocco.stop)
        registro = patch.object(
            main, "registra_operazione",
            side_effect=lambda *args: OperazioneEdizione(riferimento_tecnico="riferimento-fittizio"),
        )
        registro.start()
        self.addCleanup(registro.stop)
        self.inizio = date(2026, 8, 1)
        self.fine = date(2026, 8, 3)
        self.periodi = {"cun_fest": (self.inizio, self.fine)}

    def periodo(self, _db, eventi):
        return self.periodi.get(eventi[0], (None, None))

    def iscrivi(self, payload):
        db = FakeSession()
        with (
            patch.object(main, "ottieni_periodo_evento", side_effect=self.periodo),
            patch.object(main, "calcola_prezzo_partecipante"),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_contesto_email_partecipante", return_value={}),
            patch.object(main, "invia_conferma_nucleo") as invia,
        ):
            try:
                risultato = main.iscriviti(payload, db)
            except HTTPException as exc:
                risultato = exc
        return db, invia, risultato

    def modifica(self, partecipante=None, **override):
        partecipante = partecipante or Partecipante(
            id=1, nome="Anna", cognome="Rossi", stato_iscrizione="Attiva",
            data_arrivo=self.inizio, data_partenza=self.fine, flag_cun_fest=True,
        )
        db = FakeOperatorSession(partecipante)
        parametri = {
            "partecipante_id": 1, "request": None, "data_arrivo": self.inizio,
            "data_partenza": self.fine, "pasto_arrivo": "nessuno",
            "pasto_partenza": "nessuno", "fascia_prezzo": "Altro", "note": "",
            "flag_solo_pranzo_cun": None, "flag_precun": None,
            "flag_campo_famiglie": None, "flag_cun_fest": "on",
            "flag_bosco_domenica": None, "flag_cena_ristorante_domenica": None, "db": db,
        }
        parametri.update(override)
        with (
            patch.object(main, "_richiedi_operatore_attuale", return_value=("operatore-test", None)),
            patch.object(main, "ottieni_periodo_evento", side_effect=self.periodo),
            patch.object(main, "calcola_prezzo_partecipante", return_value={}),
            patch.object(main, "sincronizza_pagamento"),
            patch.object(main, "_registra_aggiornamento_prezzo"),
            patch.object(main, "_invia_email_aggiornamento_prezzo") as invia,
        ):
            risposta = main.modifica_iscrizione_submit(**parametri)
        return db, partecipante, invia, risposta

    def test_modifica_preserva_nuovi_campi_se_omessi_e_rifiuta_genere_non_valido(self):
        partecipante = Partecipante(
            id=1, nome="Alfa", cognome="Prova", stato_iscrizione="Attiva",
            data_arrivo=self.inizio, data_partenza=self.fine, flag_cun_fest=True,
            genere="F", preferenza_stanza="Preferenza fittizia",
        )
        with self.assertRaises(HTTPException) as errore:
            self.modifica(partecipante=partecipante, genere="M")
        self.assertEqual(errore.exception.status_code, 403)
        db, _, _, risposta = self.modifica(
            partecipante=partecipante, genere="non_valido",
            token_stanze=main.crea_token_edizioni("operatore-test"),
        )
        self.assertIn("errore=", risposta.headers["location"])
        self.assertEqual(db.commit_count, 0)
        self.assertEqual((partecipante.genere, partecipante.preferenza_stanza), ("F", "Preferenza fittizia"))

        db, _, _, risposta = self.modifica(partecipante=partecipante)
        self.assertEqual(risposta.status_code, 303)
        self.assertGreater(db.commit_count, 0)
        self.assertEqual((partecipante.genere, partecipante.preferenza_stanza), ("F", "Preferenza fittizia"))

    def test_periodi_non_validi_bloccano_entrambi_i_flussi(self):
        for periodo in ((None, None), (self.inizio, None), (None, self.fine), (self.fine, self.inizio)):
            with self.subTest(periodo=periodo):
                self.periodi["cun_fest"] = periodo
                db, invia, risposta = self.iscrivi(payload_famiglia())
                self.assertIsInstance(risposta, HTTPException)
                self.assertIn("periodo", risposta.detail)
                self.assertEqual(db.entities, [])
                invia.assert_not_called()
                db, partecipante, invia, risposta = self.modifica()
                self.assertIn("errore=", risposta.headers["location"])
                self.assertEqual((partecipante.data_arrivo, partecipante.data_partenza), (self.inizio, self.fine))
                self.assertEqual(db.commit_count, 0)
                invia.assert_not_called()

    def test_piu_eventi_richiedono_entrambi_i_periodi_e_ammettono_il_giorno_intermedio(self):
        self.periodi["precun"] = (date(2026, 7, 28), date(2026, 7, 29))
        payload = payload_famiglia()
        p = payload.partecipanti[0]
        p.flag_precun = True
        p.data_arrivo = date(2026, 7, 30)
        p.data_partenza = self.fine
        db, _, risposta = self.iscrivi(payload)
        self.assertEqual(risposta["status"], "ok")
        db, _, _, risposta = self.modifica(
            flag_precun="on", data_arrivo=date(2026, 7, 30), data_partenza=self.fine
        )
        self.assertIn("/dashboard?ok=1", risposta.headers["location"])

        self.periodi["precun"] = (None, None)
        db, _, risposta = self.iscrivi(payload)
        self.assertIsInstance(risposta, HTTPException)
        self.assertEqual(db.entities, [])
        db, _, _, risposta = self.modifica(flag_precun="on")
        self.assertIn("errore=", risposta.headers["location"])
        self.assertEqual(db.commit_count, 0)

    def test_date_fuori_intervallo_o_invertite_non_salvano_nessuno(self):
        for arrivo, partenza in (
            (date(2026, 7, 31), self.fine),
            (self.inizio, date(2026, 8, 4)),
            (self.fine, self.inizio),
        ):
            with self.subTest(arrivo=arrivo, partenza=partenza):
                payload = payload_famiglia()
                payload.partecipanti[1].data_arrivo = arrivo
                payload.partecipanti[1].data_partenza = partenza
                db, invia, risposta = self.iscrivi(payload)
                self.assertIsInstance(risposta, HTTPException)
                self.assertEqual(db.entities, [])
                invia.assert_not_called()
                db, partecipante, invia, risposta = self.modifica(data_arrivo=arrivo, data_partenza=partenza)
                self.assertIn("errore=", risposta.headers["location"])
                self.assertEqual((partecipante.data_arrivo, partecipante.data_partenza), (self.inizio, self.fine))
                self.assertEqual(db.commit_count, 0)
                invia.assert_not_called()

    def test_stesso_giorno_e_estremi_sono_accettati(self):
        for arrivo, partenza in ((self.inizio, self.inizio), (self.inizio, self.fine)):
            with self.subTest(arrivo=arrivo, partenza=partenza):
                payload = payload_famiglia()
                payload.partecipanti[0].data_arrivo = arrivo
                payload.partecipanti[0].data_partenza = partenza
                _, _, risposta = self.iscrivi(payload)
                self.assertEqual(risposta["status"], "ok")
                db, partecipante, _, risposta = self.modifica(data_arrivo=arrivo, data_partenza=partenza)
                self.assertIn("/dashboard?ok=1", risposta.headers["location"])
                self.assertEqual((partecipante.data_arrivo, partecipante.data_partenza), (arrivo, partenza))
                self.assertEqual(db.commit_count, 1)

    def test_solo_pranzo_valida_il_periodo_e_usa_le_date_automatiche(self):
        for periodo, valido in (
            ((None, None), False), ((None, self.fine), False),
            ((self.fine, self.inizio), False), ((self.inizio, None), True),
            ((self.inizio, self.fine), True),
        ):
            with self.subTest(periodo=periodo):
                self.periodi["pranzo_cun"] = periodo
                payload = payload_famiglia()
                p = payload.partecipanti[0]
                p.flag_cun_fest = False
                p.flag_solo_pranzo_cun = True
                db, invia, risposta = self.iscrivi(payload)
                db_op, partecipante, invia_op, risposta_op = self.modifica(
                    flag_solo_pranzo_cun="true", flag_cun_fest=None
                )
                if valido:
                    attese = (periodo[0], periodo[1] or periodo[0])
                    self.assertEqual(risposta["status"], "ok")
                    creato = next(e for e in db.entities if isinstance(e, Partecipante))
                    self.assertEqual((creato.data_arrivo, creato.data_partenza), attese)
                    self.assertIn("/dashboard?ok=1", risposta_op.headers["location"])
                    self.assertEqual((partecipante.data_arrivo, partecipante.data_partenza), attese)
                else:
                    self.assertIsInstance(risposta, HTTPException)
                    self.assertEqual(db.entities, [])
                    invia.assert_not_called()
                    self.assertIn("errore=", risposta_op.headers["location"])
                    self.assertEqual((partecipante.data_arrivo, partecipante.data_partenza), (self.inizio, self.fine))
                    self.assertEqual(db_op.commit_count, 0)
                    invia_op.assert_not_called()


if __name__ == "__main__":
    unittest.main()