-- Eseguire solo dopo la migrazione della fixture temporanea inventata.
DO $$
DECLARE
    attiva_id INTEGER;
BEGIN
    SELECT id INTO STRICT attiva_id FROM edizioni WHERE anno = 2026 AND stato = 'attiva';
    IF NOT EXISTS (SELECT 1 FROM famiglie WHERE id = 10 AND edizione_id = attiva_id)
       OR NOT EXISTS (SELECT 1 FROM partecipanti WHERE id = 20 AND famiglia_id = 10 AND prezzo_netto = 42)
       OR NOT EXISTS (SELECT 1 FROM pagamenti WHERE id = 30 AND partecipante_id = 20 AND importo_pagato = 12)
       OR NOT EXISTS (SELECT 1 FROM tariffe WHERE id = 40 AND edizione_id = attiva_id)
       OR NOT EXISTS (SELECT 1 FROM periodi_evento WHERE id = 50 AND edizione_id = attiva_id)
       OR NOT EXISTS (SELECT 1 FROM ricevute_pagamento WHERE id = 60 AND famiglia_id = 10
                      AND storage_path = 'percorso-inventato' AND drive_file_id = 'riferimento-inventato')
       OR NOT EXISTS (SELECT 1 FROM ricevuta_partecipanti WHERE ricevuta_id = 60 AND partecipante_id = 20)
    THEN
        RAISE EXCEPTION 'Dati inventati non conservati correttamente';
    END IF;
END
$$;
