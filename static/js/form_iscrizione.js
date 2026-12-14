document.addEventListener("DOMContentLoaded", function () {
    const container = document.getElementById("partecipanti-container");
    const template = document.getElementById("template-partecipante");
    const btnAggiungi = document.getElementById("btn-aggiungi-partecipante");
    const nessunPartecipanteMsg = document.getElementById("nessun-partecipante-msg");
    const form = document.getElementById("form-iscrizione");
    const alertBox = document.getElementById("alert-box");

    let partecipanteCounter = 0;

    function aggiornaIndici() {
        const blocchi = container.querySelectorAll(".partecipante-block");
        blocchi.forEach((blocco, idx) => {
            blocco.querySelector(".partecipante-index").textContent = idx + 1;
            const btnRimuovi = blocco.querySelector(".btn-rimuovi-partecipante");
            btnRimuovi.classList.toggle("d-none", blocchi.length <= 1);
            btnRimuovi.disabled = blocchi.length <= 1;
        });
        nessunPartecipanteMsg.classList.toggle("d-none", blocchi.length > 0);
    }

    function aggiungiPartecipante() {
        partecipanteCounter += 1;
        const clone = template.content.cloneNode(true);
        const blocco = clone.querySelector(".partecipante-block");

        // Rende univoci gli id/for dei checkbox per evitare duplicati nel DOM
        blocco.querySelectorAll("[id]").forEach((el) => {
            const nuovoId = el.id + "-" + partecipanteCounter;
            el.id = nuovoId;
        });
        blocco.querySelectorAll("label[for]").forEach((label) => {
            label.setAttribute("for", label.getAttribute("for") + "-" + partecipanteCounter);
        });
        blocco.querySelectorAll('[data-field="modalita_iscrizione"]').forEach((radio) => {
            radio.name = "modalita-iscrizione-" + partecipanteCounter;
        });
        blocco.querySelectorAll('[data-field="flag_cena_ristorante_domenica"]').forEach((radio) => {
            radio.name = "cena-domenica-" + partecipanteCounter;
        });

        const checkModalitaNormale = blocco.querySelector('[data-field="modalita_iscrizione"][value="normale"]');
        const checkModalitaPranzo = blocco.querySelector('[data-field="modalita_iscrizione"][value="pranzo_cun"]');
        const blocchiEventiNormali = blocco.querySelectorAll(".blocco-eventi-normali");
        const blocchiPranzoCun = blocco.querySelectorAll(".blocco-pranzo-cun");
        const checkPrecun = blocco.querySelector('[data-field="flag_precun"]');
        const checkCampoFamiglie = blocco.querySelector('[data-field="flag_campo_famiglie"]');
        const checkCunFest = blocco.querySelector('[data-field="flag_cun_fest"]');
        const checkBoscoDomenica = blocco.querySelector('[data-field="flag_bosco_domenica"]');
        const pastoPartenza = blocco.querySelector('[data-field="pasto_partenza"]');
        const msgBoscoDomenica = blocco.querySelector(".msg-bosco-domenica");
        const campoCenaDomenica = blocco.querySelector(".campo-cena-domenica");
        const campoBoscoDomenica = blocco.querySelector(".campo-bosco-domenica");
        const btnRimuovi = blocco.querySelector(".btn-rimuovi-partecipante");
        const inputDataArrivo = blocco.querySelector('[data-field="data_arrivo"]');
        const inputDataPartenza = blocco.querySelector('[data-field="data_partenza"]');
        const notaDateEvento = blocco.querySelector(".nota-date-evento");

        inputDataArrivo.setAttribute("aria-describedby", notaDateEvento.id);
        inputDataPartenza.setAttribute("aria-describedby", notaDateEvento.id);
        const controlloDate = window.creaControlloDate({
            arrivo: inputDataArrivo,
            partenza: inputDataPartenza,
            nota: notaDateEvento,
            periodi: window.PERIODI_EVENTI,
            eventi: () => {
                const componenti = [];
                if (checkPrecun && checkPrecun.checked) componenti.push("precun");
                if (checkCampoFamiglie && checkCampoFamiglie.checked) componenti.push("campo_famiglie");
                if (checkCunFest && checkCunFest.checked) componenti.push("cun_fest");
                return componenti;
            },
        });
        const aggiornaVincoliData = controlloDate.aggiorna;
        const controlloPartenza = window.creaControlloPartenza({
            partenza: inputDataPartenza,
            pasto: pastoPartenza,
            checkboxBosco: checkBoscoDomenica,
            campoBosco: campoBoscoDomenica,
            messaggioBosco: msgBoscoDomenica,
            campoCena: campoCenaDomenica,
        });
        function aggiornaDateEPartenza() {
            aggiornaVincoliData();
            controlloPartenza.aggiorna();
        }
        blocco.validaDate = () => checkModalitaPranzo.checked || controlloDate.valida();

        // PreCunFest e Campo Famiglie sono mutuamente esclusivi (si svolgono in contemporanea)
        if (checkPrecun && checkCampoFamiglie) {
            checkPrecun.addEventListener("change", function () {
                if (checkPrecun.checked) checkCampoFamiglie.checked = false;
                aggiornaDateEPartenza();
            });
            checkCampoFamiglie.addEventListener("change", function () {
                if (checkCampoFamiglie.checked) checkPrecun.checked = false;
                aggiornaDateEPartenza();
            });
        }
        if (checkCunFest) {
            checkCunFest.addEventListener("change", aggiornaDateEPartenza);
        }

        function aggiornaModalitaIscrizione() {
            const isPranzoCun = checkModalitaPranzo && checkModalitaPranzo.checked;
            blocchiEventiNormali.forEach((el) => {
                el.classList.toggle("d-none", isPranzoCun);
                el.querySelectorAll("input, select, textarea").forEach((campo) => {
                    campo.disabled = isPranzoCun;
                });
            });
            blocchiPranzoCun.forEach((el) => el.classList.toggle("d-none", !isPranzoCun));
            if (!isPranzoCun) {
                aggiornaDateEPartenza();
                // Il toggle qui sopra su blocchiEventiNormali rimuove "d-none" anche dal
                // blocco cena-domenica (ne fa parte): va ripristinato in base al flag
                // di pernottamento, ma non deve renderlo visibile fuori dall'ultimo giorno.
                controlloPartenza.aggiorna();
            }
        }

        if (checkModalitaNormale && checkModalitaPranzo) {
            checkModalitaNormale.addEventListener("change", aggiornaModalitaIscrizione);
            checkModalitaPranzo.addEventListener("change", aggiornaModalitaIscrizione);
        }
        aggiornaModalitaIscrizione();

        btnRimuovi.addEventListener("click", function () {
            if (getTipoIscrizione() === "singola" || container.querySelectorAll(".partecipante-block").length <= 1) {
                return;
            }
            blocco.remove();
            aggiornaIndici();
        });

        container.appendChild(blocco);
        aggiornaIndici();
    }

    btnAggiungi.addEventListener("click", function () {
        if (getTipoIscrizione() !== "singola") aggiungiPartecipante();
    });

    // Aggiunge un primo partecipante di default
    aggiungiPartecipante();

    // --- Gestione tipo di iscrizione (singola / famiglia / estensione) ---
    const radioTipoIscrizione = document.querySelectorAll('input[name="tipo_iscrizione"]');
    const campiReferenteNome = document.querySelectorAll(".campo-referente-nome");
    const campiReferenteContatto = document.querySelectorAll(".campo-referente-contatto");
    const campoFamigliaEsistente = document.querySelector(".campo-famiglia-esistente");
    const campoPreferenzaNucleo = document.querySelector(".campo-preferenza-nucleo");
    const inputFamigliaEsistente = campoFamigliaEsistente.querySelector("input");
    const inputReferenteEmail = document.querySelector('input[name="referente_email"]');
    const titoloSezioneReferente = document.getElementById("titolo-sezione-referente");
    const sottotitoloSezioneReferente = document.getElementById("sottotitolo-sezione-referente");
    const titoloSezionePartecipanti = document.getElementById("titolo-sezione-partecipanti");

    const TESTI_MODALITA = {
        singola: {
            titoloReferente: "I tuoi dati di contatto",
            sottotitoloReferente: "Nome e cognome verranno presi automaticamente dal partecipante qui sotto.",
            titoloPartecipanti: "Il tuo partecipante",
        },
        famiglia: {
            titoloReferente: "Referente del nucleo familiare",
            sottotitoloReferente: "Questi dati identificano la famiglia e verranno usati per le comunicazioni.",
            titoloPartecipanti: "Partecipanti della famiglia",
        },
        estensione: {
            titoloReferente: "Identifica il tuo nucleo familiare",
            sottotitoloReferente: "Inserisci l'email usata per la prima iscrizione: i nuovi partecipanti verranno aggiunti a quella famiglia.",
            titoloPartecipanti: "Nuovi partecipanti da aggiungere al nucleo",
        },
    };

    function getTipoIscrizione() {
        const scelto = document.querySelector('input[name="tipo_iscrizione"]:checked');
        return scelto ? scelto.value : "singola";
    }

    function impostaSezione(elementi, mostra) {
        elementi.forEach((el) => {
            el.classList.toggle("d-none", !mostra);
            el.querySelectorAll("input, select, textarea").forEach((campo) => {
                campo.disabled = !mostra;
            });
        });
    }

    function aggiornaTipoIscrizione() {
        const tipo = getTipoIscrizione();
        const testi = TESTI_MODALITA[tipo] || TESTI_MODALITA.singola;

        impostaSezione(campiReferenteNome, tipo === "famiglia");
        impostaSezione(campiReferenteContatto, tipo !== "estensione");
        impostaSezione([campoFamigliaEsistente], tipo === "estensione");
        impostaSezione([campoPreferenzaNucleo], tipo !== "singola");

        inputFamigliaEsistente.required = tipo === "estensione";
        inputReferenteEmail.required = tipo !== "estensione";

        titoloSezioneReferente.textContent = testi.titoloReferente;
        sottotitoloSezioneReferente.textContent = testi.sottotitoloReferente;
        titoloSezionePartecipanti.textContent = testi.titoloPartecipanti;

        btnAggiungi.classList.toggle("d-none", tipo === "singola");

        if (tipo === "singola") {
            const blocchi = container.querySelectorAll(".partecipante-block");
            blocchi.forEach((blocco, idx) => {
                if (idx > 0) blocco.remove();
            });
            if (container.querySelectorAll(".partecipante-block").length === 0) {
                aggiungiPartecipante();
            }
            aggiornaIndici();
        }
    }

    radioTipoIscrizione.forEach((radio) => radio.addEventListener("change", aggiornaTipoIscrizione));
    aggiornaTipoIscrizione();

    const ETICHETTE_CAMPI = {
        nome: "nome",
        cognome: "cognome",
        genere: "genere",
        email: "email",
        telefono: "telefono",
        data_arrivo: "data di arrivo",
        data_partenza: "data di partenza",
        data_nascita: "data di nascita",
        pasto_arrivo: "pasto di arrivo",
        pasto_partenza: "pasto di partenza",
    };

    function formattaErroreValidazione(errore) {
        const posizione = Array.isArray(errore.loc) ? errore.loc : [];
        const indicePartecipante = posizione.indexOf("partecipanti");
        const campo = [...posizione].reverse().find((parte) => typeof parte === "string");
        const etichetta = ETICHETTE_CAMPI[campo];
        let messaggio = String(errore.msg || "Verifica i dati inseriti.").replace(/^Value error, /, "");

        if (errore.type === "missing" || messaggio === "Field required") {
            messaggio = "Campo obbligatorio.";
        } else if (errore.type === "literal_error") {
            messaggio = "Seleziona una delle opzioni disponibili.";
        } else if (errore.type && errore.type.startsWith("date_") || /valid date/i.test(messaggio)) {
            messaggio = "Inserisci una data valida.";
        } else if (/valid email/i.test(messaggio)) {
            messaggio = "Inserisci un indirizzo email valido.";
        }

        if (!etichetta) return messaggio;
        const partecipante = indicePartecipante >= 0 ? posizione[indicePartecipante + 1] : null;
        const prefisso = Number.isInteger(partecipante) ? `Partecipante ${partecipante + 1}, ` : "";
        return `${prefisso}${etichetta}: ${messaggio}`;
    }

    function mostraAlert(tipo, messaggio) {
        const alert = document.createElement("div");
        alert.className = `alert alert-${tipo}`;
        alert.setAttribute("role", "alert");

        const messaggi = Array.isArray(messaggio)
            ? messaggio.map(formattaErroreValidazione)
            : [String(messaggio)];
        if (messaggi.length === 1) {
            alert.textContent = messaggi[0];
        } else {
            const elenco = document.createElement("ul");
            elenco.className = "mb-0";
            messaggi.forEach((testo) => {
                const elemento = document.createElement("li");
                elemento.textContent = testo;
                elenco.appendChild(elemento);
            });
            alert.appendChild(elenco);
        }

        alertBox.replaceChildren(alert);
    }

    function raccogliPartecipanti() {
        const blocchi = container.querySelectorAll(".partecipante-block");
        const partecipanti = [];

        blocchi.forEach((blocco) => {
            const getVal = (field) => {
                const el = blocco.querySelector('[data-field="' + field + '"]');
                return el ? el.value : null;
            };
            const getChecked = (field) => {
                const el = blocco.querySelector('[data-field="' + field + '"]');
                return el ? el.checked : false;
            };

            const modalitaEl = blocco.querySelector('[data-field="modalita_iscrizione"]:checked');
            const soloPranzoCun = modalitaEl ? modalitaEl.value === "pranzo_cun" : false;
            const boscoDomenica = soloPranzoCun ? false : getChecked("flag_bosco_domenica");
            const cenaRistoranteEl = blocco.querySelector('[data-field="flag_cena_ristorante_domenica"]:checked');
            const cenaRistorante = boscoDomenica && cenaRistoranteEl ? cenaRistoranteEl.value === "true" : null;

            partecipanti.push({
                nome: getVal("nome"),
                cognome: getVal("cognome"),
                genere: getVal("genere"),
                preferenza_stanza: getVal("preferenza_stanza") || null,
                data_nascita: getVal("data_nascita") || null,
                luogo_nascita: getVal("luogo_nascita") || null,
                zona_provenienza: getVal("zona_provenienza") || null,
                data_arrivo: soloPranzoCun ? null : (getVal("data_arrivo") || null),
                data_partenza: soloPranzoCun ? null : (getVal("data_partenza") || null),
                pasto_arrivo: soloPranzoCun ? "nessuno" : getVal("pasto_arrivo"),
                pasto_partenza: soloPranzoCun ? "nessuno" : getVal("pasto_partenza"),
                flag_solo_pranzo_cun: soloPranzoCun,
                flag_precun: soloPranzoCun ? false : getChecked("flag_precun"),
                flag_campo_famiglie: soloPranzoCun ? false : getChecked("flag_campo_famiglie"),
                flag_cun_fest: soloPranzoCun ? false : getChecked("flag_cun_fest"),
                flag_bosco_domenica: boscoDomenica,
                flag_cena_ristorante_domenica: cenaRistorante,
                note: getVal("note") || null,
                fascia_prezzo: "Altro",
            });
        });

        return partecipanti;
    }

    form.addEventListener("submit", function (event) {
        event.preventDefault();
        alertBox.innerHTML = "";

        const formData = new FormData(form);
        const partecipanti = raccogliPartecipanti();

        if (partecipanti.length === 0) {
            mostraAlert("warning", "Aggiungi almeno un partecipante prima di inviare l'iscrizione.");
            return;
        }
        const blocchi = container.querySelectorAll(".partecipante-block");
        if (![...blocchi].every((blocco) => blocco.validaDate())) {
            mostraAlert("warning", "Controlla le date e i periodi degli eventi selezionati.");
            return;
        }
        if (partecipanti.some((partecipante) => !partecipante.genere)) {
            mostraAlert("warning", "Seleziona il genere per ogni partecipante, anche scegliendo «Preferisco non indicarlo».");
            return;
        }

        const payload = {
            partecipanti: partecipanti,
            preferenza_stanza_nucleo: formData.get("preferenza_stanza_nucleo") || null,
        };

        const tipo = getTipoIscrizione();
        if (tipo === "estensione") {
            payload.famiglia_esistente_email = formData.get("famiglia_esistente_email");
        } else {
            payload.referente = {
                nome: tipo === "singola" ? partecipanti[0].nome : formData.get("referente_nome"),
                cognome: tipo === "singola" ? partecipanti[0].cognome : formData.get("referente_cognome"),
                email: formData.get("referente_email"),
                telefono: formData.get("referente_telefono") || null,
            };
        }

        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;

        fetch("/iscriviti", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        })
            .then((response) => {
                return response.json().then((data) => ({ ok: response.ok, data }));
            })
            .then(({ ok, data }) => {
                if (ok) {
                    mostraAlert(
                        data.avviso_email ? "warning" : "success",
                        "Iscrizione registrata, partecipanti registrati: " +
                            data.partecipanti_ids.length +
                            (data.avviso_email ? ". " + data.avviso_email : "")
                    );
                    form.reset();
                    container.innerHTML = "";
                    partecipanteCounter = 0;
                    aggiungiPartecipante();
                    aggiornaTipoIscrizione();
                } else {
                    const dettaglio = data.detail || "Errore durante l'invio dell'iscrizione.";
                    mostraAlert("danger", Array.isArray(dettaglio) ? dettaglio : "Errore: " + dettaglio);
                }
            })
            .catch(() => {
                mostraAlert("danger", "Errore di rete: impossibile contattare il server.");
            })
            .finally(() => {
                submitBtn.disabled = false;
            });
    });
});
