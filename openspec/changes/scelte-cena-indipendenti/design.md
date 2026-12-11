# Design

## Context

Il modulo clona un blocco per ogni partecipante e rende già univoco il gruppo della modalità di iscrizione. Le opzioni della cena invece condividono lo stesso nome tra tutti i blocchi; il browser le considera un unico gruppo.

## Goals / Non-Goals

**Goals:** isolare la selezione fra partecipanti mantenendo l'esclusività delle due alternative per la stessa persona.

**Non-Goals:** cambiare calcoli, struttura dei dati, messaggi, regole di accesso o iscrizioni già salvate.

## Decisions

- Assegnare al gruppo delle opzioni della cena un nome distinto per ciascun blocco, seguendo il meccanismo già usato per la modalità di iscrizione. Evita modifiche al server e al formato delle richieste; un gruppo unico o interventi sul database non risolvono il problema nel modulo.
- Conservare la raccolta per blocco e verificare sia le scelte visibili sia i valori inviati per le persone interessate. Usare il test browser esistente e aggiungere i casi necessari con dati inventati.

## Risks / Trade-offs

- [La correzione visiva non garantisce dati inviati corretti] → Verificare anche la richiesta di iscrizione e il risultato locale.
- [Il test locale non riproduce i servizi reali] → Dichiarare che email, database di produzione e aspetto completo non sono verificati.

## Migration Plan

Nessuna migrazione o modifica automatica di dati esistenti. Non effettuare deploy senza autorizzazione esplicita.
