# Design

## Context

Il form invia le iscrizioni al backend e può provocare scritture ed email; l'annullamento richiede un link individuale. L'ambiente attualmente collegato non è stato verificato come isolato. Playwright è già stato installato nella cartella di sviluppo dedicata.

## Goals / Non-Goals

**Goals:** test leggibili che verificano risultati visibili e condizioni di errore del sito, usando dati inventati.

**Non-Goals:** agenti, MCP, test di carico, modifica delle regole o cancellazione di dati.

## Decisions

- Usare Playwright direttamente, senza automazione intelligente: è più semplice da comprendere e ripetere.
- Prima di avviare app o test verificare separatamente che configurazione, database ed eventuali servizi siano isolati dai sistemi reali. Se non lo sono, fermarsi e concordare un ambiente isolato; non leggere credenziali o dati personali. Una semplice dichiarazione nel test non dimostra l'isolamento.
- Testare iscrizioni singole e familiari con esiti espliciti. Per annullare usare solo un link creato nell'ambiente isolato e ottenuto tramite un metodo approvato; se manca, segnalare la verifica non eseguita anziché inventare un risultato.
- Coprire le combinazioni pertinenti di date, eventi, partecipanti, pasti, estensione del nucleo e annullamenti. Derivare le aspettative dai comportamenti esistenti e segnalare eventuali difetti senza modificare le regole applicative.
- Disattivare tracce e screenshot che potrebbero contenere token o dati sensibili. Niente retry automatici degli invii. Non avviare test su servizi esterni o inviare email senza autorizzazione esplicita separata.

## Risks / Trade-offs

- [Il sito di prova usa ancora servizi o dati reali] → Verificare l'isolamento prima dell'avvio; fermarsi nel dubbio.
- [Link di annullamento non disponibile] → Indicare il caso come non verificato.
- [Anche una suite ampliata non copre tutte le combinazioni] → Riportare i casi non verificati; non presentare la suite come test esaustivo o di carico.

## Migration Plan

Nessun deploy o migrazione. Preparare i test e chiedere conferma prima di prove che modificano servizi esterni.
