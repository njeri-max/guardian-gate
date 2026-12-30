// Draws the app icon from the real elephant puppet. Usage: node video/icon.mjs
import { chromium } from "@playwright/test";
import { createServer } from "vite";

const server = await createServer({ server: { port: 5201 }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage();
await page.goto("http://localhost:5201/video/index.html#4");
await page.waitForSelector(".buddy.awake");
const [svg, css] = await page.evaluate(() => [
  document.querySelector(".buddy.awake").outerHTML,
  [...document.styleSheets].flatMap((sheet) => [...sheet.cssRules]).map((rule) => rule.cssText).join("\n"),
]);
// Android may cut the last one into a circle, so its elephant is smaller.
for (const [name, size, width, top] of [["icon-192", 192, 94, -14], ["icon-512", 512, 94, -14], ["icon-180", 180, 94, -14], ["icon-cut-512", 512, 70, 1]]) {
  await page.setViewportSize({ width: size, height: size });
  await page.setContent(`<style>${css} .stick { display: none; } .buddy .puppet { transform: none !important; } .buddy { width: 100%; display: block; }</style>
    <body style="margin:0;background:#1646c8"><div style="position:absolute;left:${(100 - width) / 2}%;top:${top}%;width:${width}%">${svg}</div>`);
  await page.screenshot({ path: `public/assets/app/${name}.png` });
}
await browser.close();
await server.close();
