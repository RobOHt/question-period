# Question Period

**Live** <https://roboht.github.io/question-period/>

Before a public tender closes, bidders send in questions and the owner publishes the answers. That makes every closed tender an exam for an AI that reviews drawings and specifications, and the marking has been done already.

I gave a model the packages of {tenders} closed Canadian tenders as they were first issued, had it list what a bidder would need to ask, and checked the list against what bidders went on to ask.

![Two notes that cannot both be true, and the question a bidder asked about them](docs/uat/01-pair.png)

## What came out

Bidders asked {questions} questions, and {gaps} of them were about gaps in the documents. {conflicts} are contradictions, {missing} are things that are not there, and {unclear} can be read in two ways.

| | Model that read the package | Same model, only the notice | Small model that read it |
|---|---|---|---|
| Asked for what the bidder asked | {read_hits_pct} | {blind_hits_pct} | {small_hits_pct} |
| Also said what is wrong in the documents | {read_named_pct} | {blind_named_pct} | {small_named_pct} |
| Items on the list, per tender | {read_items} | {blind_items} | {small_items} |
| Cost per tender at list price | ${read_cost} | ${blind_cost} | ${small_cost} |

**A list of old questions flatters any tool.** A model that never opened a document raised {blind_hits_pct} of what bidders asked, because many questions come up on every job, such as when the power can be off and who pays for the permit. The documents make the difference where a question is about a product, a size or a pay item.

| What the question is about | Asked | Read | Only the notice |
|---|---|---|---|
{topics_table}

So anyone who tests a review tool on a closed job should count a hit only when the finding says what is wrong and where. On that count the list from reading keeps {read_named_pct}, and the other one has none.

**Most of a list written blind has been answered already.** I drew {noise_drawn} questions from each list and had a larger model look for the answers with the whole package in hand. {noise_read_open} of the questions from reading still had to be asked, against {noise_blind_open} of the others.

**The model does not make up its evidence.** Of the {quotes_checked} quotes that can be looked up in the text of a file, {quotes_found} stand on the page the model named, {quotes_elsewhere} stand on another page of the same file, and none is missing. Another {quotes_picture} come from drawings whose letters are only lines, and code cannot check those.

**It was not repeating answers it had seen.** Claude Sonnet 5.6 has [training data up to October 2026](https://platform.claude.com/docs/en/models/overview). It raised {late_pct} of the {late} gaps that were answered after that, and {early_pct} of the {early} that were answered before.

**Severity reaches the bidders' questions sooner than who pays.** The list has about {read_items} items for each tender, so what comes first decides how much of it anyone reads. {orders_words}

| Sorted by | First 10 | First 20 | First 40 |
|---|---|---|---|
{orders_table}

The table gives the share of the questions the list raised that come up within the first items.

{rounds_words}

## Mark your own list

Export the findings of any tool for one of the {tenders} tenders as a CSV, best first, with a column called title, detail or question.

```bash
git clone https://github.com/RobOHt/question-period && cd question-period
uv run qp grade data/keys/cb-485-10790832.json findings.csv
```

It says how many of the bidders' questions the list raised, how far down each one is, and what a shuffled list would reach. The answer key can also be a CSV with the columns question and answer, such as the RFI log of a job you finished.

Two more commands do the rest on your own files.

```bash
uv run qp review package/ -o list.json       # reads a folder of PDFs and writes a list
uv run qp key addenda/ -o key.json           # copies the bidders' questions out of the addenda
```

All of them call Claude through [Claude Code](https://claude.com/claude-code), so `claude` has to be installed and signed in. Reading a package in this study cost ${read_cost} on average at list price and took about {read_minutes} minutes.

## How it works

1. **The package.** A notice on CanadaBuys shows the day each file was added. The files of the first day are the package, and what came later holds the answers.
2. **Reading.** Text pages go in as text. Drawing sheets go in as pictures with the text the file holds, and a large sheet with little text is cut in four so that small notes stay legible. The list is made in five turns of one conversation, so the package is paid for once.
3. **Evidence.** Every item cites a file, a page and the words on it, and code looks the words up.
4. **The key.** A model copies the questions out of the addenda. Code checks that the wording stands in the file, notices numbers that were skipped and asks for them again. Two models label each question on their own, and they agreed on {labels_agree} of {questions}.
5. **Matching.** A judge matches list and questions twice with the list in different orders. A larger model then looks at every match again, one pair at a time, without knowing which list it is from.
6. **Sorting.** Each order comes from ratings made in separate calls that see only the text of the items, shuffled, three times each.

The sample, the prompts and the measures were written down in [`PROTOCOL.md`](PROTOCOL.md) before any model saw a package. What I changed later is listed at the end of it.

## What it cannot tell you

- No estimator has checked any of this. The labels, the matches and the ratings come from models.
- Bidders ask about what worries them and keep quiet about what gives them an edge. A point that nobody raised can still be right, and expensive.
- The order by who pays follows the four buckets of [a post by Provision](https://provision.com/blog/how-to-triage-700-ai-flagged-conflicts). The post says that the answer depends on how you package the trades and what your scope letters say, and the model that filled the buckets knew neither. I also put missing sizes and products into the third bucket, which the post does not mention.
- Some of the bidders' questions read as if a model had helped to write them, so a match is not always two minds arriving at the same point.
- All {tenders} are federal jobs, most of them repairs and replacements, and the largest package has {largest} drawing sheets.
- Each package was read once. Another run would give a somewhat different list.
{judge_words}

## Tests

```bash
uv run pytest                                             # {tests} tests
node web/uat/flows.mjs http://localhost:5190/ phone       # the page in a real browser
```

The unit tests cover the reading of packages, the quote check, the answer key, the orders and the command line on small PDFs they write themselves. The page test compares what the page shows with the data behind it, in Chrome and in Safari's engine, on a desktop and on a phone. This file is written by `study/readme.py` from the results, and a test fails when the two differ.

## The documents

The packages are not in this repository, because the drawings and specifications belong to their owners and designers. [`data/tenders.json`](data/tenders.json) lists every file with its address and checksum. CanadaBuys asks automated tools to stay out, so nothing here downloads from it, and the notice pages have to be opened by hand.

The questions and answers are copies of the versions published on [CanadaBuys](https://canadabuys.canada.ca/) by the owners named in that file, as the [terms of the Government of Canada](https://www.canada.ca/en/transparency/terms.html) allow for work that is not commercial. Names of people, their phone numbers and their email addresses have been left out, in the lists as well. None of the owners, designers or bidders has anything to do with this project.

The code is under the [MIT licence](LICENSE).

## Before this

An earlier page of mine at `roboht.github.io/rfi-triage-lab` ranked 738 made up conflicts by dollar amounts that a script had written into them, which proved nothing. I took it down on December 25, 2026, and made this instead.
