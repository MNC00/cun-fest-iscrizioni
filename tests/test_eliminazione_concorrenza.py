import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.eliminazione_edizioni import (
    CancellazioneNonDisponibileError, esegui_cancellazione, prepara_cancellazione,
)
from app.models import Edizione, Famiglia, Operatore, RicevutaPagamento


PORTA_TEST = os.environ.get("CUN_TEST_POSTGRES_PORT")


@unittest.skipUnless(PORTA_TEST, "PostgreSQL temporaneo non configurato")
class CancellazioneConcorrentePostgresTests(unittest.TestCase):
    def test_due_richieste_non_eliminano_due_volte(self):
        porta = int(PORTA_TEST)
        if not 1 <= porta <= 65535:
            self.fail("Porta del database di test non valida")
        engine = create_engine(
            f"postgresql+psycopg2://cun_test:solo-dati-inventati@127.0.0.1:{porta}/cun_test",
            connect_args={"connect_timeout": 5, "sslmode": "disable"},
        )
        self.addCleanup(engine.dispose)
        with Session(engine) as db:
            self.assertEqual(db.query(Edizione).count(), 0, "Il database di prova deve essere vuoto")
            chiusa = Edizione(anno=2026, stato="chiusa")
            altra = Edizione(anno=2027, stato="attiva")
            famiglia = Famiglia(
                edizione=chiusa, referente_nome="Ada", referente_cognome="Esempio", email="ada@example.org",
            )
            db.add_all([
                altra,
                RicevutaPagamento(
                    famiglia=famiglia, nome_file_originale="fittizio.pdf",
                    storage_path="cartella-fittizia/file-fittizio.pdf",
                ),
                Operatore(username="admin-fittizio", password_hash="fittizio", attivo=True, is_admin=True),
            ])
            db.commit()
            edizione_id, altra_id = chiusa.id, altra.id

        avviato = threading.Event()
        rilascia = threading.Event()
        chiamate = []

        def elimina_simulato(percorso, configurazione):
            chiamate.append(percorso)
            avviato.set()
            if not rilascia.wait(timeout=20):
                raise TimeoutError("La seconda richiesta non è terminata")

        def esegui():
            with Session(engine) as db:
                try:
                    return esegui_cancellazione(db, edizione_id, "admin-fittizio")
                except CancellazioneNonDisponibileError:
                    db.rollback()
                    return False

        with (
            patch("app.eliminazione_edizioni.verifica_storage_edizione", return_value="configurazione-fittizia"),
            patch("app.eliminazione_edizioni.elimina_file_edizione", side_effect=elimina_simulato),
        ):
            with Session(engine) as db:
                prepara_cancellazione(db, edizione_id, "admin-fittizio")
            with ThreadPoolExecutor(max_workers=2) as executor:
                prima = executor.submit(esegui)
                try:
                    self.assertTrue(avviato.wait(timeout=20))
                    seconda = executor.submit(esegui)
                    self.assertFalse(seconda.result(timeout=20))
                finally:
                    rilascia.set()
                self.assertTrue(prima.result(timeout=20))

        self.assertEqual(chiamate, ["cartella-fittizia/file-fittizio.pdf"])
        with Session(engine) as db:
            self.assertIsNone(db.get(Edizione, edizione_id))
            self.assertIsNotNone(db.get(Edizione, altra_id))


if __name__ == "__main__":
    unittest.main()
