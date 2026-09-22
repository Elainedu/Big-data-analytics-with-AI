# bda-news-data-preprocessing

**News data preprocessing pipeline for Chinese BI analytics.**

A set of Jupyter notebooks that build a reproducible, end-to-end preprocessing
pipeline for Traditional Chinese news articles. The pipeline scrapes news
listings from a Chinese-language news source (CNA / agentm.tw category pages),
tokenises the text with **CKIP Transformers**, performs part-of-speech (POS)
based keyword extraction, runs Named Entity Recognition (NER), and finally
exports several CSV artefacts that downstream Django and dashboard projects
consume directly.

This repository is the *data* layer of a larger "movie & entertainment news"
BI stack originally built for the Business Intelligence & Big Data Analytics
course at NKUST. The presentation layer lives in
[Big-data-analytics-with-AI](https://github.com/Elainedu/Big-data-analytics-with-AI)
and [bda-final-integrated-news-platform](https://github.com/Elainedu/bda-final-integrated-news-platform).

---

## Pipeline overview

```
                       Chinese news pages (CNA / agentm.tw)
                                     |
                                     v
  +---------------------------------------------------------------+
  |  Step 1  Crawl 4 movie-related categories (Notebook 01)       |
  |          requests + BeautifulSoup + fake-useragent            |
  |          -> cna_category_news.csv                             |
  +---------------------------------------------------------------+
                                     |
                                     v
  +---------------------------------------------------------------+
  |  Step 2  CKIP tokenise + POS tag + NER (Notebook 02 / 20)     |
  |          ckip-transformers (BERT-base zh)                     |
  |          -> cna_news_preprocessed.csv                         |
  +---------------------------------------------------------------+
                                     |
                                     v
  +---------------------------------------------------------------+
  |  Step 3  Top-200 keyword counting per category (Notebook 03)  |
  |          filter POS in {Na, Nb, Nc}, len >= 2 chars           |
  |          -> cna_news_topkey_with_category_via_token_pos.csv   |
  +---------------------------------------------------------------+
                                     |
                                     v
  +---------------------------------------------------------------+
  |  Step 4  NER-driven keyword tables (Notebook 04)              |
  |          PERSON / WORK_OF_ART / ORG / GPE ...                 |
  |          -> news_top_person_by_category_via_ner.csv           |
  |          -> news_topkey_by_ner_and_category.csv               |
  |          -> news_hotWORK_OF_ART_by_category_via_ner.csv       |
  +---------------------------------------------------------------+
                                     |
                                     v
  +---------------------------------------------------------------+
  |  Step 5  "Who / what is hot yesterday?" (Notebook 05)         |
  |          date-window aggregation over NER entities            |
  |          -> popular-PERSON-yesterday.csv                      |
  |          -> popular-WORK_OF_ART-of-yesterday.csv              |
  +---------------------------------------------------------------+
                                     |
                                     v
                         Downstream Django / dashboard apps
```

Everything is glue code around **pandas + ckip-transformers + requests**;
each notebook can be re-run on its own once the upstream CSV exists.

---

## Notebook chain

The notebook filenames encode the intended order (`NN-NN-...`). Run them
top-to-bottom.

| # | Notebook | Role | Input | Output |
|---|----------|------|-------|--------|
| 1 | `01-10-Step1-Crawl news for all 11 categories copy.ipynb` | Scrape movie / TV news from `news.agentm.tw` (CNA-style feed). Originally designed for 11 CNA categories, currently narrowed to 4 movie-related channels: `電影情報 / 影集新聞 / 電影影評 / 電影專題`. Uses `requests + BeautifulSoup + fake_useragent` with `max_articles=150, max_pages=2`. | HTTP pages | `cna_category_news.csv` (item_id, date, category, title, content, link, photo_link, `|` separated) |
| 2 | `02-20-Step2-Tokenize news and save(新聞前處理並存檔)-ckip-transformers.ipynb` | Runs CKIP Transformers on every article: word segmentation, POS tagging, and NER. Also computes a naive sentiment column and a per-article `top_key_freq` list. | `cna_category_news.csv` | `cna_news_preprocessed.csv` (adds `tokens`, `tokens_v2`, `token_pos`, `entities`, `sentiment`, `summary`, `top_key_freq`) |
| 3 | `03-30-Step3-Count top 200 keyword for each category.ipynb` | Aggregates `token_pos` across each category, keeps tokens with POS in `{Na, Nb, Nc}` and length ≥ 2 characters, and stores the 200 most frequent keywords per category (plus a `全部` "all" bucket). | `cna_news_preprocessed.csv` | `cna_news_topkey_with_category_via_token_pos.csv` |
| 4 | `04-04-.ipynb` | NER-based keyword extraction. Groups CKIP `entities` per category, produces top-person rankings, top-WORK_OF_ART rankings, and generic top-NER tables. (Filename intentionally short — this is Step 4 in the pipeline.) | `cna_news_preprocessed.csv` | `news_top_person_by_category_via_ner.csv`, `news_topkey_by_ner_and_category.csv`, `news_hotWORK_OF_ART_by_category_via_ner.csv` |
| 5 | `05-10-Who is  the most popular yesterday.ipynb` | Time-window analytics on top of the NER data. Filters entities that appeared on the previous day and ranks the most-mentioned people and works of art. | NER outputs from Step 4 | `popular-PERSON-yesterday.csv`, `popular-WORK_OF_ART-of-yesterday.csv` |

A second copy of the tokenisation notebook lives at
`notebooks/20-Step2-Tokenize news and save(新聞前處理並存檔)-ckip-transformers.ipynb`
— it is the earlier standalone version that predates the `NN-NN-` numbering
convention and is kept for reference.

---

## Output data

All CSVs land in `notebooks/`. Downstream repos copy them into their own
`dataset/` folders.

| CSV | What it is | Consumed by |
|-----|-----------|-------------|
| `cna_category_news.csv` | Raw scrape: one row per article with `item_id`, `date`, `category`, `title`, `content`, `link`, `photo_link`. Pipe (`|`) delimited so Chinese commas inside content do not break parsing. | Step 2 |
| `cna_news_preprocessed.csv` | Step 2 output. Adds CKIP columns (`tokens`, `tokens_v2`, `token_pos`, `entities`) plus per-article sentiment / summary / top-keyword hints. | Step 3, Step 4, and `app_top_research/` in downstream Django app |
| `cna_news_preprocessed1.csv` | Alternate / intermediate snapshot of Step 2 (kept during iterative development). | dev only |
| `cna_news_preprocessed_clean.csv` | Cleaned variant of the Step 2 output with malformed rows dropped (Step 2 occasionally produced rows whose column count did not match the header — this file is the recoverable subset). | dev only |
| `cna_news_topkey_with_category_via_token_pos.csv` | Two-column table (`category`, `top_keys`) where `top_keys` is a list of `(word, freq)` tuples. Produced by Step 3, POS-filtered to noun-like categories only. | `app_top_keyword/` |
| `popular-PERSON-yesterday.csv` | Ranked list of people (NER type `PERSON`) mentioned in yesterday's news. | `app_top_yesterday/` |
| `popular-WORK_OF_ART-of-yesterday.csv` | Ranked list of works of art (movies, TV series, books — NER type `WORK_OF_ART`) mentioned in yesterday's news. | `app_top_yesterday/` |

The Step 4 NER tables (`news_top_person_by_category_via_ner.csv`,
`news_topkey_by_ner_and_category.csv`,
`news_hotWORK_OF_ART_by_category_via_ner.csv`) are generated locally into the
notebook working directory and copied into the downstream Django project's
`app_top_person/`, `app_top_ner/`, and `app_top_research/` folders
respectively.

---

## Tech stack

- **Python 3.6+** (developed on 3.10 via miniconda `ai24` env)
- **Jupyter Notebook** as the pipeline runner
- **Web scraping** — `requests`, `beautifulsoup4` (`lxml` parser),
  `fake-useragent`, optional `selenium`
- **Chinese NLP** — [`ckip-transformers`](https://github.com/ckiplab/ckip-transformers)
  (BERT-base Chinese) for tokenisation, POS tagging, and NER
- **Data wrangling** — `pandas`, `collections.Counter`

No `requirements.txt` is committed in this repository; a suggested install is:

```bash
pip install jupyter pandas requests beautifulsoup4 lxml fake-useragent selenium
pip install ckip-transformers torch
```

CKIP Transformers pulls PyTorch and Hugging Face weights on first use.

---

## Running the pipeline

```bash
# 1. Clone
git clone https://github.com/Elainedu/bda-news-data-preprocessing.git
cd bda-news-data-preprocessing/notebooks

# 2. (Recommended) create a virtual env
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

# 3. Install deps (see Tech stack above)
pip install jupyter pandas requests beautifulsoup4 lxml fake-useragent ckip-transformers torch

# 4. Launch Jupyter
jupyter notebook
```

Then execute the notebooks in order:

1. `01-10-Step1-Crawl news for all 11 categories copy.ipynb`
2. `02-20-Step2-Tokenize news and save(新聞前處理並存檔)-ckip-transformers.ipynb`
3. `03-30-Step3-Count top 200 keyword for each category.ipynb`
4. `04-04-.ipynb`
5. `05-10-Who is  the most popular yesterday.ipynb`

Each notebook reads the previous step's CSV from the same `notebooks/` folder,
so you only need to preserve that working directory between runs.

Tips:

- **Step 2 is slow** on CPU. First run downloads CKIP BERT weights (~400 MB)
  and tokenises the whole corpus; expect several minutes for ~100 articles.
  A CUDA GPU speeds it up substantially.
- **Step 1 is scraper-sensitive.** If the source site changes its markup,
  update the CSS selectors in the `page.find(...)` calls.
- **Delimiter is `|`, not `,`.** The article body often contains commas and
  Chinese punctuation, so all CSV I/O in Step 2 uses `sep='|'`.

---

## Downstream consumers

The CSVs produced here are the input contract for two sibling repositories:

- **[Big-data-analytics-with-AI](https://github.com/Elainedu/Big-data-analytics-with-AI)** —
  Django web app that serves visualisations for keyword rankings, NER
  entities, "who is popular yesterday", and full-text search over
  `cna_news_preprocessed.csv`.
- **[bda-final-integrated-news-platform](https://github.com/Elainedu/bda-final-integrated-news-platform)** —
  Extended platform that composes the above analytics with additional
  category / sentiment views.

To refresh those apps, re-run this pipeline and copy the resulting CSVs into
each app's `<app_name>/dataset/` directory.

---

## Repository layout

```
bda-news-data-preprocessing/
├── README.md                           # this file
├── .gitignore
└── notebooks/
    ├── 01-10-Step1-Crawl news for all 11 categories copy.ipynb
    ├── 02-20-Step2-Tokenize news and save(新聞前處理並存檔)-ckip-transformers.ipynb
    ├── 03-30-Step3-Count top 200 keyword for each category.ipynb
    ├── 04-04-.ipynb
    ├── 05-10-Who is  the most popular yesterday.ipynb
    ├── 20-Step2-Tokenize news and save(...)-ckip-transformers.ipynb   # legacy copy
    ├── cna_category_news.csv
    ├── cna_news_preprocessed.csv
    ├── cna_news_preprocessed1.csv
    ├── cna_news_preprocessed_clean.csv
    ├── cna_news_topkey_with_category_via_token_pos.csv
    ├── popular-PERSON-yesterday.csv
    └── popular-WORK_OF_ART-of-yesterday.csv
```

---

## License

MIT. Academic / research use only — scraped article content is subject to the
original publisher's copyright.
