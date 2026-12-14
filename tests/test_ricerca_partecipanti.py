import unittest
from datetime import date
from io import BytesIO
from urllib.parse import urlencode

from fastapi import HTTPException, Request
from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, create_session_token
from app.export_pernottanti import seleziona_pernottanti
from app.models import Edizione, Famiglia, Operatore, Pagamento, Partecipante, PeriodoEvento, PreferenzaStanzaNucleo
from app.ricerca_partecipanti import (
    FiltriNonValidi,
    FiltriRicerca,
    conta_risultati,
    ricerca_partecipanti,
)


def esegui_senza_rete(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as risultato:
        return risultato.value
    coroutine.close()
    raise AssertionError("La richiesta richiede operazioni non simulate")


class RicercaPartecipantiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        for modello in (Edizione, Famiglia, Partecipante, Pagamento, Operatore, PeriodoEvento, PreferenzaStanzaNucleo):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        attiva = Edizione(anno=2027, stato="attiva")
        chiusa = Edizione(anno=2026, stato="chiusa")
        famiglia = Famiglia(
            edizione=attiva, referente_nome="Ada", referente_cognome="Esempio", email="ada@example.org",
        )
        altra = Famiglia(
            edizione=attiva, referente_nome="Luca", referente_cognome="Inventato", email="luca@example.org",
        )
        storico = Famiglia(
            edizione=chiusa, referente_nome="Ada", referente_cognome="Esempio", email="storico@example.org",
        )
        self.prima = Partecipante(
            famiglia=famiglia, nome="Bea", cognome="Esempio", data_nascita=date(2000, 8, 2),
            data_arrivo=date(2027, 8, 1), data_partenza=date(2027, 8, 3),
            zona_provenienza="Nord", flag_cun_fest=True, stato_iscrizione="Attiva",
        )
        self.seconda = Partecipante(
            famiglia=famiglia, nome="Carlo", cognome="Esempio", data_nascita=date(1990, 3, 1),
            data_arrivo=date(2027, 8, 2), data_partenza=date(2027, 8, 4),
            zona_provenienza="Sud", flag_cun_fest=True, stato_iscrizione="Annullata",
        )
        self.terza = Partecipante(famiglia=altra, nome="Dora", cognome="Inventata", stato_iscrizione="Attiva")
        self.db.add_all([
            self.prima, self.seconda, self.terza,
            Partecipante(famiglia=storico, nome="Elda", cognome="Storica", stato_iscrizione="Attiva"),
            Pagamento(partecipante=self.prima, stato="Pagato"),
            Pagamento(partecipante=self.seconda, stato="Parzialmente_pagato"),
            Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
            Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False),
            Operatore(username="revocato-fittizio", password_hash="fittizio", attivo=False, is_admin=True),
        ])
        self.db.commit()
        self.attiva_id, self.chiusa_id = attiva.id, chiusa.id

    def ricerca(self, **parametri):
        return ricerca_partecipanti(self.db, self.attiva_id, FiltriRicerca.da_parametri(parametri))

    def richiesta(self, username=None, dati=None):
        corpo = urlencode(dati or {}).encode()
        headers = [(b"content-type", b"application/x-www-form-urlencoded")]
        if username:
            token = create_session_token(username, is_admin=True)
            headers.append((b"cookie", f"{SESSION_COOKIE_NAME}={token}".encode()))

        async def ricevi():
            return {"type": "http.request", "body": corpo, "more_body": False}

        return Request({
            "type": "http", "method": "POST", "path": "/ricerca", "raw_path": b"/ricerca",
            "query_string": b"", "scheme": "http", "server": ("test", 80),
            "headers": headers, "router": main.app.router, "app": main.app,
        }, ricevi)

    def test_isola_edizioni_e_combina_nome_referente_e_intervalli_inclusivi(self):
        risultati = self.ricerca(
            partecipante="bea", referente="ADA", evento="cun_fest", pagamento="Pagato",
            provenienza="Nord", arrivo_da="2027-08-01", arrivo_a="2027-08-01",
            partenza_da="2027-08-03", eta_da="26", eta_a="26",
        )
        self.assertEqual([r.partecipante.id for r in risultati], [self.prima.id])
        self.assertEqual(risultati[0].eta, 26)
        self.assertEqual([r.partecipante.nome for r in ricerca_partecipanti(
            self.db, self.chiusa_id, FiltriRicerca.da_parametri({"stato": "tutti"})
        )], ["Elda"])

    def test_mancanti_pagamenti_duplicati_e_intervallo_eta(self):
        self.db.add(Pagamento(partecipante=self.prima, stato="Pagato"))
        self.db.commit()
        risultati = self.ricerca(pagamento="non_disponibile")
        self.assertEqual({r.partecipante.id for r in risultati}, {self.prima.id, self.terza.id})
        self.assertTrue(all(r.stato_pagamento is None for r in risultati))
        self.assertEqual([r.partecipante.id for r in self.ricerca(eta_da="0")], [self.prima.id])

    def test_filtri_stato_pagamento_e_iscrizione(self):
        self.assertEqual(
            [r.partecipante.id for r in self.ricerca(stato="tutti", pagamento="Parzialmente_pagato")],
            [self.seconda.id],
        )
        self.assertEqual(self.ricerca(stato="attivi", pagamento="Parzialmente_pagato"), [])
        self.assertEqual(
            [r.partecipante.id for r in self.ricerca(stato="tutti", pagamento="non_disponibile")],
            [self.terza.id],
        )

    def test_ordinamento_e_contatori_rispettano_i_risultati(self):
        risultati = self.ricerca(stato="tutti", referente="ada", ordina="arrivo", direzione="desc")
        self.assertEqual([r.partecipante.id for r in risultati], [self.seconda.id, self.prima.id])
        self.assertEqual(conta_risultati(risultati), (2, 1, 0))
        solo_annullati = self.ricerca(stato="annullati", referente="ada")
        self.assertEqual(conta_risultati(solo_annullati), (1, 0, 1))

    def test_ogni_colonna_ordinabile_in_entrambi_i_versi_con_valori_mancanti(self):
        a, b, c = self.prima.id, self.seconda.id, self.terza.id
        attesi = {
            "partecipante": ([a, b, c], [c, b, a]),
            "referente": ([a, b, c], [c, a, b]),
            "arrivo": ([a, b, c], [b, a, c]),
            "partenza": ([a, b, c], [b, a, c]),
            "pagamento": ([a, b, c], [b, a, c]),
        }
        for colonna, (asc, desc) in attesi.items():
            for direzione, ordine in (("asc", asc), ("desc", desc)):
                with self.subTest(colonna=colonna, direzione=direzione):
                    risultati = self.ricerca(stato="tutti", ordina=colonna, direzione=direzione)
                    self.assertEqual([r.partecipante.id for r in risultati], ordine)

    def test_parametri_non_validi_non_diventano_filtri_vuoti(self):
        for parametri in (
            {"stato": "inesistente"}, {"pagamento": "inesistente"},
            {"arrivo_da": "2027-02-30"}, {"arrivo_da": "2027-08-03", "arrivo_a": "2027-08-01"},
            {"eta_da": "-1"}, {"eta_da": "30", "eta_a": "18"}, {"ordina": "prezzo"},
        ):
            with self.subTest(parametri=parametri), self.assertRaises(FiltriNonValidi):
                FiltriRicerca.da_parametri(parametri)

    def test_dashboard_mostra_solo_corrispondenze_e_mantiene_azioni(self):
        pagina = esegui_senza_rete(main.dashboard_ricerca(
            self.richiesta("operatore-fittizio", {"partecipante": "bea", "referente": "ada"}), self.db,
        ))
        html = pagina.body.decode()
        self.assertIn("Bea Esempio", html)
        self.assertNotIn("Carlo Esempio", html)
        self.assertNotIn("Dora Inventata", html)
        self.assertNotIn("Elda Storica", html)
        self.assertIn(f"/modifica-iscrizione/{self.prima.id}", html)
        self.assertNotIn(f"#{self.prima.famiglia_id}", html)
        self.assertIn('name="partecipante" value="bea"', html)
        self.assertIn('name="referente" value="ada"', html)
        self.assertIn('name="ordinamento" value="arrivo:asc"', html)
        self.assertIn('name="ordina"', html)
        self.assertIn('name="direzione"', html)
        self.assertIn('name="viewport"', html)
        self.assertIn("table-responsive", html)

    def test_storico_ricerca_richiede_admin_attivo_e_resta_in_sola_lettura(self):
        pagina = esegui_senza_rete(main.edizioni_storico_ricerca(
            self.chiusa_id, self.richiesta("admin-fittizio", {"partecipante": "elda"}), self.db,
        ))
        html = pagina.body.decode()
        self.assertIn("Elda Storica", html)
        self.assertNotRegex(html, r"<small>#\d+")
        self.assertNotIn("Bea Esempio", html)
        self.assertNotIn("/modifica-iscrizione/", html)
        self.assertNotIn("/ricalcola-prezzo/", html)
        for username in ("operatore-fittizio", "revocato-fittizio"):
            with self.subTest(username=username), self.assertRaises(HTTPException) as errore:
                esegui_senza_rete(main.edizioni_storico_ricerca(
                    self.chiusa_id, self.richiesta(username, {"partecipante": "elda"}), self.db,
                ))
            self.assertEqual(errore.exception.status_code, 403)
        risposta = esegui_senza_rete(main.edizioni_storico_ricerca(self.chiusa_id, self.richiesta(), self.db))
        self.assertEqual(risposta.status_code, 303)
        with self.assertRaises(HTTPException) as errore:
            esegui_senza_rete(main.edizioni_storico_ricerca(
                self.attiva_id, self.richiesta("admin-fittizio"), self.db,
            ))
        self.assertEqual(errore.exception.status_code, 404)

    def test_modifica_mostra_referente_senza_numero_famiglia(self):
        pagina = main.modifica_iscrizione_form(
            self.prima.id, self.richiesta("operatore-fittizio"), self.db,
        )
        html = pagina.body.decode()
        self.assertIn("referente: Ada Esempio", html)
        self.assertNotIn(f"famiglia #{self.prima.famiglia_id}", html)
        self.assertIn(f'action="/modifica-iscrizione/{self.prima.id}"', html)

    def test_modifica_e_preferenze_non_accessibili_a_operatore_revocato(self):
        richiesta = self.richiesta("revocato-fittizio")
        for route in (main.modifica_iscrizione_form, main.modifica_iscrizione_submit):
            with self.subTest(route=route.__name__), self.assertRaises(HTTPException) as errore:
                if route == main.modifica_iscrizione_form:
                    route(self.prima.id, richiesta, self.db)
                else:
                    route(self.prima.id, richiesta, fascia_prezzo="Altro", db=self.db)
            self.assertEqual(errore.exception.status_code, 403)

    def test_dashboard_senza_autenticazione_non_espone_risultati(self):
        risposta = esegui_senza_rete(main.dashboard_ricerca(self.richiesta(), self.db))
        self.assertEqual(risposta.status_code, 303)

    def test_selezione_pernottanti_segnala_date_e_anagrafica(self):
        self.prima.luogo_nascita = "Città inventata"
        self.prima.notti_calcolate = None
        self.terza.data_arrivo = date(2027, 8, 2)
        self.terza.data_partenza = date(2027, 8, 3)
        self.db.add_all([
            Partecipante(famiglia=self.prima.famiglia, nome="Pari", cognome="Esempio",
                         data_arrivo=date(2027, 8, 2), data_partenza=date(2027, 8, 2)),
            Partecipante(famiglia=self.prima.famiglia, nome="Invertita", cognome="Esempio",
                         data_arrivo=date(2027, 8, 3), data_partenza=date(2027, 8, 2)),
            Partecipante(famiglia=self.prima.famiglia, nome="Mancante", cognome="Esempio"),
        ])
        self.db.commit()
        selezione = seleziona_pernottanti(self.ricerca(stato="tutti"))
        self.assertEqual({r.partecipante.id for r in selezione.persone}, {self.prima.id, self.terza.id})
        self.assertEqual(selezione.date_da_verificare, 2)
        self.assertEqual(selezione.anagrafiche_incomplete, 1)

    def test_download_completo_e_filtrato_contenuto_e_formule(self):
        self.prima.nome = "=1+1"
        self.prima.luogo_nascita = "+Città inventata"
        self.terza.data_arrivo = date(2027, 8, 2)
        self.terza.data_partenza = date(2027, 8, 3)
        self.terza.luogo_nascita = "  "
        self.db.commit()
        for ambito, filtri, attesi in (
            ("completo", {"partecipante": "nessuno"}, ["=1+1", "Dora"]),
            ("filtrato", {"partecipante": "=1+1"}, ["=1+1"]),
        ):
            with self.subTest(ambito=ambito):
                risposta = esegui_senza_rete(main.dashboard_pernottanti(
                    self.richiesta("operatore-fittizio", {"ambito": ambito, **filtri}), self.db,
                ))
                self.assertEqual(risposta.status_code, 200)
                self.assertEqual(risposta.headers["cache-control"], "no-store")
                foglio = load_workbook(BytesIO(risposta.body)).active
                self.assertEqual([c.value for c in foglio[1]], ["Nome", "Cognome", "Data di nascita", "Luogo di nascita"])
                self.assertEqual([r[0].value for r in list(foglio.rows)[1:]], attesi)
                self.assertEqual(foglio["A2"].data_type, "s")
                self.assertEqual(foglio["D2"].value, "+Città inventata")
                self.assertEqual(foglio["D2"].data_type, "s")
                self.assertEqual(foglio["C2"].value.date(), date(2000, 8, 2))
                if ambito == "completo":
                    self.assertIsNone(foglio["C3"].value)
                    self.assertIsNone(foglio["D3"].value)

    def test_download_permessi_e_parametri_non_validi(self):
        risposta = esegui_senza_rete(main.dashboard_pernottanti(self.richiesta(), self.db))
        self.assertEqual(risposta.status_code, 303)
        for username in ("operatore-fittizio", "revocato-fittizio"):
            with self.subTest(username=username), self.assertRaises(HTTPException) as errore:
                esegui_senza_rete(main.edizioni_storico_pernottanti(
                    self.chiusa_id, self.richiesta(username, {"ambito": "completo"}), self.db,
                ))
            self.assertEqual(errore.exception.status_code, 403)
        risposta = esegui_senza_rete(main.edizioni_storico_pernottanti(
            self.chiusa_id, self.richiesta(), self.db,
        ))
        self.assertEqual(risposta.status_code, 303)
        with self.assertRaises(HTTPException) as errore:
            esegui_senza_rete(main.edizioni_storico_pernottanti(
                self.attiva_id, self.richiesta("admin-fittizio", {"ambito": "completo"}), self.db,
            ))
        self.assertEqual(errore.exception.status_code, 404)
        for dati in ({"ambito": "errato"}, {"ambito": "filtrato", "eta_da": "-1"}):
            with self.subTest(dati=dati), self.assertRaises(HTTPException) as errore:
                esegui_senza_rete(main.dashboard_pernottanti(self.richiesta("operatore-fittizio", dati), self.db))
            self.assertEqual(errore.exception.status_code, 422)

    def test_download_storico_separa_edizioni(self):
        storico = self.db.query(Partecipante).filter_by(nome="Elda").one()
        storico.data_arrivo, storico.data_partenza = date(2026, 8, 1), date(2026, 8, 2)
        self.db.commit()
        risposta = esegui_senza_rete(main.edizioni_storico_pernottanti(
            self.chiusa_id, self.richiesta("admin-fittizio", {"ambito": "completo"}), self.db,
        ))
        foglio = load_workbook(BytesIO(risposta.body)).active
        self.assertEqual([r[0].value for r in list(foglio.rows)[1:]], ["Elda"])

    def test_pagine_mostrano_conteggi_e_filtri_applicati_per_i_download(self):
        pagina = esegui_senza_rete(main.dashboard_ricerca(
            self.richiesta("operatore-fittizio", {"partecipante": "bea", "arrivo_da": "2027-08-01"}),
            self.db,
        ))
        html = pagina.body.decode()
        self.assertIn("Tutta l’edizione:</strong> 1 pernottanti;", html)
        self.assertIn("Risultati dei filtri applicati:</strong> 1 pernottanti;", html)
        self.assertIn("1 con date mancanti o incoerenti", html)
        self.assertIn("1 inclusi con data o luogo di nascita mancanti", html)
        self.assertIn('action="/dashboard/pernottanti"', html)
        self.assertIn('name="arrivo_da" value="2027-08-01"', html)
        self.assertIn("non è una comunicazione alle autorità", html)
        pagina_storico = main.edizioni_storico(
            self.chiusa_id, self.richiesta("admin-fittizio"), self.db,
        )
        self.assertIn(f'action="/edizioni/{self.chiusa_id}/storico/pernottanti"', pagina_storico.body.decode())

    def test_richiesta_non_valida_non_mostra_elenco_non_filtrato(self):
        with self.assertRaises(HTTPException) as errore:
            esegui_senza_rete(main.dashboard_ricerca(
                self.richiesta("operatore-fittizio", {"arrivo_da": "2027-13-45"}), self.db,
            ))
        self.assertEqual(errore.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
