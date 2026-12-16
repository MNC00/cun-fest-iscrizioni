# Design

## Context

Vedere `proposal.md` per motivazioni e ambito.

Stato osservato:

- `templates/configurazione_stanze.html` espone indisponibilita globali nei form della struttura e intervalli nei dettagli di ogni stanza. La route `salva_indisponibilita_stanze` gestisce un solo oggetto per richiesta.
- `Stanza.indisponibile` rappresenta il blocco generale; `IndisponibilitaStanze` contiene blocchi per notte anche di piano ed edificio. `stanza_disponibile` considera anche la verifica dell'edificio.
- `edizioni_crea_bozza` crea una bozza vuota. `edizioni_pagina` carica solo periodi e tariffe; ogni modulo in `templates/edizioni.html` invia una richiesta distinta seguita da redirect.
- `edizioni_salva_periodo` e `edizioni_salva_tariffa` esistono gia e applicano validazioni e commit separati.
- La copia attuale ammette una precedente edizione chiusa come fonte e l'edizione attiva come destinazione; pretende tutti gli edifici mancanti, non un sottoinsieme.
- `_bozza_modificabile` e `_edizione_stanze_scrittura` offrono i controlli di stato con blocchi transazionali. L'attivazione cambia lo stato delle edizioni senza copiare strutture.
- La capability `gestione-edizioni` esiste negli artefatti della change precedente ma non nelle specifiche principali. Non sincronizzare o riscrivere quella change come effetto collaterale.

## Goals / Non-Goals

**Goals:**

- Riutilizzare i modelli di disponibilita esistenti senza introdurre una seconda fonte della disponibilita.
- Condividere validazioni e operazioni prive di commit tra percorsi singoli e multipli.
- Separare operazioni strutturali, salvataggi della configurazione e attivazione.

**Non-Goals:**

- Selezione trascinando nella griglia, modifica al clic sulle celle, librerie calendario o nuove dipendenze.
- Gestione completa delle strutture di una bozza, rimozione di edifici gia copiati, sincronizzazione continua con l'origine.
- Cambi ai calcoli tariffari, alle iscrizioni, ai permessi o alle condizioni di attivazione.
- Salvataggio delle modifiche pendenti attraverso chiusura del browser o interruzione del dispositivo; niente dati personali in memoria persistente del browser.

## Decisions

### Vista amministrativa delle disponibilita

Integrare un accesso evidente dalla configurazione e dall'edificio verso una vista dedicata con selezione edificio/piano. Riutilizzare ordinamento dei piani e calcolo delle occupazioni, evitando query per singola cella. Righe selezionabili tramite checkbox, seleziona tutte nel piano visualizzato, conteggio selezione e barra comandi con ambito e azione.

La griglia e consultabile, con colonna stanza riconoscibile e scorrimento orizzontale su schermi piccoli. Testo e legenda distinguono blocco stanza, piano, edificio, verifica richiesta e occupazione. Non mostrare note o preferenze personali. Conservare il contesto dopo il salvataggio.

Alternativa scartata: continuare ad aprire i dettagli di ogni stanza; non riduce i passaggi.

### Operazioni multiple e semantica dei blocchi

Usare una richiesta tipizzata con piano, ID delle stanze, azione, ambito e date se necessarie. Validare l'intera selezione nel piano e nell'edizione attiva e applicare tutte le modifiche con un solo commit, coordinato con i blocchi di edizione gia usati.

- Intero evento, applica: impostare il flag generale delle stanze selezionate; non dipendere dalle date.
- Intero evento, rimuovi: azzerare il flag ed eliminare tutti i blocchi per notte propri delle stanze selezionate.
- Intervallo, applica/rimuovi: modificare solo i blocchi propri per notte con estremi inclusi, come nel percorso attuale, senza alterare flag generali.
- Non rimuovere blocchi di piano, edificio o verifica. Indicare esplicitamente quando rimane un blocco e la disponibilita effettiva non cambia.
- Nessuna modifica alle assegnazioni; evidenziare occupazione coinvolta e conflitti.

Le date ammesse mantengono i limiti gia applicati dall'edizione; non ridefinire in questa change notti ordinarie o smontaggio. Se i periodi non sono configurati, disabilitare intervalli e griglia con spiegazione; i flag generali restano utilizzabili.

Estrarre la mutazione dell'intervallo in un helper senza commit riutilizzabile dalla route singola e da quella multipla. Preservare i form esistenti.

Alternativa scartata: inviare una richiesta per stanza; causerebbe successi parziali e piu latenza.

### Copia in bozza esplicita e indipendente

Nella bozza mostrare due insiemi distinti: strutture gia presenti e candidati dell'edizione attualmente attiva. Le checkbox dei candidati partono non selezionate. Mostrare piani, stanze e posti per edificio; disabilitare candidati gia presenti per nome senza sovrascriverli.

La copia ha un comando proprio, non incluso in Salva tutto. Estrarre dalla copia esistente un helper strutturale privo di commit; lasciare al percorso attuale le sue precondizioni e aggiungere un percorso destinato esclusivamente alla bozza che accetta il sottoinsieme scelto.

Rivalidare stato della fonte, stato della destinazione e ID selezionati nella stessa transazione; usare un ordine coerente dei blocchi tra origine e destinazione, compatibile con l'attivazione, per evitare deadlock. Copiare nomi, capienze e zone giovani; azzerare indisponibilita e imporre `richiede_verifica=True`. Rifiutare selezioni vuote, duplicati e conflitti senza copia parziale.

Non inventare una provenienza persistente: il riepilogo della bozza mostra gli edifici effettivamente presenti, non attribuisce una fonte storica non registrata. Mostrare lo stesso riepilogo prima dell'attivazione. Nessuna nuova condizione bloccante per attivare.

Alternativa scartata: copiare tutto alla creazione della bozza; contraddice la scelta esplicita concordata.

### Salvataggi mirati senza navigazione e salvataggio globale atomico

Mantenere i form di date e tariffe e renderne chiaro l'ambito, ad esempio Salva date CUN Fest. Intercettare i salvataggi con JavaScript dedicato e mostrare esito vicino alla sezione senza ricaricare la pagina. Aggiornare solo la sezione salvata, inclusi ID e stato iniziale di una nuova tariffa creata, senza sovrascrivere gli altri input. Evidenziare le sezioni ancora modificate.

Aggiungere un endpoint globale tipizzato con tutti i periodi e le tariffe della pagina. Estrarre validazione e mutazione dalle route esistenti in helper condivisi senza commit; validare tutto prima di mutare e salvare una volta sola sotto blocco della bozza.

Conservare le regole attuali: date opzionali in preparazione, ordine valido se entrambe presenti, eventi/fasce ammessi e importi numerici finiti. Nessun irrigidimento dei prezzi in questa change. Validare ID di tariffa e appartenenza alla bozza; rifiutare identificativi ripetuti. Le tariffe non inviate non sono cancellate.

La nuova tariffa e omessa dal globale quando il modulo e identico ai valori iniziali; zero esplicito e un valore inserito, non un campo vuoto. Una nuova tariffa compilata viene inclusa e validata. Dopo successo convertirla in tariffa esistente e ripristinare il modulo di aggiunta, evitando duplicati al successivo salvataggio.

I salvataggi singoli mantengono compatibilita con i percorsi form esistenti. Se JavaScript non e disponibile, non presentare Salva tutto come funzionante: rendere esplicito il limite e avvisare prima dei salvataggi con navigazione. Con JavaScript attivo, impedire invii sovrapposti; non dichiarare salvati campi modificati durante una richiesta. In caso di timeout o risposta inattesa, conservare gli input e comunicare che l'esito va verificato, senza ripetere automaticamente nuove tariffe.

Anche la copia delle strutture non deve far perdere gli input di date/tariffe: usare una risposta locale al comando e aggiornare solo il riepilogo strutturale. Avvisare prima di abbandonare una pagina con modifiche pendenti, senza salvare implicitamente.

Alternativa scartata: Salva tutto che richiama in sequenza le route singole; i loro commit lascerebbero modifiche parziali.

## Risks / Trade-offs

- [Rimozione interpretata come disponibilita garantita] -> Mostrare origine dei blocchi residui e stato effettivo dopo l'operazione.
- [Cambio di edizione durante una copia o un salvataggio] -> Rivalidare sotto blocco e rifiutare richieste obsolete, senza scritture su edizioni chiuse o attive.
- [Input persi dopo salvataggi mirati o copia] -> Aggiornamenti limitati alla sezione, errori inline e test browser con modifiche pendenti in piu sezioni.
- [Commit globale parziale] -> Un solo commit e prove con errore intermedio; non limitarsi ai test di validazione.
- [Test browser con fixture mutate] -> Separare o ripristinare i dati tra scenari, evitando l'interferenza gia osservata tra configurazione e viste stanze.
- [Specifica edizioni non ancora sincronizzata] -> Aggiungere solo nuovi requisiti nella delta; coordinare separatamente il futuro sync con la change precedente.

## Migration Plan

Nessuna migrazione di schema prevista; usare tabelle e vincoli esistenti. Prima di test o avvio verificare runner isolato, SQLite in memoria, dati inventati e blocchi dei servizi esterni; eventuali prove PostgreSQL solo su istanza temporanea dedicata autorizzata.

Validare la change e aggiornare la documentazione operativa con comandi ed esiti. Richiedere conferme separate per sync delle specifiche principali, commit/push e deploy. Nessuna operazione reale su Supabase durante l'implementazione locale.

Il ritorno al codice precedente non cancella le copie o le indisponibilita gia salvate, che restano rappresentate dai modelli esistenti; non prevedere cancellazioni automatiche come rollback.
