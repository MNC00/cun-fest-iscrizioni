-- Sola lettura dello schema di prova; non modifica dati né accede a public.
-- Riporta solo conteggi, senza nomi o credenziali.
SELECT
    (SELECT count(*) FROM cun_test_concorrenza_stanze.edizioni) AS edizioni,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.partecipanti) AS partecipanti,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.stanze) AS stanze,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.assegnazioni) AS assegnazioni,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.assegnazioni
     WHERE partecipante_id = 1 AND stanza_id = 1 AND notte = DATE '2030-08-01') AS prima_assegnazione_attesa,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.assegnazioni
     WHERE partecipante_id = 2 AND stanza_id = 2 AND notte = DATE '2030-08-01') AS seconda_assegnazione_attesa,
    (SELECT count(*) FROM cun_test_concorrenza_stanze.esiti) AS esiti_registrati;
