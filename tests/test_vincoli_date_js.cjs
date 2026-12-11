"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const codice = fs.readFileSync(path.join(__dirname, "..", "static", "js", "vincoli_date.js"), "utf8");

function elemento() {
    const ascoltatori = {};
    const attributi = {};
    return {
        value: "", min: "", max: "", disabled: false, textContent: "",
        addEventListener: (nome, callback) => { ascoltatori[nome] = callback; },
        setAttribute: (nome, valore) => { attributi[nome] = valore; },
        removeAttribute: (nome) => { delete attributi[nome]; },
        getAttribute: (nome) => attributi[nome],
        emetti: (nome) => ascoltatori[nome](),
    };
}

function ambiente(periodi) {
    const contesto = { window: {} };
    vm.runInNewContext(codice, contesto);
    const arrivo = elemento();
    const partenza = elemento();
    const nota = elemento();
    let selezionati = [];
    const controllo = contesto.window.creaControlloDate({
        arrivo, partenza, nota, periodi, eventi: () => selezionati,
    });
    return {
        arrivo, partenza, nota, controllo,
        seleziona(...eventi) { selezionati = eventi; controllo.aggiorna(); },
    };
}

const periodi = {
    precun: { min: "2026-07-28", max: "2026-07-29" },
    cun_fest: { min: "2026-08-01", max: "2026-08-03" },
    campo_famiglie: { min: "2026-07-28", max: null },
};

test("senza evento o con periodo incompleto o invertito le date sono disabilitate", () => {
    const a = ambiente({ ...periodi, invertito: { min: "2026-08-03", max: "2026-08-01" } });
    a.seleziona();
    assert.equal(a.arrivo.disabled, true);
    assert.match(a.nota.textContent, /Seleziona/);
    assert.equal(a.controllo.valida(), false);
    for (const evento of ["campo_famiglie", "mancante", "invertito"]) {
        a.seleziona("cun_fest", evento);
        assert.equal(a.arrivo.disabled, true);
        assert.match(a.nota.textContent, /non è disponibile/);
        assert.equal(a.controllo.valida(), false);
    }
});

test("eventi separati producono un intervallo continuo con estremi inclusi", () => {
    const a = ambiente(periodi);
    a.seleziona("precun", "cun_fest");
    assert.equal(a.arrivo.disabled, false);
    assert.equal(a.arrivo.min, "2026-07-28");
    assert.equal(a.partenza.max, "2026-08-03");
    a.arrivo.value = "2026-07-30";
    a.partenza.value = "2026-08-03";
    assert.equal(a.controllo.valida(), true);
});

test("date esterne o invertite restano visibili e bloccano fino alla correzione", () => {
    const a = ambiente(periodi);
    a.seleziona("precun", "cun_fest");
    a.arrivo.value = "2026-07-30";
    a.partenza.value = "2026-08-03";
    a.seleziona("cun_fest");
    assert.equal(a.arrivo.value, "2026-07-30");
    assert.match(a.nota.textContent, /fuori dal periodo/);
    assert.equal(a.arrivo.getAttribute("aria-invalid"), "true");
    assert.equal(a.controllo.valida(), false);
    a.arrivo.value = "2026-08-02";
    a.partenza.value = "2026-08-01";
    a.partenza.emetti("change");
    assert.match(a.nota.textContent, /precedere/);
    assert.equal(a.controllo.valida(), false);
    a.partenza.value = "2026-08-02";
    a.partenza.emetti("input");
    assert.equal(a.controllo.valida(), true);
    assert.equal(a.arrivo.getAttribute("aria-invalid"), undefined);
    a.seleziona("campo_famiglie");
    assert.equal(a.arrivo.value, "2026-08-02");
    assert.equal(a.arrivo.disabled, true);
});

test("date mancanti sono segnalate al tentativo di invio", () => {
    const a = ambiente(periodi);
    a.seleziona("cun_fest");
    assert.equal(a.controllo.valida(), false);
    assert.match(a.nota.textContent, /Inserisci/);
});
