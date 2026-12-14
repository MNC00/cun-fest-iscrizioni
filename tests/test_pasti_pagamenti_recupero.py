import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, Request
from sqlalchemy import create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import URL
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Session

from app import auth, calcolo, main, pagamenti
from app.gestione_stanze import applica_assegnazioni, quadro_sistemazioni, suggerimenti_nucleo
from app.models import (
    AssegnazioneStanza, EdificioStanze, Edizione, Famiglia, IndisponibilitaStanze,
    LogEvento, OperazioneEdizione, Pagamento, Partecipante, PeriodoEvento, PianoStanze,
    PreferenzaStanzaNucleo, SistemazionePartecipante, Stanza, Tariffa,
)
from app.schemas import IscrizioneFamigliaRequest, RichiestaAssegnazioniStanze


@compiles(JSONB, "sqlite")
def jsonb_sqlite(element, compiler, **kwargs):
    return "JSON"


class PrezziPastiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (
            Edizione, Famiglia, Partecipante, PeriodoEvento, Tariffa, LogEvento,
            Pagamento, OperazioneEdizione,
        ):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.edizione = Edizione(anno=2030, stato="attiva")
        self.famiglia = Famiglia(
            edizione=self.edizione, referente_nome="Persona",
            referente_cognome="Prova", email="persona@example.org",
        )
        self.db.add(self.famiglia)
        self.db.add_all([
            PeriodoEvento(edizione=self.edizione, tipo_evento="precun",
                          data_inizio=date(2030, 8, 1), data_fine=date(2030, 8, 2)),
            PeriodoEvento(edizione=self.edizione, tipo_evento="cun_fest",
                          data_inizio=date(2030, 8, 3), data_fine=date(2030, 8, 5)),
            PeriodoEvento(edizione=self.edizione, tipo_evento="pranzo_cun",
                          data_inizio=date(2030, 8, 5), data_fine=date(2030, 8, 5)),
            Tariffa(edizione=self.edizione, tipo_evento="precun", prezzo_notte=30,
                    prezzo_colazione=4, prezzo_pranzo=10, prezzo_cena=12, attivo=True),
            Tariffa(edizione=self.edizione, tipo_evento="cun_fest", prezzo_notte=40,
                    prezzo_colazione=6, prezzo_pranzo=15, prezzo_cena=18, attivo=True),
            Tariffa(edizione=self.edizione, tipo_evento="pranzo_cun",
                    prezzo_pranzo=25, sconto_giovani_percentuale=25, attivo=True),
        ])
        self.db.commit()

    def partecipante(self, **valori):
        dati = {
            "famiglia": self.famiglia, "nome": "Partecipante", "cognome": "Prova",
            "fascia_prezzo": "Altro",
        }
        dati.update(valori)
        persona = Partecipante(**dati)
        self.db.add(persona)
        self.db.flush()
        return persona

    def test_solo_pranzo_salva_prezzo_e_data(self):
        persona = self.partecipante(flag_solo_pranzo_cun=True)
        risultato = calcolo.calcola_prezzo_partecipante(persona, self.db)
        self.db.commit()
        self.db.expire_all()
        salvato = self.db.get(Partecipante, persona.id)
        self.assertEqual((risultato["notti"], risultato["pranzi"], risultato["prezzo_netto"]), (0, 1, 25))
        self.assertEqual(salvato.data_arrivo, date(2030, 8, 5))
        self.assertEqual(float(salvato.prezzo_netto), 25)

    def test_soggiorno_multi_evento_somma_tariffe_giornaliere(self):
        persona = self.partecipante(
            data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 3),
            pasto_arrivo="pranzo", pasto_partenza="pranzo",
            flag_precun=True, flag_cun_fest=True,
        )
        risultato = calcolo.calcola_prezzo_partecipante(persona, self.db)
        self.assertEqual(
            (risultato["notti"], risultato["colazioni"], risultato["pranzi"], risultato["cene"]),
            (2, 2, 3, 2),
        )
        self.assertEqual(risultato["notti_per_categoria"], {"precun": 2})
        # 2 notti (60), pasti dei primi due giorni (48), pasti dell'ultimo (21).
        self.assertEqual(risultato["prezzo_netto"], 129)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(float(self.db.get(Partecipante, persona.id).prezzo_netto), 129)

    def test_smontaggio_separato_dalle_stanze_non_altera_tariffa(self):
        for modello in (EdificioStanze, PianoStanze, Stanza, IndisponibilitaStanze,
                        AssegnazioneStanza, SistemazionePartecipante, PreferenzaStanzaNucleo):
            modello.__table__.create(self.engine)
        persona = self.partecipante(
            data_arrivo=date(2030, 8, 3), data_partenza=date(2030, 8, 5),
            flag_cun_fest=True, flag_bosco_domenica=True,
        )
        stanza = Stanza(
            piano=PianoStanze(edificio=EdificioStanze(edizione=self.edizione, nome="Alfa"), nome="1"),
            nome="101", capienza=1,
        )
        self.db.add(stanza)
        self.db.commit()
        prima = calcolo.calcola_prezzo_partecipante(persona, self.db)
        quadro = quadro_sistemazioni(self.db, self.edizione.id, None)
        proposta = suggerimenti_nucleo(quadro, self.famiglia.id)["alternative"][0]
        self.assertEqual(proposta["intervalli"][0]["partenza"], "2030-08-05")
        applica_assegnazioni(
            self.db, self.edizione.id, "operatore-fittizio",
            RichiestaAssegnazioniStanze(token="fittizio", intervalli=proposta["intervalli"]),
        )
        notti = [r.notte for r in self.db.query(AssegnazioneStanza).order_by(AssegnazioneStanza.notte)]
        self.assertEqual(notti, [date(2030, 8, 3), date(2030, 8, 4)])
        dopo = calcolo.calcola_prezzo_partecipante(persona, self.db)
        self.assertEqual((prima["notti"], prima["prezzo_netto"]), (dopo["notti"], dopo["prezzo_netto"]))

    def test_fascia_specifica_e_tariffa_base(self):
        self.db.add(Tariffa(edizione=self.edizione, tipo_evento="pranzo_cun",
                            fascia="Nord", prezzo_pranzo=17, attivo=True))
        self.db.flush()
        for fascia, atteso in (("Nord", 17), ("Altro", 25)):
            with self.subTest(fascia=fascia):
                persona = self.partecipante(flag_solo_pranzo_cun=True, fascia_prezzo=fascia)
                self.assertEqual(calcolo.calcola_prezzo_partecipante(persona, self.db)["prezzo_netto"], atteso)

    def test_sconto_eta_al_limite_e_oltre(self):
        for anno, atteso in ((2000, 18.75), (1999, 25)):
            with self.subTest(anno=anno):
                persona = self.partecipante(flag_solo_pranzo_cun=True, data_nascita=date(anno, 1, 1))
                self.assertEqual(calcolo.calcola_prezzo_partecipante(persona, self.db)["prezzo_netto"], atteso)

    def test_tetto_precede_sconto(self):
        tariffa = self.db.query(Tariffa).filter_by(tipo_evento="pranzo_cun").one()
        tariffa.tetto_spesa_fascia = 20
        self.db.flush()
        persona = self.partecipante(flag_solo_pranzo_cun=True, data_nascita=date(2000, 1, 1))
        risultato = calcolo.calcola_prezzo_partecipante(persona, self.db)
        self.assertEqual((risultato["prezzo_lordo"], risultato["sconto_eta"], risultato["prezzo_netto"]),
                         (20, 5, 15))

    def test_tariffa_mancante_segnalata_senza_prezzo(self):
        persona = self.partecipante(
            flag_campo_famiglie=True, data_arrivo=date(2030, 8, 1),
            data_partenza=date(2030, 8, 1), pasto_arrivo="pranzo", pasto_partenza="pranzo",
        )
        with self.assertRaisesRegex(calcolo.CalcoloPrezzoError, "Nessuna tariffa attiva"):
            calcolo.calcola_prezzo_partecipante(persona, self.db)
        self.assertIsNone(persona.prezzo_netto)

    def test_report_include_da_calcolare_esclude_annullati_e_mostra_giorni_vuoti(self):
        self.partecipante(
            stato_iscrizione="Da_calcolare", flag_precun=True,
            data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 1),
            pasto_arrivo="pranzo", pasto_partenza="cena",
        )
        self.partecipante(
            stato_iscrizione="Attiva", flag_precun=True, flag_cun_fest=True,
            data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 3),
            pasto_arrivo="cena", pasto_partenza="colazione",
        )
        self.partecipante(
            stato_iscrizione="Annullata", flag_cun_fest=True,
            data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 1),
            pasto_arrivo="colazione", pasto_partenza="cena",
        )
        self.partecipante(stato_iscrizione="Da_calcolare", flag_cun_fest=True)
        self.db.commit()
        self.assertEqual(calcolo.genera_report_pasti(self.db), [
            {"data": date(2030, 8, 1), "colazioni": 0, "pranzi": 1, "cene": 2},
            {"data": date(2030, 8, 2), "colazioni": 1, "pranzi": 1, "cene": 1},
            {"data": date(2030, 8, 3), "colazioni": 1, "pranzi": 0, "cene": 0},
            {"data": date(2030, 8, 4), "colazioni": 0, "pranzi": 0, "cene": 0},
            {"data": date(2030, 8, 5), "colazioni": 0, "pranzi": 0, "cene": 0},
        ])
        self.assertEqual(calcolo.genera_report_pasti(self.db, "cun_fest"), [
            {"data": date(2030, 8, 1), "colazioni": 0, "pranzi": 0, "cene": 1},
            {"data": date(2030, 8, 2), "colazioni": 1, "pranzi": 1, "cene": 1},
            {"data": date(2030, 8, 3), "colazioni": 1, "pranzi": 0, "cene": 0},
            {"data": date(2030, 8, 4), "colazioni": 0, "pranzi": 0, "cene": 0},
            {"data": date(2030, 8, 5), "colazioni": 0, "pranzi": 0, "cene": 0},
        ])

    def test_pagamento_iniziale_distingue_prezzo_ignoto_zero_e_positivo(self):
        for prezzo, dovuto, stato in (
            (None, 0, "Non_pagato"),
            (0, 0, "Pagato"),
            (62.5, 62.5, "Non_pagato"),
        ):
            with self.subTest(prezzo=prezzo):
                persona = self.partecipante(prezzo_netto=prezzo)
                pagamento = pagamenti.sincronizza_pagamento(persona, self.db)
                pagamento_id = pagamento.id
                self.db.commit()
                self.db.expire_all()
                salvato = self.db.get(Pagamento, pagamento_id)
                self.assertEqual(float(salvato.importo_dovuto), dovuto)
                self.assertEqual(float(salvato.importo_pagato), 0)
                self.assertEqual(salvato.stato, stato)

    def test_operatore_registra_pagamento_e_accessi_non_validi_non_lo_modificano(self):
        persona = self.partecipante(prezzo_netto=62.5)
        pagamento = pagamenti.sincronizza_pagamento(persona, self.db)
        pagamento_id = pagamento.id
        self.db.commit()
        anonimo = Request({"type": "http", "headers": []})
        token = auth.create_session_token("operatore-fittizio")
        operatore = Request({
            "type": "http", "headers": [(b"cookie", f"session={token}".encode("ascii"))],
        })
        parametri = {
            "metodo": "bonifico", "data_pagamento": date(2030, 8, 1),
            "note": "Prova", "db": self.db,
        }
        negata = main.segna_pagamento_pagato(pagamento_id, request=anonimo, **parametri)
        self.assertEqual(negata.status_code, 303)
        self.assertEqual(negata.headers["location"], "/login")
        self.db.expire_all()
        self.assertEqual(self.db.get(Pagamento, pagamento_id).stato, "Non_pagato")
        with self.assertRaises(HTTPException) as errore:
            main.segna_pagamento_pagato(999999, request=operatore, **parametri)
        self.assertEqual(errore.exception.status_code, 404)
        risposta = main.segna_pagamento_pagato(pagamento_id, request=operatore, **parametri)
        self.assertEqual(risposta.status_code, 303)
        self.assertEqual(risposta.headers["location"], "/pagamenti?ok=1")
        self.db.expire_all()
        salvato = self.db.get(Pagamento, pagamento_id)
        self.assertEqual((float(salvato.importo_dovuto), float(salvato.importo_pagato)), (62.5, 62.5))
        self.assertEqual((salvato.stato, salvato.metodo, salvato.data_pagamento),
                         ("Pagato", "bonifico", date(2030, 8, 1)))
        self.assertEqual(self.db.query(LogEvento).filter_by(azione="pagamento_registrato").count(), 1)
        pagamenti.sincronizza_pagamento(salvato.partecipante, self.db)
        self.db.commit()
        self.db.expire_all()
        self.assertEqual(float(self.db.get(Pagamento, pagamento_id).importo_pagato), 62.5)

    def payload_iscrizione(self, evento="cun_fest"):
        return IscrizioneFamigliaRequest(
            referente={"nome": "Nuova", "cognome": "Prova", "email": "nuova@example.org"},
            partecipanti=[{
                "nome": "Nuova", "cognome": "Prova", "genere": "F",
                "data_arrivo": date(2030, 8, 3), "data_partenza": date(2030, 8, 3),
                "pasto_arrivo": "pranzo", "pasto_partenza": "pranzo",
                f"flag_{evento}": True,
            }],
        )

    def test_errore_prima_del_commit_non_lascia_iscrizione_parziale(self):
        with (
            patch.object(main, "registra_operazione", side_effect=RuntimeError("errore simulato")),
            patch.object(main, "invia_conferma_nucleo") as invia,
            self.assertRaises(HTTPException) as errore,
        ):
            main.iscriviti(self.payload_iscrizione(), self.db)
        self.assertEqual(errore.exception.status_code, 400)
        self.assertIn("errore simulato", errore.exception.detail)
        self.assertEqual(self.db.query(Famiglia).filter_by(email="nuova@example.org").count(), 0)
        self.assertEqual(self.db.query(Partecipante).count(), 0)
        self.assertEqual(self.db.query(Pagamento).count(), 0)
        invia.assert_not_called()

    def test_tariffa_mancante_conserva_iscrizione_e_registra_avviso(self):
        self.db.add(PeriodoEvento(
            edizione=self.edizione, tipo_evento="campo_famiglie",
            data_inizio=date(2030, 8, 3), data_fine=date(2030, 8, 4),
        ))
        self.db.commit()
        with (
            patch.object(main, "invia_conferma_nucleo") as invia,
            self.assertLogs("app.main", level="INFO") as log,
        ):
            risposta = main.iscriviti(self.payload_iscrizione("campo_famiglie"), self.db)
        self.assertTrue(any("Prezzo non calcolabile" in riga for riga in log.output))
        salvato = self.db.get(Partecipante, risposta["partecipanti_ids"][0])
        self.assertIsNone(salvato.prezzo_netto)
        self.assertEqual(salvato.stato_iscrizione, "Da_calcolare")
        self.assertFalse(invia.call_args.kwargs["contesti"][0]["hasPrezzo"])
        self.assertEqual(self.db.query(Pagamento).filter_by(partecipante_id=salvato.id).one().stato, "Non_pagato")

    def test_email_simulata_fallita_conserva_iscrizione_e_mostra_avviso(self):
        with (
            patch.object(main, "invia_conferma_nucleo",
                         side_effect=main.EmailServiceError("errore simulato")) as invia,
            self.assertLogs("app.main", level="ERROR") as log,
        ):
            risposta = main.iscriviti(self.payload_iscrizione(), self.db)
        invia.assert_called_once()
        self.assertIn("esito dell'email", risposta["avviso_email"])
        self.assertTrue(any("Conferma iscrizione con esito incerto" in riga for riga in log.output))
        self.db.expire_all()
        salvato = self.db.get(Partecipante, risposta["partecipanti_ids"][0])
        self.assertEqual(float(salvato.prezzo_netto), 15)
        self.assertEqual(self.db.query(Pagamento).filter_by(partecipante_id=salvato.id).one().stato, "Non_pagato")
        operazione = self.db.query(OperazioneEdizione).filter_by(oggetto_id=risposta["famiglia_id"]).one()
        self.assertEqual(operazione.stato, "incerta")


class RecuperoLocaleTests(unittest.TestCase):
    def test_pagamento_interrotto_non_lascia_modifiche_parziali_dopo_riapertura(self):
        with tempfile.TemporaryDirectory(prefix="cun-test-recupero-") as directory:
            url = URL.create("sqlite", database=str(Path(directory) / "dati-fittizi.sqlite"))
            engine = create_engine(url)
            try:
                for modello in (Edizione, Famiglia, Partecipante, Pagamento, LogEvento):
                    modello.__table__.create(engine)
                with Session(engine) as db:
                    edizione = Edizione(anno=2030, stato="attiva")
                    famiglia = Famiglia(
                        edizione=edizione, referente_nome="Persona",
                        referente_cognome="Prova", email="persona@example.org",
                    )
                    persona = Partecipante(famiglia=famiglia, nome="Persona", cognome="Prova")
                    pagamento = Pagamento(
                        partecipante=persona, importo_dovuto=50, importo_pagato=0, stato="Non_pagato",
                    )
                    db.add(pagamento)
                    db.commit()
                    pagamento_id = pagamento.id
                token = auth.create_session_token("operatore-fittizio")
                richiesta = Request({
                    "type": "http", "headers": [(b"cookie", f"session={token}".encode("ascii"))],
                })
                with Session(engine) as db:
                    def commit_interrotto():
                        db.flush()
                        raise RuntimeError("interruzione simulata")

                    with patch.object(db, "commit", side_effect=commit_interrotto):
                        with self.assertRaisesRegex(RuntimeError, "interruzione simulata"):
                            main.segna_pagamento_pagato(
                                pagamento_id, richiesta, metodo="bonifico",
                                data_pagamento=date(2030, 8, 1), note="", db=db,
                            )
            finally:
                engine.dispose()
            riaperto = create_engine(url)
            try:
                with Session(riaperto) as db:
                    salvato = db.get(Pagamento, pagamento_id)
                    self.assertEqual((float(salvato.importo_dovuto), float(salvato.importo_pagato)), (50, 0))
                    self.assertEqual(salvato.stato, "Non_pagato")
                    self.assertEqual(db.query(LogEvento).filter_by(azione="pagamento_registrato").count(), 0)
                    self.assertEqual(db.query(Famiglia).filter_by(email="persona@example.org").count(), 1)
            finally:
                riaperto.dispose()
