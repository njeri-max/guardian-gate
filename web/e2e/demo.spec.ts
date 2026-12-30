import { expect, test } from "@playwright/test";

const shots = process.env.SHOTS;

test("a visitor plays a whole pickup on one phone, without an account", async ({ browser }) => {
  const visitor = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const page = await visitor.newPage();
  await page.goto("/");
  await page.getByRole("button", { name: /Try it with a pretend school/ }).click();
  await expect(page.getByText("You are Wambui")).toBeVisible();
  if (shots) await page.screenshot({ path: `${shots}/demo-parent.png`, fullPage: true });

  const opened = visitor.waitForEvent("page");
  await page.getByRole("link", { name: /Classroom/ }).click();
  const classroom = await opened;
  const elephant = classroom.getByRole("img", { name: /elephant/ });
  await expect(elephant).toHaveAccessibleName(/asleep/);

  await page.getByRole("button", { name: "Aunt", exact: true }).click();
  await page.getByRole("button", { name: "Open pass for Amina" }).click();
  await page.getByRole("button", { name: "Take this pass to the gate" }).click();
  await page.getByRole("button", { name: "This is Mary Otieno: confirm" }).click();
  await expect(elephant).toHaveAccessibleName(/awake/);
  await page.getByRole("button", { name: "Amina has been handed over" }).click();
  await expect(elephant).toHaveCount(0);
  await page.getByRole("button", { name: "Office", exact: true }).click();
  await expect(page.getByText(/History is intact/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test("a phone joins the same pretend school as the aunt", async ({ browser }) => {
  const laptop = await (await browser.newContext()).newPage();
  await laptop.goto("/");
  await laptop.getByRole("button", { name: /Try it with a pretend school/ }).click();
  await expect(laptop.getByText("You are Wambui")).toBeVisible();
  const school = await laptop.locator(".who").innerText();
  const key = await laptop.evaluate(() => localStorage.getItem("demoKey"));

  const phone = await (await browser.newContext({ viewport: { width: 390, height: 844 } })).newPage();
  await phone.goto(`/demo#${key}`);
  await expect(phone.getByText("You are Mary")).toBeVisible();
  await expect(phone).toHaveURL("/"); // the key does not stay in the address bar
  expect((await phone.locator(".who").innerText()).split("·")[1]).toBe(school.split("·")[1]);
  await expect(phone.getByRole("button", { name: "Open pass for Amina" })).toBeVisible();

  await phone.goto("/demo#not-a-real-key");
  await expect(phone.getByText("This demo has ended.")).toBeVisible();
});
