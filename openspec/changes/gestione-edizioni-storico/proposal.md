# Proposal

## Why

La procedura annuale attuale svuota i dati e non offre uno storico consultabile. Serve preparare una nuova edizione senza perdere le iscrizioni precedenti né mescolarle a quelle nuove.

## What Changes

- Introdurre edizioni distinte, con preparazione in bozza e attivazione separata da parte di un amministratore. La bozza parte con date e tariffe vuote e l'attivazione richiede almeno un evento con periodo valido.
- Conservare iscrizioni e dati di pagamento per edizione; rendere lo storico consultabile in sola lettura ai soli amministratori.
- Escludere ricevute e relativi collegamenti dalla consultazione storica, mantenendo i riferimenti esistenti senza cancellare automaticamente file o dati.
- Disabilitare i vecchi link personali alla chiusura dell'edizione e limitare i flussi operativi all'edizione attiva.
- Impedire l'attivazione mentre operazioni dell'edizione corrente sono in corso o hanno esiti esterni incerti; prevedere una verifica amministrativa protetta senza sblocco automatico.
- Per gli invii con più ricevute, conservare e indicare i file riusciti, segnalando separatamente quelli falliti o dall'esito incerto.
- Usare l'anno dell'edizione per i nuovi calcoli dello sconto giovani, senza ricalcolare automaticamente i prezzi storici.
- Prevedere l'associazione dei dati esistenti a un'unica edizione iniziale, dopo verifica e autorizzazione separate per qualsiasi intervento reale.
- Aggiornare la guida annuale, inclusa la descrizione dei periodi mancanti non più coerente con le regole attuali.

## Capabilities

### New Capabilities

- `gestione-edizioni`: preparazione, attivazione e consultazione protetta delle edizioni.

### Modified Capabilities

- `iscrizioni`: isolamento delle iscrizioni e dei relativi flussi all'edizione attiva.
- `report-pasti`: isolamento del report operativo all'edizione attiva.

## Impact

- Modelli e schema del database, migrazione, registro delle operazioni, interfaccia amministrativa, configurazione, iscrizioni, prezzi, pagamenti, ricevute, report, comunicazioni, link pubblici e test.
- Richiede attenzione a privacy, autorizzazioni, concorrenza e separazione dei dati. Non prevede cancellazione automatica dello storico o dei file, né una politica di conservazione definitiva.
- Sono esclusi da questa fase l'esecuzione di migrazioni reali, il deploy, la modifica di servizi esterni e l'accesso a dati reali.
