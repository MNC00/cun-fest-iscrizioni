import { expect, test } from "./fixtures";

test("le richieste dirette rispettano accesso e protezione delle scritture", async ({ page }) => {
  const anonimo = await page.request.get("/stanze/riepilogo", { maxRedirects: 0 });
  expect(anonimo.status()).toBe(303);
  expect((await page.request.get("/stanze", { maxRedirects: 0 })).status()).toBe(303);
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  expect((await page.request.get("/stanze/configurazione")).status()).toBe(403);
  const senzaToken = await page.request.post("/stanze/altrove", {
    form: { partecipante_id: "1", dorme_altrove: "true" },
  });
  expect(senzaToken.status()).toBe(422);
  const tokenErrato = await page.request.post("/stanze/assegnazioni/rimuovi", {
    form: { assegnazione_id: "1", token: "non-valido" },
  });
  expect(tokenErrato.status()).toBe(403);
});

test("l'operatore sceglie una proposta e vede un conflitto sopravvenuto", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Stanze", exact: true }).click();
  await page.getByRole("link", { name: "Apri persone e nuclei" }).click();
  await page.getByLabel("Cerca persona o referente").fill("CamereAlfa");
  await expect(page.getByRole("link", { name: "NucleoCamere Prova" })).toBeVisible();
  await expect(page.getByRole("link", { name: "SingoloCamera Prova" })).toBeHidden();
  await page.getByRole("link", { name: "NucleoCamere Prova" }).click();
  const nucleo = page.locator("article").filter({ has: page.getByRole("heading", { name: "Nucleo di NucleoCamere Prova" }) });
  await expect(nucleo.getByText("Zona giovani preferita.")).toBeVisible();
  const alfa = nucleo.locator("section").filter({ has: page.getByRole("heading", { name: "CamereAlfa Prova" }) });
  await expect(alfa.getByText("Forse vicino a qualcosa?")).toBeHidden();
  await alfa.getByText("Consulta preferenze e note").click();
  await expect(alfa.getByText("Forse vicino a qualcosa?")).toBeVisible();
  await expect(alfa.getByText("Qualunque, oppure no.")).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await nucleo.getByRole("button", { name: "Seleziona proposta" }).click();
  await expect(nucleo.getByText("Nessuna notte ordinaria da sistemare.").first()).toBeVisible();
  await page.getByRole("link", { name: "Persone e nuclei", exact: true }).click();
  await page.getByLabel("Stato del nucleo").selectOption("attenzione");
  await expect(page.getByRole("link", { name: "NucleoCamere Prova" })).toBeHidden();
  await page.getByLabel("Stato del nucleo").selectOption("tutti");

  await page.getByRole("link", { name: "SingoloCamera Prova" }).click();
  const singolo = page.locator("article").filter({ has: page.getByRole("heading", { name: "Nucleo di SingoloCamera Prova" }) });
  let testoConferma = "";
  page.on("dialog", async (dialog) => {
    if (dialog.message().includes("condivisione")) testoConferma = dialog.message();
    await dialog.accept();
  });
  await singolo.getByRole("button", { name: "Seleziona proposta" }).click();
  await expect(singolo.getByText("Nessuna notte ordinaria da sistemare.").first()).toBeVisible();
  page.removeAllListeners("dialog");
  expect(testoConferma).toContain("CamereAlfa Prova");
  expect(testoConferma).toContain("CamereGamma Prova");
  expect(testoConferma).toContain("2030-08-02");

  await page.getByRole("link", { name: "Logout" }).click();
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Strutture" }).click();
  await page.getByRole("link", { name: "Alloggio fittizio" }).click();
  await page.getByRole("link", { name: "Primo" }).click();
  const stanza = page.getByRole("row").filter({ hasText: "Stanza Test101" });
  await stanza.locator("summary").first().click();
  await stanza.getByLabel("Indisponibile per l'intero evento").check();
  await stanza.getByRole("button", { name: "Salva modifiche" }).click();
  await page.getByRole("link", { name: "Stanze", exact: true }).click();
  await page.getByRole("link", { name: "Alloggio fittizio" }).click();
  await page.getByRole("link", { name: "Test101" }).click();
  await expect(page.getByText("Da verificare: Struttura indisponibile").first()).toBeVisible();
  await expect(page.getByText("CamereGamma Prova").first()).toBeVisible();
  await page.getByRole("link", { name: "Panoramica" }).click();
  await page.getByRole("link", { name: "Riepilogo per stampa e download" }).click();
  await expect(page.getByRole("heading", { name: "Sistemazioni da verificare: non incluse nel file" })).toBeVisible();
  await expect(page.getByText("Struttura indisponibile").first()).toBeVisible();
  await expect(page.getByText("Preferenza camere fittizia")).toHaveCount(0);
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Scarica Excel" }).click();
  expect((await download).suggestedFilename()).toBe("sistemazioni-2030.xlsx");
  await page.evaluate(() => {
    window.print = () => { document.body.dataset.stampa = "richiesta"; };
  });
  await page.getByRole("button", { name: "Stampa" }).click();
  await expect(page.locator("body")).toHaveAttribute("data-stampa", "richiesta");
  await page.getByRole("link", { name: "Torna alle stanze" }).click();
  await page.getByRole("link", { name: "Apri persone e nuclei" }).click();
  await page.getByRole("link", { name: "SingoloCamera Prova" }).click();
  const persona = page.locator("section").filter({ has: page.getByRole("heading", { name: "CamereGamma Prova" }) }).last();
  page.once("dialog", (dialog) => dialog.accept());
  await persona.getByRole("button", { name: "Rimuovi questa notte" }).first().click();
  await expect(persona.getByText("2030-08-03:")).toBeVisible();
  await expect(persona.getByText("2030-08-02:")).toHaveCount(0);
});
