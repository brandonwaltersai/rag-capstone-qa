# Reviewer guide

You are writing a test for a tool that answers questions by quoting documents. A good test includes questions it should answer and questions it should decline.

## Before you start
- Don't read the project's existing test questions or code. The test is only useful if your wording is independent.
- Use invented, public or openly licensed text. No personal, confidential or work-related information.
- Write the questions yourself. If you use an AI tool for any part, say so in the rationale.
- Don't show questions or labels to the developer before the test has been run.

## The pilot
Two reviewers write 25 questions each, 50 in total:

| Category | Total | What it means | Should the tool answer? |
|---|---:|---|---|
| `direct` | 10 | One sentence answers it | Yes |
| `multi_evidence` | 6 | Two or three sentences are all needed | Yes |
| `cross_document` | 4 | The answer needs sentences from at least two documents | Yes |
| `missing` | 10 | The documents don't say | No |
| `misleading` | 8 | Something looks like the answer but isn't | No |
| `contradiction` | 6 | The documents disagree and nothing settles it | No |
| `ambiguity` | 6 | The question has more than one possible meaning | No |

These are the final test's proportions at one tenth of the size. Use 50 to 100 documents in total, and keep the average below about 1,500 characters. Include documents that no question uses, some of them on similar topics, so that finding the right one is a real test.

## Fill in the spreadsheets
Copy `eval/document_intelligence/qualification-template/blank/`. The `example/` folder next to it shows one question of each category. Don't reuse its content.

**documents.csv**: one row per document
- `document_id`: a short unique name
- `family_id`: the same name for documents on one topic or from one source
- `split`: `development` for the pilot
- `text`: the document, ideally a few sentences to a few paragraphs
- `reviewer_status`: `unreviewed` until the second check is finished

**questions.csv**: one row per question
- `template_family_id`: the same name for questions that share a pattern; otherwise repeat the `question_id`
- `rationale`: why this category is right, in one sentence

**evidence.csv**: one row per sentence that answers a question; leave out questions the tool should decline
- `set_number`: `1` for all sentences needed together. If a different set of sentences would also answer the question, give it `2`.
- `sentence`: copied exactly, as one complete sentence that appears only once in that document. Use at most three per set.

Save as "CSV UTF-8" and keep the column names.

**Abbreviations:** the tool treats the period in "a.m. on" or "Dr. Lee" as the end of a sentence, so the checker rejects those sentences as evidence. They may appear elsewhere. If this forces you to change a sentence, mention it in the rationale, because it is a weakness of the tool.

## Check the files
From the project folder, after the [install step](../document-intelligence.md#local-launch), using `requirements-document-intelligence-dev.lock` as the file to install from:

```bash
python -m eval.qualification_template build path/to/your/folder
```

It names each problem to fix. Fix the first message about a question first; later messages about the same question often disappear.

## Label each other's questions
1. Send your partner the documents and questions with `category` and `rationale` emptied, and no evidence file.
2. Your partner fills in all three without discussing them with you.
3. Compare the two versions **before** discussing any differences:

```bash
python -m eval.qualification_template compare first-folder second-folder
```

4. Save that output. It is the agreement figure that gets reported.
5. Discuss each disagreement and agree on a label, or drop the question. Note what changed in the rationale.
6. Set `reviewer_status` to `independently_reviewed` in the final documents and questions, and run `build` again with `--output pilot.json`.

Send the file only to the custodian, or keep it until the developer has recorded the version to be tested.
