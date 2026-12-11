# Design

## Context

La pagina Edizioni espone creazione, configurazione, attivazione e storico,
ma non cancellazione. Le ricevute registrano un percorso Storage e
facoltativamente un riferimento Drive. L'eliminazione di una singola
ricevuta usa il servizio Storage; il registro delle operazioni esistente e la
relativa pagina di risoluzione sono progettati per l'edizione attiva.

Il database contiene inoltre `log_eventi`: i riferimenti sono generici e
alcuni dettagli possono contenere dati personali. I log senza un collegamento
certo non possono essere attribuiti a un'edizione senza rischiare di
coinvolgerne altre. Non è stato esaminato alcun dato dell'installazione.

## Goals / Non-Goals

**Goals:**

- Coordinare una procedura riprendibile tra database e Storage, con
  protezioni verificabili e messaggi utilizzabili dall'amministratore.
- Conservare i dati dell'edizione nel database se un file fallisce o ha esito
  incerto, anche se file precedenti sono già stati eliminati.

**Non-Goals:**

- Eliminare file Drive, backup, esportazioni, email inviate o effettuare rimborsi.
- Garantire la rimozione di log storici non attribuibili con certezza.
- Dichiarare conformità normativa o proporre una durata di conservazione legale.

## Decisions

### Identità e conferma

Un collegamento nella lista delle sole edizioni chiuse apre un riepilogo
protetto, con identificativo, anno, conteggi e avvisi. La richiesta di
cancellazione identifica l'edizione tramite ID e richiede l'anno digitato.
Il server ricontrolla ruolo attuale, token, stato e anno: l'anno da solo non
identifica l'edizione, perché il modello permette anni duplicati. Un solo
click senza riepilogo è più semplice, ma non offre una conferma adeguata.

### Inventario e isolamento

Prima di qualsiasi chiamata distruttiva, costruire l'insieme dei dati
attribuibili tramite relazioni e identificativi tipizzati, compresi i log
collegati con certezza a nuclei, partecipanti, pagamenti, ricevute, periodi,
tariffe e operazioni dell'edizione. Verificare che i collegamenti siano
coerenti e che nessun percorso appartenga a un'altra edizione. Se l'inventario
è incoerente o ci sono operazioni pertinenti in corso o incerte, fermarsi.
I log non attribuibili non vengono eliminati; comunicarne il limite senza
esporre i loro contenuti. Gli account e le impostazioni condivise restano
invariati.

### Operazione persistente e file uno alla volta

Prima di avviare o riprendere la procedura, prima di ogni cancellazione di
file e prima della finalizzazione, verificare tramite Storage che il bucket
riporti esplicitamente lo stato `DISABLED`. `ENABLED`, `SUSPENDED`, un campo
assente o un errore bloccano la procedura. Secondo la documentazione Supabase,
`DISABLED` indica che il versionamento non è mai stato attivato; non dedurre
questo stato da un dato assente. I controlli non impediscono una modifica
concorrente della configurazione da parte di terzi: l'amministratore deve
mantenerla invariata durante la procedura.

Coordinare i tentativi con uno stato persistente per edizione e per file,
registrato prima di chiamare Storage e aggiornato dopo un esito accertato.
Una sola procedura può operare su un'edizione alla volta. Un'interruzione
dopo l'avvio di una chiamata lascia l'esito incerto: nessun timeout o
riavvio lo trasforma in successo e non si ripete automaticamente.

In caso di errore, fermarsi lasciando intatti i dati applicativi nel database;
i metadati indispensabili alla ripresa possono essere aggiornati. Mostrare
successi, fallimenti e incertezze senza mostrare contenuti o segreti. La
risoluzione è protetta e richiede attestazione dell'amministratore sia
dell'esito sia della conclusione dell'operazione; poi la ripresa è esplicita.
Estendere il meccanismo esistente se adatto oppure usare un registro dedicato:
quello attuale vincola l'avvio e la risoluzione alle edizioni attive.

L'eliminazione Storage e una transazione SQL non sono atomiche insieme.
Un'unica transazione lunga o un ciclo senza stato persistente non permettono
un recupero affidabile dopo un'interruzione. Verificare la semantica delle
risposte del servizio prima di considerare un file assente come confermato:
un errore di configurazione non deve apparire come una cancellazione riuscita.

### Finalizzazione nel database

Solo dopo la conferma di tutti i file, ricontrollare autorizzazione, stato,
inventario e assenza di concorrenza; eliminare in una singola transazione i
dati dell'edizione, i log attribuibili e i metadati della procedura non più
necessari. Un errore SQL annulla la rimozione dei dati applicativi; i file
già cancellati restano tali e lo stato necessario alla ripresa resta
disponibile. Evitare log aggiuntivi con dati personali o percorsi dopo il
completamento. Le altre edizioni non vengono bloccate o modificate oltre
quanto strettamente necessario alla coerenza.

### Specifiche precedenti

La modifica `gestione-edizioni-storico`, già implementata ma non archiviata,
prevede storico in sola lettura e rifiuto delle richieste di modifica dei
dati chiusi. La cancellazione integrale autorizzata è un'eccezione distinta,
non un'apertura alla modifica dei singoli dati storici. Prima
dell'archiviazione occorre riconciliare esplicitamente le specifiche,
chiedendo conferma all'utente; non sincronizzarle o archiviarle
automaticamente.

## Risks / Trade-offs

- [File già rimossi prima di un errore] → Conservare i dati, mostrare
  l'esito parziale e guidare la verifica; nessun ripristino automatico.
- [Operazione esterna incerta o processo interrotto] → Stato persistente,
  nessuna ripetizione automatica e attestazione prima della ripresa.
- [Log non attribuibili] → Non cancellarli alla cieca e avvertire che
  potrebbero restare; evitare affermazioni di cancellazione completa ovunque.
- [Riferimenti Drive eliminati dal database] → Avviso prima della conferma;
  l'utente ha scelto di ritrovare autonomamente i file su Drive.
- [Effetti su edizioni diverse] → Inventario per ID e relazioni, controlli
  di coerenza e test con almeno due edizioni e identificativi sovrapposti
  tra tipi di oggetto.
- [Backup e copie esterne] → Sono esclusi e richiedono gestione separata.
- [Versionamento Storage attivo, sospeso o sconosciuto] → Bloccare e segnalare;
  cambiamenti concorrenti della configurazione non sono impediti dall'app.

## Migration Plan

Preparare eventuali modifiche di schema e relative istruzioni senza eseguirle
su servizi reali. Verificare dapprima il percorso completo con dati inventati,
database e servizi isolati; coordinare in seguito schema e distribuzione solo
dopo specifica autorizzazione. Disabilitare o ripristinare il codice non
recupera i dati o i file già cancellati: un eventuale recupero richiede copie
e procedure di ripristino verificate separatamente.
