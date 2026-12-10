import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
system_root = os.environ.get("SYSTEMROOT")
os.environ.clear()
if system_root:
    os.environ["SYSTEMROOT"] = system_root
os.environ.update({
    "DATABASE_URL": "sqlite://",
    "SECRET_KEY": "chiave-fittizia-per-test",
    "PYTHON_DOTENV_DISABLED": "1",
})
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import dotenv

dotenv.load_dotenv = lambda *args, **kwargs: False


def blocca_accesso(*args, **kwargs):
    raise PermissionError("Connessioni e processi esterni vietati nei test isolati")


class PopenBloccato(subprocess.Popen):
    def __init__(self, *args, **kwargs):
        blocca_accesso()


socket.socket.connect = blocca_accesso
socket.socket.connect_ex = blocca_accesso
socket.socket.sendto = blocca_accesso
socket.create_connection = blocca_accesso
socket.getaddrinfo = blocca_accesso
subprocess.Popen = PopenBloccato

if __name__ == "__main__":
    pattern = sys.argv[1] if len(sys.argv) == 2 else "test_*.py"
    if len(sys.argv) > 2:
        sys.exit("Uso: python tests/esegui_isolati.py [pattern]")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=pattern)
    risultato = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if risultato.wasSuccessful() and risultato.testsRun else 1)
