// Photographs the real app for the film. Start the app first: scripts/e2e-server.sh
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const BASE = "http://localhost:8020";
const OUT = new URL("./screens/", import.meta.url).pathname;
const headers = { origin: BASE };
mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: "chrome" });
const taps = {};

async function person(name, viewport = { width: 390, height: 560 }) {
  const context = await browser.newContext({ viewport, deviceScaleFactor: 3, timezoneId: "Africa/Nairobi" });
  const page = await context.newPage();
  const data = { email: `${name}@example.com`, password: "sleepy-elephant-demo" }; // made-up people only
  const answer = await page.request.post(`${BASE}/api/login`, { headers, data });
  if (!answer.ok()) throw new Error(`${name} could not log in`);
  await page.goto(BASE);
  await page.getByRole("button", { name: "Log out" }).waitFor();
  return page;
}
/** Saves the screen, and where a finger should tap on it. */
async function shot(page, name, target, scrollTo) {
  if (scrollTo) await scrollTo.evaluate((element) => window.scrollTo(0, element.getBoundingClientRect().top + scrollY - 14));
  await page.waitForTimeout(700); // let colours settle
  if (target) {
    const box = await target.boundingBox();
    taps[name] = [box.x + box.width / 2, box.y + box.height / 2];
  }
  await page.screenshot({ path: `${OUT}${name}.png` });
}

const [parent, aunt, gate, office] = await Promise.all([
  person("parent"),
  person("guardian"),
  person("gate"),
  person("admin", { width: 900, height: 560 }),
]);
const card = (page, text) => page.locator("section.card", { hasText: text }).first();
const button = (page, name) => page.getByRole("button", { name });
const enter = async (code) => {
  const box = gate.getByLabel("Code", { exact: true });
  if (!(await box.isVisible())) await gate.getByText("Type the code instead").click();
  await box.fill(code);
  await button(gate, "Check code").click();
};

const amina = card(parent, "Who is collecting Amina?");
await amina.getByText("Mary Otieno").waitFor();
await shot(parent, "allow", amina.getByRole("button", { name: "Allow" }), amina);
await shot(parent, "allowed", undefined, card(parent, "Allowed pickups"));
await button(parent, "Kiswahili").click();
await shot(parent, "kiswahili", undefined, card(parent, "Nani atamchukua Amina?"));
await button(parent, "English").click();

await shot(gate, "waiting", undefined, card(gate, "Still here"));
await button(aunt, "Open pass for Amina").click();
const picture = aunt.getByAltText("QR code");
await picture.waitFor();
const code = await picture.getAttribute("data-code");
await shot(aunt, "pass", undefined, aunt.locator(".pass"));
await enter(code);
await button(gate, /confirm/).waitFor();
await shot(gate, "check", button(gate, /confirm/), card(gate, "Check the person"));
await button(gate, /confirm/).click();
await button(gate, /handed over/).waitFor();
await shot(gate, "handover", button(gate, /handed over/), card(gate, "buddy is awake"));
await button(gate, /handed over/).click();
const news = card(parent, "News");
await news.getByText("Amina has gone home safely.").waitFor({ timeout: 9000 });
await shot(parent, "news", undefined, news);

await enter(code); // a copied pass
await gate.getByText("already used").waitFor();
await gate.evaluate(() => window.scrollTo(0, 0));
await shot(gate, "copied", undefined, card(gate, "Stop."));
await button(gate, "Back to the gate").click();

// Leo's grandfather is allowed today, but the office has blocked him.
const post = async (page, path, data) => {
  const answer = await page.request.post(`${BASE}/api${path}`, { headers, data });
  if (!answer.ok()) throw new Error(`${path}: ${await answer.text()}`);
};
const leo = (await (await parent.request.get(`${BASE}/api/children`)).json()).find((child) => child.name === "Leo");
const [grandpa] = await (await parent.request.get(`${BASE}/api/children/${leo.id}/guardians`)).json();
const { today } = await (await parent.request.get(`${BASE}/api/me`)).json();
await post(parent, "/authorisations", { child_id: leo.id, guardian_id: grandpa.id, pickup_date: today });
await gate.reload();
const row = gate.locator("li", { hasText: "Leo" });
await row.getByText("No phone").click();
await row.getByLabel("Reason").fill("Phone is dead. ID checked.");
await shot(gate, "nophone", row.getByRole("button", { name: "Continue" }), row);
await post(office, "/blocks", { child_id: leo.id, name: grandpa.name, reason: "Made-up example" });
await row.getByRole("button", { name: "Continue" }).click();
await gate.getByText("Do not release. Speak").waitFor();
await gate.evaluate(() => window.scrollTo(0, 0));
await shot(gate, "blocked", undefined, card(gate, "Stop."));

await office.reload();
await office.getByText(/History is intact/).waitFor();
await shot(office, "office", undefined, card(office, "Today's pickups"));
writeFileSync(`${OUT}taps.json`, JSON.stringify(taps, null, 2));
await browser.close();
console.log("Screens saved.", taps);
