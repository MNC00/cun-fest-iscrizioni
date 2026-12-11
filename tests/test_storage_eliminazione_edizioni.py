import os
import unittest
from unittest.mock import patch

import httpx

from app.storage_service import StorageServiceError, elimina_file_edizione, verifica_storage_edizione


def risposta(status, dati):
    return httpx.Response(status, json=dati, request=httpx.Request("GET", "https://esempio.invalid"))


class StorageEliminazioneEdizioniTests(unittest.TestCase):
    def setUp(self):
        ambiente = patch.dict(os.environ, {
            "SUPABASE_URL": "https://esempio.invalid",
            "SUPABASE_SERVICE_ROLE_KEY": "chiave-fittizia",
            "SUPABASE_STORAGE_BUCKET": "bucket-fittizio",
        }, clear=True)
        ambiente.start()
        self.addCleanup(ambiente.stop)

    def test_solo_stato_esplicito_disabled_e_bucket_corretto_sono_accettati(self):
        with patch("app.storage_service.httpx.get") as get:
            get.return_value = risposta(200, {"id": "bucket-fittizio", "versioning_status": "DISABLED"})
            riferimento = verifica_storage_edizione()
            self.assertEqual(len(riferimento), 64)
            for dati in (
                {"id": "bucket-fittizio", "versioning_status": "ENABLED"},
                {"id": "bucket-fittizio", "versioning_status": "SUSPENDED"},
                {"id": "bucket-fittizio"},
                {"id": "altro", "versioning_status": "DISABLED"},
            ):
                get.return_value = risposta(200, dati)
                with self.subTest(dati=dati), self.assertRaises(StorageServiceError):
                    verifica_storage_edizione()
            get.return_value = risposta(404, {"code": "NoSuchBucket"})
            with self.assertRaises(StorageServiceError):
                verifica_storage_edizione()
            get.side_effect = httpx.ConnectError("errore simulato")
            with self.assertRaises(StorageServiceError):
                verifica_storage_edizione()

    def test_eliminazione_richiede_configurazione_verificata_e_risposta_esplicita(self):
        with patch("app.storage_service.httpx.get") as get, patch("app.storage_service.httpx.delete") as delete:
            get.return_value = risposta(200, {"id": "bucket-fittizio", "versioning_status": "DISABLED"})
            riferimento = verifica_storage_edizione()
            delete.return_value = risposta(200, {"message": "Successfully deleted"})
            elimina_file_edizione("cartella/file-fittizio.pdf", riferimento)
            delete.assert_called_once()

            for stato, dati in (
                (404, {"code": "NoSuchKey"}),
                (404, {"code": "NoSuchBucket"}),
                (404, {}),
                (200, {}),
                (500, {"message": "errore simulato"}),
            ):
                delete.return_value = risposta(stato, dati)
                with self.subTest(stato=stato, dati=dati), self.assertRaises(StorageServiceError):
                    elimina_file_edizione("cartella/file-fittizio.pdf", riferimento)
            delete.side_effect = httpx.ReadTimeout("timeout simulato")
            with self.assertRaises(StorageServiceError):
                elimina_file_edizione("cartella/file-fittizio.pdf", riferimento)

    def test_configurazione_cambiata_blocca_la_richiesta_distruttiva(self):
        with patch("app.storage_service.httpx.get") as get, patch("app.storage_service.httpx.delete") as delete:
            get.return_value = risposta(200, {"id": "bucket-fittizio", "versioning_status": "DISABLED"})
            with self.assertRaises(StorageServiceError):
                elimina_file_edizione("cartella/file-fittizio.pdf", "impronta-diversa")
            delete.assert_not_called()
            get.return_value = risposta(200, {"id": "bucket-fittizio", "versioning_status": "ENABLED"})
            with self.assertRaises(StorageServiceError):
                elimina_file_edizione("cartella/file-fittizio.pdf", "impronta-diversa")
            delete.assert_not_called()

    def test_configurazione_cambiata_dopo_la_verifica_blocca_la_cancellazione(self):
        iniziale = ("https://esempio.invalid", "chiave-fittizia", "bucket-fittizio")
        cambiata = ("https://altro.invalid", "chiave-fittizia", "bucket-fittizio")
        with patch("app.storage_service.httpx.get") as get:
            get.return_value = risposta(200, {"id": "bucket-fittizio", "versioning_status": "DISABLED"})
            riferimento = verifica_storage_edizione()
            with (
                patch("app.storage_service._config", side_effect=[iniziale, cambiata]),
                patch("app.storage_service.httpx.delete") as delete,
            ):
                with self.assertRaises(StorageServiceError):
                    elimina_file_edizione("cartella/file-fittizio.pdf", riferimento)
                delete.assert_not_called()


if __name__ == "__main__":
    unittest.main()
