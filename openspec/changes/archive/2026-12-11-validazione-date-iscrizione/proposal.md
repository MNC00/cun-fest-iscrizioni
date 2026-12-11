# Proposal

## Why

I controlli esistenti non impediscono sempre l'invio di date non verificabili quando la configurazione di un evento è incompleta. Occorre proteggere le iscrizioni prima del salvataggio e rendere comprensibili i vincoli a chi compila il modulo, anche da telefono.

## What Changes

- Validare i periodi di tutti gli eventi selezionati e le date dei partecipanti prima di registrare una nuova iscrizione o salvare una modifica operatore.
- Mantenere, per più eventi, l'intervallo continuo dal primo giorno iniziale all'ultimo giorno finale, inclusi eventuali giorni intermedi senza eventi.
- Gestire separatamente le date automatiche di «Solo pranzo CUN», conservando l'uso del giorno iniziale quando manca quello finale.
- Mantenere il calendario nativo e segnalare chiaramente periodi non disponibili, date fuori intervallo e ordine delle date errato, senza cancellare automaticamente le date già scelte.
- Non modificare automaticamente le iscrizioni esistenti: una successiva modifica potrà essere bloccata finché i dati necessari non saranno validi.

## Capabilities

### New Capabilities

Nessuna.

### Modified Capabilities

- `iscrizioni`: regole di validazione delle date per nuove iscrizioni e modifiche operatore, con indicazioni nel modulo pubblico.

## Impact

- Modulo pubblico, logica JavaScript, endpoint di iscrizione e modifica operatore, validazione dei periodi e relativi test locali.
- Cambia l'accettazione di richieste finora non verificabili o con date incoerenti; nessuna modifica automatica ai dati salvati.
- Non comprende il favicon già modificato separatamente, un calendario personalizzato, una migrazione, il deploy o interventi su servizi reali.
