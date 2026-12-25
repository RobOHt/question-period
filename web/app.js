const ORDERS = [
  ["written", "The model's own order", "In the order in which the model wrote them, "],
  ["severity", "Severity", "Sorted by how bad each point is as a defect in the documents, "],
  [
    "passes",
    "Dollars, cleanup last",
    "With the cleanup last and the rest by the money at stake, ",
    "This is the way a post by Provision suggests, except that the post leaves the money to an estimator who knows the trade packages. Here a model guessed it.",
  ],
  [
    "payer",
    "Four buckets in turn",
    "With the four buckets of the same post in turn, work that nobody priced first, ",
    "The post names the buckets in this order and then sorts by dollars, as the button before this one does.",
  ],
  ["asked", "Chance of being asked", "Sorted by how likely a bidder is to send the question, "],
];
const SHOWN = 20;
const REPOSITORY = "https://github.com/RobOHt/question-period";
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
  const { noise } = front;
  const range = (key) => c.intervals[key].map((v) => Math.round(v * 100)).join(" and ");
  document.querySelector('[data-n="headline"]').textContent =
    `A model that read the documents raised ${percent(hits.sonnet / n)} of the gaps that bidders asked about. With only the notice it raised ${percent(hits.blind / n)}.`;
  $("marking").replaceChildren(
    "Models did the marking and no estimator has checked it. If you are one, ",
    el("a", { href: `${REPOSITORY}/blob/main/data/for_an_estimator.csv` }, "50 pairs are ready for you to mark"),
    `. In 95 of 100 random redraws of the tenders the first number stays between ${range("hits sonnet")} and the second between ${range("hits blind")}.`,
  );
  const figures = [
    el(
      "div",
      {},
      el("h3", {}, front.words.flatters),
      el(
        "p",
        {},
        `Bidders asked ${c.questions} questions, and ${n} of them were about gaps in the documents. The same model wrote a second list from the title and the notice alone. ${front.words.blind} It was the shorter list, too. Cut at random to the same length, the list from reading would raise ${percent(hits.read_cut / n)}. ${front.words.turn.replace("{early}", percent(front.checks.without_last_turn))}`,
      ),
      bar([
        ["both", hits.both, "raised by both lists"],
        ["only-read", hits.only_read, "only by the model that read the documents"],
        ["only-blind", hits.only_blind, "only by the one with the notice"],
        ["neither", hits.neither, "by neither"],
      ]),
    ),
    el(
      "div",
      {},
      el("h3", {}, front.words.topics),
      el("p", {}, front.words.topicsText.replace("{named}", percent(named.sonnet / n))),
      table(
        ["The question is about", "Asked", "Documents", "Notice"],
        TOPICS.map(([topic, words]) => {
          const row = c.topics[topic];
          return [words, row.questions, percent(row.hits.sonnet / row.questions), percent(row.hits.blind / row.questions)];
        }),
      ),
    ),
    el(
      "div",
      {},
      el("h3", {}, front.words.open),
      el("p", { id: "open" }),
      table(
        ["", "Documents", "Notice", "Bidders"],
        [
          ["Still has to be asked", "open"],
          ["The model finds an answer", "answered"],
          ["Does not apply", "idle"],
        ].map(([words, state]) => [
          words,
          ...["sonnet", "blind", "bidder"].map((k) => percent(noise[k][state] / noise[k].drawn)),
        ]),
      ),
    ),
  ];
  $("figures").replaceChildren(...figures);
  const { said_to_be_answered: checked, taken_out: settled } = front.checks;
  say("openText", { drawn: noise.sonnet.drawn, bidder: noise.bidder.drawn, checked, settled }, front, "open");
}

/** The reader has training data up to October 2026, so answers that came later cannot have been in it. */
function datesKnown(front) {
  const { before, after } = front.coverage.all.dates;
  const share = (part, list) => percent(part.hits[list] / part.questions);
  return {
    after: share(after, "sonnet"),
    before: share(before, "sonnet"),
    blindAfter: share(after, "blind"),
    blindBefore: share(before, "blind"),
    late: after.questions,
    early: before.questions,
  };
}

/** Puts the numbers into one of the written sentences. */
function say(words, known, front, id = words) {
  $(id).textContent = front.words[words].replace(/\{(\w+)\}/g, (_, name) => known[name].toLocaleString("en-CA"));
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
  const [, label, rule, note] = ORDERS.find(([name]) => name === order);
  const at = front.curves[order][26];
  draw("text", { class: "name", x: x(26) - 6, y: y(at) - 12, "text-anchor": "end" }, label);
  if (order !== "payer") {
    // The lowest line gets its name in the empty corner below it
    const from = y(front.curves.payer[27]) + 3;
    draw("line", { x1: x(27), x2: x(27), y1: from, y2: y(0.2), stroke: "rgb(191 227 210 / 0.55)" });
    draw("text", { x: x(27) + 6, y: y(0.2) + 4 }, "four buckets in turn");
  }
  const low = front.curves.random[44];
  draw("text", { x: x(44) + 4, y: y(low) + 22 }, "random");
  $("curve").replaceChildren(svg);
  $("reading").replaceChildren(
    `${rule}the first ${SHOWN} items hold ${percent(all[order][SHOWN].share)} of the questions the list raised. A shuffled list would hold ${percent(all.random[SHOWN])}.`,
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
  const { coverage, orders, checks } = front;
  const known = {
    items: Math.round(coverage.all.items.sonnet / front.tenders.length),
    matched: Math.round(coverage.all.items_matched / front.tenders.length),
    random: percent(orders.all.random[20]),
    most: percent(Math.max(...Object.values(checks.first_20_of_all_gaps))),
    ...Object.fromEntries(ORDERS.map(([name]) => [name, percent(orders.all[name][20].share)])),
  };
  document.querySelector('[data-n="orders-headline"]').textContent = front.words.orders;
  say("ordersLede", known, front, "orders-lede");
  say("rule", {}, front);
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
  fill(
    "list",
    items.map((item) => itemRow(t, item)),
    "items",
  );
  const weight = (q) => (q.about !== "gap" ? 3 : q.read.length ? 0 : q.blind ? 1 : 2);
  const first = (q) => Math.min(...q.read.map((id) => place(t.items.find((i) => i.id === id))));
  const questions = [...t.questions].sort(
    (a, b) => weight(a) - weight(b) || (weight(a) === 0 ? first(a) - first(b) : a.id - b.id),
  );
  fill(
    "asked",
    questions.map((q) => questionRow(t, q)),
    "questions",
  );
}

/** Shows the first rows and keeps the others behind a button. */
function fill(id, rows, words) {
  const list = $(id);
  list.classList.toggle("short", rows.length > SHOWN);
  list.replaceChildren(...rows);
  const more = $(`${id}-more`);
  more.hidden = rows.length <= SHOWN;
  more.textContent = `Show all ${rows.length} ${words}`;
  more.onclick = () => unfold(id);
}

function unfold(id) {
  $(id).classList.remove("short");
  $(`${id}-more`).hidden = true;
}

function open(id) {
  const row = $(id);
  unfold(row.closest("ol").id);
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
  say("dates", datesKnown(front), front);
  const { before_the_cut: cut, second_look_kept: kept } = front.checks;
  say("key", { ...front.key, beforeRead: percent(cut.sonnet / cut.gaps), beforeBlind: percent(cut.blind / cut.gaps) }, front);
  say("matching", { keptRead: percent(kept.sonnet), keptBlind: percent(kept.blind) }, front);
  say("evidence", front.key, front);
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
