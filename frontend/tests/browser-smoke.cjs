const { chromium } = require(process.env.VERIFLOW_PLAYWRIGHT_MODULE || "playwright");
const fs = require("node:fs");
const path = require("node:path");
const origin = "http://127.0.0.1:5204";
const api = "http://127.0.0.1:8001";
const shots = process.env.VERIFLOW_SCREENSHOTS;
async function checkReady() {
  for (let i = 0; i < 120; i++) {
    try {
      if ((await fetch(api + "/api/ready")).ok && (await fetch(origin)).ok) return;
    } catch {}
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  throw new Error("Local application did not become ready");
}
(async () => {
  await checkReady();
  const browser = await chromium.launch({ headless: true, executablePath: process.env.VERIFLOW_CHROME });
  try {
    if (shots) fs.mkdirSync(shots, { recursive: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 980 }, reducedMotion: "reduce" });
    await page.route("**/*", route => {
      if (route.request().url().startsWith(origin) || route.request().url().startsWith(api)) return route.continue();
      return route.abort();
    });
    const errors = [];
    page.on("pageerror", error => errors.push(error.name));
    const snap = async (name) => {
      if (shots) await page.screenshot({ path: path.join(shots, name + ".png"), fullPage: true, animations: "disabled" });
    };
    await page.goto(origin);
    await page.locator("h1").waitFor();
    await page.waitForLoadState("networkidle");
    await snap("landing");
    await page.goto(origin + "/dashboard");
    await page.waitForURL("**/login");
    await page.locator("h1").waitFor();
    await snap("login");
    await page.getByRole("button", { name: /demo/i }).click();
    await page.waitForURL("**/dashboard");
    await page.locator("h1").waitFor();
    await page.waitForLoadState("networkidle");
    async function scoreTransaction() {
      const response = page.waitForResponse(response => response.url().endsWith("/api/predict") && response.request().method() === "POST");
      await page.getByRole("button", { name: "Score Transaction Live" }).click();
      const score = await response;
      if (!score.ok()) throw new Error("Dashboard scoring failed with HTTP " + score.status());
      const prediction = await score.json();
      if (!prediction.top_drivers.length) throw new Error("Dashboard prediction omitted attribution");
      return prediction;
    }
    await scoreTransaction();
    await page.waitForLoadState("networkidle");
    await snap("dashboard");
    await page.getByRole("button", { name: "Rapid Velocity Card Testing" }).click();
    const flagged = await scoreTransaction();
    await page.waitForLoadState("networkidle");
    await snap("explainability");
    console.log("Dashboard scored decimal and high-risk synthetic inputs with attribution.");
    for (const [url, name] of [["/upload","dataset-studio"],["/models","model-arena"],["/monitoring","drift"],["/ledger","transaction-ledger"],["/investigations","investigations"],["/settings","settings"]]) {
      await page.goto(origin + url);
      await page.locator("h1").waitFor();
      await page.waitForLoadState("networkidle");
      if (url === "/upload") {
        const template = await page.request.get(api + "/api/datasets/templates/credit_card");
        if (!template.ok()) throw new Error("Synthetic template did not load");
        await page.locator("#csv-file-input").setInputFiles({
          name: "synthetic-transactions.csv", mimeType: "text/csv", buffer: await template.body(),
        });
        const analysis = page.waitForResponse(response => response.url().endsWith("/api/datasets/upload-analyze"));
        await page.getByRole("button", { name: "Run Full Detection" }).click();
        if (!(await analysis).ok()) throw new Error("Dataset analysis failed");
        await page.getByRole("heading", { name: "Risk Score Distribution Histogram (0–100)" }).waitFor();
        console.log("Dataset Studio uploaded, profiled and analyzed a synthetic CSV.");
      }
      if (url === "/investigations" && flagged.decision !== "APPROVE") {
        const created = page.waitForResponse(response => response.url().endsWith("/api/cases") && response.request().method() === "POST");
        await page.getByRole("button", { name: "Open case" }).first().click();
        if ((await created).status() !== 201) throw new Error("Opening the investigation failed");
        console.log("Investigation workspace opened a case for a flagged synthetic prediction.");
      }
      await snap(name);
    }
    await page.setViewportSize({ width: 820, height: 1100 });
    await page.goto(origin + "/dashboard");
    await page.locator("h1").waitFor();
    await page.waitForLoadState("networkidle");
    await snap("tablet");
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(origin + "/dashboard");
    await page.locator("h1").waitFor();
    await snap("mobile");
    await page.setViewportSize({ width: 1440, height: 980 });
    await page.getByRole("button", { name: "Sign out" }).click();
    await page.waitForURL("**/login");
    await page.goto(origin + "/signup");
    await page.locator("form input[type=text]").fill("Synthetic QA Analyst");
    await page.locator("form input[type=email]").fill(`browser-${Date.now()}@example.com`);
    await page.locator("#signup-password").fill("Synthetic test account only 42!");
    const signup = page.waitForResponse(response => response.url().endsWith("/api/auth/signup"));
    await page.getByRole("button", { name: "Create Account", exact: true }).click();
    const registered = await signup;
    if (registered.status() !== 201 || (await registered.json()).user.role !== "Risk Analyst") {
      throw new Error("Registration did not create an Analyst");
    }
    await page.waitForURL("**/dashboard");
    await page.goto(origin + "/audit");
    await page.waitForURL("**/ledger");
    console.log("Registration creates an Analyst and the event ledger excludes Analysts.");
    if (errors.length) throw new Error("Page errors: " + errors.join(", "));
    console.log("Chromium rendered landing, guard redirect, Analyst demo login, six workspaces, and mobile dashboard.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error.message); process.exitCode=1; });
