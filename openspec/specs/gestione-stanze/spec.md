# Gestione stanze

## Purpose

Aiutare gli operatori a organizzare le sistemazioni del festival,
controllando disponibilità e conflitti e mantenendo la decisione umana.

## Requirements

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

### Requirement: Sintesi tabellare delle sistemazioni

Il sistema MUST offrire una sintesi tabellare per edificio e notte con occupazione, capacità disponibile, criticità e numero di persone con almeno una notte ancora da sistemare.

#### Scenario: Occupazione diversa per notte
- **WHEN** la disponibilità o l'occupazione di un edificio varia durante il festival
- **THEN** la sintesi mostra i valori pertinenti per ciascuna notte e distingue i posti indisponibili da quelli liberi

#### Scenario: Persona parzialmente sistemata
- **WHEN** una persona ha più notti mancanti o solo parte del soggiorno assegnata
- **THEN** viene conteggiata una sola volta tra le persone ancora da sistemare e l'operatore può consultare le notti mancanti

#### Scenario: Assegnazioni in una stanza indisponibile
- **WHEN** una stanza occupata diventa indisponibile
- **THEN** la sintesi rende riconoscibile la criticità e non presenta gli occupanti come posti disponibili

### Requirement: Consultazione tabellare per edificio

Il sistema MUST permettere agli operatori autorizzati di aprire una pagina per edificio con stanze raggruppate per piano e occupazione e disponibilità per notte.

#### Scenario: Dettaglio di una stanza
- **WHEN** l'operatore seleziona una stanza nella pagina dell'edificio
- **THEN** può consultare occupanti, notti, criticità e azioni disponibili senza aprire i dettagli di tutte le altre stanze

#### Scenario: Navigazione contestuale
- **WHEN** l'operatore passa dalla sintesi a un edificio
- **THEN** può riconoscere edificio e piano consultati e tornare alla sintesi

### Requirement: Accesso alle persone da sistemare

Il sistema MUST offrire una lista tabellare consultabile e ricercabile delle persone o dei nuclei con notti mancanti o criticità, con accesso ai dettagli e alle proposte.

#### Scenario: Nucleo con esigenze diverse
- **WHEN** i membri di un nucleo hanno notti mancanti differenti
- **THEN** il dettaglio distingue persone e notti da sistemare senza assumere soggiorni identici

#### Scenario: Preferenze riservate
- **WHEN** l'operatore consulta la lista sintetica
- **THEN** le note e le preferenze non sono esposte automaticamente e restano accessibili intenzionalmente agli autorizzati

### Requirement: Assegnazione da stanza e da persona

Il sistema MUST consentire agli operatori autorizzati di avviare un'assegnazione sia dal dettaglio di una stanza sia dalla persona o dal nucleo, mostrando le notti coinvolte prima della conferma.

#### Scenario: Percorsi equivalenti
- **WHEN** l'operatore avvia la stessa assegnazione da uno dei due percorsi
- **THEN** il sistema applica gli stessi controlli di autorizzazione, soggiorno, disponibilità, capienza, concorrenza e conferma delle eccezioni

#### Scenario: Situazione cambiata
- **WHEN** disponibilità o assegnazioni cambiano prima della conferma
- **THEN** il sistema rivalida la richiesta, segnala il conflitto e non salva parzialmente

### Requirement: Creazione multipla di stanze per piano

Il sistema MUST permettere agli amministratori di preparare più stanze di un piano tramite gruppi di quantità e capienza, con numerazione configurabile per piano e anteprima modificabile prima del salvataggio.

#### Scenario: Gruppi con capienze diverse
- **WHEN** l'amministratore prepara per uno stesso piano gruppi con capienze differenti
- **THEN** l'anteprima elenca ogni stanza con nome e capienza e mostra i totali prima della conferma

#### Scenario: Nomi personalizzati
- **WHEN** l'amministratore modifica nell'anteprima il nome numerico generato per una stanza
- **THEN** può assegnarle un nome specifico senza cambiare automaticamente i nomi delle altre

#### Scenario: Duplicato o dato non valido
- **WHEN** l'anteprima contiene un nome già usato nello stesso piano, un duplicato interno o una capienza non valida
- **THEN** il sistema segnala il problema e non crea solo una parte delle stanze

#### Scenario: Limite di una creazione multipla
- **WHEN** l'amministratore prepara o invia più di 500 stanze in una sola operazione
- **THEN** il sistema rifiuta l'operazione e segnala il limite, consentendo successive operazioni distinte

### Requirement: Copia delle strutture tra edizioni

Il sistema MUST consentire a un amministratore di copiare gli edifici mancanti da una precedente edizione in quella attiva, senza modificare edifici già presenti e senza copiare assegnazioni o indisponibilità.

#### Scenario: Edifici già presenti
- **WHEN** l'edizione attiva contiene già un edificio corrispondente a uno dell'origine
- **THEN** il sistema non lo sovrascrive e mostra quali edifici saranno aggiunti o esclusi prima della conferma

#### Scenario: Contenuto della copia
- **WHEN** viene confermata la copia di un edificio mancante
- **THEN** sono copiati i suoi piani, nomi, stanze, capienze e impostazioni di zona giovani, senza copiare indisponibilità annuali o per notte né assegnazioni di persone

#### Scenario: Copia non riuscita
- **WHEN** la copia non supera i controlli o si verifica un errore
- **THEN** il sistema segnala l'errore e non lascia una copia parziale

### Requirement: Verifica delle disponibilità degli edifici copiati

Il sistema MUST contrassegnare ogni edificio copiato come da verificare e impedire nuove assegnazioni alle sue stanze finché un amministratore non conferma esplicitamente la verifica delle disponibilità per quell'edizione.

#### Scenario: Blocco prima della verifica
- **WHEN** un operatore tenta un'assegnazione in un edificio copiato non verificato
- **THEN** il sistema la rifiuta anche tramite richiesta diretta e indica che la verifica è necessaria

#### Scenario: Verifica edificio per edificio
- **WHEN** un amministratore conferma la verifica di un edificio copiato
- **THEN** quell'edificio diventa utilizzabile per assegnazioni che rispettano gli altri vincoli, senza sbloccare gli altri edifici non verificati

#### Scenario: Consultazione e configurazione durante la verifica
- **WHEN** un edificio copiato è ancora da verificare
- **THEN** gli autorizzati possono consultarlo e l'amministratore può registrare le indisponibilità prima della conferma

### Requirement: Tabelle utilizzabili su dispositivi diversi

Il sistema MUST rendere consultabili tabelle, dettagli e operazioni su computer, tablet e telefono senza dipendere esclusivamente dal colore per trasmettere stati o criticità.

#### Scenario: Tabella più larga dello schermo
- **WHEN** una tabella con le notti non entra nello schermo
- **THEN** l'operatore può raggiungere tutte le colonne mantenendo riconoscibile l'edificio o la stanza della riga

#### Scenario: Stato di una stanza
- **WHEN** una stanza è indisponibile, da verificare o presenta un conflitto
- **THEN** lo stato è riconoscibile anche tramite testo o un'alternativa non basata solo sul colore
