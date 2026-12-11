# Proposal

## Why

Le prove browser svolte finora coprono soprattutto i percorsi pubblici. Per aumentare la fiducia nel funzionamento serve verificare anche alcune operazioni quotidiane degli operatori.

## What Changes

- Preparare ed eseguire prove browser locali per accesso, uscita, protezione delle pagine, ricerca partecipanti e consultazione di pagamenti e report pasti, usando esclusivamente dati inventati.
- Aggiungere una prova locale circoscritta con 50 persone simulate che aprono il modulo e inviano iscrizioni fittizie in contemporanea, misurando esiti e tempi.
- Riutilizzare l'ambiente isolato e i test esistenti, simulando gli eventuali servizi esterni e senza cambiare le regole applicative.
- Escludere prove di traffico su sistemi reali, accessi o modifiche a sistemi reali, invio di comunicazioni, gestione di file di ricevute, cancellazioni e deploy.
- Segnalare problemi e limiti senza dichiarare il sito interamente verificato.

## Capabilities

### New Capabilities

Nessuna: sono prove di comportamenti esistenti.

### Modified Capabilities

Nessuna: non si modificano le regole dell'applicazione.

## Impact

- Fixture, test e istruzioni nella cartella browser; nessuna modifica prevista all'applicazione o ai servizi reali.
- Eventuali difetti richiedono un accordo separato prima della correzione.
