from collections import Counter
from dataclasses import dataclass
from datetime import date
from typing import Mapping

from sqlalchemy.orm import Session, joinedload

from app.models import Famiglia, Partecipante


EVENTI = {
    "precun": "flag_precun",
    "campo_famiglie": "flag_campo_famiglie",
    "cun_fest": "flag_cun_fest",
    "pranzo_cun": "flag_solo_pranzo_cun",
}
STATI_PAGAMENTO = {
    "Pagato": "Pagato",
    "Parzialmente_pagato": "Parzialmente pagato",
    "Non_pagato": "Non pagato",
}
ORDINAMENTI = {"partecipante", "referente", "arrivo", "partenza", "pagamento"}


class FiltriNonValidi(ValueError):
    pass


@dataclass(frozen=True)
class FiltriRicerca:
    partecipante: str = ""
    referente: str = ""
    evento: str = "tutti"
    stato: str = "attivi"
    pagamento: str = "tutti"
    provenienza: str = "tutte"
    arrivo_da: date | None = None
    arrivo_a: date | None = None
    partenza_da: date | None = None
    partenza_a: date | None = None
    eta_da: int | None = None
    eta_a: int | None = None
    ordina: str = "partecipante"
    direzione: str = "asc"

    @classmethod
    def da_parametri(cls, parametri: Mapping[str, str], stato_default: str = "attivi") -> "FiltriRicerca":
        def testo(nome: str, default: str = "") -> str:
            return parametri.get(nome, default).strip()

        def scelta(nome: str, valori: set[str], default: str) -> str:
            valore = testo(nome, default)
            if valore not in valori:
                raise FiltriNonValidi(f"Valore non valido per {nome}.")
            return valore

        def data(nome: str) -> date | None:
            valore = testo(nome)
            if not valore:
                return None
            try:
                return date.fromisoformat(valore)
            except ValueError as exc:
                raise FiltriNonValidi(f"Data non valida per {nome}.") from exc

        def eta(nome: str) -> int | None:
            valore = testo(nome)
            if not valore:
                return None
            if not valore.isascii() or not valore.isdecimal():
                raise FiltriNonValidi(f"Età non valida per {nome}.")
            try:
                return int(valore)
            except ValueError as exc:
                raise FiltriNonValidi(f"Età non valida per {nome}.") from exc

        valori = {
            "partecipante": testo("partecipante"),
            "referente": testo("referente"),
            "evento": scelta("evento", {"tutti", *EVENTI}, "tutti"),
            "stato": scelta("stato", {"attivi", "annullati", "tutti"}, stato_default),
            "pagamento": scelta("pagamento", {"tutti", "Pagato", "Parzialmente_pagato", "Non_pagato", "non_disponibile"}, "tutti"),
            "provenienza": scelta("provenienza", {"tutte", "Nord", "Centro", "Sud"}, "tutte"),
            "arrivo_da": data("arrivo_da"),
            "arrivo_a": data("arrivo_a"),
            "partenza_da": data("partenza_da"),
            "partenza_a": data("partenza_a"),
            "eta_da": eta("eta_da"),
            "eta_a": eta("eta_a"),
            "ordina": scelta("ordina", ORDINAMENTI, "partecipante"),
            "direzione": scelta("direzione", {"asc", "desc"}, "asc"),
        }
        for prefisso in ("arrivo", "partenza", "eta"):
            minimo, massimo = valori[f"{prefisso}_da"], valori[f"{prefisso}_a"]
            if minimo is not None and massimo is not None and minimo > massimo:
                raise FiltriNonValidi(f"Intervallo non valido per {prefisso}.")
        return cls(**valori)


@dataclass(frozen=True)
class RisultatoPartecipante:
    partecipante: Partecipante
    eta: int | None
    stato_pagamento: str | None


def eta_all_arrivo(partecipante: Partecipante) -> int | None:
    nascita, arrivo = partecipante.data_nascita, partecipante.data_arrivo
    if nascita is None or arrivo is None or nascita > arrivo:
        return None
    return arrivo.year - nascita.year - ((arrivo.month, arrivo.day) < (nascita.month, nascita.day))


def _intervallo(valore, minimo, massimo) -> bool:
    if minimo is None and massimo is None:
        return True
    return valore is not None and (minimo is None or valore >= minimo) and (massimo is None or valore <= massimo)


def ricerca_partecipanti(db: Session, edizione_id: int, filtri: FiltriRicerca) -> list[RisultatoPartecipante]:
    partecipanti = (
        db.query(Partecipante)
        .join(Famiglia)
        .filter(Famiglia.edizione_id == edizione_id)
        .options(joinedload(Partecipante.famiglia), joinedload(Partecipante.pagamenti))
        .order_by(Partecipante.id)
        .all()
    )
    risultati = []
    for p in partecipanti:
        stato_pagamento = p.pagamenti[0].stato if len(p.pagamenti) == 1 else None
        if stato_pagamento not in STATI_PAGAMENTO:
            stato_pagamento = None
        eta = eta_all_arrivo(p)
        if filtri.partecipante.casefold() not in f"{p.nome} {p.cognome}".casefold():
            continue
        if filtri.referente.casefold() not in f"{p.famiglia.referente_nome} {p.famiglia.referente_cognome}".casefold():
            continue
        if filtri.evento != "tutti" and not getattr(p, EVENTI[filtri.evento]):
            continue
        if filtri.stato == "attivi" and p.stato_iscrizione == "Annullata":
            continue
        if filtri.stato == "annullati" and p.stato_iscrizione != "Annullata":
            continue
        if filtri.pagamento != "tutti" and (stato_pagamento or "non_disponibile") != filtri.pagamento:
            continue
        if filtri.provenienza != "tutte" and p.zona_provenienza != filtri.provenienza:
            continue
        if not _intervallo(p.data_arrivo, filtri.arrivo_da, filtri.arrivo_a):
            continue
        if not _intervallo(p.data_partenza, filtri.partenza_da, filtri.partenza_a):
            continue
        if not _intervallo(eta, filtri.eta_da, filtri.eta_a):
            continue
        risultati.append(RisultatoPartecipante(p, eta, stato_pagamento))

    def chiave(r: RisultatoPartecipante):
        p = r.partecipante
        if filtri.ordina == "partecipante":
            return (p.cognome.casefold(), p.nome.casefold())
        if filtri.ordina == "referente":
            return (p.famiglia.referente_cognome.casefold(), p.famiglia.referente_nome.casefold())
        if filtri.ordina == "arrivo":
            return p.data_arrivo
        if filtri.ordina == "partenza":
            return p.data_partenza
        return STATI_PAGAMENTO.get(r.stato_pagamento)

    presenti = [r for r in risultati if chiave(r) is not None]
    mancanti = [r for r in risultati if chiave(r) is None]
    presenti.sort(key=chiave, reverse=filtri.direzione == "desc")
    return presenti + mancanti


def conta_risultati(risultati: list[RisultatoPartecipante]) -> tuple[int, int, int]:
    famiglie = Counter(r.partecipante.famiglia_id for r in risultati)
    return len(risultati), sum(n > 1 for n in famiglie.values()), sum(n == 1 for n in famiglie.values())
