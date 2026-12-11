# Design

## Context

La motivazione è nella proposta e i comportamenti richiesti sono nella specifica della modifica. Oggi il modulo pubblico usa `novalidate` e invia tramite JavaScript; i soli attributi HTML non garantiscono quindi il rifiuto. Il server controlla l'intervallo solo quando entrambi gli estremi sono disponibili; inoltre la verifica dell'ordine può avvenire dopo la registrazione. Anche la modifica operatore richiede gli stessi controlli.

## Goals / Non-Goals

**Goals:**

- Assicurare che le regole siano applicate sul server prima di qualsiasi salvataggio dell'invio interessato.
- Allineare il comportamento dei due moduli alle stesse regole e offrire messaggi comprensibili.
- Verificare con dati inventati, senza dipendere da un database o da servizi reali.

**Non-Goals:**

- Cambiare le regole di prezzo, pasti o combinazione degli eventi oltre a quanto strettamente necessario per le date.
- Creare un calendario personalizzato, una dipendenza aggiuntiva o una migrazione dei dati.
- Garantire che tutti i calendari nativi nascondano i giorni esterni o si comportino graficamente nello stesso modo.

## Decisions

### Controllo autorevole sul server

Condividere, o riutilizzare dove appropriato, la logica di validazione tra `POST /iscriviti` e `POST /modifica-iscrizione/{id}`. Verificare singolarmente il periodo di ogni evento normale prima di derivare l'intervallo complessivo: un minimo e un massimo aggregati da soli possono nascondere un periodo mancante. Controllare tutte le persone di un nuovo nucleo prima di creare qualunque record e prima degli effetti successivi, compreso il tentativo di email. Applicare il caso «Solo pranzo CUN» separatamente secondo la specifica.

Alternativa scartata: affidarsi soltanto ai limiti del calendario o ai controlli del browser. Un client può aggirarli e il form pubblico non usa la validazione automatica.

### Interfaccia coerente, senza cancellazione silenziosa

Aggiornare `static/js/form_iscrizione.js`, `templates/form_iscrizione.html` e la logica del modulo `templates/modifica_iscrizione.html` per rappresentare selezione assente, periodo non disponibile e date non valide. Mantenere visibili i valori già inseriti anche quando il controllo diventa disabilitato; bloccare esplicitamente l'invio, senza affidarsi alla sola validazione nativa. Considerare che i campi HTML disabilitati non vengono inviati nei form tradizionali. Usare messaggi accessibili associati ai campi e conservare il calendario nativo con i limiti `min` e `max` quando disponibili.

Alternativa scartata: ripulire le date a ogni cambio evento, perché nasconderebbe all'utente cosa deve correggere. Un calendario personalizzato aggiungerebbe manutenzione senza sostituire i controlli server.

### Periodo e date automatiche del pranzo

Verificare la data iniziale e l'ordine degli eventuali estremi prima della registrazione o della modifica. Mantenere il comportamento esistente: se manca solo la fine, usare l'inizio per entrambe le date. Se sono presenti entrambi gli estremi validi, mantenere il comportamento automatico esistente. Evitare che la correzione renda dipendente dalla disponibilità delle tariffe la validazione del periodo.

## Risks / Trade-offs

- [Differenze tra selettori nativi] → Testare gli attributi e la validazione con dati inventati; una verifica su Android Chrome reale resta distinta e non è dimostrata da una simulazione desktop.
- [Un partecipante non valido in una famiglia] → Testare che la validazione avvenga prima di qualsiasi registrazione e non solo prima del singolo partecipante.
- [Periodo cambiato fra caricamento e invio] → Rivalidare la configurazione sul server all'invio, senza considerare autorevoli i dati già presenti nel browser.
- [Modifica di vecchie iscrizioni bloccata] → Mostrare il motivo del rifiuto e lasciare invariati i dati salvati; non modificare in massa le iscrizioni.
- [Ambiente di test non isolato] → Prima di eseguire test verificare configurazione e runner, usando solo dati inventati e servizi simulati. Il runner locale non è una sandbox di sistema.

## Migration Plan

Non sono previste migrazioni né modifiche automatiche ai dati. Dopo implementazione e verifiche locali, qualsiasi pubblicazione richiede una conferma separata: il push potrebbe attivare il deploy. In caso di problemi successivi alla pubblicazione, valutare con l'utente il ripristino della versione applicativa precedente; i dati già presenti non vengono trasformati da questa modifica.
