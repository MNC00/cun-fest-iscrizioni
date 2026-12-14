import hashlib
import json
import logging
import uuid
from dataclasses import asdict, dataclass

from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (
    AssegnazioneStanza,
    CancellazioneEdizione,
    CancellazioneFile,
    EdificioStanze,
    Edizione,
    Famiglia,
    IndisponibilitaStanze,
    LogEvento,
    OperazioneEdizione,
    Operatore,
    Pagamento,
    Partecipante,
    PianoStanze,
    PeriodoEvento,
    PreferenzaStanzaNucleo,
    RicevutaPagamento,
    RicevutaPartecipante,
    SistemazionePartecipante,
    Stanza,
    Tariffa,
)
from app.storage_service import StorageServiceError, elimina_file_edizione, verifica_storage_edizione

logger = logging.getLogger(__name__)


class InventarioNonValidoError(Exception):
    pass


class CancellazioneNonDisponibileError(Exception):
    pass


@dataclass(frozen=True)
class InventarioEdizione:
    edizione_id: int
    famiglie: tuple[int, ...]
    partecipanti: tuple[int, ...]
    pagamenti: tuple[int, ...]
    ricevute: tuple[tuple[int, str], ...]
    periodi: tuple[int, ...]
    tariffe: tuple[int, ...]
    operazioni: tuple[int, ...]
    log: tuple[int, ...]
    preferenze_stanza: tuple[int, ...]
    edifici: tuple[int, ...]
    piani: tuple[int, ...]
    stanze: tuple[int, ...]
    indisponibilita: tuple[int, ...]
    assegnazioni: tuple[int, ...]
    sistemazioni: tuple[int, ...]


def _percorso_valido(percorso: str) -> bool:
    if not percorso or "%" in percorso:
        return False
    if any(c in percorso for c in ("\\", "?", "#")):
        return False
    if any(ord(c) < 32 or ord(c) == 127 for c in percorso):
        return False
    return all(componente not in ("", ".", "..") for componente in percorso.split("/"))


def inventario_edizione(db: Session, edizione_id: int) -> InventarioEdizione:
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if edizione is None:
        raise InventarioNonValidoError("Edizione chiusa non trovata.")

    famiglie = tuple(r[0] for r in db.query(Famiglia.id).filter_by(edizione_id=edizione_id).order_by(Famiglia.id))
    partecipanti = tuple(
        r[0] for r in db.query(Partecipante.id)
        .filter(Partecipante.famiglia_id.in_(famiglie)).order_by(Partecipante.id)
    )
    pagamenti = tuple(
        r[0] for r in db.query(Pagamento.id)
        .filter(Pagamento.partecipante_id.in_(partecipanti)).order_by(Pagamento.id)
    )
    ricevute = tuple(
        (r.id, r.storage_path) for r in db.query(RicevutaPagamento.id, RicevutaPagamento.storage_path)
        .filter(RicevutaPagamento.famiglia_id.in_(famiglie)).order_by(RicevutaPagamento.id)
    )
    ricevuta_ids = tuple(r[0] for r in ricevute)
    periodi = tuple(
        r[0] for r in db.query(PeriodoEvento.id).filter_by(edizione_id=edizione_id).order_by(PeriodoEvento.id)
    )
    tariffe = tuple(
        r[0] for r in db.query(Tariffa.id).filter_by(edizione_id=edizione_id).order_by(Tariffa.id)
    )
    operazioni = tuple(
        r[0] for r in db.query(OperazioneEdizione.id)
        .filter_by(edizione_id=edizione_id).order_by(OperazioneEdizione.id)
    )
    preferenze_stanza = tuple(
        r[0] for r in db.query(PreferenzaStanzaNucleo.id)
        .filter(PreferenzaStanzaNucleo.famiglia_id.in_(famiglie)).order_by(PreferenzaStanzaNucleo.id)
    )
    edifici = tuple(
        r[0] for r in db.query(EdificioStanze.id)
        .filter_by(edizione_id=edizione_id).order_by(EdificioStanze.id)
    )
    piani = tuple(
        r[0] for r in db.query(PianoStanze.id)
        .filter(PianoStanze.edificio_id.in_(edifici)).order_by(PianoStanze.id)
    )
    stanze = tuple(
        r[0] for r in db.query(Stanza.id).filter(Stanza.piano_id.in_(piani)).order_by(Stanza.id)
    )
    indisponibilita = tuple(
        r[0] for r in db.query(IndisponibilitaStanze.id)
        .filter(or_(
            IndisponibilitaStanze.edificio_id.in_(edifici),
            IndisponibilitaStanze.piano_id.in_(piani),
            IndisponibilitaStanze.stanza_id.in_(stanze),
        )).order_by(IndisponibilitaStanze.id)
    )
    collegamenti_stanze = (
        db.query(AssegnazioneStanza.id, AssegnazioneStanza.partecipante_id, AssegnazioneStanza.stanza_id)
        .filter(or_(
            AssegnazioneStanza.partecipante_id.in_(partecipanti),
            AssegnazioneStanza.stanza_id.in_(stanze),
        )).order_by(AssegnazioneStanza.id).all()
    )
    if any(persona not in partecipanti or stanza not in stanze for _, persona, stanza in collegamenti_stanze):
        raise InventarioNonValidoError("Le assegnazioni collegano edizioni diverse.")
    assegnazioni = tuple(r[0] for r in collegamenti_stanze)
    sistemazioni = tuple(
        r[0] for r in db.query(SistemazionePartecipante.partecipante_id)
        .filter(SistemazionePartecipante.partecipante_id.in_(partecipanti))
        .order_by(SistemazionePartecipante.partecipante_id)
    )

    if db.query(OperazioneEdizione.id).filter(
        OperazioneEdizione.edizione_id == edizione_id,
        OperazioneEdizione.stato.in_(("in_corso", "incerta")),
    ).first():
        raise InventarioNonValidoError("Sono presenti operazioni in corso o dall'esito incerto.")

    collegamenti = (
        db.query(RicevutaPagamento.famiglia_id, Partecipante.famiglia_id)
        .select_from(RicevutaPartecipante)
        .outerjoin(RicevutaPagamento, RicevutaPagamento.id == RicevutaPartecipante.ricevuta_id)
        .outerjoin(Partecipante, Partecipante.id == RicevutaPartecipante.partecipante_id)
        .filter(or_(
            RicevutaPartecipante.ricevuta_id.in_(ricevuta_ids),
            RicevutaPartecipante.partecipante_id.in_(partecipanti),
        ))
        .all()
    )
    if any(famiglia_ricevuta is None or famiglia_ricevuta != famiglia_partecipante
           for famiglia_ricevuta, famiglia_partecipante in collegamenti):
        raise InventarioNonValidoError("I collegamenti delle ricevute non sono coerenti.")

    percorsi = tuple(percorso for _, percorso in ricevute)
    if any(not _percorso_valido(percorso) for percorso in percorsi) or len(set(percorsi)) != len(percorsi):
        raise InventarioNonValidoError("I riferimenti Storage non sono validi o sono duplicati.")
    if db.query(RicevutaPagamento.id).filter(
        RicevutaPagamento.storage_path.in_(percorsi),
        ~RicevutaPagamento.id.in_(ricevuta_ids),
    ).first():
        raise InventarioNonValidoError("Un riferimento Storage appartiene anche a un'altra edizione.")

    oggetti = {
        "famiglia": famiglie,
        "partecipante": partecipanti,
        "pagamento": pagamenti,
        "ricevuta_pagamento": ricevuta_ids,
        "periodo_evento": periodi,
        "tariffa": tariffe,
        "operazione_edizione": operazioni,
        "edizione": (edizione_id,),
    }
    condizioni = [
        and_(LogEvento.oggetto_tipo == tipo, LogEvento.oggetto_id.in_(ids))
        for tipo, ids in oggetti.items() if ids
    ]
    log = tuple(
        r[0] for r in db.query(LogEvento.id).filter(or_(*condizioni)).order_by(LogEvento.id)
    )
    return InventarioEdizione(
        edizione_id, famiglie, partecipanti, pagamenti, ricevute, periodi, tariffe, operazioni, log,
        preferenze_stanza, edifici, piani, stanze, indisponibilita, assegnazioni, sistemazioni,
    )


def _impronta(inventario: InventarioEdizione) -> str:
    contenuto = json.dumps(asdict(inventario), sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(contenuto.encode("utf-8")).hexdigest()


def _admin_attivo(db: Session, username: str) -> bool:
    return db.query(Operatore.id).filter_by(username=username, attivo=True, is_admin=True).with_for_update().first() is not None


def prepara_cancellazione(db: Session, edizione_id: int, username: str) -> CancellazioneEdizione:
    configurazione = verifica_storage_edizione()
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").with_for_update().one_or_none()
    if not edizione or not _admin_attivo(db, username):
        raise CancellazioneNonDisponibileError("Edizione o amministratore non più disponibili.")
    if db.query(CancellazioneEdizione.id).filter_by(edizione_id=edizione_id).first():
        raise CancellazioneNonDisponibileError("È già presente una procedura per questa edizione.")
    inventario = inventario_edizione(db, edizione_id)
    procedura = CancellazioneEdizione(
        edizione_id=edizione_id,
        configurazione_storage=configurazione,
        impronta_inventario=_impronta(inventario),
    )
    try:
        db.add(procedura)
        db.flush()
        db.add_all([
            CancellazioneFile(cancellazione_id=procedura.id, ricevuta_id=ricevuta_id, percorso=percorso)
            for ricevuta_id, percorso in inventario.ricevute
        ])
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise CancellazioneNonDisponibileError("La procedura è già stata avviata o i dati sono cambiati.") from exc
    return procedura


def _procedura_bloccata(db: Session, edizione_id: int) -> CancellazioneEdizione:
    procedura = (
        db.query(CancellazioneEdizione).filter_by(edizione_id=edizione_id)
        .populate_existing().with_for_update().one_or_none()
    )
    if procedura is None:
        raise CancellazioneNonDisponibileError("Procedura non trovata.")
    return procedura


def _verifica_inventario(db: Session, procedura: CancellazioneEdizione) -> InventarioEdizione:
    inventario = inventario_edizione(db, procedura.edizione_id)
    file_salvati = tuple(
        (r.ricevuta_id, r.percorso) for r in db.query(CancellazioneFile)
        .filter_by(cancellazione_id=procedura.id).order_by(CancellazioneFile.ricevuta_id)
    )
    if _impronta(inventario) != procedura.impronta_inventario or file_salvati != inventario.ricevute:
        raise CancellazioneNonDisponibileError("I dati dell'edizione sono cambiati: verifica necessaria.")
    return inventario


def _blocca_procedura(db: Session, edizione_id: int, esecuzione: str, messaggio: str, file_id: int | None = None) -> None:
    procedura = _procedura_bloccata(db, edizione_id)
    if procedura.stato != "in_corso" or procedura.esecuzione != esecuzione:
        db.rollback()
        raise CancellazioneNonDisponibileError("La procedura è stata modificata da un altro amministratore.")
    if file_id is not None:
        file = db.query(CancellazioneFile).filter_by(id=file_id, cancellazione_id=procedura.id).one()
        if file.stato == "in_corso":
            file.stato = "incerta"
    procedura.stato = "bloccata"
    procedura.esecuzione = None
    procedura.messaggio = messaggio
    db.commit()


def esegui_cancellazione(db: Session, edizione_id: int, username: str) -> bool:
    configurazione = verifica_storage_edizione()
    procedura = _procedura_bloccata(db, edizione_id)
    if not _admin_attivo(db, username):
        raise CancellazioneNonDisponibileError("Amministratore non più attivo.")
    if procedura.configurazione_storage != configurazione:
        raise CancellazioneNonDisponibileError("La configurazione Storage è cambiata.")
    if procedura.stato == "in_corso":
        raise CancellazioneNonDisponibileError("La procedura è già in corso.")
    if db.query(CancellazioneFile.id).filter(
        CancellazioneFile.cancellazione_id == procedura.id,
        CancellazioneFile.stato.in_(("in_corso", "incerta")),
    ).first():
        raise CancellazioneNonDisponibileError("È necessario accertare prima l'esito del file in sospeso.")
    _verifica_inventario(db, procedura)
    esecuzione = uuid.uuid4().hex
    procedura.stato = "in_corso"
    procedura.esecuzione = esecuzione
    procedura.messaggio = None
    db.commit()

    while True:
        procedura = _procedura_bloccata(db, edizione_id)
        if procedura.stato != "in_corso" or procedura.esecuzione != esecuzione:
            db.rollback()
            raise CancellazioneNonDisponibileError("La procedura è stata modificata da un altro amministratore.")
        if not _admin_attivo(db, username):
            db.rollback()
            _blocca_procedura(db, edizione_id, esecuzione, "Amministratore non più attivo.")
            return False
        try:
            _verifica_inventario(db, procedura)
        except (InventarioNonValidoError, CancellazioneNonDisponibileError) as exc:
            db.rollback()
            _blocca_procedura(db, edizione_id, esecuzione, str(exc))
            return False
        file = (
            db.query(CancellazioneFile).filter_by(cancellazione_id=procedura.id, stato="da_eliminare")
            .order_by(CancellazioneFile.id).first()
        )
        if file is None:
            db.rollback()
            return _finalizza_cancellazione(db, edizione_id, username, esecuzione)
        file_id, percorso = file.id, file.percorso
        file.stato = "in_corso"
        db.commit()

        try:
            elimina_file_edizione(percorso, configurazione)
        except StorageServiceError as exc:
            _blocca_procedura(db, edizione_id, esecuzione, str(exc), file_id)
            return False
        procedura = _procedura_bloccata(db, edizione_id)
        if procedura.stato != "in_corso" or procedura.esecuzione != esecuzione:
            db.rollback()
            raise CancellazioneNonDisponibileError("La procedura è stata modificata durante la verifica.")
        file = db.query(CancellazioneFile).filter_by(id=file_id, cancellazione_id=procedura.id).one()
        if file.stato != "in_corso":
            db.rollback()
            raise CancellazioneNonDisponibileError("Lo stato del file è cambiato durante la cancellazione.")
        file.stato = "eliminato"
        db.commit()


def risolvi_cancellazione(
    db: Session, edizione_id: int, username: str, file_id: int | None, esito: str, attestazione: str | None,
) -> None:
    if attestazione != "confermo" or esito not in ("avvenuto", "non_avvenuto", "interrotta"):
        raise CancellazioneNonDisponibileError("Attestazione o esito non validi.")
    procedura = _procedura_bloccata(db, edizione_id)
    if not _admin_attivo(db, username):
        raise CancellazioneNonDisponibileError("Amministratore non più attivo.")
    if procedura.stato not in ("in_corso", "bloccata"):
        raise CancellazioneNonDisponibileError("La procedura non richiede una verifica.")
    file_incerti = db.query(CancellazioneFile).filter(
        CancellazioneFile.cancellazione_id == procedura.id,
        CancellazioneFile.stato.in_(("in_corso", "incerta")),
    ).all()
    if file_id is None:
        if esito != "interrotta" or file_incerti or procedura.stato != "in_corso":
            raise CancellazioneNonDisponibileError("La procedura non può essere sbloccata in questo stato.")
    else:
        if len(file_incerti) != 1 or file_incerti[0].id != file_id or esito == "interrotta":
            raise CancellazioneNonDisponibileError("File o esito non validi.")
        file_incerti[0].stato = "eliminato" if esito == "avvenuto" else "da_eliminare"
    procedura.stato = "pronta"
    procedura.esecuzione = None
    procedura.messaggio = "Esito attestato. Riprendi la procedura esplicitamente."
    db.commit()


def _finalizza_cancellazione(db: Session, edizione_id: int, username: str, esecuzione: str) -> bool:
    try:
        configurazione = verifica_storage_edizione()
    except StorageServiceError as exc:
        _blocca_procedura(db, edizione_id, esecuzione, str(exc))
        return False
    try:
        procedura = _procedura_bloccata(db, edizione_id)
        edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").with_for_update().one_or_none()
        if (
            not edizione or not _admin_attivo(db, username)
            or procedura.stato != "in_corso" or procedura.esecuzione != esecuzione
            or procedura.configurazione_storage != configurazione
        ):
            raise CancellazioneNonDisponibileError("Condizioni di finalizzazione non più valide.")
        if db.query(CancellazioneFile.id).filter(
            CancellazioneFile.cancellazione_id == procedura.id,
            CancellazioneFile.stato != "eliminato",
        ).first():
            raise CancellazioneNonDisponibileError("Non tutti i file risultano eliminati.")
        inventario = _verifica_inventario(db, procedura)
        db.query(AssegnazioneStanza).filter(AssegnazioneStanza.id.in_(inventario.assegnazioni)).delete(synchronize_session=False)
        db.query(SistemazionePartecipante).filter(
            SistemazionePartecipante.partecipante_id.in_(inventario.sistemazioni)
        ).delete(synchronize_session=False)
        db.query(IndisponibilitaStanze).filter(
            IndisponibilitaStanze.id.in_(inventario.indisponibilita)
        ).delete(synchronize_session=False)
        db.query(Stanza).filter(Stanza.id.in_(inventario.stanze)).delete(synchronize_session=False)
        db.query(PianoStanze).filter(PianoStanze.id.in_(inventario.piani)).delete(synchronize_session=False)
        db.query(EdificioStanze).filter(EdificioStanze.id.in_(inventario.edifici)).delete(synchronize_session=False)
        db.query(PreferenzaStanzaNucleo).filter(
            PreferenzaStanzaNucleo.id.in_(inventario.preferenze_stanza)
        ).delete(synchronize_session=False)
        db.query(LogEvento).filter(LogEvento.id.in_(inventario.log)).delete(synchronize_session=False)
        db.query(CancellazioneFile).filter_by(cancellazione_id=procedura.id).delete(synchronize_session=False)
        db.query(RicevutaPartecipante).filter(
            RicevutaPartecipante.ricevuta_id.in_([r[0] for r in inventario.ricevute])
        ).delete(synchronize_session=False)
        db.query(Pagamento).filter(Pagamento.id.in_(inventario.pagamenti)).delete(synchronize_session=False)
        db.query(RicevutaPagamento).filter(
            RicevutaPagamento.id.in_([r[0] for r in inventario.ricevute])
        ).delete(synchronize_session=False)
        db.query(Partecipante).filter(Partecipante.id.in_(inventario.partecipanti)).delete(synchronize_session=False)
        db.query(Famiglia).filter(Famiglia.id.in_(inventario.famiglie)).delete(synchronize_session=False)
        db.query(PeriodoEvento).filter(PeriodoEvento.id.in_(inventario.periodi)).delete(synchronize_session=False)
        db.query(Tariffa).filter(Tariffa.id.in_(inventario.tariffe)).delete(synchronize_session=False)
        db.query(OperazioneEdizione).filter(OperazioneEdizione.id.in_(inventario.operazioni)).delete(synchronize_session=False)
        db.delete(procedura)
        db.flush()
        db.delete(edizione)
        db.commit()
        return True
    except (InventarioNonValidoError, CancellazioneNonDisponibileError, SQLAlchemyError) as exc:
        db.rollback()
        logger.error("Finalizzazione della cancellazione non riuscita: %s", type(exc).__name__)
        _blocca_procedura(
            db, edizione_id, esecuzione,
            "Finalizzazione non riuscita: i dati sono conservati; verifica i file già eliminati.",
        )
        return False
