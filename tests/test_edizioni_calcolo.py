import unittest
from datetime import date
from unittest.mock import patch

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import calcolo
from app.models import Edizione, Famiglia, Partecipante, PeriodoEvento, Tariffa


class CalcoloEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, Partecipante, PeriodoEvento, Tariffa):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.attiva = Edizione(anno=2026, stato="attiva")
        self.bozza = Edizione(anno=2027, stato="bozza")
        self.famiglia = Famiglia(
            edizione=self.attiva, referente_nome="Anna", referente_cognome="Esempio", email="a@example.org"
        )
        self.partecipante = Partecipante(
            famiglia=self.famiglia, nome="Anna", cognome="Esempio",
            data_nascita=date(1996, 1, 1), fascia_prezzo="Altro",
            flag_solo_pranzo_cun=True, prezzo_netto=42,
        )
        self.db.add_all([
            self.partecipante,
            PeriodoEvento(edizione=self.attiva, tipo_evento="pranzo_cun", data_inizio=date(2026, 8, 1)),
            PeriodoEvento(edizione=self.bozza, tipo_evento="pranzo_cun", data_inizio=date(2027, 8, 1)),
            Tariffa(
                edizione=self.attiva, tipo_evento="pranzo_cun",
                prezzo_pranzo=100, sconto_giovani_percentuale=20, attivo=True,
            ),
            Tariffa(
                edizione=self.bozza, tipo_evento="pranzo_cun",
                prezzo_pranzo=200, sconto_giovani_percentuale=20, attivo=True,
            ),
        ])
        self.db.commit()

    def calcola(self, partecipante):
        with patch.object(calcolo, "_salva_e_logga", side_effect=lambda _p, _db, dettagli: dettagli):
            return calcolo.calcola_prezzo_partecipante(partecipante, self.db)

    def test_anno_e_tariffe_della_bozza_non_alterano_il_calcolo_attivo(self):
        prima = self.calcola(self.partecipante)
        self.bozza.anno = 2030
        self.db.commit()
        dopo = self.calcola(self.partecipante)
        for risultato in (prima, dopo):
            self.assertEqual(risultato["eta"], 30)
            self.assertEqual(risultato["prezzo_lordo"], 100)
            self.assertEqual(risultato["prezzo_netto"], 80)

    def test_nuova_edizione_usa_il_suo_anno_e_non_ricalcola_lo_storico(self):
        self.attiva.stato = "chiusa"
        self.db.flush()
        self.bozza.stato = "attiva"
        famiglia_nuova = Famiglia(
            edizione=self.bozza, referente_nome="Luca", referente_cognome="Esempio", email="b@example.org"
        )
        nuovo = Partecipante(
            famiglia=famiglia_nuova, nome="Luca", cognome="Esempio",
            data_nascita=date(1996, 1, 1), fascia_prezzo="Altro", flag_solo_pranzo_cun=True,
        )
        self.db.add(nuovo)
        self.db.commit()
        with self.assertRaises(calcolo.CalcoloPrezzoError):
            self.calcola(self.partecipante)
        self.assertEqual(self.partecipante.prezzo_netto, 42)
        risultato = self.calcola(nuovo)
        self.assertEqual(risultato["eta"], 31)
        self.assertEqual(risultato["prezzo_netto"], 200)

    def test_sconto_usa_anno_edizione_anche_per_soggiorno(self):
        self.partecipante.flag_solo_pranzo_cun = False
        self.partecipante.flag_cun_fest = True
        self.partecipante.data_arrivo = date(2026, 8, 1)
        self.partecipante.data_partenza = date(2026, 8, 2)
        self.db.add_all([
            PeriodoEvento(
                edizione=self.attiva, tipo_evento="cun_fest",
                data_inizio=date(2026, 8, 1), data_fine=date(2026, 8, 2),
            ),
            Tariffa(
                edizione=self.attiva, tipo_evento="cun_fest",
                prezzo_notte=100, sconto_giovani_percentuale=20, attivo=True,
            ),
        ])
        self.db.commit()
        risultato = self.calcola(self.partecipante)
        self.assertEqual(risultato["eta"], 30)
        self.assertEqual(risultato["prezzo_netto"], 80)

    def test_il_calcolo_puo_essere_annullato_con_il_resto_della_transazione(self):
        dettagli = {"notti": 1, "prezzo_lordo": 100, "sconto_eta": 0, "prezzo_netto": 100}
        aggiungi = self.db.add
        log_fittizio = object()
        with (
            patch.object(calcolo, "LogEvento", return_value=log_fittizio),
            patch.object(self.db, "add", side_effect=lambda oggetto: (
                None if oggetto is log_fittizio else aggiungi(oggetto)
            )),
        ):
            calcolo._salva_e_logga(self.partecipante, self.db, dettagli)
            self.db.rollback()
        self.assertEqual(self.partecipante.prezzo_netto, 42)


if __name__ == "__main__":
    unittest.main()
