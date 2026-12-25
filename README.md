# Question Period

**Live** <https://roboht.github.io/question-period/>

Before a public tender closes, bidders send in questions and the owner publishes the answers. That makes a closed tender an exam for an AI that reviews drawings and specifications, and the answer key is public.

I gave a model the packages of 32 closed Canadian tenders as they were first issued, had it list what a bidder would need to ask, and compared the list with what bidders went on to ask. Models did the marking, and no estimator has checked it.

![Two notes that cannot both be true, and the question a bidder asked about them](docs/uat/01-pair.png)

## What came out

Bidders asked 801 questions, and 472 of them were about gaps in the documents. 85 are contradictions, 231 are things that are not there, and 156 can be read in two ways.

| Of these gaps, the list | Read the documents | Had only the notice | Small model, read the documents |
|---|---|---|---|
| Raised | 68% (64% to 74%) | 35% (29% to 42%) | 43% (38% to 50%) |
| Raised and said what is wrong in the documents, added later | 65% | was not asked to | 39% |
| Items on the list, per tender | 90 | 60 | 116 |
| Cost per tender at list price | $2.32 | $0.05 | $1.02 |

The ranges are what 95 percent of redraws of the 32 tenders give. A question with several parts counts as raised when the list has one of its main parts.

**A list of old questions flatters any tool.** A model that never opened a document raised 35% of the gaps, because many questions come up on every job, such as when the power can be off and who may enter the site. It has few of those about a product, a size, a pay item or what belongs to the job.

The reader gained from the same habit. The last of its five turns asked for points that come up on nearly every job, and without those it raises 62%. Its list is also the longer one, and cut at random to the length of the other it would raise 47%. So anyone who tests a review tool on a closed job should also grade a list that was written without the documents, or count a hit only when the finding says what is wrong and where.

| What the question is about, added later | Asked | Read the documents | Had only the notice |
|---|---|---|---|
| Access, hours, shutdowns and the state of the site | 104 | 76% | 61% |
| Who does it, supplies it or pays for it | 55 | 87% | 38% |
| Permits, forms, bonds and rules of the tender | 61 | 62% | 41% |
| Whether something is part of the job, and how far it goes | 64 | 67% | 27% |
| Which product, material or finish | 62 | 60% | 19% |
| A size, quantity, depth or position | 79 | 59% | 23% |
| How work is measured and which pay item covers it | 47 | 66% | 17% |

**Its questions had to be asked about as often as the bidders' own.** I drew 320 questions from each list, mixed them with the 526 that bidders had asked about gaps, and had a larger model look for the answers in the first files without telling it where a question came from. That model is quick to say that something is settled. It said so about 176 of the bidders' questions, and compared with what the owner went on to answer it was right about 54. So the first row is too low, and only the three columns can be compared with each other.

| Added after the first lists were in | Read the documents | Had only the notice | The bidders' own |
|---|---|---|---|
| Still has to be asked | 74% | 28% | 67% |
| The model says the package answers it | 25% | 67% | 32% |
| Does not apply | 0% | 4% | 2% |

**No quote was made up, as far as code can tell.** Of 5,494 citations, 4,440 stand in the text of the page that the model named, and a text recognition found 865 more on sheets whose letters are drawn as lines. 52 stand on another page of the same file, 61 could not be read, and 76 describe something in a drawing without quoting it. No quote that could be read was missing from its file.

**I see no sign that it repeated answers it had seen.** Claude Sonnet 5.6 has [training data up to October 2026](https://platform.claude.com/docs/en/models/overview). It raised 74% of the 110 gaps that were answered after that and 67% of the 362 from before, a difference that could be chance. With the notice alone it was 35% and 35%. This split was added later.

**The first 20 items hold about half of what the list raised, in most orders.** The list has about 90 items for each tender and bidders asked about 9 of them, so what comes first decides how much of it anyone reads. The first 20 never hold more than 37% of all the gaps.

| Sorted by | First 10 | First 20 | First 40 |
|---|---|---|---|
| Chance that a bidder asks | 37% | 54% | 76% |
| The model's own order | 33% | 53% | 67% |
| Severity | 33% | 51% | 71% |
| Dollars at stake | 31% | 48% | 71% |
| Dollars, cleanup last, added later | 31% | 48% | 71% |
| The four buckets in turn | 22% | 33% | 63% |
| At random | 13% | 25% | 48% |

The table gives the share of the questions the list raised that come up within the first items.

The protocol lets me call one order better than another only when the difference is clear in the first round and points the same way in the second. These are the 12 of 45 comparisons that pass. With so many tests one or two may be chance.

| Better | Than | Within the first | Buildings, with interval | Civil jobs |
|---|---|---|---|---|
| The model's own order | The four buckets in turn | 20 | 15 (2 to 25) | 23 |
| Chance that a bidder asks | The model's own order | 40 | 13 (6 to 21) | 6 |
| Severity | The four buckets in turn | 20 | 15 (4 to 25) | 20 |
| Chance that a bidder asks | The four buckets in turn | 10 | 19 (11 to 27) | 11 |
| Chance that a bidder asks | The four buckets in turn | 20 | 20 (8 to 33) | 21 |
| Chance that a bidder asks | The four buckets in turn | 40 | 17 (6 to 29) | 9 |
| Chance that a bidder asks | Dollars, cleanup last | 10 | 11 (5 to 19) | 1 |
| Chance that a bidder asks | Dollars, cleanup last | 20 | 10 (3 to 20) | 3 |
| Chance that a bidder asks | Dollars, cleanup last | 40 | 10 (4 to 18) | 1 |
| Chance that a bidder asks | Dollars at stake | 10 | 11 (5 to 19) | 1 |
| Chance that a bidder asks | Dollars at stake | 20 | 10 (3 to 20) | 3 |
| Chance that a bidder asks | Dollars at stake | 40 | 10 (4 to 18) | 1 |

The chance of being asked does best, although on the civil jobs it is ahead of dollars by only 1 to 3 points. No order beats severity.

The last of the four buckets, cleanup, is worth clearing first, as the post by Provision says. Bidders asked about 4% of the points in it and 12% of the others. The first bucket, work that nobody priced, does not stand out with 12%. The yardstick is what bidders asked in public, which is not the same as what costs the most, and a bidder who spots work that nobody priced has a reason to keep quiet about it.

## Mark your own list

Export the findings of any tool for one of the 32 tenders as a CSV, best first, with a column called title, detail or question.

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

All of them call Claude through [Claude Code](https://claude.com/claude-code), so `claude` has to be installed and signed in. Reading a package in this study cost $2.32 on average at list price and took about 6 minutes.

## How it works

1. **The package.** A notice on CanadaBuys shows the day each file was added. The files of the first day are the package, and what came later holds the answers.
2. **Reading.** Text pages go in as text. Drawing sheets go in as pictures with the text the file holds, and a large sheet with little text is cut in four so that small notes stay legible. The list is made in five turns of one conversation, so the package is paid for once.
3. **Evidence.** An item cites a file, a page and the words on it, and code looks the words up. Where the letters on a sheet are only lines, a text recognition reads them.
4. **The key.** A model copies the questions out of the addenda. Code checks that the wording stands in the file, notices numbers that were skipped and asks for them again. Two models label each question on their own from the question and the answer, and they agreed on 747 of 801. A third pass with the documents open settled the others. A larger model then looked for the answer to every gap in the first files. Where that matched what the owner answered, the question no longer counts, which took out 54. Before that the two lists raised 66% and 34%.
5. **Matching.** A judge matches list and questions twice with the list in different orders. A larger model then looks at every match again, one pair at a time. Both see only the title and the question of an item. Nothing tells them which list it is from, but the wording often gives that away. The second look kept 75% of the pairs from reading and 45% of those from the notice.
6. **Sorting.** Each order comes from ratings made in separate calls that see only the text of the items, shuffled, three times each.

The sample, the reading prompts and the main measures were written down in [`PROTOCOL.md`](PROTOCOL.md) before any model saw a package. The prompt of the second look was rewritten after the first lists had been judged and before it ran. Two reviews then found mistakes in the first versions, and the marking was done again. Everything that changed is listed at the end of that file.

## What it cannot tell you

- No estimator has checked any of this. The labels, the matches and the ratings come from models. If you price work for a living, [`data/for_an_estimator.csv`](data/for_an_estimator.csv) holds 50 pairs to mark, and [the file next to it](data/for_an_estimator_models.json) says what the models said.
- Two further runs of the larger model read 76 accepted matches and 50 missed gaps against the documents. They would have struck out 2 and counted 5 more as raised.
- Bidders ask about what worries them and keep quiet about what gives them an edge. A point that nobody raised can still be right, and expensive.
- The four buckets and the order that clears the last one first come from [a post by Provision](https://provision.com/blog/how-to-triage-700-ai-flagged-conflicts). The post leaves the dollars to an estimator, because they depend on how the trades are packaged and on the scope letters. Here a model guessed them and knew neither. I also put missing sizes and products into the third bucket, which the post does not mention.
- Some of the bidders' questions read as if a model had helped to write them, so a match is not always two minds arriving at the same point.
- All 32 are federal jobs, most of them repairs and replacements, and the largest package has 45 drawing sheets.
- Each package was read once. Another run would give a somewhat different list.
- The judge can overlook a match. For the 149 gaps that the list from reading missed, the second look also got the four items with the closest wording, and it accepted one for 4 of them. For the list from the notice it was 1 of 308.

## Tests

```bash
uv run pytest                                   # 75 tests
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
