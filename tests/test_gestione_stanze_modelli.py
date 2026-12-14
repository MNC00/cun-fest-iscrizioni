import unittest
from datetime import date

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import main
from app.models import (
    AssegnazioneStanza,
    EdificioStanze,
    Edizione,
    Famiglia,
    IndisponibilitaStanze,
    Partecipante,
    PianoStanze,
    PreferenzaStanzaNucleo,
    SistemazionePartecipante,
    Stanza,
)


class GestioneStanzeModelliTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (
            Edizione, Famiglia, Partecipante, PreferenzaStanzaNucleo,
            EdificioStanze, PianoStanze, Stanza, IndisponibilitaStanze,
            AssegnazioneStanza, SistemazionePartecipante,
        ):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        edizione = Edizione(anno=2026, stato="attiva")
        famiglia = Famiglia(
            edizione=edizione,
            referente_nome="Nome",
            referente_cognome="Esempio",
            email="esempio@example.org",
        )
        self.partecipante = Partecipante(famiglia=famiglia, nome="Persona", cognome="Esempio")
        self.edificio = EdificioStanze(edizione=edizione, nome="Edificio A")
        self.piano = PianoStanze(edificio=self.edificio, nome="Piano 1")
        self.stanza = Stanza(piano=self.piano, nome="101", capienza=2)
        self.db.add_all([self.partecipante, self.stanza])
        self.db.commit()

    def test_capienza_positiva_e_identificazioni_per_edizione(self):
        self.db.add(Stanza(piano=self.piano, nome="102", capienza=0))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.db.add(EdificioStanze(edizione=self.edificio.edizione, nome="Edificio A"))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        altra_edizione = Edizione(anno=2027, stato="bozza")
        self.db.add(EdificioStanze(edizione=altra_edizione, nome="Edificio A"))
        self.db.commit()

    def test_stanza_non_duplicata_nello_stesso_piano(self):
        self.db.add(Stanza(piano=self.piano, nome="101", capienza=1))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_una_sola_stanza_per_persona_e_notte(self):
        seconda = Stanza(piano=self.piano, nome="102", capienza=1)
        notte = date(2026, 8, 1)
        self.db.add_all([
            AssegnazioneStanza(partecipante=self.partecipante, stanza=self.stanza, notte=notte),
            AssegnazioneStanza(partecipante=self.partecipante, stanza=seconda, notte=notte),
        ])
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.db.add_all([
            AssegnazioneStanza(partecipante=self.partecipante, stanza=self.stanza, notte=notte),
            AssegnazioneStanza(partecipante=self.partecipante, stanza=self.stanza, notte=date(2026, 8, 2)),
        ])
        self.db.commit()

    def test_indisponibilita_deve_identificare_un_solo_livello(self):
        notte = date(2026, 8, 1)
        self.db.add(IndisponibilitaStanze(edificio=self.edificio, piano=self.piano, notte=notte))
        with self.assertRaises(IntegrityError):
            self.db.commit()
        self.db.rollback()
        self.db.add(IndisponibilitaStanze(stanza=self.stanza, notte=notte))
        self.db.commit()
        self.db.add(IndisponibilitaStanze(stanza=self.stanza, notte=notte))
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_genere_pregresso_nullo_e_valori_ammessi(self):
        self.assertIsNone(self.partecipante.genere)
        self.partecipante.genere = "non_indicato"
        self.db.commit()
        self.partecipante.genere = "sconosciuto"
        with self.assertRaises(IntegrityError):
            self.db.commit()

    def test_notti_ordinarie_e_date_non_determinabili(self):
        self.assertEqual(main._notti_ordinarie(date(2026, 8, 1), date(2026, 8, 3)), [
            date(2026, 8, 1), date(2026, 8, 2),
        ])
        self.assertEqual(main._notti_ordinarie(date(2026, 8, 1), date(2026, 8, 1)), [])
        for arrivo, partenza in ((None, date(2026, 8, 1)), (date(2026, 8, 2), date(2026, 8, 1))):
            with self.subTest(arrivo=arrivo, partenza=partenza), self.assertRaises(ValueError):
                main._notti_ordinarie(arrivo, partenza)

    def test_posti_liberi_per_notte_e_indisponibilita(self):
        prima, seconda = date(2026, 8, 1), date(2026, 8, 2)
        self.db.add(AssegnazioneStanza(partecipante=self.partecipante, stanza=self.stanza, notte=prima))
        self.db.commit()
        self.assertEqual(main._posti_liberi_stanza(self.db, self.stanza, prima), 1)
        self.assertEqual(main._posti_liberi_stanza(self.db, self.stanza, seconda), 2)
        self.db.add(IndisponibilitaStanze(piano=self.piano, notte=seconda))
        self.db.commit()
        self.assertEqual(main._posti_liberi_stanza(self.db, self.stanza, seconda), 0)
        self.assertEqual(main._posti_liberi_stanza(self.db, self.stanza, prima), 1)


if __name__ == "__main__":
    unittest.main()
