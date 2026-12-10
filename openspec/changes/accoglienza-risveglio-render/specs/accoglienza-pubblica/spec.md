# Spec Delta

## Purpose

Offrire ai partecipanti un'accoglienza pubblica comprensibile mentre l'app si avvia, senza raccogliere informazioni personali.

## ADDED Requirements

### Requirement: Pagina di accoglienza indipendente

Il sistema MUST rendere disponibile una pagina statica pubblica separata dall'app, con l'identità visiva del progetto e un messaggio di attesa comprensibile. I collegamenti esistenti all'app MUST rimanere validi.

#### Scenario: Pagina aperta mentre l'app è sospesa

- **WHEN** un partecipante apre l'indirizzo della pagina statica mentre l'app non è ancora pronta
- **THEN** la pagina mostra la propria accoglienza senza aspettare la risposta dell'app

#### Scenario: Collegamento diretto esistente

- **WHEN** un partecipante usa un collegamento già distribuito che punta all'app
- **THEN** il collegamento continua a puntare alla destinazione precedente e non è obbligato a passare dalla pagina statica

### Requirement: Risveglio avviato dalla visita

All'apertura della pagina statica il sistema MUST avviare una verifica della risposta dell'app, anche fuori dagli orari dei controlli programmati, senza richiedere dati personali o credenziali al partecipante.

#### Scenario: Visita fuori dalla fascia programmata

- **WHEN** un partecipante apre la pagina fuori dalla fascia dei ping
- **THEN** la pagina tenta comunque di contattare l'app per risvegliarla

### Requirement: Stato dell'app riconoscibile

Il sistema MUST fornire una risposta di stato riconoscibile che non contenga dati personali o credenziali e non richieda letture o scritture del database. Il successo indica che l'app risponde, non che il database o tutte le funzioni siano disponibili.

#### Scenario: App pronta

- **WHEN** l'app restituisce la risposta di stato attesa
- **THEN** la pagina riconosce che l'app risponde

#### Scenario: Pagina di avvio o risposta non verificabile

- **WHEN** la risposta è una pagina di avvio di Render, un errore, un redirect o non corrisponde alla risposta di stato attesa
- **THEN** la pagina non presenta l'app come pronta e non procede automaticamente alla homepage

### Requirement: Passaggio alla homepage

La pagina MUST aprire automaticamente la homepage esistente soltanto dopo aver riconosciuto una risposta di stato valida.

#### Scenario: Risposta valida entro il tempo previsto

- **WHEN** la pagina riconosce una risposta di stato valida entro 120 secondi
- **THEN** apre la homepage esistente dell'app

### Requirement: Attesa limitata e alternative

Se l'app non viene riconosciuta entro 120 secondi, la pagina MUST interrompere le verifiche automatiche e mostrare un messaggio con un'azione per riprovare e un collegamento diretto all'app. I controlli MUST essere limitati anche in caso di errori o rete assente.

#### Scenario: App ancora non disponibile

- **WHEN** trascorrono 120 secondi senza una risposta di stato valida e il browser può aggiornare la pagina
- **THEN** la pagina interrompe le verifiche automatiche e offre le alternative previste

#### Scenario: Nuovo tentativo scelto dal partecipante

- **WHEN** il partecipante sceglie di riprovare dopo il messaggio di attesa
- **THEN** la pagina avvia un nuovo periodo di verifica limitato

#### Scenario: JavaScript non disponibile

- **WHEN** il browser non esegue JavaScript
- **THEN** il partecipante può comunque aprire il collegamento diretto all'app
