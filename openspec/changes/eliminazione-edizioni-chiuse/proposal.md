# Proposal

## Why

L'amministratore può consultare lo storico, ma non eliminare un'edizione
chiusa quando non desidera più conservarla. Serve una procedura esplicita
che rimuova i dati e le ricevute richieste senza coinvolgere altre edizioni.

## What Changes

- Consentire solo a un amministratore attivo di avviare l'eliminazione di
  un'edizione chiusa, dopo un riepilogo e la conferma tramite l'anno.
- Eliminare i dati dell'edizione, inclusi iscrizioni, pagamenti, ricevute
  registrate, periodi, tariffe e registrazioni collegate identificabili.
- Eliminare i file delle ricevute associati su Supabase Storage; fermarsi e
  conservare i dati nel database se un file fallisce o ha esito incerto.
- Consentire la procedura solo se lo stato del versionamento Storage è
  verificato come `DISABLED`; bloccarla anche se è sospeso o sconosciuto.
- Non eliminare file da Google Drive: l'amministratore li gestisce
  autonomamente anche dopo la cancellazione e i riferimenti nell'app non
  saranno più disponibili.
- Rendere espliciti l'irreversibilità, i limiti e l'esito della procedura.

## Capabilities

### New Capabilities

- `eliminazione-edizioni`: eliminazione selettiva e protetta delle edizioni chiuse.

### Modified Capabilities

Nessuna specifica principale esistente modifica i propri requisiti.

## Impact

- Interfaccia e rotte di amministrazione delle edizioni; autorizzazioni e
  protezione delle richieste.
- Modelli e operazioni sul database, registro delle operazioni e servizio
  Supabase Storage. L'eventuale migrazione richiede autorizzazione separata.
- Documentazione amministrativa e test isolati con dati inventati.
- La modifica completata ma non archiviata `gestione-edizioni-storico`
  stabilisce la sola lettura dello storico: la sua specifica dovrà essere
  riconciliata con l'eccezione di cancellazione esplicita prima
  dell'archiviazione, previa conferma dell'utente.
