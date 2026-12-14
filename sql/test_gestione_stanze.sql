-- Prova su database di sviluppo, senza leggere le tabelle dell'app.
-- Eseguire TUTTO il file insieme in una nuova query SQL. Non usare dati
-- reali o database di produzione. La prova è una singola istruzione DO:
-- il blocco interno viene sempre annullato, anche in caso di errore.
-- Se lo schema indicato esiste già, CREATE SCHEMA fallisce e non lo modifica.

DO $test$
DECLARE
    comando TEXT;
    genere_presente BOOLEAN;
BEGIN
  BEGIN
    EXECUTE 'CREATE SCHEMA cun_test_stanze_isolato';
    PERFORM set_config('search_path', 'cun_test_stanze_isolato,pg_catalog,pg_temp', true);
    EXECUTE 'CREATE TABLE edizioni (id SERIAL PRIMARY KEY, anno INTEGER NOT NULL, stato TEXT NOT NULL)';
    EXECUTE 'CREATE TABLE famiglie (id SERIAL PRIMARY KEY, edizione_id INTEGER NOT NULL REFERENCES edizioni(id))';
    EXECUTE 'CREATE TABLE partecipanti (id SERIAL PRIMARY KEY, famiglia_id INTEGER REFERENCES famiglie(id), nome TEXT NOT NULL, cognome TEXT NOT NULL)';
    EXECUTE 'INSERT INTO edizioni (id, anno, stato) VALUES (1, 2026, ''attiva'')';
    EXECUTE 'INSERT INTO famiglie (id, edizione_id) VALUES (1, 1)';
    EXECUTE 'INSERT INTO partecipanti (id, famiglia_id, nome, cognome) VALUES (1, 1, ''Persona'', ''Esempio'')';

-- Inizio corpo identico a alter_gestione_stanze.sql.
    FOR comando IN SELECT unnest(string_to_array($migrazione$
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
    $migrazione$, ';'))
    LOOP
        IF btrim(comando) <> '' THEN
            EXECUTE comando;
        END IF;
    END LOOP;
-- Fine corpo identico a alter_gestione_stanze.sql.

    EXECUTE 'SELECT genere IS NOT NULL FROM partecipanti WHERE id = 1' INTO genere_presente;
    IF genere_presente THEN
        RAISE EXCEPTION 'Il genere preesistente deve rimanere non disponibile';
    END IF;

    EXECUTE 'INSERT INTO edifici_stanze (id, edizione_id, nome) VALUES (1, 1, ''Edificio esempio'')';
    EXECUTE 'INSERT INTO piani_stanze (id, edificio_id, nome) VALUES (1, 1, ''Piano esempio'')';
    EXECUTE 'INSERT INTO stanze (id, piano_id, nome, capienza) VALUES (1, 1, ''Stanza esempio'', 2)';
    EXECUTE 'INSERT INTO assegnazioni_stanza (partecipante_id, stanza_id, notte) VALUES (1, 1, DATE ''2026-08-01'')';

    BEGIN
        EXECUTE 'INSERT INTO stanze (id, piano_id, nome, capienza) VALUES (2, 1, ''Stanza non valida'', 0)';
        RAISE EXCEPTION 'La capienza zero non è stata rifiutata';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;

    BEGIN
        EXECUTE 'INSERT INTO assegnazioni_stanza (partecipante_id, stanza_id, notte) VALUES (1, 1, DATE ''2026-08-01'')';
        RAISE EXCEPTION 'La doppia assegnazione non è stata rifiutata';
    EXCEPTION WHEN unique_violation THEN
        NULL;
    END;

    BEGIN
        EXECUTE 'UPDATE partecipanti SET genere = ''valore_non_valido'' WHERE id = 1';
        RAISE EXCEPTION 'Il genere non valido non è stato rifiutato';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;

    BEGIN
        EXECUTE 'INSERT INTO indisponibilita_stanze (edificio_id, piano_id, notte) VALUES (1, 1, DATE ''2026-08-01'')';
        RAISE EXCEPTION 'I livelli di indisponibilità multipli non sono stati rifiutati';
    EXCEPTION WHEN check_violation THEN
        NULL;
    END;
    RAISE EXCEPTION USING ERRCODE = 'P0002', MESSAGE = 'Fine prova';
  EXCEPTION WHEN SQLSTATE 'P0002' THEN
    RAISE NOTICE 'Prova SQL riuscita; modifiche annullate';
  END;
END
$test$;
