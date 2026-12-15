from dataclasses import dataclass
from datetime import date, timedelta
from io import BytesIO

from openpyxl import Workbook

from app.gestione_stanze import chiave_piano


@dataclass(frozen=True)
class RigaSistemazione:
    edificio: str
    piano: str
    stanza: str
    nome: str
    cognome: str
    arrivo: date
    partenza: date
    problemi: tuple[str, ...] = ()


def riepilogo_sistemazioni(quadro: dict) -> tuple[list[RigaSistemazione], list[RigaSistemazione], int]:
    stanze_ids = {stanza.id for stanza in quadro["stanze"]}
    regolari = []
    irregolari = []
    visti = set()
    for persona in quadro["persone"]:
        partecipante = persona["persona"]
        for assegnazione in persona["assegnazioni"]:
            visti.add(assegnazione.id)
            stanza = assegnazione.stanza
            valida_edizione = stanza.id in stanze_ids
            riga = RigaSistemazione(
                edificio=stanza.piano.edificio.nome if valida_edizione else "Altra edizione",
                piano=stanza.piano.nome if valida_edizione else "-",
                stanza=stanza.nome if valida_edizione else "-",
                nome=partecipante.nome,
                cognome=partecipante.cognome,
                arrivo=assegnazione.notte,
                partenza=assegnazione.notte + timedelta(days=1),
                problemi=tuple(quadro["problemi"][assegnazione.id]),
            )
            (irregolari if riga.problemi else regolari).append((partecipante.id, stanza.id, riga))

    def unisci(elementi):
        elementi.sort(key=lambda e: (e[0], e[1], e[2].problemi, e[2].arrivo))
        risultato = []
        precedente = None
        for persona_id, stanza_id, riga in elementi:
            chiave = (persona_id, stanza_id, riga.problemi)
            if risultato and precedente == chiave and risultato[-1].partenza == riga.arrivo:
                vecchia = risultato[-1]
                risultato[-1] = RigaSistemazione(
                    vecchia.edificio, vecchia.piano, vecchia.stanza, vecchia.nome, vecchia.cognome,
                    vecchia.arrivo, riga.partenza, vecchia.problemi,
                )
            else:
                risultato.append(riga)
            precedente = chiave
        return sorted(risultato, key=lambda r: (
            *chiave_piano(r.edificio, r.piano), r.stanza.casefold(),
            r.cognome.casefold(), r.nome.casefold(), r.arrivo,
        ))

    altre_anomalie = sum(1 for id_, problemi in quadro["problemi"].items() if problemi and id_ not in visti)
    return unisci(regolari), unisci(irregolari), altre_anomalie


def genera_excel_stanze(righe: list[RigaSistemazione], esclusi: int) -> bytes:
    documento = Workbook()
    foglio = documento.active
    foglio.title = "Sistemazioni"
    foglio.append(["Copia potenzialmente non aggiornata. Le sistemazioni da verificare sono escluse."])
    foglio.append([f"Intervalli o assegnazioni da verificare esclusi: {esclusi}"])
    foglio.append(["Edificio", "Piano", "Stanza", "Nome", "Cognome", "Arrivo", "Partenza esclusa"])
    for riga in righe:
        foglio.append([riga.edificio, riga.piano, riga.stanza, riga.nome, riga.cognome, riga.arrivo, riga.partenza])
        for colonna in range(1, 6):
            foglio.cell(row=foglio.max_row, column=colonna).data_type = "s"
        for colonna in (6, 7):
            foglio.cell(row=foglio.max_row, column=colonna).number_format = "DD/MM/YYYY"
    contenuto = BytesIO()
    documento.save(contenuto)
    return contenuto.getvalue()
