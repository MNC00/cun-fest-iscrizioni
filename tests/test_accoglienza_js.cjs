"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const codice = fs.readFileSync(path.join(__dirname, "..", "accoglienza", "avvio.js"), "utf8");

function ambiente(rispondi) {
    let tempo = 0;
    let prossimoId = 0;
    const timer = new Map();
    const richieste = [];
    const aperture = [];
    const ascoltatori = {};
    const bottone = { hidden: true, addEventListener: (nome, callback) => { ascoltatori[nome] = callback; } };
    const elementi = {
        "accoglienza": { dataset: { urlApp: "https://app.esempio.invalid/" } },
        "stato": { textContent: "" },
        "riprova": bottone,
    };
    const contesto = {
        document: {
            getElementById: (id) => elementi[id],
            addEventListener: (nome, callback) => { ascoltatori[nome] = callback; },
        },
        window: { location: { assign: (url) => aperture.push(url) } },
        URL,
        AbortController,
        Date: { now: () => tempo },
        performance: { now: () => tempo },
        setTimeout: (callback, ritardo) => {
            const id = ++prossimoId;
            timer.set(id, { callback, scadenza: tempo + ritardo });
            return id;
        },
        clearTimeout: (id) => timer.delete(id),
        fetch: (url, opzioni) => {
            richieste.push({ url: String(url), opzioni });
            return rispondi(richieste.length, opzioni);
        },
    };
    vm.runInNewContext(codice, contesto);
    return {
        richieste, aperture, elementi, ascoltatori,
        async svuota() { for (let i = 0; i < 10; i++) await Promise.resolve(); },
        async avanza(ms, eseguiTimer = true) {
            tempo += ms;
            if (eseguiTimer) {
                for (;;) {
                    const scaduto = [...timer.entries()].find(([, t]) => t.scadenza <= tempo);
                    if (!scaduto) break;
                    timer.delete(scaduto[0]);
                    scaduto[1].callback();
                    await this.svuota();
                }
            }
        },
    };
}

function risposta(dati, tipo = "application/json", ok = true) {
    return { ok, headers: { get: () => tipo }, json: async () => dati };
}

test("stato valido: verifica immediata senza credenziali e apertura homepage", async () => {
    const a = ambiente(async () => risposta({ servizio: "cun-fest-iscrizioni", stato: "pronto" }));
    await a.svuota();
    assert.equal(a.richieste.length, 1);
    assert.equal(a.richieste[0].url, "https://app.esempio.invalid/stato-avvio");
    assert.equal(a.richieste[0].opzioni.credentials, "omit");
    assert.equal(a.richieste[0].opzioni.redirect, "error");
    assert.equal(a.richieste[0].opzioni.cache, "no-store");
    assert.deepEqual(a.aperture, ["https://app.esempio.invalid/"]);
});

test("risposte intermedie, errori, redirect e rete assente non aprono la pagina", async () => {
    const risposte = [
        () => risposta({}, "text/html"),
        () => risposta({ servizio: "altro", stato: "pronto" }),
        () => risposta({}, "application/json", false),
        () => ({ ...risposta({ servizio: "cun-fest-iscrizioni", stato: "pronto" }), redirected: true }),
        () => { throw new TypeError("redirect simulato"); },
        () => { throw new TypeError("rete assente"); },
    ];
    const a = ambiente(async (n) => risposte[Math.min(n - 1, risposte.length - 1)]());
    await a.svuota();
    for (let i = 0; i < 5; i++) await a.avanza(5000);
    assert.equal(a.richieste.length, 6);
    assert.deepEqual(a.aperture, []);
});

test("dopo 120 secondi interrompe la richiesta, ignora risposte tardive e permette di riprovare", async () => {
    let completa;
    const a = ambiente((n) => n === 1
        ? new Promise((resolve) => { completa = resolve; })
        : Promise.resolve(risposta({ servizio: "cun-fest-iscrizioni", stato: "pronto" })));
    await a.avanza(120000);
    assert.equal(a.richieste[0].opzioni.signal.aborted, true);
    assert.equal(a.elementi.riprova.hidden, false);
    assert.equal(a.elementi.stato.textContent, "Il sito non è ancora pronto. Puoi riprovare.");
    completa(risposta({ servizio: "cun-fest-iscrizioni", stato: "pronto" }));
    await a.svuota();
    assert.deepEqual(a.aperture, []);
    a.ascoltatori.click();
    await a.svuota();
    assert.equal(a.richieste.length, 2);
    assert.deepEqual(a.aperture, ["https://app.esempio.invalid/"]);
});

test("dopo una sospensione controlla il tempo anche prima dell'esecuzione dei timer", async () => {
    let completa;
    const a = ambiente(() => new Promise((resolve) => { completa = resolve; }));
    await a.avanza(120001, false);
    completa(risposta({ servizio: "cun-fest-iscrizioni", stato: "pronto" }));
    await a.svuota();
    assert.deepEqual(a.aperture, []);
    assert.equal(a.elementi.riprova.hidden, false);
    assert.equal(a.richieste[0].opzioni.signal.aborted, true);
});

test("la ripresa visibile ferma una verifica sospesa oltre il limite", async () => {
    const a = ambiente(() => new Promise(() => {}));
    await a.avanza(120001, false);
    a.ascoltatori.visibilitychange();
    assert.equal(a.richieste[0].opzioni.signal.aborted, true);
    assert.equal(a.elementi.riprova.hidden, false);
});
