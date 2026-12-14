-- SOLO database di sviluppo isolato e senza dati reali.
-- Crea uno schema persistente dedicato con dati inventati; non tocca public.
-- Se lo schema esiste già, lo script fallisce senza modificarlo.
BEGIN;
CREATE SCHEMA cun_test_concorrenza_stanze;

CREATE TABLE cun_test_concorrenza_stanze.edizioni (
    id integer PRIMARY KEY
);
CREATE TABLE cun_test_concorrenza_stanze.partecipanti (
    id integer PRIMARY KEY,
    famiglia_id integer NOT NULL,
    genere text NOT NULL
);
CREATE TABLE cun_test_concorrenza_stanze.stanze (
    id integer PRIMARY KEY,
    capienza integer NOT NULL CHECK (capienza > 0)
);
CREATE TABLE cun_test_concorrenza_stanze.assegnazioni (
    partecipante_id integer NOT NULL REFERENCES cun_test_concorrenza_stanze.partecipanti(id),
    stanza_id integer NOT NULL REFERENCES cun_test_concorrenza_stanze.stanze(id),
    notte date NOT NULL,
    UNIQUE (partecipante_id, notte)
);
CREATE TABLE cun_test_concorrenza_stanze.esiti (
    attesa_secondi numeric NOT NULL,
    ultimo_posto_occupato boolean NOT NULL,
    condivisione_da_confermare boolean NOT NULL
);

INSERT INTO cun_test_concorrenza_stanze.edizioni VALUES (1);
INSERT INTO cun_test_concorrenza_stanze.partecipanti VALUES
    (1, 1, 'M'), (2, 1, 'M'), (3, 2, 'F');
INSERT INTO cun_test_concorrenza_stanze.stanze VALUES (1, 1), (2, 2);
COMMIT;

SELECT 'Schema di prova creato con dati inventati' AS esito;
