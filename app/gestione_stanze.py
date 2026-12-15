import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import crea_token_condivisione_stanze, verifica_token_condivisione_stanze
from app.models import (
    AssegnazioneStanza, EdificioStanze, Famiglia, IndisponibilitaStanze,
    Partecipante, PianoStanze, PreferenzaStanzaNucleo, SistemazionePartecipante, Stanza,
)
from app.ricerca_partecipanti import eta_all_arrivo
from app.schemas import RichiestaAssegnazioniStanze


def chiave_piano(edificio: str, piano: str) -> tuple[str, int, str]:
    edificio = edificio.casefold()
    piano = piano.casefold()
    ordine = {
        "villa": ("piano nobile", "purgatorio", "paradiso"),
        "serenissima": ("piano terra", "primo piano"),
    }.get(edificio, ())
    posizione = ordine.index(piano) if piano in ordine else len(ordine)
    return edificio, posizione, piano


def notti_ordinarie(arrivo: date | None, partenza: date | None) -> list[date]:
    if arrivo is None or partenza is None:
        raise ValueError("Date di arrivo o partenza mancanti.")
    if partenza < arrivo:
        raise ValueError("La partenza precede l'arrivo.")
    return [arrivo + timedelta(days=giorno) for giorno in range((partenza - arrivo).days)]


def stanza_disponibile(stanza: Stanza, indisponibilita: list[IndisponibilitaStanze]) -> bool:
    piano = stanza.piano
    edificio = piano.edificio
    if stanza.indisponibile or piano.indisponibile or edificio.indisponibile or edificio.richiede_verifica:
        return False
    return not any(
        elemento.stanza_id == stanza.id
        or elemento.piano_id == piano.id
        or elemento.edificio_id == edificio.id
        for elemento in indisponibilita
    )


def posti_liberi_stanza(db: Session, stanza: Stanza, notte: date) -> int:
    indisponibilita = db.query(IndisponibilitaStanze).filter(
        IndisponibilitaStanze.notte == notte,
        or_(
            IndisponibilitaStanze.edificio_id == stanza.piano.edificio_id,
            IndisponibilitaStanze.piano_id == stanza.piano_id,
            IndisponibilitaStanze.stanza_id == stanza.id,
        ),
    ).all()
    if not stanza_disponibile(stanza, indisponibilita):
        return 0
    occupati = db.query(AssegnazioneStanza).filter_by(stanza_id=stanza.id, notte=notte).count()
    return max(0, stanza.capienza - occupati)


def quadro_sistemazioni(db: Session, edizione_id: int, notte: date | None) -> dict:
    stanze = (
        db.query(Stanza).join(Stanza.piano).join(PianoStanze.edificio)
        .options(joinedload(Stanza.piano).joinedload(PianoStanze.edificio))
        .filter(EdificioStanze.edizione_id == edizione_id).all()
    )
    stanze.sort(key=lambda s: (*chiave_piano(s.piano.edificio.nome, s.piano.nome), s.nome.casefold(), s.id))
    partecipanti = (
        db.query(Partecipante).join(Partecipante.famiglia)
        .options(joinedload(Partecipante.famiglia))
        .filter(Famiglia.edizione_id == edizione_id).all()
    )
    partecipanti.sort(key=lambda p: (p.famiglia.referente_cognome.casefold(), p.famiglia.referente_nome.casefold(), p.id))
    persone_ids = {persona.id for persona in partecipanti}
    stanze_ids = {stanza.id for stanza in stanze}
    assegnazioni = (
        db.query(AssegnazioneStanza)
        .options(joinedload(AssegnazioneStanza.stanza).joinedload(Stanza.piano).joinedload(PianoStanze.edificio),
                 joinedload(AssegnazioneStanza.partecipante))
        .filter(or_(AssegnazioneStanza.partecipante_id.in_(persone_ids),
                    AssegnazioneStanza.stanza_id.in_(stanze_ids)))
        .all()
    )
    indisponibilita = db.query(IndisponibilitaStanze).filter(or_(
        IndisponibilitaStanze.stanza_id.in_(stanze_ids),
        IndisponibilitaStanze.piano_id.in_({stanza.piano_id for stanza in stanze}),
        IndisponibilitaStanze.edificio_id.in_({stanza.piano.edificio_id for stanza in stanze}),
    )).all()
    fuori = {
        riga[0] for riga in db.query(SistemazionePartecipante.partecipante_id)
        .filter(SistemazionePartecipante.partecipante_id.in_(persone_ids),
                SistemazionePartecipante.dorme_altrove.is_(True)).all()
    }
    preferenze = defaultdict(list)
    for riga in (
        db.query(PreferenzaStanzaNucleo)
        .filter(PreferenzaStanzaNucleo.famiglia_id.in_({p.famiglia_id for p in partecipanti}))
        .order_by(PreferenzaStanzaNucleo.id)
    ):
        preferenze[riga.famiglia_id].append(riga.testo)
    per_persona = defaultdict(list)
    occupazioni = defaultdict(list)
    for assegnazione in assegnazioni:
        per_persona[assegnazione.partecipante_id].append(assegnazione)
        occupazioni[(assegnazione.stanza_id, assegnazione.notte)].append(assegnazione)
    for righe in per_persona.values():
        righe.sort(key=lambda riga: (riga.notte, riga.id))
    per_notte = defaultdict(list)
    for elemento in indisponibilita:
        per_notte[elemento.notte].append(elemento)

    problemi = defaultdict(list)
    for assegnazione in assegnazioni:
        persona, stanza, data = assegnazione.partecipante, assegnazione.stanza, assegnazione.notte
        if persona.id not in persone_ids or stanza.id not in stanze_ids:
            problemi[assegnazione.id].append("Edizione non coerente")
        if persona.stato_iscrizione == "Annullata":
            problemi[assegnazione.id].append("Iscrizione annullata")
        if persona.id in fuori:
            problemi[assegnazione.id].append("Persona indicata fuori struttura")
        if persona.data_arrivo is None or persona.data_partenza is None or not persona.data_arrivo <= data < persona.data_partenza:
            problemi[assegnazione.id].append("Notte fuori dal soggiorno o date mancanti")
        if not stanza_disponibile(stanza, per_notte[data]):
            problemi[assegnazione.id].append("Struttura indisponibile")
        if len(occupazioni[(stanza.id, data)]) > stanza.capienza:
            problemi[assegnazione.id].append("Capienza superata")

    elenco = []
    for persona in partecipanti:
        righe = per_persona[persona.id]
        if persona.stato_iscrizione == "Annullata" and not righe:
            continue
        try:
            notti_previste = notti_ordinarie(persona.data_arrivo, persona.data_partenza)
            errore_date = None
        except ValueError as exc:
            notti_previste = []
            errore_date = str(exc)
        notti_assegnate = {riga.notte for riga in righe if not problemi[riga.id]}
        notti_mancanti = [
            data for data in notti_previste
            if data not in notti_assegnate and persona.id not in fuori and persona.stato_iscrizione != "Annullata"
        ]
        elenco.append({
            "persona": persona,
            "eta": eta_all_arrivo(persona),
            "notti_previste": notti_previste,
            "notti_mancanti": notti_mancanti,
            "assegnazioni": righe,
            "problemi": problemi,
            "errore_date": errore_date,
            "dorme_altrove": persona.id in fuori,
            "preferenze": preferenze[persona.famiglia_id],
        })

    mappa = []
    if notte:
        for stanza in stanze:
            righe = occupazioni[(stanza.id, notte)]
            mappa.append({
                "stanza": stanza,
                "occupanti": righe,
                "disponibile": stanza_disponibile(stanza, per_notte[notte]),
                "posti_liberi": max(0, stanza.capienza - len(righe)) if stanza_disponibile(stanza, per_notte[notte]) else 0,
                "problemi": problemi,
            })
    return {
        "stanze": stanze, "persone": elenco, "mappa": mappa, "persone_ids": persone_ids,
        "occupazioni": occupazioni, "indisponibilita_per_notte": per_notte, "problemi": problemi,
    }


def sintesi_per_edificio(quadro: dict, edifici: list[EdificioStanze], notti: list[date]) -> list[dict]:
    stanze_per_edificio = defaultdict(list)
    for stanza in quadro["stanze"]:
        stanze_per_edificio[stanza.piano.edificio_id].append(stanza)

    sintesi = []
    for edificio in edifici:
        stanze = stanze_per_edificio[edificio.id]
        notti_edificio = []
        for notte in notti:
            capienza_disponibile = 0
            occupati_disponibili = 0
            occupati_indisponibili = 0
            conflitti = 0
            dettagli = []
            for stanza in stanze:
                occupanti = quadro["occupazioni"].get((stanza.id, notte), [])
                disponibile = stanza_disponibile(stanza, quadro["indisponibilita_per_notte"].get(notte, []))
                problemi = [a for a in occupanti if quadro["problemi"].get(a.id)]
                if disponibile:
                    capienza_disponibile += stanza.capienza
                    occupati_disponibili += len(occupanti)
                else:
                    occupati_indisponibili += len(occupanti)
                conflitti += len(problemi)
                dettagli.append({
                    "stanza": stanza, "occupanti": occupanti, "disponibile": disponibile,
                    "posti_liberi": max(0, stanza.capienza - len(occupanti)) if disponibile else 0,
                    "problemi": problemi,
                })
            notti_edificio.append({
                "notte": notte, "capienza_disponibile": capienza_disponibile,
                "occupati_disponibili": occupati_disponibili,
                "occupati_indisponibili": occupati_indisponibili,
                "conflitti": conflitti, "stanze": dettagli,
            })
        sintesi.append({"edificio": edificio, "stanze": stanze, "notti": notti_edificio})
    return sintesi


def riepilogo_persone(quadro: dict) -> dict:
    da_sistemare = set()
    da_verificare = set()
    for riga in quadro["persone"]:
        persona_id = riga["persona"].id
        if riga["notti_mancanti"]:
            da_sistemare.add(persona_id)
        if riga["errore_date"] or any(riga["problemi"].get(a.id) for a in riga["assegnazioni"]):
            da_verificare.add(persona_id)
    return {"da_sistemare": len(da_sistemare), "da_verificare": len(da_verificare)}


def suggerimenti_nucleo(quadro: dict, famiglia_id: int) -> dict:
    membri = [
        riga for riga in quadro["persone"]
        if riga["persona"].famiglia_id == famiglia_id
        and riga["persona"].stato_iscrizione != "Annullata"
        and not riga["dorme_altrove"]
    ]
    if not membri:
        return {"alternative": [], "motivo": "Nessuna persona da sistemare."}
    if any(riga["errore_date"] for riga in membri):
        return {"alternative": [], "motivo": "Date mancanti o incoerenti: verifica il nucleo."}
    if any(quadro["problemi"][a.id] for riga in membri for a in riga["assegnazioni"]):
        return {"alternative": [], "motivo": "Risolvi prima le assegnazioni incoerenti del nucleo."}
    da_sistemare = {
        (riga["persona"].id, notte)
        for riga in membri for notte in riga["notti_mancanti"]
    }
    if not da_sistemare:
        return {"alternative": [], "motivo": "Nessuna notte ordinaria da sistemare."}
    notti = sorted({notte for _, notte in da_sistemare})
    giovani = all(riga["eta"] is not None and 18 <= riga["eta"] <= 35 for riga in membri)
    eta_mancante = any(riga["eta"] is None for riga in membri)
    alternative = []
    for stanza in quadro["stanze"]:
        adatta = True
        for notte in notti:
            nuovi = {persona_id for persona_id, data in da_sistemare if data == notte}
            occupanti = quadro["occupazioni"][(stanza.id, notte)]
            if (
                not stanza_disponibile(stanza, quadro["indisponibilita_per_notte"][notte])
                or any(quadro["problemi"][assegnazione.id] for assegnazione in occupanti)
                or len({a.partecipante_id for a in occupanti} | nuovi) > stanza.capienza
            ):
                adatta = False
                break
            for riga in membri:
                if notte not in riga["notti_previste"]:
                    continue
                if any(a.notte == notte and a.stanza_id != stanza.id for a in riga["assegnazioni"]):
                    adatta = False
                    break
            if not adatta:
                break
        if not adatta:
            continue
        zona_giovani = bool(stanza.zona_giovani or stanza.piano.zona_giovani or stanza.piano.edificio.zona_giovani)
        intervalli = []
        for riga in membri:
            notti_persona = riga["notti_mancanti"]
            if not notti_persona:
                continue
            inizio = precedente = notti_persona[0]
            for notte in notti_persona[1:]:
                if notte != precedente + timedelta(days=1):
                    intervalli.append({
                        "partecipante_id": riga["persona"].id, "stanza_id": stanza.id,
                        "arrivo": inizio.isoformat(), "partenza": (precedente + timedelta(days=1)).isoformat(),
                    })
                    inizio = notte
                precedente = notte
            intervalli.append({
                "partecipante_id": riga["persona"].id, "stanza_id": stanza.id,
                "arrivo": inizio.isoformat(), "partenza": (precedente + timedelta(days=1)).isoformat(),
            })
        motivi = ["Capienza e disponibilità compatibili con le notti richieste; nucleo non diviso."]
        if giovani:
            motivi.append("Zona giovani preferita." if zona_giovani else "Alternativa fuori dalla zona giovani.")
        if eta_mancante:
            motivi.append("Età non disponibile per almeno una persona.")
        alternative.append({"stanza": stanza, "intervalli": intervalli, "motivi": motivi,
                            "priorita_giovani": giovani and zona_giovani})
    alternative.sort(key=lambda riga: (
        not riga["priorita_giovani"], riga["stanza"].piano.edificio.nome.casefold(),
        riga["stanza"].piano.nome.casefold(), riga["stanza"].nome.casefold(), riga["stanza"].id,
    ))
    return {
        "alternative": alternative,
        "motivo": None if alternative else "Nessuna stanza può ospitare il nucleo insieme per le notti richieste.",
    }


def applica_assegnazioni(
    db: Session, edizione_id: int, username: str, richiesta: RichiestaAssegnazioniStanze,
) -> dict:
    persone_ids = {intervallo.partecipante_id for intervallo in richiesta.intervalli}
    stanze_ids = {intervallo.stanza_id for intervallo in richiesta.intervalli}
    stanze = (
        db.query(Stanza)
        .join(Stanza.piano).join(PianoStanze.edificio)
        .filter(Stanza.id.in_(stanze_ids), EdificioStanze.edizione_id == edizione_id)
        .order_by(Stanza.id)
        .populate_existing()
        .with_for_update(of=Stanza)
        .all()
    )
    stanze_per_id = {stanza.id: stanza for stanza in stanze}
    if len(stanze_per_id) != len(stanze_ids):
        raise HTTPException(status_code=404, detail="Una stanza non appartiene all'edizione attiva.")
    if any(stanza.piano.edificio.richiede_verifica for stanza in stanze):
        raise HTTPException(status_code=409, detail="L'edificio deve essere verificato da un amministratore prima delle assegnazioni.")

    persone_selezionate = (
        db.query(Partecipante)
        .filter(Partecipante.id.in_(persone_ids))
        .order_by(Partecipante.id)
        .populate_existing()
        .all()
    )
    if len(persone_selezionate) != len(persone_ids):
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")
    persone = {persona.id: persona for persona in persone_selezionate}
    famiglie = db.query(Famiglia.id).filter(
        Famiglia.id.in_([p.famiglia_id for p in persone_selezionate]),
        Famiglia.edizione_id == edizione_id,
    ).all()
    famiglie_edizione = {riga[0] for riga in famiglie}
    if any(p.famiglia_id not in famiglie_edizione for p in persone_selezionate):
        raise HTTPException(status_code=404, detail="Una persona non appartiene all'edizione attiva.")
    esclusi = {
        riga[0] for riga in db.query(SistemazionePartecipante.partecipante_id)
        .filter(SistemazionePartecipante.partecipante_id.in_(persone_ids),
                SistemazionePartecipante.dorme_altrove.is_(True)).all()
    }

    piano: dict[tuple[int, date], tuple[int, bool]] = {}
    for intervallo in richiesta.intervalli:
        persona = persone[intervallo.partecipante_id]
        if persona.stato_iscrizione == "Annullata" or persona.id in esclusi:
            raise HTTPException(status_code=409, detail="Una persona è annullata o indicata fuori struttura.")
        if (
            persona.data_arrivo is None or persona.data_partenza is None
            or persona.data_partenza < persona.data_arrivo
            or intervallo.arrivo < persona.data_arrivo
            or intervallo.partenza > persona.data_partenza
        ):
            raise HTTPException(status_code=409, detail="L'intervallo non rientra nel soggiorno valido.")
        for notte in notti_ordinarie(intervallo.arrivo, intervallo.partenza):
            chiave = (persona.id, notte)
            if chiave in piano:
                raise HTTPException(status_code=409, detail=f"La persona compare due volte per la notte {notte}.")
            piano[chiave] = (intervallo.stanza_id, intervallo.sostituisci)

    notti = {notte for _, notte in piano}
    esistenti = (
        db.query(AssegnazioneStanza)
        .filter(AssegnazioneStanza.notte.in_(notti), or_(
            AssegnazioneStanza.partecipante_id.in_(persone_ids),
            AssegnazioneStanza.stanza_id.in_(stanze_ids),
        ))
        .all()
    )
    persone_da_bloccare = persone_ids | {riga.partecipante_id for riga in esistenti}
    persone_bloccate = (
        db.query(Partecipante).filter(Partecipante.id.in_(persone_da_bloccare))
        .order_by(Partecipante.id).populate_existing().with_for_update(of=Partecipante).all()
    )
    persone = {persona.id: persona for persona in persone_bloccate}
    if len(persone) != len(persone_da_bloccare):
        raise HTTPException(status_code=409, detail="I partecipanti sono cambiati: ricarica e riprova.")
    for intervallo in richiesta.intervalli:
        persona = persone[intervallo.partecipante_id]
        if (
            persona.famiglia is None or persona.famiglia.edizione_id != edizione_id
            or persona.stato_iscrizione == "Annullata"
            or persona.data_arrivo is None or persona.data_partenza is None
            or intervallo.arrivo < persona.data_arrivo or intervallo.partenza > persona.data_partenza
        ):
            raise HTTPException(status_code=409, detail="L'iscrizione è cambiata: ricarica e riprova.")

    obiettivi = {(stanza_id, notte) for (_, notte), (stanza_id, _) in piano.items()}
    occupazione: dict[tuple[int, date], set[int]] = {}
    da_rimuovere = []
    for assegnazione in esistenti:
        chiave = (assegnazione.partecipante_id, assegnazione.notte)
        if chiave in piano:
            if not piano[chiave][1]:
                raise HTTPException(
                    status_code=409, detail=f"La persona è già assegnata nella notte {assegnazione.notte}."
                )
            da_rimuovere.append(assegnazione)
        elif (assegnazione.stanza_id, assegnazione.notte) in obiettivi:
            occupazione.setdefault((assegnazione.stanza_id, assegnazione.notte), set()).add(assegnazione.partecipante_id)
    for (persona_id, notte), (stanza_id, _) in piano.items():
        occupazione.setdefault((stanza_id, notte), set()).add(persona_id)

    indisponibilita = db.query(IndisponibilitaStanze).filter(IndisponibilitaStanze.notte.in_(notti)).all()
    occupanti_ids = {persona_id for occupanti in occupazione.values() for persona_id in occupanti}
    fuori_struttura = {
        riga[0] for riga in db.query(SistemazionePartecipante.partecipante_id)
        .filter(SistemazionePartecipante.partecipante_id.in_(occupanti_ids),
                SistemazionePartecipante.dorme_altrove.is_(True)).all()
    }
    avvisi = set()
    contesto = []
    dettagli = []
    for (stanza_id, notte), occupanti in sorted(occupazione.items()):
        stanza = stanze_per_id[stanza_id]
        indisponibilita_notte = [riga for riga in indisponibilita if riga.notte == notte]
        if not stanza_disponibile(stanza, indisponibilita_notte):
            raise HTTPException(status_code=409, detail=f"La stanza è indisponibile nella notte {notte}.")
        if len(occupanti) > stanza.capienza:
            raise HTTPException(status_code=409, detail=f"Capienza insufficiente nella notte {notte}.")
        for persona_id in occupanti:
            persona = persone[persona_id]
            if (
                persona.famiglia is None or persona.famiglia.edizione_id != edizione_id
                or persona.stato_iscrizione == "Annullata" or persona_id in fuori_struttura
                or persona.data_arrivo is None or persona.data_partenza is None
                or not persona.data_arrivo <= notte < persona.data_partenza
            ):
                raise HTTPException(
                    status_code=409,
                    detail=f"La stanza contiene una sistemazione da verificare nella notte {notte}.",
                )
        dati = sorted(
            (p.id, p.famiglia_id, p.genere, p.nome, p.cognome)
            for p in (persone[id_] for id_ in occupanti)
        )
        contesto.append((stanza_id, notte.isoformat(), dati))
        richiede_valutazione = len(dati) > 1 and any(dato[2] not in ("M", "F") for dato in dati)
        mista = any(
            a[1] != b[1] and {a[2], b[2]} == {"M", "F"}
            for indice, a in enumerate(dati) for b in dati[indice + 1:]
        )
        if richiede_valutazione:
            avvisi.add("Sono presenti dati di genere mancanti o non indicati: valutare la condivisione.")
        if mista:
            avvisi.add("La stanza è condivisa da persone M e F di nuclei diversi.")
        if richiede_valutazione or mista:
            dettagli.append({
                "stanza": f"{stanza.piano.edificio.nome} / {stanza.piano.nome} / {stanza.nome}",
                "notte": notte.isoformat(),
                "persone": [
                    {"nome": f"{dato[3]} {dato[4]}", "genere": dato[2] or "non disponibile"}
                    for dato in dati
                ],
            })

    rappresentazione = {
        "intervalli": sorted(
            (i.partecipante_id, i.stanza_id, i.arrivo.isoformat(), i.partenza.isoformat(), i.sostituisci)
            for i in richiesta.intervalli
        ),
        "occupazione": contesto,
    }
    impronta = hashlib.sha256(json.dumps(rappresentazione, sort_keys=True).encode()).hexdigest()
    if avvisi and (
        not richiesta.conferma
        or not verifica_token_condivisione_stanze(richiesta.conferma, username, impronta)
    ):
        return {
            "status": "conferma_richiesta",
            "avvisi": sorted(avvisi),
            "dettagli": dettagli,
            "conferma": crea_token_condivisione_stanze(username, impronta),
        }

    try:
        for assegnazione in da_rimuovere:
            db.delete(assegnazione)
        db.flush()
        db.add_all([
            AssegnazioneStanza(partecipante_id=persona_id, stanza_id=stanza_id, notte=notte)
            for (persona_id, notte), (stanza_id, _) in piano.items()
        ])
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Assegnazioni cambiate: ricarica e riprova.") from exc
    return {"status": "ok", "notti_assegnate": len(piano)}
