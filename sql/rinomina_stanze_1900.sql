-- Eseguire personalmente solo dopo aver verificato progetto, edizione e backup.
-- Aggiorna solo i nomi; se la struttura non corrisponde, non modifica nulla.
-- Non rieseguire lo script di creazione che cancella le strutture.
-- Per ripristinare i nomi precedenti, dopo aver verificato progetto e backup,
-- eseguire una copia di questo script impostando ripristino a TRUE.
DO $rinomina$
DECLARE
    ripristino BOOLEAN := FALSE;
    struttura JSONB;
    edizione_attiva_id INTEGER;
    totale INTEGER;
    aggiornate INTEGER;
BEGIN
    -- Impedisce modifiche concorrenti alla struttura durante controlli e rinomina.
    LOCK TABLE public.edizioni, public.edifici_stanze, public.piani_stanze, public.stanze
        IN SHARE ROW EXCLUSIVE MODE;

    IF (SELECT count(*) FROM public.edizioni WHERE stato = 'attiva') <> 1 THEN
        RAISE EXCEPTION 'Serve esattamente una edizione attiva. Nessuna modifica applicata.';
    END IF;
    SELECT id INTO edizione_attiva_id
    FROM public.edizioni WHERE stato = 'attiva' AND anno = 1900;
    IF edizione_attiva_id IS NULL THEN
        RAISE EXCEPTION 'Edizione attiva diversa dal 1900. Nessuna modifica applicata.';
    END IF;

    SELECT jsonb_agg(to_jsonb(dati)) INTO struttura
    FROM (VALUES
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 1', 'Corridoio padre #01'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 2', 'Corridoio padre #02'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 3', 'Corridoio padre #03'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 4', 'Corridoio padre #04'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 5', 'Corridoio padre #05'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 6', 'Corridoio padre #06'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 7', 'Corridoio padre #07'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 8', 'Corridoio padre #08'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 9', 'Corridoio padre #09'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 10', 'Corridoio padre #10'),
        ('Corridoio padre', 'Piano unico', 'Corridoio padre 11', 'Corridoio padre #11'),
        ('Villa', 'Piano Nobile', 'Piano Nobile dx', 'Piano Nobile dx'),
        ('Villa', 'Purgatorio', 'Purgatorio dx', 'Purgatorio dx'),
        ('Villa', 'Purgatorio', 'Purgatorio sx', 'Purgatorio sx'),
        ('Villa', 'Paradiso', 'Paradiso 1dx', 'Paradiso 01dx'),
        ('Villa', 'Paradiso', 'Paradiso 2dx', 'Paradiso 02dx'),
        ('Villa', 'Paradiso', 'Paradiso sx', 'Paradiso sx'),
        ('Serenissima', 'Piano terra', 'Piano terra 1', 'Piano terra 01'),
        ('Serenissima', 'Piano terra', 'Piano terra 2', 'Piano terra 02'),
        ('Serenissima', 'Piano terra', 'Piano terra 3', 'Piano terra 03'),
        ('Serenissima', 'Piano terra', 'Piano terra 4', 'Piano terra 04'),
        ('Serenissima', 'Piano terra', 'Piano terra 5', 'Piano terra 05'),
        ('Serenissima', 'Primo piano', 'Primo piano #6', 'Primo piano #06'),
        ('Serenissima', 'Primo piano', 'Primo piano #7', 'Primo piano #07'),
        ('Serenissima', 'Primo piano', 'Primo piano #8', 'Primo piano #08'),
        ('Serenissima', 'Primo piano', 'Primo piano #9', 'Primo piano #09'),
        ('Serenissima', 'Primo piano', 'Primo piano #10', 'Primo piano #10'),
        ('Serenissima', 'Primo piano', 'Primo piano #11', 'Primo piano #11'),
        ('Serenissima', 'Primo piano', 'Primo piano #12', 'Primo piano #12'),
        ('Serenissima', 'Primo piano', 'Primo piano #13', 'Primo piano #13'),
        ('Serenissima', 'Primo piano', 'Primo piano #14', 'Primo piano #14'),
        ('Serenissima', 'Primo piano', 'Primo piano #15', 'Primo piano #15'),
        ('Serenissima', 'Primo piano', 'Primo piano #16', 'Primo piano #16'),
        ('Serenissima', 'Primo piano', 'Primo piano #17', 'Primo piano #17'),
        ('Fattoria', 'Primo piano', 'Primo piano #1', 'Fattoria #01'),
        ('Fattoria', 'Primo piano', 'Primo piano #2', 'Fattoria #02'),
        ('Fattoria', 'Primo piano', 'Primo piano #3', 'Fattoria #03'),
        ('Fattoria', 'Primo piano', 'Primo piano #4', 'Fattoria #04'),
        ('Primula', 'Primo piano', 'Primo piano #1', 'Primula #01'),
        ('Primula', 'Primo piano', 'Primo piano #2', 'Primula #02'),
        ('Primula', 'Primo piano', 'Primo piano #3', 'Primula #03')
    ) AS dati(edificio, piano, vecchio, nuovo);

    IF ripristino THEN
        SELECT jsonb_agg(jsonb_build_object(
            'edificio', d.edificio, 'piano', d.piano, 'vecchio', d.nuovo, 'nuovo', d.vecchio
        )) INTO struttura
        FROM jsonb_to_recordset(struttura) AS d(edificio TEXT, piano TEXT, vecchio TEXT, nuovo TEXT);
    END IF;

    IF (SELECT count(DISTINCT id) FROM public.edifici_stanze WHERE edizione_id = edizione_attiva_id) <> 5
       OR (SELECT count(*) FROM public.piani_stanze p JOIN public.edifici_stanze e ON e.id = p.edificio_id
           WHERE e.edizione_id = edizione_attiva_id) <> 8
       OR (SELECT count(*) FROM public.stanze s JOIN public.piani_stanze p ON p.id = s.piano_id
           JOIN public.edifici_stanze e ON e.id = p.edificio_id WHERE e.edizione_id = edizione_attiva_id) <> 41 THEN
        RAISE EXCEPTION 'La struttura non ha i 5 edifici, 8 piani e 41 stanze attesi. Nessuna modifica applicata.';
    END IF;

    SELECT count(*) INTO totale
    FROM jsonb_to_recordset(struttura) AS d(edificio TEXT, piano TEXT, vecchio TEXT, nuovo TEXT)
    JOIN public.edifici_stanze e ON e.edizione_id = edizione_attiva_id AND e.nome = d.edificio
    JOIN public.piani_stanze p ON p.edificio_id = e.id AND p.nome = d.piano
    JOIN public.stanze s ON s.piano_id = p.id AND s.nome = d.vecchio;
    IF totale <> 41 THEN
        RAISE EXCEPTION 'I nomi delle stanze non corrispondono alla configurazione attesa. Nessuna modifica applicata.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM jsonb_to_recordset(struttura) AS d(edificio TEXT, piano TEXT, vecchio TEXT, nuovo TEXT)
        GROUP BY d.edificio, d.piano, d.nuovo HAVING count(*) > 1
    ) OR EXISTS (
        SELECT 1
        FROM jsonb_to_recordset(struttura) AS d(edificio TEXT, piano TEXT, vecchio TEXT, nuovo TEXT)
        JOIN public.edifici_stanze e ON e.edizione_id = edizione_attiva_id AND e.nome = d.edificio
        JOIN public.piani_stanze p ON p.edificio_id = e.id AND p.nome = d.piano
        JOIN public.stanze s ON s.piano_id = p.id AND s.nome = d.nuovo
        WHERE d.vecchio <> d.nuovo
    ) THEN
        RAISE EXCEPTION 'Conflitto tra nomi di stanza. Nessuna modifica applicata.';
    END IF;

    UPDATE public.stanze s SET nome = d.nuovo
    FROM jsonb_to_recordset(struttura) AS d(edificio TEXT, piano TEXT, vecchio TEXT, nuovo TEXT),
         public.piani_stanze p, public.edifici_stanze e
    WHERE e.edizione_id = edizione_attiva_id AND e.nome = d.edificio
      AND p.edificio_id = e.id AND p.nome = d.piano
      AND s.piano_id = p.id AND s.nome = d.vecchio AND d.vecchio <> d.nuovo;
    GET DIAGNOSTICS aggiornate = ROW_COUNT;
    IF aggiornate <> 29 THEN
        RAISE EXCEPTION 'Numero di stanze rinominate inatteso (%). Nessuna modifica applicata.', aggiornate;
    END IF;
    RAISE NOTICE 'Rinominate % stanze; assegnazioni e disponibilita non sono state modificate.', aggiornate;
END
$rinomina$;
