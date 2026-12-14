-- Preparazione per la gestione stanze. Non eseguire su dati reali senza
-- verifica dei prerequisiti e autorizzazione esplicita. Il corpo è stato
-- provato solo nello schema temporaneo con dati inventati; il file completo
-- non è ancora stato eseguito sul database dell'app.
-- Richiede lo schema con edizioni già applicato. La transazione fallisce
-- integralmente se colonne o tabelle esistono già: non rieseguire alla cieca.

BEGIN;

DO $blocco_migrazione$
DECLARE
    comando TEXT;
BEGIN
    PERFORM set_config('search_path', 'public,pg_catalog,pg_temp', true);
    FOR comando IN SELECT unnest(string_to_array($istruzioni$
ALTER TABLE partecipanti ADD COLUMN genere TEXT;
ALTER TABLE partecipanti ADD COLUMN preferenza_stanza TEXT;
ALTER TABLE partecipanti ADD CONSTRAINT ck_partecipanti_genere
    CHECK (genere IS NULL OR genere IN ('M', 'F', 'non_indicato'));

CREATE TABLE preferenze_stanza_nucleo (
    id SERIAL PRIMARY KEY,
    famiglia_id INTEGER NOT NULL REFERENCES famiglie(id) ON DELETE CASCADE,
    testo TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ix_preferenze_stanza_nucleo_famiglia_id ON preferenze_stanza_nucleo(famiglia_id);

CREATE TABLE edifici_stanze (
    id SERIAL PRIMARY KEY,
    edizione_id INTEGER NOT NULL REFERENCES edizioni(id),
    nome TEXT NOT NULL,
    indisponibile BOOLEAN NOT NULL DEFAULT FALSE,
    zona_giovani BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_edifici_stanze_edizione_nome UNIQUE (edizione_id, nome),
    CONSTRAINT ck_edifici_stanze_nome CHECK (length(trim(nome)) > 0)
);
CREATE INDEX ix_edifici_stanze_edizione_id ON edifici_stanze(edizione_id);

CREATE TABLE piani_stanze (
    id SERIAL PRIMARY KEY,
    edificio_id INTEGER NOT NULL REFERENCES edifici_stanze(id),
    nome TEXT NOT NULL,
    indisponibile BOOLEAN NOT NULL DEFAULT FALSE,
    zona_giovani BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_piani_stanze_edificio_nome UNIQUE (edificio_id, nome),
    CONSTRAINT ck_piani_stanze_nome CHECK (length(trim(nome)) > 0)
);
CREATE INDEX ix_piani_stanze_edificio_id ON piani_stanze(edificio_id);

CREATE TABLE stanze (
    id SERIAL PRIMARY KEY,
    piano_id INTEGER NOT NULL REFERENCES piani_stanze(id),
    nome TEXT NOT NULL,
    capienza INTEGER NOT NULL,
    indisponibile BOOLEAN NOT NULL DEFAULT FALSE,
    zona_giovani BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_stanze_piano_nome UNIQUE (piano_id, nome),
    CONSTRAINT ck_stanze_nome CHECK (length(trim(nome)) > 0),
    CONSTRAINT ck_stanze_capienza CHECK (capienza > 0)
);
CREATE INDEX ix_stanze_piano_id ON stanze(piano_id);

CREATE TABLE indisponibilita_stanze (
    id SERIAL PRIMARY KEY,
    edificio_id INTEGER REFERENCES edifici_stanze(id),
    piano_id INTEGER REFERENCES piani_stanze(id),
    stanza_id INTEGER REFERENCES stanze(id),
    notte DATE NOT NULL,
    CONSTRAINT ck_indisponibilita_stanze_destinazione CHECK (
        (CASE WHEN edificio_id IS NULL THEN 0 ELSE 1 END +
         CASE WHEN piano_id IS NULL THEN 0 ELSE 1 END +
         CASE WHEN stanza_id IS NULL THEN 0 ELSE 1 END) = 1
    ),
    CONSTRAINT uq_indisponibilita_edificio_notte UNIQUE (edificio_id, notte),
    CONSTRAINT uq_indisponibilita_piano_notte UNIQUE (piano_id, notte),
    CONSTRAINT uq_indisponibilita_stanza_notte UNIQUE (stanza_id, notte)
);
CREATE INDEX ix_indisponibilita_stanze_edificio_id ON indisponibilita_stanze(edificio_id);
CREATE INDEX ix_indisponibilita_stanze_piano_id ON indisponibilita_stanze(piano_id);
CREATE INDEX ix_indisponibilita_stanze_stanza_id ON indisponibilita_stanze(stanza_id);

CREATE TABLE assegnazioni_stanza (
    id SERIAL PRIMARY KEY,
    partecipante_id INTEGER NOT NULL REFERENCES partecipanti(id) ON DELETE CASCADE,
    stanza_id INTEGER NOT NULL REFERENCES stanze(id),
    notte DATE NOT NULL,
    CONSTRAINT uq_assegnazioni_partecipante_notte UNIQUE (partecipante_id, notte)
);
CREATE INDEX ix_assegnazioni_stanza_partecipante_id ON assegnazioni_stanza(partecipante_id);
CREATE INDEX ix_assegnazioni_stanza_stanza_id ON assegnazioni_stanza(stanza_id);
CREATE INDEX ix_assegnazioni_stanza_notte ON assegnazioni_stanza(stanza_id, notte);

CREATE TABLE sistemazioni_partecipante (
    partecipante_id INTEGER PRIMARY KEY REFERENCES partecipanti(id) ON DELETE CASCADE,
    dorme_altrove BOOLEAN NOT NULL DEFAULT FALSE
);
    $istruzioni$, ';'))
    LOOP
        IF btrim(comando) <> '' THEN
            EXECUTE comando;
        END IF;
    END LOOP;
END
$blocco_migrazione$;

COMMIT;
