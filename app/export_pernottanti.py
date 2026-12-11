from dataclasses import dataclass
from io import BytesIO

from openpyxl import Workbook

from app.ricerca_partecipanti import RisultatoPartecipante


@dataclass(frozen=True)
class SelezionePernottanti:
    persone: list[RisultatoPartecipante]
    date_da_verificare: int
    anagrafiche_incomplete: int


def seleziona_pernottanti(risultati: list[RisultatoPartecipante]) -> SelezionePernottanti:
    persone = []
    date_da_verificare = 0
    anagrafiche_incomplete = 0
    for risultato in risultati:
        p = risultato.partecipante
        if p.stato_iscrizione == "Annullata":
            continue
        if p.data_arrivo is None or p.data_partenza is None or p.data_partenza < p.data_arrivo:
            date_da_verificare += 1
            continue
        if p.data_partenza == p.data_arrivo:
            continue
        persone.append(risultato)
        if p.data_nascita is None or not (p.luogo_nascita or "").strip():
            anagrafiche_incomplete += 1
    return SelezionePernottanti(persone, date_da_verificare, anagrafiche_incomplete)


def genera_excel(selezione: SelezionePernottanti) -> bytes:
    documento = Workbook()
    foglio = documento.active
    foglio.title = "Pernottanti"
    foglio.append(["Nome", "Cognome", "Data di nascita", "Luogo di nascita"])
    for risultato in selezione.persone:
        p = risultato.partecipante
        luogo = p.luogo_nascita if (p.luogo_nascita or "").strip() else None
        foglio.append([p.nome, p.cognome, p.data_nascita, luogo])
        for colonna in (1, 2, 4):
            cella = foglio.cell(row=foglio.max_row, column=colonna)
            if cella.value is not None:
                cella.data_type = "s"
        foglio.cell(row=foglio.max_row, column=3).number_format = "DD/MM/YYYY"
    contenuto = BytesIO()
    documento.save(contenuto)
    return contenuto.getvalue()
