# Spec Delta

## Purpose

Aiutare gli operatori a organizzare le sistemazioni del festival,
controllando disponibilità e conflitti e mantenendo la decisione umana.

## ADDED Requirements

### Requirement: Accesso alle sistemazioni

Il sistema MUST riservare consultazione e assegnazioni agli operatori
autenticati e la configurazione delle strutture agli amministratori,
verificando autorizzazione e stato dell'operatore sul server.

#### Scenario: Assegnazione operatore
- **WHEN** un operatore attivo accede alla sezione dell'edizione attiva
- **THEN** può consultare e gestire le assegnazioni

#### Scenario: Configurazione non autorizzata
- **WHEN** un operatore non amministratore o un utente anonimo tenta anche direttamente di modificare la configurazione
- **THEN** il sistema rifiuta l'operazione senza apportare modifiche

#### Scenario: Ruolo revocato
- **WHEN** un operatore disattivato o non più amministratore tenta un'azione che richiede il ruolo precedente
- **THEN** il sistema nega l'azione anche se la sessione non è scaduta

### Requirement: Configurazione delle strutture

Il sistema MUST permettere agli amministratori di configurare edifici,
piani e stanze identificabili, con capienza positiva e disponibilità.

#### Scenario: Creazione di una stanza
- **WHEN** un amministratore salva edificio, piano, stanza e capienza valida
- **THEN** la stanza è disponibile nella configurazione dell'edizione selezionata

#### Scenario: Capienza non valida
- **WHEN** la capienza non è un numero intero positivo
- **THEN** il sistema rifiuta il salvataggio e mostra il problema

### Requirement: Disponibilità per notte

Il sistema MUST permettere di dichiarare indisponibili edifici, piani o
stanze per l'intero evento o per intervalli di notti e mostrare la
disponibilità effettiva di ogni stanza per notte.

#### Scenario: Piano indisponibile
- **WHEN** un piano è dichiarato indisponibile per una notte
- **THEN** tutte le sue stanze risultano indisponibili per quella notte

#### Scenario: Intervallo limitato
- **WHEN** una stanza è indisponibile soltanto in alcune notti
- **THEN** le altre notti mantengono la loro disponibilità

### Requirement: Occupazione per notte

Il sistema MUST calcolare i posti liberi per ciascuna notte e impedire
nuove assegnazioni che superino la capienza o usino stanze indisponibili.

#### Scenario: Periodi non sovrapposti
- **WHEN** due gruppi occupano la stessa stanza in notti differenti
- **THEN** le due assegnazioni sono consentite se entrambe rispettano disponibilità e capienza

#### Scenario: Stanza piena
- **WHEN** una nuova assegnazione supererebbe la capienza in almeno una notte
- **THEN** il sistema rifiuta l'assegnazione e indica le notti interessate

#### Scenario: Stanza indisponibile
- **WHEN** una nuova assegnazione include una notte indisponibile
- **THEN** il sistema rifiuta l'assegnazione e segnala il conflitto

### Requirement: Intervalli di assegnazione individuali

Il sistema MUST consentire a un operatore di assegnare una persona a
stanze diverse in intervalli diversi del soggiorno e impedire due
assegnazioni sovrapposte della stessa persona nella stessa notte.

#### Scenario: Cambio stanza
- **WHEN** l'operatore sceglie due stanze per intervalli di notti distinti
- **THEN** entrambe le assegnazioni sono salvate se rispettano gli altri vincoli

#### Scenario: Assegnazione duplicata
- **WHEN** la stessa persona è già assegnata a un'altra stanza per una notte richiesta
- **THEN** il sistema rifiuta la sovrapposizione e segnala la notte

### Requirement: Selezione delle notti del festival

Il sistema MUST usare arrivo incluso e partenza esclusa per le notti
ordinarie e segnalare dati mancanti o incoerenti senza inventare notti.

#### Scenario: Soggiorno ordinario
- **WHEN** una persona arriva lunedì e parte mercoledì
- **THEN** le notti ordinarie sono lunedì e martedì

#### Scenario: Nessuna notte ordinaria
- **WHEN** arrivo e partenza coincidono
- **THEN** la persona non è proposta come pernottante ordinario per quelle date

#### Scenario: Date non determinabili
- **WHEN** le date necessarie mancano o sono incoerenti
- **THEN** il sistema segnala il caso da verificare e non genera assegnazioni supposte

### Requirement: Persone da sistemare e mappa

Il sistema MUST presentare l'elenco delle persone da sistemare e una mappa
delle stanze con occupazione, disponibilità e criticità per notte.

#### Scenario: Consultazione operativa
- **WHEN** un operatore apre l'area stanze
- **THEN** può individuare persone non sistemate, posti liberi e conflitti senza modificare dati

#### Scenario: Soggiorno parzialmente coperto
- **WHEN** una persona ha una stanza solo per alcune notti del soggiorno
- **THEN** il sistema distingue le notti già assegnate da quelle ancora da sistemare

### Requirement: Suggerimenti spiegabili

Il sistema MUST proporre stanze disponibili per la selezione operatore,
spiegare i motivi della proposta e non salvare assegnazioni senza conferma.

#### Scenario: Scelta di una proposta
- **WHEN** l'operatore seleziona una persona o un nucleo da sistemare
- **THEN** il sistema mostra le alternative disponibili e i criteri pertinenti

#### Scenario: Nessuna alternativa
- **WHEN** non esistono stanze adeguate alla selezione e alle notti richieste
- **THEN** il sistema segnala il problema senza presentare una proposta come assegnazione

### Requirement: Priorità ai casi vincolati

Il sistema MUST rendere individuabili prima i casi più difficili da
sistemare, considerando almeno la dimensione del nucleo e la disponibilità
per le notti richieste.

#### Scenario: Nucleo senza stanza adeguata
- **WHEN** un nucleo non trova una stanza capiente e disponibile per le notti richieste
- **THEN** compare fra i casi che richiedono attenzione

### Requirement: Nucleo insieme

Il sistema MUST considerare insieme i membri di un nucleo nelle proposte
per le notti condivise e non dividerli automaticamente.

#### Scenario: Stanza adatta
- **WHEN** una stanza è disponibile e capiente per i membri presenti nelle stesse notti
- **THEN** il sistema può proporla per il nucleo

#### Scenario: Nessuna stanza adatta
- **WHEN** nessuna stanza può ospitare insieme il nucleo nelle notti richieste
- **THEN** il sistema segnala il problema e lascia all'operatore l'eventuale divisione manuale

### Requirement: Zone giovani preferite

Il sistema MUST favorire le zone configurate per le persone di 18–35 anni
senza renderle obbligatorie e senza separare automaticamente i nuclei.

#### Scenario: Zona preferita disponibile
- **WHEN** una persona della fascia ha una stanza adatta nella zona preferita
- **THEN** il sistema privilegia tale alternativa nelle proposte

#### Scenario: Zona preferita non disponibile
- **WHEN** non esiste una soluzione adatta nella zona preferita
- **THEN** il sistema può mostrare alternative spiegando che sono fuori zona

#### Scenario: Età non disponibile
- **WHEN** non è possibile calcolare l'età alla data di arrivo
- **THEN** il sistema segnala il dato non disponibile e non attribuisce una fascia

### Requirement: Avviso per condivisione mista

Il sistema MUST segnalare una stanza condivisa nelle stesse notti da
persone di nuclei diversi con indicazioni M e F, anche in presenza di altri
familiari, e richiedere conferma esplicita dell'operatore prima di salvare
l'eccezione.

#### Scenario: Condivisione mista
- **WHEN** un'assegnazione produce una condivisione M/F fra persone di nuclei diversi
- **THEN** il sistema mostra l'avviso e salva solo dopo conferma esplicita

#### Scenario: Nucleo insieme
- **WHEN** le persone M e F appartengono allo stesso nucleo
- **THEN** la sola differenza M/F nel nucleo non richiede la conferma per nuclei diversi

#### Scenario: Familiari e altri nuclei
- **WHEN** una persona condivide una stanza con una persona di un altro nucleo di indicazione M/F diversa, anche insieme ad altri familiari
- **THEN** il sistema richiede la conferma esplicita prima del salvataggio

#### Scenario: Dato non indicato o mancante
- **WHEN** il dato di una persona è «Preferisco non indicarlo» o non disponibile
- **THEN** il sistema non lo deduce e segnala che l'operatore deve valutare la condivisione

### Requirement: Indisponibilità successiva

Il sistema MUST registrare una nuova indisponibilità anche se esistono
assegnazioni coinvolte, conservandole e segnalando le notti da ricollocare.

#### Scenario: Stanza ritirata dal custode
- **WHEN** una stanza assegnata diventa indisponibile per una o più notti
- **THEN** le assegnazioni coinvolte restano visibili come da ricollocare senza spostamenti automatici

#### Scenario: Risoluzione
- **WHEN** l'operatore ricolloca le persone interessate in stanze disponibili
- **THEN** il sistema aggiorna le criticità in base alle notti effettivamente risolte

### Requirement: Variazioni delle iscrizioni

Il sistema MUST segnalare le assegnazioni interessate da annullamenti o
cambi delle date di soggiorno e non considerarle automaticamente risolte.

#### Scenario: Cambio di date
- **WHEN** cambiano le date di una persona già assegnata
- **THEN** il sistema evidenzia notti non più coerenti e nuove notti eventualmente da sistemare

#### Scenario: Iscrizione annullata
- **WHEN** viene annullata un'iscrizione già assegnata
- **THEN** l'operatore vede il caso da verificare e il sistema non lo presenta come assegnazione regolare

### Requirement: Pernottamento fuori struttura

Il sistema MUST consentire all'operatore di indicare che una persona
dorme altrove, escludendola dalle persone da sistemare nella struttura.

#### Scenario: Persona segnalata fuori struttura
- **WHEN** l'operatore registra che una persona dorme altrove
- **THEN** il sistema la distingue dalle persone da sistemare senza cambiare automaticamente l'iscrizione

### Requirement: Notte dello smontaggio

Il sistema MUST distinguere la richiesta di pernottamento per lo
smontaggio dalle assegnazioni ordinarie del festival.

#### Scenario: Richiesta di pernottamento aggiuntivo
- **WHEN** una persona ha richiesto il pernottamento per lo smontaggio
- **THEN** il sistema segnala che la sistemazione va concordata separatamente e non la assegna automaticamente alla stanza del festival

### Requirement: Esportazione essenziale

Il sistema MUST offrire agli operatori autorizzati una vista stampabile
e un file scaricabile con edificio, piano, stanza, nomi e date di soggiorno.

#### Scenario: Riepilogo delle assegnazioni
- **WHEN** un operatore genera il riepilogo delle sistemazioni
- **THEN** vede esclusivamente i campi previsti e un avviso che la copia può diventare non aggiornata

#### Scenario: Preferenze e dati di genere
- **WHEN** il riepilogo viene stampato o scaricato
- **THEN** non include note, preferenze o genere dei partecipanti

### Requirement: Isolamento e concorrenza

Il sistema MUST isolare le sistemazioni per edizione e applicare i
controlli di capienza e assegnazione anche a richieste concorrenti.

#### Scenario: Assegnazioni concorrenti
- **WHEN** due operatori tentano contemporaneamente di occupare l'ultimo posto nella stessa notte
- **THEN** al massimo una richiesta riesce e l'altra riceve un errore esplicito

#### Scenario: Edizione diversa
- **WHEN** una richiesta usa una stanza o una persona appartenente a un'altra edizione
- **THEN** il sistema rifiuta l'operazione senza mescolare i dati
