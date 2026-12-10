# Design

## Context

Le pagine Jinja usano Bootstrap e `static/css/style.css`; le navigazioni pubblica e operatori sono separate. Alcune pagine pubbliche, come annullamento e ricevute, non includono la navigazione condivisa. Il modulo di iscrizione usa JavaScript che dipende da ID, classi e attributi dei campi.

La bozza approvata rappresenta solo una parte del modulo pubblico; non è una validazione dell'intera app. La proposta e la specifica definiscono perimetro e requisiti.

## Goals / Non-Goals

**Goals:**

- Applicare la stessa identità visiva a pagine pubbliche e operatori senza compromettere le funzioni esistenti.
- Consentire revisioni visive per passi con dati inventati e verifiche ripetibili.

**Non-Goals:**

- Cambiare regole applicative, permessi, dati, API o servizi.
- Dichiarare conformità completa a standard di accessibilità sulla sola base dei controlli previsti.

## Decisions

- Riutilizzare Bootstrap, foglio di stile e navigazioni esistenti, introducendo stili condivisi dove utile. Non introdurre un nuovo framework: aumenterebbe dipendenze e complessità senza necessità dimostrata.
- Usare il logo originale fornito dall'utente, senza modificarne l'immagine; usare `PgSTIMM` nei testi esterni al logo e nei testi alternativi. Il blu `#385898` è una base approssimata dal JPEG, non un codice ufficiale verificato.
- Applicare gli stili anche alle pagine prive di navigazione condivisa senza aggiungere collegamenti o alterare i controlli di accesso.
- Conservare struttura, ID, nomi, attributi e classi necessari al JavaScript e ai moduli; eventuali adattamenti devono preservare il comportamento ed essere verificati. Non sostituire i controlli reali con elementi solo decorativi.
- Procedere con pagine pubbliche prima e area operatori dopo, mostrando all'utente il risultato di ciascuna fase. Prima di intervenire sull'area operatori, presentare una bozza e attendere la sua approvazione.
- Verificare a larghezze di 320, 768 e 1280 pixel: nessuno scorrimento orizzontale dell'intera pagina; le tabelle ampie possono scorrere nel contenitore. Verificare contrasto del testo secondo le soglie della specifica e focus visibile da tastiera.
- Verificare le interazioni con dati inventati e servizi simulati. Per le prove visuali usare pagine o risposte locali predisposte e bloccare richieste esterne, incluse quelle al CDN Bootstrap; non usare un ambiente reale.

## Risks / Trade-offs

- Selettori o campi modificati possono interrompere il modulo → preservare i contratti usati dal JavaScript e provare i tipi di iscrizione e la gestione dei partecipanti.
- Stili condivisi possono peggiorare tabelle e controlli operatori → verificare tutte le pagine coinvolte alle tre larghezze e mantenere lo scorrimento locale delle tabelle.
- Il caricamento da CDN o una chiamata indiretta potrebbe uscire dall'ambiente di prova → verificare prima l'isolamento effettivo e bloccare la rete; se Bootstrap non è disponibile localmente per un confronto fedele, fermarsi e concordare come procedere senza installare o scaricare nulla autonomamente.
- I test di presentazione e interazione simulata non dimostrano il comportamento dei servizi reali né l'accessibilità complessiva → indicare esplicitamente cosa è stato verificato e cosa resta escluso.

## Migration Plan

Non sono previste migrazioni dati. Il rilascio, l'eventuale ripristino e qualsiasi deploy richiedono una decisione separata dell'utente dopo la revisione.

## Verifiche e limiti

- I 33 test esistenti sono passati dopo il precontrollo locale: ambiente ripulito, SQLite in memoria, caricamento `.env` disattivato e alcune API Python di rete e sottoprocesso bloccate. Non si tratta di una sandbox del sistema operativo.
- Il confronto con le specifiche esistenti e con il diff non mostra modifiche alle regole di iscrizione o al calcolo del report. I test del report verificano il messaggio della pagina vuota, non il calcolo dei pasti né un'esportazione dal servizio reale.
- Con pagine e dati inventati, Bootstrap locale e richieste intercettate, sono state controllate 48 viste pubbliche e 54 viste operatori a 320, 768 e 1280 pixel: nessun problema rilevato dai controlli automatici applicati a contrasto, focus e scorrimento orizzontale globale. Le tabelle ampie della configurazione scorrono nel proprio contenitore.
- Sono stati provati filtri, finestra di pagamento, moduli e azioni con risposte simulate, incluso un CSV inventato; non sono stati verificati invii, pagamenti, database o integrazioni reali.
- Il controllo automatico del contrasto approssima gli sfondi e quello del focus non sostituisce una revisione completa con tastiera e tecnologie assistive. Queste prove non dimostrano la conformità complessiva dell'accessibilità.
