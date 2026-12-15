from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

STATO_ATTIVA = "Attiva"
STATO_ANNULLATA = "Annullata"
STATO_DA_CALCOLARE = "Da_calcolare"
# Valore salvato -> etichetta mostrata all'utente.
STATI_ISCRIZIONE = {
    STATO_ATTIVA: "Attiva",
    STATO_ANNULLATA: "Annullata",
    STATO_DA_CALCOLARE: "Da calcolare",
}


class Edizione(Base):
    __tablename__ = "edizioni"

    id = Column(Integer, primary_key=True)
    anno = Column(Integer, nullable=False)
    stato = Column(String, nullable=False, default="bozza", server_default="bozza")

    __table_args__ = (
        CheckConstraint("anno BETWEEN 1 AND 9999", name="ck_edizioni_anno"),
        CheckConstraint("stato IN ('bozza', 'attiva', 'chiusa')", name="ck_edizioni_stato"),
        Index(
            "uq_edizioni_attiva",
            "stato",
            unique=True,
            postgresql_where=text("stato = 'attiva'"),
            sqlite_where=text("stato = 'attiva'"),
        ),
    )


class OperazioneEdizione(Base):
    __tablename__ = "operazioni_edizione"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False)
    tipo = Column(String, nullable=False)
    stato = Column(String, nullable=False, default="in_corso", server_default="in_corso")
    riferimento_tecnico = Column(String, nullable=False, unique=True)
    oggetto_tipo = Column(String)
    oggetto_id = Column(Integer)
    creata_il = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    risolta_il = Column(DateTime(timezone=True))
    risolta_da = Column(String)
    esito_accertato = Column(String)

    edizione = relationship("Edizione")

    __table_args__ = (
        CheckConstraint(
            "stato IN ('in_corso', 'incerta', 'conclusa')",
            name="ck_operazioni_edizione_stato",
        ),
        CheckConstraint(
            "esito_accertato IS NULL OR esito_accertato IN ('avvenuto', 'non_avvenuto')",
            name="ck_operazioni_edizione_esito",
        ),
        Index("ix_operazioni_edizione_edizione_stato", "edizione_id", "stato"),
    )


class Famiglia(Base):
    __tablename__ = "famiglie"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False, index=True)
    referente_nome = Column(String, nullable=False)
    referente_cognome = Column(String, nullable=False)
    email = Column(String, nullable=False)
    telefono = Column(String)
    zona_provenienza = Column(String)
    token_ricevute = Column(String, unique=True, index=True)  # accesso alla pagina pubblica di upload ricevute
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    edizione = relationship("Edizione")
    partecipanti = relationship(
        "Partecipante", back_populates="famiglia", cascade="all, delete-orphan"
    )


class Partecipante(Base):
    __tablename__ = "partecipanti"

    id = Column(Integer, primary_key=True)
    famiglia_id = Column(Integer, ForeignKey("famiglie.id", ondelete="CASCADE"))
    nome = Column(String, nullable=False)
    cognome = Column(String, nullable=False)
    genere = Column(String)
    preferenza_stanza = Column(Text)
    data_nascita = Column(Date)
    luogo_nascita = Column(String)
    zona_provenienza = Column(String)
    data_arrivo = Column(Date)
    data_partenza = Column(Date)
    pasto_arrivo = Column(String)
    pasto_partenza = Column(String)
    flag_solo_pranzo_cun = Column(Boolean, default=False)
    flag_precun = Column(Boolean, default=False)
    flag_campo_famiglie = Column(Boolean, default=False)
    flag_cun_fest = Column(Boolean, default=False)
    flag_bosco_domenica = Column(Boolean, default=False)
    flag_cena_ristorante_domenica = Column(Boolean)  # solo se flag_bosco_domenica; None = non applicabile
    note = Column(Text)
    fascia_prezzo = Column(String, default="Altro")  # 'Nord' | 'Altro'
    stato_iscrizione = Column(String, nullable=False, default=STATO_DA_CALCOLARE)
    token_annullamento = Column(String, unique=True, index=True)
    notti_calcolate = Column(Integer)
    prezzo_lordo = Column(Numeric)
    sconto_eta = Column(Numeric)
    prezzo_netto = Column(Numeric)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    famiglia = relationship("Famiglia", back_populates="partecipanti")

    __table_args__ = (
        CheckConstraint(
            "stato_iscrizione IN (" + ", ".join(f"'{s}'" for s in STATI_ISCRIZIONE) + ")",
            name="ck_partecipanti_stato_iscrizione",
        ),
        CheckConstraint(
            "genere IS NULL OR genere IN ('M', 'F', 'non_indicato')",
            name="ck_partecipanti_genere",
        ),
    )


class PreferenzaStanzaNucleo(Base):
    __tablename__ = "preferenze_stanza_nucleo"

    id = Column(Integer, primary_key=True)
    famiglia_id = Column(Integer, ForeignKey("famiglie.id", ondelete="CASCADE"), nullable=False, index=True)
    testo = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    famiglia = relationship("Famiglia")


class EdificioStanze(Base):
    __tablename__ = "edifici_stanze"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False, index=True)
    nome = Column(String, nullable=False)
    indisponibile = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    zona_giovani = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    richiede_verifica = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    edizione = relationship("Edizione")
    piani = relationship("PianoStanze", back_populates="edificio")

    __table_args__ = (
        UniqueConstraint("edizione_id", "nome", name="uq_edifici_stanze_edizione_nome"),
        CheckConstraint("length(trim(nome)) > 0", name="ck_edifici_stanze_nome"),
    )


class PianoStanze(Base):
    __tablename__ = "piani_stanze"

    id = Column(Integer, primary_key=True)
    edificio_id = Column(Integer, ForeignKey("edifici_stanze.id"), nullable=False, index=True)
    nome = Column(String, nullable=False)
    indisponibile = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    zona_giovani = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    edificio = relationship("EdificioStanze", back_populates="piani")
    stanze = relationship("Stanza", back_populates="piano")

    __table_args__ = (
        UniqueConstraint("edificio_id", "nome", name="uq_piani_stanze_edificio_nome"),
        CheckConstraint("length(trim(nome)) > 0", name="ck_piani_stanze_nome"),
    )


class Stanza(Base):
    __tablename__ = "stanze"

    id = Column(Integer, primary_key=True)
    piano_id = Column(Integer, ForeignKey("piani_stanze.id"), nullable=False, index=True)
    nome = Column(String, nullable=False)
    capienza = Column(Integer, nullable=False)
    indisponibile = Column(Boolean, nullable=False, default=False, server_default=text("false"))
    zona_giovani = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    piano = relationship("PianoStanze", back_populates="stanze")

    __table_args__ = (
        UniqueConstraint("piano_id", "nome", name="uq_stanze_piano_nome"),
        CheckConstraint("length(trim(nome)) > 0", name="ck_stanze_nome"),
        CheckConstraint("capienza > 0", name="ck_stanze_capienza"),
    )


class IndisponibilitaStanze(Base):
    __tablename__ = "indisponibilita_stanze"

    id = Column(Integer, primary_key=True)
    edificio_id = Column(Integer, ForeignKey("edifici_stanze.id"), index=True)
    piano_id = Column(Integer, ForeignKey("piani_stanze.id"), index=True)
    stanza_id = Column(Integer, ForeignKey("stanze.id"), index=True)
    notte = Column(Date, nullable=False)

    edificio = relationship("EdificioStanze")
    piano = relationship("PianoStanze")
    stanza = relationship("Stanza")

    __table_args__ = (
        CheckConstraint(
            "(CASE WHEN edificio_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN piano_id IS NULL THEN 0 ELSE 1 END + "
            "CASE WHEN stanza_id IS NULL THEN 0 ELSE 1 END) = 1",
            name="ck_indisponibilita_stanze_destinazione",
        ),
        UniqueConstraint("edificio_id", "notte", name="uq_indisponibilita_edificio_notte"),
        UniqueConstraint("piano_id", "notte", name="uq_indisponibilita_piano_notte"),
        UniqueConstraint("stanza_id", "notte", name="uq_indisponibilita_stanza_notte"),
    )


class AssegnazioneStanza(Base):
    __tablename__ = "assegnazioni_stanza"

    id = Column(Integer, primary_key=True)
    partecipante_id = Column(Integer, ForeignKey("partecipanti.id", ondelete="CASCADE"), nullable=False, index=True)
    stanza_id = Column(Integer, ForeignKey("stanze.id"), nullable=False, index=True)
    notte = Column(Date, nullable=False)

    partecipante = relationship("Partecipante")
    stanza = relationship("Stanza")

    __table_args__ = (
        UniqueConstraint("partecipante_id", "notte", name="uq_assegnazioni_partecipante_notte"),
        Index("ix_assegnazioni_stanza_notte", "stanza_id", "notte"),
    )


class SistemazionePartecipante(Base):
    __tablename__ = "sistemazioni_partecipante"

    partecipante_id = Column(Integer, ForeignKey("partecipanti.id", ondelete="CASCADE"), primary_key=True)
    dorme_altrove = Column(Boolean, nullable=False, default=False, server_default=text("false"))

    partecipante = relationship("Partecipante")


class Pagamento(Base):
    __tablename__ = "pagamenti"

    id = Column(Integer, primary_key=True)
    partecipante_id = Column(Integer, ForeignKey("partecipanti.id", ondelete="CASCADE"))
    importo_dovuto = Column(Numeric)
    importo_pagato = Column(Numeric, default=0)
    stato = Column(String, default="Non_pagato")
    data_pagamento = Column(Date)
    metodo = Column(String)
    causale = Column(String)
    note = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    partecipante = relationship("Partecipante", backref="pagamenti")


class Tariffa(Base):
    __tablename__ = "tariffe"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False, index=True)
    tipo_evento = Column(String, nullable=False)  # 'precun' | 'campo_famiglie' | 'cun_fest' | 'pranzo_cun'
    fascia = Column(String)  # 'Nord' | 'Altro' | NULL = tariffa base dell'evento (tutte le fasce)
    prezzo_notte = Column(Numeric)
    prezzo_colazione = Column(Numeric)
    prezzo_pranzo = Column(Numeric)
    prezzo_cena = Column(Numeric)
    tetto_spesa_fascia = Column(Numeric)
    sconto_giovani_percentuale = Column(Numeric)
    valido_dal = Column(Date)
    valido_al = Column(Date)
    attivo = Column(Boolean, default=True)

    edizione = relationship("Edizione")


class PeriodoEvento(Base):
    """Finestra di date di ciascun evento/componente (PreCunFest, Campo Famiglie,
    CunFest, pranzo CUN), indipendente dalle tariffe. Il periodo valido per un
    partecipante è l'unione dei periodi degli eventi a cui partecipa."""

    __tablename__ = "periodi_evento"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False, index=True)
    tipo_evento = Column(String, nullable=False)  # 'precun' | 'campo_famiglie' | 'cun_fest' | 'pranzo_cun'
    data_inizio = Column(Date)
    data_fine = Column(Date)

    edizione = relationship("Edizione")

    __table_args__ = (
        UniqueConstraint("edizione_id", "tipo_evento", name="uq_periodi_evento_edizione_tipo"),
    )


class Operatore(Base):
    __tablename__ = "operatori"

    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False, unique=True)
    password_hash = Column(String, nullable=False)
    nome = Column(String)
    attivo = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)  # accesso alla sezione /configurazione
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ImpostazioneApp(Base):
    __tablename__ = "impostazioni_app"

    chiave = Column(String, primary_key=True)
    valore = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class LogEvento(Base):
    __tablename__ = "log_eventi"

    id = Column(Integer, primary_key=True)
    oggetto_tipo = Column(String)
    oggetto_id = Column(Integer)
    azione = Column(String)
    operatore = Column(String)
    dettagli = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RicevutaPagamento(Base):
    """Una ricevuta (es. bonifico) caricata dalla famiglia. Può coprire uno o
    più partecipanti dello stesso nucleo (vedi RicevutaPartecipante): un unico
    bonifico può pagare l'intero nucleo, oppure la famiglia può caricare più
    ricevute separate per pagare partecipanti diversi in momenti diversi."""

    __tablename__ = "ricevute_pagamento"

    id = Column(Integer, primary_key=True)
    famiglia_id = Column(Integer, ForeignKey("famiglie.id", ondelete="CASCADE"), nullable=False)
    nome_file_originale = Column(String, nullable=False)
    storage_path = Column(String, nullable=False, unique=True)  # percorso su Supabase Storage
    content_type = Column(String)
    dimensione_bytes = Column(Integer)
    note = Column(Text)  # testo libero facoltativo inserito da chi carica (es. riferimento bonifico)
    drive_file_id = Column(String)
    drive_copia_stato = Column(String, nullable=False, default="non_configurata")
    drive_errore = Column(Text)
    verificata = Column(Boolean, default=False)  # controllo manuale dell'operatore (mai automatico)
    verificata_da = Column(String)  # username dell'operatore che ha verificato
    verificata_il = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    famiglia = relationship("Famiglia", backref="ricevute")
    partecipanti_coperti = relationship(
        "RicevutaPartecipante",
        back_populates="ricevuta",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class RicevutaPartecipante(Base):
    """Associazione N:N tra una ricevuta e i partecipanti che copre."""

    __tablename__ = "ricevuta_partecipanti"

    ricevuta_id = Column(
        Integer, ForeignKey("ricevute_pagamento.id", ondelete="CASCADE"), primary_key=True
    )
    partecipante_id = Column(
        Integer, ForeignKey("partecipanti.id", ondelete="CASCADE"), primary_key=True
    )

    ricevuta = relationship("RicevutaPagamento", back_populates="partecipanti_coperti")
    partecipante = relationship("Partecipante", backref="ricevute_associate")


class CancellazioneEdizione(Base):
    __tablename__ = "cancellazioni_edizione"

    id = Column(Integer, primary_key=True)
    edizione_id = Column(Integer, ForeignKey("edizioni.id"), nullable=False, unique=True)
    stato = Column(String, nullable=False, default="pronta", server_default="pronta")
    configurazione_storage = Column(String, nullable=False)
    impronta_inventario = Column(String, nullable=False)
    esecuzione = Column(String)
    messaggio = Column(String)

    __table_args__ = (
        CheckConstraint(
            "stato IN ('pronta', 'in_corso', 'bloccata')",
            name="ck_cancellazioni_edizione_stato",
        ),
    )


class CancellazioneFile(Base):
    __tablename__ = "cancellazioni_file"

    id = Column(Integer, primary_key=True)
    cancellazione_id = Column(Integer, ForeignKey("cancellazioni_edizione.id"), nullable=False)
    ricevuta_id = Column(Integer, ForeignKey("ricevute_pagamento.id"), nullable=False)
    percorso = Column(String, nullable=False)
    stato = Column(String, nullable=False, default="da_eliminare", server_default="da_eliminare")

    __table_args__ = (
        UniqueConstraint("cancellazione_id", "ricevuta_id", name="uq_cancellazioni_file_ricevuta"),
        CheckConstraint(
            "stato IN ('da_eliminare', 'in_corso', 'incerta', 'eliminato')",
            name="ck_cancellazioni_file_stato",
        ),
    )

