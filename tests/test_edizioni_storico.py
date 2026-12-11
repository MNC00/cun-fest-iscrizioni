import unittest

from fastapi import HTTPException, Request
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import main
from app.auth import SESSION_COOKIE_NAME, create_session_token
from app.models import Edizione, Famiglia, Operatore, Pagamento, Partecipante, RicevutaPagamento


def richiesta(username=None):
    headers = []
    if username:
        token = create_session_token(username, is_admin=True)
        headers.append((b"cookie", f"{SESSION_COOKIE_NAME}={token}".encode()))
    return Request({
        "type": "http", "method": "GET", "path": "/edizioni", "raw_path": b"/edizioni",
        "query_string": b"", "scheme": "http", "server": ("test", 80),
        "headers": headers, "router": main.app.router, "app": main.app,
    })


class StoricoEdizioniTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

        @event.listens_for(self.engine, "connect")
        def abilita_vincoli(connessione, _):
            connessione.execute("PRAGMA foreign_keys=ON")

        for modello in (Edizione, Famiglia, Partecipante, Pagamento, RicevutaPagamento, Operatore):
            modello.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.addCleanup(self.engine.dispose)
        self.addCleanup(self.db.close)
        self.chiusa = Edizione(anno=2026, stato="chiusa")
        self.altra = Edizione(anno=2025, stato="chiusa")
        self.attiva = Edizione(anno=2027, stato="attiva")
        for edizione, nome in ((self.chiusa, "Storico"), (self.altra, "Diverso"), (self.attiva, "Attuale")):
            famiglia = Famiglia(
                edizione=edizione, referente_nome=nome, referente_cognome="Esempio",
                email=f"{nome.lower()}@example.org",
            )
            partecipante = Partecipante(famiglia=famiglia, nome=nome, cognome="Esempio", prezzo_netto=42)
            self.db.add(Pagamento(partecipante=partecipante, importo_dovuto=42, importo_pagato=12, stato="Parzialmente_pagato"))
            if edizione is self.chiusa:
                self.db.add(RicevutaPagamento(
                    famiglia=famiglia, nome_file_originale="documento-fittizio.pdf",
                    storage_path="percorso-fittizio", drive_file_id="drive-fittizio",
                ))
        self.db.add_all([
            Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
            Operatore(username="operatore-fittizio", password_hash="fittizio", attivo=True, is_admin=False),
            Operatore(username="revocato-fittizio", password_hash="fittizio", attivo=False, is_admin=True),
        ])
        self.db.commit()

    def test_storico_separato_sola_lettura_senza_ricevute(self):
        pagina = main.edizioni_storico(self.chiusa.id, richiesta("admin-fittizio"), self.db)
        html = pagina.body.decode()
        self.assertIn("Storico Esempio", html)
        self.assertIn("42.00", html)
        self.assertIn("12.00", html)
        self.assertIn("Parzialmente pagato", html)
        for escluso in ("Diverso Esempio", "Attuale Esempio", "documento-fittizio.pdf",
                        "percorso-fittizio", "drive-fittizio", "/ricevute/", "/modifica-iscrizione/", "/ricalcola-prezzo/"):
            self.assertNotIn(escluso, html)
        self.assertIn(f"/edizioni/{self.chiusa.id}/storico",
                      main.edizioni_pagina(richiesta("admin-fittizio"), bozza=None, db=self.db).body.decode())

    def test_accesso_richiede_amministratore_attivo_e_edizione_chiusa(self):
        risposta = main.edizioni_storico(self.chiusa.id, richiesta(), self.db)
        self.assertEqual(risposta.status_code, 303)
        for username in ("operatore-fittizio", "revocato-fittizio"):
            with self.subTest(username=username), self.assertRaises(HTTPException) as errore:
                main.edizioni_storico(self.chiusa.id, richiesta(username), self.db)
            self.assertEqual(errore.exception.status_code, 403)
        with self.assertRaises(HTTPException) as errore:
            main.edizioni_storico(self.attiva.id, richiesta("admin-fittizio"), self.db)
        self.assertEqual(errore.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
