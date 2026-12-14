# Design

## Context

Vedi `proposal.md` per il problema e `specs/iscrizioni/spec.md` per il comportamento richiesto. Il modulo pubblico crea i blocchi partecipante clonando un elemento `<template>`; `aggiungiPartecipante()` inizializza i controlli prima di aggiungere il blocco al DOM. L'inizializzazione ora usa `creaControlloPartenza` da `vincoli_date.js`, ma entrambi i template che caricano questo file mantengono il parametro cache `v=1`. Un browser che riusa la copia precedente può quindi interrompere la creazione prima dell'aggiunta del blocco.

## Goals / Non-Goals

**Goals:**

- Invalidare la cache del componente condiviso in tutti i template che lo caricano.
- Rendere esplicita e stabile la gestione del blocco minimo e dei controlli di aggiunta/rimozione in base al tipo.
- Verificare con browser test l'inizializzazione e i cambi di tipo senza usare servizi reali.

**Non-Goals:**

- Modificare validazione server, payload, database o iscrizioni già salvate.
- Cambiare l'invio email o i servizi esterni.
- Ridisegnare il modulo o modificare le regole dei campi del partecipante.

## Decisions

- Incrementare il parametro cache di `vincoli_date.js` sia nel template pubblico sia in quello operatore. È la modifica minima per fare richiedere ai browser una nuova URL; lasciare invariata la versione o eliminare il versionamento non garantirebbe l'invalidazione della copia già memorizzata.
- Continuare a usare il template HTML esistente come sorgente dei blocchi e creare un blocco all'inizializzazione del modulo. Non duplicare il markup del partecipante nella pagina fuori dal template, così resta una sola definizione dei campi.
- Centralizzare l'aggiornamento degli indici e della disponibilità dei controlli: in modalità singola mantenere un blocco e nascondere aggiunta e rimozione dell'unico blocco; in modalità famiglia ed estensione mostrare l'aggiunta e impedire che la rimozione elimini l'ultimo blocco. Passando alla modalità singola, conservare il primo blocco e rimuovere gli altri.
- Aggiungere test browser che controllino il partecipante iniziale senza clic, l'aggiunta in entrambe le modalità multiple, il limite della modalità singola, la rimozione senza arrivare a zero e il passaggio da più persone a singola.

## Risks / Trade-offs

- Aggiornare solo uno dei due template lascerebbe l'altro vulnerabile alla stessa cache obsoleta → incrementare la versione in tutti i punti che caricano il componente.
- Un errore JavaScript potrebbe nuovamente interrompere l'inizializzazione → i test browser verificano la presenza del blocco e il funzionamento del pulsante sul modulo servito.
- Il parametro di versione deve cambiare a ogni modifica futura del file condiviso → mantenerlo allineato al comportamento del componente nei template interessati.

## Migration Plan

Distribuire insieme il nuovo parametro cache e lo script aggiornato; non sono necessarie migrazioni. Per il rollback, ripristinare insieme i template e il file JavaScript alla versione compatibile precedente.
