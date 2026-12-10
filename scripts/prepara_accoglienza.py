import html
import os
import shutil
import sys
from pathlib import Path

from scripts.indirizzi_pubblici import url_base_https


ROOT = Path(__file__).resolve().parents[1]


def prepara(url, destinazione):
    url = url_base_https(url)
    sorgente = ROOT / "accoglienza"
    modello = (sorgente / "index.html").read_text(encoding="utf-8")
    segnaposto = "__CUN_FEST_URL__"
    if modello.count(segnaposto) != 1:
        raise ValueError("Segnaposto dell'indirizzo mancante o ripetuto")
    destinazione = Path(destinazione)
    destinazione.mkdir(parents=True, exist_ok=True)
    (destinazione / "index.html").write_text(
        modello.replace(segnaposto, html.escape(url, quote=True)), encoding="utf-8"
    )
    for nome in ("stile.css", "avvio.js"):
        shutil.copyfile(sorgente / nome, destinazione / nome)
    shutil.copyfile(ROOT / "static" / "img" / "logo-cun-blu.png", destinazione / "logo-cun-blu.png")
    shutil.copyfile(ROOT / "static" / "img" / "logo-pgstimm.jpg", destinazione / "logo-pgstimm.jpg")


if __name__ == "__main__":
    try:
        prepara(os.environ.get("CUN_FEST_URL", ""), ROOT / "dist" / "accoglienza")
    except (OSError, ValueError) as errore:
        print(f"Preparazione non riuscita: {errore}", file=sys.stderr)
        sys.exit(1)
    print("Pagina statica preparata in dist/accoglienza.")
