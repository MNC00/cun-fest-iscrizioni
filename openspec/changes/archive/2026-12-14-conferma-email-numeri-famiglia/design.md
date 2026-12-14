# Design

## Context

La conferma pubblica usa `famiglia_id`; la tabella di ricerca condivisa da
dashboard e storico e la modifica iscrizione visualizzano lo stesso ID.
L'ID è una chiave globale, usata anche nelle relazioni e nei riferimenti
tecnici. La registrazione viene salvata prima del tentativo email; le
eccezioni di preparazione e invio vengono oggi tutte segnate come incerte.
Il servizio usa Gmail API e un riferimento tecnico per messaggio.

## Goals / Non-Goals

**Goals:**

- Separare la presentazione dalle identità tecniche, mantenendo compatibilità.
- Consentire diagnosi riproducibili senza contatti esterni o dati reali.
- Conservare le garanzie sul registro delle operazioni e sugli invii incerti.

**Non-Goals:**

- Azzerare sequenze, rinumerare nuclei, migrare lo schema o cancellare dati.
- Garantire la consegna della posta, ritentare automaticamente o risolvere
  l'operazione osservata senza accertamento umano.
- Leggere configurazioni, log o messaggi reali durante le prove.

## Decisions

### Identificativi

Rimuovere le etichette numeriche dalle interfacce interessate lasciando invariata
la risposta tecnica e le chiavi. Le famiglie restano individuabili tramite
referente e dati già mostrati. L'alternativa di introdurre un progressivo per
edizione richiede nuove regole e migrazione senza vantaggio per l'utente.

### Diagnosi e confine dell'invio

Simulare configurazione assente, errore di costruzione, errore di autenticazione,
errore di rete, risposte negative e accettazione del fornitore. Correggere una
causa solo se riproducibile; i test isolati non identificano la configurazione
reale. Le eccezioni note prima dell'invio al fornitore possono essere distinte
solo quando è dimostrabile che nessuna richiesta di invio sia partita; nei
casi ambigui mantenere l'esito incerto e il blocco. Non applicare tale
classificazione ad altre operazioni senza prove adeguate. Nessun errore deve
annullare l'iscrizione già salvata o provocare ritentativi automatici.

Un'eventuale diagnostica per l'amministratore deve escludere destinatari,
credenziali, contenuti di risposta sensibili e altri dati personali. Non
dedurre la consegna dalla sola accettazione di Gmail.

## Risks / Trade-offs

- [Rimozione incompleta] → Verificare conferma, dashboard, storico e modifica,
  inclusa l'estensione di un nucleo, senza rimuovere i dati necessari alle route.
- [Classificazione troppo ottimistica] → Considerare incerti i casi in cui
  l'effetto esterno potrebbe essere avvenuto; non sbloccare sulla base del tempo.
- [Causa solo ambientale] → Descrivere i controlli manuali sicuri e dichiarare
  il limite invece di simulare un successo o richiedere segreti.
- [Comportamento PostgreSQL non provato] → Non attribuire ai test SQLite garanzie
  sulle transazioni PostgreSQL o sui servizi reali.

## Migration Plan

Non è prevista alcuna migrazione di dati. Pubblicazione o modifiche di
configurazione reali richiedono autorizzazione separata; un eventuale rollback
applicativo va valutato rispetto alla compatibilità senza cambiare dati.
