# Design

## Context

Vedere la proposta e la specifica delta. Le stanze sono ordinate per nome di edificio, piano e stanza in `app/gestione_stanze.py`; la configurazione ordina separatamente i piani nel template e il riepilogo usa un proprio ordinamento. La creazione multipla genera numeri nell'anteprima modificabile, mentre il modulo singolo richiede un nome libero.

## Goals / Non-Goals

**Goals:**

- Conservare le identità delle stanze e tutti i collegamenti durante la rinomina.
- Applicare gli stessi criteri di ordinamento ovunque i piani sono presentati in ordine.

**Non-Goals:**

- Introdurre un sistema generale di ordinamento configurabile o una migrazione dello schema.
- Imporre la convenzione ai nomi personalizzati o rinominare automaticamente dati di altre edizioni.

## Decisions

### Ordinamento condiviso

Usare una chiave condivisa che riconosce le coppie edificio/piano concordate e mantiene un ordinamento stabile e deterministico per gli altri casi. Riutilizzarla nelle viste di configurazione, nella mappa e nei riepiloghi ordinati, senza alterare la priorità funzionale delle proposte. Preservare l'allineamento tra l'ordine delle stanze e i dettagli di occupazione per notte.

Alternativa scartata: ordinare solo nel template della Villa, lasciando altre viste discordanti.

### Nomi suggeriti, non imposti

Per una nuova stanza numerica proporre almeno due cifre e, negli edifici con un solo piano al momento della creazione, il nome dell'edificio seguito da `#` e dal numero. Applicare la proposta sia alla creazione singola sia all'anteprima multipla; l'operatore può sostituirla con un nome libero. Non rinominare automaticamente stanze già create se in seguito cambia il numero di piani.

Alternativa scartata: normalizzare sempre i nomi sul server, che renderebbe impossibili nomi personalizzati validi.

### Rinomina dei dati esistenti

Fornire uno script PostgreSQL da eseguire personalmente, in un unico blocco atomico, limitato all'edizione attiva 1900 confermata. La mappa deve essere esplicita per i nomi attesi dalla configurazione precedente; includere gli zeri nei suffissi numerici e i prefissi dei tre edifici a un solo piano. Prima dell'aggiornamento verificare edizione, corrispondenze e conflitti; in caso di dati inattesi o duplicati interrompere senza cambiare nulla. Aggiornare solo il nome delle righe esistenti, preservando identificativi, assegnazioni, indisponibilità e altre edizioni. Non usare lo script precedente di ricreazione delle strutture.

Alternativa scartata: cancellare e ricreare le stanze, perché farebbe perdere i riferimenti.

## Risks / Trade-offs

- [Nomi o strutture cambiati dopo la configurazione] → Fermarsi e chiedere una verifica, senza indovinare o sovrascrivere.
- [Conflitti di nome o modifiche concorrenti] → Controlli nella stessa transazione e prova su PostgreSQL isolato.
- [Ordinamento delle stanze scollegato dai dati di occupazione] → Un unico ordine riutilizzato e test con più piani, notti e occupanti inventati.
- [Convenzione per edifici con più piani aggiunti in futuro] → Il numero di piani viene valutato al momento della proposta; i nomi restano modificabili.

## Migration Plan

Preparare e testare lo script con dati inventati su PostgreSQL isolato, inclusi conflitti e rollback; consegnarlo all'utente senza eseguirlo su Supabase. L'utente verifica progetto, edizione e backup e decide se eseguirlo. Validare la change e chiedere conferme separate prima di aggiornare le specifiche principali e distribuire; l'eventuale ripristino dei nomi richiede una procedura verificata, non la cancellazione delle stanze.
