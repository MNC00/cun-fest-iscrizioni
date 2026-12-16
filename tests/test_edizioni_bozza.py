import unittest
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import calcolo, main
from app.auth import SESSION_COOKIE_NAME, crea_token_edizioni, create_session_token
from app.models import (
    AssegnazioneStanza, EdificioStanze, Edizione, Famiglia, IndisponibilitaStanze,
    LogEvento, Operatore, OperazioneEdizione, Partecipante, PeriodoEvento,
    PianoStanze, RicevutaPagamento, Stanza, Tariffa,
)
from app.gestione_stanze import stanza_disponibile
from app.schemas import (
    PeriodoBozzaRequest, RichiestaConfigurazioneBozza, RichiestaCopiaStruttureBozza,
    TariffaBozzaRequest,
)
from app.operazioni_edizione import EdizioneNonAttivaError, registra_operazione


def richiesta(username="admin-fittizio", is_admin=True):
    cookie = f"{SESSION_COOKIE_NAME}={create_session_token(username, is_admin=is_admin)}"
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/edizioni",
        "raw_path": b"/edizioni",
        "query_string": b"",
        "scheme": "http",
        "server": ("test", 80),
        "headers": [(b"cookie", cookie.encode())],
        "router": main.app.router,
        "app": main.app,
    })


class BozzaEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, Operatore, OperazioneEdizione, PeriodoEvento, RicevutaPagamento, Tariffa,
                        EdificioStanze, PianoStanze, Stanza, IndisponibilitaStanze, Partecipante, AssegnazioneStanza):
            modello.__table__.create(self.engine)
        self.addCleanup(self.engine.dispose)
        with Session(self.engine) as db:
            attiva = Edizione(anno=2026, stato="attiva")
            db.add_all([
                Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
                Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False),
                PeriodoEvento(
                    edizione=attiva, tipo_evento="cun_fest",
                    data_inizio=date(2026, 8, 1), data_fine=date(2026, 8, 3),
                ),
                Tariffa(edizione=attiva, tipo_evento="cun_fest", prezzo_notte=10, attivo=True),
            ])
            db.commit()
        self.request = richiesta()
        self.token = crea_token_edizioni("admin-fittizio")

    def test_copia_selettiva_solo_struttura_e_attivazione_conserva_id(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            bozza = Edizione(anno=2027, stato="bozza")
            edifici = [EdificioStanze(edizione=attiva, nome=n, indisponibile=True, zona_giovani=True)
                       for n in ("Alfa inventato", "Beta inventato", "Gamma inventato")]
            stanze = [Stanza(piano=PianoStanze(edificio=e, nome="Piano unico", indisponibile=True, zona_giovani=True),
                             nome="01", capienza=3, indisponibile=True, zona_giovani=True) for e in edifici]
            persona = Partecipante(famiglia=Famiglia(edizione=attiva, referente_nome="Nome inventato",
                referente_cognome="Cognome inventato", email="esempio@example.org"),
                nome="Nome inventato", cognome="Cognome inventato")
            db.add_all([bozza, *stanze, AssegnazioneStanza(stanza=stanze[0], partecipante=persona, notte=date(2026, 8, 1)),
                        IndisponibilitaStanze(stanza=stanze[0], notte=date(2026, 8, 2))])
            db.commit()
            dati = RichiestaCopiaStruttureBozza(origine_id=attiva.id, edifici_ids=[edifici[0].id, edifici[2].id], token=self.token)
            self.assertEqual(main.edizioni_copia_strutture(bozza.id, dati, self.request, db)["copiati"], 2)
            copie = db.query(EdificioStanze).filter_by(edizione_id=bozza.id).order_by(EdificioStanze.nome).all()
            self.assertEqual([e.nome for e in copie], ["Alfa inventato", "Gamma inventato"])
            ids = [(e.id, e.piani[0].id, e.piani[0].stanze[0].id) for e in copie]
            for e in copie:
                p, s = e.piani[0], e.piani[0].stanze[0]
                self.assertTrue(e.richiede_verifica)
                self.assertTrue(e.zona_giovani and p.zona_giovani and s.zona_giovani)
                self.assertFalse(e.indisponibile or p.indisponibile or s.indisponibile)
                self.assertEqual(s.capienza, 3)
                self.assertFalse(stanza_disponibile(s, []))
            self.assertEqual(db.query(AssegnazioneStanza).count(), 1)
            self.assertEqual(db.query(IndisponibilitaStanze).count(), 1)
            for lettura in (main.edizioni_pagina(self.request, bozza.id, db),
                            main.edizioni_conferma_attivazione(bozza.id, self.request, db)):
                self.assertIn("Da verificare per la nuova edizione", lettura.body.decode())
                self.assertIn("3 posti", lettura.body.decode())
            with self.assertRaises(HTTPException):
                main.edizioni_copia_strutture(bozza.id, dati, self.request, db)
            db.add(PeriodoEvento(edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2027, 8, 1)))
            db.commit()
            main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
            self.assertEqual(ids, [(e.id, e.piani[0].id, e.piani[0].stanze[0].id) for e in copie])
            self.assertFalse(stanza_disponibile(copie[0].piani[0].stanze[0], []))
            copie[0].richiede_verifica = False
            db.commit()
            self.assertTrue(stanza_disponibile(copie[0].piani[0].stanze[0], []))

    def test_copia_rifiuta_permessi_stati_selezioni_e_rollback(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            bozza = Edizione(anno=2027, stato="bozza")
            origine = EdificioStanze(edizione=attiva, nome="Inventato")
            estraneo = EdificioStanze(edizione=bozza, nome="Solo bozza")
            db.add_all([origine, estraneo])
            db.commit()
            def payload(ids=None, token=None):
                return RichiestaCopiaStruttureBozza(origine_id=attiva.id,
                    edifici_ids=[origine.id] if ids is None else ids, token=token or self.token)
            for ids in ([], [origine.id, origine.id]):
                with self.assertRaises(ValidationError):
                    payload(ids)
            for dati, req, destinazione in (
                (payload(), richiesta("operatore-fittizio"), bozza.id),
                (payload(token="falso"), self.request, bozza.id),
                (payload([origine.id, estraneo.id]), self.request, bozza.id),
                (payload(), self.request, attiva.id),
            ):
                with self.assertRaises(HTTPException):
                    main.edizioni_copia_strutture(destinazione, dati, req, db)
            def interrompi():
                db.flush()
                raise IntegrityError("errore inventato", {}, Exception("prova"))
            with patch.object(db, "commit", side_effect=interrompi), self.assertRaises(HTTPException):
                main.edizioni_copia_strutture(bozza.id, payload(), self.request, db)
            self.assertEqual(db.query(EdificioStanze).filter_by(edizione_id=bozza.id).count(), 1)
            attiva.stato = "chiusa"
            db.commit()
            with self.assertRaises(HTTPException):
                main.edizioni_copia_strutture(bozza.id, payload(), self.request, db)
            attiva.stato = "attiva"
            db.commit()
            bozza_id = bozza.id
            db.query(Edizione).filter_by(id=bozza_id).update({"stato": "chiusa"}, synchronize_session=False)
            with self.assertRaises(HTTPException):
                main.edizioni_copia_strutture(bozza_id, payload(), self.request, db)

    def test_salva_tutto_valida_prima_di_mutare_e_unico_commit(self):
        with Session(self.engine) as db:
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(bozza)
            db.commit()
            periodo = PeriodoBozzaRequest(tipo_evento="cun_fest", data_inizio=date(2027, 8, 1), data_fine=date(2027, 8, 5))
            tariffa = TariffaBozzaRequest(tipo_evento="cun_fest", prezzo_notte="0", prezzo_cena="2,50")
            dati = RichiestaConfigurazioneBozza(token=self.token, periodi=[periodo], tariffe=[tariffa])
            for errata in (
                tariffa.model_copy(update={"prezzo_notte": "nan"}),
                tariffa.model_copy(update={"prezzo_notte": "infinito"}),
                tariffa.model_copy(update={"fascia": "non valida"}),
            ):
                with self.assertRaises(HTTPException):
                    main.edizioni_salva_configurazione(bozza.id,
                        dati.model_copy(update={"tariffe": [errata]}), self.request, db)
                self.assertEqual(db.query(PeriodoEvento).filter_by(edizione_id=bozza.id).count(), 0)
                self.assertEqual(db.query(Tariffa).filter_by(edizione_id=bozza.id).count(), 0)
            with patch.object(db, "commit", wraps=db.commit) as commit:
                risposta = main.edizioni_salva_configurazione(bozza.id, dati, self.request, db)
                self.assertEqual(commit.call_count, 1)
            id_tariffa = risposta["tariffe_ids"][0]
            self.assertEqual(db.get(Tariffa, id_tariffa).prezzo_notte, 0)
            self.assertEqual(float(db.get(Tariffa, id_tariffa).prezzo_cena), 2.5)
            main.edizioni_salva_configurazione(bozza.id, dati.model_copy(update={"tariffe": [
                tariffa.model_copy(update={"tariffa_id": id_tariffa, "prezzo_notte": "-1"})
            ]}), self.request, db)
            self.assertEqual(db.query(Tariffa).filter_by(edizione_id=bozza.id).count(), 1)
            self.assertEqual(db.get(Tariffa, id_tariffa).prezzo_notte, -1)
            def interrompi():
                db.flush()
                raise IntegrityError("errore inventato", {}, Exception("prova"))
            with patch.object(db, "commit", side_effect=interrompi), self.assertRaises(HTTPException):
                main.edizioni_salva_configurazione(bozza.id, dati.model_copy(update={
                    "periodi": [periodo.model_copy(update={"data_fine": date(2027, 8, 7)})],
                    "tariffe": [tariffa],
                }), self.request, db)
            self.assertEqual(db.query(PeriodoEvento).filter_by(edizione_id=bozza.id).one().data_fine, date(2027, 8, 5))
            self.assertEqual(db.query(Tariffa).filter_by(edizione_id=bozza.id).count(), 1)

    def test_salva_tutto_rifiuta_id_date_stati_e_permessi(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            id_estraneo = db.query(Tariffa).filter_by(edizione_id=attiva.id).one().id
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(bozza)
            db.commit()
            tariffa = TariffaBozzaRequest(tipo_evento="cun_fest", tariffa_id=id_estraneo)
            periodo = PeriodoBozzaRequest(tipo_evento="cun_fest", data_inizio=date(2027, 8, 2), data_fine=date(2027, 8, 1))
            for arg in ({"periodi": [periodo, periodo]}, {"tariffe": [tariffa, tariffa]}):
                with self.assertRaises(ValidationError):
                    RichiestaConfigurazioneBozza(token=self.token, **arg)
            for arg in ({"periodi": [periodo]}, {"tariffe": [tariffa]},
                        {"periodi": [PeriodoBozzaRequest(tipo_evento="inesistente")]}):
                with self.assertRaises(HTTPException):
                    main.edizioni_salva_configurazione(bozza.id,
                        RichiestaConfigurazioneBozza(token=self.token, **arg), self.request, db)
            for destinazione, req, token in (
                (bozza.id, richiesta("operatore-fittizio"), self.token),
                (bozza.id, self.request, "falso"), (attiva.id, self.request, self.token),
            ):
                with self.assertRaises(HTTPException):
                    main.edizioni_salva_configurazione(destinazione,
                        RichiestaConfigurazioneBozza(token=token), req, db)
            db.query(Edizione).filter_by(id=bozza.id).update({"stato": "chiusa"}, synchronize_session=False)
            with self.assertRaises(HTTPException):
                main.edizioni_salva_configurazione(bozza.id, RichiestaConfigurazioneBozza(token=self.token), self.request, db)

    def salva_tariffa(self, db, edizione_id, prezzo, tariffa_id=None):
        return main.edizioni_salva_tariffa(
            edizione_id=edizione_id, request=self.request, token=self.token,
            tipo_evento="cun_fest", fascia="", tariffa_id=tariffa_id,
            prezzo_notte=prezzo, prezzo_colazione="", prezzo_pranzo="", prezzo_cena="",
            tetto_spesa_fascia="", sconto_giovani_percentuale="", attivo="on", db=db,
        )

    def test_creazione_e_modifica_non_alterano_la_configurazione_attiva(self):
        with Session(self.engine) as db:
            risposta = main.edizioni_crea_bozza(self.request, anno=2027, token=self.token, db=db)
            self.assertEqual(risposta.status_code, 303)
            bozza = db.query(Edizione).filter_by(stato="bozza").one()
            bozza_id = bozza.id
            self.assertEqual(db.query(PeriodoEvento).filter_by(edizione_id=bozza_id).count(), 0)
            self.assertEqual(db.query(Tariffa).filter_by(edizione_id=bozza_id).count(), 0)
            pagina = main.edizioni_pagina(self.request, bozza=bozza_id, db=db)
            self.assertIn("Bozza 2027", pagina.body.decode())
            risposta = main.edizioni_salva_periodo(
                bozza_id, "cun_fest", self.request, token=self.token,
                data_inizio=date(2027, 9, 1), data_fine=date(2027, 9, 3), db=db,
            )
            self.assertEqual(risposta.status_code, 303)
            self.assertEqual(self.salva_tariffa(db, bozza_id, "50").status_code, 303)
            tariffa_id = db.query(Tariffa).filter_by(edizione_id=bozza_id).one().id
            self.assertEqual(self.salva_tariffa(db, bozza_id, "60", tariffa_id).status_code, 303)
            self.assertEqual(db.get(Tariffa, tariffa_id).prezzo_notte, 60)
            pagina = main.edizioni_pagina(self.request, bozza=bozza_id, db=db)
            self.assertIn('value="60.0000000000"', pagina.body.decode())
            self.assertEqual(calcolo._trova_tariffa(db, "cun_fest", "Nord").prezzo_notte, 10)
            self.assertEqual(calcolo.ottieni_periodo_evento(db, ["cun_fest"])[0], date(2026, 8, 1))

    def test_permessi_aggiornati_e_token_richiesto(self):
        with Session(self.engine) as db:
            operatore = richiesta("operatore-fittizio", is_admin=True)
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_pagina(operatore, bozza=None, db=db)
            self.assertEqual(errore.exception.status_code, 403)
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_crea_bozza(
                    operatore, anno=2027, token=crea_token_edizioni("operatore-fittizio"), db=db
                )
            self.assertEqual(errore.exception.status_code, 403)
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_crea_bozza(self.request, anno=2027, token="invalido", db=db)
            self.assertEqual(errore.exception.status_code, 403)
            self.assertEqual(db.query(Edizione).filter_by(stato="bozza").count(), 0)
            admin = db.query(Operatore).filter_by(username="admin-fittizio").one()
            admin.attivo = False
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_pagina(self.request, bozza=None, db=db)
            self.assertEqual(errore.exception.status_code, 403)

    def test_non_si_possono_modificare_edizione_attiva_o_tariffe_altrui(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            tariffa_attiva_id = db.query(Tariffa).filter_by(edizione_id=attiva.id).one().id
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(bozza)
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_salva_periodo(
                    attiva.id, "cun_fest", self.request, token=self.token,
                    data_inizio=date(2027, 1, 1), data_fine=None, db=db,
                )
            self.assertEqual(errore.exception.status_code, 404)
            with self.assertRaises(HTTPException) as errore:
                self.salva_tariffa(db, bozza.id, "100", tariffa_attiva_id)
            self.assertEqual(errore.exception.status_code, 404)
            self.assertEqual(db.get(Tariffa, tariffa_attiva_id).prezzo_notte, 10)
            with self.assertRaises(HTTPException) as errore:
                self.salva_tariffa(db, bozza.id, "nan")
            self.assertEqual(errore.exception.status_code, 422)
            db.rollback()
            self.assertEqual(db.query(Tariffa).filter_by(edizione_id=bozza.id).count(), 0)

    def test_attivazione_richiede_periodo_e_conferma_esplicita(self):
        with Session(self.engine) as db:
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(bozza)
            db.commit()
            pagina = main.edizioni_conferma_attivazione(bozza.id, self.request, db)
            self.assertIn("Configura almeno un evento", pagina.body.decode())
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
            self.assertEqual(errore.exception.status_code, 422)
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza.id, self.request, self.token, None, db)
            self.assertEqual(errore.exception.status_code, 422)
            db.add(PeriodoEvento(
                edizione_id=bozza.id, tipo_evento="cun_fest", data_inizio=date(2027, 8, 1)
            ))
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
            self.assertEqual(errore.exception.status_code, 422)
            self.assertEqual(db.query(Edizione).filter_by(stato="attiva").one().anno, 2026)
            self.assertEqual(db.get(Edizione, bozza.id).stato, "bozza")

    def test_attivazione_senza_tariffe_e_pranzo_di_un_giorno(self):
        with Session(self.engine) as db:
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2027, 8, 1)
            ))
            db.commit()
            pagina = main.edizioni_conferma_attivazione(bozza.id, self.request, db)
            self.assertIn("Tariffe configurate: 0", pagina.body.decode())
            risposta = main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
            self.assertEqual(risposta.status_code, 303)
            self.assertEqual(db.query(Edizione).filter_by(stato="attiva").one().anno, 2027)
            self.assertEqual(db.query(Edizione).filter_by(stato="chiusa").one().anno, 2026)

    def test_attivazione_bloccata_fino_alla_conclusione_dell_operazione(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(PeriodoEvento(
                edizione=bozza, tipo_evento="pranzo_cun", data_inizio=date(2027, 8, 1)
            ))
            db.commit()
            operazione = registra_operazione(db, attiva.id, "invio_fittizio")
            self.assertTrue(operazione.riferimento_tecnico)
            db.commit()
            for stato in ("in_corso", "incerta"):
                operazione.stato = stato
                db.commit()
                with self.assertRaises(HTTPException) as errore:
                    main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
                self.assertEqual(errore.exception.status_code, 409)
                self.assertEqual(attiva.stato, "attiva")
            operazione.stato = "conclusa"
            db.commit()
            self.assertEqual(main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db).status_code, 303)
            with self.assertRaises(EdizioneNonAttivaError):
                registra_operazione(db, attiva.id, "invio_fittizio")

    def test_operazione_incerta_richiede_amministratore_token_e_attestazione(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            operazione = registra_operazione(db, attiva.id, "conferma_iscrizione", "riferimento-fittizio")
            operazione.stato = "incerta"
            db.commit()
            pagina = main.edizioni_operazioni(self.request, db).body.decode()
            self.assertIn("riferimento-fittizio", pagina)
            for req, token, attestazione, codice in (
                (richiesta("operatore-fittizio"), self.token, "confermo", 403),
                (self.request, "falsificato", "confermo", 403),
                (self.request, self.token, None, 422),
            ):
                with self.subTest(codice=codice), self.assertRaises(HTTPException) as errore:
                    main.edizioni_risolvi_operazione(
                        operazione.id, req, token, "avvenuto", attestazione, db
                    )
                self.assertEqual(errore.exception.status_code, codice)
            self.assertEqual(operazione.stato, "incerta")
            esterna = richiesta()
            esterna.scope["headers"].append((b"origin", b"https://esempio.invalid"))
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_risolvi_operazione(
                    operazione.id, esterna, "falsificato", "avvenuto", "confermo", db
                )
            self.assertEqual(errore.exception.status_code, 403)
            admin = db.query(Operatore).filter_by(username="admin-fittizio").one()
            admin.is_admin = False
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_risolvi_operazione(
                    operazione.id, self.request, self.token, "avvenuto", "confermo", db
                )
            self.assertEqual(errore.exception.status_code, 403)
            self.assertEqual(operazione.stato, "incerta")
            admin.is_admin = True
            db.commit()
            log = []
            aggiungi = db.add
            with patch.object(db, "add", side_effect=lambda oggetto: (
                log.append(oggetto) if isinstance(oggetto, LogEvento) else aggiungi(oggetto)
            )):
                risposta = main.edizioni_risolvi_operazione(
                    operazione.id, self.request, self.token, "avvenuto", "confermo", db
                )
            self.assertEqual(risposta.status_code, 303)
            self.assertEqual(operazione.stato, "conclusa")
            self.assertEqual(operazione.risolta_da, "admin-fittizio")
            self.assertEqual(operazione.esito_accertato, "avvenuto")
            self.assertEqual(log[0].azione, "esito_operazione_accertato")

    def test_ricevuta_incoerente_non_puo_essere_dichiarata_risolta(self):
        with Session(self.engine) as db:
            attiva = db.query(Edizione).filter_by(stato="attiva").one()
            famiglia = Famiglia(
                edizione=attiva, referente_nome="Anna", referente_cognome="Esempio", email="a@example.org"
            )
            db.add(famiglia)
            db.flush()
            operazione = registra_operazione(db, attiva.id, "caricamento_storage", "percorso-fittizio")
            operazione.oggetto_tipo = "famiglia"
            operazione.oggetto_id = famiglia.id
            operazione.stato = "incerta"
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_risolvi_operazione(
                    operazione.id, self.request, self.token, "avvenuto", "confermo", db
                )
            self.assertEqual(errore.exception.status_code, 409)
            self.assertEqual(operazione.stato, "incerta")

    def test_attivazione_rifiuta_ruolo_revocato_e_token_falsificato(self):
        with Session(self.engine) as db:
            bozza = Edizione(anno=2027, stato="bozza")
            db.add(PeriodoEvento(
                edizione=bozza, tipo_evento="cun_fest",
                data_inizio=date(2027, 8, 1), data_fine=date(2027, 8, 2),
            ))
            db.commit()
            richiesta_esterna = richiesta()
            richiesta_esterna.scope["headers"].append((b"origin", b"https://esempio.invalid"))
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza.id, richiesta_esterna, "falsificato", "confermo", db)
            self.assertEqual(errore.exception.status_code, 403)
            admin = db.query(Operatore).filter_by(username="admin-fittizio").one()
            admin.is_admin = False
            db.commit()
            with self.assertRaises(HTTPException) as errore:
                main.edizioni_attiva(bozza.id, self.request, self.token, "confermo", db)
            self.assertEqual(errore.exception.status_code, 403)
            self.assertEqual(db.query(Edizione).filter_by(stato="attiva").one().anno, 2026)


if __name__ == "__main__":
    unittest.main()
