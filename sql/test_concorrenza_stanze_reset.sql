-- SOLO database di sviluppo isolato e privo di dati reali.
-- Azzera soltanto i risultati della prova nello schema dedicato.
-- Se i dati non sono quelli attesi, annulla tutto e non modifica nulla.
BEGIN;
SET LOCAL lock_timeout = '30s';
DO $reset$
BEGIN
    PERFORM id FROM cun_test_concorrenza_stanze.edizioni WHERE id = 1 FOR UPDATE;
    IF NOT FOUND
       OR (SELECT count(*) FROM cun_test_concorrenza_stanze.edizioni) <> 1
       OR (SELECT count(*) FROM cun_test_concorrenza_stanze.partecipanti) <> 3
       OR (SELECT count(*) FROM cun_test_concorrenza_stanze.stanze) <> 2
       OR (SELECT count(*) FROM cun_test_concorrenza_stanze.partecipanti
           WHERE (id, famiglia_id, genere) IN ((1, 1, 'M'), (2, 1, 'M'), (3, 2, 'F'))) <> 3
       OR (SELECT count(*) FROM cun_test_concorrenza_stanze.stanze
           WHERE (id, capienza) IN ((1, 1), (2, 2))) <> 2
       OR EXISTS (
           SELECT 1 FROM cun_test_concorrenza_stanze.assegnazioni
           WHERE NOT (
               (partecipante_id = 1 AND stanza_id = 1 AND notte = DATE '2030-08-01')
               OR (partecipante_id = 2 AND stanza_id = 2 AND notte = DATE '2030-08-01')
           )
       )
       OR EXISTS (
           SELECT 1 FROM cun_test_concorrenza_stanze.esiti
           WHERE attesa_secondi < 2 OR NOT ultimo_posto_occupato OR NOT condivisione_da_confermare
       ) THEN
        RAISE EXCEPTION 'Dati di prova inattesi: reset annullato, chiedere assistenza';
    END IF;
    DELETE FROM cun_test_concorrenza_stanze.assegnazioni
    WHERE (partecipante_id = 1 AND stanza_id = 1 AND notte = DATE '2030-08-01')
       OR (partecipante_id = 2 AND stanza_id = 2 AND notte = DATE '2030-08-01');
    DELETE FROM cun_test_concorrenza_stanze.esiti
    WHERE attesa_secondi >= 2 AND ultimo_posto_occupato AND condivisione_da_confermare;
END
$reset$;
COMMIT;

SELECT
    (SELECT count(*) FROM cun_test_concorrenza_stanze.assegnazioni) AS assegnazioni_rimanenti,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.esiti) AS esiti_rimanenti;
