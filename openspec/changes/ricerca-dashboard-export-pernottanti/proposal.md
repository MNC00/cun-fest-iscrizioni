# Proposal

## Why

Gli operatori hanno bisogno di trovare rapidamente partecipanti e referenti
combinando criteri utili e di preparare un elenco essenziale per il custode
della struttura, senza esportare dati non necessari.

## What Changes

- Introdurre ricerche separate per partecipante e referente, filtri
  combinabili, ordinamento e conteggi coerenti con i partecipanti visualizzati.
- Consentire agli operatori di cercare nell'edizione attiva e agli
  amministratori anche nelle edizioni chiuse, mantenendo lo storico in sola
  lettura.
- Consentire il download manuale di un file Excel completo o limitato ai
  risultati filtrati, con una riga per partecipante non annullato che risulta
  pernottare, e solo nome, cognome, data e luogo di nascita.
- Escludere e segnalare i casi in cui date mancanti non permettono di
  determinare il pernottamento; segnalare i dati anagrafici mancanti.
- Conservare i filtri esistenti per evento e stato dell'iscrizione; non
  introdurre filtri per prezzo o ricerca per email.

## Capabilities

### New Capabilities

- `ricerca-partecipanti`: ricerca, filtri, ordinamento e conteggi per
  partecipanti dell'edizione attiva e dello storico autorizzato.
- `esportazione-pernottanti`: download Excel selettivo dei dati essenziali
  relativi ai partecipanti che risultano pernottare.

### Modified Capabilities

Nessuna specifica principale esistente cambia i propri requisiti.

## Impact

- Dashboard, viste storiche, autorizzazioni lato server, logica di ricerca,
  esportazione Excel e relativi test isolati.
- Possibile nuova dipendenza per creare file Excel, da valutare e installare
  solo previa conferma; nessuna integrazione con servizi esterni è prevista.
- Il file è un supporto operativo parziale: non costituisce una comunicazione
  alle autorità né una verifica di conformità normativa o sufficienza dei dati.
- Non sono autorizzati accessi a dati reali, pubblicazione o modifiche ai
  servizi; non è prevista una migrazione del database.
