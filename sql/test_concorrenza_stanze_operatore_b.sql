-- Eseguire nell'editor B mentre l'editor A è ancora in attesa.
-- Se non si verifica una vera attesa, lo script segnala errore e annulla.
BEGIN;
SET LOCAL statement_timeout = '60s';
DO $prova$
DECLARE
    iniziato timestamptz := clock_timestamp();
    attesa numeric;
    occupati integer;
    capienza_stanza integer;
    condivisione_mista boolean;
BEGIN
    PERFORM id FROM cun_test_concorrenza_stanze.edizioni WHERE id = 1 FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Edizione di prova non trovata';
    END IF;
    attesa := EXTRACT(EPOCH FROM clock_timestamp() - iniziato);
    IF attesa < 2 THEN
        RAISE EXCEPTION 'Nessuna attesa sufficiente: la prova non dimostra concorrenza';
    END IF;

    SELECT count(a.partecipante_id), max(s.capienza) INTO occupati, capienza_stanza
    FROM cun_test_concorrenza_stanze.stanze s
    LEFT JOIN cun_test_concorrenza_stanze.assegnazioni a
        ON a.stanza_id = s.id AND a.notte = DATE '2030-08-01'
    WHERE s.id = 1;
    IF capienza_stanza IS NULL OR occupati <> capienza_stanza THEN
        RAISE EXCEPTION 'Ultimo posto non occupato come previsto';
    END IF;

    SELECT EXISTS (
        SELECT 1
        FROM cun_test_concorrenza_stanze.assegnazioni a
        JOIN cun_test_concorrenza_stanze.partecipanti presente ON presente.id = a.partecipante_id
        JOIN cun_test_concorrenza_stanze.partecipanti nuova ON nuova.id = 3
        WHERE a.stanza_id = 2 AND a.notte = DATE '2030-08-01'
          AND presente.famiglia_id <> nuova.famiglia_id
          AND presente.genere = 'M' AND nuova.genere = 'F'
    ) INTO condivisione_mista;
    IF NOT condivisione_mista THEN
        RAISE EXCEPTION 'Condivisione sopravvenuta non rilevata';
    END IF;
    INSERT INTO cun_test_concorrenza_stanze.esiti
    VALUES (attesa, true, condivisione_mista);
END
$prova$;
COMMIT;

SELECT round(attesa_secondi, 2) AS attesa_secondi,
       ultimo_posto_occupato, condivisione_da_confermare
FROM cun_test_concorrenza_stanze.esiti;
