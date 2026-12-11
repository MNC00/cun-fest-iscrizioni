import uuid

from sqlalchemy.orm import Session

from app.models import Edizione, OperazioneEdizione


class EdizioneNonAttivaError(Exception):
    pass


def registra_operazione(
    db: Session, edizione_id: int, tipo: str, riferimento_tecnico: str | None = None
) -> OperazioneEdizione:
    if not tipo or riferimento_tecnico == "":
        raise ValueError("Tipo e riferimento tecnico dell'operazione non validi.")
    edizione = (
        db.query(Edizione)
        .filter(Edizione.id == edizione_id, Edizione.stato == "attiva")
        .populate_existing()
        .with_for_update(read=True, of=Edizione)
        .one_or_none()
    )
    if edizione is None:
        raise EdizioneNonAttivaError("L'edizione non è più attiva.")
    operazione = OperazioneEdizione(
        edizione_id=edizione.id,
        tipo=tipo,
        riferimento_tecnico=uuid.uuid4().hex if riferimento_tecnico is None else riferimento_tecnico,
    )
    db.add(operazione)
    db.flush()
    return operazione
