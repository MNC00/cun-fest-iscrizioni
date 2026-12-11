-- Preparazione della cancellazione selettiva: non eseguire senza verifica e
-- autorizzazione esplicita. Non elimina dati o file esistenti.
BEGIN;

CREATE TABLE cancellazioni_edizione (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL UNIQUE REFERENCES edizioni(id),
    stato TEXT NOT NULL DEFAULT 'pronta'
        CONSTRAINT ck_cancellazioni_edizione_stato CHECK (stato IN ('pronta', 'in_corso', 'bloccata')),
    configurazione_storage TEXT NOT NULL,
    impronta_inventario TEXT NOT NULL,
    esecuzione TEXT,
    messaggio TEXT
);

CREATE TABLE cancellazioni_file (
    id SERIAL PRIMARY KEY,
    cancellazione_id INTEGER NOT NULL REFERENCES cancellazioni_edizione(id),
    ricevuta_id INTEGER NOT NULL REFERENCES ricevute_pagamento(id),
    percorso TEXT NOT NULL,
    stato TEXT NOT NULL DEFAULT 'da_eliminare'
        CONSTRAINT ck_cancellazioni_file_stato CHECK (stato IN ('da_eliminare', 'in_corso', 'incerta', 'eliminato')),
    CONSTRAINT uq_cancellazioni_file_ricevuta UNIQUE (cancellazione_id, ricevuta_id)
);

COMMIT;
