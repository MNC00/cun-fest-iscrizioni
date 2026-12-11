import unittest
from datetime import date
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import calcolo, main
from app.models import Edizione, Famiglia, Partecipante, PeriodoEvento


class ReportEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, Partecipante, PeriodoEvento):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)

        self.attiva = Edizione(anno=2027, stato="attiva")
        chiusa = Edizione(anno=2026, stato="chiusa")
        bozza = Edizione(anno=2028, stato="bozza")
        self.periodo_bozza = PeriodoEvento(
            edizione=bozza, tipo_evento="cun_fest",
            data_inizio=date(2028, 8, 1), data_fine=date(2028, 8, 3),
        )
        self.db.add_all([
            PeriodoEvento(
                edizione=self.attiva, tipo_evento="cun_fest",
                data_inizio=date(2027, 8, 1), data_fine=date(2027, 8, 3),
            ),
            PeriodoEvento(
                edizione=chiusa, tipo_evento="cun_fest",
                data_inizio=date(2026, 8, 1), data_fine=date(2026, 8, 3),
            ),
            self.periodo_bozza,
        ])
        for edizione, giorno in (
            (self.attiva, date(2027, 8, 1)),
            (chiusa, date(2027, 8, 1)),
            (chiusa, date(2026, 8, 1)),
        ):
            famiglia = Famiglia(
                edizione=edizione, referente_nome="Nome", referente_cognome="Esempio",
                email="esempio@example.org",
            )
            self.db.add(Partecipante(
                famiglia=famiglia, nome="Nome", cognome="Esempio",
                data_arrivo=giorno, data_partenza=giorno,
                pasto_arrivo="pranzo", pasto_partenza="cena",
                flag_cun_fest=True, flag_bosco_domenica=True,
                flag_cena_ristorante_domenica=True,
            ))
        self.db.commit()

    def test_report_e_conteggio_bosco_escludono_storico_e_bozza(self):
        atteso = [
            {"data": date(2027, 8, 1), "colazioni": 0, "pranzi": 1, "cene": 1},
            {"data": date(2027, 8, 2), "colazioni": 0, "pranzi": 0, "cene": 0},
            {"data": date(2027, 8, 3), "colazioni": 0, "pranzi": 0, "cene": 0},
        ]
        self.assertEqual(calcolo.genera_report_pasti(self.db), atteso)
        self.assertEqual(calcolo.genera_report_pasti(self.db, "cun_fest"), atteso)
        self.assertEqual(
            calcolo.conta_bosco_domenica(self.db, "cun_fest"),
            {"totale": 1, "ristorante": 1, "autonoma": 0, "non_specificato": 0},
        )
        self.periodo_bozza.data_inizio = date(2025, 1, 1)
        self.db.commit()
        self.assertEqual(calcolo.genera_report_pasti(self.db), atteso)

    def test_csv_contiene_solo_righe_e_conteggi_attivi(self):
        with (
            patch.object(main, "get_current_operatore_username", return_value="operatore-fittizio"),
            patch.object(main, "StreamingResponse", side_effect=lambda righe, **kwargs: list(righe)),
        ):
            righe = main.report_pasti_csv(request=object(), evento="cun_fest", db=self.db)
        self.assertEqual(righe, [
            "data,colazioni,pranzi,cene\n",
            "2027-08-01,0,1,1\n",
            "2027-08-02,0,0,0\n",
            "2027-08-03,0,0,0\n",
        ])

    def test_senza_edizione_attiva_non_mostra_dati_storici(self):
        self.attiva.stato = "chiusa"
        self.db.commit()
        self.assertEqual(calcolo.genera_report_pasti(self.db), [])
        self.assertEqual(calcolo.conta_bosco_domenica(self.db)["totale"], 0)


if __name__ == "__main__":
    unittest.main()
