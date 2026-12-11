# Migrazione alle edizioni: preparazione

**Procedura non pronta per l'uso reale.** L'implementazione è stata verificata
solo con dati inventati e la migrazione è stata provata sullo schema precedente completo
presente in Git, in PostgreSQL temporaneo con dati inventati. Non è stato
verificato che lo schema effettivo dell'installazione corrisponda. Non eseguirla su
produzione o dati personali senza verifica e autorizzazione separate.

## Prima di decidere

- Verificare che tutti i dati preesistenti appartengano davvero a una sola
  edizione e determinarne l'anno. Lo script non può accertarlo.
- Verificare che lo schema effettivo corrisponda ai presupposti della
  migrazione, incluso il vincolo `periodi_evento_tipo_evento_key`.
- Predisporre una finestra di manutenzione: la migrazione blocca le tabelle e
  il codice precedente non è compatibile con le nuove colonne obbligatorie.
  Distribuzione dell'app e migrazione richiedono un piano coordinato.
- Predisporre una copia di sicurezza e una procedura di ripristino adeguate,
  verificandole separatamente in un ambiente isolato prima di qualsiasi uso reale.

## Comportamento previsto

Nella stessa connessione SQL occorre impostare esplicitamente
`cun.anno_iniziale` all'anno verificato, prima dello script
`alter_edizioni_storico.sql`. Un valore assente o non valido interrompe la
transazione. L'anno qui sotto è un segnaposto intenzionalmente non valido:

```sql
SET cun.anno_iniziale = 'ANNO_DA_VERIFICARE';
```

Lo script interrompe la transazione anche se trova collegamenti mancanti o
incoerenti tra nuclei, partecipanti, pagamenti e ricevute. Se riesce, associa
nuclei, tariffe e periodi preesistenti all'unica edizione iniziale attiva;
non elimina ricevute, riferimenti ai file, iscrizioni o pagamenti.

## Verifica e ripristino

Prima e dopo un'eventuale esecuzione autorizzata occorre confrontare quantità
e integrità dei dati e dei collegamenti, senza esportare o mostrare dati
personali. Verificare anche la corretta associazione all'edizione iniziale e
la possibilità di creare periodi omonimi per edizioni diverse.

Se si verifica un errore **prima del `COMMIT`**, PostgreSQL annulla la
transazione; il rifiuto e l'annullamento sono stati provati con dati inventati.
Dopo il `COMMIT` non esiste un annullamento automatico.

È stato provato un ripristino dimostrativo: copia SQL dello schema precedente e
dei dati inventati con `pg_dump`, migrazione completata, quindi ripristino
della copia con `psql` in un altro database PostgreSQL 16 vuoto. Nel database
ripristinato sono stati verificati lo schema precedente, i collegamenti e gli
importi della fixture inventata.

Per un eventuale ripristino reale servono una copia verificata *prima* della
migrazione, una procedura specifica dell'installazione e un database di
destinazione isolato in cui provare il recupero; confrontare schema,
quantità e collegamenti prima di decidere qualsiasi sostituzione. Questa prova
non verifica ripristino di ruoli, configurazioni Supabase, file su Storage o
Drive, né garantisce che una copia reale sia utilizzabile. Non ripristinare o
sostituire il database esistente sulla base di questa sola prova.
