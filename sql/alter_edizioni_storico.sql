-- Migrazione preparatoria: non eseguire su dati reali senza verifica e
-- autorizzazione esplicita. Prima di eseguirla impostare, nella stessa
-- connessione, l'anno verificato: SET cun.anno_iniziale = '2026';
-- Le tabelle vengono bloccate fino al completamento della transazione.

BEGIN;

LOCK TABLE famiglie, partecipanti, pagamenti, tariffe, periodi_evento,
    ricevute_pagamento, ricevuta_partecipanti IN ACCESS EXCLUSIVE MODE;

DO $$
DECLARE
    anno_testo TEXT := current_setting('cun.anno_iniziale', true);
BEGIN
    IF anno_testo IS NULL OR anno_testo !~ '^[0-9]{1,4}$' THEN
        RAISE EXCEPTION 'Impostare esplicitamente cun.anno_iniziale tra 1 e 9999 nella stessa connessione';
    END IF;
    IF anno_testo::INTEGER NOT BETWEEN 1 AND 9999 THEN
        RAISE EXCEPTION 'Impostare esplicitamente cun.anno_iniziale tra 1 e 9999 nella stessa connessione';
    END IF;

    IF EXISTS (
        SELECT 1 FROM partecipanti p
        LEFT JOIN famiglie f ON f.id = p.famiglia_id
        WHERE f.id IS NULL
    ) OR EXISTS (
        SELECT 1 FROM pagamenti p
        LEFT JOIN partecipanti a ON a.id = p.partecipante_id
        WHERE a.id IS NULL
    ) OR EXISTS (
        SELECT 1 FROM ricevute_pagamento r
        LEFT JOIN famiglie f ON f.id = r.famiglia_id
        WHERE f.id IS NULL
    ) OR EXISTS (
        SELECT 1 FROM ricevuta_partecipanti rp
        LEFT JOIN ricevute_pagamento r ON r.id = rp.ricevuta_id
        LEFT JOIN partecipanti p ON p.id = rp.partecipante_id
        WHERE r.id IS NULL OR p.id IS NULL OR r.famiglia_id <> p.famiglia_id
    ) THEN
        RAISE EXCEPTION 'Rilevati collegamenti mancanti o incoerenti: interrompere e verificare prima della migrazione';
    END IF;
END
$$;

CREATE TABLE edizioni (
    id SERIAL PRIMARY KEY,
    anno INTEGER NOT NULL CONSTRAINT ck_edizioni_anno CHECK (anno BETWEEN 1 AND 9999),
    stato TEXT NOT NULL DEFAULT 'bozza'
        CONSTRAINT ck_edizioni_stato CHECK (stato IN ('bozza', 'attiva', 'chiusa'))
);

CREATE UNIQUE INDEX uq_edizioni_attiva ON edizioni(stato) WHERE stato = 'attiva';

CREATE TABLE operazioni_edizione (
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

CREATE INDEX ix_operazioni_edizione_edizione_stato
    ON operazioni_edizione(edizione_id, stato);

INSERT INTO edizioni (anno, stato)
VALUES (current_setting('cun.anno_iniziale')::INTEGER, 'attiva');

ALTER TABLE famiglie ADD COLUMN edizione_id INTEGER REFERENCES edizioni(id);
ALTER TABLE tariffe ADD COLUMN edizione_id INTEGER REFERENCES edizioni(id);
ALTER TABLE periodi_evento ADD COLUMN edizione_id INTEGER REFERENCES edizioni(id);

UPDATE famiglie SET edizione_id = (SELECT id FROM edizioni WHERE stato = 'attiva');
UPDATE tariffe SET edizione_id = (SELECT id FROM edizioni WHERE stato = 'attiva');
UPDATE periodi_evento SET edizione_id = (SELECT id FROM edizioni WHERE stato = 'attiva');

ALTER TABLE famiglie ALTER COLUMN edizione_id SET NOT NULL;
ALTER TABLE tariffe ALTER COLUMN edizione_id SET NOT NULL;
ALTER TABLE periodi_evento ALTER COLUMN edizione_id SET NOT NULL;

ALTER TABLE periodi_evento DROP CONSTRAINT periodi_evento_tipo_evento_key;
ALTER TABLE periodi_evento ADD CONSTRAINT uq_periodi_evento_edizione_tipo UNIQUE (edizione_id, tipo_evento);

CREATE INDEX ix_famiglie_edizione_id ON famiglie(edizione_id);
CREATE INDEX ix_tariffe_edizione_id ON tariffe(edizione_id);
CREATE INDEX ix_periodi_evento_edizione_id ON periodi_evento(edizione_id);

COMMIT;
