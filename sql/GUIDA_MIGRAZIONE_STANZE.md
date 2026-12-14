# Preparazione della migrazione stanze

## Stato e verifiche

Prima di distribuire la funzionalità in un ambiente, verificare i prerequisiti
e ottenere la conferma dell'utente per la migrazione e la distribuzione.

Il corpo di `alter_gestione_stanze.sql` è stato verificato su PostgreSQL
tramite `test_gestione_stanze.sql`: lo script di prova crea un proprio
schema con dati inventati e annulla automaticamente ogni modifica. È una
prova su uno schema temporaneo, non una verifica del database dell'app. La
prova è stata eseguita dall'utente sul servizio di sviluppo condiviso.
Successivamente il file completo, incluso il `COMMIT`, è stato verificato su
PostgreSQL 17 locale con uno schema minimale e dati inventati; questa prova
non garantisce la compatibilità con un database esistente.

## Prerequisiti e compatibilità

- Verificare insieme all'utente ambiente, destinatario, stato del database
  e procedura di ripristino prima di qualunque modifica effettiva.
- Il database deve contenere lo schema con `edizioni`, `famiglie` e
  `partecipanti` nel namespace `public`, con le relative chiavi.
- La migrazione aggiunge campi e tabelle; non assegna un genere ai
  partecipanti precedenti. Il valore `NULL` resta distinto da
  `non_indicato`, scelto esplicitamente.
- Lo script è transazionale e non è idempotente: se una colonna o una
  tabella esiste già, l'esecuzione fallisce. Non rieseguirlo senza
  accertare prima lo stato; una migrazione precedente parziale richiede
  una verifica specifica.
- La versione nuova del codice legge i nuovi campi: non avviarla prima
  che lo schema corrispondente sia disponibile. Una versione precedente
  del codice ignora i nuovi campi, ma non offre le nuove funzionalità.
- La prova su schema temporaneo non verifica condizioni operative, carico,
  dati reali, autorizzazioni della configurazione finale o concorrenza.
- L'inventario della cancellazione delle edizioni include i nuovi dati. Una
  procedura di cancellazione preparata con il codice precedente può quindi
  risultare bloccata dal controllo dell'impronta: va verificata e gestita
  esplicitamente, senza tentare cancellazioni o ripristini automatici.

## Prova SQL limitata dei blocchi concorrenti

Questa prova verifica soltanto che due sessioni PostgreSQL serializzino il
blocco della stessa edizione di prova e che la seconda veda l'occupazione
salvata dalla prima. Non esegue il codice Python dell'app, non verifica
l'effettivo rifiuto di un'assegnazione nell'app e non verifica i token di
conferma: non sostituisce le prove concorrenti end-to-end.

Solo dopo aver confermato un database di sviluppo isolato e privo di dati
reali, e aver autorizzato esplicitamente la creazione dello schema:

1. Eseguire tutto `test_concorrenza_stanze_prepara.sql`. Crea lo schema
   persistente `cun_test_concorrenza_stanze` con sole tabelle e dati inventati;
   se esiste già, lo script fallisce senza modificarlo.
2. Aprire due finestre SQL indipendenti sullo stesso database. Eseguire tutto
   `test_concorrenza_stanze_operatore_a.sql` nella prima; appena avviato,
   eseguire tutto `test_concorrenza_stanze_operatore_b.sql` nella seconda.
   La prima trattiene il blocco per 30 secondi. Non attendere che finisca A
   prima di avviare B e non avviare A una seconda volta.
3. La seconda deve mostrare `attesa_secondi` di almeno 2 secondi e i valori
   `true` per `ultimo_posto_occupato` e `condivisione_da_confermare`. Se le
   query non si sovrappongono o compare un errore, la prova non è superata:
   non ritentare né cancellare lo schema senza concordare come procedere.

Lo schema di prova rimane nel database dopo l'esecuzione; la sua eventuale
rimozione richiede una conferma separata. Non eseguire questi script sul
database dell'app o in produzione e non condividere credenziali o dati reali.
In caso di errore, `test_concorrenza_stanze_diagnosi.sql` legge esclusivamente
conteggi nello schema di prova e non modifica dati. Il reset separato
`test_concorrenza_stanze_reset.sql` cancella esclusivamente assegnazioni ed
esiti fittizi dopo controlli di integrità; richiede una richiesta esplicita
e un database di sviluppo isolato. Non elimina lo schema. Non rilanciare gli
script di scrittura o il reset senza concordare il seguito.

**Esito della prova SQL:** dopo un reset richiesto dall'utente, A è riuscito;
B ha segnalato un'attesa insufficiente. L'utente riferisce che l'editor SQL
consente una sola query alla volta: quella prova non ha dimostrato la
concorrenza. Lo schema di prova e i suoi dati fittizi non sono stati rimossi;
la loro eventuale cancellazione richiede conferma.

Successivamente le funzioni dell'app sono state verificate con transazioni
concorrenti su un PostgreSQL 16 locale temporaneo, con soli dati inventati:
vedere `browser-tests/README.md` per comandi, risultati e limiti. Questo non
verifica la configurazione o i dati del database online.

## Sequenza prevista

1. Terminare e verificare la funzionalità con dati inventati, incluse le
   prove pertinenti su PostgreSQL e le verifiche di concorrenza.
2. Esaminare lo script e confermare con l'utente il database destinatario,
   la finestra operativa e una procedura di ripristino già verificata.
3. Solo dopo l'autorizzazione, l'operatore può eseguire il file completo
   `alter_gestione_stanze.sql` nella sessione SQL del database concordato.
   Gli errori devono essere comunicati prima di riprovare.
4. Verificare l'esito prima di distribuire o avviare il nuovo codice;
   la distribuzione richiede una conferma separata.

## Ripristino

Il ripristino deve essere pianificato e verificato per l'ambiente concreto
prima della migrazione. Non esiste uno script automatico di eliminazione
dei nuovi dati: un ripristino dello schema o di una copia dei dati può
comportare perdita di modifiche successive e richiede una decisione
esplicita dell'utente. Il solo ritorno al codice precedente non ripristina
il database e non recupera eventuali informazioni perse.

Non leggere o trasferire copie dei dati, ricevute o credenziali durante
queste verifiche. La gestione di copie e ripristini spetta all'utente
secondo la procedura concordata.
