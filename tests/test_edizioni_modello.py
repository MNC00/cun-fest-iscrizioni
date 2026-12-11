import unittest
from datetime import date

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import calcolo, main
from app.models import Edizione, Famiglia, OperazioneEdizione, PeriodoEvento, Tariffa


class EdizioniModelloTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, OperazioneEdizione, PeriodoEvento, Tariffa):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)

    def test_solo_una_edizione_attiva(self):
        self.db.add_all([Edizione(anno=2026, stato="attiva"), Edizione(anno=2027, stato="bozza")])
        self.db.commit()
        self.db.add(Edizione(anno=2028, stato="attiva"))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_periodi_separati_e_unici_per_edizione(self):
        attiva = Edizione(anno=2026, stato="attiva")
        bozza = Edizione(anno=2027, stato="bozza")
        self.db.add_all([
            PeriodoEvento(edizione=attiva, tipo_evento="cun_fest"),
            PeriodoEvento(edizione=bozza, tipo_evento="cun_fest"),
        ])
        self.db.commit()
        self.db.add(PeriodoEvento(edizione=attiva, tipo_evento="cun_fest"))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_nucleo_senza_edizione_valida_rifiutato(self):
        self.db.add(Famiglia(
            edizione_id=999,
            referente_nome="Anna",
            referente_cognome="Esempio",
            email="anna@example.org",
        ))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_operazione_persistente_con_edizione_e_stato_validi(self):
        edizione = Edizione(anno=2026, stato="attiva")
        operazione = OperazioneEdizione(
            edizione=edizione, tipo="invio_fittizio", riferimento_tecnico="riferimento-fittizio"
        )
        self.db.add(operazione)
        self.db.commit()
        operazione_id = operazione.id
        self.db.close()
        with Session(self.engine) as altra_sessione:
            salvata = altra_sessione.get(OperazioneEdizione, operazione_id)
            self.assertEqual(salvata.stato, "in_corso")
            salvata.stato = "sconosciuto"
            with self.assertRaises(IntegrityError):
                altra_sessione.commit()

    def test_operazione_senza_edizione_valida_rifiutata(self):
        self.db.add(OperazioneEdizione(
            edizione_id=999, tipo="invio_fittizio", riferimento_tecnico="riferimento-fittizio"
        ))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_date_e_tariffe_della_bozza_non_cambiano_quelle_attive(self):
        attiva = Edizione(anno=2026, stato="attiva")
        bozza = Edizione(anno=2027, stato="bozza")
        self.db.add_all([
            PeriodoEvento(
                edizione=attiva, tipo_evento="cun_fest",
                data_inizio=date(2026, 8, 1), data_fine=date(2026, 8, 3),
            ),
            PeriodoEvento(
                edizione=bozza, tipo_evento="cun_fest",
                data_inizio=date(2027, 9, 1), data_fine=date(2027, 9, 3),
            ),
            Tariffa(edizione=attiva, tipo_evento="cun_fest", prezzo_notte=10, attivo=True),
            Tariffa(edizione=bozza, tipo_evento="cun_fest", prezzo_notte=50, attivo=True),
        ])
        self.db.commit()

        self.assertEqual(
            calcolo.ottieni_periodo_evento(self.db, ["cun_fest"]),
            (date(2026, 8, 1), date(2026, 8, 3)),
        )
        self.assertEqual(calcolo._mappa_periodi(self.db)["cun_fest"][0], date(2026, 8, 1))
        self.assertEqual(main._periodi_evento_dict(self.db)["cun_fest"]["min"], "2026-08-01")
        self.assertEqual(calcolo._trova_tariffa(self.db, "cun_fest", "Nord").prezzo_notte, 10)


if __name__ == "__main__":
    unittest.main()
