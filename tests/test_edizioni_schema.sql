-- Eseguire esclusivamente su un database PostgreSQL temporaneo con dati inventati.
BEGIN;

INSERT INTO edizioni (id, anno, stato) VALUES
    (9001, 2026, 'attiva'),
    (9002, 2027, 'bozza'),
    (9003, 2025, 'chiusa');

INSERT INTO famiglie (edizione_id, referente_nome, referente_cognome, email)
VALUES (9001, 'Anna', 'Esempio', 'anna@example.org');

INSERT INTO periodi_evento (edizione_id, tipo_evento, data_inizio, data_fine) VALUES
    (9001, 'cun_fest', '2026-08-01', '2026-08-03'),
    (9002, 'cun_fest', '2027-08-05', '2027-08-07');

INSERT INTO tariffe (edizione_id, tipo_evento, prezzo_notte) VALUES
    (9001, 'cun_fest', 10),
    (9002, 'cun_fest', 20);

DO $$
BEGIN
    BEGIN
        INSERT INTO edizioni (anno, stato) VALUES (2028, 'attiva');
        RAISE EXCEPTION 'Una seconda edizione attiva non è stata rifiutata';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO edizioni (anno, stato) VALUES (2028, 'sconosciuta');
        RAISE EXCEPTION 'Uno stato non valido non è stato rifiutato';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO periodi_evento (edizione_id, tipo_evento) VALUES (9001, 'cun_fest');
        RAISE EXCEPTION 'Un periodo duplicato non è stato rifiutato';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO tariffe (edizione_id, tipo_evento) VALUES (9999, 'cun_fest');
        RAISE EXCEPTION 'Una tariffa senza edizione non è stata rifiutata';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO famiglie (referente_nome, referente_cognome, email)
        VALUES ('Luca', 'Esempio', 'luca@example.org');
        RAISE EXCEPTION 'Un nucleo senza edizione non è stato rifiutato';
    EXCEPTION WHEN not_null_violation THEN NULL;
    END;

    IF (SELECT prezzo_notte FROM tariffe WHERE edizione_id = 9001) <> 10
       OR (SELECT data_inizio FROM periodi_evento WHERE edizione_id = 9001) <> DATE '2026-08-01'
    THEN
        RAISE EXCEPTION 'La configurazione della bozza altera quella attiva';
    END IF;
END
$$;

ROLLBACK;
