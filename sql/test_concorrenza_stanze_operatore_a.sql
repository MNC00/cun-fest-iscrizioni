-- Eseguire dopo la preparazione, nell'editor A.
-- Appena avviato, avviare lo script operatore B in una seconda finestra.
-- Il blocco dura 30 secondi e riguarda soltanto la riga di prova.
BEGIN;
SET LOCAL statement_timeout = '60s';
SELECT id FROM cun_test_concorrenza_stanze.edizioni WHERE id = 1 FOR UPDATE;
DO $controllo$
BEGIN
    IF EXISTS (SELECT 1 FROM cun_test_concorrenza_stanze.assegnazioni)
       OR EXISTS (SELECT 1 FROM cun_test_concorrenza_stanze.esiti) THEN
        RAISE EXCEPTION 'Prova già avviata: non ripetere A, chiedere assistenza';
    END IF;
END
$controllo$;
SELECT pg_sleep(30);
INSERT INTO cun_test_concorrenza_stanze.assegnazioni VALUES
    (1, 1, DATE '2030-08-01'),
    (2, 2, DATE '2030-08-01');
COMMIT;

SELECT 'Operatore A: assegnazioni di prova salvate' AS esito;
