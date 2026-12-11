# Tasks

## 1. Preparazione delle verifiche

- [x] 1.1 Esaminare runner, configurazione dei test e punti di accesso a database, email e rete; verificare che i test scelti usino solo dati inventati e servizi simulati prima di eseguirli, documentando i limiti dell'isolamento.

## 2. Validazione server

- [x] 2.1 Applicare controlli coerenti sui periodi dei singoli eventi e sull'intervallo complessivo a nuove iscrizioni e modifiche operatore; verificare con test isolati periodi completi, assenti, parziali e invertiti, più eventi separati e date agli estremi o esterne.
- [x] 2.2 Validare l'ordine arrivo-partenza prima di ogni salvataggio; verificare con test isolati che lo stesso giorno sia accettato e che un partecipante non valido impedisca il salvataggio dell'intero nucleo e il tentativo di email.
- [x] 2.3 Validare preventivamente il periodo automatico di «Solo pranzo CUN»; verificare con test isolati inizio mancante, fine mancante, periodo invertito e periodo valido per entrambi i flussi.
- [x] 2.4 Verificare con test isolati che una modifica operatore non valida lasci invariati i dati esistenti e che una modifica valida continui a funzionare.

## 3. Moduli e indicazioni

- [x] 3.1 Adeguare il modulo pubblico per disabilitare e riabilitare le date secondo la disponibilità dei periodi, mantenere il calendario nativo e bloccare l'invio con messaggi accessibili; verificare con test DOM e date inventate anche il mantenimento delle date diventate non valide.
- [x] 3.2 Adeguare il modulo operatore alle stesse indicazioni, senza perdere i valori visibili quando i campi sono disabilitati; verificare con test DOM i cambi evento, il blocco dell'invio e la correzione.
- [x] 3.3 Aggiornare la documentazione direttamente interessata dalle regole e verificare che distingua il controllo del server dalla presentazione del calendario nativo.

## 4. Verifica integrata

- [x] 4.1 Eseguire i test mirati e i controlli disponibili dopo aver verificato l'isolamento; riportare comandi, risultati e limiti senza accedere a sistemi reali.
- [x] 4.2 Verificare, se disponibile in un ambiente isolato con dati inventati, il selettore nativo su Android Chrome; altrimenti registrare esplicitamente che la verifica sul dispositivo non è stata eseguita e non presentarla come superata.

La verifica del selettore nativo su un dispositivo Android Chrome non è stata eseguita. Le prove DOM su browser desktop con date inventate e rete bloccata non la sostituiscono.
