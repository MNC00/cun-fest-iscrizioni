import base64
import json
import os
import unittest
import httpx
from email import message_from_bytes
from unittest.mock import Mock, patch

from app.drive_service import (
    DriveServiceError,
    carica_ricevuta_drive,
    crea_cartella_ricevute,
    normalizza_id_cartella,
)
from app.email_service import (
    EmailNonInviataError,
    EmailServiceError,
    GOOGLE_TOKEN_URL,
    costruisci_email_conferma_nucleo,
    invia_conferma_nucleo,
)


def contesto(nome: str, prezzo: float | None) -> dict:
    return {
        "nome": nome,
        "anno": 2026,
        "hasPrezzo": prezzo is not None,
        "isSoloPranzo": False,
        "dataArrivoFormattata": "sabato 1 agosto 2026",
        "pastoArrivo": "Cena",
        "dataPartenzaFormattata": "domenica 2 agosto 2026",
        "pastoPartenza": "Pranzo",
        "prezzo": prezzo,
        "linkAnnullamento": None,
        "linkRicevute": None,
    }


class EmailConfirmationTests(unittest.TestCase):
    def test_errori_prima_dell_invio_non_contattano_gmail(self):
        for variabili, contesti in (
            ({}, [contesto("Anna", 120)]),
            ({"GMAIL_SENDER_EMAIL": "mittente@example.org"}, [contesto("Anna", 120)]),
            ({}, [{}]),
        ):
            with (
                self.subTest(variabili=tuple(variabili), contesti=contesti),
                patch.dict(os.environ, variabili, clear=True),
                patch("app.email_service.httpx.post") as post,
                self.assertRaises(EmailNonInviataError),
            ):
                invia_conferma_nucleo("famiglia@example.org", contesti)
            post.assert_not_called()

    def test_errori_autenticazione_non_avviano_richiesta_di_invio(self):
        ambiente = {
            "GMAIL_SENDER_EMAIL": "mittente@example.org", "GMAIL_CLIENT_ID": "id-fittizio",
            "GMAIL_CLIENT_SECRET": "segreto-fittizio", "GMAIL_REFRESH_TOKEN": "refresh-fittizio",
        }
        for risposta in (
            httpx.Response(400, json={"error": "invalid_grant", "dettaglio": "dato-riservato-fittizio"}),
            httpx.Response(200, text="non-json"),
            httpx.Response(200, json={}),
            httpx.Response(200, json=[]),
            httpx.ConnectError("rete-fittizia"),
        ):
            with (
                self.subTest(risposta=type(risposta).__name__),
                patch.dict(os.environ, ambiente, clear=True),
                patch("app.email_service.httpx.post") as post,
            ):
                if isinstance(risposta, Exception):
                    post.side_effect = risposta
                else:
                    post.return_value = risposta
                with self.assertRaises(EmailNonInviataError) as errore:
                    invia_conferma_nucleo("famiglia@example.org", [contesto("Anna", 120)])
                self.assertNotIn("dato-riservato-fittizio", str(errore.exception))
                post.assert_called_once()
                self.assertEqual(post.call_args.args[0], GOOGLE_TOKEN_URL)

    def test_timeout_e_risposte_negative_restano_prudentemente_incerti(self):
        for risposta in (
            httpx.ReadTimeout("timeout-fittizio"),
            httpx.Response(503, text="dato-riservato-fittizio"),
            httpx.Response(403, text="dato-riservato-fittizio"),
            httpx.Response(302),
            httpx.Response(200, text="non-json"),
            httpx.Response(200, json={}),
            httpx.Response(200, json=[]),
        ):
            with (
                self.subTest(risposta=type(risposta).__name__),
                patch.dict(os.environ, {"GMAIL_SENDER_EMAIL": "mittente@example.org"}, clear=True),
                patch("app.email_service._ottieni_access_token", return_value="token-fittizio"),
                patch("app.email_service.httpx.post") as post,
            ):
                if isinstance(risposta, Exception):
                    post.side_effect = risposta
                else:
                    post.return_value = risposta
                with self.assertRaises(EmailServiceError) as errore:
                    invia_conferma_nucleo("famiglia@example.org", [contesto("Anna", 120)])
                self.assertNotIsInstance(errore.exception, EmailNonInviataError)
                self.assertNotIn("dato-riservato-fittizio", str(errore.exception))
                post.assert_called_once()

    def test_errore_mime_precede_la_richiesta_di_invio(self):
        with (
            patch.dict(os.environ, {"GMAIL_SENDER_EMAIL": "mittente@example.org"}, clear=True),
            patch("app.email_service._ottieni_access_token", return_value="token-fittizio"),
            patch("app.email_service.MIMEMultipart", side_effect=ValueError("errore-fittizio")),
            patch("app.email_service.httpx.post") as post,
            self.assertRaises(EmailNonInviataError),
        ):
            invia_conferma_nucleo("famiglia@example.org", [contesto("Anna", 120)])
        post.assert_not_called()

    def test_family_confirmation_contains_every_participant_and_price(self):
        messaggio = costruisci_email_conferma_nucleo(
            [contesto("Anna", 120), contesto("Luca", 85)]
        )

        self.assertEqual(messaggio["html"].count("<h3>"), 2)
        self.assertIn("€120.00", messaggio["html"])
        self.assertIn("€85.00", messaggio["html"])
        self.assertIn("Anna", messaggio["testo"])
        self.assertIn("Luca", messaggio["testo"])

    def test_unavailable_price_has_actionable_guidance(self):
        messaggio = costruisci_email_conferma_nucleo([contesto("Anna", None)])

        self.assertIn("Verifica date ed eventi selezionati", messaggio["html"])
        self.assertNotIn("comunicati i prezzi", messaggio["html"])

    @patch("app.email_service.invia_email")
    def test_family_confirmation_sends_one_message(self, invia_email):
        invia_conferma_nucleo("famiglia@example.org", [contesto("Anna", 120), contesto("Luca", 85)])

        invia_email.assert_called_once()
        self.assertEqual(invia_email.call_args.args[0], "famiglia@example.org")

    def test_family_confirmation_includes_technical_reference(self):
        risposta = Mock(status_code=200)
        risposta.json.return_value = {"id": "messaggio-fittizio"}
        with (
            patch.dict(os.environ, {"GMAIL_SENDER_EMAIL": "mittente@example.org"}),
            patch("app.email_service._ottieni_access_token", return_value="token-fittizio"),
            patch("app.email_service.httpx.post", return_value=risposta) as post,
        ):
            invia_conferma_nucleo(
                "famiglia@example.org", [contesto("Anna", 120)],
                riferimento_tecnico="riferimento-fittizio",
            )
        raw = post.call_args.kwargs["json"]["raw"]
        messaggio = message_from_bytes(base64.urlsafe_b64decode(raw))
        self.assertEqual(messaggio["Message-ID"], "<riferimento-fittizio@cunfest.invalid>")


class DriveServiceTests(unittest.TestCase):
    def test_shared_folder_url_normalizes_to_id(self):
        self.assertEqual(
            normalizza_id_cartella("https://drive.google.com/drive/folders/folder_123?usp=sharing"),
            "folder_123",
        )

    def test_plain_folder_id_is_accepted(self):
        self.assertEqual(normalizza_id_cartella("folder_123-abc"), "folder_123-abc")

    def test_invalid_folder_value_is_rejected(self):
        with self.assertRaises(DriveServiceError):
            normalizza_id_cartella("not a valid folder id")

    def test_upload_targets_configured_folder_and_returns_file_id(self):
        risposta = Mock(status_code=200)
        risposta.json.return_value = {"id": "drive-file-123"}
        with (
            patch.dict(os.environ, {"GOOGLE_DRIVE_FOLDER_ID": "folder-123"}),
            patch("app.drive_service._access_token", return_value="access-token"),
            patch("app.drive_service.httpx.post", return_value=risposta) as post,
        ):
            file_id = carica_ricevuta_drive("ricevuta.pdf", b"pdf-bytes", "application/pdf")

        self.assertEqual(file_id, "drive-file-123")
        metadata = json.loads(post.call_args.kwargs["files"]["metadata"][1])
        self.assertEqual(metadata["parents"], ["folder-123"])
        self.assertEqual(post.call_args.kwargs["files"]["file"][1], b"pdf-bytes")

    def test_upload_requires_folder_configuration(self):
        with patch.dict(os.environ, {}, clear=True), patch("app.drive_service._access_token") as token:
            with self.assertRaises(DriveServiceError):
                carica_ricevuta_drive("ricevuta.pdf", b"pdf-bytes", "application/pdf")

        token.assert_not_called()

    def test_upload_uses_selected_folder_before_environment_default(self):
        risposta = Mock(status_code=200)
        risposta.json.return_value = {"id": "drive-file-123"}
        with (
            patch.dict(os.environ, {"GOOGLE_DRIVE_FOLDER_ID": "environment-folder"}),
            patch("app.drive_service._access_token", return_value="access-token"),
            patch("app.drive_service.httpx.post", return_value=risposta) as post,
        ):
            carica_ricevuta_drive(
                "ricevuta.pdf", b"pdf-bytes", "application/pdf", folder_id="selected-folder",
                riferimento_tecnico="riferimento-fittizio",
            )

        metadata = json.loads(post.call_args.kwargs["files"]["metadata"][1])
        self.assertEqual(metadata["parents"], ["selected-folder"])
        self.assertEqual(metadata["appProperties"]["riferimentoTecnico"], "riferimento-fittizio")

    def test_folder_creation_reports_google_forbidden_reason(self):
        risposta = Mock(status_code=403)
        risposta.json.return_value = {
            "error": {"message": "Google Drive API has not been used in this project."}
        }
        with (
            patch("app.drive_service._access_token", return_value="access-token"),
            patch("app.drive_service.httpx.post", return_value=risposta),
        ):
            with self.assertRaisesRegex(DriveServiceError, "Google Drive API has not been used"):
                crea_cartella_ricevute()


if __name__ == "__main__":
    unittest.main()