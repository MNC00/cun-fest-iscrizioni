import { expect, test } from "./fixtures";

test("un amministratore configura edificio, piano e stanza", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Strutture" }).click();

  await page.locator("summary").filter({ hasText: "Aggiungi edificio" }).click();
  const edificioNuovo = page.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi edificio" }) });
  await edificioNuovo.getByLabel("Nome edificio").fill("Edificio fittizio");
  await edificioNuovo.getByRole("button", { name: "Aggiungi edificio" }).click();
  const edificio = page.locator("section").filter({ has: page.getByRole("heading", { name: "Edificio Edificio fittizio" }) }).first();
  await expect(edificio).toBeVisible();
  await edificio.locator("summary").filter({ hasText: "Aggiungi piano" }).click();
  const pianoNuovo = edificio.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi piano" }) });
  await pianoNuovo.getByLabel("Nome piano").fill("Piano fittizio");
  await pianoNuovo.getByLabel("Zona preferita giovani").check();
  await pianoNuovo.getByRole("button", { name: "Aggiungi piano" }).click();

  const piano = page.locator("section").filter({ has: page.getByRole("heading", { name: "Edificio Edificio fittizio / Piano Piano fittizio" }) }).last();
  await expect(piano).toBeVisible();
  await piano.locator("summary").filter({ hasText: "Aggiungi stanza" }).click();
  const stanzaNuova = piano.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi stanza" }) });
  await stanzaNuova.getByLabel("Nome stanza").fill("101");
  await stanzaNuova.getByLabel("Capienza").fill("3");
  await stanzaNuova.getByRole("button", { name: "Aggiungi stanza" }).click();
  const stanza = page.getByRole("row").filter({ hasText: "Stanza 101" });
  await stanza.locator("summary").first().click();
  await expect(stanza.getByLabel("Capienza")).toHaveValue("3");
  await stanza.getByLabel("Indisponibile per l'intero evento").check();
  await stanza.getByRole("button", { name: "Salva modifiche" }).click();
  await expect(
    page.getByRole("row").filter({ hasText: "Stanza 101" })
      .getByLabel("Indisponibile per l'intero evento"),
  ).toBeChecked({ timeout: 1000 });
  const stanzaAggiornata = page.getByRole("row").filter({ hasText: "Stanza 101" });
  await stanzaAggiornata.locator("summary").first().click();
  await stanzaAggiornata.getByLabel("Indisponibile per l'intero evento").uncheck();
  await stanzaAggiornata.getByRole("button", { name: "Salva modifiche" }).click();
  const stanzaDisponibile = page.getByRole("row").filter({ hasText: "Stanza 101" });
  await stanzaDisponibile.locator("summary").first().click();
  await stanzaDisponibile.locator("summary").filter({ hasText: "Indisponibilità della stanza" }).click();
  await stanzaDisponibile.getByLabel("Prima notte").fill("2030-08-02");
  await stanzaDisponibile.getByLabel("Ultima notte inclusa").fill("2030-08-03");
  await stanzaDisponibile.getByRole("button", { name: "Segna intervallo indisponibile" }).click();
  await expect(page.getByText("Indisponibile il 02/08/2030")).toBeVisible();
  await page.getByLabel("Notte da verificare").fill("2030-08-04");
  await page.getByRole("button", { name: "Mostra disponibilità" }).click();
  await expect(page.getByText("Disponibile il 04/08/2030")).toBeVisible();
});

test("creazione multipla con gruppi, anteprima e nomi modificabili", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Strutture" }).click();
  await page.getByRole("link", { name: "Alloggio fittizio" }).click();
  await page.getByRole("link", { name: "Primo" }).click();
  await page.locator("summary").filter({ hasText: "Aggiungi più stanze" }).click();
  const gruppi = page.locator(".gruppo-creazione");
  await gruppi.first().getByLabel("Quantità").fill("501");
  await page.getByRole("button", { name: "Prepara anteprima" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "500 stanze" })).toBeVisible();
  await gruppi.first().getByLabel("Quantità").fill("2");
  await gruppi.first().getByLabel("Posti per stanza").fill("4");
  await gruppi.first().getByLabel("Numero iniziale").fill("102");
  await page.getByRole("button", { name: "Aggiungi gruppo" }).click();
  await expect(gruppi.last().getByLabel("Numero iniziale")).toHaveValue("104");
  await gruppi.last().getByLabel("Posti per stanza").fill("6");
  await page.getByRole("button", { name: "Prepara anteprima" }).click();
  await expect(page.getByText("3 stanze · 14 posti")).toBeVisible();
  const nomi = page.locator("#anteprima-stanze").getByLabel("Nome stanza", { exact: true });
  await nomi.nth(1).fill("102");
  await expect(page.getByRole("alert").filter({ hasText: "già presente" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Conferma e crea stanze" })).toBeDisabled();
  await nomi.nth(1).fill("Sala speciale");
  await page.getByRole("button", { name: "Conferma e crea stanze" }).click();
  await expect(page.getByRole("row").filter({ hasText: "Stanza 102" })).toContainText("4 posti");
  await expect(page.getByRole("row").filter({ hasText: "Stanza Sala speciale" })).toContainText("4 posti");
  await expect(page.getByRole("row").filter({ hasText: "Stanza 104" })).toContainText("6 posti");
});

test("copia degli edifici e verifica prima delle assegnazioni", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Strutture" }).click();
  await page.getByLabel("Edizione di origine").selectOption({ label: "2029" });
  await page.getByRole("button", { name: "Mostra anteprima" }).click();
  await expect(page.getByText("Da aggiungere: Copia fittizia")).toBeVisible();
  await expect(page.getByText("Già presenti, non modificati: Alloggio fittizio")).toBeVisible();
  await page.getByRole("button", { name: "Conferma copia" }).click();
  await expect(page.getByText("Copia fittizia · 1 piani · Da verificare")).toBeVisible();
  await page.goto("/stanze");
  await page.getByRole("link", { name: "Copia fittizia" }).click();
  await expect(page.getByText("Da verificare: le assegnazioni sono bloccate")).toBeVisible();
  await expect(page.getByRole("link", { name: "Scegli persone per questa stanza" })).toHaveCount(0);
  await page.getByRole("link", { name: "Configura questo edificio" }).click();
  await page.locator("summary").filter({ hasText: "Indisponibilità dell'edificio" }).click();
  await page.getByLabel("Prima notte").fill("2030-08-02");
  await page.getByLabel("Ultima notte inclusa").fill("2030-08-02");
  await page.getByRole("button", { name: "Segna intervallo indisponibile" }).click();
  await page.getByRole("button", { name: "Confermo la verifica delle disponibilità" }).click();
  await expect(page.getByRole("button", { name: "Confermo la verifica delle disponibilità" })).toHaveCount(0);
  await page.getByRole("link", { name: "Piano fittizio" }).click();
  await page.getByLabel("Notte da verificare").fill("2030-08-02");
  await page.getByRole("button", { name: "Mostra disponibilità" }).click();
  await expect(page.getByText("Indisponibile il 02/08/2030")).toBeVisible();
  await page.getByLabel("Notte da verificare").fill("2030-08-03");
  await page.getByRole("button", { name: "Mostra disponibilità" }).click();
  await expect(page.getByText("Disponibile il 03/08/2030")).toBeVisible();
});
