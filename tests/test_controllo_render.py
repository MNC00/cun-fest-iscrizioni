import contextlib
import io
import re
import subprocess
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from scripts import controllo_render


URL = "https://app.esempio.invalid"
IN_FASCIA = datetime(2028, 6, 15, 12, tzinfo=timezone.utc)


class Risposta:
    def __init__(self, status=200):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class ControlloRenderTests(unittest.TestCase):
    def test_richiesta_get_senza_dati_o_redirect_e_senza_lettura_corpo(self):
        with (
            patch.object(controllo_render, "adesso", return_value=IN_FASCIA),
            patch.object(controllo_render, "build_opener") as crea_opener,
        ):
            crea_opener.return_value.open.return_value = Risposta()
            self.assertEqual(controllo_render.richiedi(URL), 0)
        richiesta = crea_opener.return_value.open.call_args.args[0]
        self.assertEqual(richiesta.full_url, URL + "/")
        self.assertEqual(richiesta.get_method(), "GET")
        self.assertIsNone(richiesta.data)
        self.assertIsNone(crea_opener.call_args.args[0].redirect_request(None, None, 302, "", {}, URL))

    def test_risposta_intermedia_e_errori(self):
        risposte = (
            (Risposta(200), 0),
            (Risposta(503), 1),
            (HTTPError(URL, 302, "redirect simulato", {}, None), 1),
            (URLError("errore simulato"), 1),
            (TimeoutError("timeout simulato"), 1),
        )
        with patch.object(controllo_render, "adesso", return_value=IN_FASCIA):
            for risposta, atteso in risposte:
                with self.subTest(risposta=type(risposta).__name__), patch.object(controllo_render, "build_opener") as opener:
                    if isinstance(risposta, Exception):
                        opener.return_value.open.side_effect = risposta
                    else:
                        opener.return_value.open.return_value = risposta
                    self.assertEqual(controllo_render.richiedi(URL), atteso)

    def test_esiti_del_processo_non_dichiarano_app_pronta(self):
        with patch.object(controllo_render, "adesso", return_value=IN_FASCIA):
            for risultato, atteso in (
                (SimpleNamespace(returncode=0), 0),
                (SimpleNamespace(returncode=1), 1),
                (subprocess.TimeoutExpired("python", 65), 1),
            ):
                with self.subTest(risultato=risultato), patch.object(controllo_render.subprocess, "run") as run:
                    run.side_effect = risultato if isinstance(risultato, Exception) else None
                    run.return_value = risultato
                    uscita = io.StringIO()
                    with contextlib.redirect_stdout(uscita), contextlib.redirect_stderr(uscita):
                        self.assertEqual(controllo_render.esegui(URL), atteso)
                    self.assertNotIn("pronta", uscita.getvalue())
                    self.assertNotIn(URL, uscita.getvalue())
                    self.assertEqual(run.call_args.kwargs["timeout"], 65)
                    self.assertEqual(run.call_args.kwargs["stdout"], subprocess.DEVNULL)
                    self.assertEqual(run.call_args.kwargs["stderr"], subprocess.DEVNULL)


class FinestraTests(unittest.TestCase):
    def test_date_orari_e_cambio_ora(self):
        casi = (
            (datetime(2028, 1, 1, 7, 0, tzinfo=timezone.utc), True),
            (datetime(2028, 2, 29, 7, 0, tzinfo=timezone.utc), True),
            (datetime(2028, 8, 30, 19, 50, tzinfo=timezone.utc), True),
            (datetime(2028, 8, 31, 6, 0, tzinfo=timezone.utc), False),
            (datetime(2028, 1, 1, 6, 59, tzinfo=timezone.utc), False),
            (datetime(2028, 1, 1, 20, 50, tzinfo=timezone.utc), True),
            (datetime(2028, 1, 1, 21, 0, tzinfo=timezone.utc), False),
            (datetime(2028, 3, 26, 6, 0, tzinfo=timezone.utc), True),
            (datetime(2028, 3, 25, 6, 0, tzinfo=timezone.utc), False),
            (datetime(2028, 12, 31, 12, 0, tzinfo=timezone.utc), False),
        )
        for istante, atteso in casi:
            with self.subTest(istante=istante):
                self.assertEqual(controllo_render.nella_finestra(istante), atteso)
        with self.assertRaises(ValueError):
            controllo_render.nella_finestra(datetime(2028, 1, 1, 8))

    def test_ritardo_prima_della_richiesta_non_contatta_render(self):
        fuori = datetime(2028, 8, 30, 20, 0, tzinfo=timezone.utc)
        with (
            patch.object(controllo_render, "adesso", return_value=fuori),
            patch.object(controllo_render, "build_opener") as opener,
            patch.object(controllo_render.subprocess, "run") as run,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(controllo_render.richiedi(URL), 2)
            self.assertEqual(controllo_render.esegui(URL), 0)
        opener.return_value.open.assert_not_called()
        run.assert_not_called()

    def test_finestra_terminata_tra_genitore_e_figlio(self):
        with (
            patch.object(controllo_render, "adesso", return_value=IN_FASCIA),
            patch.object(controllo_render.subprocess, "run", return_value=SimpleNamespace(returncode=2)),
            contextlib.redirect_stdout(io.StringIO()) as uscita,
        ):
            self.assertEqual(controllo_render.esegui(URL), 0)
        self.assertIn("nessuna richiesta", uscita.getvalue())


class ProgrammazioneTests(unittest.TestCase):
    def test_copertura_dell_intero_anno_bisestile(self):
        workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "attivita-stagionale-render.yml"
        testo = workflow.read_text(encoding="utf-8")
        programmi = re.findall(r"- cron: '([^']+)'\s+timezone: (\S+)", testo)
        self.assertTrue(programmi)

        def incluso(campo, valore):
            if campo == "*":
                return True
            if campo.startswith("*/"):
                return valore % int(campo[2:]) == 0
            for parte in campo.split(","):
                limiti = parte.split("-")
                if int(limiti[0]) <= valore <= int(limiti[-1]):
                    return True
            return False

        giorno = date(2028, 1, 1)
        while giorno.year == 2028:
            orari = []
            for cron, fuso in programmi:
                self.assertEqual(fuso, "Europe/Rome")
                minuti, ore, giorni, mesi, settimana = cron.split()
                self.assertEqual(settimana, "*")
                if incluso(giorni, giorno.day) and incluso(mesi, giorno.month):
                    orari.extend(
                        (ora, minuto)
                        for ora in range(24) for minuto in range(60)
                        if incluso(ore, ora) and incluso(minuti, minuto)
                    )
            attesi = (
                [(ora, minuto) for ora in range(8, 22) for minuto in range(0, 60, 10)]
                if (giorno.month, giorno.day) <= (8, 30) else []
            )
            self.assertEqual(sorted(orari), attesi, str(giorno))
            giorno += timedelta(days=1)


if __name__ == "__main__":
    unittest.main()
