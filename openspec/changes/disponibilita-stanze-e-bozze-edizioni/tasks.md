# Tasks

## 1. Disponibilita multiple delle stanze

- [x] 1.1 Estrarre la gestione degli intervalli senza commit e aggiungere la richiesta multipla protetta; verificare nei test di configurazione atomicita, selezioni estranee o vuote, estremi inclusi, duplicati, assenza di date, flag generali e blocchi ereditati.
- [x] 1.2 Realizzare vista e comandi per edificio/piano con griglia consultabile, checkbox, conteggio selezione e occupazione coinvolta; verificare con test Python che i dati corrispondano alle notti e che nessuna assegnazione venga cancellata.
- [x] 1.3 Aggiungere prove nel browser isolato per applicazione e rimozione su piu stanze, stato residuo ereditato, contesto conservato e uso a 390px e da tastiera; aggiornare la documentazione della gestione indisponibilita con comandi ed esiti.

## 2. Strutture nella bozza

- [x] 2.1 Estrarre la copia strutturale condivisa e aggiungere copia selettiva dall'edizione attiva alla bozza con blocchi coerenti; verificare nei test Python il sottoinsieme, dati non copiati, verifica richiesta, conflitti, rollback, autorizzazioni e cambio di stato, preservando il vecchio percorso di copia.
- [x] 2.2 Mostrare candidati e strutture presenti con totali nella bozza e riepilogo di attivazione; verificare nel browser scelta esplicita, copia di due edifici su tre inventati, riapertura, nessuna fonte e nessuna perdita delle date/tariffe pendenti.
- [x] 2.3 Verificare che l'attivazione conservi ID delle strutture copiate e blocco assegnazioni fino a verifica; aggiornare documentazione e fixture dei test delle bozze senza cambiare condizioni di attivazione.

## 3. Salvataggi della configurazione

- [x] 3.1 Estrarre validazioni e mutazioni senza commit per date/tariffe, preservando i form esistenti, e aggiungere endpoint globale atomico; verificare nei test bozze importi e date non validi, ID estranei o ripetuti, rollback dopo errore intermedio, stato e permessi.
- [x] 3.2 Implementare salvataggi mirati senza navigazione, Salva tutto, esiti inline e indicazione modifiche pendenti; verificare nel browser che salvataggi singoli e errori non perdano input di altre sezioni e che il globale aggiorni tutte le sezioni solo dopo successo.
- [x] 3.3 Gestire nuova tariffa vuota, zero esplicito, assegnazione ID dopo creazione e invii sovrapposti; verificare con test browser salvataggi ripetuti senza duplicati, errore di rete simulato senza successo apparente e avviso per modifiche pendenti.
- [x] 3.4 Documentare l'ambito dei pulsanti, la separazione da copia/attivazione e i limiti senza JavaScript; verificare controlli dei tipi e test browser mirati con fixture indipendenti.

## 4. Verifica integrata

- [x] 4.1 Eseguire i test isolati mirati di stanze, bozze, attivazione e calcolo edizione, controllo tipi e browser dei flussi combinati con dati ripristinati; riportare comandi, risultati e limiti e validare la change con openspec validate disponibilita-stanze-e-bozze-edizioni --strict.

## Workflow follow-up

- Chiedere conferma prima di sincronizzare le specifiche principali, coordinando gestione-edizioni con la change precedente non sincronizzata.
- Chiedere conferma prima di commit, push o deploy; nessuna operazione su Supabase o servizi reali senza autorizzazione esplicita.
- Archiviare soltanto dopo implementazione e revisione concordate.
