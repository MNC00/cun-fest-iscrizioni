import unittest
from datetime import date

from fastapi import HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.models import EdificioStanze, Edizione, IndisponibilitaStanze, Operatore, PeriodoEvento, PianoStanze, Stanza


class ConfigurazioneStanzeTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        for modello in (Edizione, Operatore, EdificioStanze, PianoStanze, Stanza, PeriodoEvento, IndisponibilitaStanze):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.attiva = Edizione(anno=2030, stato="attiva")
        self.chiusa = Edizione(anno=2029, stato="chiusa")
        self.admin = Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True)
        self.operatore = Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False)
        self.edificio = EdificioStanze(edizione=self.attiva, nome="Alfa")
        self.piano = PianoStanze(edificio=self.edificio, nome="Primo")
        self.stanza = Stanza(piano=self.piano, nome="101", capienza=2)
        self.edificio_chiuso = EdificioStanze(edizione=self.chiusa, nome="Storico")
        self.db.add_all([
            self.admin, self.operatore, self.stanza, self.edificio_chiuso,
            PeriodoEvento(edizione=self.attiva, tipo_evento="cun_fest",
                          data_inizio=date(2030, 8, 1), data_fine=date(2030, 8, 5)),
        ])
        self.db.commit()

    def richiesta(self, username="admin-fittizio"):
        headers = []
        if username:
            token = create_session_token(username, is_admin=True)
            headers.append((b"cookie", f"{SESSION_COOKIE_NAME}={token}".encode()))
        return Request({
            "type": "http", "method": "POST", "path": "/stanze/configurazione",
            "headers": headers, "query_string": b"", "app": main.app,
        })

    def salva(self, **override):
        parametri = {
            "request": self.richiesta(), "tipo": "edificio", "azione": "crea",
            "nome": "Beta", "token": crea_token_edizioni("admin-fittizio"),
            "oggetto_id": None, "padre_id": None, "capienza": None,
            "indisponibile": None, "zona_giovani": None, "db": self.db,
        }
        parametri.update(override)
        return main.salva_configurazione_stanze(**parametri)

    def indisponibilita(self, **override):
        parametri = {
            "request": self.richiesta(), "tipo": "stanza", "oggetto_id": self.stanza.id,
            "inizio": date(2030, 8, 2), "fine": date(2030, 8, 3),
            "azione": "indisponibile", "token": crea_token_edizioni("admin-fittizio"),
            "db": self.db,
        }
        parametri.update(override)
        return main.salva_indisponibilita_stanze(**parametri)

    def test_creazione_e_modifica_strutture(self):
        self.assertEqual(self.salva().status_code, 303)
        self.salva(tipo="piano", nome="Secondo", padre_id=self.edificio.id, zona_giovani="on")
        piano = self.db.query(PianoStanze).filter_by(nome="Secondo").one()
        self.assertTrue(piano.zona_giovani)
        self.salva(tipo="stanza", nome="201", padre_id=piano.id, capienza=3)
        stanza = self.db.query(Stanza).filter_by(nome="201").one()
        self.salva(
            tipo="stanza", azione="aggiorna", oggetto_id=stanza.id,
            nome="201 bis", capienza=4, indisponibile="on",
        )
        self.assertEqual((stanza.nome, stanza.capienza, stanza.indisponibile), ("201 bis", 4, True))

    def test_identificazioni_e_capienza(self):
        with self.assertRaises(HTTPException) as errore:
            self.salva(tipo="stanza", nome="102", padre_id=self.piano.id, capienza=0)
        self.assertEqual(errore.exception.status_code, 422)
        with self.assertRaises(HTTPException) as errore:
            self.salva(nome="Alfa")
        self.assertEqual(errore.exception.status_code, 409)
        self.assertEqual(self.db.query(Stanza).count(), 1)

    def test_isolamento_edizioni_e_chiusura(self):
        for parametri in (
            {"tipo": "piano", "padre_id": self.edificio_chiuso.id},
            {"azione": "aggiorna", "oggetto_id": self.edificio_chiuso.id},
        ):
            with self.subTest(parametri=parametri), self.assertRaises(HTTPException) as errore:
                self.salva(**parametri)
            self.assertEqual(errore.exception.status_code, 404)
        self.assertEqual(self.edificio_chiuso.nome, "Storico")
        self.attiva.stato = "chiusa"
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.salva()
        self.assertEqual(errore.exception.status_code, 409)

    def test_permessi_e_token_verificati_anche_per_richieste_dirette(self):
        self.assertEqual(self.salva(request=self.richiesta(None)).status_code, 303)
        with self.assertRaises(HTTPException) as errore:
            self.salva(request=self.richiesta("operatore-fittizio"))
        self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException) as errore:
            self.salva(token="non-valido")
        self.assertEqual(errore.exception.status_code, 403)
        self.admin.is_admin = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.salva()
        self.assertEqual(errore.exception.status_code, 403)
        self.admin.is_admin = True
        self.admin.attivo = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.salva()
        self.assertEqual(errore.exception.status_code, 403)
        self.assertEqual(self.db.query(EdificioStanze).count(), 2)

    def test_intervalli_e_precedenza_delle_indisponibilita(self):
        self.indisponibilita()
        self.indisponibilita()
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 2)
        self.indisponibilita(tipo="piano", oggetto_id=self.piano.id, fine=date(2030, 8, 2))
        self.indisponibilita(tipo="edificio", oggetto_id=self.edificio.id, fine=date(2030, 8, 2))
        notte = date(2030, 8, 2)
        righe = self.db.query(IndisponibilitaStanze).filter_by(notte=notte).all()
        self.assertFalse(main._stanza_disponibile(self.stanza, righe))
        self.indisponibilita(azione="rimuovi", fine=notte)
        righe = self.db.query(IndisponibilitaStanze).filter_by(notte=notte).all()
        self.assertFalse(main._stanza_disponibile(self.stanza, righe))
        self.indisponibilita(tipo="piano", oggetto_id=self.piano.id, azione="rimuovi", fine=notte)
        righe = self.db.query(IndisponibilitaStanze).filter_by(notte=notte).all()
        self.assertFalse(main._stanza_disponibile(self.stanza, righe))
        self.indisponibilita(tipo="edificio", oggetto_id=self.edificio.id, azione="rimuovi", fine=notte)
        self.assertTrue(main._stanza_disponibile(self.stanza, []))
        self.assertFalse(main._stanza_disponibile(
            self.stanza, self.db.query(IndisponibilitaStanze).filter_by(notte=date(2030, 8, 3)).all()
        ))
        self.piano.indisponibile = True
        self.assertFalse(main._stanza_disponibile(self.stanza, []))

    def test_intervalli_rifiutano_date_ruoli_e_strutture_non_valide(self):
        for parametri, status in (
            ({"inizio": date(2030, 8, 4), "fine": date(2030, 8, 3)}, 422),
            ({"inizio": date(2030, 7, 31)}, 422),
            ({"tipo": "edificio", "oggetto_id": self.edificio_chiuso.id}, 404),
            ({"token": "non-valido"}, 403),
            ({"request": self.richiesta("operatore-fittizio")}, 403),
        ):
            with self.subTest(parametri=parametri), self.assertRaises(HTTPException) as errore:
                self.indisponibilita(**parametri)
            self.assertEqual(errore.exception.status_code, status)
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 0)


if __name__ == "__main__":
    unittest.main()
