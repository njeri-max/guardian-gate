import { expect, test, type Browser, type Page } from "@playwright/test";

const PASSWORD = "sleepy-elephant-demo"; // made-up people only
const phone = { viewport: { width: 390, height: 844 } };

async function person(browser: Browser, name: string, options = {}) {
  const page = await (await browser.newContext(options)).newPage();
  await page.goto("/");
  await page.getByLabel("Email").fill(`${name}@example.com`);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("button", { name: "Log out" })).toBeVisible();
  return page;
}
const shot = (page: Page, name: string) =>
  process.env.SHOTS ? page.screenshot({ path: `${process.env.SHOTS}/${name}.png`, fullPage: true }) : undefined;
const noSidewaysScroll = async (page: Page) =>
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);

test("a child goes home with the right person", async ({ browser }) => {
  const [admin, guardian, staff, parent] = await Promise.all([
    person(browser, "admin"),
    person(browser, "guardian", phone),
    person(browser, "gate", phone),
    person(browser, "parent", phone),
  ]);
  const problems: string[] = [];
  for (const page of [admin, guardian, staff, parent])
    page.on("pageerror", (error) => problems.push(error.message));

  await admin.getByRole("button", { name: "Connect a screen" }).click();
  const link = await admin.getByLabel("Open this on the Sunbirds classroom screen:").inputValue();
  const classroom = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
  await classroom.goto(link);
  const elephant = classroom.getByRole("img", { name: /elephant/ });
  await expect(elephant).toHaveAccessibleName("elephant with a stripes scarf, asleep");
  await expect(classroom).toHaveURL("/classroom");
  await expect(classroom.locator("body")).not.toContainText("Amina");

  await guardian.getByRole("button", { name: "Open pass for Amina" }).click();
  const code = await guardian.getByAltText("QR code").getAttribute("data-code");
  await shot(guardian, "guardian");

  const enter = async (typed: string) => {
    const box = staff.getByLabel("Code", { exact: true });
    if (!(await box.isVisible())) await staff.getByText("Type the code instead").click();
    await box.fill(typed);
    await staff.getByRole("button", { name: "Check code" }).click();
  };
  await shot(staff, "gate");
  await enter(code!);
  await expect(staff.getByRole("heading", { name: "Check the person" })).toBeVisible();
  await shot(staff, "check");
  await classroom.waitForTimeout(1500);
  await expect(elephant).toHaveAccessibleName(/asleep/); // a scan alone wakes nobody
  await staff.getByRole("button", { name: "This is Mary Otieno: confirm" }).click();
  await expect(elephant).toHaveAccessibleName(/awake/);
  await classroom.waitForTimeout(2400);
  await shot(classroom, "classroom");
  await staff.getByRole("button", { name: "Amina has been handed over" }).click();
  await expect(elephant).toHaveCount(0);
  await expect(parent.getByText("Amina has gone home safely.")).toBeVisible({ timeout: 8000 });
  await shot(parent, "parent");

  await enter(code!); // a copied pass
  await expect(staff.getByText("This pass was already used.")).toBeVisible();
  await shot(staff, "stop");
  await admin.reload();
  await expect(admin.getByText("A pass was used twice for Amina")).toBeVisible();
  await expect(admin.getByText(/History is intact/)).toBeVisible();
  await shot(admin, "admin");
  for (const page of [guardian, staff, parent]) await noSidewaysScroll(page);
  expect(problems).toEqual([]);
});

test("a parent invites someone new, in Kiswahili", async ({ browser }) => {
  const parent = await person(browser, "parent", phone);
  await parent.getByRole("button", { name: "Kiswahili" }).click();
  const leo = parent.locator("section", { hasText: "Nani atamchukua Leo?" });
  await leo.getByText("Ongeza mtu unayemwamini").click();
  await leo.getByLabel("Jina lake").fill("Achieng Odhiambo");
  await leo.getByLabel("Uhusiano").fill("Shangazi");
  await leo.getByRole("button", { name: "Ongeza", exact: true }).click();
  const link = await leo.getByLabel(/Mtumie Achieng/).inputValue();
  await leo.getByLabel(/Achieng/).first().check();
  await leo.getByRole("button", { name: "Ruhusu" }).click();
  await expect(parent.getByText("Achieng Odhiambo → Leo")).toBeVisible();
  await noSidewaysScroll(parent);

  const aunt = await (await browser.newContext(phone)).newPage();
  await aunt.goto(link);
  await aunt.getByLabel("Email").fill("achieng@example.com");
  await aunt.getByLabel("Password").fill(PASSWORD);
  await aunt.getByRole("button", { name: "Create my account" }).click();
  await expect(aunt.getByText("Your account is ready.")).toBeVisible();
  await aunt.getByLabel("Email").fill("achieng@example.com");
  await aunt.getByLabel("Password").fill(PASSWORD);
  await aunt.getByRole("button", { name: "Log in" }).click();
  await expect(aunt.getByRole("button", { name: "Open pass for Leo" })).toBeVisible();
});

test("a real camera image of a pass can be read", async ({ browser }) => {
  // The scanner's own library must read the exact picture the pass page draws.
  const parent = await person(browser, "parent", phone);
  await parent.getByRole("button", { name: "I am collecting Leo" }).click();
  const picture = parent.getByAltText("QR code");
  const code = await picture.getAttribute("data-code");
  const pixels = await picture.evaluate((image: HTMLImageElement) => {
    const canvas = Object.assign(document.createElement("canvas"), { width: 640, height: 640 });
    const pen = canvas.getContext("2d")!;
    pen.drawImage(image, 0, 0, 640, 640);
    return Array.from(pen.getImageData(0, 0, 640, 640).data);
  });
  const { default: jsQR } = await import("jsqr");
  const read = (jsQR as unknown as { default?: typeof jsQR }).default ?? jsQR;
  expect(read(Uint8ClampedArray.from(pixels), 640, 640)?.data).toBe(code);
});

test("all twelve buddies fit on one screen", async ({ browser }) => {
  const admin = await person(browser, "admin");
  const animals = ["cheetah", "elephant", "flamingo", "giraffe", "hippo", "lion", "monkey", "ostrich", "rhino", "tortoise", "warthog", "zebra"];
  const scarves = ["stripes", "spots", "zigzag", "checks"];
  const headers = { origin: "http://localhost:8020" };
  const room = await (await admin.request.post("/api/classrooms", { headers, data: { name: "All buddies" } })).json();
  for (const [index, animal] of animals.entries()) {
    const data = { name: `Child ${index}`, classroom_id: room.id, animal, scarf: scarves[index % 4] };
    expect((await admin.request.post("/api/children", { headers, data })).status()).toBe(201);
  }
  const { code } = await (await admin.request.post(`/api/classrooms/${room.id}/screen`, { headers })).json();
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 720 } })).newPage();
  await page.goto(`/classroom#${code}`);
  await expect(page.locator(".buddy")).toHaveCount(12);
  for (const spot of await page.locator(".spot").all()) {
    const box = (await spot.boundingBox())!;
    expect(box.x >= 0 && box.x + box.width <= 1280 && box.y >= 0 && box.y + box.height <= 730).toBe(true);
  }
  await shot(page, "twelve");
});
