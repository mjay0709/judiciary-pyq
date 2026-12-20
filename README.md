# Judiciary PYQ bank

Previous-year questions from Indian state judicial service (Civil Judge) exams, sorted by law subject. Every question carries its exam reference, such as `RJS 2016 · Q12`.

**Open the practice app:** https://mjay0709.github.io/judiciary-pyq/

## What's in it

- **15,199 questions** from 169 papers across 17 states, 2003–2025: 11,518 prelims MCQs and 3,681 mains (descriptive) questions.
- **23 law subjects.** GK, English/Hindi language and other states' local-law questions are left out. UP local laws are kept.
- **Answer key kept apart from the questions** (`docs/answers.json`; at the back of each PDF). Each answer is labelled:
  - **official key**: the commission's or High Court's published key.
  - **compiled key**: the key printed with a published copy of the paper, not yet checked against the official key.
  - no key yet: mains questions, and some prelims papers (West Bengal, for example).
- **Printable PDFs**, one per subject, linked from the app's sidebar (`docs/pdf/`).
- Questions marked **scanned copy** were read from scanned papers and may have small text errors.

| Exam | Prelims | Mains |
|---|---|---|
| UP PCS-J (Uttar Pradesh) | 2013, 2015, 2016, 2018, 2022 | 2012, 2013, 2015, 2016, 2018, 2022 |
| RJS (Rajasthan) | 2011, 2013, 2015–2018, 2021, 2024, 2025 | 2013, 2015–2018, 2021, 2024, 2025 |
| BJS (Bihar) | 2009, 2013, 2016, 2018, 2020, 2023 | 2018, 2021, 2023 |
| DJS (Delhi) | 2010, 2011, 2014, 2015, 2017–2019, 2022, 2023 | 2011, 2015, 2017–2019, 2022, 2023 |
| MPCJ (Madhya Pradesh) | 2011–2019, 2022 | 2013–2015, 2017–2019, 2021 |
| HCS-JB (Haryana) | 2010, 2011, 2013, 2014, 2017, 2018, 2021, 2024 | 2013, 2015, 2019, 2022, 2024 |
| PCS-JB (Punjab) | 2013, 2015, 2017, 2019, 2023 | 2023 |
| UJS (Uttarakhand) | 2014, 2018, 2019, 2022 | 2014, 2015, 2019 |
| CGCJ (Chhattisgarh) | 2003, 2004, 2008, 2014–2017, 2019, 2020 | 2016, 2019, 2020, 2023, 2024 |
| JJS (Jharkhand) | 2008, 2014–2016, 2018, 2023 | 2014, 2015, 2019 |
| HPJS (Himachal Pradesh) | 2014–2019, 2023 | 2019, 2023 |
| MHCJ (Maharashtra) | 2012, 2014–2017, 2019–2023 | 2022 |
| OJS (Odisha) | 2017–2019, 2021, 2023 | 2018, 2019, 2022, 2023 |
| WBJS (West Bengal) | 2018–2022 | – |
| GJCJ (Gujarat) | 2022, 2025 | – |
| AJS (Assam) | 2017, 2018, 2020, 2023, 2025 | 2020, 2021, 2023, 2025 |
| GOACJ (Goa) | – | 2017, 2019, 2020, 2023 |

## Repository layout

- `docs/`: the website GitHub Pages serves. It is generated, so don't edit it by hand.
- `pipeline/`: everything that builds it. See [`CLAUDE.md`](CLAUDE.md) for how to add papers.
