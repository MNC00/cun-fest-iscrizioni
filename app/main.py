from dataclasses import asdict
from datetime import date, datetime, timedelta
import logging
import math
import os
import uuid
from typing import Annotated
from urllib.parse import urlencode, urlsplit

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import (
    SESSION_COOKIE_NAME,
    crea_token_edizioni,
    create_session_token,
    get_current_operatore_is_admin,
    get_current_operatore_username,
    hash_password,
    verifica_token_edizioni,
    verify_password,
)
from app.calcolo import (
    CalcoloPrezzoError,
    calcola_prezzo_partecipante,
    genera_report_pasti,
    conta_bosco_domenica,
    ottieni_periodo_evento,
)
from app.database import get_db
from app.drive_service import DriveServiceError, carica_ricevuta_drive, normalizza_id_cartella
from app.eliminazione_edizioni import (
    CancellazioneNonDisponibileError,
    InventarioNonValidoError,
    esegui_cancellazione,
    inventario_edizione,
    prepara_cancellazione,
    risolvi_cancellazione,
)
from app.export_pernottanti import genera_excel, seleziona_pernottanti
from app.export_stanze import genera_excel_stanze, riepilogo_sistemazioni
from app.gestione_stanze import (
    applica_assegnazioni,
    chiave_piano,
    notti_ordinarie as _notti_ordinarie,
    posti_liberi_stanza as _posti_liberi_stanza,
    quadro_sistemazioni,
    riepilogo_persone,
    sintesi_per_edificio,
    stanza_disponibile as _stanza_disponibile,
    suggerimenti_nucleo,
)
from app.email_service import (
    EmailNonInviataError,
    EmailServiceError,
    formatta_data_italiana,
    formatta_pasto,
    invia_aggiornamento_prezzo,
    invia_annullamento,
    invia_annullamento_nucleo,
    invia_comunicazione_massa,
    invia_conferma_nucleo,
)
from app.models import (
    STATI_ISCRIZIONE,
    STATO_DA_CALCOLARE,
    AssegnazioneStanza,
    CancellazioneEdizione,
    CancellazioneFile,
    Edizione,
    EdificioStanze,
    Famiglia,
    ImpostazioneApp,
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
from app.operazioni_edizione import EdizioneNonAttivaError, registra_operazione
from app.pagamenti import sincronizza_pagamento
from app.ricerca_partecipanti import (
    FiltriNonValidi,
    FiltriRicerca,
    STATI_PAGAMENTO,
    conta_risultati,
    ricerca_partecipanti,
)
from app.schemas import (
    IscrizioneFamigliaRequest, PeriodoBozzaRequest, RichiestaAssegnazioniStanze,
    RichiestaConfigurazioneBozza, RichiestaCopiaStruttureBozza,
    RichiestaIndisponibilitaMultiple, RichiestaStanzeMultiple, TariffaBozzaRequest,
)
from app.storage_service import StorageServiceError, carica_file, elimina_file, scarica_file

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI(title="CUN Fest Iscrizioni")


@app.exception_handler(EdizioneNonAttivaError)
async def gestisci_edizione_non_attiva(request: Request, exc: EdizioneNonAttivaError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

TIPI_EVENTO_LABELS = {
    "precun": "PreCunFest",
    "campo_famiglie": "Campo Famiglie",
    "cun_fest": "CunFest",
    "pranzo_cun": "Solo pranzo CUN",
}
templates.env.globals["TIPI_EVENTO_LABELS"] = TIPI_EVENTO_LABELS

# Campo booleano di Partecipante corrispondente a ciascun valore del filtro
# "evento" usato nelle pagine operatore (dashboard, pagamenti, comunicazioni).
CAMPO_EVENTO = {
    "precun": "flag_precun",
    "campo_famiglie": "flag_campo_famiglie",
    "cun_fest": "flag_cun_fest",
    "pranzo_cun": "flag_solo_pranzo_cun",
}
templates.env.globals["CAMPO_EVENTO"] = CAMPO_EVENTO
# Usata da _nav.html per mostrare/nascondere il link "Configurazione" senza
# dover passare is_admin nel context di ogni singola route.
templates.env.globals["is_admin_operatore"] = get_current_operatore_is_admin
templates.env.globals["STATI_ISCRIZIONE"] = STATI_ISCRIZIONE

# Sul form pubblico il partecipante sceglie solo la zona di provenienza geografica
# (Nord/Centro/Sud): la fascia di prezzo effettiva (usata per il calcolo) ne è
# derivata automaticamente, così l'utente non deve conoscere la terminologia
# interna "Nord"/"Altro" come categoria tariffaria. Centro e Sud confluiscono
# nella stessa fascia ("Altro").
MAPPA_ZONA_FASCIA = {
    "Nord": "Nord",
    "Centro": "Altro",
    "Sud": "Altro",
}
# Provenienze selezionabili (stesse del form pubblico), usate anche dai filtri.
PROVENIENZE = list(MAPPA_ZONA_FASCIA)
templates.env.globals["PROVENIENZE"] = PROVENIENZE


def _deriva_fascia_da_zona(zona_provenienza: str | None, fascia_dichiarata: str) -> str:
    """Deriva la fascia di prezzo dalla zona di provenienza del partecipante.

    Se la zona non è tra quelle note (Nord/Centro/Sud) — es. iscrizioni via
    /modifica-iscrizione o estensioni che non passano dal form pubblico —
    mantiene la fascia dichiarata esplicitamente nella richiesta.
    """
    return MAPPA_ZONA_FASCIA.get(zona_provenienza, fascia_dichiarata)


def _edizione_attiva_con_blocco(
    db: Session,
    *,
    status_assenza: int = 409,
    dettaglio_assenza: str = "Nessuna edizione attiva: iscrizioni non disponibili.",
) -> Edizione:
    edizione = (
        db.query(Edizione).filter(Edizione.stato == "attiva")
        .populate_existing().with_for_update(read=True, of=Edizione).one_or_none()
    )
    if not edizione:
        raise HTTPException(status_code=status_assenza, detail=dettaglio_assenza)
    return edizione


def _periodi_evento_dict(db: Session) -> dict:
    """Ritorna {tipo_evento: {"min": iso|None, "max": iso|None}} per tutti gli
    eventi configurati in periodi_evento, usato dal form pubblico per
    restringere via JS le date in base agli eventi selezionati dall'utente."""
    righe = db.query(PeriodoEvento).filter(PeriodoEvento.edizione.has(Edizione.stato == "attiva")).all()
    return {
        riga.tipo_evento: {
            "min": riga.data_inizio.isoformat() if riga.data_inizio else None,
            "max": riga.data_fine.isoformat() if riga.data_fine else None,
        }
        for riga in righe
    }


def _valida_date_eventi(
    db: Session,
    componenti: list[str],
    data_arrivo: date | None,
    data_partenza: date | None,
    solo_pranzo: bool = False,
) -> tuple[date, date]:
    if solo_pranzo:
        inizio, fine = ottieni_periodo_evento(db, ["pranzo_cun"])
        if not inizio or (fine and fine < inizio):
            raise ValueError("Il periodo di Solo pranzo CUN non è disponibile. Contatta gli organizzatori.")
        return inizio, fine or inizio

    if not componenti:
        raise ValueError("Seleziona almeno un evento.")

    periodi = []
    for componente in componenti:
        inizio, fine = ottieni_periodo_evento(db, [componente])
        if not inizio or not fine or fine < inizio:
            raise ValueError(
                f"Il periodo di {TIPI_EVENTO_LABELS[componente]} non è disponibile. "
                "Contatta gli organizzatori."
            )
        periodi.append((inizio, fine))

    if not data_arrivo or not data_partenza:
        raise ValueError("Data di arrivo e di partenza sono obbligatorie.")
    if data_partenza < data_arrivo:
        raise ValueError("La data di partenza non può precedere la data di arrivo.")

    data_min = min(inizio for inizio, _ in periodi)
    data_max = max(fine for _, fine in periodi)
    for etichetta, valore in (("arrivo", data_arrivo), ("partenza", data_partenza)):
        if not data_min <= valore <= data_max:
            raise ValueError(
                f"Data di {etichetta} fuori dal periodo degli eventi "
                f"({data_min.strftime('%d/%m/%Y')} - {data_max.strftime('%d/%m/%Y')})."
            )
    return data_arrivo, data_partenza


def _richiedi_operatore_admin(request: Request) -> tuple[str | None, RedirectResponse | None]:
    """Verifica che l'operatore sia loggato e amministratore.

    Ritorna (username, None) se autorizzato, oppure (None, redirect_a_login)
    se non loggato. Solleva HTTPException 403 se loggato ma non amministratore.
    """
    username = get_current_operatore_username(request)
    if not username:
        return None, RedirectResponse(url="/login", status_code=303)
    if not get_current_operatore_is_admin(request):
        raise HTTPException(status_code=403, detail="Sezione riservata agli amministratori.")
    return username, None


def _ottieni_o_crea_token_ricevute(famiglia: Famiglia, db: Session) -> str:
    """Ritorna il token di accesso alla pagina pubblica di upload ricevute della
    famiglia, generandolo (e salvandolo) al primo utilizzo se non esiste ancora
    (es. famiglie create prima dell'introduzione di questa funzionalità)."""
    if not famiglia.token_ricevute:
        famiglia.token_ricevute = uuid.uuid4().hex
        db.add(famiglia)
        db.commit()
        db.refresh(famiglia)
    return famiglia.token_ricevute


def _contesto_email_partecipante(partecipante: Partecipante, db: Session) -> dict:
    """Costruisce il contesto per le email di conferma/aggiornamento prezzo di un partecipante."""
    base_url = os.getenv("BASE_URL", "").rstrip("/")
    link_annullamento = (
        f"{base_url}/annulla/{partecipante.token_annullamento}"
        if base_url and partecipante.token_annullamento
        else None
    )
    link_ricevute = (
        f"{base_url}/ricevute/{_ottieni_o_crea_token_ricevute(partecipante.famiglia, db)}"
        if base_url
        else None
    )
    return {
        "nome": partecipante.nome,
        "anno": (partecipante.data_arrivo or date.today()).year,
        "hasPrezzo": partecipante.prezzo_netto is not None,
        "isSoloPranzo": bool(partecipante.flag_solo_pranzo_cun),
        "dataArrivoFormattata": formatta_data_italiana(partecipante.data_arrivo),
        "pastoArrivo": formatta_pasto(partecipante.pasto_arrivo),
        "dataPartenzaFormattata": formatta_data_italiana(partecipante.data_partenza),
        "pastoPartenza": formatta_pasto(partecipante.pasto_partenza),
        "prezzo": float(partecipante.prezzo_netto) if partecipante.prezzo_netto is not None else None,
        "linkAnnullamento": link_annullamento,
        "linkRicevute": link_ricevute,
    }


@app.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="base.html",
        context={"title": "CUN Fest"},
    )


@app.get("/stato-avvio")
async def stato_avvio(request: Request):
    origine = os.getenv("ORIGINE_ACCOGLIENZA", "")
    if origine:
        try:
            parti = urlsplit(origine)
            if (
                parti.scheme != "https"
                or not parti.hostname
                or parti.username is not None
                or parti.password is not None
                or parti.path
                or parti.query
                or parti.fragment
                or any(carattere.isspace() or carattere in "?#\\" for carattere in origine)
            ):
                raise ValueError
            _ = parti.port
        except ValueError:
            raise RuntimeError("ORIGINE_ACCOGLIENZA deve essere un'origine HTTPS senza percorso o credenziali") from None

    headers = {"Cache-Control": "no-store", "Vary": "Origin"}
    if origine and request.headers.get("origin") == origine:
        headers["Access-Control-Allow-Origin"] = origine
    return JSONResponse(
        {"servizio": "cun-fest-iscrizioni", "stato": "pronto"},
        headers=headers,
    )


@app.get("/iscriviti")
def form_iscrizione(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request,
        name="form_iscrizione.html",
        context={
            "title": "Iscrizione CUN Fest",
            "periodi_eventi": _periodi_evento_dict(db),
        },
    )


@app.get("/test-db-models")
def test_db_models(db: Session = Depends(get_db)):
    tariffe_count = db.query(Tariffa).filter(Tariffa.edizione.has(Edizione.stato == "attiva")).count()
    return {"tariffe_count": tariffe_count, "status": "ok"}


@app.post("/iscriviti")
def iscriviti(payload: IscrizioneFamigliaRequest, db: Session = Depends(get_db)):
    try:
        edizione = _edizione_attiva_con_blocco(db)
        date_convalidate = []
        for p in payload.partecipanti:
            componenti = [
                evento
                for evento, attivo in (
                    ("precun", p.flag_precun),
                    ("campo_famiglie", p.flag_campo_famiglie),
                    ("cun_fest", p.flag_cun_fest),
                )
                if attivo
            ]
            try:
                date_convalidate.append(
                    _valida_date_eventi(
                        db, componenti, p.data_arrivo, p.data_partenza, p.flag_solo_pranzo_cun
                    )
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=f"{p.nome} {p.cognome}: {exc}") from exc

        if payload.famiglia_esistente_email:
            famiglia = (
                db.query(Famiglia)
                .filter(
                    Famiglia.edizione_id == edizione.id,
                    func.lower(Famiglia.email) == payload.famiglia_esistente_email.lower(),
                )
                .first()
            )
            if not famiglia:
                raise HTTPException(
                    status_code=404,
                    detail="Nessun nucleo familiare trovato con questa email. Verifica di aver "
                    "inserito l'email usata nella prima iscrizione.",
                )
        else:
            famiglia = Famiglia(
                edizione_id=edizione.id,
                referente_nome=payload.referente.nome,
                referente_cognome=payload.referente.cognome,
                email=payload.referente.email,
                telefono=payload.referente.telefono,
                zona_provenienza=payload.referente.zona_provenienza,
            )
            db.add(famiglia)
            db.flush()  # ottiene famiglia.id prima del commit

        if payload.preferenza_stanza_nucleo and payload.preferenza_stanza_nucleo.strip():
            db.add(PreferenzaStanzaNucleo(
                famiglia_id=famiglia.id,
                testo=payload.preferenza_stanza_nucleo.strip(),
            ))

        partecipanti_ids = []
        partecipanti_creati = []
        for p, (data_arrivo, data_partenza) in zip(payload.partecipanti, date_convalidate):
            partecipante = Partecipante(
                famiglia_id=famiglia.id,
                nome=p.nome,
                cognome=p.cognome,
                genere=p.genere,
                preferenza_stanza=p.preferenza_stanza,
                data_nascita=p.data_nascita,
                luogo_nascita=p.luogo_nascita,
                zona_provenienza=p.zona_provenienza,
                data_arrivo=data_arrivo,
                data_partenza=data_partenza,
                pasto_arrivo=p.pasto_arrivo,
                pasto_partenza=p.pasto_partenza,
                flag_solo_pranzo_cun=p.flag_solo_pranzo_cun,
                flag_bosco_domenica=p.flag_bosco_domenica,
                flag_cena_ristorante_domenica=p.flag_cena_ristorante_domenica,
                flag_precun=p.flag_precun,
                flag_campo_famiglie=p.flag_campo_famiglie,
                flag_cun_fest=p.flag_cun_fest,
                note=p.note,
                fascia_prezzo=_deriva_fascia_da_zona(p.zona_provenienza, p.fascia_prezzo),
                token_annullamento=uuid.uuid4().hex,
            )
            db.add(partecipante)
            db.flush()
            sincronizza_pagamento(partecipante, db)
            partecipanti_ids.append(partecipante.id)
            partecipanti_creati.append(partecipante)

        operazione = registra_operazione(db, edizione.id, "conferma_iscrizione")
        operazione.oggetto_tipo = "famiglia"
        operazione.oggetto_id = famiglia.id
        db.commit()

        for partecipante in partecipanti_creati:
            try:
                calcola_prezzo_partecipante(partecipante, db)
                sincronizza_pagamento(partecipante, db)
                db.commit()
            except CalcoloPrezzoError as exc:
                db.rollback()
                logger.info(
                    "Prezzo non calcolabile in fase di iscrizione per partecipante %s: %s",
                    partecipante.id,
                    exc,
                )
            except Exception:
                db.rollback()
                logger.exception(
                    "Errore inatteso nel calcolo iniziale del prezzo per partecipante %s",
                    partecipante.id,
                )

        avviso_email = None
        try:
            try:
                contesti = [_contesto_email_partecipante(p, db) for p in partecipanti_creati]
            except Exception as exc:
                db.rollback()
                raise EmailNonInviataError(
                    f"Preparazione dei dati della conferma non riuscita ({type(exc).__name__})."
                ) from exc
            invia_conferma_nucleo(
                email=famiglia.email,
                contesti=contesti,
                riferimento_tecnico=operazione.riferimento_tecnico,
            )
            operazione.stato = "conclusa"
        except EmailNonInviataError as exc:
            operazione.stato = "conclusa"
            operazione.esito_accertato = "non_avvenuto"
            avviso_email = "Iscrizione registrata, ma l'email di conferma non è stata inviata. Contatta gli organizzatori."
            logger.error("Conferma iscrizione non inviata: %s", exc)
        except EmailServiceError as exc:
            operazione.stato = "incerta"
            avviso_email = "Iscrizione registrata, ma l'esito dell'email di conferma non è certo. Contatta gli organizzatori."
            logger.error(
                "Conferma iscrizione con esito incerto: %s", exc
            )
        except Exception as exc:
            operazione.stato = "incerta"
            avviso_email = "Iscrizione registrata, ma l'esito dell'email di conferma non è certo. Contatta gli organizzatori."
            logger.error("Conferma iscrizione con esito incerto: errore inatteso (%s).", type(exc).__name__)
        db.commit()

        return {
            "status": "ok",
            "famiglia_id": famiglia.id,
            "partecipanti_ids": partecipanti_ids,
            "avviso_email": avviso_email,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/login")
def login_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"title": "Login operatori", "errore": None},
    )


@app.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    username = username.strip()
    operatore = db.query(Operatore).filter(Operatore.username == username).first()

    if not operatore or not operatore.attivo or not verify_password(password, operatore.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"title": "Login operatori", "errore": "Username o password non validi."},
            status_code=401,
        )

    token = create_session_token(operatore.username, is_admin=bool(operatore.is_admin))
    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 8,
    )
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


def _filtri_da_dati(dati, stato_default: str = "attivi") -> FiltriRicerca:
    parametri = {}
    for nome, valore in dati.items():
        if not isinstance(valore, str):
            raise HTTPException(status_code=422, detail="Parametri di ricerca non validi.")
        parametri[nome] = valore
    ordinamento = parametri.pop("ordinamento", "")
    if ordinamento:
        parti = ordinamento.split(":")
        if len(parti) != 2:
            raise HTTPException(status_code=422, detail="Ordinamento non valido.")
        parametri["ordina"], parametri["direzione"] = parti
    try:
        return FiltriRicerca.da_parametri(parametri, stato_default=stato_default)
    except FiltriNonValidi as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _pagina_ricerca(
    request: Request, db: Session, username: str, edizione: Edizione | None,
    filtri: FiltriRicerca, storico: bool, msg: str | None = None,
):
    risultati = ricerca_partecipanti(db, edizione.id, filtri) if edizione else []
    selezione_filtrata = seleziona_pernottanti(risultati)
    selezione_completa = seleziona_pernottanti(
        ricerca_partecipanti(db, edizione.id, FiltriRicerca(stato="tutti")) if edizione else []
    )
    totale, nuclei, singoli = conta_risultati(risultati)
    famiglie = list({r.partecipante.famiglia_id: r.partecipante.famiglia for r in risultati}.values())
    return templates.TemplateResponse(
        request=request,
        name="storico_edizione.html" if storico else "dashboard.html",
        context={
            "title": "Storico edizione" if storico else "Dashboard operatori",
            "username": username, "edizione": edizione, "storico": storico,
            "risultati": risultati, "famiglie": famiglie, "filtri": filtri,
            "stati_pagamento": STATI_PAGAMENTO, "msg": msg,
            "totale_partecipanti": totale, "nuclei_familiari": nuclei,
            "iscritti_singoli": singoli,
            "selezione_filtrata": selezione_filtrata, "selezione_completa": selezione_completa,
            "parametri_ricerca": asdict(filtri),
        },
    )


@app.get("/dashboard")
def dashboard(
    request: Request, msg: str | None = None, evento: str = "tutti",
    stato: str = "attivi", db: Session = Depends(get_db),
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)
    filtri = _filtri_da_dati({"evento": evento, "stato": stato})
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    return _pagina_ricerca(request, db, username, edizione, filtri, False, msg)


@app.post("/dashboard/ricerca")
async def dashboard_ricerca(request: Request, db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)
    filtri = _filtri_da_dati(await request.form())
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    return _pagina_ricerca(request, db, username, edizione, filtri, False)


async def _download_pernottanti(request: Request, db: Session, edizione: Edizione):
    dati = await request.form()
    ambito = dati.get("ambito")
    if ambito not in ("completo", "filtrato"):
        raise HTTPException(status_code=422, detail="Tipo di download non valido.")
    filtri = FiltriRicerca(stato="tutti") if ambito == "completo" else _filtri_da_dati(dati)
    selezione = seleziona_pernottanti(ricerca_partecipanti(db, edizione.id, filtri))
    return Response(
        content=genera_excel(selezione),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="pernottanti-{edizione.anno}.xlsx"',
            "Cache-Control": "no-store",
        },
    )


@app.post("/dashboard/pernottanti")
async def dashboard_pernottanti(request: Request, db: Session = Depends(get_db)):
    if not get_current_operatore_username(request):
        return RedirectResponse(url="/login", status_code=303)
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione attiva non trovata.")
    return await _download_pernottanti(request, db, edizione)


def _registra_aggiornamento_prezzo(partecipante: Partecipante, db: Session) -> OperazioneEdizione:
    operazione = registra_operazione(db, partecipante.famiglia.edizione_id, "aggiornamento_prezzo")
    operazione.oggetto_tipo = "partecipante"
    operazione.oggetto_id = partecipante.id
    return operazione


def _invia_email_aggiornamento_prezzo(
    partecipante: Partecipante, db: Session, operazione: OperazioneEdizione
) -> bool:
    try:
        invia_aggiornamento_prezzo(
            email=partecipante.famiglia.email,
            contesto=_contesto_email_partecipante(partecipante, db),
            riferimento_tecnico=operazione.riferimento_tecnico,
        )
        operazione.stato = "conclusa"
    except EmailServiceError as exc:
        operazione.stato = "incerta"
        logger.error(
            "Invio email di aggiornamento prezzo fallito per partecipante %s: %s",
            partecipante.id,
            exc,
        )
    db.commit()
    return operazione.stato == "conclusa"


@app.post("/ricalcola-prezzo/{partecipante_id}")
def ricalcola_prezzo(partecipante_id: int, request: Request, db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia))
        .filter(
            Partecipante.id == partecipante_id,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")

    try:
        calcola_prezzo_partecipante(partecipante, db)
        sincronizza_pagamento(partecipante, db)
        operazione = _registra_aggiornamento_prezzo(partecipante, db)
        db.commit()
        msg = f"Prezzo ricalcolato per {partecipante.nome} {partecipante.cognome}."
        if not _invia_email_aggiornamento_prezzo(partecipante, db, operazione):
            msg += " Esito dell'email incerto: contattare un amministratore."
    except CalcoloPrezzoError as exc:
        db.rollback()
        msg = f"Errore nel calcolo: {exc}"

    return RedirectResponse(url=f"/dashboard?msg={msg}", status_code=303)


@app.post("/ricalcola-prezzi-mancanti")
def ricalcola_prezzi_mancanti(request: Request, db: Session = Depends(get_db)):
    """Ricalcola in un'unica azione tutti i partecipanti con prezzo non ancora calcolato.

    Utile quando la tabella tariffe viene popolata dopo che alcuni partecipanti
    si sono già iscritti: per ognuno di essi, se il calcolo va a buon fine,
    invia anche l'email di aggiornamento prezzo.
    """
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    partecipanti = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia))
        .filter(
            Partecipante.stato_iscrizione == STATO_DA_CALCOLARE,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .all()
    )

    calcolati = 0
    falliti = 0
    email_incerte = 0
    for partecipante in partecipanti:
        try:
            calcola_prezzo_partecipante(partecipante, db)
            sincronizza_pagamento(partecipante, db)
            operazione = _registra_aggiornamento_prezzo(partecipante, db)
            db.commit()
            calcolati += 1
            if not _invia_email_aggiornamento_prezzo(partecipante, db, operazione):
                email_incerte += 1
        except CalcoloPrezzoError:
            db.rollback()
            falliti += 1

    msg = f"Ricalcolati {calcolati} prezzi."
    if email_incerte:
        msg += f" Esito incerto per {email_incerte} email: contattare un amministratore."
    if falliti:
        msg += f" {falliti} partecipanti non calcolabili (tariffa mancante)."

    return RedirectResponse(url=f"/dashboard?msg={msg}", status_code=303)


def _richiedi_operatore_attuale(request: Request, db: Session) -> tuple[str | None, RedirectResponse | None]:
    username = get_current_operatore_username(request)
    if not username:
        return None, RedirectResponse(url="/login", status_code=303)
    operatore = db.query(Operatore).filter(Operatore.username == username).one_or_none()
    if not operatore or not operatore.attivo:
        raise HTTPException(status_code=403, detail="Sezione riservata agli operatori attivi.")
    return username, None


@app.get("/modifica-iscrizione/{partecipante_id}")
def modifica_iscrizione_form(
    partecipante_id: int, request: Request, db: Session = Depends(get_db)
):
    username, risposta = _richiedi_operatore_attuale(request, db)
    if risposta:
        return risposta

    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia))
        .filter(
            Partecipante.id == partecipante_id,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")

    if partecipante.stato_iscrizione == "Annullata":
        return RedirectResponse(
            url="/dashboard?msg=Iscrizione annullata: non è più modificabile.", status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="modifica_iscrizione.html",
        context={
            "title": "Modifica iscrizione",
            "username": username,
            "partecipante": partecipante,
            "token_stanze": crea_token_edizioni(username),
            "preferenze_nucleo": (
                db.query(PreferenzaStanzaNucleo)
                .filter(PreferenzaStanzaNucleo.famiglia_id == partecipante.famiglia_id)
                .order_by(PreferenzaStanzaNucleo.id)
                .all()
            ),
            "periodi_eventi": _periodi_evento_dict(db),
        },
    )


@app.post("/modifica-iscrizione/{partecipante_id}")
def modifica_iscrizione_submit(
    partecipante_id: int,
    request: Request,
    data_arrivo: date | None = Form(None),
    data_partenza: date | None = Form(None),
    pasto_arrivo: str = Form("nessuno"),
    pasto_partenza: str = Form("nessuno"),
    fascia_prezzo: str = Form(...),
    note: str = Form(""),
    flag_solo_pranzo_cun: str | None = Form(None),
    flag_precun: str | None = Form(None),
    flag_campo_famiglie: str | None = Form(None),
    flag_cun_fest: str | None = Form(None),
    flag_bosco_domenica: str | None = Form(None),
    flag_cena_ristorante_domenica: str | None = Form(None),
    db: Session = Depends(get_db),
    genere: Annotated[str | None, Form()] = None,
    preferenza_stanza: Annotated[str | None, Form()] = None,
    modifica_preferenza_stanza: Annotated[bool, Form()] = False,
    token_stanze: Annotated[str | None, Form()] = None,
):
    username, risposta = _richiedi_operatore_attuale(request, db)
    if risposta:
        return risposta

    _edizione_attiva_con_blocco(db, status_assenza=404, dettaglio_assenza="Partecipante non trovato.")
    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia))
        .filter(
            Partecipante.id == partecipante_id,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")

    if partecipante.stato_iscrizione == "Annullata":
        return RedirectResponse(
            url="/dashboard?msg=Iscrizione annullata: non è più modificabile.", status_code=303
        )

    if (genere is not None or modifica_preferenza_stanza) and (
        not token_stanze or not verifica_token_edizioni(token_stanze, username)
    ):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")

    if genere is not None and genere not in ("M", "F", "non_indicato", "mancante"):
        return RedirectResponse(
            url=f"/modifica-iscrizione/{partecipante_id}?{urlencode({'errore': 'Genere non valido.'})}",
            status_code=303,
        )

    e_solo_pranzo_cun = flag_solo_pranzo_cun == "true"
    e_precun = flag_precun is not None
    e_campo_famiglie = flag_campo_famiglie is not None
    e_cun_fest = flag_cun_fest is not None

    if e_solo_pranzo_cun and (e_precun or e_campo_famiglie or e_cun_fest):
        return RedirectResponse(
            url=(
                f"/modifica-iscrizione/{partecipante_id}?errore="
                "'Solo pranzo CUN' non può essere combinato con altri eventi."
            ),
            status_code=303,
        )
    if not e_solo_pranzo_cun and e_precun and e_campo_famiglie:
        return RedirectResponse(
            url=(
                f"/modifica-iscrizione/{partecipante_id}?errore="
                "PreCunFest e Campo Famiglie si svolgono in contemporanea: selezionane solo uno."
            ),
            status_code=303,
        )
    if not e_solo_pranzo_cun and not (e_precun or e_campo_famiglie or e_cun_fest):
        return RedirectResponse(
            url=(
                f"/modifica-iscrizione/{partecipante_id}?errore="
                "Seleziona almeno un evento oppure 'Solo pranzo CUN'."
            ),
            status_code=303,
        )

    componenti = [
        evento
        for evento, attivo in (
            ("precun", e_precun),
            ("campo_famiglie", e_campo_famiglie),
            ("cun_fest", e_cun_fest),
        )
        if attivo
    ]
    try:
        data_arrivo, data_partenza = _valida_date_eventi(
            db, componenti, data_arrivo, data_partenza, e_solo_pranzo_cun
        )
    except ValueError as exc:
        return RedirectResponse(
            url=f"/modifica-iscrizione/{partecipante_id}?{urlencode({'errore': str(exc)})}",
            status_code=303,
        )

    valori_precedenti = {
        "data_arrivo": partecipante.data_arrivo.isoformat() if partecipante.data_arrivo else None,
        "data_partenza": partecipante.data_partenza.isoformat() if partecipante.data_partenza else None,
        "pasto_arrivo": partecipante.pasto_arrivo,
        "pasto_partenza": partecipante.pasto_partenza,
        "flag_solo_pranzo_cun": partecipante.flag_solo_pranzo_cun,
        "flag_precun": partecipante.flag_precun,
        "flag_campo_famiglie": partecipante.flag_campo_famiglie,
        "flag_cun_fest": partecipante.flag_cun_fest,
        "flag_bosco_domenica": partecipante.flag_bosco_domenica,
        "fascia_prezzo": partecipante.fascia_prezzo,
    }

    partecipante.flag_solo_pranzo_cun = e_solo_pranzo_cun
    partecipante.flag_precun = e_precun
    partecipante.flag_campo_famiglie = e_campo_famiglie
    partecipante.flag_cun_fest = e_cun_fest

    if e_solo_pranzo_cun:
        partecipante.data_arrivo = data_arrivo
        partecipante.data_partenza = data_partenza
        partecipante.pasto_arrivo = None
        partecipante.pasto_partenza = None
        partecipante.flag_bosco_domenica = False
        partecipante.flag_cena_ristorante_domenica = None
    else:
        partecipante.data_arrivo = data_arrivo
        partecipante.data_partenza = data_partenza
        partecipante.pasto_arrivo = pasto_arrivo
        partecipante.pasto_partenza = pasto_partenza
        partecipante.flag_bosco_domenica = flag_bosco_domenica is not None
        partecipante.flag_cena_ristorante_domenica = (
            (flag_cena_ristorante_domenica == "true") if partecipante.flag_bosco_domenica else None
        )

    partecipante.fascia_prezzo = fascia_prezzo
    partecipante.note = note or None
    if genere is not None:
        partecipante.genere = None if genere == "mancante" else genere
    if modifica_preferenza_stanza:
        partecipante.preferenza_stanza = preferenza_stanza or None

    try:
        calcola_prezzo_partecipante(partecipante, db)
        sincronizza_pagamento(partecipante, db)
    except CalcoloPrezzoError as exc:
        db.rollback()
        return RedirectResponse(
            url=f"/modifica-iscrizione/{partecipante_id}?errore={exc}", status_code=303
        )

    valori_nuovi = {
        "data_arrivo": partecipante.data_arrivo.isoformat() if partecipante.data_arrivo else None,
        "data_partenza": partecipante.data_partenza.isoformat() if partecipante.data_partenza else None,
        "pasto_arrivo": partecipante.pasto_arrivo,
        "pasto_partenza": partecipante.pasto_partenza,
        "flag_solo_pranzo_cun": partecipante.flag_solo_pranzo_cun,
        "flag_precun": partecipante.flag_precun,
        "flag_campo_famiglie": partecipante.flag_campo_famiglie,
        "flag_cun_fest": partecipante.flag_cun_fest,
        "flag_bosco_domenica": partecipante.flag_bosco_domenica,
        "fascia_prezzo": partecipante.fascia_prezzo,
    }

    log = LogEvento(
        oggetto_tipo="partecipante",
        oggetto_id=partecipante.id,
        azione="iscrizione_modificata",
        operatore=username,
        dettagli={"prima": valori_precedenti, "dopo": valori_nuovi},
    )
    db.add(log)
    operazione = _registra_aggiornamento_prezzo(partecipante, db)
    db.commit()

    if not _invia_email_aggiornamento_prezzo(partecipante, db, operazione):
        return RedirectResponse(
            url="/dashboard?msg=Modifica salvata; esito dell'email incerto. Contattare un amministratore.",
            status_code=303,
        )

    return RedirectResponse(url="/dashboard?ok=1", status_code=303)


def _e_referente(partecipante: Partecipante, famiglia: Famiglia) -> bool:
    """True se il partecipante è il referente/responsabile registrato per la sua famiglia."""
    return (
        partecipante.nome.strip().lower() == (famiglia.referente_nome or "").strip().lower()
        and partecipante.cognome.strip().lower() == (famiglia.referente_cognome or "").strip().lower()
    )


def _esegui_annullamento(
    db: Session,
    partecipante: Partecipante,
    famiglia: Famiglia,
    azione: str,
    operatore_label: str,
    nuovo_referente_nome: str = "",
    nuovo_referente_cognome: str = "",
    nuovo_referente_email: str = "",
    nuovo_referente_telefono: str = "",
) -> tuple[bool, str | None]:
    """Esegue l'annullamento (singola o nucleo) di un'iscrizione, logga l'evento e
    invia la relativa email. Condivisa tra il flusso self-service e quello operatore.

    L'annullamento dell'intero nucleo e la riassegnazione del referente sono
    consentiti solo se il partecipante che avvia l'operazione è il referente
    stesso del nucleo: un membro qualsiasi può annullare solo se stesso.

    Ritorna (ok, messaggio_errore). Se ok è False la transazione non è stata modificata.
    """
    if azione == "nucleo":
        if not _e_referente(partecipante, famiglia):
            return False, "Solo il referente del nucleo familiare può annullare l'intera iscrizione del nucleo."

        attivi = [p for p in famiglia.partecipanti if p.stato_iscrizione != "Annullata"]
        nomi_annullati = []
        for p in attivi:
            p.stato_iscrizione = "Annullata"
            nomi_annullati.append(f"{p.nome} {p.cognome}")
            db.add(
                LogEvento(
                    oggetto_tipo="partecipante",
                    oggetto_id=p.id,
                    azione="iscrizione_annullata",
                    operatore=operatore_label,
                    dettagli={"modalita": "nucleo", "famiglia_id": famiglia.id},
                )
            )
        if not nomi_annullati:
            return True, None
        operazione = registra_operazione(db, famiglia.edizione_id, "annullamento")
        operazione.oggetto_tipo = "famiglia"
        operazione.oggetto_id = famiglia.id
        db.commit()
        try:
            invia_annullamento_nucleo(
                email=famiglia.email, nomi=nomi_annullati,
                riferimento_tecnico=operazione.riferimento_tecnico,
            )
            operazione.stato = "conclusa"
        except EmailServiceError as exc:
            operazione.stato = "incerta"
            logger.error("Invio email annullamento nucleo fallito per famiglia %s: %s", famiglia.id, exc)
        db.commit()
        avviso = None if operazione.stato == "conclusa" else "Esito dell'email incerto: contatta gli organizzatori."
        return True, avviso

    if azione == "singola":
        altri_attivi = [
            p for p in famiglia.partecipanti if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
        ]
        richiede_riassegnazione = altri_attivi and _e_referente(partecipante, famiglia)

        if richiede_riassegnazione and not (nuovo_referente_nome and nuovo_referente_cognome and nuovo_referente_email):
            return False, (
                "Dato che restano altri iscritti nel nucleo, indica nome, cognome ed email del "
                "nuovo referente per il nucleo familiare."
            )

        partecipante.stato_iscrizione = "Annullata"
        db.add(
            LogEvento(
                oggetto_tipo="partecipante",
                oggetto_id=partecipante.id,
                azione="iscrizione_annullata",
                operatore=operatore_label,
                dettagli={"modalita": "singola", "famiglia_id": famiglia.id},
            )
        )

        if richiede_riassegnazione:
            famiglia.referente_nome = nuovo_referente_nome
            famiglia.referente_cognome = nuovo_referente_cognome
            famiglia.email = nuovo_referente_email
            famiglia.telefono = nuovo_referente_telefono or famiglia.telefono

        operazione = registra_operazione(db, famiglia.edizione_id, "annullamento")
        operazione.oggetto_tipo = "partecipante"
        operazione.oggetto_id = partecipante.id
        db.commit()
        try:
            invia_annullamento(
                email=famiglia.email, nome=partecipante.nome,
                riferimento_tecnico=operazione.riferimento_tecnico,
            )
            operazione.stato = "conclusa"
        except EmailServiceError as exc:
            operazione.stato = "incerta"
            logger.error(
                "Invio email annullamento singola fallito per partecipante %s: %s",
                partecipante.id,
                exc,
            )
        db.commit()
        avviso = None if operazione.stato == "conclusa" else "Esito dell'email incerto: contatta gli organizzatori."
        return True, avviso

    return False, "Azione non riconosciuta."


@app.get("/dashboard/annulla/{partecipante_id}")
def annulla_iscrizione_operatore_form(partecipante_id: int, request: Request, db: Session = Depends(get_db)):
    """Pagina operatore per annullare un'iscrizione: singola (con eventuale riassegnazione
    del referente) oppure l'intero nucleo familiare."""
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia).joinedload(Famiglia.partecipanti))
        .filter(
            Partecipante.id == partecipante_id,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")

    if partecipante.stato_iscrizione == "Annullata":
        altri_partecipanti = [
            p
            for p in partecipante.famiglia.partecipanti
            if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
        ]
        return templates.TemplateResponse(
            request=request,
            name="annulla_self_service.html",
            context={
                "title": "Annulla iscrizione",
                "partecipante": partecipante,
                "altri_partecipanti": altri_partecipanti,
                "gia_annullata": True,
                "is_operatore": True,
                "is_referente": _e_referente(partecipante, partecipante.famiglia),
            },
        )

    altri_partecipanti = [
        p
        for p in partecipante.famiglia.partecipanti
        if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
    ]

    return templates.TemplateResponse(
        request=request,
        name="annulla_self_service.html",
        context={
            "title": "Annulla iscrizione",
            "partecipante": partecipante,
            "altri_partecipanti": altri_partecipanti,
            "gia_annullata": False,
            "is_operatore": True,
            "is_referente": _e_referente(partecipante, partecipante.famiglia),
        },
    )


@app.post("/dashboard/annulla/{partecipante_id}")
def annulla_iscrizione_operatore_submit(
    partecipante_id: int,
    request: Request,
    azione: str = Form(...),
    nuovo_referente_nome: str = Form(""),
    nuovo_referente_cognome: str = Form(""),
    nuovo_referente_email: str = Form(""),
    nuovo_referente_telefono: str = Form(""),
    db: Session = Depends(get_db),
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    _edizione_attiva_con_blocco(db, status_assenza=404, dettaglio_assenza="Partecipante non trovato.")
    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia).joinedload(Famiglia.partecipanti))
        .filter(
            Partecipante.id == partecipante_id,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato.")

    famiglia = partecipante.famiglia
    ok, errore = _esegui_annullamento(
        db,
        partecipante,
        famiglia,
        azione,
        operatore_label=username,
        nuovo_referente_nome=nuovo_referente_nome,
        nuovo_referente_cognome=nuovo_referente_cognome,
        nuovo_referente_email=nuovo_referente_email,
        nuovo_referente_telefono=nuovo_referente_telefono,
    )

    if not ok:
        altri_partecipanti = [
            p
            for p in famiglia.partecipanti
            if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
        ]
        return templates.TemplateResponse(
            request=request,
            name="annulla_self_service.html",
            context={
                "title": "Annulla iscrizione",
                "partecipante": partecipante,
                "altri_partecipanti": altri_partecipanti,
                "gia_annullata": False,
                "is_operatore": True,
                "is_referente": _e_referente(partecipante, famiglia),
                "errore": errore,
            },
            status_code=400,
        )

    messaggio = "Iscrizione annullata." + (f" {errore}" if errore else "")
    return RedirectResponse(url=f"/dashboard?msg={messaggio}", status_code=303)


@app.get("/annulla/{token}")
def annulla_self_service_form(token: str, request: Request, db: Session = Depends(get_db)):
    """Pagina pubblica (nessun login) che permette al partecipante di annullare la propria
    iscrizione, singolarmente o insieme a tutto il nucleo familiare."""
    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia).joinedload(Famiglia.partecipanti))
        .filter(
            Partecipante.token_annullamento == token,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Link di annullamento non valido o non più disponibile.")

    if partecipante.stato_iscrizione == "Annullata":
        return templates.TemplateResponse(
            request=request,
            name="annulla_self_service.html",
            context={
                "title": "Annulla iscrizione",
                "partecipante": partecipante,
                "altri_partecipanti": [],
                "gia_annullata": True,
            },
        )

    altri_partecipanti = [
        p
        for p in partecipante.famiglia.partecipanti
        if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
    ]

    return templates.TemplateResponse(
        request=request,
        name="annulla_self_service.html",
        context={
            "title": "Annulla iscrizione",
            "partecipante": partecipante,
            "altri_partecipanti": altri_partecipanti,
            "gia_annullata": False,
            "is_referente": _e_referente(partecipante, partecipante.famiglia),
        },
    )


@app.post("/annulla/{token}")
def annulla_self_service_submit(
    token: str,
    request: Request,
    azione: str = Form(...),
    nuovo_referente_nome: str = Form(""),
    nuovo_referente_cognome: str = Form(""),
    nuovo_referente_email: str = Form(""),
    nuovo_referente_telefono: str = Form(""),
    db: Session = Depends(get_db),
):
    _edizione_attiva_con_blocco(
        db, status_assenza=404, dettaglio_assenza="Link di annullamento non valido o non più disponibile."
    )
    partecipante = (
        db.query(Partecipante)
        .options(joinedload(Partecipante.famiglia).joinedload(Famiglia.partecipanti))
        .filter(
            Partecipante.token_annullamento == token,
            Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
        )
        .first()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Link di annullamento non valido o non più disponibile.")

    famiglia = partecipante.famiglia
    ok, messaggio_errore = _esegui_annullamento(
        db,
        partecipante,
        famiglia,
        azione,
        operatore_label="self-service",
        nuovo_referente_nome=nuovo_referente_nome,
        nuovo_referente_cognome=nuovo_referente_cognome,
        nuovo_referente_email=nuovo_referente_email,
        nuovo_referente_telefono=nuovo_referente_telefono,
    )

    if not ok:
        altri_partecipanti = [
            p
            for p in famiglia.partecipanti
            if p.id != partecipante.id and p.stato_iscrizione != "Annullata"
        ]
        return templates.TemplateResponse(
            request=request,
            name="annulla_self_service.html",
            context={
                "title": "Annulla iscrizione",
                "partecipante": partecipante,
                "altri_partecipanti": altri_partecipanti,
                "gia_annullata": False,
                "is_referente": _e_referente(partecipante, famiglia),
                "errore": messaggio_errore,
            },
            status_code=400,
        )

    return templates.TemplateResponse(
        request=request,
        name="annulla_self_service.html",
        context={
            "title": "Annulla iscrizione",
            "partecipante": partecipante,
            "altri_partecipanti": [],
            "gia_annullata": True,
            "esito_ok": True,
            "avviso_email": messaggio_errore,
        },
    )


@app.get("/pagamenti")
def pagamenti_lista(
    request: Request,
    stato: str = "tutti",
    evento: str = "tutti",
    db: Session = Depends(get_db),
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    query = (
        db.query(Pagamento)
        .join(Partecipante)
        .join(Famiglia)
        .filter(Famiglia.edizione.has(Edizione.stato == "attiva"))
        .options(
            joinedload(Pagamento.partecipante).joinedload(Partecipante.famiglia)
        )
    )

    if stato == "non_pagati":
        query = query.filter(Pagamento.stato.in_(["Non_pagato", "Parzialmente_pagato"]))
    elif stato == "pagati":
        query = query.filter(Pagamento.stato == "Pagato")

    if evento != "tutti":
        campo = CAMPO_EVENTO.get(evento)
        if campo:
            query = query.filter(getattr(Partecipante, campo).is_(True))

    pagamenti = query.order_by(Pagamento.id).all()

    ricevute_per_partecipante: dict[int, list] = {}
    partecipante_ids = [p.partecipante_id for p in pagamenti]
    if partecipante_ids:
        righe = (
            db.query(RicevutaPartecipante.partecipante_id, RicevutaPagamento)
            .join(RicevutaPagamento, RicevutaPartecipante.ricevuta_id == RicevutaPagamento.id)
            .join(Partecipante, RicevutaPartecipante.partecipante_id == Partecipante.id)
            .filter(
                RicevutaPartecipante.partecipante_id.in_(partecipante_ids),
                RicevutaPagamento.famiglia_id == Partecipante.famiglia_id,
                RicevutaPagamento.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
            )
            .order_by(RicevutaPagamento.created_at)
            .all()
        )
        for partecipante_id, ricevuta in righe:
            ricevute_per_partecipante.setdefault(partecipante_id, []).append(ricevuta)

    ricevute_bloccate = {
        r[0] for r in db.query(OperazioneEdizione.oggetto_id).filter(
            OperazioneEdizione.oggetto_tipo == "ricevuta_pagamento",
            OperazioneEdizione.stato.in_(("in_corso", "incerta")),
            OperazioneEdizione.edizione.has(Edizione.stato == "attiva"),
        ).all()
    }
    return templates.TemplateResponse(
        request=request,
        name="pagamenti.html",
        context={
            "title": "Pagamenti",
            "username": username,
            "pagamenti": pagamenti,
            "stato_filtro": stato,
            "evento_corrente": evento,
            "ricevute_per_partecipante": ricevute_per_partecipante,
            "ricevute_bloccate": ricevute_bloccate,
        },
    )


@app.post("/pagamenti/segna-pagato/{pagamento_id}")
def segna_pagamento_pagato(
    pagamento_id: int,
    request: Request,
    metodo: str = Form(...),
    data_pagamento: date = Form(default_factory=date.today),
    note: str = Form(""),
    db: Session = Depends(get_db),
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    _edizione_attiva_con_blocco(db)
    pagamento = db.query(Pagamento).filter(
        Pagamento.id == pagamento_id,
        Pagamento.partecipante.has(Partecipante.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva"))),
    ).first()
    if not pagamento:
        raise HTTPException(status_code=404, detail="Pagamento non trovato.")

    pagamento.importo_pagato = pagamento.importo_dovuto
    pagamento.stato = "Pagato"
    pagamento.data_pagamento = data_pagamento
    pagamento.metodo = metodo
    pagamento.note = note or None

    log = LogEvento(
        oggetto_tipo="pagamento",
        oggetto_id=pagamento.id,
        azione="pagamento_registrato",
        operatore=username,
        dettagli={
            "partecipante_id": pagamento.partecipante_id,
            "importo_pagato": float(pagamento.importo_pagato or 0),
            "metodo": metodo,
        },
    )
    db.add(log)
    db.commit()

    return RedirectResponse(url="/pagamenti?ok=1", status_code=303)


def _estensione_consentita(nome_file: str) -> str | None:
    """Ritorna l'estensione (in minuscolo, con punto) se è tra quelle ammesse per le ricevute, altrimenti None."""
    estensione = os.path.splitext(nome_file)[1].lower()
    return estensione if estensione in {".pdf", ".jpg", ".jpeg", ".png"} else None


CONTENT_TYPE_PER_ESTENSIONE = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

DIMENSIONE_MASSIMA_RICEVUTA_BYTES = 8 * 1024 * 1024  # 8 MB


def _ricevuta_edizione_attiva(db: Session, ricevuta_id: int, blocca: bool = False) -> RicevutaPagamento:
    query = db.query(RicevutaPagamento).filter(
        RicevutaPagamento.id == ricevuta_id,
        RicevutaPagamento.famiglia.has(Famiglia.edizione.has(Edizione.stato == "attiva")),
    )
    if blocca:
        query = query.with_for_update(of=RicevutaPagamento)
    ricevuta = query.first()
    if not ricevuta:
        raise HTTPException(status_code=404, detail="Ricevuta non trovata.")
    return ricevuta


@app.get("/pagamenti/ricevute/{ricevuta_id}/scarica")
def scarica_ricevuta(ricevuta_id: int, request: Request, db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    _edizione_attiva_con_blocco(db)
    ricevuta = _ricevuta_edizione_attiva(db, ricevuta_id)

    try:
        contenuto, content_type = scarica_file(ricevuta.storage_path)
    except StorageServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return Response(
        content=contenuto,
        media_type=ricevuta.content_type or content_type,
        headers={"Content-Disposition": f'inline; filename="{ricevuta.nome_file_originale}"'},
    )


@app.post("/pagamenti/ricevute/{ricevuta_id}/drive-retry")
def riprova_copia_ricevuta_drive(
    ricevuta_id: int, request: Request, db: Session = Depends(get_db)
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    ricevuta = _ricevuta_edizione_attiva(db, ricevuta_id, blocca=True)
    if ricevuta.drive_file_id:
        raise HTTPException(status_code=409, detail="La copia Drive è già registrata.")
    operazione = registra_operazione(db, ricevuta.famiglia.edizione_id, "caricamento_drive")
    if db.query(OperazioneEdizione.id).filter(
        OperazioneEdizione.oggetto_tipo == "ricevuta_pagamento",
        OperazioneEdizione.oggetto_id == ricevuta.id,
        OperazioneEdizione.stato.in_(("in_corso", "incerta")),
    ).first():
        db.rollback()
        raise HTTPException(status_code=409, detail="Una copia Drive è ancora da verificare.")
    operazione.oggetto_tipo = "ricevuta_pagamento"
    operazione.oggetto_id = ricevuta.id
    db.commit()
    try:
        contenuto, content_type = scarica_file(ricevuta.storage_path)
    except StorageServiceError as exc:
        operazione.stato = "conclusa"
        ricevuta.drive_copia_stato = "errore"
        ricevuta.drive_errore = str(exc)
        db.commit()
        logger.error("Lettura per copia Drive fallita per ricevuta %s: %s", ricevuta.id, exc)
        return RedirectResponse(url="/pagamenti?drive=errore", status_code=303)

    try:
        ricevuta.drive_file_id = carica_ricevuta_drive(
            ricevuta.nome_file_originale,
            contenuto,
            ricevuta.content_type or content_type,
            folder_id=_cartella_drive_configurata(db),
            riferimento_tecnico=operazione.riferimento_tecnico,
        )
        ricevuta.drive_copia_stato = "completata"
        ricevuta.drive_errore = None
        operazione.stato = "conclusa"
        db.commit()
        return RedirectResponse(url="/pagamenti?ok=1&drive=ok", status_code=303)
    except DriveServiceError as exc:
        ricevuta.drive_copia_stato = "errore"
        ricevuta.drive_errore = str(exc)
        operazione.stato = "incerta"
        db.commit()
        logger.error("Retry copia Drive fallito per ricevuta %s: %s", ricevuta.id, exc)
        return RedirectResponse(url="/pagamenti?drive=incerto", status_code=303)


@app.post("/pagamenti/ricevute/{ricevuta_id}/verifica")
def verifica_ricevuta(ricevuta_id: int, request: Request, db: Session = Depends(get_db)):
    """Segna/rimuove la verifica manuale di una ricevuta. Il controllo che il
    bonifico corrisponda davvero all'importo dovuto resta sempre a carico
    dell'operatore: qui si registra solo l'esito di quel controllo."""
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    _edizione_attiva_con_blocco(db)
    ricevuta = _ricevuta_edizione_attiva(db, ricevuta_id)

    ricevuta.verificata = not ricevuta.verificata
    ricevuta.verificata_da = username if ricevuta.verificata else None
    ricevuta.verificata_il = datetime.now() if ricevuta.verificata else None

    db.add(
        LogEvento(
            oggetto_tipo="ricevuta_pagamento",
            oggetto_id=ricevuta.id,
            azione="ricevuta_verificata" if ricevuta.verificata else "ricevuta_verifica_rimossa",
            operatore=username,
            dettagli={"famiglia_id": ricevuta.famiglia_id, "nome_file": ricevuta.nome_file_originale},
        )
    )
    db.commit()

    return RedirectResponse(url="/pagamenti?ok=1", status_code=303)


@app.post("/pagamenti/ricevute/{ricevuta_id}/elimina")
def elimina_ricevuta(ricevuta_id: int, request: Request, db: Session = Depends(get_db)):
    """Elimina una ricevuta caricata per errore/duplicata (es. file sbagliato)."""
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    ricevuta = _ricevuta_edizione_attiva(db, ricevuta_id, blocca=True)
    operazione = registra_operazione(db, ricevuta.famiglia.edizione_id, "eliminazione_storage")
    if db.query(OperazioneEdizione.id).filter(
        OperazioneEdizione.oggetto_tipo == "ricevuta_pagamento",
        OperazioneEdizione.oggetto_id == ricevuta.id,
        OperazioneEdizione.stato.in_(("in_corso", "incerta")),
    ).first():
        db.rollback()
        raise HTTPException(status_code=409, detail="Una operazione sulla ricevuta è ancora da verificare.")
    operazione.oggetto_tipo = "ricevuta_pagamento"
    operazione.oggetto_id = ricevuta.id
    db.commit()
    try:
        elimina_file(ricevuta.storage_path)
    except StorageServiceError as exc:
        operazione.stato = "incerta"
        db.commit()
        logger.error("Eliminazione file su Supabase Storage fallita per ricevuta %s: %s", ricevuta.id, exc)
        return RedirectResponse(url="/pagamenti?eliminazione=incerta", status_code=303)

    db.add(
        LogEvento(
            oggetto_tipo="ricevuta_pagamento",
            oggetto_id=ricevuta.id,
            azione="ricevuta_eliminata",
            operatore=username,
            dettagli={"famiglia_id": ricevuta.famiglia_id, "nome_file": ricevuta.nome_file_originale},
        )
    )
    db.delete(ricevuta)
    operazione.stato = "conclusa"
    db.commit()

    return RedirectResponse(url="/pagamenti?ok=1", status_code=303)


@app.get("/ricevute/{token}")
def ricevute_pagina(token: str, request: Request, db: Session = Depends(get_db)):
    famiglia = db.query(Famiglia).filter(
        Famiglia.token_ricevute == token, Famiglia.edizione.has(Edizione.stato == "attiva")
    ).first()
    if not famiglia:
        raise HTTPException(status_code=404, detail="Link non valido.")

    return _mostra_ricevute(token, request, famiglia, db)


def _mostra_ricevute(
    token: str, request: Request, famiglia: Famiglia, db: Session,
    risultati: list[dict[str, str]] | None = None,
):
    partecipanti = (
        db.query(Partecipante)
        .filter(Partecipante.famiglia_id == famiglia.id, Partecipante.stato_iscrizione != "Annullata")
        .order_by(Partecipante.id)
        .all()
    )
    ricevute = (
        db.query(RicevutaPagamento)
        .options(joinedload(RicevutaPagamento.partecipanti_coperti).joinedload(RicevutaPartecipante.partecipante))
        .filter(RicevutaPagamento.famiglia_id == famiglia.id)
        .order_by(RicevutaPagamento.created_at.desc())
        .all()
    )

    return templates.TemplateResponse(
        request=request,
        name="ricevute_pagamento.html",
        context={
            "title": "Carica ricevuta di pagamento",
            "famiglia": famiglia,
            "partecipanti": partecipanti,
            "ricevute": ricevute,
            "token": token,
            "risultati": risultati,
        },
    )


@app.post("/ricevute/{token}")
async def ricevute_upload(
    token: str,
    request: Request,
    partecipante_ids: list[int] = Form([]),
    note: str = Form(""),
    file: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    famiglia = db.query(Famiglia).filter(
        Famiglia.token_ricevute == token, Famiglia.edizione.has(Edizione.stato == "attiva")
    ).first()
    if not famiglia:
        raise HTTPException(status_code=404, detail="Link non valido.")

    partecipanti_validi_ids = {
        p.id
        for p in db.query(Partecipante.id).filter(Partecipante.famiglia_id == famiglia.id).all()
    }
    selezionati = [pid for pid in partecipante_ids if pid in partecipanti_validi_ids]
    if not selezionati:
        return RedirectResponse(
            url=f"/ricevute/{token}?errore=Seleziona almeno un partecipante coperto da questa ricevuta.",
            status_code=303,
        )

    file_validi = [f for f in file if f.filename]
    if not file_validi:
        return RedirectResponse(
            url=f"/ricevute/{token}?errore=Seleziona almeno un file da caricare.", status_code=303
        )

    tentativi = []
    for upload in file_validi:
        estensione = _estensione_consentita(upload.filename)
        storage_path = f"famiglia_{famiglia.id}/{uuid.uuid4().hex}{estensione or ''}"
        operazione_storage = registra_operazione(db, famiglia.edizione_id, "caricamento_storage", storage_path)
        operazione_storage.oggetto_tipo = "famiglia"
        operazione_storage.oggetto_id = famiglia.id
        operazione_drive = registra_operazione(db, famiglia.edizione_id, "caricamento_drive")
        operazione_drive.oggetto_tipo = "famiglia"
        operazione_drive.oggetto_id = famiglia.id
        tentativi.append((upload, estensione, storage_path, operazione_storage, operazione_drive))
    db.commit()

    risultati = []
    for upload, estensione, storage_path, operazione_storage, operazione_drive in tentativi:
        if not estensione:
            operazione_storage.stato = "conclusa"
            operazione_drive.stato = "conclusa"
            db.commit()
            risultati.append({"nome": upload.filename, "esito": "Non caricato: formato non supportato."})
            continue

        contenuto = await upload.read()
        if len(contenuto) > DIMENSIONE_MASSIMA_RICEVUTA_BYTES:
            operazione_storage.stato = "conclusa"
            operazione_drive.stato = "conclusa"
            db.commit()
            risultati.append({"nome": upload.filename, "esito": "Non caricato: supera 8 MB."})
            continue

        content_type = CONTENT_TYPE_PER_ESTENSIONE.get(estensione, "application/octet-stream")

        try:
            carica_file(storage_path, contenuto, content_type)
        except StorageServiceError as exc:
            operazione_storage.stato = "incerta"
            operazione_drive.stato = "conclusa"
            db.commit()
            logger.error("Upload ricevuta fallito per famiglia %s: %s", famiglia.id, exc)
            risultati.append({"nome": upload.filename, "esito": "Esito incerto: non ricaricare, contatta gli organizzatori."})
            continue

        ricevuta = RicevutaPagamento(
            famiglia_id=famiglia.id,
            nome_file_originale=upload.filename,
            storage_path=storage_path,
            content_type=content_type,
            dimensione_bytes=len(contenuto),
            note=note or None,
            drive_copia_stato="in_attesa",
        )
        db.add(ricevuta)
        db.flush()
        for partecipante_id in selezionati:
            db.add(RicevutaPartecipante(ricevuta_id=ricevuta.id, partecipante_id=partecipante_id))
        operazione_storage.stato = "conclusa"
        operazione_drive.oggetto_tipo = "ricevuta_pagamento"
        operazione_drive.oggetto_id = ricevuta.id
        db.commit()

        try:
            ricevuta.drive_file_id = carica_ricevuta_drive(
                upload.filename,
                contenuto,
                content_type,
                folder_id=_cartella_drive_configurata(db),
                riferimento_tecnico=operazione_drive.riferimento_tecnico,
            )
            ricevuta.drive_copia_stato = "completata"
            operazione_drive.stato = "conclusa"
            esito = "Caricata e registrata; copia Drive completata."
        except DriveServiceError as exc:
            ricevuta.drive_copia_stato = "errore"
            ricevuta.drive_errore = str(exc)
            operazione_drive.stato = "incerta"
            esito = "Caricata e registrata; copia Drive incerta. Non ricaricare, contatta gli organizzatori."
            logger.error("Copia Drive fallita per famiglia %s: %s", famiglia.id, exc)
        db.commit()
        risultati.append({"nome": upload.filename, "esito": esito})

    return _mostra_ricevute(token, request, famiglia, db, risultati)



def _query_destinatari(
    db: Session,
    provenienza: str = "",
    stato_iscrizione: str = "",
    eventi: list[str] | None = None,
    tutti_gli_eventi: bool = False,
):
    """Costruisce la query dei partecipanti destinatari in base ai filtri di comunicazione.

    Con più eventi selezionati, per default basta partecipare ad almeno uno
    di essi; con tutti_gli_eventi=True serve partecipare a tutti.
    """
    query = db.query(Partecipante).join(Famiglia).filter(
        Famiglia.edizione.has(Edizione.stato == "attiva")
    )
    if provenienza:
        query = query.filter(Partecipante.zona_provenienza == provenienza)
    if stato_iscrizione:
        query = query.filter(Partecipante.stato_iscrizione == stato_iscrizione)
    condizioni = [
        getattr(Partecipante, CAMPO_EVENTO[evento]).is_(True)
        for evento in (eventi or [])
        if evento in CAMPO_EVENTO
    ]
    if condizioni:
        query = query.filter(and_(*condizioni) if tutti_gli_eventi else or_(*condizioni))
    return query


def _filtri_comunicazioni_default() -> dict:
    return {
        "provenienza": "",
        "stato_iscrizione": "",
        "tipo_evento": [],
        "combinazione_eventi": "qualsiasi",
    }


@app.get("/comunicazioni")
def comunicazioni_form(request: Request, db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    numero_destinatari = _query_destinatari(db).count()

    return templates.TemplateResponse(
        request=request,
        name="comunicazioni.html",
        context={
            "title": "Comunicazioni",
            "username": username,
            "filtri": _filtri_comunicazioni_default(),
            "numero_destinatari": numero_destinatari,
            "oggetto": "",
            "testo_libero": "",
            "risultato": None,
        },
    )


@app.post("/comunicazioni")
def comunicazioni_submit(
    request: Request,
    azione: str = Form(...),
    provenienza: str = Form(""),
    stato_iscrizione: str = Form(""),
    tipo_evento: list[str] = Form([]),
    combinazione_eventi: str = Form("qualsiasi"),
    oggetto: str = Form(""),
    testo_libero: str = Form(""),
    db: Session = Depends(get_db),
):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    filtri = {
        "provenienza": provenienza,
        "stato_iscrizione": stato_iscrizione,
        "tipo_evento": tipo_evento,
        "combinazione_eventi": combinazione_eventi,
    }

    edizione = _edizione_attiva_con_blocco(db) if azione == "invia" else None
    destinatari = _query_destinatari(
        db,
        provenienza,
        stato_iscrizione,
        tipo_evento,
        tutti_gli_eventi=combinazione_eventi == "tutti",
    ).all()
    risultato = None

    if azione == "invia":
        inviate = 0
        incerte = 0
        operazioni = []
        for partecipante in destinatari:
            operazione = registra_operazione(db, edizione.id, "comunicazione_email")
            operazione.oggetto_tipo = "partecipante"
            operazione.oggetto_id = partecipante.id
            operazioni.append((partecipante, operazione))
        if operazioni:
            db.commit()
        for partecipante, operazione in operazioni:
            try:
                invia_comunicazione_massa(
                    email=partecipante.famiglia.email,
                    nome=partecipante.nome,
                    oggetto=oggetto,
                    testo_libero=testo_libero,
                    riferimento_tecnico=operazione.riferimento_tecnico,
                )
                log = LogEvento(
                    oggetto_tipo="partecipante",
                    oggetto_id=partecipante.id,
                    azione="email_massiva_inviata",
                    operatore=username,
                    dettagli={"partecipante_id": partecipante.id, "oggetto": oggetto},
                )
                db.add(log)
                operazione.stato = "conclusa"
                inviate += 1
            except EmailServiceError as exc:
                operazione.stato = "incerta"
                incerte += 1
                logger.error("Invio comunicazione fallito per partecipante %s: %s", partecipante.id, exc)
            db.commit()
        risultato = f"Inviato a {inviate} destinatari."
        if incerte:
            risultato += f" Esito incerto per {incerte} email: contattare un amministratore."

    return templates.TemplateResponse(
        request=request,
        name="comunicazioni.html",
        context={
            "title": "Comunicazioni",
            "username": username,
            "filtri": filtri,
            "numero_destinatari": len(destinatari),
            "oggetto": oggetto,
            "testo_libero": testo_libero,
            "risultato": risultato,
        },
    )


@app.get("/report-pasti")
def report_pasti_pagina(request: Request, evento: str = "tutti", db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    righe = genera_report_pasti(db, tipo_evento=None if evento == "tutti" else evento)

    bosco_domenica = None
    if evento in ("tutti", "cun_fest"):
        bosco_domenica = conta_bosco_domenica(db, tipo_evento=None if evento == "tutti" else evento)

    return templates.TemplateResponse(
        request=request,
        name="report_pasti.html",
        context={
            "title": "Report pasti",
            "username": username,
            "righe": righe,
            "evento_corrente": evento,
            "bosco_domenica": bosco_domenica,
        },
    )


@app.get("/report-pasti/csv")
def report_pasti_csv(request: Request, evento: str = "tutti", db: Session = Depends(get_db)):
    username = get_current_operatore_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    righe = genera_report_pasti(db, tipo_evento=None if evento == "tutti" else evento)

    def genera_righe_csv():
        yield "data,colazioni,pranzi,cene\n"
        for riga in righe:
            yield f"{riga['data'].isoformat()},{riga['colazioni']},{riga['pranzi']},{riga['cene']}\n"

    return StreamingResponse(
        genera_righe_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=report_pasti.csv"},
    )


def _parse_float_opt(valore: str | None) -> float | None:
    """Converte una stringa di form in float, o None se vuota/assente."""
    if valore is None or valore.strip() == "":
        return None
    return float(valore.replace(",", "."))


FASCE_TARIFFA = ["Nord", "Altro"]
CHIAVE_CARTELLA_DRIVE = "google_drive_folder_id"


def _richiedi_admin_attuale(request: Request, db: Session) -> tuple[str | None, RedirectResponse | None]:
    username = get_current_operatore_username(request)
    if not username:
        return None, RedirectResponse(url="/login", status_code=303)
    operatore = db.query(Operatore).filter(Operatore.username == username).one_or_none()
    if not operatore or not operatore.attivo or not operatore.is_admin:
        raise HTTPException(status_code=403, detail="Sezione riservata agli amministratori attivi.")
    return username, None


def _edizione_stanze_scrittura(db: Session) -> Edizione:
    edizione = (
        db.query(Edizione).filter(Edizione.stato == "attiva")
        .populate_existing().with_for_update(of=Edizione).one_or_none()
    )
    if not edizione:
        raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
    return edizione


def _struttura_stanze_query(db: Session, edizione_id: int, tipo: str):
    if tipo == "edificio":
        return db.query(EdificioStanze).filter(EdificioStanze.edizione_id == edizione_id), EdificioStanze
    if tipo == "piano":
        return (
            db.query(PianoStanze).join(PianoStanze.edificio)
            .filter(EdificioStanze.edizione_id == edizione_id),
            PianoStanze,
        )
    if tipo == "stanza":
        return (
            db.query(Stanza).join(Stanza.piano).join(PianoStanze.edificio)
            .filter(EdificioStanze.edizione_id == edizione_id),
            Stanza,
        )
    raise HTTPException(status_code=422, detail="Tipo di struttura non valido.")


@app.get("/stanze/configurazione")
def configurazione_stanze(
    request: Request, notte: date | None = None, db: Session = Depends(get_db),
    edificio_id: int | None = None, piano_id: int | None = None,
    origine_id: int | None = None,
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizione = db.query(Edizione).filter(Edizione.stato == "attiva").one_or_none()
    if not edizione:
        raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
    edifici = (
        db.query(EdificioStanze)
        .options(joinedload(EdificioStanze.piani).joinedload(PianoStanze.stanze))
        .filter(EdificioStanze.edizione_id == edizione.id)
        .order_by(EdificioStanze.nome, EdificioStanze.id)
        .all()
    )
    origini = (
        db.query(Edizione).filter(Edizione.stato == "chiusa", Edizione.anno < edizione.anno)
        .order_by(Edizione.anno.desc(), Edizione.id.desc()).all()
    )
    origine = next((e for e in origini if e.id == origine_id), None)
    if origine_id is not None and origine is None:
        raise HTTPException(status_code=404, detail="Edizione di origine non valida.")
    anteprima = _anteprima_copia_edifici(db, edizione.id, origine.id) if origine else None
    edificio_selezionato = next((e for e in edifici if e.id == edificio_id), None)
    if edificio_id is not None and edificio_selezionato is None:
        raise HTTPException(status_code=404, detail="Edificio non trovato nell'edizione attiva.")
    if piano_id is not None and edificio_selezionato is None:
        raise HTTPException(status_code=422, detail="Seleziona prima un edificio.")
    piano_selezionato = next(
        (p for p in edificio_selezionato.piani if p.id == piano_id), None
    ) if edificio_selezionato else None
    if piano_id is not None and piano_selezionato is None:
        raise HTTPException(status_code=404, detail="Piano non trovato nell'edificio selezionato.")
    periodi = db.query(PeriodoEvento).filter(PeriodoEvento.edizione_id == edizione.id).all()
    date_inizio = [periodo.data_inizio for periodo in periodi if periodo.data_inizio]
    date_fine = [periodo.data_fine for periodo in periodi if periodo.data_fine]
    inizio = min(date_inizio) if date_inizio else None
    fine = max(date_fine) if date_fine else None
    notte = notte or inizio
    indisponibilita = (
        db.query(IndisponibilitaStanze).filter(IndisponibilitaStanze.notte == notte).all()
        if notte else []
    )
    disponibilita = {
        stanza.id: _stanza_disponibile(stanza, indisponibilita)
        for edificio in edifici for piano in edificio.piani for stanza in piano.stanze
    }
    return templates.TemplateResponse(
        request=request,
        name="configurazione_stanze.html",
        context={
            "title": "Configurazione stanze",
            "username": username,
            "edizione": edizione,
            "edifici": edifici,
            "origini": origini,
            "origine": origine,
            "anteprima_copia": anteprima,
            "edificio_selezionato": edificio_selezionato,
            "piani_ordinati": sorted(
                edificio_selezionato.piani,
                key=lambda piano: (*chiave_piano(edificio_selezionato.nome, piano.nome), piano.id),
            ) if edificio_selezionato else [],
            "piano_selezionato": piano_selezionato,
            "notte": notte,
            "inizio": inizio,
            "fine": fine,
            "disponibilita": disponibilita,
            "token": crea_token_edizioni(username),
        },
    )


def _anteprima_copia_edifici(db: Session, destinazione_id: int, origine_id: int) -> dict:
    edifici_origine = (
        db.query(EdificioStanze)
        .options(joinedload(EdificioStanze.piani).joinedload(PianoStanze.stanze))
        .filter_by(edizione_id=origine_id).order_by(EdificioStanze.nome, EdificioStanze.id).all()
    )
    presenti = {nome for (nome,) in db.query(EdificioStanze.nome).filter_by(edizione_id=destinazione_id).all()}
    return {
        "da_copiare": [edificio for edificio in edifici_origine if edificio.nome not in presenti],
        "esclusi": [edificio for edificio in edifici_origine if edificio.nome in presenti],
    }


def _edifici_edizione(db: Session, edizione_id: int) -> list[EdificioStanze]:
    return (
        db.query(EdificioStanze)
        .options(joinedload(EdificioStanze.piani).joinedload(PianoStanze.stanze))
        .filter_by(edizione_id=edizione_id).order_by(EdificioStanze.nome, EdificioStanze.id).all()
    )


def _copia_strutture(db: Session, edifici: list[EdificioStanze], destinazione_id: int):
    for edificio in edifici:
        nuovo = EdificioStanze(
            edizione_id=destinazione_id, nome=edificio.nome,
            zona_giovani=edificio.zona_giovani, richiede_verifica=True,
        )
        db.add(nuovo)
        for piano in edificio.piani:
            nuovo_piano = PianoStanze(edificio=nuovo, nome=piano.nome, zona_giovani=piano.zona_giovani)
            db.add(nuovo_piano)
            for stanza in piano.stanze:
                db.add(Stanza(piano=nuovo_piano, nome=stanza.nome,
                              capienza=stanza.capienza, zona_giovani=stanza.zona_giovani))


@app.post("/stanze/configurazione/copia")
def copia_edifici_stanze(
    request: Request, origine_id: int = Form(...), token: str = Form(...),
    edifici_ids: list[int] = Form(...), db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    origine = db.query(Edizione).filter(
        Edizione.id == origine_id, Edizione.stato == "chiusa", Edizione.anno < edizione.anno,
    ).one_or_none()
    if not origine:
        raise HTTPException(status_code=404, detail="Edizione di origine non valida.")
    anteprima = _anteprima_copia_edifici(db, edizione.id, origine.id)
    da_copiare = anteprima["da_copiare"]
    if not da_copiare or len(edifici_ids) != len(da_copiare) or set(edifici_ids) != {e.id for e in da_copiare}:
        raise HTTPException(status_code=409, detail="La struttura è cambiata: ricarica l'anteprima prima di copiare.")
    try:
        _copia_strutture(db, da_copiare, edizione.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Copia non riuscita: la struttura è cambiata o contiene dati non validi.") from exc
    return RedirectResponse(url="/stanze/configurazione?ok=1", status_code=303)


@app.post("/stanze/configurazione/verifica")
def verifica_edificio_stanze(
    request: Request, edificio_id: int = Form(...), token: str = Form(...),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    edificio = db.query(EdificioStanze).filter_by(id=edificio_id, edizione_id=edizione.id).one_or_none()
    if not edificio:
        raise HTTPException(status_code=404, detail="Edificio non trovato nell'edizione attiva.")
    if not edificio.richiede_verifica:
        raise HTTPException(status_code=409, detail="L'edificio non richiede una verifica.")
    edificio.richiede_verifica = False
    db.commit()
    return RedirectResponse(url=_url_configurazione_stanze("edificio", edificio), status_code=303)


def _url_configurazione_stanze(tipo: str, oggetto, notte: date | None = None) -> str:
    if tipo == "edificio":
        parametri = {"edificio_id": oggetto.id}
    elif tipo == "piano":
        parametri = {"edificio_id": oggetto.edificio_id, "piano_id": oggetto.id}
    else:
        parametri = {"edificio_id": oggetto.piano.edificio_id, "piano_id": oggetto.piano_id}
    parametri["ok"] = "1"
    if notte:
        parametri["notte"] = notte.isoformat()
    return "/stanze/configurazione?" + urlencode(parametri)


@app.post("/stanze/configurazione")
def salva_configurazione_stanze(
    request: Request,
    tipo: str = Form(...),
    azione: str = Form(...),
    nome: str = Form(...),
    token: str = Form(...),
    oggetto_id: int | None = Form(None),
    padre_id: int | None = Form(None),
    capienza: int | None = Form(None),
    indisponibile: str | None = Form(None),
    zona_giovani: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    if tipo not in ("edificio", "piano", "stanza") or azione not in ("crea", "aggiorna"):
        raise HTTPException(status_code=422, detail="Operazione non valida.")
    nome = nome.strip()
    if not nome:
        raise HTTPException(status_code=422, detail="Il nome è obbligatorio.")
    if tipo == "stanza" and (capienza is None or capienza < 1):
        raise HTTPException(status_code=422, detail="La capienza deve essere un numero intero positivo.")

    edizione = _edizione_stanze_scrittura(db)
    query, modello = _struttura_stanze_query(db, edizione.id, tipo)

    if azione == "aggiorna":
        oggetto = query.filter(modello.id == oggetto_id).one_or_none()
        if not oggetto:
            raise HTTPException(status_code=404, detail="Struttura non trovata nell'edizione attiva.")
    elif tipo == "edificio":
        oggetto = EdificioStanze(edizione_id=edizione.id)
        db.add(oggetto)
    elif tipo == "piano":
        padre = db.query(EdificioStanze).filter_by(id=padre_id, edizione_id=edizione.id).one_or_none()
        if not padre:
            raise HTTPException(status_code=404, detail="Edificio non trovato nell'edizione attiva.")
        oggetto = PianoStanze(edificio_id=padre.id)
        db.add(oggetto)
    else:
        padre = (
            db.query(PianoStanze).join(PianoStanze.edificio)
            .filter(PianoStanze.id == padre_id, EdificioStanze.edizione_id == edizione.id)
            .one_or_none()
        )
        if not padre:
            raise HTTPException(status_code=404, detail="Piano non trovato nell'edizione attiva.")
        oggetto = Stanza(piano_id=padre.id)
        db.add(oggetto)

    oggetto.nome = nome
    oggetto.indisponibile = indisponibile is not None
    oggetto.zona_giovani = zona_giovani is not None
    if tipo == "stanza":
        oggetto.capienza = capienza
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Identificazione già utilizzata o dati non validi.") from exc
    return RedirectResponse(url=_url_configurazione_stanze(tipo, oggetto), status_code=303)


@app.post("/stanze/configurazione/multipla")
def crea_stanze_multiple(
    payload: RichiestaStanzeMultiple, request: Request, db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(payload.token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    piano = (
        db.query(PianoStanze).join(PianoStanze.edificio)
        .filter(PianoStanze.id == payload.piano_id, EdificioStanze.edizione_id == edizione.id)
        .with_for_update(of=PianoStanze).one_or_none()
    )
    if not piano:
        raise HTTPException(status_code=404, detail="Piano non trovato nell'edizione attiva.")
    nomi = [stanza.nome for stanza in payload.stanze]
    esistenti = db.query(Stanza.nome).filter(Stanza.piano_id == piano.id, Stanza.nome.in_(nomi)).all()
    if esistenti:
        raise HTTPException(status_code=409, detail="Uno o più nomi sono già utilizzati nel piano.")
    db.add_all([Stanza(piano_id=piano.id, nome=stanza.nome, capienza=stanza.capienza) for stanza in payload.stanze])
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Stanze già presenti o dati non validi: ricarica e riprova.") from exc
    return {"status": "ok", "url": _url_configurazione_stanze("piano", piano)}


@app.post("/stanze/indisponibilita")
def salva_indisponibilita_stanze(
    request: Request,
    tipo: str = Form(...),
    oggetto_id: int = Form(...),
    inizio: date = Form(...),
    fine: date = Form(...),
    azione: str = Form(...),
    token: str = Form(...),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    if azione not in ("indisponibile", "rimuovi") or fine < inizio:
        raise HTTPException(status_code=422, detail="Intervallo o operazione non validi.")
    edizione = _edizione_stanze_scrittura(db)
    query, modello = _struttura_stanze_query(db, edizione.id, tipo)
    oggetto = query.filter(modello.id == oggetto_id).one_or_none()
    if not oggetto:
        raise HTTPException(status_code=404, detail="Struttura non trovata nell'edizione attiva.")
    _valida_intervallo_indisponibilita(db, edizione.id, inizio, fine)
    _modifica_intervallo_indisponibilita(db, tipo, oggetto_id, inizio, fine, azione)
    db.commit()
    return RedirectResponse(url=_url_configurazione_stanze(tipo, oggetto, inizio), status_code=303)


def _limiti_indisponibilita(db: Session, edizione_id: int):
    periodi = db.query(PeriodoEvento).filter_by(edizione_id=edizione_id).all()
    inizi = [p.data_inizio for p in periodi if p.data_inizio]
    fini = [p.data_fine for p in periodi if p.data_fine]
    return (min(inizi) if inizi else None, max(fini) if fini else None)


def _valida_intervallo_indisponibilita(db: Session, edizione_id: int, inizio: date, fine: date):
    primo, ultimo = _limiti_indisponibilita(db, edizione_id)
    if primo is None or ultimo is None:
        raise HTTPException(status_code=409, detail="Configura prima i periodi dell'edizione.")
    if fine < inizio or inizio < primo or fine > ultimo:
        raise HTTPException(status_code=422, detail="L'intervallo deve rientrare nei periodi dell'edizione.")


def _modifica_intervallo_indisponibilita(
    db: Session, tipo: str, oggetto_id: int, inizio: date, fine: date, azione: str,
):
    campo = getattr(IndisponibilitaStanze, f"{tipo}_id")
    esistenti = (
        db.query(IndisponibilitaStanze)
        .filter(campo == oggetto_id, IndisponibilitaStanze.notte >= inizio, IndisponibilitaStanze.notte <= fine)
        .all()
    )
    if azione == "rimuovi":
        for elemento in esistenti:
            db.delete(elemento)
    else:
        notti_esistenti = {elemento.notte for elemento in esistenti}
        notte = inizio
        while notte <= fine:
            if notte not in notti_esistenti:
                db.add(IndisponibilitaStanze(**{f"{tipo}_id": oggetto_id, "notte": notte}))
            if notte == fine:
                break
            notte += timedelta(days=1)


@app.post("/stanze/indisponibilita/multiple")
def salva_indisponibilita_multiple(
    dati: RichiestaIndisponibilitaMultiple, request: Request, db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(dati.token, username)
    edizione = _edizione_stanze_scrittura(db)
    stanze = (
        db.query(Stanza).join(Stanza.piano).join(PianoStanze.edificio)
        .filter(EdificioStanze.edizione_id == edizione.id, PianoStanze.id == dati.piano_id,
                Stanza.id.in_(dati.stanze_ids)).all()
    )
    if len(stanze) != len(dati.stanze_ids):
        raise HTTPException(status_code=404, detail="Stanze non trovate nel piano dell'edizione attiva.")
    if dati.ambito == "intervallo":
        if dati.inizio is None or dati.fine is None:
            raise HTTPException(status_code=422, detail="Indica prima e ultima notte.")
        _valida_intervallo_indisponibilita(db, edizione.id, dati.inizio, dati.fine)
    try:
        for stanza in stanze:
            if dati.ambito == "intero":
                stanza.indisponibile = dati.azione == "indisponibile"
                if dati.azione == "rimuovi":
                    for blocco in db.query(IndisponibilitaStanze).filter_by(stanza_id=stanza.id):
                        db.delete(blocco)
            else:
                _modifica_intervallo_indisponibilita(
                    db, "stanza", stanza.id, dati.inizio, dati.fine, dati.azione,
                )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Disponibilita cambiata: ricarica e verifica le stanze.") from exc
    return {"stanze_aggiornate": len(stanze)}


@app.get("/stanze/disponibilita")
def disponibilita_stanze(
    request: Request, edificio_id: int | None = None, piano_id: int | None = None,
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    if edizione is None:
        raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
    edifici = _edifici_edizione(db, edizione.id)
    edificio = next((e for e in edifici if e.id == edificio_id), None) if edificio_id else next(iter(edifici), None)
    if edificio_id is not None and edificio is None:
        raise HTTPException(status_code=404, detail="Edificio non trovato.")
    piani = sorted(edificio.piani, key=lambda p: (*chiave_piano(edificio.nome, p.nome), p.id)) if edificio else []
    piano = next((p for p in piani if p.id == piano_id), None) if piano_id else next(iter(piani), None)
    if piano_id is not None and piano is None:
        raise HTTPException(status_code=404, detail="Piano non trovato nell'edificio.")
    inizio, fine = _limiti_indisponibilita(db, edizione.id)
    notti = []
    if inizio and fine and fine >= inizio:
        notti = _notti_ordinarie(inizio, fine) + [fine]
    stanze = sorted(piano.stanze, key=lambda s: (s.nome.casefold(), s.id)) if piano else []
    stanze_ids = [s.id for s in stanze]
    blocchi = db.query(IndisponibilitaStanze).filter(or_(
        IndisponibilitaStanze.stanza_id.in_(stanze_ids),
        IndisponibilitaStanze.piano_id == (piano.id if piano else None),
        IndisponibilitaStanze.edificio_id == (edificio.id if edificio else None),
    )).all() if piano else []
    occupazioni = {
        (id_, notte): numero for id_, notte, numero in
        db.query(AssegnazioneStanza.stanza_id, AssegnazioneStanza.notte, func.count(AssegnazioneStanza.id))
        .filter(AssegnazioneStanza.stanza_id.in_(stanze_ids))
        .group_by(AssegnazioneStanza.stanza_id, AssegnazioneStanza.notte)
    }
    righe = []
    for stanza in stanze:
        celle = []
        for notte in notti:
            cause = []
            if edificio.richiede_verifica:
                cause.append("Edificio da verificare")
            for tipo, oggetto in (("Edificio", edificio), ("Piano", piano), ("Stanza", stanza)):
                if oggetto.indisponibile or any(
                    b.notte == notte and getattr(b, tipo.lower() + "_id") == oggetto.id for b in blocchi
                ):
                    cause.append(tipo + " indisponibile")
            occupati = occupazioni.get((stanza.id, notte), 0)
            celle.append({"notte": notte, "cause": cause, "occupati": occupati})
        righe.append({"stanza": stanza, "celle": celle})
    return templates.TemplateResponse(request=request, name="disponibilita_stanze.html", context={
        "title": "Disponibilita stanze", "username": username, "edizione": edizione,
        "edifici": edifici, "edificio": edificio, "piani": piani, "piano": piano,
        "righe": righe, "notti": notti, "inizio": inizio, "fine": fine,
        "token": crea_token_edizioni(username),
    })


def _richiedi_consultazione_stanze(request: Request, db: Session):
    return _richiedi_operatore_attuale(request, db)


def _richiedi_assegnazione_stanze(request: Request, db: Session):
    return _richiedi_operatore_attuale(request, db)


def _verifica_contesto_stanza(db: Session, edizione_id: int, stanza_id: int | None):
    if stanza_id is not None:
        stanze, _ = _struttura_stanze_query(db, edizione_id, "stanza")
        if not stanze.filter(Stanza.id == stanza_id).one_or_none():
            raise HTTPException(status_code=404, detail="Stanza non trovata nell'edizione attiva.")


def _dati_viste_stanze(request: Request, db: Session):
    username, redirect = _richiedi_consultazione_stanze(request, db)
    if redirect:
        return None, redirect
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    if not edizione:
        raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
    quadro = quadro_sistemazioni(db, edizione.id, None)
    nuclei = {}
    for riga in quadro["persone"]:
        persona = riga["persona"]
        gruppo = nuclei.setdefault(persona.famiglia_id, {"famiglia": persona.famiglia, "membri": []})
        gruppo["membri"].append(riga)
    gruppi = []
    for famiglia_id, gruppo in nuclei.items():
        gruppo["proposte"] = suggerimenti_nucleo(quadro, famiglia_id)
        gruppo["attenzione"] = any(
            riga["notti_mancanti"] or riga["errore_date"]
            or any(riga["problemi"][a.id] for a in riga["assegnazioni"])
            for riga in gruppo["membri"]
        )
        gruppi.append(gruppo)
    gruppi.sort(key=lambda gruppo: (
        not gruppo["attenzione"],
        len(gruppo["proposte"]["alternative"]),
        -len(gruppo["membri"]),
        gruppo["famiglia"].referente_cognome.casefold(),
        gruppo["famiglia"].referente_nome.casefold(),
        gruppo["famiglia"].id,
    ))
    edifici = (
        db.query(EdificioStanze).filter_by(edizione_id=edizione.id)
        .order_by(EdificioStanze.nome, EdificioStanze.id).all()
    )
    periodi = db.query(PeriodoEvento).filter_by(edizione_id=edizione.id).all()
    notti = set()
    for periodo in periodi:
        if periodo.data_inizio and periodo.data_fine and periodo.data_inizio <= periodo.data_fine:
            notti.update(_notti_ordinarie(periodo.data_inizio, periodo.data_fine))
    for riga in quadro["persone"]:
        notti.update(riga["notti_previste"])
    notti.update(notte for _, notte in quadro["occupazioni"])
    notti = sorted(notti)
    return {
        "username": username, "edizione": edizione, "quadro": quadro, "gruppi": gruppi,
        "notti": notti, "sintesi": sintesi_per_edificio(quadro, edifici, notti),
        "riepilogo": riepilogo_persone(quadro), "token": crea_token_edizioni(username),
    }, None


def _risposta_viste_stanze(request: Request, nome: str, dati: dict):
    risposta = templates.TemplateResponse(request=request, name=nome, context=dati)
    risposta.headers["Cache-Control"] = "no-store"
    return risposta


@app.get("/stanze")
def pagina_stanze(request: Request, notte: date | None = None, db: Session = Depends(get_db)):
    dati, redirect = _dati_viste_stanze(request, db)
    if redirect:
        return redirect
    dati["title"] = "Gestione stanze"
    dati["notte"] = notte
    return _risposta_viste_stanze(request, "panoramica_stanze.html", dati)


@app.get("/stanze/edifici/{edificio_id}")
def pagina_edificio_stanze(edificio_id: int, request: Request, db: Session = Depends(get_db)):
    dati, redirect = _dati_viste_stanze(request, db)
    if redirect:
        return redirect
    edificio = next((riga for riga in dati["sintesi"] if riga["edificio"].id == edificio_id), None)
    if edificio is None:
        raise HTTPException(status_code=404, detail="Edificio non trovato nell'edizione attiva.")
    dati.update({"title": f"Edificio {edificio['edificio'].nome}", "edificio": edificio})
    return _risposta_viste_stanze(request, "edificio_stanze.html", dati)


@app.get("/stanze/persone")
def pagina_persone_stanze(
    request: Request, db: Session = Depends(get_db), stanza_id: int | None = None,
):
    dati, redirect = _dati_viste_stanze(request, db)
    if redirect:
        return redirect
    stanza = next((s for s in dati["quadro"]["stanze"] if s.id == stanza_id), None)
    if stanza_id is not None and stanza is None:
        raise HTTPException(status_code=404, detail="Stanza non trovata nell'edizione attiva.")
    dati["title"] = "Persone e nuclei"
    dati["stanza_selezionata"] = stanza
    return _risposta_viste_stanze(request, "persone_stanze.html", dati)


@app.get("/stanze/nuclei/{famiglia_id}")
def pagina_nucleo_stanze(
    famiglia_id: int, request: Request, db: Session = Depends(get_db), stanza_id: int | None = None,
):
    dati, redirect = _dati_viste_stanze(request, db)
    if redirect:
        return redirect
    gruppo = next((g for g in dati["gruppi"] if g["famiglia"].id == famiglia_id), None)
    if gruppo is None:
        raise HTTPException(status_code=404, detail="Nucleo non trovato nell'edizione attiva.")
    stanza = next((s for s in dati["quadro"]["stanze"] if s.id == stanza_id), None)
    if stanza_id is not None and stanza is None:
        raise HTTPException(status_code=404, detail="Stanza non trovata nell'edizione attiva.")
    if stanza:
        gruppo["proposte"] = {
            "alternative": [a for a in gruppo["proposte"]["alternative"] if a["stanza"].id == stanza.id],
            "motivo": gruppo["proposte"]["motivo"],
        }
    dati.update({"title": "Dettaglio nucleo", "gruppi": [gruppo], "notte": None, "stanza_selezionata": stanza})
    risposta = templates.TemplateResponse(
        request=request,
        name="stanze.html",
        context=dati,
    )
    risposta.headers["Cache-Control"] = "no-store"
    return risposta


@app.post("/stanze/altrove")
def segnala_pernottamento_altrove(
    request: Request,
    partecipante_id: int = Form(...),
    dorme_altrove: bool = Form(...),
    token: str = Form(...),
    db: Session = Depends(get_db),
    contesto_stanza: Annotated[int | None, Form()] = None,
):
    username, redirect = _richiedi_assegnazione_stanze(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    _verifica_contesto_stanza(db, edizione.id, contesto_stanza)
    partecipante = (
        db.query(Partecipante).join(Partecipante.famiglia)
        .filter(Partecipante.id == partecipante_id, Famiglia.edizione_id == edizione.id)
        .with_for_update(of=Partecipante).one_or_none()
    )
    if not partecipante:
        raise HTTPException(status_code=404, detail="Partecipante non trovato nell'edizione attiva.")
    sistemazione = db.get(SistemazionePartecipante, partecipante_id)
    if sistemazione is None:
        sistemazione = SistemazionePartecipante(partecipante_id=partecipante_id)
        db.add(sistemazione)
    sistemazione.dorme_altrove = dorme_altrove
    famiglia_id = partecipante.famiglia_id
    db.commit()
    url = f"/stanze/nuclei/{famiglia_id}"
    if contesto_stanza is not None:
        url += f"?stanza_id={contesto_stanza}"
    return RedirectResponse(url=url, status_code=303)


@app.post("/stanze/assegnazioni")
def assegna_stanze(
    payload: RichiestaAssegnazioniStanze, request: Request, db: Session = Depends(get_db)
):
    username, redirect = _richiedi_assegnazione_stanze(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(payload.token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    risultato = applica_assegnazioni(db, edizione.id, username, payload)
    if risultato["status"] == "conferma_richiesta":
        db.rollback()
        return JSONResponse(status_code=409, content=risultato, headers={"Cache-Control": "no-store"})
    return risultato


@app.post("/stanze/assegnazioni/rimuovi")
def rimuovi_assegnazione_stanza(
    request: Request,
    assegnazione_id: int = Form(...),
    token: str = Form(...),
    db: Session = Depends(get_db),
    contesto_stanza: Annotated[int | None, Form()] = None,
):
    username, redirect = _richiedi_assegnazione_stanze(request, db)
    if redirect:
        return redirect
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")
    edizione = _edizione_stanze_scrittura(db)
    _verifica_contesto_stanza(db, edizione.id, contesto_stanza)
    assegnazione = (
        db.query(AssegnazioneStanza)
        .join(AssegnazioneStanza.partecipante).join(Partecipante.famiglia)
        .filter(AssegnazioneStanza.id == assegnazione_id, Famiglia.edizione_id == edizione.id)
        .with_for_update(of=AssegnazioneStanza).one_or_none()
    )
    if not assegnazione:
        raise HTTPException(status_code=404, detail="Assegnazione non trovata nell'edizione attiva.")
    famiglia_id = assegnazione.partecipante.famiglia_id
    db.delete(assegnazione)
    db.commit()
    url = f"/stanze/nuclei/{famiglia_id}"
    if contesto_stanza is not None:
        url += f"?stanza_id={contesto_stanza}"
    return RedirectResponse(url=url, status_code=303)


def _dati_riepilogo_stanze(request: Request, db: Session):
    username, redirect = _richiedi_consultazione_stanze(request, db)
    if redirect:
        return None, redirect
    edizione = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    if not edizione:
        raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
    regolari, irregolari, altre_anomalie = riepilogo_sistemazioni(quadro_sistemazioni(db, edizione.id, None))
    return (username, edizione, regolari, irregolari, altre_anomalie), None


@app.get("/stanze/riepilogo")
def riepilogo_stanze(request: Request, db: Session = Depends(get_db)):
    dati, redirect = _dati_riepilogo_stanze(request, db)
    if redirect:
        return redirect
    username, edizione, regolari, irregolari, altre_anomalie = dati
    risposta = templates.TemplateResponse(
        request=request, name="riepilogo_stanze.html",
        context={
            "title": "Riepilogo sistemazioni", "username": username, "edizione": edizione,
            "regolari": regolari, "irregolari": irregolari, "altre_anomalie": altre_anomalie,
        },
    )
    risposta.headers["Cache-Control"] = "no-store"
    return risposta


@app.get("/stanze/riepilogo.xlsx")
def scarica_riepilogo_stanze(request: Request, db: Session = Depends(get_db)):
    dati, redirect = _dati_riepilogo_stanze(request, db)
    if redirect:
        return redirect
    _, edizione, regolari, irregolari, altre_anomalie = dati
    return Response(
        content=genera_excel_stanze(regolari, len(irregolari) + altre_anomalie),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="sistemazioni-{edizione.anno}.xlsx"',
            "Cache-Control": "no-store",
        },
    )


def _bozza_modificabile(db: Session, edizione_id: int) -> Edizione:
    edizione = db.query(Edizione).populate_existing().filter(Edizione.id == edizione_id).with_for_update().one_or_none()
    if not edizione or edizione.stato != "bozza":
        raise HTTPException(status_code=404, detail="Bozza non trovata o non modificabile.")
    return edizione


def _riepilogo_edifici(edifici: list[EdificioStanze]):
    return [{
        "id": e.id, "nome": e.nome, "piani": len(e.piani),
        "stanze": sum(len(p.stanze) for p in e.piani),
        "posti": sum(s.capienza for p in e.piani for s in p.stanze),
        "verifica": e.richiede_verifica,
    } for e in edifici]


@app.post("/edizioni/{edizione_id}/strutture/copia")
def edizioni_copia_strutture(
    edizione_id: int, dati: RichiestaCopiaStruttureBozza,
    request: Request, db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(dati.token, username)
    _bozza_modificabile(db, edizione_id)
    origine = db.query(Edizione).populate_existing().filter_by(
        id=dati.origine_id, stato="attiva",
    ).with_for_update().one_or_none()
    if origine is None:
        raise HTTPException(status_code=409, detail="L'edizione di origine non e piu attiva. Ricarica il riepilogo.")
    candidati = _edifici_edizione(db, origine.id)
    scelti = [e for e in candidati if e.id in dati.edifici_ids]
    presenti = _edifici_edizione(db, edizione_id)
    if len(scelti) != len(dati.edifici_ids):
        raise HTTPException(status_code=422, detail="Selezione edifici non valida per l'edizione attiva.")
    nomi_presenti = {p.nome for p in presenti}
    if any(e.nome in nomi_presenti for e in scelti):
        raise HTTPException(status_code=409, detail="Un edificio selezionato e gia nella bozza. Ricarica il riepilogo.")
    try:
        _copia_strutture(db, scelti, edizione_id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Copia non completata. Nessun edificio copiato.") from exc
    return {"ok": True, "copiati": len(scelti)}


def _verifica_token_bozza(token: str, username: str) -> None:
    if not verifica_token_edizioni(token, username):
        raise HTTPException(status_code=403, detail="Richiesta non valida. Ricarica la pagina e riprova.")


@app.get("/edizioni")
def edizioni_pagina(request: Request, bozza: int | None = None, db: Session = Depends(get_db)):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizioni = db.query(Edizione).order_by(Edizione.anno.desc(), Edizione.id.desc()).all()
    attiva = next((e for e in edizioni if e.stato == "attiva"), None)
    selezionata = None
    periodi = {}
    tariffe = []
    if bozza is not None:
        selezionata = db.query(Edizione).filter(Edizione.id == bozza, Edizione.stato == "bozza").one_or_none()
        if not selezionata:
            raise HTTPException(status_code=404, detail="Bozza non trovata.")
        periodi = {
            p.tipo_evento: p for p in db.query(PeriodoEvento).filter(PeriodoEvento.edizione_id == bozza).all()
        }
        tariffe = db.query(Tariffa).filter(Tariffa.edizione_id == bozza).order_by(Tariffa.id).all()
    return templates.TemplateResponse(
        request=request,
        name="edizioni.html",
        context={
            "title": "Gestione edizioni",
            "username": username,
            "edizioni": edizioni,
            "bozza": selezionata,
            "periodi": periodi,
            "tariffe": tariffe,
            "token_edizioni": crea_token_edizioni(username),
            "fasce_tariffa": FASCE_TARIFFA,
            "strutture_bozza": _riepilogo_edifici(_edifici_edizione(db, selezionata.id)) if selezionata else [],
            "origine_strutture": attiva,
            "strutture_candidate": _riepilogo_edifici(_edifici_edizione(db, attiva.id)) if selezionata and attiva else [],
        },
    )


@app.post("/edizioni/bozza")
def edizioni_crea_bozza(
    request: Request, anno: int = Form(...), token: str = Form(...), db: Session = Depends(get_db)
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    if not 1 <= anno <= 9999:
        raise HTTPException(status_code=422, detail="Anno non valido.")
    edizione = Edizione(anno=anno, stato="bozza")
    db.add(edizione)
    db.flush()
    edizione_id = edizione.id
    db.commit()
    return RedirectResponse(url=f"/edizioni?bozza={edizione_id}", status_code=303)


@app.get("/edizioni/operazioni")
def edizioni_operazioni(request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    operazioni = (
        db.query(OperazioneEdizione)
        .join(Edizione)
        .filter(Edizione.stato == "attiva", OperazioneEdizione.stato.in_(("in_corso", "incerta")))
        .order_by(OperazioneEdizione.creata_il, OperazioneEdizione.id)
        .all()
    )
    ricevute_da_verificare = [
        o.oggetto_id for o in operazioni
        if o.tipo == "eliminazione_storage" and o.oggetto_tipo == "ricevuta_pagamento"
    ]
    percorsi_storage = {}
    if ricevute_da_verificare:
        percorsi_storage = dict(
            db.query(RicevutaPagamento.id, RicevutaPagamento.storage_path)
            .filter(RicevutaPagamento.id.in_(ricevute_da_verificare))
            .all()
        )
    return templates.TemplateResponse(
        request=request,
        name="operazioni_edizione.html",
        context={
            "title": "Operazioni in sospeso",
            "username": username,
            "operazioni": operazioni,
            "percorsi_storage": percorsi_storage,
            "token_edizioni": crea_token_edizioni(username),
        },
    )


@app.post("/edizioni/operazioni/{operazione_id}/risolvi")
def edizioni_risolvi_operazione(
    operazione_id: int,
    request: Request,
    token: str = Form(...),
    esito: str = Form(...),
    attestazione: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    if attestazione != "confermo" or esito not in ("avvenuto", "non_avvenuto"):
        raise HTTPException(status_code=422, detail="Attesta la verifica e seleziona un esito accertato.")
    operazione = (
        db.query(OperazioneEdizione)
        .filter(
            OperazioneEdizione.id == operazione_id,
            OperazioneEdizione.edizione.has(Edizione.stato == "attiva"),
        )
        .with_for_update()
        .one_or_none()
    )
    if not operazione or operazione.stato not in ("in_corso", "incerta"):
        raise HTTPException(status_code=404, detail="Operazione non trovata o già risolta.")
    ricevuta = None
    if operazione.tipo == "caricamento_storage":
        famiglia = db.get(Famiglia, operazione.oggetto_id) if operazione.oggetto_tipo == "famiglia" else None
        if not famiglia or famiglia.edizione_id != operazione.edizione_id:
            raise HTTPException(status_code=409, detail="Nucleo Storage assente o di un'altra edizione.")
        ricevuta = db.query(RicevutaPagamento).filter_by(storage_path=operazione.riferimento_tecnico).one_or_none()
        if ricevuta and (
            ricevuta.famiglia_id != operazione.oggetto_id
            or ricevuta.famiglia.edizione_id != operazione.edizione_id
        ):
            raise HTTPException(status_code=409, detail="Ricevuta associata a un nucleo o edizione diversi.")
        if (esito == "avvenuto") != bool(ricevuta):
            raise HTTPException(status_code=409, detail="Riferimento Storage e ricevuta non sono coerenti.")
    elif operazione.tipo == "caricamento_drive":
        ricevuta = (
            db.get(RicevutaPagamento, operazione.oggetto_id)
            if operazione.oggetto_tipo == "ricevuta_pagamento" else None
        )
        if operazione.oggetto_tipo not in ("famiglia", "ricevuta_pagamento"):
            raise HTTPException(status_code=409, detail="Riferimento interno Drive non valido.")
        if operazione.oggetto_tipo == "famiglia":
            famiglia = db.get(Famiglia, operazione.oggetto_id)
            if not famiglia or famiglia.edizione_id != operazione.edizione_id:
                raise HTTPException(status_code=409, detail="Nucleo Drive assente o di un'altra edizione.")
        if operazione.oggetto_tipo == "ricevuta_pagamento" and (
            not ricevuta or ricevuta.famiglia.edizione_id != operazione.edizione_id
        ):
            raise HTTPException(status_code=409, detail="Ricevuta Drive assente o di un'altra edizione.")
        if ricevuta and bool(ricevuta.drive_file_id) != (ricevuta.drive_copia_stato == "completata"):
            raise HTTPException(status_code=409, detail="Stato e riferimento Drive non sono coerenti.")
        if (esito == "avvenuto") != bool(ricevuta and ricevuta.drive_file_id):
            raise HTTPException(status_code=409, detail="Riferimento Drive e ricevuta non sono coerenti.")
    elif operazione.tipo == "eliminazione_storage":
        if operazione.oggetto_tipo != "ricevuta_pagamento":
            raise HTTPException(status_code=409, detail="Riferimento della ricevuta non valido.")
        ricevuta = db.get(RicevutaPagamento, operazione.oggetto_id)
        if ricevuta and ricevuta.famiglia.edizione_id != operazione.edizione_id:
            raise HTTPException(status_code=409, detail="Ricevuta di un'altra edizione.")
        if (esito == "non_avvenuto") != bool(ricevuta):
            raise HTTPException(status_code=409, detail="Eliminazione e dati della ricevuta non sono coerenti.")
    elif operazione.tipo not in (
        "conferma_iscrizione", "aggiornamento_prezzo", "annullamento",
        "comunicazione_email",
    ):
        raise HTTPException(status_code=409, detail="L'operazione richiede una verifica specifica e non può essere risolta qui.")
    if operazione.tipo in ("caricamento_storage", "caricamento_drive") and esito == "avvenuto" and ricevuta:
        nuclei = (
            db.query(Partecipante.famiglia_id)
            .join(RicevutaPartecipante, RicevutaPartecipante.partecipante_id == Partecipante.id)
            .filter(RicevutaPartecipante.ricevuta_id == ricevuta.id)
            .all()
        )
        if not nuclei or any(nucleo_id != ricevuta.famiglia_id for (nucleo_id,) in nuclei):
            raise HTTPException(status_code=409, detail="Partecipanti e ricevuta non sono coerenti.")
    operazione.stato = "conclusa"
    operazione.esito_accertato = esito
    operazione.risolta_da = username
    operazione.risolta_il = datetime.now()
    db.add(LogEvento(
        oggetto_tipo="operazione_edizione",
        oggetto_id=operazione.id,
        azione="esito_operazione_accertato",
        operatore=username,
        dettagli={"esito": esito},
    ))
    db.commit()
    return RedirectResponse(url="/edizioni/operazioni", status_code=303)


@app.get("/edizioni/{edizione_id}/storico")
def edizioni_storico(edizione_id: int, request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione chiusa non trovata.")
    return _pagina_ricerca(request, db, username, edizione, FiltriRicerca(stato="tutti"), True)


@app.post("/edizioni/{edizione_id}/storico/ricerca")
async def edizioni_storico_ricerca(
    edizione_id: int, request: Request, db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione chiusa non trovata.")
    filtri = _filtri_da_dati(await request.form(), stato_default="tutti")
    return _pagina_ricerca(request, db, username, edizione, filtri, True)


@app.post("/edizioni/{edizione_id}/storico/pernottanti")
async def edizioni_storico_pernottanti(
    edizione_id: int, request: Request, db: Session = Depends(get_db),
):
    _, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione chiusa non trovata.")
    return await _download_pernottanti(request, db, edizione)


def _pagina_cancellazione(
    request: Request, db: Session, username: str, edizione_id: int, errore: str | None = None,
    status_code: int = 200,
):
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione chiusa non trovata.")
    inventario = None
    try:
        inventario = inventario_edizione(db, edizione_id)
    except InventarioNonValidoError as exc:
        errore = str(exc)
    procedura = db.query(CancellazioneEdizione).filter_by(edizione_id=edizione_id).one_or_none()
    file = (
        db.query(CancellazioneFile).filter_by(cancellazione_id=procedura.id).order_by(CancellazioneFile.id).all()
        if procedura else []
    )
    return templates.TemplateResponse(
        request=request,
        name="cancellazione_edizione.html",
        status_code=status_code,
        context={
            "title": "Eliminazione edizione",
            "username": username,
            "edizione": edizione,
            "inventario": inventario,
            "procedura": procedura,
            "file": file,
            "file_incerti": [r for r in file if r.stato in ("in_corso", "incerta")],
            "errore": errore,
            "token_edizioni": crea_token_edizioni(username),
        },
    )


@app.get("/edizioni/{edizione_id}/cancella")
def edizioni_cancellazione_pagina(edizione_id: int, request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    return _pagina_cancellazione(request, db, username, edizione_id)


@app.post("/edizioni/{edizione_id}/cancella")
def edizioni_cancella(
    edizione_id: int, request: Request, anno: str = Form(...), token: str = Form(...),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    edizione = db.query(Edizione).filter_by(id=edizione_id, stato="chiusa").one_or_none()
    if not edizione:
        raise HTTPException(status_code=404, detail="Edizione chiusa non trovata.")
    if anno != str(edizione.anno):
        raise HTTPException(status_code=422, detail="L'anno inserito non corrisponde all'edizione.")
    try:
        if not db.query(CancellazioneEdizione.id).filter_by(edizione_id=edizione_id).first():
            prepara_cancellazione(db, edizione_id, username)
        completata = esegui_cancellazione(db, edizione_id, username)
    except (CancellazioneNonDisponibileError, InventarioNonValidoError, StorageServiceError) as exc:
        db.rollback()
        return _pagina_cancellazione(request, db, username, edizione_id, errore=str(exc), status_code=409)
    if not completata:
        return RedirectResponse(url=f"/edizioni/{edizione_id}/cancella", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="cancellazione_edizione_completata.html",
        context={"title": "Edizione eliminata", "username": username},
    )


@app.post("/edizioni/{edizione_id}/cancella/risolvi")
def edizioni_cancellazione_risolvi(
    edizione_id: int, request: Request, token: str = Form(...), esito: str = Form(...),
    attestazione: str | None = Form(None), file_id: int | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    try:
        risolvi_cancellazione(db, edizione_id, username, file_id, esito, attestazione)
    except CancellazioneNonDisponibileError as exc:
        db.rollback()
        return _pagina_cancellazione(request, db, username, edizione_id, errore=str(exc), status_code=409)
    return RedirectResponse(url=f"/edizioni/{edizione_id}/cancella", status_code=303)


def _valida_periodo_bozza(dati: PeriodoBozzaRequest):
    if dati.tipo_evento not in TIPI_EVENTO_LABELS:
        raise HTTPException(status_code=422, detail="Evento non valido.")
    if dati.data_inizio and dati.data_fine and dati.data_fine < dati.data_inizio:
        raise HTTPException(status_code=422, detail=f"{TIPI_EVENTO_LABELS[dati.tipo_evento]}: la data finale precede quella iniziale.")


CAMPI_IMPORTO_BOZZA = (
    "prezzo_notte", "prezzo_colazione", "prezzo_pranzo", "prezzo_cena",
    "tetto_spesa_fascia", "sconto_giovani_percentuale",
)


def _valida_tariffa_bozza(db: Session, edizione_id: int, dati: TariffaBozzaRequest):
    if dati.tipo_evento not in TIPI_EVENTO_LABELS or dati.fascia not in ("", *FASCE_TARIFFA):
        raise HTTPException(status_code=422, detail="Evento o fascia non validi.")
    tariffa = None
    if dati.tariffa_id is not None:
        tariffa = db.query(Tariffa).filter_by(id=dati.tariffa_id, edizione_id=edizione_id).one_or_none()
        if tariffa is None:
            raise HTTPException(status_code=404, detail="Tariffa della bozza non trovata.")
    try:
        valori = {nome: _parse_float_opt(getattr(dati, nome)) for nome in CAMPI_IMPORTO_BOZZA}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Importo tariffa non valido.") from exc
    if any(v is not None and not math.isfinite(v) for v in valori.values()):
        raise HTTPException(status_code=422, detail="Importo tariffa non valido.")
    return tariffa, valori


def _imposta_periodo_bozza(db: Session, edizione_id: int, dati: PeriodoBozzaRequest):
    periodo = db.query(PeriodoEvento).filter_by(
        edizione_id=edizione_id, tipo_evento=dati.tipo_evento,
    ).one_or_none()
    if periodo is None:
        periodo = PeriodoEvento(edizione_id=edizione_id, tipo_evento=dati.tipo_evento)
        db.add(periodo)
    periodo.data_inizio, periodo.data_fine = dati.data_inizio, dati.data_fine


def _imposta_tariffa_bozza(db: Session, edizione_id: int, dati: TariffaBozzaRequest, tariffa, valori):
    if tariffa is None:
        tariffa = Tariffa(edizione_id=edizione_id)
        db.add(tariffa)
    for nome, valore in valori.items():
        setattr(tariffa, nome, valore)
    tariffa.tipo_evento, tariffa.fascia = dati.tipo_evento, dati.fascia or None
    tariffa.attivo = dati.attivo
    return tariffa


@app.post("/edizioni/{edizione_id}/configurazione")
def edizioni_salva_configurazione(
    edizione_id: int, dati: RichiestaConfigurazioneBozza, request: Request,
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(dati.token, username)
    _bozza_modificabile(db, edizione_id)
    for periodo in dati.periodi:
        _valida_periodo_bozza(periodo)
    tariffe_validate = [_valida_tariffa_bozza(db, edizione_id, t) for t in dati.tariffe]
    try:
        for periodo in dati.periodi:
            _imposta_periodo_bozza(db, edizione_id, periodo)
        tariffe = [
            _imposta_tariffa_bozza(db, edizione_id, dati_tariffa, tariffa, valori)
            for dati_tariffa, (tariffa, valori) in zip(dati.tariffe, tariffe_validate)
        ]
        db.flush()
        ids = [t.id for t in tariffe]
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Salvataggio non completato. Nessuna modifica applicata.") from exc
    return {"ok": True, "tariffe_ids": ids}


@app.post("/edizioni/{edizione_id}/periodi/{tipo_evento}")
def edizioni_salva_periodo(
    edizione_id: int,
    tipo_evento: str,
    request: Request,
    token: str = Form(...),
    data_inizio: date | None = Form(None),
    data_fine: date | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    _bozza_modificabile(db, edizione_id)
    dati = PeriodoBozzaRequest(tipo_evento=tipo_evento, data_inizio=data_inizio, data_fine=data_fine)
    _valida_periodo_bozza(dati)
    _imposta_periodo_bozza(db, edizione_id, dati)
    db.commit()
    return RedirectResponse(url=f"/edizioni?bozza={edizione_id}", status_code=303)


@app.post("/edizioni/{edizione_id}/tariffe")
def edizioni_salva_tariffa(
    edizione_id: int,
    request: Request,
    token: str = Form(...),
    tipo_evento: str = Form(...),
    fascia: str = Form(""),
    tariffa_id: int | None = Form(None, gt=0),
    prezzo_notte: str = Form(""),
    prezzo_colazione: str = Form(""),
    prezzo_pranzo: str = Form(""),
    prezzo_cena: str = Form(""),
    tetto_spesa_fascia: str = Form(""),
    sconto_giovani_percentuale: str = Form(""),
    attivo: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    _bozza_modificabile(db, edizione_id)
    dati = TariffaBozzaRequest(
        tipo_evento=tipo_evento, fascia=fascia, tariffa_id=tariffa_id,
        prezzo_notte=prezzo_notte, prezzo_colazione=prezzo_colazione,
        prezzo_pranzo=prezzo_pranzo, prezzo_cena=prezzo_cena,
        tetto_spesa_fascia=tetto_spesa_fascia, sconto_giovani_percentuale=sconto_giovani_percentuale,
        attivo=attivo is not None,
    )
    tariffa, valori = _valida_tariffa_bozza(db, edizione_id, dati)
    _imposta_tariffa_bozza(db, edizione_id, dati, tariffa, valori)
    db.commit()
    return RedirectResponse(url=f"/edizioni?bozza={edizione_id}", status_code=303)


def _periodo_edizione_valido(periodo: PeriodoEvento) -> bool:
    if periodo.tipo_evento not in TIPI_EVENTO_LABELS or not periodo.data_inizio:
        return False
    if periodo.data_fine is None:
        return periodo.tipo_evento == "pranzo_cun"
    return periodo.data_fine >= periodo.data_inizio


@app.get("/edizioni/{edizione_id}/attivazione")
def edizioni_conferma_attivazione(
    edizione_id: int, request: Request, db: Session = Depends(get_db)
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    bozza = db.query(Edizione).filter_by(id=edizione_id, stato="bozza").one_or_none()
    if not bozza:
        raise HTTPException(status_code=404, detail="Bozza non trovata.")
    attiva = db.query(Edizione).filter_by(stato="attiva").one_or_none()
    periodi = db.query(PeriodoEvento).filter_by(edizione_id=edizione_id).all()
    tariffe_count = db.query(Tariffa).filter_by(edizione_id=edizione_id).count()
    return templates.TemplateResponse(
        request=request,
        name="attivazione_edizione.html",
        context={
            "title": "Conferma attivazione",
            "username": username,
            "bozza": bozza,
            "attiva": attiva,
            "periodi": periodi,
            "tariffe_count": tariffe_count,
            "strutture_bozza": _riepilogo_edifici(_edifici_edizione(db, edizione_id)),
            "periodo_valido": any(_periodo_edizione_valido(p) for p in periodi),
            "token_edizioni": crea_token_edizioni(username),
        },
    )


@app.post("/edizioni/{edizione_id}/attivazione")
def edizioni_attiva(
    edizione_id: int,
    request: Request,
    token: str = Form(...),
    conferma: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_admin_attuale(request, db)
    if redirect:
        return redirect
    _verifica_token_bozza(token, username)
    if conferma != "confermo":
        raise HTTPException(status_code=422, detail="Conferma esplicitamente l'attivazione.")

    bozza = _bozza_modificabile(db, edizione_id)
    attiva = db.query(Edizione).filter_by(stato="attiva").with_for_update().one_or_none()
    if attiva and db.query(OperazioneEdizione.id).filter(
        OperazioneEdizione.edizione_id == attiva.id,
        OperazioneEdizione.stato.in_(("in_corso", "incerta")),
    ).first():
        raise HTTPException(
            status_code=409,
            detail="Attivazione non disponibile: sono presenti operazioni in corso o dall'esito incerto.",
        )
    periodi = db.query(PeriodoEvento).filter_by(edizione_id=edizione_id).all()
    if not any(_periodo_edizione_valido(p) for p in periodi):
        raise HTTPException(status_code=422, detail="Configura almeno un evento con periodo valido.")

    try:
        if attiva:
            attiva.stato = "chiusa"
            db.flush()
        bozza.stato = "attiva"
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) == "uq_edizioni_attiva":
            raise HTTPException(status_code=409, detail="Un'altra attivazione è già stata completata.") from exc
        raise

    return RedirectResponse(url="/edizioni", status_code=303)


def _cartella_drive_configurata(db: Session) -> str | None:
    impostazione = db.get(ImpostazioneApp, CHIAVE_CARTELLA_DRIVE)
    if impostazione and impostazione.valore.strip():
        return impostazione.valore.strip()
    return os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip() or None


@app.get("/configurazione")
def configurazione_pagina(
    request: Request, sezione: str = "periodi", db: Session = Depends(get_db)
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    periodi = {
        r.tipo_evento: r for r in db.query(PeriodoEvento)
        .filter(PeriodoEvento.edizione.has(Edizione.stato == "attiva")).all()
    }
    tariffe = (
        db.query(Tariffa).filter(Tariffa.edizione.has(Edizione.stato == "attiva"))
        .order_by(Tariffa.tipo_evento, Tariffa.fascia).all()
    )
    operatori = db.query(Operatore).order_by(Operatore.username).all()
    cartella_drive = _cartella_drive_configurata(db)

    return templates.TemplateResponse(
        request=request,
        name="configurazione.html",
        context={
            "title": "Configurazione",
            "username": username,
            "sezione": sezione,
            "periodi": periodi,
            "tariffe": tariffe,
            "operatori": operatori,
            "fasce_tariffa": FASCE_TARIFFA,
            "cartella_drive": cartella_drive,
        },
    )


@app.post("/configurazione/drive/cartella")
def configurazione_salva_cartella_drive(
    request: Request,
    url_o_id: str = Form(...),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    try:
        folder_id = normalizza_id_cartella(url_o_id)
    except DriveServiceError as exc:
        query = urlencode({"sezione": "drive", "errore": str(exc)})
        return RedirectResponse(url=f"/configurazione?{query}", status_code=303)

    impostazione = db.get(ImpostazioneApp, CHIAVE_CARTELLA_DRIVE)
    folder_id_precedente = impostazione.valore if impostazione else None
    if impostazione:
        impostazione.valore = folder_id
    else:
        db.add(ImpostazioneApp(chiave=CHIAVE_CARTELLA_DRIVE, valore=folder_id))

    db.add(
        LogEvento(
            oggetto_tipo="impostazione_app",
            oggetto_id=None,
            azione="cartella_drive_ricevute_modificata",
            operatore=username,
            dettagli={"prima": folder_id_precedente, "dopo": folder_id},
        )
    )
    db.commit()
    return RedirectResponse(url="/configurazione?sezione=drive&ok=1", status_code=303)


@app.post("/configurazione/periodi/{tipo_evento}")
def configurazione_aggiorna_periodo(
    tipo_evento: str,
    request: Request,
    data_inizio: date | None = Form(None),
    data_fine: date | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    _edizione_attiva_con_blocco(db)
    periodo = db.query(PeriodoEvento).filter(
        PeriodoEvento.tipo_evento == tipo_evento,
        PeriodoEvento.edizione.has(Edizione.stato == "attiva"),
    ).first()
    if not periodo:
        if tipo_evento not in TIPI_EVENTO_LABELS:
            raise HTTPException(status_code=404, detail="Periodo evento non trovato.")
        edizione_attiva = db.query(Edizione).filter(Edizione.stato == "attiva").one_or_none()
        if not edizione_attiva:
            raise HTTPException(status_code=409, detail="Nessuna edizione attiva.")
        periodo = PeriodoEvento(edizione_id=edizione_attiva.id, tipo_evento=tipo_evento)
        db.add(periodo)
        db.flush()

    valori_precedenti = {
        "data_inizio": periodo.data_inizio.isoformat() if periodo.data_inizio else None,
        "data_fine": periodo.data_fine.isoformat() if periodo.data_fine else None,
    }
    periodo.data_inizio = data_inizio
    periodo.data_fine = data_fine

    db.add(
        LogEvento(
            oggetto_tipo="periodo_evento",
            oggetto_id=periodo.id,
            azione="periodo_modificato",
            operatore=username,
            dettagli={
                "tipo_evento": tipo_evento,
                "prima": valori_precedenti,
                "dopo": {
                    "data_inizio": data_inizio.isoformat() if data_inizio else None,
                    "data_fine": data_fine.isoformat() if data_fine else None,
                },
            },
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=periodi&ok=1", status_code=303)


@app.post("/configurazione/tariffe/nuova")
def configurazione_crea_tariffa(
    request: Request,
    tipo_evento: str = Form(...),
    fascia: str = Form(""),
    prezzo_notte: str = Form(""),
    prezzo_colazione: str = Form(""),
    prezzo_pranzo: str = Form(""),
    prezzo_cena: str = Form(""),
    tetto_spesa_fascia: str = Form(""),
    sconto_giovani_percentuale: str = Form(""),
    attivo: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    edizione_attiva = _edizione_attiva_con_blocco(db)

    tariffa = Tariffa(
        edizione_id=edizione_attiva.id,
        tipo_evento=tipo_evento,
        fascia=fascia or None,
        prezzo_notte=_parse_float_opt(prezzo_notte),
        prezzo_colazione=_parse_float_opt(prezzo_colazione),
        prezzo_pranzo=_parse_float_opt(prezzo_pranzo),
        prezzo_cena=_parse_float_opt(prezzo_cena),
        tetto_spesa_fascia=_parse_float_opt(tetto_spesa_fascia),
        sconto_giovani_percentuale=_parse_float_opt(sconto_giovani_percentuale),
        attivo=attivo is not None,
    )
    db.add(tariffa)
    db.flush()

    db.add(
        LogEvento(
            oggetto_tipo="tariffa",
            oggetto_id=tariffa.id,
            azione="tariffa_creata",
            operatore=username,
            dettagli={
                "tipo_evento": tariffa.tipo_evento,
                "fascia": tariffa.fascia,
                "prezzo_notte": tariffa.prezzo_notte,
                "prezzo_colazione": tariffa.prezzo_colazione,
                "prezzo_pranzo": tariffa.prezzo_pranzo,
                "prezzo_cena": tariffa.prezzo_cena,
                "tetto_spesa_fascia": tariffa.tetto_spesa_fascia,
                "sconto_giovani_percentuale": tariffa.sconto_giovani_percentuale,
                "attivo": tariffa.attivo,
            },
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=tariffe&ok=1", status_code=303)


@app.post("/configurazione/tariffe/{tariffa_id}")
def configurazione_aggiorna_tariffa(
    tariffa_id: int,
    request: Request,
    prezzo_notte: str = Form(""),
    prezzo_colazione: str = Form(""),
    prezzo_pranzo: str = Form(""),
    prezzo_cena: str = Form(""),
    tetto_spesa_fascia: str = Form(""),
    sconto_giovani_percentuale: str = Form(""),
    attivo: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    _edizione_attiva_con_blocco(db)
    tariffa = db.query(Tariffa).filter(
        Tariffa.id == tariffa_id, Tariffa.edizione.has(Edizione.stato == "attiva")
    ).first()
    if not tariffa:
        raise HTTPException(status_code=404, detail="Tariffa non trovata.")

    def _snapshot(t: Tariffa) -> dict:
        return {
            "prezzo_notte": float(t.prezzo_notte) if t.prezzo_notte is not None else None,
            "prezzo_colazione": float(t.prezzo_colazione) if t.prezzo_colazione is not None else None,
            "prezzo_pranzo": float(t.prezzo_pranzo) if t.prezzo_pranzo is not None else None,
            "prezzo_cena": float(t.prezzo_cena) if t.prezzo_cena is not None else None,
            "tetto_spesa_fascia": float(t.tetto_spesa_fascia) if t.tetto_spesa_fascia is not None else None,
            "sconto_giovani_percentuale": float(t.sconto_giovani_percentuale) if t.sconto_giovani_percentuale is not None else None,
            "attivo": t.attivo,
        }

    valori_precedenti = _snapshot(tariffa)

    tariffa.prezzo_notte = _parse_float_opt(prezzo_notte)
    tariffa.prezzo_colazione = _parse_float_opt(prezzo_colazione)
    tariffa.prezzo_pranzo = _parse_float_opt(prezzo_pranzo)
    tariffa.prezzo_cena = _parse_float_opt(prezzo_cena)
    tariffa.tetto_spesa_fascia = _parse_float_opt(tetto_spesa_fascia)
    tariffa.sconto_giovani_percentuale = _parse_float_opt(sconto_giovani_percentuale)
    tariffa.attivo = attivo is not None

    db.add(
        LogEvento(
            oggetto_tipo="tariffa",
            oggetto_id=tariffa.id,
            azione="tariffa_modificata",
            operatore=username,
            dettagli={"prima": valori_precedenti, "dopo": _snapshot(tariffa)},
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=tariffe&ok=1", status_code=303)


@app.post("/configurazione/tariffe/{tariffa_id}/elimina")
def configurazione_elimina_tariffa(tariffa_id: int, request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    _edizione_attiva_con_blocco(db)
    tariffa = db.query(Tariffa).filter(
        Tariffa.id == tariffa_id, Tariffa.edizione.has(Edizione.stato == "attiva")
    ).first()
    if not tariffa:
        raise HTTPException(status_code=404, detail="Tariffa non trovata.")

    db.add(
        LogEvento(
            oggetto_tipo="tariffa",
            oggetto_id=tariffa.id,
            azione="tariffa_eliminata",
            operatore=username,
            dettagli={"tipo_evento": tariffa.tipo_evento, "fascia": tariffa.fascia},
        )
    )
    db.delete(tariffa)
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=tariffe&ok=1", status_code=303)


@app.post("/configurazione/operatori/nuovo")
def configurazione_crea_operatore(
    request: Request,
    nuovo_username: str = Form(...),
    nuovo_password: str = Form(...),
    nuovo_nome: str = Form(""),
    nuovo_is_admin: str | None = Form(None),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    nuovo_username = nuovo_username.strip()
    if not nuovo_username or not nuovo_password:
        return RedirectResponse(
            url="/configurazione?sezione=operatori&errore=Username e password sono obbligatori.",
            status_code=303,
        )

    esistente = db.query(Operatore).filter(Operatore.username == nuovo_username).first()
    if esistente:
        return RedirectResponse(
            url=f"/configurazione?sezione=operatori&errore=Esiste già un operatore con username '{nuovo_username}'.",
            status_code=303,
        )

    operatore = Operatore(
        username=nuovo_username,
        password_hash=hash_password(nuovo_password),
        nome=nuovo_nome or None,
        attivo=True,
        is_admin=nuovo_is_admin is not None,
    )
    db.add(operatore)
    db.flush()

    db.add(
        LogEvento(
            oggetto_tipo="operatore",
            oggetto_id=operatore.id,
            azione="operatore_creato",
            operatore=username,
            dettagli={"username": operatore.username, "is_admin": operatore.is_admin},
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=operatori&ok=1", status_code=303)


@app.post("/configurazione/operatori/{operatore_id}/toggle-admin")
def configurazione_toggle_admin_operatore(operatore_id: int, request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    operatore = db.query(Operatore).filter(Operatore.id == operatore_id).first()
    if not operatore:
        raise HTTPException(status_code=404, detail="Operatore non trovato.")

    if operatore.username == username and operatore.is_admin:
        return RedirectResponse(
            url="/configurazione?sezione=operatori&errore=Non puoi togliere a te stesso il ruolo di amministratore.",
            status_code=303,
        )

    operatore.is_admin = not operatore.is_admin
    db.add(
        LogEvento(
            oggetto_tipo="operatore",
            oggetto_id=operatore.id,
            azione="operatore_ruolo_modificato",
            operatore=username,
            dettagli={"username": operatore.username, "is_admin": operatore.is_admin},
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=operatori&ok=1", status_code=303)


@app.post("/configurazione/operatori/{operatore_id}/toggle-attivo")
def configurazione_toggle_attivo_operatore(operatore_id: int, request: Request, db: Session = Depends(get_db)):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    operatore = db.query(Operatore).filter(Operatore.id == operatore_id).first()
    if not operatore:
        raise HTTPException(status_code=404, detail="Operatore non trovato.")

    if operatore.username == username and operatore.attivo:
        return RedirectResponse(
            url="/configurazione?sezione=operatori&errore=Non puoi disattivare te stesso.",
            status_code=303,
        )

    operatore.attivo = not operatore.attivo
    db.add(
        LogEvento(
            oggetto_tipo="operatore",
            oggetto_id=operatore.id,
            azione="operatore_stato_modificato",
            operatore=username,
            dettagli={"username": operatore.username, "attivo": operatore.attivo},
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=operatori&ok=1", status_code=303)


@app.post("/configurazione/operatori/{operatore_id}/reset-password")
def configurazione_reset_password_operatore(
    operatore_id: int,
    request: Request,
    nuova_password: str = Form(...),
    db: Session = Depends(get_db),
):
    username, redirect = _richiedi_operatore_admin(request)
    if redirect:
        return redirect

    operatore = db.query(Operatore).filter(Operatore.id == operatore_id).first()
    if not operatore:
        raise HTTPException(status_code=404, detail="Operatore non trovato.")

    if not nuova_password:
        return RedirectResponse(
            url="/configurazione?sezione=operatori&errore=La nuova password non può essere vuota.",
            status_code=303,
        )

    operatore.password_hash = hash_password(nuova_password)
    db.add(
        LogEvento(
            oggetto_tipo="operatore",
            oggetto_id=operatore.id,
            azione="operatore_password_reimpostata",
            operatore=username,
            dettagli={"username": operatore.username},
        )
    )
    db.commit()

    return RedirectResponse(url="/configurazione?sezione=operatori&ok=1", status_code=303)