# Iscrizioni

## Purpose

Descrivere la registrazione di un nuovo nucleo familiare, il tentativo di calcolo dei prezzi e la conferma dell'invio.

## Requirements

### Requirement: Registrazione di un nuovo nucleo

Per una richiesta valida di nuovo nucleo elaborata con successo, il sistema MUST registrare il nucleo e i suoi partecipanti e tentare di calcolare il prezzo di ciascuno.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test non verifica un database reale.

#### Scenario: Registrazione elaborata con successo

- **WHEN** viene inviata una richiesta valida per un nuovo nucleo e la registrazione viene completata
- **THEN** il nucleo e i partecipanti sono registrati e viene tentato il calcolo del prezzo per ciascun partecipante

### Requirement: Tariffa mancante

Se una tariffa mancante impedisce il calcolo del prezzo di un partecipante, il sistema MUST conservare l'iscrizione già registrata e continuare a elaborare gli altri partecipanti.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test sostituisce il database e il calcolo.

#### Scenario: Tariffa mancante per un partecipante

- **WHEN** il prezzo di un partecipante non è calcolabile per una tariffa mancante
- **THEN** l'iscrizione già registrata non viene annullata e l'elaborazione degli altri partecipanti continua

### Requirement: Conferma dell'invio familiare

Il sistema MUST tentare una sola email di conferma per l'invio familiare e non annullare l'iscrizione già registrata se l'invio fallisce.

**Fonti:** [codice](../../../app/main.py), [documentazione](../../../ARCHITECTURE.md), [test simulato](../../../tests/test_signup_flow.py), perimetro confermato dall'utente. Il test verifica la chiamata simulata, non la consegna o il caso di errore.

#### Scenario: Tentativo di conferma per il nucleo

- **WHEN** l'elaborazione dei partecipanti dell'invio è terminata
- **THEN** il sistema tenta una sola email di conferma per il nucleo

#### Scenario: Invio della conferma fallito

- **WHEN** il tentativo di invio della conferma fallisce
- **THEN** l'iscrizione già registrata non viene annullata

### Requirement: Periodi degli eventi selezionati

Per una nuova iscrizione o una modifica operatore relativa a eventi normali, il sistema MUST verificare che ogni evento selezionato abbia un periodo completo e con inizio non successivo alla fine, prima di salvare.

#### Scenario: Periodo assente o incompleto

- **WHEN** almeno un evento normale selezionato non ha un periodo, non ha l'inizio oppure non ha la fine
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro e non salva il nucleo, i partecipanti o la modifica interessata

#### Scenario: Periodo invertito

- **WHEN** almeno un evento normale selezionato ha la data di inizio successiva alla data di fine
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro e non salva il nucleo, i partecipanti o la modifica interessata

#### Scenario: Un evento completo non compensa un evento incompleto

- **WHEN** sono selezionati più eventi normali e almeno uno ha un periodo mancante, incompleto o invertito
- **THEN** il sistema rifiuta l'invio anche se un altro evento ha un periodo valido

### Requirement: Date entro l'intervallo degli eventi

Il sistema MUST accettare date di arrivo e partenza degli eventi normali solo se entrambe rientrano, estremi inclusi, nell'intervallo continuo dalla prima data iniziale all'ultima data finale degli eventi selezionati.

#### Scenario: Più eventi separati

- **WHEN** un partecipante seleziona eventi con periodi validi separati e sceglie una data nel giorno intermedio senza eventi
- **THEN** il sistema considera quella data entro l'intervallo ammesso

#### Scenario: Data esterna

- **WHEN** la data di arrivo o di partenza è esterna all'intervallo ammesso
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

#### Scenario: Date agli estremi

- **WHEN** arrivo e partenza coincidono rispettivamente con il primo e l'ultimo giorno dell'intervallo ammesso
- **THEN** il sistema considera entrambe le date entro l'intervallo

### Requirement: Ordine delle date del soggiorno

Il sistema MUST rifiutare una partenza precedente all'arrivo prima di salvare una nuova iscrizione o una modifica operatore; arrivo e partenza nello stesso giorno sono ammessi.

#### Scenario: Partenza precedente all'arrivo

- **WHEN** almeno un partecipante ha una partenza precedente all'arrivo
- **THEN** il sistema segnala l'errore e non salva il nucleo o alcun partecipante dell'invio, né la modifica operatore interessata

#### Scenario: Arrivo e partenza nello stesso giorno

- **WHEN** arrivo e partenza coincidono e rispettano le altre regole applicabili
- **THEN** il sistema non rifiuta l'invio per l'ordine delle date

### Requirement: Date automatiche per Solo pranzo CUN

Per «Solo pranzo CUN» il sistema MUST usare le date configurate automaticamente e verificare il periodo prima di salvare una nuova iscrizione o una modifica operatore.

#### Scenario: Data iniziale mancante

- **WHEN** manca la data iniziale configurata per «Solo pranzo CUN»
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

#### Scenario: Data finale mancante

- **WHEN** la data iniziale di «Solo pranzo CUN» è disponibile e quella finale manca
- **THEN** il sistema usa la data iniziale sia come arrivo sia come partenza

#### Scenario: Periodo invertito per il pranzo

- **WHEN** la data finale configurata per «Solo pranzo CUN» precede quella iniziale
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro prima di salvare il nucleo, i partecipanti o la modifica interessata

### Requirement: Indicazioni e disponibilità dei campi data

Nei moduli pubblico e operatore, per gli eventi normali il sistema MUST mantenere disabilitati i campi data finché non è selezionato almeno un evento e tutti i suoi periodi necessari non sono validi, spiegandone il motivo.

#### Scenario: Nessun evento selezionato

- **WHEN** non è selezionato alcun evento normale e non è attivo «Solo pranzo CUN»
- **THEN** i campi di arrivo e partenza sono disabilitati e il modulo invita a selezionare un evento

#### Scenario: Evento con periodo non disponibile

- **WHEN** un evento normale selezionato ha un periodo mancante, incompleto o invertito
- **THEN** il modulo mantiene selezionabile l'evento, disabilita i campi data, spiega che il periodo non è disponibile e blocca l'invio

#### Scenario: Periodi disponibili

- **WHEN** tutti gli eventi normali selezionati hanno periodi validi
- **THEN** i campi data sono abilitati con i limiti dell'intervallo ammesso e il modulo usa il selettore nativo del dispositivo

#### Scenario: Selezione del solo pranzo

- **WHEN** viene scelto «Solo pranzo CUN»
- **THEN** le date restano automatiche e non richiedono la selezione manuale

### Requirement: Conservazione delle date già inserite

Se una modifica degli eventi rende non valida una data già inserita, il sistema MUST lasciarla visibile, segnalare l'errore e impedire l'invio fino alla correzione.

#### Scenario: Cambio evento restringe l'intervallo

- **WHEN** una data inserita esce dall'intervallo dopo un cambio degli eventi selezionati
- **THEN** la data resta visibile, il modulo segnala il problema e blocca l'invio fino alla correzione

#### Scenario: Cambio evento rende il periodo non disponibile

- **WHEN** il nuovo insieme di eventi contiene un periodo mancante, incompleto o invertito
- **THEN** le date già inserite restano visibili, i campi sono disabilitati e l'invio è bloccato con una spiegazione

### Requirement: Iscrizioni esistenti non modificate automaticamente

Il sistema MUST lasciare inalterate le iscrizioni già salvate quando vengono applicate queste regole.

#### Scenario: Modifica successiva di una vecchia iscrizione

- **WHEN** un operatore tenta di salvare una vecchia iscrizione con date o periodi che non rispettano le nuove regole
- **THEN** il sistema rifiuta il salvataggio e conserva i dati già presenti

### Requirement: Identificativi tecnici dei nuclei non mostrati

Il sistema MUST non mostrare il numero tecnico identificativo della famiglia
nelle schermate di conferma pubblica, operative e storiche; MUST mantenere
inalterati gli identificativi e i collegamenti esistenti.

#### Scenario: Conferma pubblica

- **WHEN** una nuova iscrizione o un'estensione del nucleo è registrata
- **THEN** la conferma non mostra il numero identificativo della famiglia

#### Scenario: Consultazione operativa e storica

- **WHEN** un operatore consulta o modifica un'iscrizione oppure un
  amministratore consulta lo storico
- **THEN** la schermata non mostra il numero identificativo della famiglia

#### Scenario: Dati già presenti

- **WHEN** la modifica viene applicata
- **THEN** i nuclei esistenti mantengono i propri identificativi e relazioni
  senza reset o rinumerazione

### Requirement: Risultato della conferma email comunicato con prudenza

Il sistema MUST conservare l'iscrizione registrata e comunicare in modo
veritiero eventuali problemi della conferma email, senza presentare come
fallito un invio il cui esito non è accertabile.

#### Scenario: Problema prima del tentativo di invio

- **WHEN** il sistema accerta che la conferma non è stata inviata
- **THEN** non annulla l'iscrizione e segnala che l'invio non è avvenuto

#### Scenario: Esito esterno incerto

- **WHEN** non è possibile accertare se l'invio sia avvenuto
- **THEN** il sistema segnala l'incertezza e non ritenta automaticamente

#### Scenario: Fornitore accetta l'invio

- **WHEN** il fornitore conferma l'accettazione dell'invio
- **THEN** il sistema non presenta l'accettazione come prova di consegna

### Requirement: Protezione delle operazioni email incerte

Il sistema MUST conservare la tracciabilità delle conferme dall'esito
incerto e non risolverle automaticamente senza accertamento.

#### Scenario: Esito non accertato

- **WHEN** una conferma resta dall'esito incerto
- **THEN** l'operazione rimane consultabile secondo i permessi previsti e
  continua a bloccare il passaggio di edizione secondo le regole esistenti

### Requirement: Opzioni del pasto di partenza in base alla data

Nei moduli pubblico e operatore, per le iscrizioni normali il sistema MUST mostrare le opzioni del pasto di partenza in base all’ultima data ammessa dagli eventi selezionati.

#### Scenario: Partenza prima dell’ultimo giorno ammesso

- **WHEN** la data di partenza è precedente all’ultima data ammessa
- **THEN** il selettore offre «Prima di colazione», «Colazione», «Pranzo», «Cena» e «Dopo cena», senza «Nessuno»

#### Scenario: Partenza nell’ultimo giorno ammesso

- **WHEN** la data di partenza coincide con l’ultima data ammessa
- **THEN** il selettore offre soltanto «Prima di colazione», «Colazione» e «Pranzo», senza «Nessuno»

#### Scenario: Cambio della partenza all’ultimo giorno ammesso

- **WHEN** la data viene cambiata all’ultimo giorno ammesso mentre il pasto selezionato è «Cena» o «Dopo cena»
- **THEN** il pasto di partenza viene impostato su «Pranzo»

### Requirement: Richiesta di pernottamento per l’aiuto allo smontaggio

Nei moduli pubblico e operatore, il sistema MUST mostrare la richiesta di pernottamento a Bosco soltanto quando la data di partenza coincide con l’ultima data ammessa.

#### Scenario: Partenza nell’ultimo giorno ammesso

- **WHEN** la data di partenza coincide con l’ultima data ammessa
- **THEN** è visibile una checkbox con l’etichetta «Resto a Bosco domenica sera per dare una mano a smontare e sistemare lunedì»

#### Scenario: Partenza diversa dall’ultimo giorno ammesso

- **WHEN** la data di partenza non coincide con l’ultima data ammessa
- **THEN** la checkbox del pernottamento non è visibile

#### Scenario: Cambio della partenza dall’ultimo giorno ammesso

- **WHEN** la checkbox del pernottamento è selezionata e la data di partenza viene cambiata a un giorno precedente
- **THEN** la checkbox viene nascosta e deselezionata e la scelta della cena domenicale viene cancellata

### Requirement: Scelta del genere per nuovi partecipanti

Il sistema MUST richiedere per ciascun nuovo partecipante una scelta fra
«M», «F» e «Preferisco non indicarlo» e validarla anche sul server.

#### Scenario: Nuovo partecipante
- **WHEN** si iscrive un nuovo partecipante con una delle tre opzioni
- **THEN** il sistema registra la scelta insieme alla sua iscrizione

#### Scenario: Opzione mancante o non valida
- **WHEN** una nuova iscrizione contiene un partecipante senza una delle tre opzioni
- **THEN** il sistema rifiuta l'invio con un messaggio chiaro senza salvare parzialmente il nucleo o i partecipanti dell'invio

#### Scenario: Aggiunta a un nucleo esistente
- **WHEN** si aggiunge un nuovo partecipante a un nucleo già iscritto
- **THEN** la scelta è richiesta anche per quel partecipante

### Requirement: Compatibilità delle iscrizioni preesistenti

Il sistema MUST conservare come non disponibile il genere assente nei
dati preesistenti e non bloccare per questo la modifica operatore.

#### Scenario: Modifica senza completamento
- **WHEN** un operatore modifica una vecchia iscrizione senza specificare il genere mancante
- **THEN** può salvarla se gli altri controlli sono soddisfatti e il dato resta da verificare

#### Scenario: Nessuna inferenza
- **WHEN** un'iscrizione preesistente non contiene il genere
- **THEN** il sistema non lo deduce da nome o altri dati

### Requirement: Preferenze facoltative di sistemazione

Il sistema MUST consentire preferenze di stanza facoltative in testo
libero per il nucleo e per ciascun partecipante, conservando le note esistenti.

#### Scenario: Richieste del nucleo e individuali
- **WHEN** chi iscrive compila una preferenza comune e una preferenza per una persona
- **THEN** il sistema conserva entrambe nelle rispettive associazioni

#### Scenario: Nessuna preferenza
- **WHEN** i campi di preferenza sono lasciati vuoti
- **THEN** l'assenza delle preferenze non impedisce l'iscrizione

#### Scenario: Note preesistenti
- **WHEN** una vecchia iscrizione contiene note generali
- **THEN** le note restano consultabili e non sono automaticamente reinterpretate o cancellate

### Requirement: Informazione sulla sistemazione del nucleo

Il sistema MUST spiegare nel modulo che non è necessario richiedere
esplicitamente che i membri del nucleo dormano insieme.

#### Scenario: Compilazione di un nucleo
- **WHEN** una persona compila le preferenze di sistemazione
- **THEN** vede che il sistema considera già il nucleo insieme nelle proposte, senza promettere la disponibilità di una stanza

### Requirement: Preferenze comuni nelle estensioni

Il sistema MUST conservare le precedenti preferenze comuni quando
un'estensione del nucleo aggiunge una nuova preferenza comune.

#### Scenario: Nuova preferenza comune
- **WHEN** un invio che aggiunge partecipanti contiene una preferenza comune
- **THEN** il sistema la aggiunge senza sovrascrivere le richieste comuni precedenti

#### Scenario: Estensione senza nuova preferenza
- **WHEN** l'invio non contiene una nuova preferenza comune
- **THEN** le preferenze comuni già registrate rimangono inalterate

### Requirement: Preferenze come richieste

Il sistema MUST rendere le preferenze disponibili agli operatori
autorizzati come testo da valutare, senza convertirle automaticamente
in vincoli o garantire che siano soddisfatte.

#### Scenario: Preferenza non interpretabile
- **WHEN** una preferenza contiene testo libero o una richiesta ambigua
- **THEN** il sistema la mostra per la valutazione umana senza creare un'assegnazione automatica
