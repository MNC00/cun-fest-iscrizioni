import contextlib
import io
import os
import re
import runpy
import subprocess
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from scripts import controllo_stagionale


URL_FITTIZIO = "https://esempio.invalid"
RISPOSTA_OK = b'<!doctype html><html><body><form id="form-iscrizione"></form></body></html>'


class RispostaFittizia(io.BytesIO):
    def __init__(self, corpo=RISPOSTA_OK, status=200, lunghezza=None):
        super().__init__(corpo)
        self.status = status
        self.lunghezza = lunghezza

    def getheader(self, nome):
        return self.lunghezza if nome == "Content-Length" else None


class PaginaTests(unittest.TestCase):
    def test_ingresso_del_processo_richiesta_con_risposta_simulata(self):
        script = Path(controllo_stagionale.__file__)
        with (
            patch("sys.argv", [str(script), "--richiesta", URL_FITTIZIO + "/iscriviti"]),
            patch("urllib.request.build_opener") as crea_opener,
        ):
            crea_opener.return_value.open.return_value = RispostaFittizia()
            with self.assertRaises(SystemExit) as uscita:
                runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(uscita.exception.code, 0)

    def test_la_pagina_legge_i_periodi_senza_scritture(self):
        from app import main

        database = Mock(spec=["query"])
        database.query.return_value.filter.return_value.all.return_value = []
        with patch.object(main.templates, "TemplateResponse"):
            main.form_iscrizione(Mock(), database)
        database.query.assert_called_once_with(main.PeriodoEvento)
        database.query.return_value.filter.return_value.all.assert_called_once_with()

    def test_il_template_effettivo_contiene_il_form_riconosciuto(self):
        template = Path(__file__).resolve().parents[1] / "templates" / "form_iscrizione.html"
        with patch.object(controllo_stagionale, "build_opener") as crea_opener:
            crea_opener.return_value.open.return_value = RispostaFittizia(template.read_bytes())
            self.assertTrue(controllo_stagionale.controlla_pagina(URL_FITTIZIO + "/iscriviti"))

    def test_pagina_valida_e_richiesta_di_sola_lettura(self):
        with patch.object(controllo_stagionale, "build_opener") as crea_opener:
            crea_opener.return_value.open.return_value = RispostaFittizia()
            self.assertTrue(controllo_stagionale.controlla_pagina(URL_FITTIZIO + "/iscriviti"))
        richiesta = crea_opener.return_value.open.call_args.args[0]
        self.assertEqual(richiesta.get_method(), "GET")
        self.assertIsNone(richiesta.data)
        handler = crea_opener.call_args.args[0]
        self.assertIsNone(handler.redirect_request(None, None, 302, "", {}, "https://altro.invalid"))

    def test_risposte_non_valide_non_sono_successi(self):
        risposte = (
            RispostaFittizia(b"<html>Attendere</html>"),
            RispostaFittizia(RISPOSTA_OK, status=500),
            RispostaFittizia(b'<html><form id="form-iscrizione">'),
            RispostaFittizia(RISPOSTA_OK, lunghezza=str(len(RISPOSTA_OK) + 10)),
            RispostaFittizia(RISPOSTA_OK + b"x" * controllo_stagionale.MAX_RISPOSTA),
            RispostaFittizia(b"\xff"),
            HTTPError(URL_FITTIZIO, 302, "redirect", {}, None),
            URLError("errore simulato"),
            TimeoutError("timeout simulato"),
        )
        for risposta in risposte:
            with self.subTest(risposta=type(risposta).__name__), patch.object(
                controllo_stagionale, "build_opener"
            ) as crea_opener:
                if isinstance(risposta, Exception):
                    crea_opener.return_value.open.side_effect = risposta
                else:
                    crea_opener.return_value.open.return_value = risposta
                self.assertFalse(controllo_stagionale.controlla_pagina(URL_FITTIZIO + "/iscriviti"))


class ProgrammazioneTests(unittest.TestCase):
    def test_workflow_espone_conferma_manuale_non_preselezionata(self):
        workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "controllo-stagionale.yml"
        testo = workflow.read_text(encoding="utf-8")
        self.assertRegex(
            testo,
            r"(?s)workflow_dispatch:\s+inputs:\s+conferma_fuori_stagione:"
            r".*?type: boolean\s+required: true\s+default: false",
        )
        self.assertIn(
            "CUN_FEST_CONFERMA_FUORI_STAGIONE: ${{ inputs.conferma_fuori_stagione }}",
            testo,
        )

    def test_programmazione_workflow_per_tutti_i_giorni_di_un_anno_bisestile(self):
        workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "controllo-stagionale.yml"
        testo = workflow.read_text(encoding="utf-8")
        programmi = re.findall(r"- cron: '([^']+)'\s+timezone: (\S+)", testo)
        self.assertEqual(len(programmi), 2)

        def incluso(campo, valore):
            for parte in campo.split(","):
                if parte == "*":
                    return True
                limiti = parte.split("-")
                if int(limiti[0]) <= valore <= int(limiti[-1]):
                    return True
            return False

        giorno = date(2028, 1, 1)
        while giorno.year == 2028:
            orari = []
            for cron, fuso in programmi:
                self.assertEqual(fuso, "Europe/Rome")
                minuto, ore, giorni, mesi, settimana = cron.split()
                self.assertEqual(settimana, "*")
                if incluso(giorni, giorno.day) and incluso(mesi, giorno.month):
                    orari.extend((ora, int(minuto)) for ora in range(24) if incluso(ore, ora))
            attesi = [(8, 17), (14, 17), (20, 17)] if (giorno.month, giorno.day) <= (8, 30) else []
            self.assertEqual(orari, attesi, str(giorno))
            giorno += timedelta(days=1)

    def test_inclusione_date_e_anno_bisestile(self):
        for data in (
            datetime(2028, 1, 1, 12, tzinfo=timezone.utc),
            datetime(2028, 2, 29, 12, tzinfo=timezone.utc),
            datetime(2028, 8, 30, 12, tzinfo=timezone.utc),
        ):
            with self.subTest(data=data):
                self.assertTrue(controllo_stagionale.in_periodo(data))
        for data in (
            datetime(2028, 8, 31, 12, tzinfo=timezone.utc),
            datetime(2028, 12, 31, 12, tzinfo=timezone.utc),
        ):
            with self.subTest(data=data):
                self.assertFalse(controllo_stagionale.in_periodo(data))

    def test_cambio_data_in_ora_italiana_e_ora_legale(self):
        self.assertTrue(controllo_stagionale.in_periodo(datetime(2028, 8, 30, 21, 59, tzinfo=timezone.utc)))
        self.assertFalse(controllo_stagionale.in_periodo(datetime(2028, 8, 30, 22, 0, tzinfo=timezone.utc)))
        self.assertTrue(controllo_stagionale.in_periodo(datetime(2027, 12, 31, 23, 0, tzinfo=timezone.utc)))
        self.assertFalse(controllo_stagionale.in_periodo(datetime(2027, 12, 31, 22, 59, tzinfo=timezone.utc)))


class ControlloTests(unittest.TestCase):
    def setUp(self):
        self.ora = patch.object(
            controllo_stagionale, "adesso", return_value=datetime(2028, 6, 15, 12, tzinfo=timezone.utc)
        )
        self.ora.start()
        self.addCleanup(self.ora.stop)
        self.process = patch.object(controllo_stagionale.subprocess, "run")
        self.run = self.process.start()
        self.addCleanup(self.process.stop)
        self.sleep = patch.object(controllo_stagionale.time, "sleep")
        self.attesa = self.sleep.start()
        self.addCleanup(self.sleep.stop)

    def test_successo_non_registra_il_corpo_e_non_invia_dati(self):
        self.run.return_value = SimpleNamespace(returncode=0)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(controllo_stagionale.esegui(URL_FITTIZIO), 0)
        self.assertNotIn("form-iscrizione", output.getvalue())
        argomenti = self.run.call_args.args[0]
        self.assertIn("https://esempio.invalid/iscriviti", argomenti)
        self.assertEqual(self.run.call_args.kwargs["timeout"], 60)
        self.assertEqual(self.run.call_args.kwargs["stdout"], subprocess.DEVNULL)
        self.assertEqual(self.run.call_args.kwargs["stderr"], subprocess.DEVNULL)
        self.attesa.assert_not_called()

    def test_pagina_risveglio_errore_e_timeout_non_sono_successi(self):
        self.run.side_effect = [
            SimpleNamespace(returncode=1),
            SimpleNamespace(returncode=1),
            subprocess.TimeoutExpired(cmd="python", timeout=60),
        ]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertNotEqual(controllo_stagionale.esegui(URL_FITTIZIO), 0)
        self.assertEqual(self.run.call_count, 3)
        self.assertEqual(self.attesa.call_count, 2)

    def test_fuori_periodo_non_avvia_richieste(self):
        self.ora.stop()
        with patch.object(controllo_stagionale, "adesso", return_value=datetime(2028, 9, 1, tzinfo=timezone.utc)):
            self.assertEqual(controllo_stagionale.esegui(URL_FITTIZIO), 0)
        self.run.assert_not_called()

    def test_avvii_manuali_e_programmati_conferma_fuori_periodo(self):
        self.ora.stop()
        casi = (
            ("workflow_dispatch", False, 1, 0),
            ("workflow_dispatch", True, 0, 1),
            ("schedule", True, 0, 0),
            ("schedule", False, 0, 0),
        )
        with patch.object(controllo_stagionale, "adesso", return_value=datetime(2028, 9, 1, tzinfo=timezone.utc)):
            for evento, conferma, esito, chiamate in casi:
                self.run.reset_mock()
                self.run.return_value = SimpleNamespace(returncode=0)
                with self.subTest(evento=evento, conferma=conferma):
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(
                            controllo_stagionale.esegui(URL_FITTIZIO, evento, conferma), esito
                        )
                    self.assertEqual(self.run.call_count, chiamate)

    def test_avvio_manuale_in_stagione_non_richiede_conferma(self):
        self.run.return_value = SimpleNamespace(returncode=0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(controllo_stagionale.esegui(URL_FITTIZIO, "workflow_dispatch", False), 0)
        self.run.assert_called_once()

    def test_valori_github_passano_dal_workflow_al_controllo(self):
        script = Path(controllo_stagionale.__file__)
        casi = (
            ("workflow_dispatch", "true", 0, 1),
            ("workflow_dispatch", "false", 1, 0),
            ("schedule", "true", 0, 0),
        )
        for evento, conferma, esito, chiamate in casi:
            self.run.reset_mock()
            self.run.return_value = SimpleNamespace(returncode=0)
            ambiente = {
                "CUN_FEST_URL": URL_FITTIZIO,
                "GITHUB_EVENT_NAME": evento,
                "CUN_FEST_CONFERMA_FUORI_STAGIONE": conferma,
            }
            with (
                self.subTest(evento=evento, conferma=conferma),
                patch.dict(os.environ, ambiente, clear=True),
                patch("sys.argv", [str(script)]),
                patch("datetime.datetime") as data,
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                data.now.return_value = datetime(2028, 9, 1, tzinfo=timezone.utc)
                with self.assertRaises(SystemExit) as uscita:
                    runpy.run_path(str(script), run_name="__main__")
            self.assertEqual(uscita.exception.code, esito)
            self.assertEqual(self.run.call_count, chiamate)

    def test_deroga_vale_anche_per_tentativi_dopo_fine_periodo(self):
        self.ora.stop()
        self.run.side_effect = [SimpleNamespace(returncode=1), SimpleNamespace(returncode=0)]
        istanti = [
            datetime(2028, 8, 30, 21, 59, tzinfo=timezone.utc),
            datetime(2028, 8, 30, 22, 0, tzinfo=timezone.utc),
        ]
        with patch.object(controllo_stagionale, "adesso", side_effect=istanti):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(controllo_stagionale.esegui(URL_FITTIZIO, "workflow_dispatch", True), 0)
        self.assertEqual(self.run.call_count, 2)

    def test_avvio_manuale_senza_deroga_non_riprova_dopo_fine_periodo(self):
        self.ora.stop()
        self.run.return_value = SimpleNamespace(returncode=1)
        istanti = [
            datetime(2028, 8, 30, 21, 59, tzinfo=timezone.utc),
            datetime(2028, 8, 30, 22, 0, tzinfo=timezone.utc),
        ]
        with patch.object(controllo_stagionale, "adesso", side_effect=istanti):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(controllo_stagionale.esegui(URL_FITTIZIO, "workflow_dispatch", False), 0)
        self.assertEqual(self.run.call_count, 1)

    def test_non_riprova_dopo_la_fine_del_periodo(self):
        self.ora.stop()
        self.run.return_value = SimpleNamespace(returncode=1)
        istanti = [
            datetime(2028, 8, 30, 21, 59, tzinfo=timezone.utc),
            datetime(2028, 8, 30, 22, 0, tzinfo=timezone.utc),
        ]
        with patch.object(controllo_stagionale, "adesso", side_effect=istanti):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(controllo_stagionale.esegui(URL_FITTIZIO), 0)
        self.assertEqual(self.run.call_count, 1)

    def test_url_non_validi_o_con_credenziali_non_avviano_richieste(self):
        for url in ("", "http://esempio.invalid", "https://utente:segreto@esempio.invalid", "https://esempio.invalid/?token=fittizio", "https://esempio.invalid/altro"):
            output = io.StringIO()
            with self.subTest(url=url), contextlib.redirect_stderr(output):
                self.assertNotEqual(controllo_stagionale.esegui(url), 0)
            if url:
                self.assertNotIn(url, output.getvalue())
        self.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
