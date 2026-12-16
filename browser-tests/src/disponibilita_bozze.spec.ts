import { expect, test } from "./fixtures";
import type { Page } from "@playwright/test";

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
}

async function creaEdificio(page: Page, nome: string) {
  await page.goto("/stanze/configurazione");
  await page.locator("summary").filter({ hasText: "Aggiungi edificio" }).click();
  await page.getByLabel("Nome edificio").fill(nome);
  await page.getByRole("button", { name: "Aggiungi edificio" }).click();
  await page.locator("summary").filter({ hasText: "Aggiungi piano" }).click();
  await page.getByLabel("Nome piano").fill("Unico");
  await page.getByRole("button", { name: "Aggiungi piano" }).click();
  await page.locator("#creazione-multipla > summary").click();
  await page.getByLabel("Quantità").fill("2");
  await page.getByRole("button", { name: "Prepara anteprima" }).click();
  await Promise.all([
    page.waitForNavigation({ waitUntil: "load" }),
    page.getByRole("button", { name: "Conferma e crea stanze" }).click(),
  ]);
  await expect(page.getByRole("status")).toContainText("Configurazione salvata");
}

test("disponibilita multiple da telefono e tastiera con blocchi residui", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page);
  await creaEdificio(page, `Disponibilita inventata ${Date.now()}`);
  await page.locator("summary").filter({ hasText: "Modifica piano" }).click();
  const modifica = page.locator("form").filter({ has: page.getByLabel("Nome piano") });
  await modifica.getByLabel("Indisponibile per l'intero evento").check();
  await modifica.getByRole("button", { name: "Salva modifiche" }).click();
  await page.getByRole("link", { name: "Gestisci disponibilita di piu stanze" }).click();
  const url = page.url();
  const tutte = page.getByLabel("Seleziona tutte le stanze del piano");
  await tutte.focus();
  await page.keyboard.press("Space");
  await expect(page.locator("#riepilogo-disponibilita")).toContainText("2 stanze");
  await page.locator('select[name="ambito"]').selectOption("intervallo");
  await page.getByLabel("Prima notte").fill("2030-08-02");
  await page.getByLabel("Ultima notte inclusa").fill("2030-08-03");
  await page.getByRole("button", { name: "Applica alle stanze selezionate" }).click();
  await expect(page.locator("#esito-disponibilita")).toContainText("Aggiornate 2 stanze");
  const righe = page.locator("tbody tr[data-stanza]");
  await expect(righe.first()).toContainText("Stanza indisponibile");
  await page.locator('select[name="azione"]').selectOption("rimuovi");
  await page.getByRole("button", { name: "Applica alle stanze selezionate" }).click();
  await expect(righe.first()).not.toContainText("Stanza indisponibile");
  await expect(righe.first()).toContainText("Piano indisponibile");
  await page.locator('select[name="ambito"]').selectOption("intero");
  await page.locator('select[name="azione"]').selectOption("indisponibile");
  await page.getByRole("button", { name: "Applica alle stanze selezionate" }).click();
  await expect(righe.first()).toContainText("Blocco intero evento");
  await page.locator('select[name="azione"]').selectOption("rimuovi");
  await page.getByRole("button", { name: "Applica alle stanze selezionate" }).click();
  await expect(righe.first()).not.toContainText("Blocco intero evento");
  await expect(righe.first()).toContainText("Piano indisponibile");
  expect(page.url()).toBe(url);
  const regione = page.getByRole("region", { name: "Disponibilita per stanza e notte" });
  expect(await regione.evaluate(el => el.scrollWidth > el.clientWidth)).toBe(true);
});

async function creaBozza(page: Page, anno: string) {
  await page.goto("/edizioni");
  await page.getByLabel("Anno della nuova bozza").fill(anno);
  await page.getByRole("button", { name: "Crea bozza", exact: true }).click();
  await expect(page.getByRole("button", { name: "Salva tutto: date e tariffe" })).toBeVisible();
}

test("bozza copia due edifici scelti senza perdere date e tariffe pendenti", async ({ page }) => {
  await login(page);
  const suffisso = Date.now();
  const nomi = ["Alfa", "Beta", "Gamma"].map(n => `Bozza ${n} ${suffisso}`);
  for (const nome of nomi) await creaEdificio(page, nome);
  await creaBozza(page, "2041");
  const bozzaUrl = page.url();
  const candidati = page.locator("#copia-strutture-bozza");
  await expect(candidati.locator("input:checked")).toHaveCount(0);
  await page.locator("#inizio-cun_fest").fill("2041-08-01");
  await page.locator("#prezzo_notte-nuova").fill("17");
  await candidati.getByLabel(new RegExp(nomi[0]!)).check();
  await candidati.getByLabel(new RegExp(nomi[2]!)).check();
  await page.getByRole("button", { name: "Copia edifici selezionati" }).click();
  await expect(page.locator("#esito-copia")).toContainText("Copiati 2 edifici");
  await expect(page.locator("#strutture-presenti li")).toHaveCount(2);
  await expect(page.locator("#strutture-presenti")).toContainText(nomi[0]!);
  await expect(page.locator("#strutture-presenti")).not.toContainText(nomi[1]!);
  await expect(page.locator("#strutture-presenti")).toContainText("2 stanze, 4 posti");
  await expect(page.locator("#inizio-cun_fest")).toHaveValue("2041-08-01");
  await expect(page.locator("#prezzo_notte-nuova")).toHaveValue("17");
  await expect(page.locator("#stato-bozza")).toContainText("2 sezioni");
  await page.getByRole("button", { name: "Salva tutto: date e tariffe" }).click();
  await expect(page.locator("#esito-globale")).toContainText("completato");
  await page.reload();
  await expect(page.locator("#strutture-presenti li")).toHaveCount(2);
  await page.getByRole("link", { name: "Controlla il riepilogo per l'attivazione" }).click();
  await expect(page.locator("#strutture-presenti")).toContainText(nomi[2]!);
  await expect(page.locator("#strutture-presenti")).toContainText("Da verificare");
  await page.goto(bozzaUrl);
  await expect(page.locator("#strutture-presenti li")).toHaveCount(2);
});

test("salvataggi mirati, globali atomici e tariffe senza duplicati", async ({ page }) => {
  await login(page);
  await creaBozza(page, "2042");
  const cun = page.locator('form[data-periodo="cun_fest"]');
  const pre = page.locator('form[data-periodo="precun"]');
  const nuova = page.locator("form[data-tariffa]").last();
  await cun.locator('[name="data_inizio"]').fill("2042-08-03");
  await pre.locator('[name="data_inizio"]').fill("2042-08-01");
  await nuova.locator('[name="prezzo_notte"]').fill("0");
  await cun.locator('[name="data_fine"]').fill("2042-08-02");
  await cun.getByRole("button").click();
  await expect(cun.locator(".esito-sezione")).toContainText("data finale precede");
  await expect(pre.locator('[name="data_inizio"]')).toHaveValue("2042-08-01");
  await expect(nuova.locator('[name="prezzo_notte"]')).toHaveValue("0");
  await cun.locator('[name="data_fine"]').fill("2042-08-05");
  await cun.getByRole("button").click();
  await expect(cun.locator(".esito-sezione")).toContainText("completato");
  await expect(pre.locator('[name="data_inizio"]')).toHaveValue("2042-08-01");
  await expect(nuova.locator('[name="prezzo_notte"]')).toHaveValue("0");
  await expect(page.locator("#stato-bozza")).toContainText("2 sezioni");
  await nuova.getByRole("button").click();
  await expect(page.locator('form[data-tariffa] input[name="tariffa_id"]').first()).not.toHaveValue("");
  await expect(page.locator("form[data-tariffa]")).toHaveCount(2);
  const esistente = page.locator("form[data-tariffa]").first();
  await esistente.getByRole("button").click();
  await expect(esistente.locator(".esito-sezione")).toContainText("completato");
  await expect(page.locator("form[data-tariffa]")).toHaveCount(2);
  await page.getByRole("button", { name: "Salva tutto: date e tariffe" }).click();
  await expect(page.locator("#esito-globale")).toContainText("completato");
  await expect(page.locator("#stato-bozza")).toHaveText("Nessuna modifica pendente.");
  await page.reload();
  await expect(page.locator("form[data-tariffa]")).toHaveCount(2);
  await expect(esistente.locator('[name="prezzo_notte"]')).toHaveValue("0E-10");
  await cun.locator('[name="data_inizio"]').fill("2042-08-04");
  await esistente.locator('[name="prezzo_notte"]').fill("non un importo");
  await page.getByRole("button", { name: "Salva tutto: date e tariffe" }).click();
  await expect(page.locator("#esito-globale")).toContainText("Importo tariffa non valido");
  await expect(cun.locator('[name="data_inizio"]')).toHaveValue("2042-08-04");
  await expect(page.locator("#stato-bozza")).toContainText("2 sezioni");
  const risposta = await page.request.get(page.url());
  expect(await risposta.text()).toContain('value="2042-08-03"');
  await esistente.locator('[name="prezzo_notte"]').fill("12");
  await page.getByRole("button", { name: "Salva tutto: date e tariffe" }).click();
  await expect(page.locator("#stato-bozza")).toHaveText("Nessuna modifica pendente.");
});

test("invii sovrapposti, modifiche durante il salvataggio ed esito rete incerto", async ({ page }) => {
  await login(page);
  await creaBozza(page, "2043");
  const cun = page.locator('form[data-periodo="cun_fest"]');
  await cun.locator('[name="data_inizio"]').fill("2043-08-01");
  let rilascia!: () => void;
  const pausa = new Promise<void>(resolve => { rilascia = resolve; });
  let invii = 0;
  await page.route("**/edizioni/*/configurazione", async route => {
    invii++;
    await pausa;
    await route.continue();
  });
  await cun.getByRole("button").click();
  await expect(cun.getByRole("button")).toBeDisabled();
  await expect(page.getByRole("button", { name: "Salva tutto: date e tariffe" })).toBeDisabled();
  await cun.evaluate(form => (form as HTMLFormElement).requestSubmit());
  await cun.locator('[name="data_inizio"]').fill("2043-08-02");
  rilascia();
  await expect(cun.locator(".esito-sezione")).toContainText("nuove modifiche pendenti");
  expect(invii).toBe(1);
  await page.unroute("**/edizioni/*/configurazione");
  await page.route("**/edizioni/*/configurazione", route => route.abort("failed"));
  await cun.getByRole("button").click();
  await expect(cun.locator(".esito-sezione")).toContainText("Esito incerto");
  await expect(cun.getByRole("button")).toBeDisabled();
  await expect(page.locator("#stato-bozza")).toContainText("1 sezioni");
  await expect(cun.locator('[name="data_inizio"]')).toHaveValue("2043-08-02");
  let avviso = false;
  page.once("dialog", async dialog => { avviso = dialog.type() === "beforeunload"; await dialog.dismiss(); });
  await page.getByRole("link", { name: "Controlla il riepilogo per l'attivazione" }).click();
  expect(avviso).toBe(true);
});

test("bozza senza fonte attiva", async ({ page }) => {
  test.skip(process.env.CUN_TEST_SENZA_FONTE !== "confermato", "Richiede la fixture senza edizione attiva.");
  await login(page);
  await creaBozza(page, "2044");
  await expect(page.getByText("Nessun edificio candidato disponibile nell'edizione attiva.")).toBeVisible();
  await expect(page.locator("#copia-strutture-bozza")).toHaveCount(0);
  await expect(page.locator("#strutture-presenti")).toHaveText("Nessun edificio nella bozza.");
  await expect(page.getByRole("button", { name: "Salva tutto: date e tariffe" })).toBeEnabled();
});

test.describe("senza JavaScript", () => {
  test.use({ javaScriptEnabled: false });
  test("form singoli compatibili e comandi non funzionanti nascosti", async ({ page }) => {
    await login(page);
    await page.goto("/edizioni");
    await page.getByLabel("Anno della nuova bozza").fill("2045");
    await page.getByRole("button", { name: "Crea bozza", exact: true }).click();
    await expect(page.locator("noscript")).toBeVisible();
    expect(await page.locator("noscript").textContent()).toContain("JavaScript non attivo:");
    await expect(page.locator("#salva-tutto-bozza")).toBeHidden();
    await expect(page.getByRole("button", { name: "Copia edifici selezionati" })).toBeDisabled();
    const form = page.locator('form[data-periodo="cun_fest"]');
    await form.locator('[name="data_inizio"]').fill("2045-08-01");
    await form.getByRole("button").click();
    await expect(form.locator('[name="data_inizio"]')).toHaveValue("2045-08-01");
    const nuova = page.locator("form[data-tariffa]").last();
    await nuova.locator('[name="prezzo_notte"]').fill("7");
    await nuova.getByRole("button").click();
    await expect(page.locator("form[data-tariffa]")).toHaveCount(2);
  });
});
