# Proposal

## Why

Il web service Render gratuito può sospendersi dopo un periodo di inattività e richiedere tempo per riavviarsi. Si vuole ridurre l'attesa durante le iscrizioni e offrire ai partecipanti un'accoglienza comprensibile quando l'app non è ancora pronta.

## What Changes

- Preparare una pagina pubblica statica separata, con una propria URL, che tenti il risveglio dell'app all'apertura e mostri lo stato dell'attesa.
- Riconoscere la disponibilità dell'app tramite una risposta tecnica dedicata, senza dati personali né letture del database; aprire la homepage esistente quando l'app risponde.
- Interrompere l'attesa automatica dopo 120 secondi e offrire un nuovo tentativo e un collegamento diretto.
- Preparare controlli periodici indipendenti verso Render ogni 10 minuti, dalle 08:00 alle 22:00 italiane, dal 1° gennaio al 30 agosto inclusi, senza modificare il controllo Supabase.
- Conservare i link esistenti all'app: chi li usa direttamente non attraversa la nuova pagina statica.

## Capabilities

### New Capabilities

- `accoglienza-pubblica`: pagina statica di benvenuto, verifica limitata della risposta dell'app e gestione dell'attesa.
- `attivita-stagionale-render`: richieste programmate in una finestra stagionale per ridurre la probabilità di sospensione del web service.

### Modified Capabilities

Nessuna: le specifiche esistenti di iscrizione e report pasti non cambiano. Il controllo Supabase della modifica separata `anti-pausa-supabase` resta invariato.

## Impact

- Previsti una pagina statica, un indirizzo di stato minimale nell'app, una programmazione GitHub Actions separata e documentazione operativa.
- La pubblicazione richiede la creazione di un servizio Render Static Site e modifiche ai servizi esistenti; sono soggette a conferma esplicita separata.
- Gli avvii dei visitatori possono risvegliare l'app anche fuori dalla fascia dei ping; non inviano iscrizioni e non richiedono credenziali Supabase.
- Il piano gratuito, le quote residue, i consumi effettivi e l'affidabilità di GitHub e Render non garantiscono disponibilità continua o assenza di costi.
- La proposta non autorizza deploy, modifiche ai servizi esterni o chiamate reali.
