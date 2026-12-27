# Registan image collection: agentic workflow plan

Status: steps 1 and 2 are done and step 3 is partly done (see section 6). Tool and source facts were checked on 2026-12-26.

## 1. What the first version does

**Deep search only.** It finds as many public Registan images as possible and saves one record per image: image URL, page URL, source and description. It does not download full images or build any 3D.

Why search first: records are small, quick to review and easy to redo. We learn which sources are worth downloading before spending storage and bandwidth.

## 2. Workflow

```text
 [1 Plan queries] --> [2 Search sources] --> [3 Read source page] --> [4 Clean and merge]
      agent             plain code              plain code               plain code
        ^                                                                    |
        |                                                                    v
 [6 Find gaps] <------------------ [saved records] <------------------ [5 Judge]
      agent                                                              agent
                                          |
                                          v
                                  [You review a sample]
```

| Step | What happens | Who does it |
|---|---|---|
| 1. Plan queries | Combines place, time and view into queries in English, Russian, Uzbek and others | Agent |
| 2. Search sources | Runs each query on each source and keeps the raw reply | Code |
| 3. Read source page | Opens the page behind an image for its description, author, date and licence | Code |
| 4. Clean and merge | Normalises URLs and merges repeats; one image keeps every page it was found on | Code |
| 5. Judge | Decides: is it Registan, which building, which era, day or night, season | Agent |
| 6. Find gaps | Compares results with the coverage table and asks for new queries | Agent |

**Rule: agents decide, code collects.** An agent never writes a URL, author or licence itself. Those are copied from the source, so they cannot be invented. Agent guesses are stored separately, with a confidence value.

**When it stops:** a round adds fewer than 5% new images, or it reaches 5 rounds or the query budget. These are starting values to tune.

### Query grid

- **Place:** whole square, Sher-Dor, Ulugh Beg, Tilya-Kori
- **Time:** before 1900, 1900-1945, 1946-1990, 1991 to today
- **Conditions:** day, night, sunset, snow, spring, summer, autumn
- **View:** front, side, courtyard, interior, detail, aerial, from the viewing platform
- **Spellings:** Registan / Registon / Регистан; Sher-Dor / Sherdar / Шердор; Tilya-Kori / Tilakori / Тилля-Кари

Do not run every combination. Start with about 60 queries and let step 6 fill the gaps.

## 3. Sources

| Order | Source | How | What I found |
|---|---|---|---|
| 1 | Google Images | Self-hosted SearXNG | Its Google engine returns page URL, image URL, title and resolution. Unofficial, so it can break or be blocked. |
| 2 | Wikimedia Commons | Official API | 1,683 images found on 2026-12-26, including subcategories. Author, date, licence, SHA-1 and many year categories (1890s to 2024). |
| 3 | Openverse (mostly Flickr here) | Official API | 140 images so far, with creator and licence. Without an account it allows 10 requests of 20 results a day. |
| 4 | Bing and DuckDuckGo images | `ddgs` | Backup when Google blocks us. Also unofficial. |
| Later | Library of Congress and other archives | To be checked | Good for old photos, but its site blocked my automated test. |
| Later | Volunteers' links | Same record format | Not started. |

Counts overlap between sources and include some irrelevant images.

### Google Images: the main risk

- Google's official search API is closed to new customers and ends on 2027-01-01.
- Google's `robots.txt` disallows `/search` and `/imgres` for automated visitors. SearXNG and paid result services both get around the lack of an official route. **Using either is your decision.**
- So Google is one replaceable source. If it stops, the other sources keep working.
- **Test on 2026-12-26: blocked.** SearXNG 2026.12.26 ran locally, and Google refused the first of 10 planned queries (HTTP 403). The test stopped there with 0 images. This is one attempt from one connection, but other SearXNG users report the same error ([issue 6835](https://github.com/searxng/searxng/issues/6835), open since October). Do not build on this route for now.
- We keep request rates low and stop when blocked. We do not solve CAPTCHAs or rotate proxies.

## 4. Open-source tools

| Need | Choice | Licence | Why |
|---|---|---|---|
| Google image search | [SearXNG](https://github.com/searxng/searxng) | AGPL-3.0 | Very active; already returns the fields we need; runs as a separate service |
| Backup search | [ddgs](https://github.com/deedy5/ddgs) | MIT | Small Python library, Bing and DuckDuckGo images |
| Read source pages | [Crawlee for Python](https://github.com/apify/crawlee-python) | Apache-2.0 | Queues, retries, and a browser only when needed |
| Extract page text | [Trafilatura](https://github.com/adbar/trafilatura) | Apache-2.0 | Main text, author and date without an AI call |
| Judging | [Ollama](https://github.com/ollama/ollama) with Gemma 4 31B | MIT (Ollama) | Runs on this computer; answers are checked against a fixed form |
| Other agents, later | [Pydantic AI](https://github.com/pydantic/pydantic-ai) | MIT | Typed answers checked against our record format; not tied to one AI provider |
| Record format | Pydantic and SQLite | MIT / public domain | Validation, resume after a crash, no server |
| Near-duplicates (download step) | [imagehash](https://github.com/JohannesBuchner/imagehash) | BSD-2-Clause | Finds resized or recompressed copies |

**Considered and not chosen**

- **icrawler**: built for this job, but has an open report that its Google crawler returns no results (issue 135) and an open request for page title and URL (issue 112).
- **google-images-download**: no update since 2023.
- **Scrapy**: excellent, but more setup than a small set of APIs needs. Revisit for large crawls.
- **Crawl4AI, Firecrawl, browser-use**: strong for AI page reading, but heavier and slower than needed here.
- **LangGraph**: good for complex agent graphs. Our loop has three simple agent steps.
- **gallery-dl**: useful later for downloading from social sites.

## 5. Saved structure

```text
data/
  search/
    sources.json              every source: name, method, terms link, on or off
    collection.db             working database (not in git)
    previews/                 small previews for judging (not in git)
    check/                    the 100 test images, your answers and the score
    candidates.jsonl          the main list: one image per line
    runs/
      2026-12-26T1200Z/
        run.json              settings, counts, errors
        queries.jsonl         every query, with source and result count
        raw/<source>/*.json   untouched replies (not in git)
  raw/                        downloaded photos (not in git)
    sher-dor/<id>.jpg
    sher-dor/sources.jsonl    one line per photo
    registan/                 the other photos, same layout
```

Large files and disks: [storage.md](storage.md).

`candidates.jsonl` is exported from the database, so there is one source of truth.

### One image record

The values below are from a real Wikimedia Commons file, except `judgement`, which is an example.

```json
{
  "id": "img_<first 16 characters of the SHA-256 of the normalised image URL>",
  "image_url": "https://upload.wikimedia.org/wikipedia/commons/f/ff/Registan%2C_Inside_part_Sherdor_madrasa.jpg",
  "width": 3000,
  "height": 4000,
  "source_sha1": "847c0c634d47be34ba68b406a11cda80c710992f",
  "found_at": [
    {
      "source": "wikimedia_commons",
      "page_url": "https://commons.wikimedia.org/wiki/File:Registan,_Inside_part_Sherdor_madrasa.jpg",
      "query": "category:Sherdar Madrasa",
      "found_on": "2026-12-26T12:00:00Z"
    }
  ],
  "title": "Registan, Inside part Sherdor madrasa",
  "description": "Registon majmuasi (Ulugʻbek, Sherdor, Tilla Kori): Samarqand viloyati, Samarqand, Registon maydoni, Tilla Kori madrasasi",
  "author": "Azamat Samatov",
  "date_taken": "2023-02-03",
  "licence": {
    "name": "CC BY-SA 4.0",
    "url": "https://creativecommons.org/licenses/by-sa/4.0",
    "status": "known"
  },
  "judgement": {
    "reason": "The Sher-Dor iwan with its tigers is visible.",
    "shows_registan": "yes",
    "confidence": 0.8,
    "kind": "photo",
    "building": "sher-dor",
    "view": "outside",
    "light": "day",
    "season": "unknown",
    "model": "gemma4:31b",
    "version": "<short code of the instructions used>"
  },
  "status": "candidate"
}
```

This real record shows why judging matters: the title says Sher-Dor, but the description names Tilla-Kori.

- **Missing values stay `null`.** Nothing is guessed into a source field.
- **`licence.status`** is `known`, `unknown` or `restricted`. Google results start as `unknown`.
- **`status`** moves from `candidate` to `approved` or `rejected`, then `downloaded`.
- **`date_taken`** is not the upload date. For old photos, upload dates are misleading.

### Duplicates

1. Now: same normalised image URL, or same SHA-1 from the source. Openverse gives no SHA-1, so a Flickr photo that was also copied to Commons is not matched yet.
2. At download: same file contents (SHA-256), then near-identical pictures (imagehash).

Near-duplicates are linked, not deleted: two similar photos from slightly different spots are valuable for 3D.

## 6. Build order

| Step | Result | Done when |
|---|---|---|
| 1. Google test | SearXNG running, 10 queries | We know the usable result count and whether Google blocks us |
| 2. Records and Commons | Record format, database, first reliable source | A second run adds no repeats |
| 3. More sources | Google, Openverse and backup connected | One failing source does not stop the run |
| 4. Page details | Description, author, date, licence | Unknown licences are marked, never blank |
| 5. Agents | Query planning, judging, gap finding | On 100 images you check by hand, at least 90% of "is it Registan" answers are right |
| 6. Full deep search | `candidates.jsonl` and a coverage table | It reaches a stopping rule |

**Progress on 2026-12-26**

- Step 1: Google blocked us.
- Step 2: done. Run it with `uv run registan-search`; a repeat run skips finished queries and adds no repeated records.
- Step 3: Commons and Openverse work. The list has 1,823 images: 1,791 candidates and 32 rejected (banknotes and stamps). Openverse and five Commons text searches are unfinished and continue on the next run.
- Known gaps: only 60 candidates date from 1900-1990, by the first year in the date text. The Turkestan Album (154 records) looks like about 77 pictures uploaded twice. Off-topic images are not filtered out yet.
- Step 5, judging: built and being tested. `uv run registan-judge run` asks Gemma 4 (31B), a model running on this computer through Ollama, so it costs nothing and no image goes to an AI service. It takes about 30 seconds per image. It only records an opinion; it does not reject anything.
- The test uses 100 images: 60 picked at random and 40 from groups that often hold other things. The extra 40 matter because most images do show the Registan, so a judge that always said "yes" would also score well. The score therefore also counts off-topic images caught and good images wrongly refused. `uv run registan-judge score` compares the model with your answers.
- Not built yet: the query-planning and gap-finding agents.

Step 1 comes first because Google is your first source and also the least certain part.

## 7. Decisions for you

1. **Google access:** self-hosted SearXNG (free, may be blocked), a paid result service, or skip Google.
2. **Unknown licences:** my suggestion is to save the record but not download the image until the licence is checked.
3. **Place:** my suggestion is all of Registan Square, tagged by building.
4. **AI provider:** judging uses the free local model for now. Decide after the 100-image test whether it is good enough, or whether to pay for a faster one.

## Sources

- [Google Custom Search JSON API notice](https://developers.google.com/custom-search/v1/overview?hl=en)
- [Google robots.txt](https://www.google.com/robots.txt)
- [SearXNG Google Images engine](https://github.com/searxng/searxng/blob/master/searx/engines/google_images.py)
- [icrawler issue 135](https://github.com/hellock/icrawler/issues/135) and [issue 112](https://github.com/hellock/icrawler/issues/112)
- [Commons category: Registan](https://commons.wikimedia.org/wiki/Category:Registan)
- [Openverse API](https://api.openverse.org/v1/)
- [MegaScenes](https://arxiv.org/abs/2406.11819): over 100,000 3D reconstructions from Wikimedia Commons photos, evidence that this kind of source works for 3D
