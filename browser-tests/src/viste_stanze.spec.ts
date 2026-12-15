import { expect, test } from "./fixtures";

for (const width of [1280, 768, 390]) {
  test(`navigazione stanze e ricerca a ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/login");
    await page.getByLabel("Username").fill("operatore-fittizio");
    await page.getByLabel("Password").fill("accesso-fittizio");
    await page.getByRole("button", { name: "Accedi" }).click();
    await page.getByRole("link", { name: "Stanze", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Occupazione per edificio e notte" })).toBeVisible();
    if (width === 390) {
      const tabella = page.getByRole("region", { name: "Occupazione per edificio e notte" });
      const intestazione = tabella.getByRole("rowheader", { name: "Alloggio fittizio" });
      const posizionePrima = await intestazione.boundingBox();
      await tabella.focus();
      await page.keyboard.press("ArrowRight");
      await expect.poll(() => tabella.evaluate((elemento) => elemento.scrollLeft)).toBeGreaterThan(0);
      await tabella.evaluate((elemento) => { elemento.scrollLeft = elemento.scrollWidth; });
      await expect.poll(() => tabella.evaluate((elemento) => elemento.scrollLeft)).toBeGreaterThan(50);
      const posizioneDopo = await intestazione.boundingBox();
      expect(Math.abs(posizionePrima!.x - posizioneDopo!.x)).toBeLessThan(4);
    }

    await page.getByRole("link", { name: "Alloggio fittizio" }).click();
    await page.getByRole("link", { name: "Test101" }).click();
    await expect(page.locator("details").filter({ hasText: "Stanza Test101" })).toHaveAttribute("open", "");
    await page.getByRole("link", { name: "Persone e nuclei da sistemare" }).click();
    await expect(page.getByText("Forse vicino a qualcosa?")).toHaveCount(0);
    await page.getByLabel("Cerca persona o referente").fill("CamereAlfa");
    await expect(page.getByRole("link", { name: "NucleoCamere Prova" })).toBeVisible();
    await expect(page.getByRole("link", { name: "SingoloCamera Prova" })).toBeHidden();
    await page.getByRole("link", { name: "NucleoCamere Prova" }).click();
    const persona = page.locator("section").filter({ has: page.getByRole("heading", { name: "CamereAlfa Prova" }) }).last();
    await expect(persona.getByText("Forse vicino a qualcosa?")).toBeHidden();
    await persona.getByText("Consulta preferenze e note").click();
    await expect(persona.getByText("Forse vicino a qualcosa?")).toBeVisible();
  });
}

for (const percorso of ["stanza", "persona"]) {
  test(`riepilogo e annullamento partendo da ${percorso}`, async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel("Username").fill("operatore-fittizio");
    await page.getByLabel("Password").fill("accesso-fittizio");
    await page.getByRole("button", { name: "Accedi" }).click();
    await page.getByRole("link", { name: "Stanze", exact: true }).click();
    if (percorso === "stanza") {
      await page.getByRole("link", { name: "Alloggio fittizio" }).click();
      await page.getByRole("link", { name: "Test101" }).click();
      await page.getByRole("link", { name: "Scegli persone per questa stanza" }).click();
    } else {
      await page.getByRole("link", { name: "Apri persone e nuclei" }).click();
    }
    await page.getByRole("link", { name: "NucleoCamere Prova" }).click();
    let riepilogo = "";
    page.once("dialog", async (dialog) => {
      riepilogo = dialog.message();
      await dialog.dismiss();
    });
    await page.getByRole("button", { name: "Seleziona proposta" }).click();
    await expect(page.getByRole("status")).toContainText("Assegnazione non salvata");
    expect(riepilogo).toContain("Test101");
    expect(riepilogo).toContain("CamereAlfa Prova");
    expect(riepilogo).toContain("CamereBeta Prova");
    expect(riepilogo).toContain("2030-08-02");
    expect(riepilogo).toContain("2030-08-04");
  });
}

test("entrambi i percorsi salvano tramite gli stessi controlli", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("operatore-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Stanze", exact: true }).click();
  await page.getByRole("link", { name: "Alloggio fittizio" }).click();
  await page.getByRole("link", { name: "Test101" }).click();
  await page.getByRole("link", { name: "Scegli persone per questa stanza" }).click();
  await page.getByRole("link", { name: "NucleoCamere Prova" }).click();
  const messaggi: string[] = [];
  page.on("dialog", async (dialog) => {
    messaggi.push(dialog.message());
    await dialog.accept();
  });
  await page.getByRole("button", { name: "Seleziona proposta" }).click();
  await expect(page.getByText("Nessuna notte ordinaria da sistemare.").first()).toBeVisible();
  await page.getByRole("link", { name: "Persone e nuclei", exact: true }).click();
  await page.getByRole("link", { name: "SingoloCamera Prova" }).click();
  await page.getByRole("button", { name: "Seleziona proposta" }).click();
  await expect(page.getByText("Nessuna notte ordinaria da sistemare.").first()).toBeVisible();
  expect(messaggi.some((messaggio) => messaggio.includes("condivisa"))).toBeTruthy();
  expect(messaggi.filter((messaggio) => messaggio.includes("Confermi l'assegnazione?"))).toHaveLength(2);
});
