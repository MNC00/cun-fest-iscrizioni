# Design

## Context

Vedi `proposal.md` per la motivazione e `specs/iscrizioni/spec.md` per i requisiti. Il componente condiviso `static/js/vincoli_date.js` calcola il limite massimo della partenza dai periodi degli eventi selezionati; il modulo pubblico e quello operatore aggiornano oggi i rispettivi campi tramite script distinti.

## Goals / Non-Goals

**Goals:**

- Applicare la stessa regola dipendente dalla data in entrambi i moduli.
- Azzerare lo stato non più applicabile quando si cambia la data o gli eventi selezionati.
- Non esporre «Nessuno» come nuova scelta, mantenendo la compatibilità con valori storici.

**Non-Goals:**

- Modificare la validazione server, il calcolo dei prezzi, le API o il modello dati.
- Aggiornare in massa iscrizioni già salvate.

## Decisions

- Centralizzare nel componente condiviso `static/js/vincoli_date.js` l’aggiornamento delle opzioni e del campo pernottamento. Usare il valore corrente del campo partenza e il suo limite `max`, già derivato dagli eventi selezionati, invece di duplicare il calcolo in due moduli. Richiamare l’aggiornamento all’inizializzazione, dopo ogni ricalcolo dei limiti e quando cambia la data di partenza.
- Mantenere l’ordine concordato delle opzioni. Se si passa al giorno massimo mentre è selezionato «Cena» o «Dopo cena», selezionare «Pranzo»; se la data lascia il giorno massimo, nascondere e deselezionare il pernottamento e cancellare le scelte dipendenti della cena.
- Non offrire «Nessuno» come scelta. In modifica operatore, mantenere leggibili e non alterare al solo caricamento eventuali valori storici «nessuno» già salvati; trattarli come valore legacy, non come opzione selezionabile. Non serve una migrazione.
- Aggiornare etichette e struttura nei template pubblico e operatore, mantenendo i campi e i valori inviati già compatibili con il server.
- Quando si cambia lo script del modulo pubblico, mantenere il versionamento cache già presente e aggiornarlo per il nuovo comportamento, senza sovrascrivere modifiche locali concorrenti.

## Risks / Trade-offs

- Se il limite massimo cambia dopo una modifica agli eventi, i campi dipendenti potrebbero restare obsoleti → aggiornare i controlli subito dopo ogni ricalcolo del periodo e anche all’avvio.
- Un flag nascosto ma ancora selezionato potrebbe essere inviato o salvato → deselezionarlo e cancellare la scelta della cena quando la partenza non coincide più con il limite.
- Le regole restano applicate all’interfaccia e non introducono nuova validazione per richieste costruite fuori dai moduli → mantenere esplicito questo perimetro, senza cambiare il server nell’ambito di questo change.

## Migration Plan

Nessuna migrazione o aggiornamento automatico dei dati. Distribuire i template e il comportamento client condiviso; in caso di rollback, ripristinare i file dell’interfaccia. I valori legacy salvati restano disponibili e invariati fino a una modifica esplicita dell’iscrizione.
