import json
import os
import unittest
from unittest.mock import patch

from app.database import engine
from app.main import app


def richiesta_asgi(path, headers=()):
    messaggi = []
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": list(headers),
        "server": ("esempio.invalid", 443),
        "client": ("127.0.0.1", 1234),
    }

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(messaggio):
        messaggi.append(messaggio)

    richiesta = app(scope, receive, send)
    try:
        richiesta.send(None)
    except StopIteration:
        pass
    else:
        richiesta.close()
        raise AssertionError("La richiesta ASGI richiede operazioni non simulate")
    return messaggi


class StatoAvvioTests(unittest.TestCase):
    def test_risposta_riconoscibile_senza_database(self):
        with patch.object(engine, "connect", side_effect=AssertionError("Accesso al database")):
            messaggi = richiesta_asgi("/stato-avvio")

        self.assertEqual(messaggi[0]["status"], 200)
        self.assertEqual(dict(messaggi[0]["headers"])[b"cache-control"], b"no-store")
        self.assertEqual(
            json.loads(messaggi[1]["body"]),
            {"servizio": "cun-fest-iscrizioni", "stato": "pronto"},
        )

    def test_cors_consentito_solo_all_origine_configurata(self):
        origine = "https://accoglienza.esempio.invalid"
        with patch.dict(os.environ, {"ORIGINE_ACCOGLIENZA": origine}):
            for richiedente, consentita in (
                (origine, True),
                ("https://altro.esempio.invalid", False),
            ):
                with self.subTest(richiedente=richiedente):
                    messaggi = richiesta_asgi("/stato-avvio", [(b"origin", richiedente.encode())])
                    headers = dict(messaggi[0]["headers"])
                    self.assertEqual(headers[b"vary"], b"Origin")
                    self.assertNotIn(b"access-control-allow-credentials", headers)
                    self.assertEqual(headers.get(b"access-control-allow-origin"), origine.encode() if consentita else None)

            altra_rotta = richiesta_asgi("/inesistente", [(b"origin", origine.encode())])
            self.assertNotIn(b"access-control-allow-origin", dict(altra_rotta[0]["headers"]))

    def test_cors_disabilitato_se_non_configurato_e_errore_per_configurazione_invalida(self):
        with patch.dict(os.environ, {"ORIGINE_ACCOGLIENZA": ""}):
            messaggi = richiesta_asgi("/stato-avvio", [(b"origin", b"https://accoglienza.esempio.invalid")])
            self.assertNotIn(b"access-control-allow-origin", dict(messaggi[0]["headers"]))
        for origine in ("*", "http://esempio.invalid", "https://esempio.invalid/percorso", "https://utente@esempio.invalid", "https://esempio.invalid?"):
            with self.subTest(origine=origine), patch.dict(os.environ, {"ORIGINE_ACCOGLIENZA": origine}):
                with self.assertRaisesRegex(RuntimeError, "ORIGINE_ACCOGLIENZA"):
                    richiesta_asgi("/stato-avvio")


if __name__ == "__main__":
    unittest.main()
