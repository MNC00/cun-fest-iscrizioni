import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from scripts.prepara_accoglienza import prepara


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.link = None
        self.noscript = False

    def handle_starttag(self, tag, attrs):
        attributi = dict(attrs)
        if tag == "a" and attributi.get("id") == "link-app":
            self.link = attributi.get("href")
        if tag == "noscript":
            self.noscript = True


class AccoglienzaTests(unittest.TestCase):
    def test_pagina_preparata_con_link_diretto_e_risorse_locali(self):
        with tempfile.TemporaryDirectory() as cartella:
            destinazione = Path(cartella) / "sito"
            prepara("https://app.esempio.invalid/", destinazione)
            pagina = Pagina()
            pagina.feed((destinazione / "index.html").read_text(encoding="utf-8"))
            self.assertEqual(pagina.link, "https://app.esempio.invalid/")
            self.assertTrue(pagina.noscript)
            for nome in ("stile.css", "avvio.js", "logo-cun-blu.png", "logo-pgstimm.jpg"):
                self.assertTrue((destinazione / nome).is_file())

    def test_configurazione_non_valida_non_genera_un_sito(self):
        with tempfile.TemporaryDirectory() as cartella:
            destinazione = Path(cartella) / "sito"
            for url in ("", "http://esempio.invalid", "https://utente@esempio.invalid", "https://esempio.invalid/percorso"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    prepara(url, destinazione)
                self.assertFalse(destinazione.exists())


if __name__ == "__main__":
    unittest.main()
