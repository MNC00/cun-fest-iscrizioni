# Design

## Context

Vedere `proposal.md` e la specifica delta per motivazione e comportamenti. L'interfaccia attuale mostra nella stessa pagina mappa, nuclei e moduli individuali; la configurazione espande moduli per ogni edificio, piano e stanza. Le strutture sono associate all'edizione e i nomi delle stanze sono univoci nel piano. La disponibilità è calcolata per notte e le assegnazioni sono rivalidate sul server.

Il sistema è un'applicazione server-rendered con template, JavaScript e database relazionale. La configurazione è riservata agli amministratori; la consultazione e le assegnazioni agli operatori attivi. Le note possono contenere dati non necessari alla sintesi.

## Goals / Non-Goals

**Goals:**

- Adattare i percorsi a un'organizzazione mentale per edificio e rendere efficienti inserimento, consultazione e assegnazione su schermi diversi.
- Mantenere i controlli server esistenti, evitare copie distruttive e rendere verificabile la disponibilità degli edifici copiati.

**Non-Goals:**

- Assegnazioni completamente automatiche, interpretazione automatica delle preferenze, nuovi ruoli o comunicazioni al custode.
- Copiare persone, assegnazioni o indisponibilità dall'edizione precedente; modificare lo storico o le regole di iscrizione.
- Distribuire, migrare dati reali o cambiare servizi esterni senza autorizzazione separata.

## Decisions

### Navigazione per edificio e tabelle progressive

Separare sintesi, dettaglio edificio, persone da sistemare e configurazione. La sintesi confronta edifici e notti; il dettaglio raggruppa le stanze per piano e consente di aprire gli occupanti e le azioni soltanto per la stanza selezionata. La lista trasversale di persone e nuclei offre ricerca, notti mancanti, criticità e proposte, mantenendo le preferenze accessibili intenzionalmente. Fornire collegamenti di ritorno e conservare, dove possibile, filtri e contesto.

Calcolare per ogni notte occupanti, capacità effettivamente disponibile e conflitti dai dati correnti; una stanza indisponibile ma occupata resta un'anomalia visibile. Contare una persona con più notti mancanti una sola volta, usando le regole esistenti per persone annullate, date incoerenti e chi dorme altrove; mostrare separatamente i casi da verificare che non sono calcolabili.

Per schermi stretti prevedere colonne delle notti scorribili mantenendo riconoscibile la prima colonna, dettagli separati e comandi raggiungibili anche da tastiera. Usare testo oltre al colore. Prototipare e verificare su dimensioni rappresentative con dati inventati prima dell'implementazione definitiva.

Alternativa scartata: un'unica pagina con tutti i moduli aperti; aumenta lunghezza e perdita di contesto. Una sola vista per notte riduce la larghezza, ma non soddisfa la preferenza per il confronto tabellare.

### Due accessi, una sola operazione di assegnazione

Dal dettaglio stanza cercare persone o nuclei e scegliere le notti pertinenti; dal dettaglio persona o nucleo presentare le proposte e la scelta manuale. Entrambi i percorsi producono la stessa richiesta di assegnazione e usano i controlli transazionali esistenti, inclusi capienza, indisponibilità, appartenenza all'edizione, sovrapposizioni e conferma delle condivisioni. Mostrare prima del salvataggio persone, stanza e notti; al conflitto ricaricare i dati senza presentare la richiesta come riuscita.

Alternativa scartata: implementare regole indipendenti nei due percorsi o nel solo browser; potrebbero divergere e aggirare i controlli.

### Configurazione e creazione multipla

Associare la configurazione al contesto di un edificio e piano. L'amministratore prepara gruppi di quantità e capienza, specifica la numerazione per il piano e può correggere ciascun nome e capienza nell'anteprima. Rilevare conflitti nell'anteprima e rivalidare sul server; creare tutte le stanze confermate in un'unica transazione o nessuna. Mantenere la creazione e modifica singole e le indisponibilità per edificio, piano, stanza e notte.

Limitare una singola operazione a 500 stanze, come concordato, verificando il limite prima di generare l'anteprima e anche sul server; operazioni successive restano possibili.

Alternativa scartata: generare solo intervalli numerici rigidi, che non coprono i nomi propri e le diverse capienze presenti nello stesso piano.

### Copia isolata e verifica per edificio

Mostrare un'anteprima con edifici da aggiungere e quelli già presenti, quindi copiare esplicitamente quelli mancanti senza sovrascrivere. Copiare gerarchia, nomi, capienze e zone giovani; escludere flag e intervalli di indisponibilità e tutte le assegnazioni. Una copia è atomica, non altera l'origine e controlla contemporaneamente edizione attiva, autorizzazioni e conflitti.

Registrare in modo persistente, per ogni edificio copiato della nuova edizione, lo stato «da verificare». Prima di confermare la verifica l'amministratore può registrare le nuove indisponibilità. Solo la conferma esplicita per quel singolo edificio abilita le assegnazioni alle sue stanze; i controlli sono sul server e condivisi anche da suggerimenti e richieste dirette. Serializzare verifica e assegnazione rispetto alle altre scritture pertinenti, rivalidando in transazione. Lo stato non deve cambiare automaticamente per gli edifici preesistenti: evitare blocchi retroattivi delle assegnazioni già operative.

Questo richiede probabilmente un'estensione persistente dello schema; preparare una migrazione compatibile con i dati preesistenti e verificare la strategia di rilascio. Il valore per gli edifici esistenti deve preservarne il comportamento, senza affermare che il custode li abbia verificati.

Alternativa scartata: copiare le vecchie indisponibilità, che potrebbero essere obsolete; consentire assegnazioni con solo un avviso non rispetta la decisione sul blocco.

## Risks / Trade-offs

- [Molte notti e stanze rendono le tabelle ampie] → Scorrimento accessibile, intestazioni riconoscibili e prove con schermi piccoli e struttura rappresentativa.
- [Disponibilità non ancora accertata confusa con disponibilità effettiva] → Stato «da verificare» distinto, blocco server e nessuna rappresentazione come disponibilità confermata.
- [Due operatori assegnano l'ultimo posto o cambiano dati contemporaneamente] → Riutilizzare blocchi, transazioni e rivalidazione; provare la concorrenza su PostgreSQL isolato.
- [Duplicati o conflitti durante creazione e copia] → Anteprima, validazione server, vincoli esistenti e transazioni atomiche; nessuna sovrascrittura implicita.
- [Nuove viste espongono note personali] → Sintesi minimizzata, dettagli intenzionali, autorizzazioni attuali e dati inventati nelle prove.

## Migration Plan

Progettare e provare su database isolato con dati inventati eventuale migrazione dello stato di verifica, compatibilità con edifici esistenti e ordine di aggiornamento di schema e codice. Documentare backup, verifiche e percorso di ripristino senza assumere che il rollback del codice ripristini automaticamente i dati. Migrazione reale, rilascio, aggiornamento delle specifiche principali e servizi esterni richiedono conferme separate.
