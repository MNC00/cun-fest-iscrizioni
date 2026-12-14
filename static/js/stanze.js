(() => {
    const esito = document.getElementById("esito-stanze");
    const mostra = (messaggio, errore = false) => {
        esito.textContent = messaggio;
        esito.className = errore ? "alert alert-danger" : "alert alert-success";
    };

    async function assegna(intervalli) {
        let conferma = null;
        try {
            while (true) {
                const risposta = await fetch("/stanze/assegnazioni", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ intervalli, token: TOKEN_STANZE, conferma }),
                });
                const dati = await risposta.json();
                if (risposta.ok) {
                    mostra("Assegnazione salvata. Aggiornamento della pagina...");
                    window.location.reload();
                    return;
                }
                if (dati.status === "conferma_richiesta") {
                    const dettagli = dati.dettagli.map((riga) =>
                        `${riga.notte} — ${riga.stanza}: ${riga.persone.map((p) =>
                            `${p.nome} (${p.genere})`).join(", ")}`,
                    );
                    const messaggio = [...dati.avvisi, ...dettagli, "Confermi questa condivisione?"].join("\n");
                    if (!window.confirm(messaggio)) {
                        mostra("Assegnazione non salvata.", true);
                        return;
                    }
                    conferma = dati.conferma;
                    continue;
                }
                const errore = typeof dati.detail === "string" ? dati.detail : "Dati non validi: controlla l'intervallo.";
                mostra(errore, true);
                return;
            }
        } catch (errore) {
            mostra("Esito non certo. Ricarica la pagina e verifica le assegnazioni prima di riprovare.", true);
        }
    }

    document.querySelectorAll(".conferma-proposta").forEach((pulsante) => {
        pulsante.addEventListener("click", () => assegna(JSON.parse(pulsante.dataset.intervalli)));
    });
    document.querySelectorAll(".assegnazione-manuale").forEach((form) => {
        form.addEventListener("submit", (evento) => {
            evento.preventDefault();
            const campi = new FormData(form);
            assegna([{
                partecipante_id: Number(form.dataset.persona),
                stanza_id: Number(campi.get("stanza_id")),
                arrivo: campi.get("arrivo"),
                partenza: campi.get("partenza"),
                sostituisci: campi.has("sostituisci"),
            }]);
        });
    });
    document.querySelectorAll(".rimozione-assegnazione").forEach((form) => {
        form.addEventListener("submit", (evento) => {
            if (!window.confirm("Rimuovere questa assegnazione per la notte indicata?")) {
                evento.preventDefault();
            }
        });
    });
    const ricerca = document.getElementById("cerca-stanze");
    const filtro = document.getElementById("filtro-stanze");
    const filtra = () => {
        const testo = ricerca.value.trim().toLocaleLowerCase();
        document.querySelectorAll(".gruppo-stanze").forEach((gruppo) => {
            const corrisponde = gruppo.dataset.ricerca.toLocaleLowerCase().includes(testo);
            const stato = filtro.value === "tutti" || (filtro.value === "attenzione") === (gruppo.dataset.attenzione === "si");
            gruppo.classList.toggle("d-none", !corrisponde || !stato);
        });
    };
    ricerca.addEventListener("input", filtra);
    filtro.addEventListener("change", filtra);
})();
