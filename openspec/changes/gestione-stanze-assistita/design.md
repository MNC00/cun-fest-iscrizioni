# Design

## Context

Per motivazione e perimetro vedere `proposal.md`; i comportamenti sono
definiti dai delta in `specs/`. I nuclei sono associati alle edizioni e
contengono partecipanti con date e note individuali; il sistema permette
anche l'aggiunta di partecipanti a un nucleo. Le note possono contenere
informazioni non pertinenti alle stanze. La ricerca esistente calcola l'età
all'arrivo. L'export pernottanti esistente usa le date come indicatore, non
accerta dove la persona dorma effettivamente.

Lo storico delle edizioni è in sola lettura per gli amministratori. Lo schema
si evolve con script SQL manuali; alcune procedure di cancellazione
coinvolgono anche servizi esterni e non vanno eseguite durante questa change.
La sessione attuale può conservare un ruolo revocato fino al prossimo accesso.

## Goals / Non-Goals

**Goals:**

- Rendere verificabili disponibilità, conflitti, conferme e accessi anche
  con più operatori e in presenza di dati preesistenti incompleti.
- Evitare che la nuova gestione alteri iscrizioni, prezzi o dati di altre
  edizioni e preservare la distinguibilità dei casi non risolti.

**Non-Goals:**

- Risolvere automaticamente tutte le sistemazioni o interpretare le
  preferenze libere mediante classificatori o servizi esterni.
- Introdurre nuovi ruoli, comunicazioni al custode, variazioni tariffarie,
  copie di produzione o esecuzione di migrazioni reali.

## Decisions

### Strutture e assegnazioni per edizione

Associare a un'edizione la configurazione operativa di edifici, piani,
stanze, capienze, zone preferite e indisponibilità; le modifiche a
un'edizione non devono cambiare lo storico. Prevedere identificazioni
univoche nel proprio contesto. Un'eventuale ripresa della configurazione
per una nuova edizione avviene mediante copia esplicita e non modifica
l'origine; le disponibilità devono essere verificate per la nuova edizione.

Rappresentare occupazione e indisponibilità a granularità di notte, con
intervalli nell'interfaccia. Ogni notte ordinaria va dall'arrivo incluso
alla partenza esclusa; una stessa persona può avere stanze diverse in
notti diverse, ma non due stanze nella stessa notte. Il flag dello
smontaggio è un'informazione separata e non estende le assegnazioni del
festival; non cambia la logica tariffaria esistente.

Alternativa scartata: una stanza assegnata all'intero festival. Non
consente riuso fra soggiorni non sovrapposti né cambi stanza.

### Integrità, concorrenza e conflitti

Eseguire creazioni, spostamenti e divisioni richiesti in transazioni
atomiche: verificare edizione, soggiorno, partecipante, notte, stanza,
capienza, disponibilità e conferme all'interno della stessa transazione.
Usare vincoli di unicità per persona/notte e blocchi coordinati sulle
stanze interessate in ordine stabile, includendo configurazione,
indisponibilità e cambio edizione. Il controllo della capienza deve
serializzare anche le richieste per l'ultimo posto; un controllo soltanto
nel browser o prima della transazione non basta.

Una proposta è un'istantanea informativa: alla conferma rivalidare ogni
condizione, inclusa un'eventuale condivisione mista sopravvenuta. Se la
situazione è cambiata, non applicare una parte dell'operazione e spiegare
il conflitto. Le conferme M/F riguardano il contesto mostrato, non
autorizzano silenziosamente altre persone o notti.

Indisponibilità successiva, riduzione di capienza, annullamento o
variazione date non devono cancellare informazioni. Derivare criticità
per persona e notte dai dati correnti e conservarle visibili finché
l'operatore non le risolve. Non considerare regolari le assegnazioni
incoerenti e impedire nuove assegnazioni che peggiorino la situazione.
In caso di segnalazione «dorme altrove» su una persona già assegnata,
mostrare l'incoerenza e richiedere un intervento esplicito, senza
cancellare silenziosamente la vecchia assegnazione.

### Percorso operatore e suggerimenti

Affiancare elenco da sistemare e mappa per notte, con ricerca, filtri,
stato parziale, preferenze e avvisi. Rendere evidenti per primi i nuclei
senza soluzioni complete e, a parità, quelli più vincolati: privilegiare
meno stanze disponibili e maggiore numerosità. Il suggerimento per un
nucleo verifica la capienza dei membri effettivamente presenti in ogni
notte, non assume che le date coincidano.

Per persone di 18–35 anni calcolare l'età all'arrivo usando la logica
esistente e privilegiare le zone impostate quando compatibili con le
altre esigenze; la zona è una preferenza, non un blocco. Non separare
automaticamente un nucleo per raggiungerla. Mostrare le ragioni e i
limiti delle alternative, non attribuire significato automatico al testo
libero e consentire la scelta manuale. Un ordinamento deterministico e
testabile è preferibile a un ottimizzatore globale: resta comprensibile
e non presenta una soluzione come superiore senza dati sufficienti.

Per persone di nuclei diversi mostrare un avviso M/F con conferma esplicita
prima del salvataggio, anche se nella stanza sono presenti altri membri dei
nuclei; il genere non indicato o mancante richiede una valutazione manuale e
non è inferito. Non applicare tale avviso alla sola presenza di M e F
all'interno dello stesso nucleo. La conferma non supera i vincoli di
disponibilità e capienza.

### Iscrizioni, preferenze e dati precedenti

Aggiungere un campo nullable con valori ammessi M, F e non indicato:
nullable distingue un dato pregresso mancante da una scelta esplicita.
Richiedere una delle tre opzioni per ogni nuovo partecipante nei moduli
e sul server, incluse le estensioni, ma non obbligare a completare il
dato pregresso nella modifica operatore. Validare l'intero invio prima
di salvare nuclei o partecipanti.

Conservare separatamente il testo facoltativo personale e le richieste
comuni del nucleo; una nuova richiesta comune nelle estensioni viene
aggiunta e non sostituisce le precedenti. L'interfaccia pubblica non deve
esporre le preferenze già raccolte solo perché si conosce l'email del
nucleo. Mostrare note precedenti e preferenze agli operatori autorizzati
per la valutazione, senza copiare automaticamente le note nel nuovo campo.

Alternativa scartata: usare il nome per inferire il genere o interpretare
in automatico le note, perché produrrebbe classificazioni non affidabili.

### Autorizzazione, esportazioni e riservatezza

Centralizzare controlli distinti di consultazione, assegnazione e
configurazione; inizialmente associare i primi due agli operatori attivi
e il terzo agli amministratori attivi. Verificare ruolo attuale e
appartenenza all'edizione sul server per ogni richiesta, incluse quelle
dirette, e proteggere le scritture dalle richieste da altri siti.

Per stampa e file riutilizzare l'approccio dell'export Excel esistente,
generando il file in memoria e trattando i testi come testo, non formule.
Le date esportate identificano l'intervallo in cui la persona occupa
quella stanza; un cambio stanza comporta righe distinte. Prima del
download segnalare eventuali conflitti e il fatto che la copia può
diventare obsoleta; non presentare una sistemazione incoerente come
confermata. Non includere genere, note o preferenze.

Limitare dettagli e accesso ai dati necessari, evitare testo libero e
dati personali nei log e non inviare informazioni a servizi esterni.
Le note preesistenti possono contenere informazioni alimentari o altre
informazioni sensibili: la loro consultazione deve restare intenzionale
e non comparire automaticamente in stampa o export.

### Ciclo di vita delle edizioni

Coordinare le scritture delle stanze con l'attivazione dell'edizione e
mantenere i dati della chiusura isolati e immutabili. L'accesso storico,
se esposto, segue le regole amministrative di sola lettura già esistenti.
Integrare inventario e cancellazione esplicita delle edizioni chiuse con
i nuovi dati attribuibili, senza toccare altre edizioni o configurazioni
copiate. Le copie scaricate non sono cancellabili dall'app.

## Risks / Trade-offs

- [Preferenze e note incomplete o ambigue] → Mostrare il testo autorizzato
  e lasciare la valutazione agli operatori; nessuna garanzia automatica.
- [Conflitti sopravvenuti] → Mantenere visibili assegnazioni e notti
  interessate; rivalidare transazionalmente ogni conferma.
- [Dati personali in file o log] → Esportazione minima, testi trattati
  come tali, nessuna copia server persistente e log senza contenuti liberi.
- [Incompatibilità dei client di iscrizione] → Coordinare l'introduzione
  del campo obbligatorio per i nuovi invii; mantenere i dati precedenti nulli.
- [SQLite non riproduce PostgreSQL] → Separare prove isolate funzionali e
  prove di concorrenza PostgreSQL; non dichiarare queste ultime verificate
  se manca un database di prova effettivamente isolato.

## Migration Plan

Preparare script non distruttivi per campi nullable e nuove strutture,
senza attribuire valori predefiniti alle persone già registrate.
Documentare ordine di applicazione, compatibilità fra codice e schema,
verifiche e ripristino; provare solo con dati inventati e ambienti isolati.
Una migrazione reale, il ripristino, il deploy e le modifiche a servizi
esterni richiedono approvazione separata. Il ripristino del codice non
deve essere presentato come recupero automatico di dati o file esportati.
