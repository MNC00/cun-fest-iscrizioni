import unittest
from pathlib import Path
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape


MESSAGGIO_REPORT_VUOTO = "Nessun dato disponibile per il report con il filtro selezionato."


class ReportPastiTemplateTests(unittest.TestCase):
    def render_report(self, righe):
        templates = Path(__file__).resolve().parents[1] / "templates"
        environment = Environment(
            loader=FileSystemLoader(templates),
            autoescape=select_autoescape(("html",)),
            undefined=StrictUndefined,
        )
        return environment.get_template("report_pasti.html").render(
            title="Report pasti",
            username="operatore-fittizio",
            request=SimpleNamespace(url=SimpleNamespace(path="/report-pasti")),
            url_for=lambda name, path: path,
            is_admin_operatore=lambda request: False,
            TIPI_EVENTO_LABELS={},
            evento_corrente="tutti",
            bosco_domenica=None,
            righe=righe,
        )

    def test_report_senza_righe_mostra_il_messaggio_concordato(self):
        html = self.render_report([])

        self.assertIn(MESSAGGIO_REPORT_VUOTO, html)

    def test_report_con_righe_non_mostra_il_messaggio_di_report_vuoto(self):
        html = self.render_report(
            [{"data": "2026-08-01", "colazioni": 1, "pranzi": 2, "cene": 3}]
        )

        self.assertNotIn(MESSAGGIO_REPORT_VUOTO, html)
        self.assertIn("2026-08-01", html)


if __name__ == "__main__":
    unittest.main()
