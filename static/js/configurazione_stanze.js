(() => {
    const contenitore = document.getElementById("gruppi-stanze");
    const gruppi = document.getElementById("elenco-gruppi");
    const modello = document.getElementById("modello-gruppo");
    const anteprima = document.getElementById("anteprima-stanze");
    const righe = document.getElementById("righe-anteprima");
    const erroreGruppi = document.getElementById("errore-gruppi");
    const erroreAnteprima = document.getElementById("errore-anteprima");
    const salva = document.getElementById("salva-multiple");
    const nomiEsistenti = new Set(JSON.parse(contenitore.dataset.esistenti));
    const nomeSingolo = document.getElementById("nome-nuova-stanza");

    function nomeProposto(numero) {
        return contenitore.dataset.prefisso + String(numero).padStart(2, "0");
    }

    let numeroSingolo = 1;
    while (nomiEsistenti.has(nomeProposto(numeroSingolo))) numeroSingolo++;
    nomeSingolo.value = nomeProposto(numeroSingolo);

    function aggiungiGruppo() {
        const ultimo = gruppi.querySelector(".gruppo-creazione:last-child");
        const frammento = modello.content.cloneNode(true);
        const gruppo = frammento.querySelector(".gruppo-creazione");
        if (ultimo) {
            const inizio = Number(ultimo.querySelector(".inizio").value);
            const quantita = Number(ultimo.querySelector(".quantita").value);
            if (Number.isSafeInteger(inizio + quantita) && inizio > 0 && quantita > 0) {
                gruppo.querySelector(".inizio").value = inizio + quantita;
            }
        }
        gruppo.querySelector(".rimuovi-gruppo").addEventListener("click", () => {
            gruppo.remove();
            anteprima.hidden = true;
        });
        gruppo.addEventListener("input", () => { anteprima.hidden = true; });
        gruppi.appendChild(frammento);
        anteprima.hidden = true;
    }

    function controllaAnteprima() {
        const nomi = new Set();
        let posti = 0;
        let errore = "";
        for (const riga of righe.querySelectorAll("tr")) {
            const nome = riga.querySelector(".nome-stanza").value.trim();
            const capienza = Number(riga.querySelector(".capienza-stanza").value);
            if (!nome || !Number.isSafeInteger(capienza) || capienza <= 0) {
                errore = "Inserisci un nome e una capienza intera positiva per ogni stanza.";
            } else if (nomi.has(nome) || nomiEsistenti.has(nome)) {
                errore = `Il nome "${nome}" è già presente nell'anteprima o nel piano.`;
            }
            nomi.add(nome);
            if (Number.isSafeInteger(capienza) && capienza > 0) posti += capienza;
        }
        const numero = righe.querySelectorAll("tr").length;
        document.getElementById("totale-stanze").textContent = `${numero} stanze · ${posti} posti`;
        erroreAnteprima.textContent = errore;
        salva.disabled = Boolean(errore) || numero === 0;
        return !salva.disabled;
    }

    function aggiungiRiga(nome, capienza) {
        const riga = document.createElement("tr");
        for (const [valore, classe, etichetta, tipo] of [
            [nome, "nome-stanza", "Nome stanza", "text"],
            [capienza, "capienza-stanza", "Capienza stanza", "number"],
        ]) {
            const cella = document.createElement("td");
            const input = document.createElement("input");
            input.className = `form-control ${classe}`;
            input.type = tipo;
            input.value = valore;
            input.required = true;
            input.setAttribute("aria-label", etichetta);
            if (tipo === "number") {
                input.min = "1";
                input.step = "1";
            }
            input.addEventListener("input", controllaAnteprima);
            cella.appendChild(input);
            riga.appendChild(cella);
        }
        righe.appendChild(riga);
    }

    document.getElementById("aggiungi-gruppo").addEventListener("click", aggiungiGruppo);
    document.getElementById("genera-anteprima").addEventListener("click", () => {
        erroreGruppi.textContent = "";
        const configurazioni = [];
        for (const gruppo of gruppi.querySelectorAll(".gruppo-creazione")) {
            const quantita = Number(gruppo.querySelector(".quantita").value);
            const capienza = Number(gruppo.querySelector(".capienza").value);
            const inizio = Number(gruppo.querySelector(".inizio").value);
            if (![quantita, capienza, inizio, inizio + quantita - 1].every(
                (valore) => Number.isSafeInteger(valore) && valore > 0
            )) {
                erroreGruppi.textContent = "Inserisci quantità, capienza e numero iniziale interi positivi.";
                anteprima.hidden = true;
                return;
            }
            configurazioni.push({ quantita, capienza, inizio });
        }
        if (!configurazioni.length) {
            erroreGruppi.textContent = "Aggiungi almeno un gruppo di stanze.";
            anteprima.hidden = true;
            return;
        }
        if (configurazioni.reduce((totale, gruppo) => totale + gruppo.quantita, 0) > 500) {
            erroreGruppi.textContent = "Puoi creare al massimo 500 stanze per operazione.";
            anteprima.hidden = true;
            return;
        }
        righe.replaceChildren();
        for (const configurazione of configurazioni) {
            for (let indice = 0; indice < configurazione.quantita; indice++) {
                aggiungiRiga(nomeProposto(configurazione.inizio + indice), String(configurazione.capienza));
            }
        }
        anteprima.hidden = false;
        controllaAnteprima();
    });

    salva.addEventListener("click", async () => {
        if (!controllaAnteprima()) return;
        const stanze = Array.from(righe.querySelectorAll("tr"), (riga) => ({
            nome: riga.querySelector(".nome-stanza").value.trim(),
            capienza: Number(riga.querySelector(".capienza-stanza").value),
        }));
        salva.disabled = true;
        try {
            const risposta = await fetch("/stanze/configurazione/multipla", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ piano_id: Number(contenitore.dataset.piano), stanze, token: contenitore.dataset.token }),
            });
            if (!risposta.headers.get("content-type")?.includes("application/json")) {
                throw new Error("Risposta inattesa.");
            }
            const dati = await risposta.json();
            if (!risposta.ok) {
                erroreAnteprima.textContent = typeof dati.detail === "string"
                    ? dati.detail : "Dati non validi: controlla nomi e capienze.";
                salva.disabled = false;
                return;
            }
            window.location.assign(dati.url);
        } catch (errore) {
            erroreAnteprima.textContent = "Esito non certo. Ricarica e verifica le stanze prima di riprovare.";
            salva.disabled = false;
        }
    });
    aggiungiGruppo();
})();
