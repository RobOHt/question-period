const ORDERS = [
  ["written", "As written", "the order in which the model listed them"],
  ["severity", "Severity", "how bad the defect is as a defect in the documents"],
  [
    "payer",
    "Who pays",
    "work nobody priced first, then work between two trades, then contradictions, then cleanup",
    "The post by Provision that these four come from says they depend on how you package the trades, which the model did not know.",
  ],
  ["dollars", "Dollars", "the money at stake if it is noticed after signing"],
  ["asked", "Chance of being asked", "how likely a bidder is to send the question"],
];
const DEPTHS = [10, 20, 40];
const $ = (id) => document.getElementById(id);

/** Builds an element. Strings always become text, never markup. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const day = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("en-CA", { month: "long", day: "numeric", year: "numeric" });
const percent = (share) => `${Math.round(share * 100)}%`;
const load = (name) =>
  fetch(`data/${name}.json`).then((reply) => {
    if (!reply.ok) throw new Error(`${name} answered ${reply.status}`);
    return reply.json();
  });

/* The pairs at the top */

function showPair(pairs, index) {
  const pair = pairs[index];
  $("pair").replaceChildren(
    el(
      "div",
      { class: "left" },
      el("p", { class: "when" }, el("b", {}, "On the list"), el("span", {}, `from the package of ${day(pair.issued)}`)),
      el("h2", {}, pair.title),
      el("p", {}, pair.detail),
      el(
        "div",
        { class: "crops" },
        pair.crops.map((crop) =>
          el(
            "figure",
            {},
            el("img", { src: `crops/${crop.file}`, alt: crop.alt, width: crop.width, height: crop.height }),
            el("figcaption", {}, crop.caption, " ", el("a", { href: crop.url }, "Open the page")),
          ),
        ),
      ),
    ),
    el(
      "div",
      { class: "right" },
      el(
        "div",
        { class: "stays" },
        el("p", { class: "when" }, el("b", {}, "Asked by a bidder"), el("span", {}, `answered ${day(pair.answered)}`)),
        el(
          "dl",
          { class: "said" },
          el("dt", {}, "Q."),
          el("dd", {}, pair.question),
          el("dt", {}, "A."),
          el("dd", { class: "answer" }, pair.answer),
        ),
        el("p", { class: "note" }, `${pair.tender}, ${pair.owner}. `, el("a", { href: pair.source }, "Read the addendum")),
        el(
          "div",
          { class: "turn" },
          el("button", { onclick: () => showPair(pairs, (index + pairs.length - 1) % pairs.length) }, "Back"),
          el("button", { id: "next", onclick: () => showPair(pairs, (index + 1) % pairs.length) }, "Next pair"),
          el("span", { "aria-live": "polite" }, `${index + 1} of ${pairs.length}`),
        ),
      ),
    ),
  );
}

/* The findings */

function bar(parts) {
  const total = parts.reduce((sum, [, n]) => sum + n, 0);
  return [
    el(
      "div",
      { class: "bar", "aria-hidden": "true" },
      parts.filter(([, n]) => n).map(([kind, n]) => el("span", { class: kind, style: `flex:${n / total}` }, n)),
    ),
    el(
      "ul",
      { class: "key" },
      parts.map(([kind, n, words]) => el("li", {}, el("i", { class: kind }), el("span", {}, `${n} ${words}`))),
    ),
  ];
}

function table(head, rows) {
  return el(
    "div",
    { class: "table" },
    el(
      "table",
      {},
      el(
        "thead",
        {},
        el(
          "tr",
          {},
          head.map((h, i) => el("th", { scope: "col", class: i ? "n" : "" }, h)),
        ),
      ),
      el(
        "tbody",
        {},
        rows.map((row) =>
          el(
            "tr",
            {},
            row.map((cell, i) => (i ? el("td", { class: "n" }, cell) : el("th", { scope: "row" }, cell))),
          ),
        ),
      ),
    ),
  );
}

const TOPICS = [
  ["site", "Access, hours, site"],
  ["who", "Who does it or pays"],
  ["papers", "Permits, bonds, rules"],
  ["extent", "Part of the job or not"],
  ["product", "Product or material"],
  ["size", "Size or quantity"],
  ["pay", "Pay items"],
];

function findings(front) {
  const c = front.coverage.all;
  const { questions: n, hits, named } = c.gaps;
  const noise = front.noise;
  document.querySelector('[data-n="headline"]').textContent =
    `The model that read the package raised ${percent(hits.sonnet / n)} of what bidders asked about. A model that never opened it raised ${percent(hits.blind / n)}.`;
  const figures = [
    el(
      "div",
      {},
      el("h3", {}, "A list of old questions flatters any tool"),
      el(
        "p",
        {},
        `Bidders asked ${c.questions} questions, and ${n} of them were about gaps in the documents. The same model also wrote a list from the title and the notice alone, and that one raised more than a third of them without reading anything. It was the shorter list, too. Cut at random to the same length, the list from reading would raise ${percent(hits.read_cut / n)}.`,
      ),
      bar([
        ["both", hits.both, "raised by both lists"],
        ["only-read", hits.only_read, "only by the model that read the package"],
        ["only-blind", hits.only_blind, "only by the one that did not"],
        ["neither", hits.neither, "by neither"],
      ]),
    ),
    el(
      "div",
      {},
      el("h3", {}, "Reading pays off on products, sizes and pay items"),
      el(
        "p",
        {},
        `Questions about access and who pays come up on every job, so a list from experience has most of them. It has far fewer of the others, and it never says what is wrong in the documents. Counting only the items that do, such as which two sheets disagree, the list from reading keeps ${percent(named.sonnet / n)} and the other one has none.`,
      ),
      table(
        ["The question is about", "Asked", "Read", "Not read"],
        TOPICS.map(([topic, words]) => {
          const row = c.topics[topic];
          return [words, row.questions, percent(row.hits.sonnet / row.questions), percent(row.hits.blind / row.questions)];
        }),
      ),
    ),
    noise
      ? el(
          "div",
          {},
          el("h3", {}, "Most of a list written blind has been answered already"),
          el(
            "p",
            {},
            `I drew ${noise.sonnet.drawn} questions from each list and had a larger model look for the answers in the whole package, without telling it which list they came from.`,
          ),
          table(
            ["", "Read", "Not read"],
            [
              [
                "Still has to be asked",
                percent(noise.sonnet.open / noise.sonnet.drawn),
                percent(noise.blind.open / noise.blind.drawn),
              ],
              [
                "The package answers it",
                percent(noise.sonnet.answered / noise.sonnet.drawn),
                percent(noise.blind.answered / noise.blind.drawn),
              ],
              ["Does not apply", percent(noise.sonnet.idle / noise.sonnet.drawn), percent(noise.blind.idle / noise.blind.drawn)],
            ],
          ),
        )
      : null,
  ];
  $("figures").replaceChildren(...figures.filter(Boolean));
}

/** The reader has training data up to October 2026, so answers that came later cannot have been in it. */
function dates(front) {
  const { before, after } = front.coverage.all.dates;
  const share = (part) => percent(part.hits.sonnet / part.questions);
  $("dates").textContent = front.words.dates
    .replace("{after}", share(after))
    .replace("{late}", after.questions)
    .replace("{before}", share(before))
    .replace("{early}", before.questions);
}

/* The orders */

function strips(front, order) {
  const rows = $("strips");
  if (!rows.childElementCount) {
    for (const [round, name] of [
      ["building", "Buildings, first round"],
      ["civil", "Civil work, second round"],
    ]) {
      const some = front.tenders.filter((t) => t.round === round);
      if (!some.length) continue;
      rows.append(el("p", { class: "group" }, name));
      for (const t of some) {
        rows.append(
          el(
            "div",
            { class: "strip", "data-ref": t.ref },
            el("a", { href: "#tender", title: t.title, onclick: () => pickTender(t.ref) }, t.title),
            el(
              "div",
              { class: "run", "aria-hidden": "true" },
              t.marks.written.map(() => el("i")),
              el("u"),
            ),
            el("span", {}),
          ),
        );
      }
    }
  }
  for (const t of front.tenders) {
    const row = rows.querySelector(`[data-ref="${t.ref}"]`);
    const marks = t.marks[order];
    row.querySelectorAll("i").forEach((mark, i) => (mark.style.left = `${((marks[i] - 1) / t.items) * 100}%`));
    row.querySelector("u").style.left = `${Math.min(100, (20 / t.items) * 100)}%`;
    row.lastElementChild.textContent = `${marks.filter((p) => p <= 20).length} of ${marks.length}`;
  }
}

function curve(front, order) {
  const all = front.orders.all;
  const w = 460;
  const h = 330;
  const left = 44;
  const bottom = 34;
  const x = (k) => left + (k / 60) * (w - left - 8);
  const y = (share) => h - bottom - share * (h - bottom - 14);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Share of the bidders' questions reached after reading the first items, sorted by ${order}`);
  const draw = (tag, attributes, words) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
    if (words) node.textContent = words;
    svg.append(node);
  };
  for (const share of [0, 0.25, 0.5, 0.75, 1]) {
    draw("line", { x1: left, x2: w - 8, y1: y(share), y2: y(share), stroke: "rgb(255 255 255 / 0.18)" });
    draw("text", { x: left - 8, y: y(share) + 4, "text-anchor": "end" }, percent(share));
  }
  for (const k of [0, 10, 20, 30, 40, 50, 60]) draw("text", { x: x(k), y: h - 12, "text-anchor": "middle" }, k);
  const path = (points) => points.map(([k, s], i) => `${i ? "L" : "M"}${x(k).toFixed(1)} ${y(s).toFixed(1)}`).join("");
  const line = (name) => front.curves[name].map((s, k) => [k, s]).slice(0, 61);
  for (const [name] of ORDERS)
    if (name !== order)
      draw("path", { d: path(line(name)), fill: "none", stroke: "rgb(191 227 210 / 0.55)", "stroke-width": 1.6 });
  draw("path", { d: path(line("random")), fill: "none", stroke: "#fff", "stroke-width": 1.8, "stroke-dasharray": "2 5" });
  draw("path", { d: path(line(order)), fill: "none", stroke: "#ffe34d", "stroke-width": 3.4 });
  const label = ORDERS.find(([name]) => name === order)[1];
  const at = front.curves[order][26];
  draw("text", { class: "name", x: x(26) - 6, y: y(at) - 12, "text-anchor": "end" }, label);
  if (order !== "payer") draw("text", { x: x(26), y: y(front.curves.payer[26]) - 9, "text-anchor": "end" }, "who pays");
  const low = front.curves.random[44];
  draw("text", { x: x(44) + 4, y: y(low) + 22 }, "random");
  $("curve").replaceChildren(svg);
  const some = all[order];
  const [, , rule, note] = ORDERS.find(([name]) => name === order);
  $("reading").replaceChildren(
    `Sorted by ${label.toLowerCase()}, that is ${rule}. `,
    `The first 20 items hold ${percent(some[20].share)} of the questions the list raised. A shuffled list would hold ${percent(all.random[20])}.`,
    note ? ` ${note}` : "",
  );
}

function orders(front, first = "written") {
  const choose = (order) => {
    for (const b of $("choice").children) b.setAttribute("aria-pressed", String(b.dataset.order === order));
    strips(front, order);
    curve(front, order);
  };
  $("choice").replaceChildren(
    ...ORDERS.map(([name, label]) => el("button", { "data-order": name, onclick: () => choose(name) }, label)),
  );
  choose(first);
}

function ordersWords(front) {
  const { coverage, orders } = front;
  const known = {
    items: Math.round(coverage.all.items.sonnet / front.tenders.length),
    matched: Math.round(coverage.all.items_matched / front.tenders.length),
    random: percent(orders.all.random[20]),
    ...Object.fromEntries(ORDERS.map(([name]) => [name, percent(orders.all[name][20].share)])),
  };
  document.querySelector('[data-n="orders-headline"]').textContent = front.words.orders;
  $("orders-lede").textContent = front.words.ordersLede.replace(/\{(\w+)\}/g, (_, name) => known[name]);
}

/* One tender */

let shown = null;

async function pickTender(ref) {
  $("which").value = ref;
  try {
    shown = await load(ref);
  } catch (error) {
    $("facts").textContent = `This tender could not be loaded (${error.message}). Try again in a moment.`;
    return;
  }
  drawTender();
}

function place(item) {
  return item.rank[$("sort").value];
}

function drawTender() {
  const t = shown;
  const gaps = t.questions.filter((q) => q.about === "gap");
  $("facts").replaceChildren(
    `${t.owner}. Issued ${day(t.issued)}, closed ${day(t.closes)}, ${t.sheets} drawing sheets and ${t.text_pages} other pages. `,
    `The list raised ${gaps.filter((q) => q.read.length).length} of the ${gaps.length} questions about gaps. `,
    el("a", { href: t.notice }, "The notice on CanadaBuys"),
  );
  const items = [...t.items].sort((a, b) => place(a) - place(b));
  $("list-title").textContent = `What the model listed, ${items.length} items`;
  $("asked-title").textContent = `What bidders asked, ${t.questions.length} questions`;
  $("list").replaceChildren(...items.map((item) => itemRow(t, item)));
  const weight = (q) => (q.about !== "gap" ? 3 : q.read.length ? 0 : q.blind ? 1 : 2);
  const first = (q) => Math.min(...q.read.map((id) => place(t.items.find((i) => i.id === id))));
  const questions = [...t.questions].sort(
    (a, b) => weight(a) - weight(b) || (weight(a) === 0 ? first(a) - first(b) : a.id - b.id),
  );
  $("asked").replaceChildren(...questions.map((q) => questionRow(t, q)));
}

function open(id) {
  const row = $(id);
  row.open = true;
  row.scrollIntoView({ block: "center" });
  row.querySelector("summary").focus({ preventScroll: true });
}

const KIND = { conflict: "conflict", missing: "missing", unclear: "unclear" };

function itemRow(t, item) {
  return el(
    "li",
    {},
    el(
      "details",
      { id: `item-${item.id}`, class: item.asked.length ? "hit" : "" },
      el(
        "summary",
        {},
        el("span", { class: "no" }, place(item)),
        el("span", {}, el("span", { class: "words" }, item.title)),
        el("span", { class: "tag" }, KIND[item.kind]),
      ),
      el(
        "div",
        { class: "inside" },
        el("p", {}, item.detail),
        el("p", { class: "quote" }, item.question),
        el(
          "ul",
          { class: "cites" },
          item.evidence.map(([file, page, quote, state]) => {
            const source = t.files[file - 1];
            const name = source ? `${source.name}, page ${page}` : `file ${file}, page ${page}`;
            return el(
              "li",
              {},
              source?.url ? el("a", { href: `${source.url}#page=${page}` }, name) : name,
              quote ? `, “${quote}”` : "",
              state === "not found" || state === "no such page" ? el("b", {}, " (this quote is not on that page)") : "",
              state === "other page" ? " (this quote is on another page of the file)" : "",
            );
          }),
        ),
        item.asked.length
          ? el(
              "p",
              { style: "margin-top:12px" },
              "Raised by a bidder in ",
              item.asked.map((id, n) => [
                n ? ", " : "",
                el("button", { class: "link", onclick: () => open(`question-${id}`) }, `question ${id}`),
              ]),
            )
          : null,
      ),
    ),
  );
}

function questionRow(t, q) {
  const best = q.read.map((id) => t.items.find((i) => i.id === id)).sort((a, b) => place(a) - place(b));
  const [tag, found] =
    q.about === "gap"
      ? q.read.length
        ? [`item ${place(best[0])}`, true]
        : [q.blind ? "missed, but predictable" : "missed", false]
      : [{ settled: "was in the documents", other: "not about the documents", later: "about an addendum" }[q.about], false];
  return el(
    "li",
    {},
    el(
      "details",
      { id: `question-${q.id}` },
      el(
        "summary",
        {},
        el("span", { class: "no" }, q.id),
        el("span", {}, q.gap || (q.question.length > 130 ? `${q.question.slice(0, 126).trimEnd()} …` : q.question)),
        el("span", { class: found ? "tag found" : "tag" }, tag),
      ),
      el(
        "div",
        { class: "inside" },
        el(
          "dl",
          { class: "said" },
          el("dt", {}, "Q."),
          el("dd", {}, q.question),
          el("dt", {}, "A."),
          el("dd", { class: "answer" }, q.answer),
        ),
        best.length
          ? el(
              "p",
              {},
              "On the list as ",
              best.map((i, n) => [
                n ? ", " : "",
                el("button", { class: "link", onclick: () => open(`item-${i.id}`) }, `item ${place(i)}`),
              ]),
            )
          : null,
        el(
          "p",
          { class: "note" },
          t.answers[q.source] ? el("a", { href: t.answers[q.source] }, q.source) : q.source,
          `, first seen on ${day(q.date)}`,
        ),
      ),
    ),
  );
}

async function start() {
  if (new URLSearchParams(location.search).get("from") === "rfi-triage-lab") $("came").hidden = false;
  const front = await load("front");
  const pairs = await load("pairs").catch(() => []);
  if (pairs.length) showPair(pairs, 0);
  findings(front);
  dates(front);
  ordersWords(front);
  orders(front);
  $("which").replaceChildren(
    ...[
      ["building", "Buildings"],
      ["civil", "Civil work"],
    ].map(([round, name]) =>
      el(
        "optgroup",
        { label: name },
        front.tenders
          .filter((t) => t.round === round)
          .map((t) => el("option", { value: t.ref }, `${t.title} (${t.read} of ${t.gaps})`)),
      ),
    ),
  );
  $("sort").replaceChildren(...ORDERS.map(([name, label]) => el("option", { value: name }, label)));
  $("which").addEventListener("change", () => pickTender($("which").value));
  $("sort").addEventListener("change", drawTender);
  await pickTender(front.tenders[0].ref);
}

start().catch((error) => {
  $("problem").hidden = false;
  $("problem").textContent = `The data did not load (${error.message}). Reload the page to try again.`;
});
