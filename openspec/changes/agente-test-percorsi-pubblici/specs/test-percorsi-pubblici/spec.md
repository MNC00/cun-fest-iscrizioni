# Spec Delta

## Purpose

Consentire prove browser ripetibili dei percorsi pubblici dell'applicazione, con limiti espliciti e risultati valutabili.

## ADDED Requirements

### Requirement: Autorizzazione e isolamento prima delle prove

Il sistema di test MUST impedire l'avvio di prove browser finché destinazione, isolamento della configurazione, del database e di ogni servizio coinvolto e autorizzazione non siano stati verificati esplicitamente.

#### Scenario: Isolamento non verificato

- **WHEN** la configurazione o un servizio coinvolto non è verificato come isolato dai sistemi reali
- **THEN** la prova si arresta prima di avviare il browser o l'applicazione e segnala il requisito mancante

#### Scenario: Destinazione non approvata

- **WHEN** la destinazione effettiva non corrisponde a quella esplicitamente approvata
- **THEN** la prova si arresta senza richieste alla destinazione

### Requirement: Vincolo sulle scritture

Il sistema di test MUST consentire scritture solo nell'edizione di prova autorizzata, con dati inventati e recapiti controllati di test, e MUST interrompersi se tali condizioni non sono verificabili.

#### Scenario: Edizione non verificabile

- **WHEN** non è possibile verificare l'identità dell'edizione attiva autorizzata prima di una scrittura
- **THEN** la scrittura non viene eseguita e il blocco viene segnalato

### Requirement: Limite agli invii di iscrizione

Il sistema di test MUST limitare a 50 i tentativi di invio di iscrizione autorizzati per campagna, contando anche gli esiti incerti e impedendo ritentativi automatici.

#### Scenario: Limite raggiunto

- **WHEN** sono già stati effettuati 50 tentativi di invio nella campagna
- **THEN** ulteriori invii sono bloccati, anche dopo un riavvio del processo

#### Scenario: Risposta incerta

- **WHEN** un invio va in timeout o il suo esito è incerto
- **THEN** il tentativo rimane conteggiato e la campagna si arresta senza ritentarlo automaticamente

### Requirement: Esclusione delle operazioni non autorizzate

Il sistema di test MUST limitare le azioni ai percorsi pubblici approvati e MUST NOT cancellare edizioni, resettare dati o eseguire operazioni amministrative.

#### Scenario: Operazione fuori perimetro

- **WHEN** uno scenario richiede la cancellazione di un'edizione o un'azione operatore
- **THEN** l'azione non viene eseguita e lo scenario viene segnalato come fuori perimetro

### Requirement: Verifiche dei percorsi pubblici

Il sistema di test MUST verificare i risultati attesi e gli effetti osservabili dei percorsi pubblici autorizzati, inclusi iscrizione, validazione e annullamento, e delle ricevute solo se l'integrazione è autorizzata e isolata.

#### Scenario: Flusso non disponibile o non verificabile

- **WHEN** manca un prerequisito per uno scenario o non è possibile verificarne l'esito
- **THEN** il rapporto distingue lo scenario non verificato da un successo

### Requirement: Rendicontazione e revisione

Il sistema di test MUST produrre un rapporto che distingua esiti riusciti, errori, casi non eseguiti e integrazioni simulate, senza includere credenziali, dati personali, ricevute o token.

#### Scenario: Test fallito

- **WHEN** un test fallisce o uno strumento propone di modificarlo o saltarlo
- **THEN** il rapporto conserva il fallimento e richiede una revisione umana prima di cambiare asserzioni o accettare omissioni
