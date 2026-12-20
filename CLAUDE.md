# Working on the judiciary PYQ bank

Owner's goal: one large, accurate question bank of state judicial service (Civil Judge) previous-year papers, organised by subject, every question with a ref like `RJS 2016`. Target states for the owner: UP PCS-J, RJS, BJS.

## Rules for content

- Only real questions from real papers. Never write, reconstruct or "fill in" a question from memory.
- Keep **law** questions only (prelims MCQs and mains). Drop GK, English/Hindi language, computer and reasoning questions. The UP prelims law paper is the exception: it includes international organisations and current international affairs, which are kept.
- Drop other states' local laws (rent control, land revenue codes and so on). **Keep UP local laws.**
- Keep the answer key separate from the questions (`answers.json`; key at the back of each PDF). Label every answer by source: `o` = official key, `c` = compiled key printed with a published copy. Official keys override compiled ones (`data/official_keys.tsv`).
- Never commit downloaded PDFs (`pipeline/sources/` is gitignored). Their URLs are in `pipeline/data/downloads.tsv`.

## Layout (`pipeline/`)

- `data/prelims_files.tsv`: one row per prelims paper (hash, state, year, variant, paper, parser, status).
- `data/mains_files.tsv`: one row per mains paper.
- `data/official_keys.tsv`: official keys to apply (question-id prefix, key hash, format, series).
- `data/downloads.tsv`: source URL for each file hash.
- `data/parsed/`: parsed output per paper (`<hash>.json` prelims, `m_<hash>.json` mains). This is the build input, so committed.
- `data/keys/`: text of official key PDFs. `text/ocr/`: OCR text of scanned papers (slow to redo, so committed; mains OCR is `m_<hash>.txt`).
- `text/html/`: text of papers transcribed on web pages (legal60.com / legalbites.in), saved by `fetch_post.py`. Committed, because pages change.
- `scripts/`:
  - `parse_jg.py`: typeset two-column MCQ papers, inline `Ans.` or a trailing key table.
  - `parse_ocr_bi.py`: OCR'd bilingual booklets, keeps the English version.
  - `parse_mains.py`: descriptive papers, filters out Hindi and keeps English parts.
  - `parse_html_mcq.py` / `parse_html_mains.py`: papers saved from web pages (question text, options and answer letters only; explanations are dropped).
  - `dupcheck.py <hash>`: how many questions of a parsed paper are already in the bank, by ref (spots duplicates and confirms years).
  - `coverage.py`: prints the README coverage table.
  - `classify.py`: keyword subject classifier and local-law/GK filters.
  - `catalog.py`: exam codes and state names.
- `build.sh`: rebuilds everything into `../docs`.

## Adding a paper

1. Find the PDF. Prefer the official site (High Court or PSC). Coaching-site copies (toprankers CDN, static.pw.live, adda247) are fine for question text, but don't copy their explanations.
2. Run:
   `cd pipeline && python3 scripts/add_paper.py --url <pdf> --state RJ --year 2013 --stage prelims`
   - Use `--paper "Civil Law-I"` for prelims split into booklets, or the paper label for mains.
   - Use `--parser ocr` for scans. OCR needs tesseract with `eng+hin`.
   - For a paper transcribed on a web page use `--html <url>` instead of `--url`. legal60.com mirrors LegalBites' transcriptions of many prelims and mains papers (list them with the WordPress API: `https://legal60.com/wp-json/wp/v2/posts?search=...`). Check the year against the paper: LegalBites names papers by the year the exam was held, while the bank uses the recruitment year printed on the paper (UP 2022 mains were held in 2023). Run `dupcheck.py` to make sure it is not a paper already in the bank.
3. Check the printed counts: questions parsed and complete, numbering gaps. Fix the parser if a paper is badly off. Run `python3 scripts/check.py <hash>` for missing numbers, bad options and missing answers.
4. If an official key exists, save its text as `data/keys/<hash>.txt` (`pdftotext -layout`) and add a row to `data/official_keys.tsv`. The format is `uppsc`, `rhc` or `bpsc`, or add a new parser in `official_keys.py`. Use series `auto` to match the copy against the compiled answers.
5. Run `./build.sh` and confirm the totals moved as expected. Spot-check a few new questions in `docs/questions.json` against the PDF. Commit `pipeline/` and `docs/` together.

## Known gaps (next sessions)

- UP PCS-J prelims **law** paper 2012: only the GK paper has been found so far.
- RJS before 2015; DJS 2012, 2013, 2016 and 2023; BJS 2011–2015, 2018 and 2022; MP, RJS and DJS mains.
- `pipeline/data/downloads.tsv` lists about 40 scanned files from PW state pages that are not OCR'd yet, mostly MP mains 2013–2019, UK mains and Jharkhand mains.
- States not covered yet: Gujarat, Karnataka, Kerala, Tamil Nadu, Telangana, Andhra Pradesh, Assam and others.
- West Bengal, UJS 2014, RJS 2021, DJS 2017 and HPJS 2023 have no answer key yet.
- Practice progress is stored per browser (localStorage). Syncing across devices is planned for a later version.
