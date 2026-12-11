-- Schema completo dell'app CUN Fest Iscrizioni.
-- Fonte di verità per una installazione nuova (nuovo progetto Supabase,
-- nuovo ambiente di test, ecc.). Idempotente: puo' essere rieseguito senza
-- errori grazie a IF NOT EXISTS.
--
-- Riflette 1:1 i modelli SQLAlchemy in app/models.py.
-- Da eseguire nel SQL Editor di Supabase (o via psql) PRIMA di avviare l'app
-- su un database vuoto.

CREATE TABLE IF NOT EXISTS edizioni (
    id SERIAL PRIMARY KEY,
    anno INTEGER NOT NULL CONSTRAINT ck_edizioni_anno CHECK (anno BETWEEN 1 AND 9999),
    stato TEXT NOT NULL DEFAULT 'bozza'
        CONSTRAINT ck_edizioni_stato CHECK (stato IN ('bozza', 'attiva', 'chiusa'))
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_edizioni_attiva ON edizioni(stato) WHERE stato = 'attiva';

CREATE TABLE IF NOT EXISTS operazioni_edizione (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL REFERENCES edizioni(id),
    tipo TEXT NOT NULL,
    stato TEXT NOT NULL DEFAULT 'in_corso'
        CONSTRAINT ck_operazioni_edizione_stato CHECK (stato IN ('in_corso', 'incerta', 'conclusa')),
    riferimento_tecnico TEXT NOT NULL UNIQUE,
    oggetto_tipo TEXT,
    oggetto_id INTEGER,
    creata_il TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    risolta_il TIMESTAMPTZ,
    risolta_da TEXT,
    esito_accertato TEXT CONSTRAINT ck_operazioni_edizione_esito
        CHECK (esito_accertato IS NULL OR esito_accertato IN ('avvenuto', 'non_avvenuto'))
);

CREATE INDEX IF NOT EXISTS ix_operazioni_edizione_edizione_stato
    ON operazioni_edizione(edizione_id, stato);

CREATE TABLE IF NOT EXISTS famiglie (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL REFERENCES edizioni(id),
    referente_nome TEXT NOT NULL,
    referente_cognome TEXT NOT NULL,
    email TEXT NOT NULL,
    telefono TEXT,
    zona_provenienza TEXT,
    token_ricevute TEXT UNIQUE, -- accesso alla pagina pubblica di upload ricevute
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_famiglie_token_ricevute ON famiglie(token_ricevute);
CREATE INDEX IF NOT EXISTS ix_famiglie_edizione_id ON famiglie(edizione_id);

CREATE TABLE IF NOT EXISTS partecipanti (
    id SERIAL PRIMARY KEY,
    famiglia_id INTEGER REFERENCES famiglie(id) ON DELETE CASCADE,
    nome TEXT NOT NULL,
    cognome TEXT NOT NULL,
    data_nascita DATE,
    luogo_nascita TEXT,
    zona_provenienza TEXT,
    data_arrivo DATE,
    data_partenza DATE,
    pasto_arrivo TEXT,
    pasto_partenza TEXT,
    flag_solo_pranzo_cun BOOLEAN DEFAULT FALSE,
    flag_bosco_domenica BOOLEAN DEFAULT FALSE,
    flag_cena_ristorante_domenica BOOLEAN,
    flag_precun BOOLEAN DEFAULT FALSE,
    flag_campo_famiglie BOOLEAN DEFAULT FALSE,
    flag_cun_fest BOOLEAN DEFAULT FALSE,
    note TEXT,
    fascia_prezzo TEXT DEFAULT 'Altro', -- 'Nord' | 'Altro'
    stato_iscrizione TEXT NOT NULL DEFAULT 'Da_calcolare'
        CONSTRAINT ck_partecipanti_stato_iscrizione
        CHECK (stato_iscrizione IN ('Attiva', 'Annullata', 'Da_calcolare')),
    token_annullamento TEXT UNIQUE,
    notti_calcolate INTEGER,
    prezzo_lordo NUMERIC,
    sconto_eta NUMERIC,
    prezzo_netto NUMERIC,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_partecipanti_famiglia_id ON partecipanti(famiglia_id);
CREATE INDEX IF NOT EXISTS ix_partecipanti_token_annullamento ON partecipanti(token_annullamento);

CREATE TABLE IF NOT EXISTS pagamenti (
    id SERIAL PRIMARY KEY,
    partecipante_id INTEGER REFERENCES partecipanti(id) ON DELETE CASCADE,
    importo_dovuto NUMERIC,
    importo_pagato NUMERIC DEFAULT 0,
    stato TEXT DEFAULT 'Non_pagato', -- 'Non_pagato', 'Parzialmente_pagato', 'Pagato', 'Rimborsato'
    data_pagamento DATE,
    metodo TEXT,                    -- es. 'bonifico', 'carta', 'altro'
    causale TEXT,
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pagamenti_partecipante_id ON pagamenti(partecipante_id);

CREATE TABLE IF NOT EXISTS tariffe (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL REFERENCES edizioni(id),
    tipo_evento TEXT NOT NULL,      -- 'precun' | 'campo_famiglie' | 'cun_fest' | 'pranzo_cun'
    fascia TEXT,                    -- NULL = tariffa base dell'evento; 'Nord' | 'Altro' = override per fascia
    prezzo_notte NUMERIC,
    prezzo_colazione NUMERIC,
    prezzo_pranzo NUMERIC,
    prezzo_cena NUMERIC,
    tetto_spesa_fascia NUMERIC,
    sconto_giovani_percentuale NUMERIC,
    valido_dal DATE,
    valido_al DATE,
    attivo BOOLEAN DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_tariffe_edizione_id ON tariffe(edizione_id);

CREATE TABLE IF NOT EXISTS periodi_evento (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL REFERENCES edizioni(id),
    tipo_evento TEXT NOT NULL, -- 'precun' | 'campo_famiglie' | 'cun_fest' | 'pranzo_cun'
    data_inizio DATE,
    data_fine DATE,
    CONSTRAINT uq_periodi_evento_edizione_tipo UNIQUE (edizione_id, tipo_evento)
);

CREATE INDEX IF NOT EXISTS ix_periodi_evento_edizione_id ON periodi_evento(edizione_id);

CREATE TABLE IF NOT EXISTS operatori (
    id SERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nome TEXT,
    attivo BOOLEAN DEFAULT TRUE,
    is_admin BOOLEAN DEFAULT FALSE, -- accesso alla sezione /configurazione (date, tariffe, operatori)
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS impostazioni_app (
    chiave TEXT PRIMARY KEY,
    valore TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS log_eventi (
    id SERIAL PRIMARY KEY,
    oggetto_tipo TEXT,
    oggetto_id INTEGER,
    azione TEXT,
    operatore TEXT,
    dettagli JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_log_eventi_oggetto ON log_eventi(oggetto_tipo, oggetto_id);

CREATE TABLE IF NOT EXISTS ricevute_pagamento (
    id SERIAL PRIMARY KEY,
    famiglia_id INTEGER REFERENCES famiglie(id) ON DELETE CASCADE NOT NULL,
    nome_file_originale TEXT NOT NULL,
    storage_path TEXT NOT NULL UNIQUE, -- percorso su Supabase Storage
    content_type TEXT,
    dimensione_bytes INTEGER,
    note TEXT,
    drive_file_id TEXT,
    drive_copia_stato TEXT NOT NULL DEFAULT 'non_configurata',
    drive_errore TEXT,
    verificata BOOLEAN DEFAULT FALSE,  -- controllo manuale dell'operatore (mai automatico)
    verificata_da TEXT,
    verificata_il TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_ricevute_pagamento_famiglia_id ON ricevute_pagamento(famiglia_id);

CREATE TABLE IF NOT EXISTS ricevuta_partecipanti (
    ricevuta_id INTEGER REFERENCES ricevute_pagamento(id) ON DELETE CASCADE,
    partecipante_id INTEGER REFERENCES partecipanti(id) ON DELETE CASCADE,
    PRIMARY KEY (ricevuta_id, partecipante_id)
);

CREATE INDEX IF NOT EXISTS ix_ricevuta_partecipanti_partecipante_id ON ricevuta_partecipanti(partecipante_id);

CREATE TABLE IF NOT EXISTS cancellazioni_edizione (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL UNIQUE REFERENCES edizioni(id),
    stato TEXT NOT NULL DEFAULT 'pronta'
        CONSTRAINT ck_cancellazioni_edizione_stato CHECK (stato IN ('pronta', 'in_corso', 'bloccata')),
    configurazione_storage TEXT NOT NULL,
    impronta_inventario TEXT NOT NULL,
    esecuzione TEXT,
    messaggio TEXT
);

CREATE TABLE IF NOT EXISTS cancellazioni_file (
    id SERIAL PRIMARY KEY,
    cancellazione_id INTEGER NOT NULL REFERENCES cancellazioni_edizione(id),
    ricevuta_id INTEGER NOT NULL REFERENCES ricevute_pagamento(id),
    percorso TEXT NOT NULL,
    stato TEXT NOT NULL DEFAULT 'da_eliminare'
        CONSTRAINT ck_cancellazioni_file_stato CHECK (stato IN ('da_eliminare', 'in_corso', 'incerta', 'eliminato')),
    CONSTRAINT uq_cancellazioni_file_ricevuta UNIQUE (cancellazione_id, ricevuta_id)
);
