import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment

from scripts.prepara_accoglienza import prepara


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.url_app = None
        self.link_diretto = False
        self.noscript = False
        self.favicon = None

    def handle_starttag(self, tag, attrs):
        attributi = dict(attrs)
        if tag == "main" and attributi.get("id") == "accoglienza":
            self.url_app = attributi.get("data-url-app")
        if tag == "a" and attributi.get("id") == "link-app":
            self.link_diretto = True
        if tag == "link" and attributi.get("rel") == "icon":
            self.favicon = attributi.get("href")
        if tag == "noscript":
            self.noscript = True


class AccoglienzaTests(unittest.TestCase):
    def test_pagina_preparata_senza_link_diretto_e_con_risorse_locali(self):
        with tempfile.TemporaryDirectory() as cartella:
            destinazione = Path(cartella) / "sito"
            prepara("https://app.esempio.invalid/", destinazione)
            pagina = Pagina()
            pagina.feed((destinazione / "index.html").read_text(encoding="utf-8"))
            self.assertEqual(pagina.url_app, "https://app.esempio.invalid/")
            self.assertFalse(pagina.link_diretto)
            self.assertTrue(pagina.noscript)
            self.assertEqual(pagina.favicon, "logo-cun-blu.png")
            for nome in ("stile.css", "avvio.js", "logo-cun-blu.png", "logo-pgstimm.jpg"):
                self.assertTrue((destinazione / nome).is_file())

    def test_pagine_app_usano_il_logo_cun_come_favicon(self):
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "static" / "img" / "logo-cun-blu.png").is_file())
        pagine = []
        for template in (root / "templates").glob("*.html"):
            contenuto = template.read_text(encoding="utf-8")
            if "<head>" not in contenuto:
                continue
            pagine.append(template)
            testa = contenuto.split("</head>", 1)[0]
            html = Environment().from_string(testa).render(
                title="Test", url_for=lambda nome, path: "/static" + path
            )
            pagina = Pagina()
            pagina.feed(html)
            with self.subTest(template=template.name):
                self.assertEqual(pagina.favicon, "/static/img/logo-cun-blu.png")
        self.assertTrue(pagine)

    def test_configurazione_non_valida_non_genera_un_sito(self):
        with tempfile.TemporaryDirectory() as cartella:
            destinazione = Path(cartella) / "sito"
            for url in ("", "http://esempio.invalid", "https://utente@esempio.invalid", "https://esempio.invalid/percorso"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    prepara(url, destinazione)
                self.assertFalse(destinazione.exists())


if __name__ == "__main__":
    unittest.main()
