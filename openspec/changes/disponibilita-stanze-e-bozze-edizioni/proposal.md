# Proposal

## Why

Registrare le indisponibilita stanza per stanza richiede troppi passaggi. La preparazione dell'edizione successiva non mostra le strutture da riutilizzare e i moduli separati di date e tariffe fanno perdere il contesto delle modifiche non salvate.

## What Changes

- Vista amministrativa per edificio e piano con stanze selezionabili e griglia consultabile delle notti.
- Applicazione o rimozione dell'indisponibilita su piu stanze per intero evento o intervallo, distinguendo blocchi propri, ereditati e assegnazioni coinvolte.
- Nella bozza, elenco degli edifici dell'edizione attuale da selezionare e copiare, con totali e riepilogo delle strutture gia presenti nella destinazione.
- Copia dei soli dati strutturali, senza assegnazioni o indisponibilita, con edifici da verificare.
- Pulsanti espliciti per salvare le date di ciascun evento e salvataggio globale atomico di date e tariffe, conservando gli altri valori inseriti.
- Attivazione dell'edizione e verifica delle disponibilita restano azioni separate.

## Capabilities

### New Capabilities

- `gestione-edizioni`: salvataggi contestuali e globali della configurazione delle bozze e visibilita delle strutture trasferite. Il nome riprende la capability gia descritta nella change `gestione-edizioni-storico`, non ancora presente nelle specifiche principali; questa proposta aggiunge solo i nuovi requisiti, senza sincronizzare quelli precedenti.

### Modified Capabilities

- `gestione-stanze`: indisponibilita multiple e copia selettiva delle strutture dall'edizione attuale a una bozza.

## Impact

- Route stanze e bozze in `app/main.py`, helper condivisi, schemi delle richieste, template e JavaScript relativi.
- Test esistenti di configurazione stanze, bozze, attivazione e browser; documentazione operativa.
- Riutilizzo delle tabelle esistenti: nessuna migrazione di schema o nuova dipendenza prevista.
- Nessuna modifica alle regole dei prezzi, alle iscrizioni o alle assegnazioni; nessun accesso a servizi reali, pubblicazione o sincronizzazione delle specifiche principali in questa fase.
