// Records the film one exact frame at a time. Usage: node video/record.mjs <ffmpeg> [wide|tall] [previews folder]
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { chromium } from "@playwright/test";
import { createServer } from "vite";

const [ffmpeg, shape = "wide", previews] = process.argv.slice(2);
const tall = shape === "tall";
const name = tall ? "guardian-gate-tall" : "guardian-gate";
const FPS = 25;
const HELPERS = 4; // pages drawing side by side
const web = new URL("..", import.meta.url).pathname;
const out = new URL("../../docs/video/", import.meta.url).pathname;
const server = await createServer({ root: web, server: { port: 5199 }, logLevel: "error" });
await server.listen();
const browser = await chromium.launch({ channel: "chrome" });
const open = async () => {
  const page = await browser.newPage({ viewport: tall ? { width: 1080, height: 1920 } : { width: 1920, height: 1080 } });
  page.on("pageerror", (error) => { throw error; });
  await page.goto(`http://localhost:5199/video/index.html${tall ? "?tall" : ""}`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => "seek" in window);
  // Load every picture before the first frame.
  await page.evaluate(async () => { for (const start of window.starts) { window.seek(start + 1); await Promise.all([...document.images].map((image) => image.decode())); } });
  return page;
};
const pages = await Promise.all(Array.from({ length: previews ? 1 : HELPERS }, open));
const { total, starts } = await pages[0].evaluate(() => ({ total: window.total, starts: window.starts }));
const frame = async (page, time, path) => {
  await page.evaluate((to) => window.seek(to), time);
  await page.screenshot({ path, type: "jpeg", quality: 94 });
};

if (previews) {
  mkdirSync(previews, { recursive: true });
  let number = 0;
  for (const [index, start] of starts.entries()) {
    const length = (starts[index + 1] ?? total) - start;
    for (const part of [0.45, 0.88]) await frame(pages[0], start + length * part, join(previews, `${String(number++).padStart(3, "0")}.jpg`));
  }
} else {
  const folder = mkdtempSync(join(tmpdir(), "film-"));
  const frames = Math.floor(total * FPS);
  let next = 0;
  await Promise.all(pages.map(async (page) => {
    while (next < frames) { const mine = next++; await frame(page, mine / FPS, join(folder, `${String(mine).padStart(5, "0")}.jpg`)); }
  }));
  mkdirSync(out, { recursive: true });
  const encode = (...options) => {
    const result = spawnSync(ffmpeg, ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", join(folder, "%05d.jpg"), ...options], { stdio: "inherit" });
    if (result.status !== 0) throw new Error("The video could not be made");
  };
  encode("-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-tune", "animation", "-movflags", "+faststart", join(out, `${name}.mp4`));
  if (!tall) {
  // A short moving preview for the project page: [scene, from, to] in seconds.
  const best = [[0, 1.5, 4.5], [1, 9.5, 12.5], [3, 2, 4.6], [5, 5, 8.6], [6, 0.8, 5], [8, 1, 3.6], [12, 4.5, 8]];
  const keep = best.map(([scene, from, to]) => `between(t,${starts[scene] + from},${starts[scene] + to})`).join("+");
  encode("-vf", `select='${keep}',setpts=N/${FPS}/TB,fps=10,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, "-loop", "0", join(out, "preview.gif"));
  }
  encode("-vf", `select=eq(n\\,100),scale=${tall ? 720 : 1280}:-1`, "-frames:v", "1", "-q:v", "4", join(out, tall ? "poster-tall.jpg" : "poster.jpg"));
  console.log(`${frames} frames, ${total.toFixed(1)} s, ${(statSync(join(out, `${name}.mp4`)).size / 1e6).toFixed(1)} MB`);
  rmSync(folder, { recursive: true });
}
await browser.close();
await server.close();
