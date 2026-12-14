import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path


if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 1 <= int(sys.argv[1]) <= 65535:
    sys.exit("Uso: python tests/esegui_stanze_postgres_isolato.py <porta locale di prova>")

porta = sys.argv[1]
root = Path(__file__).resolve().parents[1]
system_root = os.environ.get("SYSTEMROOT")
os.environ.clear()
if system_root:
    os.environ["SYSTEMROOT"] = system_root
os.environ.update({
    "DATABASE_URL": "sqlite://",
    "SECRET_KEY": "chiave-fittizia-per-test",
    "PYTHON_DOTENV_DISABLED": "1",
    "CUN_TEST_POSTGRES_PORT": porta,
})
os.chdir(root)
sys.path.insert(0, str(root))

import dotenv

dotenv.load_dotenv = lambda *args, **kwargs: False


def blocca_accesso(*args, **kwargs):
    raise PermissionError("Connessioni Python e processi esterni vietati nel test")


class PopenBloccato(subprocess.Popen):
    def __init__(self, *args, **kwargs):
        blocca_accesso()


socket.socket.connect = blocca_accesso
socket.socket.connect_ex = blocca_accesso
socket.socket.sendto = blocca_accesso
socket.create_connection = blocca_accesso
socket.getaddrinfo = blocca_accesso
subprocess.Popen = PopenBloccato

suite = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_gestione_stanze_concorrenza.py")
risultato = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if risultato.wasSuccessful() and risultato.testsRun else 1)
