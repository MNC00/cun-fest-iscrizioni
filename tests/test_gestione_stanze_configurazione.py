import unittest
from datetime import date
from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi import HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.models import (
    AssegnazioneStanza, EdificioStanze, Edizione, Famiglia, IndisponibilitaStanze,
    Operatore, Partecipante, PeriodoEvento, PianoStanze, Stanza,
)
from app.schemas import RichiestaIndisponibilitaMultiple, RichiestaStanzeMultiple


class ConfigurazioneStanzeTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        for modello in (Edizione, Operatore, EdificioStanze, PianoStanze, Stanza, PeriodoEvento,
                        IndisponibilitaStanze, Famiglia, Partecipante, AssegnazioneStanza):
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

    def test_configurazione_mostra_piani_in_ordine_fisico(self):
        for nome_edificio, nomi, attesi in (
            ("Villa", ("Paradiso", "Altro", "Purgatorio", "Piano Nobile"),
             ("Piano Nobile", "Purgatorio", "Paradiso", "Altro")),
            ("Serenissima", ("Primo piano", "Piano terra"), ("Piano terra", "Primo piano")),
            ("Altro", ("Zeta", "Alfa"), ("Alfa", "Zeta")),
        ):
            edificio = EdificioStanze(edizione=self.attiva, nome=nome_edificio)
            self.db.add_all([PianoStanze(edificio=edificio, nome=nome) for nome in nomi])
            self.db.commit()
            risposta = main.configurazione_stanze(self.richiesta(), None, self.db, edificio.id, None)
            html = risposta.body.decode()
            posizioni = [html.index(">" + nome + "</a>") for nome in attesi]
            self.assertEqual(posizioni, sorted(posizioni))

    def test_migrazione_edifici_precedenti_restano_operativi(self):
        migrazione = (Path(__file__).resolve().parents[1] / "sql" / "alter_stanze_verifica_edifici.sql").read_text(encoding="utf-8")
        with sqlite3.connect(":memory:") as connessione:
            connessione.execute("ATTACH DATABASE ':memory:' AS public")
            connessione.execute("CREATE TABLE public.edifici_stanze (id INTEGER PRIMARY KEY, nome TEXT NOT NULL)")
            connessione.execute("INSERT INTO public.edifici_stanze (nome) VALUES ('Edificio inventato')")
            connessione.commit()
            connessione.executescript(migrazione)
            self.assertEqual(connessione.execute(
                "SELECT nome, richiede_verifica FROM public.edifici_stanze"
            ).fetchone(), ("Edificio inventato", 0))
        self.assertFalse(self.edificio.richiede_verifica)

    def test_copia_anteprima_isolamento_e_verifica_indipendente(self):
        precedente = PianoStanze(edificio=self.edificio_chiuso, nome="Piano storico", zona_giovani=True, indisponibile=True)
        vecchia = Stanza(piano=precedente, nome="A", capienza=4, zona_giovani=True, indisponibile=True)
        famiglia = Famiglia(edizione=self.chiusa, referente_nome="Fittizio", referente_cognome="Prova", email="fittizio@example.org")
        persona = Partecipante(famiglia=famiglia, nome="Fittizio", cognome="Prova")
        self.edificio_chiuso.indisponibile = True
        self.db.add_all([vecchia, EdificioStanze(edizione=self.chiusa, nome="Alfa"),
                         IndisponibilitaStanze(stanza=vecchia, notte=date(2029, 8, 1)),
                         AssegnazioneStanza(stanza=vecchia, partecipante=persona, notte=date(2029, 8, 1))])
        self.db.commit()
        token = crea_token_edizioni("admin-fittizio")
        anteprima = main._anteprima_copia_edifici(self.db, self.attiva.id, self.chiusa.id)
        self.assertEqual([e.nome for e in anteprima["da_copiare"]], ["Storico"])
        self.assertEqual([e.nome for e in anteprima["esclusi"]], ["Alfa"])
        args = (self.richiesta(), self.chiusa.id, token, [self.edificio_chiuso.id], self.db)
        with self.assertRaises(HTTPException) as errore:
            main.copia_edifici_stanze(self.richiesta("operatore-fittizio"), *args[1:])
        self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException) as errore:
            main.copia_edifici_stanze(self.richiesta(), self.attiva.id, token, [self.edificio_chiuso.id], self.db)
        self.assertEqual(errore.exception.status_code, 404)
        with self.assertRaises(HTTPException) as errore:
            main.copia_edifici_stanze(self.richiesta(), self.chiusa.id, token, [999], self.db)
        self.assertEqual(errore.exception.status_code, 409)

        def errore_dopo_flush():
            self.db.flush()
            raise IntegrityError("inserimento simulato", {}, Exception("errore inventato"))

        with patch.object(self.db, "commit", side_effect=errore_dopo_flush):
            with self.assertRaises(HTTPException):
                main.copia_edifici_stanze(*args)
        self.assertEqual(self.db.query(EdificioStanze).filter_by(edizione_id=self.attiva.id).count(), 1)
        self.assertEqual(main.copia_edifici_stanze(*args).status_code, 303)
        nuovo = self.db.query(EdificioStanze).filter_by(edizione_id=self.attiva.id, nome="Storico").one()
        stanza = nuovo.piani[0].stanze[0]
        self.assertTrue(nuovo.richiede_verifica)
        self.assertEqual((nuovo.indisponibile, nuovo.piani[0].indisponibile, stanza.indisponibile), (False, False, False))
        self.assertEqual((nuovo.piani[0].zona_giovani, stanza.zona_giovani, stanza.capienza), (True, True, 4))
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 1)
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 1)
        self.assertEqual(self.db.query(AssegnazioneStanza).filter_by(stanza_id=stanza.id).count(), 0)
        self.assertEqual(self.edificio.nome, "Alfa")
        altro = EdificioStanze(edizione=self.attiva, nome="Altro", richiede_verifica=True)
        self.db.add(altro)
        self.db.commit()
        self.indisponibilita(tipo="edificio", oggetto_id=nuovo.id, fine=date(2030, 8, 2))
        with self.assertRaises(HTTPException) as errore:
            main.verifica_edificio_stanze(self.richiesta("operatore-fittizio"), nuovo.id, token, self.db)
        self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException) as errore:
            main.verifica_edificio_stanze(self.richiesta(), self.edificio_chiuso.id, token, self.db)
        self.assertEqual(errore.exception.status_code, 404)
        self.assertEqual(main.verifica_edificio_stanze(self.richiesta(), nuovo.id, token, self.db).status_code, 303)
        self.assertFalse(nuovo.richiede_verifica)
        self.assertTrue(altro.richiede_verifica)
        self.assertFalse(main._stanza_disponibile(stanza, self.db.query(IndisponibilitaStanze).filter_by(notte=date(2030, 8, 2)).all()))

    def test_configurazione_contestuale_e_isolamento(self):
        request = self.richiesta()
        request.scope["router"] = main.app.router
        risposta = main.configurazione_stanze(request, None, self.db, self.edificio.id, self.piano.id)
        self.assertIn("Stanza 101", risposta.body.decode())
        self.assertIn("Configurazione delle stanze", risposta.body.decode())
        with self.assertRaises(HTTPException) as errore:
            main.configurazione_stanze(request, None, self.db, self.edificio_chiuso.id, None)
        self.assertEqual(errore.exception.status_code, 404)
        with self.assertRaises(HTTPException) as errore:
            main.configurazione_stanze(self.richiesta("operatore-fittizio"), None, self.db)
        self.assertEqual(errore.exception.status_code, 403)

    def test_identificazioni_e_capienza(self):
        with self.assertRaises(HTTPException) as errore:
            self.salva(tipo="stanza", nome="102", padre_id=self.piano.id, capienza=0)
        self.assertEqual(errore.exception.status_code, 422)
        with self.assertRaises(HTTPException) as errore:
            self.salva(nome="Alfa")
        self.assertEqual(errore.exception.status_code, 409)
        self.assertEqual(self.db.query(Stanza).count(), 1)

    def test_creazione_multipla_atomica_e_permessi(self):
        token = crea_token_edizioni("admin-fittizio")
        def payload(stanze, piano_id=None):
            return RichiestaStanzeMultiple(piano_id=piano_id or self.piano.id, stanze=stanze, token=token)

        con_duplicato = payload([{"nome": "102", "capienza": 4}, {"nome": "101", "capienza": 2}])
        with self.assertRaises(HTTPException) as errore:
            main.crea_stanze_multiple(con_duplicato, self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 409)
        self.assertEqual(self.db.query(Stanza).count(), 1)
        with self.assertRaises(ValidationError):
            payload([{"nome": "102", "capienza": 4}, {"nome": " 102 ", "capienza": 2}])
        with self.assertRaises(ValidationError):
            payload([{"nome": "102", "capienza": 0}])
        with self.assertRaises(ValidationError):
            payload([{"nome": str(i), "capienza": 1} for i in range(501)])
        nuova = payload([{"nome": "102", "capienza": 4}, {"nome": "Sala speciale", "capienza": 6}])
        token_errato = nuova.model_copy(update={"token": "non-valido"})
        with self.assertRaises(HTTPException) as errore:
            main.crea_stanze_multiple(token_errato, self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException) as errore:
            main.crea_stanze_multiple(nuova, self.richiesta("operatore-fittizio"), self.db)
        self.assertEqual(errore.exception.status_code, 403)
        piano_storico = PianoStanze(edificio=self.edificio_chiuso, nome="Piano storico")
        self.db.add(piano_storico)
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            main.crea_stanze_multiple(payload([{"nome": "1", "capienza": 2}], piano_storico.id), self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 404)
        self.assertEqual(self.db.query(Stanza).count(), 1)
        risposta = main.crea_stanze_multiple(nuova, self.richiesta(), self.db)
        self.assertEqual(risposta["status"], "ok")
        self.assertEqual(
            {(s.nome, s.capienza) for s in self.db.query(Stanza).filter(Stanza.piano_id == self.piano.id)},
            {("101", 2), ("102", 4), ("Sala speciale", 6)},
        )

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

    def test_indisponibilita_multiple_atomiche_e_blocchi_residui(self):
        seconda = Stanza(piano=self.piano, nome="102", capienza=3)
        self.db.add(seconda)
        self.db.commit()
        def richiesta(**kwargs):
            valori = dict(piano_id=self.piano.id, stanze_ids=[self.stanza.id, seconda.id],
                          ambito="intervallo", inizio=date(2030, 8, 2), fine=date(2030, 8, 3),
                          azione="indisponibile", token=crea_token_edizioni("admin-fittizio"))
            valori.update(kwargs)
            return RichiestaIndisponibilitaMultiple(**valori)
        for ids in ([], [self.stanza.id, self.stanza.id]):
            with self.assertRaises(ValidationError):
                richiesta(stanze_ids=ids)
        with self.assertRaises(HTTPException):
            main.salva_indisponibilita_multiple(richiesta(stanze_ids=[self.stanza.id, 9999]), self.richiesta(), self.db)
        with self.assertRaises(HTTPException):
            main.salva_indisponibilita_multiple(richiesta(inizio=date(2030, 7, 31)), self.richiesta(), self.db)
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 0)
        def interrompi():
            self.db.flush()
            raise IntegrityError("errore inventato", {}, Exception("prova"))
        with patch.object(self.db, "commit", side_effect=interrompi):
            with self.assertRaises(HTTPException):
                main.salva_indisponibilita_multiple(richiesta(), self.richiesta(), self.db)
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 0)
        for _ in range(2):
            main.salva_indisponibilita_multiple(richiesta(), self.richiesta(), self.db)
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 4)
        self.indisponibilita(tipo="piano", oggetto_id=self.piano.id, fine=date(2030, 8, 2))
        main.salva_indisponibilita_multiple(richiesta(ambito="intero"), self.richiesta(), self.db)
        main.salva_indisponibilita_multiple(richiesta(azione="rimuovi"), self.richiesta(), self.db)
        self.assertTrue(self.stanza.indisponibile)
        main.salva_indisponibilita_multiple(richiesta(ambito="intero", azione="rimuovi"), self.richiesta(), self.db)
        self.assertFalse(self.stanza.indisponibile)
        self.assertEqual(self.db.query(IndisponibilitaStanze).count(), 1)
        for override in ({"token": "invalido"},):
            with self.assertRaises(HTTPException):
                main.salva_indisponibilita_multiple(richiesta(**override), self.richiesta(), self.db)
        with self.assertRaises(HTTPException):
            main.salva_indisponibilita_multiple(richiesta(), self.richiesta("operatore-fittizio"), self.db)
        self.db.query(PeriodoEvento).delete()
        self.db.commit()
        main.salva_indisponibilita_multiple(richiesta(ambito="intero"), self.richiesta(), self.db)
        with self.assertRaises(HTTPException):
            main.salva_indisponibilita_multiple(richiesta(), self.richiesta(), self.db)
        self.attiva.stato = "chiusa"
        self.db.commit()
        with self.assertRaises(HTTPException):
            main.salva_indisponibilita_multiple(richiesta(ambito="intero"), self.richiesta(), self.db)

    def test_griglia_indisponibilita_conserva_assegnazioni_e_contesto(self):
        famiglia = Famiglia(edizione=self.attiva, referente_nome="Prova", referente_cognome="Inventata", email="test@example.org")
        persona = Partecipante(famiglia=famiglia, nome="Prova", cognome="Inventata")
        self.db.add(AssegnazioneStanza(stanza=self.stanza, partecipante=persona, notte=date(2030, 8, 2)))
        self.db.commit()
        dati = RichiestaIndisponibilitaMultiple(
            piano_id=self.piano.id, stanze_ids=[self.stanza.id], ambito="intervallo",
            inizio=date(2030, 8, 2), fine=date(2030, 8, 2), azione="indisponibile",
            token=crea_token_edizioni("admin-fittizio"),
        )
        main.salva_indisponibilita_multiple(dati, self.richiesta(), self.db)
        risposta = main.disponibilita_stanze(self.richiesta(), self.edificio.id, self.piano.id, self.db)
        celle = risposta.context["righe"][0]["celle"]
        seconda = next(c for c in celle if c["notte"] == date(2030, 8, 2))
        self.assertEqual((seconda["occupati"], seconda["cause"]), (1, ["Stanza indisponibile"]))
        self.assertEqual(celle[0]["occupati"], 0)
        self.assertIn("Da ricollocare", risposta.body.decode())
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 1)
        with self.assertRaises(HTTPException):
            main.disponibilita_stanze(self.richiesta(), self.edificio_chiuso.id, None, self.db)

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
