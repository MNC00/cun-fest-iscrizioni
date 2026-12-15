# Proposal

## Why

I nomi numerici non sono uniformi e l'ordine alfabetico dei piani non corrisponde alla disposizione fisica. Questo rallenta la consultazione delle strutture appena configurate.

## What Changes

- Uniformare i numeri delle stanze esistenti a un minimo di due cifre, anche nei nomi con suffissi.
- Rinominare le stanze numeriche di Corridoio padre, Fattoria e Primula usando il nome dell'edificio e il numero, senza eliminare o ricreare stanze.
- Proporre nomi coerenti anche per nuove stanze singole e multiple, mantenendo la possibilità di personalizzarli.
- Mostrare i piani della Villa nell'ordine Piano Nobile, Purgatorio, Paradiso e quelli della Serenissima nell'ordine Piano terra, Primo piano.
- Preparare uno script di rinomina limitato all'edizione concordata, con controlli e conservazione dei dati collegati, da eseguire personalmente dall'utente.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `gestione-stanze`: proposte di nomi, rinomina conservativa delle strutture esistenti e ordinamento dei piani.

## Impact

- Configurazione delle stanze, viste operative e loro ordinamento, eventuali riepiloghi e test.
- Script SQL per dati esistenti; nessuna operazione su Supabase o rilascio senza conferma esplicita.
- Nessuna modifica alle assegnazioni, disponibilità, capienze o regole di iscrizione.
