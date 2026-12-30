import { expect, test, type Page } from "@playwright/test";

const shot = (page: Page, name: string) =>
  process.env.SHOTS ? page.screenshot({ path: `${process.env.SHOTS}/${name}.png`, fullPage: true }) : undefined;

test("Owl fills in the form, and only the parent allows it", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await page.goto("/");
  await page.getByRole("button", { name: /Try it with a pretend school/ }).click();
  const owl = page.locator(".owl");
  await expect(owl.getByText("Owl is a computer helper, not a person.")).toBeVisible();
  const list = page.locator("section", { hasText: "Allowed pickups" });
  await expect(list.getByRole("button", { name: "Cancel" })).toHaveCount(1);
  const ask = async (sentence: string) => {
    await owl.getByRole("textbox").fill(sentence);
    await owl.getByRole("button", { name: "Ask", exact: true }).click();
  };

  await ask("Mary is not collecting Amina tomorrow");
  await expect(owl.getByText("I can only prepare a new permission.")).toBeVisible();
  await expect(owl.getByRole("button", { name: "Yes, allow this" })).toHaveCount(0);

  await ask("Grandpa is collecting tomorrow");
  await owl.getByRole("button", { name: "Leo", exact: true }).click();
  await expect(owl.getByText("Joseph Kamau (Grandfather) → Leo")).toBeVisible();
  await shot(page, "owl");
  await expect(list.getByRole("button", { name: "Cancel" })).toHaveCount(1); // nothing happened yet
  await owl.getByRole("button", { name: "Yes, allow this" }).click();
  await expect(list.getByText("Joseph Kamau → Leo")).toBeVisible();
  await expect(list.getByRole("button", { name: "Cancel" })).toHaveCount(2);

  await page.getByRole("button", { name: "Kiswahili" }).click();
  await owl.getByRole("textbox").fill("Shangazi atamchukua Amina kesho");
  await owl.getByRole("button", { name: "Uliza" }).click();
  await expect(owl.getByText("Mary Otieno (Aunt) → Amina")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("staff tell the parents when a child is still waiting", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await page.goto("/");
  await page.getByRole("button", { name: /Try it with a pretend school/ }).click();
  await expect(page.getByText("You are Wambui")).toBeVisible();
  await page.getByRole("button", { name: "Gate", exact: true }).click();
  await page.getByRole("button", { name: "Tell the parents that Amina is still here" }).click();
  await expect(page.getByText("Amina's parents have a message in the app.")).toBeVisible();
  await page.getByRole("button", { name: "Tell the parents that Zuri is still here" }).click();
  await expect(page.getByText("Zuri has no parent account.")).toBeVisible();
  await shot(page, "late");
  await page.getByRole("button", { name: "Parent", exact: true }).click();
  await expect(page.getByText("Amina is still at school with staff.")).toBeVisible();
});

test("anyone can read how children are protected", async ({ browser }) => {
  const page = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await page.goto("/");
  await page.getByRole("link", { name: "How we protect children" }).click();
  await expect(page.getByRole("heading", { name: "How we protect children" })).toBeVisible();
  await expect(page.getByRole("link", { name: "116", exact: true })).toHaveAttribute("href", "tel:116");
  await expect(page.getByText("None of these organisations has checked or approved")).toBeVisible();
  await shot(page, "protect");
  await page.getByRole("button", { name: "Kiswahili" }).click();
  await expect(page.getByRole("heading", { name: "Kwa watoto" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
