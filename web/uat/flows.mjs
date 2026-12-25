/**
 * Drives the page in a real browser and checks what it shows against the data behind it.
 *
 *   node web/uat/flows.mjs http://localhost:5190/ [desktop|phone] [folder for screenshots]
 *
 * Needs playwright-core (set PLAYWRIGHT to its path) and a Chrome install. ENGINE=webkit runs it in Safari's engine.
 */
import { createRequire } from "node:module";
import { join } from "node:path";

const engines = createRequire(import.meta.url)(process.env.PLAYWRIGHT ?? "playwright-core");
const [url = "http://localhost:5190/", mode = "desktop", shots = ""] = process.argv.slice(2);
const phone = mode === "phone";
const engine = process.env.ENGINE ?? "chrome";
const browser = engine === "chrome" ? await engines.chromium.launch({ channel: "chrome" }) : await engines[engine].launch();
const context = await browser.newContext(
  phone
    ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }
    : { viewport: { width: 1360, height: 900 } },
);
const page = await context.newPage();
page.setDefaultTimeout(8000);
const trouble = [];
page.on("pageerror", (e) => trouble.push(e.message));
page.on("console", (m) => m.type() === "error" && trouble.push(m.text()));
page.on("response", (r) => r.status() >= 400 && trouble.push(`${r.status()} ${r.url()}`));

process.on("uncaughtException", (error) => {
  console.log("STOPPED", error.message.split("\n")[0], "|", trouble.slice(0, 4).join(" | "));
  process.exit(1);
});

let failed = 0;
const check = (name, ok, detail = "") => {
  if (!ok) failed += 1;
  console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail !== "" ? `  ${detail}` : ""}`);
};
const shot = async (name, options = {}) => shots && page.screenshot({ path: join(shots, `${mode}-${name}.png`), ...options });
const press = (target) => (phone ? target.tap() : target.click());
const texts = (selector) => page.locator(selector).allTextContents();

await page.goto(url, { waitUntil: "networkidle" });
const front = await page.evaluate(() => fetch("data/front.json").then((r) => r.json()));
const pairs = await page.evaluate(() => fetch("data/pairs.json").then((r) => r.json()));

// Readers who come from the earlier page are told about it, and others are not
check("no notice for a direct visit", await page.locator("#came").isHidden());
const second_visit = await context.newPage();
await second_visit.goto(`${url}?from=rfi-triage-lab`, { waitUntil: "networkidle" });
check("a notice for a visit from the earlier page", await second_visit.locator("#came").isVisible());
await second_visit.close();

// The top
const all = front.coverage.all.gaps;
const headline = await page.locator('[data-n="headline"]').textContent();
check(
  "the headline has both shares",
  headline.includes(`${Math.round((all.hits.sonnet / all.questions) * 100)}%`) &&
    headline.includes(`${Math.round((all.hits.blind / all.questions) * 100)}%`),
  headline,
);
const range = all.questions && front.coverage.all.intervals["hits sonnet"].map((v) => Math.round(v * 100)).join(" and ");
const marking = await page.locator("#marking").textContent();
check("beside it stands who did the marking, and the range", marking.includes("no estimator") && marking.includes(range), range);
check("nothing is wider than the screen", (await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)) <= 0);
await shot("1-open");
for (let i = 0; i < pairs.length; i += 1) {
  const title = await page.locator("#pair h2").textContent();
  const loaded = await page.evaluate(async () => {
    const pictures = [...document.querySelectorAll("#pair img")];
    await Promise.all(pictures.map((p) => p.decode().catch(() => {})));
    return pictures.length > 0 && pictures.every((p) => p.naturalWidth > 300);
  });
  check(`pair ${i + 1} shows its words and pictures`, title === pairs[i].title && loaded, title);
  if (i < pairs.length - 1) await press(page.locator("#pair .turn button").nth(1));
}
await press(page.locator("#pair .turn button").nth(1));
check("after the last pair comes the first", (await page.locator("#pair h2").textContent()) === pairs[0].title);

// The orders
await page.locator("#orders").scrollIntoViewIfNeeded();
for (const [n, order] of ["written", "severity", "passes", "payer", "asked"].entries()) {
  await press(page.locator("#choice button").nth(n));
  const counts = (await texts(".strip > span")).join("|");
  const expected = front.tenders
    .map((t) => `${t.marks[order].filter((p) => p <= 20).length} of ${t.marks[order].length}`)
    .join("|");
  const share = Math.round(front.orders.all[order]["20"].share * 100);
  check(
    `sorted by ${order}`,
    counts === expected && (await page.locator("#reading").textContent()).includes(`${share}%`),
    `${share}%`,
  );
}
await page.waitForTimeout(900);
const placed = await page.evaluate((marks) => {
  const run = document.querySelector(".strip .run").getBoundingClientRect();
  const got = [...document.querySelectorAll(".strip:first-of-type .run i, .group + .strip .run i")]
    .slice(0, marks.length)
    .map((m) => (m.getBoundingClientRect().left - run.left) / run.width);
  return got.map((g) => Math.round(g * 1000));
}, front.tenders[0].marks.asked);
const wanted = front.tenders[0].marks.asked.map((p) => Math.round(((p - 1) / front.tenders[0].items) * 1000));
check(
  "the marks stand where the data puts them",
  placed.every((p, i) => Math.abs(p - wanted[i]) <= 3),
  placed.slice(0, 5).join(" "),
);
await page.locator("#orders").scrollIntoViewIfNeeded();
await shot("2-orders");

// One tender
const second = front.tenders[1];
await press(page.locator(`.strip[data-ref="${second.ref}"] a`));
await page.waitForFunction((t) => document.querySelector("#list").childElementCount === t, second.items);
check("a row opens its tender", (await page.locator("#which").inputValue()) === second.ref);
const full = await page.evaluate((ref) => fetch(`data/${ref}.json`).then((r) => r.json()), second.ref);
check(
  "every item and question is there",
  (await page.locator("#asked > li").count()) === full.questions.length,
  `${full.items.length} items, ${full.questions.length} questions`,
);
const seen = (list) => page.locator(`#${list} > li`).evaluateAll((rows) => rows.filter((r) => r.offsetParent).length);
check("a long list shows 20 rows first", (await seen("list")) === Math.min(20, full.items.length), `${await seen("list")}`);
await press(page.locator("#list-more"));
check(
  "and all of them after a press",
  (await seen("list")) === full.items.length && (await page.locator("#list-more").isHidden()),
);
for (const order of ["severity", "asked", "written"]) {
  await page.locator("#sort").selectOption(order);
  const first = full.items.find((i) => i.rank[order] === 1).title;
  check(`the list sorts by ${order}`, (await page.locator("#list .words").first().textContent()) === first, first);
}
const rank = (id) => full.items.find((i) => i.id === id).rank.written;
const best = (q) => Math.min(...q.read.map(rank));
const raised = full.questions.filter((q) => q.about === "gap" && q.read.length).sort((a, b) => best(a) - best(b));
// one whose item stands below the fold, so that the link has to open the list
const found = raised.slice(0, 20).find((q) => best(q) > 20) ?? raised[0];
check("the list is folded again", (await seen("list")) === Math.min(20, full.items.length));
await press(page.locator(`#question-${found.id} summary`));
await press(page.locator(`#question-${found.id} .link`).first());
await page.waitForTimeout(300);
const there = await page.evaluate(
  (id) => {
    const row = document.querySelector(`#item-${id}`);
    const box = row.getBoundingClientRect();
    return row.open && box.top < innerHeight && box.bottom > 0;
  },
  [...found.read].sort((a, b) => rank(a) - rank(b))[0],
);
check("a question leads to the item that raised it", there);
await shot("3-tender");
const links = await page.evaluate(() =>
  [...document.querySelectorAll("main a")]
    .map((a) => a.href)
    .filter((h) => !h.includes("#tender") && !h.startsWith(location.origin)),
);
check(
  "every outside link goes to CanadaBuys or a named source",
  links.every((h) => /^https:\/\/(canadabuys\.canada\.ca|github\.com|provision\.com)\//.test(h)),
  `${links.length} links`,
);
check(
  "no empty link",
  links.every((h) => !h.includes("null") && !h.includes("undefined")),
);

// By keyboard
await page.locator("#choice button").first().focus();
// Safari only goes from button to button when Option is held down
await page.keyboard.press(engine === "webkit" ? "Alt+Tab" : "Tab");
await page.keyboard.press("Enter");
check("the orders work from the keyboard", (await page.locator("#choice button").nth(1).getAttribute("aria-pressed")) === "true");
check("still nothing wider than the screen", (await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)) <= 0);
await shot("4-whole", { fullPage: true });
check("no errors", trouble.length === 0, trouble.slice(0, 3).join(" | "));
console.log(failed ? `${failed} failed` : "all passed", `(${engine}, ${mode})`);
await browser.close();
process.exit(failed ? 1 : 0);
