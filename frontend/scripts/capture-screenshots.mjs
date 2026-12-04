import { chromium } from "playwright-core";
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs/promises";

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, "../..");
const output = path.join(repo, "docs/screenshots");
const base = process.env.GUARDIAN_URL ?? "http://127.0.0.1:5173";
const chrome = process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const routes = [
  ["home", "/"],
  ["scam", "/scam"],
  ["scan", "/scan"],
  ["dashboard", "/dashboard"],
];
const viewports = [
  ["mobile", { width: 375, height: 812 }],
  ["tablet", { width: 768, height: 1024 }],
  ["desktop", { width: 1440, height: 900 }],
];

await fs.mkdir(output, { recursive: true });
const browser = await chromium.launch({ executablePath: chrome, headless: true });
const findings = [];

async function prepareRoute(page, name) {
  if (name === "scam") {
    await page.getByRole("button", { name: "Urgent bank request" }).click();
    await page.getByRole("button", { name: "Check this message" }).click();
    await page.getByRole("heading", { name: "High risk" }).waitFor();
  }
  if (name === "scan") {
    await page.getByRole("button", { name: "Analyze Cluttered" }).click();
    await page.getByText(/Before: .* Now:/).waitFor();
    await page.waitForTimeout(700);
  }
}

for (const [sizeName, viewport] of viewports) {
  const context = await browser.newContext({ viewport, reducedMotion: "reduce" });
  const page = await context.newPage();
  if (sizeName === "mobile") {
    await page.goto(base, { waitUntil: "domcontentloaded" });
    await page.getByRole("button", { name: "Contrast" }).click();
    if ((await page.locator("html").getAttribute("data-theme")) !== "high-contrast") {
      throw new Error("High-contrast mode did not activate at mobile width");
    }
    await page.getByRole("button", { name: "Standard" }).click();
  }

  for (const [name, route] of routes) {
    await page.goto(`${base}${route}`, { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(450);
    await prepareRoute(page, name);

    const metrics = await page.evaluate(() => {
      const root = document.documentElement;
      const body = document.body;
      const nav = document.querySelector(".primary-nav");
      const headerSos = document.querySelector(".sos-button-header");
      return {
        rootScrollWidth: root.scrollWidth,
        rootClientWidth: root.clientWidth,
        bodyScrollWidth: body.scrollWidth,
        navPosition: nav ? getComputedStyle(nav).position : null,
        navBottom: nav?.getBoundingClientRect().bottom ?? null,
        viewportHeight: window.innerHeight,
        sosPosition: headerSos ? getComputedStyle(headerSos).position : null,
      };
    });
    if (metrics.rootScrollWidth !== metrics.rootClientWidth || metrics.bodyScrollWidth > metrics.rootClientWidth) {
      throw new Error(`${sizeName}/${name} horizontal overflow: ${JSON.stringify(metrics)}`);
    }
    if (metrics.sosPosition === "fixed") {
      throw new Error(`${sizeName}/${name} SOS is still a floating fixed overlay`);
    }
    if (sizeName === "desktop" && metrics.navPosition === "fixed") {
      throw new Error(`${sizeName}/${name} still uses mobile fixed navigation`);
    }
    if (
      sizeName !== "desktop" &&
      (metrics.navBottom === null || Math.abs(metrics.navBottom - metrics.viewportHeight) > 2)
    ) {
      throw new Error(`${sizeName}/${name} tab bar is not in its reserved bottom row`);
    }

    if (sizeName === "desktop") {
      await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    } else {
      await page.evaluate(() => {
        const scroller = document.querySelector(".app-content-column");
        if (scroller) scroller.scrollTop = scroller.scrollHeight;
      });
    }
    await page.waitForTimeout(80);
    const clearance = await page.evaluate(() => {
      const scroller = document.querySelector(".app-content-column")?.getBoundingClientRect();
      const content = document.querySelector(".app-main > *:last-child")?.getBoundingClientRect();
      return scroller && content ? { scrollerBottom: scroller.bottom, contentBottom: content.bottom } : null;
    });
    if (sizeName !== "desktop" && clearance && clearance.contentBottom > clearance.scrollerBottom + 1) {
      throw new Error(`${sizeName}/${name} content cannot clear its scroll area: ${JSON.stringify(clearance)}`);
    }

    if (sizeName !== "tablet") {
      await page.evaluate(() => {
        window.scrollTo(0, 0);
        const scroller = document.querySelector(".app-content-column");
        if (scroller) scroller.scrollTop = 0;
      });
      await page.waitForTimeout(80);
      await page.screenshot({
        path: path.join(output, `${name}-${sizeName}.png`),
        fullPage: false,
      });
    }
    findings.push({ sizeName, name, ...metrics, clearance });
  }
  await context.close();
}

await browser.close();
await fs.writeFile(
  path.join(output, "responsive-check.json"),
  `${JSON.stringify(findings, null, 2)}\n`,
  "utf8",
);
console.log(`Captured ${routes.length * 2} screenshots and verified ${findings.length} viewport/route combinations.`);
