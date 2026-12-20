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
4. If an official key exists, save its text as `data/keys/<hash>.txt` (`pdftotext -layout`) and add a row to `data/official_keys.tsv`. The format is `uppsc`, `rhc` (Rajasthan HC: Q + answers per series), `rhcseries` (one table per series), `rhcmap` (question numbers in A/B/C/D + answer), `rhctable` (cell OCR of ruled tables, from `scripts/ocr_keytable.py`) or `bpsc`, or add a new parser in `official_keys.py`. Use series `auto` to match the copy against the compiled answers. A key whose label contains "final" overrides compiled answers that disagree; other (model/provisional) keys only fill gaps and confirm.
   - Scanned keys: `scripts/ocr_keytable.py <hash>` OCRs ruled tables cell by cell (deskews first). Faint or broken ruling can still defeat it; then only part of the key is read. Never type a key in by hand.
   - The Rajasthan HC publishes every Civil Judge Cadre paper (prelims and mains Law Papers I and II) at `https://hcraj.nic.in/hcraj/papercjcadre.php` and final keys on the recruitment pages (`recruitment.php`).
5. Run `./build.sh` and confirm the totals moved as expected. Spot-check a few new questions in `docs/questions.json` against the PDF. Commit `pipeline/` and `docs/` together.

## Known gaps (next sessions)

- UP PCS-J prelims **law** paper 2012: only the GK paper has been found so far.
- RJS: no RJS exam papers before 2011 found; RJS 2016, 2017 final keys are scans whose tables `ocr_keytable.py` could not read (2016 deskew fails, 2017 is a series map); RJS 2025 key only partly read (15 answers).
- DJS 2012, 2013 prelims (the Delhi HC archive only goes back to 2014; no DJS 2016 exam seems to have been held); DJS 2008 prelims (PW scan 3f0c4dc1db8ba90e, OCR too poor to parse); DJS 2014 mains (LegalBites copy is paywalled). Delhi HC model keys are applied for DJS 2014, 2018, 2019, 2022, 2023 (archive: `https://delhihighcourt.nic.in/web/job-openings-archive?page=N`).
- BJS prelims 2011, 2015 (if held). Note: the toprankers "Bihar prelims 2013" copy is the 30th BJS paper of 28.11.2018 (Series A; it cites Shayara Bano). It is now labelled BJS 2018 and keeps its old ids (`id year` column in `prelims_files.tsv`); the BPSC final key is applied. The real BJS 2013 law paper comes from LegalBites (`--after "Paper 2: Law"`).
- Year check: `MHCJ 2013` (PW scan) was the 2019 paper and is now skipped as a duplicate of MHCJ 2019. When adding papers, look for anachronisms (cases, amendments, events later than the label).
- Mains from OCR'd scans not yet added: MP 2013 Paper IV (judgment writing), UK Law Paper II 2014/2019/2022, Law Paper III 2015/2019/2022 and Law Paper I 2022 (question numbers lost in OCR: `parse_html_mains.py --ocr` finds only Q1), CG 2014 (two judgment-writing questions, no numbering). Their OCR text is in `text/ocr/m_<hash>.txt`. MP 2013 Papers I–II are only partly parsed (column-split numbering).
- Mains OCR texts for PW scans are in `text/ocr/m_<hash>.txt` (labels: `/home/claude/qb/HANDOFF.md` lists each file's PW label; check the year printed on the paper).
- States not covered yet: Karnataka, Kerala, Tamil Nadu, Telangana, Andhra Pradesh, Meghalaya, Tripura, Manipur, Sikkim, Mizoram, J&K. Their official sites reset connections from this workspace (karnatakajudiciary.kar.nic.in and judiciary.karnataka.gov.in, tshc.gov.in, hckrecruitment Kerala, tnpsc.gov.in), and mphc.gov.in (which hosts other states' papers under `/PDF/web_pdf/RE/`) fails TLS through the proxy. Karnataka papers are at `karnatakajudiciary.kar.nic.in/recruitmentQuestionPapers/CJR_1_<year>/CJR_1_<year>_PRELIMINARY_EXAM.pdf` (and `_LAW_PAPER_I/II/III.pdf`). Download them from a machine in India. Gujarat: PW's 2019 and 2023 PDFs are poor phone scans (not added); 2022 and 2025 came from LegalBites.
- Delhi HC publishes all DJS papers at `https://delhihighcourt.nic.in/web/delhi-judicial-service` (prelims 2011–2023, mains 2011–2023). DJS 2014 mains and 2015 Criminal Law were not added (headings lost in OCR).
- West Bengal, UJS 2014, DJS 2017, HPJS 2023, OJS 2018 (LegalBites copy) and AJS 2023/2025 partly have no answer key yet.
- Practice progress is stored per browser (localStorage). Syncing across devices is planned for a later version.
