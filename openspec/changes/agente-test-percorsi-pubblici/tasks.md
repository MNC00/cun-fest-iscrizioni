# Tasks

## 1. Preparazione concordata

- [x] 1.1 Richiedere conferma esplicita per l'installazione di Playwright, browser e agenti ufficiali; verificare che la scelta e le versioni siano documentate prima di procedere.
- [ ] 1.2 Predisporre la configurazione di sviluppo TypeScript separata e adattare le istruzioni degli agenti ufficiali per VS Code, senza strumenti browser diretti o server MCP incorporati; verificare struttura e versioni senza avviare app o servizi.
- [ ] 1.3 Creare la skill locale con perimetro pubblico, obbligo di passare dall'entry point controllata e divieto di interventi amministrativi; verificare che richiami anche i limiti dell'healer.
- [ ] 1.4 Verificare che gli strumenti effettivamente assegnati agli agenti non consentano accessi browser alternativi all'interfaccia controllata; se non è possibile garantirlo, bloccare l'uso degli agenti e segnalare il limite.

## 2. Guardrail di campagna

- [ ] 2.1 Implementare il preflight bloccante prima dell'avvio browser con attestazione esplicita della destinazione e dell'isolamento effettivamente verificato; testare configurazione assente, incompleta, contraddittoria e destinazione diversa senza contattare servizi.
- [ ] 2.2 Implementare controllo di origini, redirect, metodi e percorsi autorizzati nella suite; verificare con test locali fittizi che azioni amministrative e destinazioni diverse siano bloccate.
- [ ] 2.3 Implementare il controllo dell'edizione autorizzata prima delle scritture, bloccandole quando una verifica affidabile e non invasiva non è disponibile; testare edizione sconosciuta, diversa e cambiata senza accedere a dati reali.
- [ ] 2.4 Implementare un registro persistente e atomico che prenoti ogni tentativo prima dell'invio, con limite di 50, esclusione delle esecuzioni concorrenti e blocco su esito incerto; verificare limite, riavvio, concorrenza, timeout e assenza di retry con dati inventati.
- [ ] 2.5 Documentare la verifica indipendente dell'isolamento, le autorizzazioni, il registro e i limiti dei guardrail; controllare che le istruzioni non richiedano lettura di credenziali, dati personali o backup.

## 3. Scenari pubblici e risultati

- [ ] 3.1 Preparare scenari e asserzioni di iscrizione singola, familiare e a nucleo esistente, date/eventi validi e non validi, correzioni e doppio invio controllato; verificare i casi con dati fittizi in un ambiente isolato approvato.
- [ ] 3.2 Preparare scenari di annullamento e ricevute fittizie solo con un meccanismo approvato e isolato per ottenere link di test; verificare che i casi senza prerequisiti siano riportati come non verificati.
- [ ] 3.3 Produrre il rapporto con successi, fallimenti, casi non eseguiti e integrazioni simulate; testare che tracce, log e rapporti non contengano credenziali, dati personali, ricevute o token fittizi usati come sentinelle.
- [ ] 3.4 Documentare limiti, risultati attesi e procedura di revisione umana di asserzioni e test saltati; verificare che i passaggi non dichiarino verificata un'integrazione simulata.

## 4. Integrazione e prove autorizzate

- [ ] 4.1 Eseguire i test di guardrail e la verifica integrata più circoscritta solo dopo aver verificato isolamento e dati fittizi; riportare comandi, esiti e scenari non verificabili.
- [ ] 4.2 Prima di qualsiasi prova sull'ambiente richiesto, verificare e documentare senza segreti l'effettivo isolamento di configurazione, database, email, storage e Drive interessati; in caso di dubbio interrompere e chiedere una soluzione separata.
- [ ] 4.3 Richiedere autorizzazione esplicita per le prove effettive, eseguire un piccolo campione solo se tutti i prerequisiti sono soddisfatti e verificare esiti ed effetti senza dati personali.
- [ ] 4.4 Solo dopo revisione del campione e ulteriore conferma, estendere la campagna entro i 50 tentativi complessivi, senza cancellare edizioni; fornire rapporto e limiti residui.
