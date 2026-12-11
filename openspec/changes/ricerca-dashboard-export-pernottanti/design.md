# Design

## Context

La dashboard carica le famiglie dell'edizione attiva, filtra per evento e
stato e mostra i membri sotto ciascun nucleo. Lo storico usa una vista
separata per amministratori con una riga per partecipante e pagamento.
Le date e i dati di nascita possono essere assenti; `notti_calcolate` dipende
dal calcolo del prezzo. Il modello non vincola a livello di database un solo
pagamento per partecipante. Per obiettivi e perimetro vedere la proposta.

## Goals / Non-Goals

**Goals:**

- Usare una selezione coerente per visualizzazione, contatori e download
  filtrato, senza duplicare persone o mescolare edizioni.
- Rendere visibili i limiti dei dati senza introdurre nuove raccolte.

**Non-Goals:**

- Identificare chi effettivamente dorme altrove, inviare dati a Vito o
  comunicare con la Questura.
- Modificare iscrizioni, prezzi o pagamenti oppure introdurre nuove
  autorizzazioni per lo storico.

## Decisions

### Selezione per partecipante e permessi

Riutilizzare una logica di ricerca comune, applicata separatamente
all'edizione attiva e all'edizione chiusa autorizzata. Verificare sempre
l'edizione e il ruolo sul server, anche per il download diretto. Lo storico
mantiene la verifica attuale dell'amministratore e la sola lettura.
Le righe visualizzate rappresentano persone, conservando i riferimenti al
nucleo e le azioni già consentite nella dashboard attiva. Questo permette
un ordinamento globale per partecipante, referente o data; raggruppare
interamente le righe per famiglia non garantirebbe quell'ordinamento.

Le ricerche nominative e i filtri si combinano sulla stessa persona e sul
suo referente; i contatori si ricavano dai risultati effettivi. Una persona
corrispondente in un nucleo conta come singolo risultato. I filtri per
iscrizione conservano le scelte attuali, inclusa la visualizzazione degli
annullati; lo storico resta accessibile solo agli amministratori.

Validare sul server valori, intervalli e colonne ordinabili; gli errori non
devono trasformarsi in una ricerca senza filtri. Definire un ordinamento
stabile per i pari merito e gestire esplicitamente dati non disponibili.
Nomi e altri dati di ricerca non devono essere aggiunti a log applicativi;
considerare anche la visibilità dei parametri negli URL e nei log del server.

I pagamenti duplicati o mancanti non devono duplicare le righe o produrre
stati inventati: se lo stato non è determinabile univocamente, mostrarlo
come non disponibile. Testare i casi con dati inventati.

### Età e pernottamento

Calcolare l'età in anni compiuti alla data di arrivo; senza nascita o arrivo
indicarla come non disponibile e non includerla nei filtri per età. Per
l'export, usare partenza successiva all'arrivo come indicatore di almeno
una notte, indipendentemente da `notti_calcolate`, che può mancare quando
il prezzo non è stato calcolato. Date assenti o incoerenti non dimostrano
il pernottamento: escludere e contare i casi da verificare.

Le date indicano il soggiorno registrato, non accertano dove la persona
dorma realmente; i casi diversi sono gestiti offline. L'alternativa di
introdurre una nuova domanda nel modulo raccoglierebbe nuovi dati e non è
stata richiesta.

### Excel e avvisi

Proporre `openpyxl`, libreria open source, per generare un vero file `.xlsx`
in memoria, senza invii o salvataggi su servizi esterni. Non è presente
nelle dipendenze dichiarate: la sua aggiunta e installazione richiedono
conferma prima dell'implementazione. L'alternativa CSV non corrisponde al
formato Excel richiesto; implementare il formato a mano sarebbe più fragile.

Usare esclusivamente le quattro colonne concordate. Trattare i valori
testuali come testo anche se iniziano con caratteri di formula. Generare
file e conteggi degli avvisi dalla stessa selezione e comunicarli
all'operatore senza esporre nomi aggiuntivi o dati nei log. Il download
completo ignora i filtri, quello filtrato riusa la stessa selezione della
vista. L'esclusione degli annullati si applica sempre a entrambi.

Evitare copie persistenti lato server e comunicare che il file scaricato è
una copia di dati personali da gestire separatamente. La pagina non deve
promettere l'adempimento degli obblighi della struttura.

## Risks / Trade-offs

- [Dati insufficienti] → Celle vuote e avvisi; non dichiarare conformità.
- [Date assenti o diverse dal pernottamento reale] → Segnalare le prime;
  gestire offline i casi in cui il soggiorno reale differisce.
- [Accesso a storico o download non autorizzato] → Controlli server per
  edizione e ruolo, testando richieste dirette e ruoli revocati.
- [Dati personali esportati] → Limitare colonne e destinatari autorizzati,
  evitare log e file intermedi; il download rimane una copia da proteggere.
- [Filtri e conteggi incoerenti] → Stessa selezione e test su più famiglie,
  edizioni, stati mancanti e pagamenti duplicati.
- [Formule nel foglio] → Scrivere i valori personali come testo e verificare
  con dati inventati, senza aprire file provenienti da persone reali.

## Migration Plan

Non è prevista una migrazione del database. La distribuzione richiederà
prima la conferma della dipendenza e l'esecuzione di prove isolate; eventuali
commit, pubblicazione e deploy richiedono autorizzazione separata. Il
ripristino della versione precedente non richiama né cancella i file già
scaricati dagli operatori.
