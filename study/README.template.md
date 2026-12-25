# Question Period

**Live** <https://roboht.github.io/question-period/>

Before a public tender closes, bidders send in questions and the owner publishes the answers. That makes a closed tender an exam for an AI that reviews drawings and specifications, and the answer key is public.

I gave a model the packages of {tenders} closed Canadian tenders as they were first issued, had it list what a bidder would need to ask, and compared the list with what bidders went on to ask. Models did the marking, and no estimator has checked it.

![Two notes that cannot both be true, and the question a bidder asked about them](docs/uat/01-pair.png)

## What came out

Bidders asked {questions} questions, and {gaps} of them were about gaps in the documents. {conflicts} are contradictions, {missing} are things that are not there, and {unclear} can be read in two ways.

| Of these gaps, the list | Read the documents | Had only the notice | Small model, read the documents |
|---|---|---|---|
| Raised | {read_hits_pct} ({read_hits_range}) | {blind_hits_pct} ({blind_hits_range}) | {small_hits_pct} ({small_hits_range}) |
| Raised and said what is wrong in the documents, added later | {read_named_pct} | was not asked to | {small_named_pct} |
| Items on the list, per tender | {read_items} | {blind_items} | {small_items} |
| Cost per tender at list price | ${read_cost} | ${blind_cost} | ${small_cost} |

The ranges are what 95 percent of redraws of the {tenders} tenders give. A question with several parts counts as raised when the list has one of its main parts.

{flatters_words}

| What the question is about, added later | Asked | Read the documents | Had only the notice |
|---|---|---|---|
{topics_table}

{open_words}

| Added after the first lists were in | Read the documents | Had only the notice | The bidders' own |
|---|---|---|---|
| Still has to be asked | {noise_read_open} | {noise_blind_open} | {noise_bidder_open} |
| The model says the package answers it | {noise_read_answered} | {noise_blind_answered} | {noise_bidder_answered} |
| Does not apply | {noise_read_idle} | {noise_blind_idle} | {noise_bidder_idle} |

{quotes_words}

{dates_words}

{orders_words}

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
3. **Evidence.** An item cites a file, a page and the words on it, and code looks the words up. Where the letters on a sheet are only lines, a text recognition reads them.
4. **The key.** A model copies the questions out of the addenda. Code checks that the wording stands in the file, notices numbers that were skipped and asks for them again. Two models label each question on their own from the question and the answer, and they agreed on {labels_agree} of {questions}. A third pass with the documents open settled the others. A larger model then looked for the answer to every gap in the first files. Where that matched what the owner answered, the question no longer counts, which took out {settled}. Before that the two lists raised {before_read_pct} and {before_blind_pct}.
5. **Matching.** A judge matches list and questions twice with the list in different orders. A larger model then looks at every match again, one pair at a time. Both see only the title and the question of an item. Nothing tells them which list it is from, but the wording often gives that away. The second look kept {kept_read_pct} of the pairs from reading and {kept_blind_pct} of those from the notice.
6. **Sorting.** Each order comes from ratings made in separate calls that see only the text of the items, shuffled, three times each.

The sample, the reading prompts and the main measures were written down in [`PROTOCOL.md`](PROTOCOL.md) before any model saw a package. The prompt of the second look was rewritten after the first lists had been judged and before it ran. Two reviews then found mistakes in the first versions, and the marking was done again. Everything that changed is listed at the end of that file.

## What it cannot tell you

- No estimator has checked any of this. The labels, the matches and the ratings come from models. If you price work for a living, [`data/for_an_estimator.csv`](data/for_an_estimator.csv) holds 50 pairs to mark, and [the file next to it](data/for_an_estimator_models.json) says what the models said.
- Two further runs of the larger model read 76 accepted matches and 50 missed gaps against the documents. They would have struck out 2 and counted 5 more as raised.
- Bidders ask about what worries them and keep quiet about what gives them an edge. A point that nobody raised can still be right, and expensive.
- The four buckets and the order that clears the last one first come from [a post by Provision](https://provision.com/blog/how-to-triage-700-ai-flagged-conflicts). The post leaves the dollars to an estimator, because they depend on how the trades are packaged and on the scope letters. Here a model guessed them and knew neither. I also put missing sizes and products into the third bucket, which the post does not mention.
- Some of the bidders' questions read as if a model had helped to write them, so a match is not always two minds arriving at the same point.
- All {tenders} are federal jobs, most of them repairs and replacements, and the largest package has {largest} drawing sheets.
- Each package was read once. Another run would give a somewhat different list.
{judge_words}

## Tests

```bash
uv run pytest                                   # {tests} tests
```

The unit tests cover the reading of packages, the quote check, the answer key, the marking, the orders and the command line on small files they write themselves. This file is written by `study/readme.py` from the results, and a test fails when the two differ. The page has a test of its own that compares what it shows with the data behind it, in Chrome and in Safari's engine, on a computer and on a phone.

```bash
npm install --no-save playwright-core && npx playwright-core install webkit
python3 -m http.server 5190 -d web &
node web/uat/flows.mjs http://localhost:5190/ phone
```

## The documents

The packages are not in this repository, because the drawings and specifications belong to their owners and designers. [`data/tenders.json`](data/tenders.json) lists every file with its address and checksum. CanadaBuys asks automated tools to stay out, so nothing here downloads from it, and the notice pages have to be opened by hand.

The questions and answers are copies of the versions published on [CanadaBuys](https://canadabuys.canada.ca/) by the owners named in that file, as the [terms of the Government of Canada](https://www.canada.ca/en/transparency/terms.html) allow for work that is not commercial. Names of people, their phone numbers and their email addresses have been left out, in the lists as well. None of the owners, designers or bidders has anything to do with this project.

The code is under the [MIT licence](LICENSE).

## Before this

An earlier page of mine at `roboht.github.io/rfi-triage-lab` ranked 738 conflicts that a script of mine had made up, by dollar amounts the same script had written into them. It proved nothing. I took it down on December 25, 2026, and made this instead.
