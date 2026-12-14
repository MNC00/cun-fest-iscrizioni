import { expect, test } from "./fixtures";

test("un amministratore configura edificio, piano e stanza", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Username").fill("admin-fittizio");
  await page.getByLabel("Password").fill("accesso-fittizio");
  await page.getByRole("button", { name: "Accedi" }).click();
  await page.getByRole("link", { name: "Strutture" }).click();

  const edificioNuovo = page.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi edificio" }) });
  await edificioNuovo.getByLabel("Nome edificio").fill("Edificio fittizio");
  await edificioNuovo.getByRole("button", { name: "Aggiungi edificio" }).click();
  const edificio = page.locator("section").filter({ has: page.getByRole("heading", { name: "Edificio Edificio fittizio" }) }).first();
  await expect(edificio).toBeVisible();
  const pianoNuovo = edificio.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi piano" }) });
  await pianoNuovo.getByLabel("Nome piano").fill("Piano fittizio");
  await pianoNuovo.getByLabel("Zona preferita giovani").check();
  await pianoNuovo.getByRole("button", { name: "Aggiungi piano" }).click();

  const piano = page.locator("section").filter({ has: page.getByRole("heading", { name: "Piano Piano fittizio" }) }).last();
  await expect(piano).toBeVisible();
  const stanzaNuova = piano.locator("form").filter({ has: page.getByRole("button", { name: "Aggiungi stanza" }) });
  await stanzaNuova.getByLabel("Nome stanza").fill("101");
  await stanzaNuova.getByLabel("Capienza").fill("3");
  await stanzaNuova.getByRole("button", { name: "Aggiungi stanza" }).click();
  const stanza = page.locator("section").filter({ has: page.getByRole("heading", { name: "Stanza 101" }) }).last();
  await expect(stanza.getByLabel("Capienza")).toHaveValue("3");
  await stanza.getByLabel("Indisponibile per l'intero evento").check();
  await stanza.getByRole("button", { name: "Salva modifiche" }).click();
  await expect(
    page.locator("section").filter({ has: page.getByRole("heading", { name: "Stanza 101" }) }).last()
      .getByLabel("Indisponibile per l'intero evento"),
  ).toBeChecked();
  const stanzaAggiornata = page.locator("section").filter({ has: page.getByRole("heading", { name: "Stanza 101" }) }).last();
  await stanzaAggiornata.getByLabel("Indisponibile per l'intero evento").uncheck();
  await stanzaAggiornata.getByRole("button", { name: "Salva modifiche" }).click();
  const stanzaDisponibile = page.locator("section").filter({ has: page.getByRole("heading", { name: "Stanza 101" }) }).last();
  await stanzaDisponibile.getByLabel("Prima notte").fill("2030-08-02");
  await stanzaDisponibile.getByLabel("Ultima notte inclusa").fill("2030-08-03");
  await stanzaDisponibile.getByRole("button", { name: "Segna intervallo indisponibile" }).click();
  await expect(page.getByText("Notte 2030-08-02: indisponibile")).toBeVisible();
  await page.getByLabel("Notte da verificare").fill("2030-08-04");
  await page.getByRole("button", { name: "Mostra disponibilità" }).click();
  await expect(page.getByText("Notte 2030-08-04: disponibile")).toBeVisible();
});
