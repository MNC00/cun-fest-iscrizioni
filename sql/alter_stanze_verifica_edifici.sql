-- Migrazione additiva per la verifica degli edifici copiati.
-- Eseguire solo dopo verifica dei prerequisiti e autorizzazione esplicita.
-- Non rieseguire: la transazione fallisce se la colonna esiste già.
BEGIN;
ALTER TABLE public.edifici_stanze
    ADD COLUMN richiede_verifica BOOLEAN NOT NULL DEFAULT FALSE;
COMMIT;
