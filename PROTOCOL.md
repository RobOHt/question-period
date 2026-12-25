# Protocol

Written on December 25, 2026, before any model had seen the 28 tenders. Changes after that date are listed at the end.

## Questions

1. Of the questions that bidders asked about gaps in the documents, how many does a model raise when it reads the package as it was first issued?
2. How many of them does a list raise that was written from the notice alone, without opening a document?
3. When the list is sorted by severity, by who pays, by dollars, or by the chance that a bidder asks, how soon does each order reach what bidders asked?

## Sample

Construction notices on CanadaBuys that were published and closed in 2026 and not cancelled, without defence, police, border and prison work. From these, every tender with

- eight or more questions from bidders that the owner answered in public
- 3 to 50 drawing sheets, counting pages with a long side of 16.5 inches or more
- 60 to 450 other pages

in the English files of the first day. That gives 16 building tenders with 337 questions and 12 civil tenders with 414. The building tenders are the first round and the civil tenders the second. The questions were counted before this rule was set, and nothing else about the answers was looked at. Three other tenders were used to write the prompts.

## Answer key

A model copies the questions and answers out of the addenda, and code checks that the wording stands in the files. Two models label each question on their own as a gap in the documents, as settled by the documents, as something that a later addendum brought in, or as something else. Where they differ, a third pass by Claude Opus 5.6 with the documents open decides. Only gaps count.

## Lists

- **Read.** Claude Sonnet 5.6 gets the whole package, pages as text and drawing sheets as pictures, and lists points in five turns. Medium effort, one run.
- **Read, small model.** The same with Claude Haiku 5.5.
- **Not read.** Claude Sonnet 5.6 gets the title and the text of the notice and writes 60 points from experience.

## Matching

A judge (Claude Sonnet 5.6) gets the questions and one list in shuffled order and says which items raise the same point as each question. It does this twice with different orders. A further pass by Claude Opus 5.6 reads every match and strikes out those that do not hold.

All labels and matches are made by models. No estimator has checked them.

## Orders

Each item is scored in separate calls that see only the text of the items, in shuffled order, three times each. The mean counts.

- **Severity**, how bad the defect is as a defect in the documents
- **Who pays**, the four buckets of Provision's post of October 13, 2026, and dollars within a bucket
- **Dollars** alone
- **Chance** that a bidder asks
- **As written**, the order in which the model listed them

## What will be reported

For each order the share of the found gap questions that come up within the first 10, 20 and 40 items, against the exact value for a random order. An interval for each difference comes from resampling tenders. I will call one order better than another only if that interval leaves out zero in the first round and the difference has the same sign in the second.

## Changes

- **Second look at the matches.** When the first lists had been judged, and before the second look had run on any of them, I saw that the judge accepts general questions. "Which countertops are required?" matched a bidder who had found epoxy on one sheet and stainless steel on another. Such an item would have drawn out the answer and says nothing about the documents. So the second look now answers two things, whether the item asks for what the bidder asked for, and whether it also names what is wrong. Both are reported.
- **Length.** The list from reading turned out longer than 60 items. The share that 60 items drawn from it at random would hold is reported next to it.
- **Noise.** Added after the first lists were in, to see how much of each list is worth sending. For every tender ten questions are drawn at random from the list that was read and ten from the one that was not. Claude Opus 5.6 gets them in mixed order without knowing where they come from, together with the whole package, and says which are still open and which the package already answers, with the page.
- **Lost pictures.** After the first runs the noise check said about one tender that sheets were not visible. A setting in my harness made the command line tool shrink every picture to 2,000 pixels and leave pictures out of the largest requests, without saying so. I measured what every package had been billed against what it should cost. Most had lost nothing but size. The ones that had lost pictures were read and judged again from the start, and their first results were thrown away. All pictures are now 2,000 pixels on the long edge, and the harness refuses an answer when the bill is too small for what was sent.
- **Topics and dates.** Added after the results were in, to see where the lists differ. A model sorted the gaps by what they are about without knowing which of them had been raised, and a second model chose the same topic for 454 of 501. The gaps are also split at the end of the training data of the model that wrote the lists.
- **Overlooked matches.** Added after the results were in. For every gap that a list had missed, the second look also got the four items with the closest wording.

## Second round of marking

A reviewer who had not seen my conclusions went through the first version, which covered 28 tenders. They found the mistakes below. The lists that the two models had written while reading were kept. Everything after them was done again.

- **Sample.** Four civil tenders that meet the rule had been left out when I typed the list of references, cb-876-50781814, cb-406-77989353, cb-428-37324676 and cb-714-81019125. They are in now, so there are 32 tenders with 801 questions. The candidates were all construction notices of 2026 with at least three files and one amendment. The word filter that keeps defence, police and prison work out also caught two other tenders, cb-735-52542782 and cb-948-19203980, because of the words security and secure. Their files had not been saved when I noticed that the site asks automated tools to stay out, so they were never counted.
- **Notices.** The list without documents had been written from the first 1,500 characters of each notice. That cut the text of 13 tenders, in eight of them before the work was described. It now gets the whole notice, without the lines that were added after the first day and without names.
- **Marking.** The judge and the second look had seen the explanations that only the lists from reading have, so they could tell the lists apart. They now see the title and the question of an item. That does not make them blind, because the titles from reading are longer and the wording often gives the list away. Whether an item also says what is wrong is asked in a separate pass, and only for the lists from reading, because the other list was never asked to explain anything.
- **Answer key.** The labels had been made from the question and the answer alone. Claude Opus 5.6 now also looks for the answer to every gap in the first files, with the bidders' questions mixed among those drawn from the lists and without knowing which is which. Where the files already said what the owner answered, the question no longer counts as a gap. That took out 54 of 526. Eight more would have gone the same way, and I kept them because the owner had to add something to answer them. Five questions about sites that were dropped at a site visit are no longer counted as gaps either. The two models that sort the gaps by topic now agree on 432 of 472.
- **Who pays.** The post by Provision does not end with its four buckets. It goes on to clear the last one and to sort the rest by dollars. That order is in now, next to the four buckets one after the other, which is what this protocol had planned.
- **Quotes.** Sheets whose letters are drawn as lines were read with a text recognition, so that quotes from them can be checked as well.
- **Examples.** Two of the seven examples at the top of the page were replaced. An annex of the first day had settled one, and the other contained a wrong statement about a third detail.

## After the second review

A second reviewer, who knew the findings of the first, went through that version. The lists and the matches stayed as they were.

- Six of the eight questions above were put back into the key.
- The page and the README now say that the second look could often tell the lists apart, that the check for answers in the first files calls too many questions settled, that the reader had been asked for points which come up on nearly every job, and what the two shares are without those points and before the cut.
- Every pair of orders is tested by the rule above at every depth, and all that pass are listed. Before that I had written that I could not tell most of them apart, which was wrong.
- The order that clears the last bucket and then goes by dollars was called "who pays". It puts the same items first as plain dollars, so it has that name now.
- Two more examples were replaced. One was a stale reference that a note on the same sheet resolves, and the other compared the scope of work with a drawing of the old floor.
- 50 pairs were drawn for an estimator to mark, in `data/for_an_estimator.csv`.
