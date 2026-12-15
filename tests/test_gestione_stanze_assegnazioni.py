import json
import unittest
from datetime import date
from io import BytesIO
from unittest.mock import patch

from fastapi import HTTPException, Request
from openpyxl import load_workbook
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.export_stanze import genera_excel_stanze, riepilogo_sistemazioni
from app.gestione_stanze import quadro_sistemazioni, riepilogo_persone, sintesi_per_edificio, suggerimenti_nucleo
from app.models import (
    AssegnazioneStanza, EdificioStanze, Edizione, Famiglia, IndisponibilitaStanze,
    Operatore, Partecipante, PeriodoEvento, PianoStanze, PreferenzaStanzaNucleo, SistemazionePartecipante, Stanza,
)
from app.schemas import RichiestaAssegnazioniStanze


class AssegnazioniStanzeTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (
            Edizione, Famiglia, Partecipante, Operatore, EdificioStanze,
            PianoStanze, Stanza, IndisponibilitaStanze, AssegnazioneStanza, SistemazionePartecipante,
            PreferenzaStanzaNucleo, PeriodoEvento,
        ):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        edizione = Edizione(anno=2030, stato="attiva")
        altra_edizione = Edizione(anno=2029, stato="chiusa")
        nucleo = Famiglia(edizione=edizione, referente_nome="Alfa", referente_cognome="Prova", email="alfa@example.org")
        altro = Famiglia(edizione=edizione, referente_nome="Beta", referente_cognome="Prova", email="beta@example.org")
        storico = Famiglia(edizione=altra_edizione, referente_nome="Storico", referente_cognome="Prova", email="storico@example.org")
        def persona(famiglia, nome, genere):
            return Partecipante(
                famiglia=famiglia, nome=nome, cognome="Prova", genere=genere,
                data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 4),
                stato_iscrizione="Attiva",
            )
        self.alfa = persona(nucleo, "Alfa", "M")
        self.familiare = persona(nucleo, "Familiare", "F")
        self.beta = persona(altro, "Beta", "F")
        self.storico = persona(storico, "Storico", "M")
        piano = PianoStanze(edificio=EdificioStanze(edizione=edizione, nome="A"), nome="1")
        self.stanza = Stanza(piano=piano, nome="101", capienza=3)
        self.altra_stanza = Stanza(piano=piano, nome="102", capienza=1)
        self.admin = Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False)
        self.db.add_all([self.alfa, self.familiare, self.beta, self.storico, self.stanza, self.altra_stanza, self.admin])
        self.db.commit()

    def richiesta(self, username="operatore-fittizio"):
        headers = []
        if username:
            sessione = create_session_token(username)
            headers.append((b"cookie", f"{SESSION_COOKIE_NAME}={sessione}".encode()))
        return Request({"type": "http", "method": "POST", "path": "/stanze/assegnazioni",
                        "headers": headers, "query_string": b"", "app": main.app})

    def intervallo(self, persona, stanza=None, arrivo="2030-08-01", partenza="2030-08-03", sostituisci=False):
        return {"partecipante_id": persona.id, "stanza_id": (stanza or self.stanza).id,
                "arrivo": arrivo, "partenza": partenza, "sostituisci": sostituisci}

    def assegna(self, intervalli, conferma=None, token=None, request=None):
        payload = RichiestaAssegnazioniStanze(
            intervalli=intervalli,
            token=token if token is not None else crea_token_edizioni("operatore-fittizio"),
            conferma=conferma,
        )
        return main.assegna_stanze(payload, request or self.richiesta(), self.db)

    def test_intervalli_duplicati_spostamenti_e_atomicita(self):
        self.assertEqual(self.assegna([self.intervallo(self.alfa)])["notti_assegnate"], 2)
        with self.assertRaises(HTTPException) as errore:
            self.assegna([self.intervallo(self.alfa)])
        self.assertEqual(errore.exception.status_code, 409)
        with self.assertRaises(HTTPException):
            self.assegna([
                self.intervallo(self.alfa, self.altra_stanza, "2030-08-01", "2030-08-02", True),
                self.intervallo(self.beta, self.altra_stanza, "2030-08-01", "2030-08-02"),
            ])
        self.assertEqual(self.db.query(AssegnazioneStanza).filter_by(stanza_id=self.stanza.id).count(), 2)
        self.assegna([self.intervallo(self.alfa, self.altra_stanza, "2030-08-01", "2030-08-02", True)])
        self.assertEqual(
            [(r.notte, r.stanza_id) for r in self.db.query(AssegnazioneStanza).order_by(AssegnazioneStanza.notte)],
            [(date(2030, 8, 1), self.altra_stanza.id), (date(2030, 8, 2), self.stanza.id)],
        )

    def test_edificio_da_verificare_blocca_assegnazioni_e_proposte(self):
        edificio = self.stanza.piano.edificio
        edificio.richiede_verifica = True
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, edificio.edizione_id, date(2030, 8, 1))
        self.assertFalse(suggerimenti_nucleo(quadro, self.alfa.famiglia_id)["alternative"])
        self.assertEqual(sintesi_per_edificio(quadro, [edificio], [date(2030, 8, 1)])[0]["notti"][0]["capienza_disponibile"], 0)
        with self.assertRaises(HTTPException) as errore:
            self.assegna([self.intervallo(self.alfa)])
        self.assertEqual(errore.exception.status_code, 409)
        self.assertIn("verificato", errore.exception.detail)
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 0)
        edificio.richiede_verifica = False
        self.db.commit()
        self.assertEqual(self.assegna([self.intervallo(self.alfa)])["status"], "ok")

    def test_rifiuta_occupazione_non_valida(self):
        self.db.add(IndisponibilitaStanze(stanza=self.stanza, notte=date(2030, 8, 2)))
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.assegna([self.intervallo(self.alfa)])
        self.assertEqual(errore.exception.status_code, 409)
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 0)
        with self.assertRaises(HTTPException):
            self.assegna([self.intervallo(self.storico, self.altra_stanza)])
        with self.assertRaises(HTTPException):
            self.assegna([self.intervallo(self.alfa, self.altra_stanza, "2030-07-31", "2030-08-01")])
        self.db.add(SistemazionePartecipante(partecipante=self.alfa, dorme_altrove=True))
        self.db.commit()
        with self.assertRaises(HTTPException):
            self.assegna([self.intervallo(self.alfa, self.altra_stanza)])

    def test_avviso_misto_e_conferma_rivalidati(self):
        self.assegna([self.intervallo(self.alfa)])
        payload = [self.intervallo(self.beta)]
        risposta = self.assegna(payload)
        self.assertEqual(risposta.status_code, 409)
        proposta = json.loads(risposta.body)
        self.assertEqual(proposta["status"], "conferma_richiesta")
        self.assertEqual(self.db.query(AssegnazioneStanza).filter_by(partecipante_id=self.beta.id).count(), 0)
        self.db.add(AssegnazioneStanza(partecipante=self.familiare, stanza=self.stanza, notte=date(2030, 8, 1)))
        self.db.commit()
        obsoleta = self.assegna(payload, conferma=proposta["conferma"])
        self.assertEqual(obsoleta.status_code, 409)
        aggiornata = json.loads(obsoleta.body)
        self.assertNotEqual(proposta["conferma"], aggiornata["conferma"])
        self.assertEqual(self.assegna(payload, conferma=aggiornata["conferma"])["status"], "ok")

    def test_nucleo_misto_e_genere_non_indicato(self):
        self.assertEqual(self.assegna([self.intervallo(self.alfa), self.intervallo(self.familiare)])["status"], "ok")
        self.beta.genere = "non_indicato"
        self.db.commit()
        risposta = self.assegna([self.intervallo(self.beta)])
        self.assertEqual(risposta.status_code, 409)
        self.assertIn("valutare", " ".join(json.loads(risposta.body)["avvisi"]))

    def test_permessi_e_csrf(self):
        self.assertEqual(self.assegna([self.intervallo(self.alfa)], request=self.richiesta(None)).status_code, 303)
        with self.assertRaises(HTTPException) as errore:
            self.assegna([self.intervallo(self.alfa)], token="non-valido")
        self.assertEqual(errore.exception.status_code, 403)
        self.admin.attivo = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            self.assegna([self.intervallo(self.alfa)])
        self.assertEqual(errore.exception.status_code, 403)
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 0)

    def test_rimozione_singola_e_protezione(self):
        self.assegna([self.intervallo(self.alfa)])
        prima, seconda = self.db.query(AssegnazioneStanza).order_by(AssegnazioneStanza.notte).all()
        args = {
            "request": self.richiesta(), "assegnazione_id": prima.id,
            "token": crea_token_edizioni("operatore-fittizio"), "db": self.db,
        }
        with self.assertRaises(HTTPException) as errore:
            main.rimuovi_assegnazione_stanza(**{**args, "token": "non-valido"})
        self.assertEqual(errore.exception.status_code, 403)
        storico = AssegnazioneStanza(partecipante=self.storico, stanza=self.stanza, notte=date(2030, 8, 1))
        self.db.add(storico)
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            main.rimuovi_assegnazione_stanza(**{**args, "assegnazione_id": storico.id})
        self.assertEqual(errore.exception.status_code, 404)
        self.admin.attivo = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            main.rimuovi_assegnazione_stanza(**args)
        self.assertEqual(errore.exception.status_code, 403)
        self.admin.attivo = True
        self.alfa.stato_iscrizione = "Annullata"
        self.db.commit()
        self.assertEqual(main.rimuovi_assegnazione_stanza(**args).status_code, 303)
        self.assertEqual({r.id for r in self.db.query(AssegnazioneStanza).all()}, {seconda.id, storico.id})
        with self.assertRaises(HTTPException) as errore:
            main.rimuovi_assegnazione_stanza(**args)
        self.assertEqual(errore.exception.status_code, 404)

    def test_fuori_struttura_richiede_sessione_attiva_e_token(self):
        token = crea_token_edizioni("operatore-fittizio")
        for request, valore, atteso in (
            (self.richiesta(None), token, 303),
            (self.richiesta(), "non-valido", 403),
            (self.richiesta(), crea_token_edizioni("altro-fittizio"), 403),
        ):
            with self.subTest(atteso=atteso):
                if atteso == 303:
                    self.assertEqual(main.segnala_pernottamento_altrove(request, self.alfa.id, True, valore, self.db).status_code, atteso)
                else:
                    with self.assertRaises(HTTPException) as errore:
                        main.segnala_pernottamento_altrove(request, self.alfa.id, True, valore, self.db)
                    self.assertEqual(errore.exception.status_code, atteso)
        self.admin.attivo = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            main.segnala_pernottamento_altrove(self.richiesta(), self.alfa.id, True, token, self.db)
        self.assertEqual(errore.exception.status_code, 403)
        self.assertEqual(self.db.query(SistemazionePartecipante).count(), 0)

    def test_operazioni_conservano_il_contesto_stanza_senza_accettare_altre_edizioni(self):
        token = crea_token_edizioni("operatore-fittizio")
        contesto = self.stanza.id
        risposta = main.segnala_pernottamento_altrove(
            self.richiesta(), self.alfa.id, True, token, self.db, contesto,
        )
        self.assertEqual(risposta.headers["location"], f"/stanze/nuclei/{self.alfa.famiglia_id}?stanza_id={contesto}")
        with self.assertRaises(HTTPException) as errore:
            main.segnala_pernottamento_altrove(
                self.richiesta(), self.alfa.id, False, token, self.db, 999999,
            )
        self.assertEqual(errore.exception.status_code, 404)
        self.assertTrue(self.db.get(SistemazionePartecipante, self.alfa.id).dorme_altrove)
        self.db.add(AssegnazioneStanza(
            partecipante=self.familiare, stanza=self.stanza, notte=date(2030, 8, 1),
        ))
        self.db.commit()
        assegnazione = self.db.query(AssegnazioneStanza).one()
        risposta = main.rimuovi_assegnazione_stanza(
            self.richiesta(), assegnazione.id, token, self.db, contesto,
        )
        self.assertEqual(risposta.headers["location"], f"/stanze/nuclei/{self.alfa.famiglia_id}?stanza_id={contesto}")

    def test_consultazione_limitata_a_operatori_attivi(self):
        self.assertEqual(main._dati_riepilogo_stanze(self.richiesta(None), self.db)[1].status_code, 303)
        self.assertIsNone(main._dati_riepilogo_stanze(self.richiesta(), self.db)[1])
        self.admin.attivo = False
        self.db.commit()
        with self.assertRaises(HTTPException) as errore:
            main._dati_riepilogo_stanze(self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 403)

    def test_viste_tabellari_navigazione_e_riservatezza(self):
        self.alfa.note = "NotaFittiziaRiservata"
        self.alfa.preferenza_stanza = "PreferenzaFittiziaRiservata"
        self.db.add(PeriodoEvento(
            edizione=self.alfa.famiglia.edizione, tipo_evento="cun_fest",
            data_inizio=date(2030, 8, 1), data_fine=date(2030, 8, 4),
        ))
        self.db.add_all([
            AssegnazioneStanza(partecipante=self.alfa, stanza=self.stanza, notte=date(2030, 8, 1)),
            IndisponibilitaStanze(stanza=self.stanza, notte=date(2030, 8, 1)),
        ])
        self.db.commit()
        request = self.richiesta()
        request.scope["router"] = main.app.router
        panoramica = main.pagina_stanze(request, None, self.db)
        edificio = main.pagina_edificio_stanze(self.stanza.piano.edificio_id, request, self.db)
        persone = main.pagina_persone_stanze(request, self.db)
        dettaglio = main.pagina_nucleo_stanze(self.alfa.famiglia_id, request, self.db)
        for risposta in (panoramica, edificio, persone, dettaglio):
            self.assertEqual(risposta.status_code, 200)
            self.assertEqual(risposta.headers["cache-control"], "no-store")
        testo_lista = persone.body.decode()
        self.assertIn(f"/stanze/nuclei/{self.alfa.famiglia_id}", testo_lista)
        self.assertNotIn("NotaFittiziaRiservata", testo_lista)
        self.assertNotIn("PreferenzaFittiziaRiservata", testo_lista)
        self.assertIn("NotaFittiziaRiservata", dettaglio.body.decode())
        self.assertIn(f"/stanze/edifici/{self.stanza.piano.edificio_id}", panoramica.body.decode())
        self.assertIn("101", edificio.body.decode())
        self.assertIn("in stanze indisponibili", panoramica.body.decode())
        self.assertIn("Indisponibile", edificio.body.decode())
        self.assertIn("Da verificare", edificio.body.decode())

    def test_viste_tabellari_rifiutano_strutture_esterne_e_operatori_disattivi(self):
        self.db.add(EdificioStanze(edizione=self.storico.famiglia.edizione, nome="Altro"))
        self.db.commit()
        altro = self.db.query(EdificioStanze).filter_by(nome="Altro").one()
        with self.assertRaises(HTTPException) as errore:
            main.pagina_edificio_stanze(altro.id, self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 404)
        with self.assertRaises(HTTPException) as errore:
            main.pagina_nucleo_stanze(self.storico.famiglia_id, self.richiesta(), self.db)
        self.assertEqual(errore.exception.status_code, 404)
        self.admin.attivo = False
        self.db.commit()
        for operazione in (
            lambda: main.pagina_stanze(self.richiesta(), None, self.db),
            lambda: main.pagina_persone_stanze(self.richiesta(), self.db),
            lambda: main.pagina_edificio_stanze(self.stanza.piano.edificio_id, self.richiesta(), self.db),
            lambda: main.pagina_nucleo_stanze(self.alfa.famiglia_id, self.richiesta(), self.db),
        ):
            with self.assertRaises(HTTPException) as errore:
                operazione()
            self.assertEqual(errore.exception.status_code, 403)

    def test_quadro_mostra_parziali_conflitti_e_smonto_separato(self):
        self.alfa.flag_bosco_domenica = True
        self.db.add(AssegnazioneStanza(
            partecipante=self.alfa, stanza=self.stanza, notte=date(2030, 8, 1)
        ))
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, date(2030, 8, 1))
        riga = next(r for r in quadro["persone"] if r["persona"].id == self.alfa.id)
        self.assertEqual(riga["notti_mancanti"], [date(2030, 8, 2), date(2030, 8, 3)])
        self.assertTrue(riga["persona"].flag_bosco_domenica)
        self.assertEqual(quadro["mappa"][0]["posti_liberi"], 2)
        self.db.add(IndisponibilitaStanze(stanza=self.stanza, notte=date(2030, 8, 1)))
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, date(2030, 8, 1))
        riga = next(r for r in quadro["persone"] if r["persona"].id == self.alfa.id)
        self.assertIn("Struttura indisponibile", riga["problemi"][riga["assegnazioni"][0].id])
        self.assertIn(date(2030, 8, 1), riga["notti_mancanti"])

    def test_sintesi_per_notte_distingue_occupazione_indisponibile(self):
        prima, seconda = date(2030, 8, 1), date(2030, 8, 2)
        self.db.add_all([
            AssegnazioneStanza(partecipante=self.alfa, stanza=self.stanza, notte=prima),
            AssegnazioneStanza(partecipante=self.alfa, stanza=self.stanza, notte=seconda),
            IndisponibilitaStanze(stanza=self.stanza, notte=seconda),
        ])
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        edificio = self.stanza.piano.edificio
        risultato = sintesi_per_edificio(quadro, [edificio], [prima, seconda])[0]["notti"]
        self.assertEqual((risultato[0]["occupati_disponibili"], risultato[0]["capienza_disponibile"]), (1, 4))
        self.assertEqual((risultato[1]["occupati_disponibili"], risultato[1]["capienza_disponibile"]), (0, 1))
        self.assertEqual((risultato[1]["occupati_indisponibili"], risultato[1]["conflitti"]), (1, 1))
        self.assertFalse(risultato[1]["stanze"][0]["disponibile"])

    def test_ordine_fisico_e_occupazioni_nei_riepiloghi(self):
        edificio = EdificioStanze(edizione=self.alfa.famiglia.edizione, nome="Villa")
        stanze = {
            nome: Stanza(piano=PianoStanze(edificio=edificio, nome=nome), nome="01", capienza=2)
            for nome in ("Paradiso", "Purgatorio", "Piano Nobile", "Altro")
        }
        prima, seconda = date(2030, 8, 1), date(2030, 8, 2)
        self.db.add_all([
            *stanze.values(),
            AssegnazioneStanza(partecipante=self.alfa, stanza=stanze["Purgatorio"], notte=prima),
            AssegnazioneStanza(partecipante=self.alfa, stanza=stanze["Paradiso"], notte=seconda),
        ])
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, edificio.edizione_id, prima)
        ordine = ["Piano Nobile", "Purgatorio", "Paradiso", "Altro"]
        self.assertEqual([s.piano.nome for s in quadro["stanze"] if s.piano.edificio_id == edificio.id], ordine)
        sintesi = sintesi_per_edificio(quadro, [edificio], [prima, seconda])[0]
        for notte in sintesi["notti"]:
            self.assertEqual([r["stanza"].piano.nome for r in notte["stanze"]], ordine)
        self.assertEqual([len(r["occupanti"]) for r in sintesi["notti"][0]["stanze"]], [0, 1, 0, 0])
        self.assertEqual([len(r["occupanti"]) for r in sintesi["notti"][1]["stanze"]], [0, 0, 1, 0])
        regolari, _, _ = riepilogo_sistemazioni(quadro)
        self.assertEqual([r.piano for r in regolari], ["Purgatorio", "Paradiso"])

    def test_riepilogo_persone_conta_una_volta_e_separa_casi_da_verificare(self):
        self.alfa.data_partenza = date(2030, 8, 5)
        self.familiare.data_arrivo = None
        self.beta.stato_iscrizione = "Annullata"
        self.db.add(AssegnazioneStanza(
            partecipante=self.alfa, stanza=self.stanza, notte=date(2030, 8, 1),
        ))
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        self.assertEqual(riepilogo_persone(quadro), {"da_sistemare": 1, "da_verificare": 1})

    def test_riepilogo_esclude_chi_dorme_altrove(self):
        self.db.add(SistemazionePartecipante(partecipante=self.beta, dorme_altrove=True))
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        self.assertEqual(riepilogo_persone(quadro), {"da_sistemare": 2, "da_verificare": 0})

    def test_cambi_capienza_e_indisponibilita_non_cancellano_assegnazioni(self):
        self.assegna([self.intervallo(self.alfa), self.intervallo(self.familiare)])
        self.stanza.capienza = 1
        self.db.add(IndisponibilitaStanze(stanza=self.stanza, notte=date(2030, 8, 2)))
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, date(2030, 8, 2))
        for assegnazione in quadro["mappa"][0]["occupanti"]:
            self.assertIn("Capienza superata", quadro["problemi"][assegnazione.id])
            self.assertIn("Struttura indisponibile", quadro["problemi"][assegnazione.id])
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 4)
        self.assegna([self.intervallo(self.alfa, self.altra_stanza, sostituisci=True)])
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, date(2030, 8, 2))
        riga = next(r for r in quadro["persone"] if r["persona"].id == self.familiare.id)
        self.assertNotIn("Capienza superata", quadro["problemi"][riga["assegnazioni"][0].id])
        self.assertIn("Struttura indisponibile", quadro["problemi"][riga["assegnazioni"][1].id])
        self.assertEqual(self.db.query(AssegnazioneStanza).count(), 4)

    def test_variazioni_e_fuori_struttura_restano_visibili(self):
        self.assegna([self.intervallo(self.alfa)])
        self.alfa.data_arrivo = date(2030, 8, 2)
        self.alfa.data_partenza = date(2030, 8, 5)
        self.db.commit()
        main.segnala_pernottamento_altrove(
            self.richiesta(), self.alfa.id, True, crea_token_edizioni("operatore-fittizio"), self.db,
        )
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        riga = next(r for r in quadro["persone"] if r["persona"].id == self.alfa.id)
        self.assertEqual(riga["notti_mancanti"], [])
        self.assertIn("Notte fuori dal soggiorno o date mancanti", quadro["problemi"][riga["assegnazioni"][0].id])
        self.assertIn("Persona indicata fuori struttura", quadro["problemi"][riga["assegnazioni"][1].id])
        self.alfa.stato_iscrizione = "Annullata"
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        riga = next(r for r in quadro["persone"] if r["persona"].id == self.alfa.id)
        self.assertEqual(len(riga["assegnazioni"]), 2)
        self.assertIn("Iscrizione annullata", quadro["problemi"][riga["assegnazioni"][0].id])

    def test_riepilogo_cambi_stanza_conflitti_e_testi_non_formule(self):
        self.alfa.nome = "=FormulaFittizia"
        self.alfa.note = "NotaSegretaFittizia"
        self.alfa.preferenza_stanza = "PreferenzaSegretaFittizia"
        self.stanza.nome = "=StanzaFittizia"
        self.db.commit()
        self.assegna([self.intervallo(self.alfa, partenza="2030-08-02")])
        self.assegna([self.intervallo(self.alfa, self.altra_stanza, "2030-08-02", "2030-08-04")])
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        regolari, irregolari, altre = riepilogo_sistemazioni(quadro)
        self.assertEqual(len(regolari), 2)
        self.assertEqual(sorted((r.arrivo, r.partenza) for r in regolari), [
            (date(2030, 8, 1), date(2030, 8, 2)), (date(2030, 8, 2), date(2030, 8, 4)),
        ])
        self.assertEqual((irregolari, altre), ([], 0))
        foglio = load_workbook(BytesIO(genera_excel_stanze(regolari, 0))).active
        celle = list(foglio.iter_rows())
        testo = " ".join(str(c.value) for r in celle for c in r)
        self.assertNotIn("NotaSegretaFittizia", testo)
        self.assertNotIn("PreferenzaSegretaFittizia", testo)
        self.assertNotIn("genere", testo.lower())
        formule = [c for r in celle for c in r if isinstance(c.value, str) and c.value.startswith("=")]
        self.assertTrue(formule)
        self.assertTrue(all(c.data_type == "s" for c in formule))

        self.db.add(IndisponibilitaStanze(stanza=self.altra_stanza, notte=date(2030, 8, 2)))
        self.db.commit()
        regolari, irregolari, altre = riepilogo_sistemazioni(
            quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        )
        self.assertEqual(len(irregolari), 1)
        self.assertEqual(irregolari[0].arrivo, date(2030, 8, 2))
        self.assertIn("Struttura indisponibile", irregolari[0].problemi)
        self.assertTrue(all(r.arrivo != date(2030, 8, 2) for r in regolari))

    def test_proposte_mantengono_il_nucleo_e_privilegiano_zona_giovani(self):
        self.alfa.data_nascita = date(2012, 8, 1)
        self.familiare.data_nascita = date(1995, 8, 1)
        self.familiare.data_arrivo = date(2030, 8, 2)
        self.altra_stanza.capienza = 2
        self.altra_stanza.zona_giovani = True
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        proposte = suggerimenti_nucleo(quadro, self.alfa.famiglia_id)
        self.assertEqual(proposte["alternative"][0]["stanza"].id, self.altra_stanza.id)
        intervalli = proposte["alternative"][0]["intervalli"]
        self.assertEqual({i["partecipante_id"] for i in intervalli}, {self.alfa.id, self.familiare.id})
        self.assertEqual(next(i for i in intervalli if i["partecipante_id"] == self.familiare.id)["arrivo"], "2030-08-02")
        self.stanza.capienza = self.altra_stanza.capienza = 1
        self.db.commit()
        quadro = quadro_sistemazioni(self.db, self.alfa.famiglia.edizione_id, None)
        self.assertEqual(suggerimenti_nucleo(quadro, self.alfa.famiglia_id)["alternative"], [])

    def test_eta_zona_giovani_estremi_e_alternativa(self):
        self.stanza.zona_giovani = True
        for nascita, prima_zona in (
            (date(2012, 8, 1), True),
            (date(1995, 8, 1), True),
            (date(1994, 8, 1), False),
            (None, False),
        ):
            with self.subTest(nascita=nascita):
                self.beta.data_nascita = nascita
                self.db.commit()
                quadro = quadro_sistemazioni(self.db, self.beta.famiglia.edizione_id, None)
                proposte = suggerimenti_nucleo(quadro, self.beta.famiglia_id)["alternative"]
                self.assertEqual(proposte[0]["priorita_giovani"], prima_zona)
                if prima_zona:
                    self.assertIn("Alternativa fuori dalla zona giovani.", proposte[1]["motivi"])
                if nascita is None:
                    self.assertIn("Età non disponibile per almeno una persona.", proposte[0]["motivi"])

    def test_nucleo_senza_soluzioni_compare_prima_degli_altri(self):
        famiglia = Famiglia(
            edizione=self.alfa.famiglia.edizione, referente_nome="Zeta",
            referente_cognome="Prova", email="zeta@example.org",
        )
        self.db.add_all([
            Partecipante(
                famiglia=famiglia, nome=f"Persona {i}", cognome="Prova",
                data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 3),
                stato_iscrizione="Attiva",
            )
            for i in range(4)
        ])
        famiglia_tre = Famiglia(
            edizione=self.alfa.famiglia.edizione, referente_nome="Tre",
            referente_cognome="Prova", email="tre@example.org",
        )
        self.db.add_all([
            Partecipante(
                famiglia=famiglia_tre, nome=f"Tre {i}", cognome="Prova",
                data_arrivo=date(2030, 8, 1), data_partenza=date(2030, 8, 3),
                stato_iscrizione="Attiva",
            )
            for i in range(3)
        ])
        self.db.commit()
        with patch.object(main.templates, "TemplateResponse") as risposta:
            main.pagina_stanze(self.richiesta(), date(2030, 8, 1), self.db)
        gruppi = risposta.call_args.kwargs["context"]["gruppi"]
        self.assertEqual(gruppi[0]["famiglia"].id, famiglia.id)
        self.assertEqual(gruppi[0]["proposte"]["alternative"], [])
        self.assertTrue(gruppi[0]["attenzione"])
        self.assertEqual(gruppi[1]["famiglia"].id, famiglia_tre.id)
        self.assertEqual(gruppi[2]["famiglia"].id, self.alfa.famiglia_id)
        self.assertTrue(any(g["proposte"]["alternative"] for g in gruppi[1:]))


if __name__ == "__main__":
    unittest.main()
