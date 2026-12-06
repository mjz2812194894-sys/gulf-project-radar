# Gulf Project Radar

**[Live demo](https://mjz2812194894-sys.github.io/gulf-project-radar/)** — open the dashboard in the browser. It is the static site in `docs/`, served by GitHub Pages.

Gulf Project Radar tracks industrial construction in **Saudi Arabia** and **Oman** for people who sell steel structures: manufacturing plants, factory buildings, warehouses, and logistics parks, including foreign manufacturers setting up in industrial cities. It collects public signals, asks the xAI Grok API for a structured project record, merges duplicates, writes a weekly Markdown digest, and publishes a one-page dashboard.

This is a portfolio project for the xAI Grok for Builders program. With no API key it runs entirely on a bundled snapshot of public reports. Of the 19 demo rows, 16 are factories, warehouses, logistics buildings, or process plants in places such as Jubail, KAEC, Jeddah's industrial cities, SPARK, Sudair, Ras Al-Khair, Sohar, Duqm, and Salalah. Three are energy projects.

![Gulf Project Radar dashboard](docs/dashboard.png)

## What it does

1. **Collect.** RSS feeds listed in [`config/sources.yaml`](config/sources.yaml), plus X posts through Grok's `x_search` tool. Collectors are registered in code, so another source is a new class plus a YAML entry.
2. **Extract.** Each item is sent to the Grok API on the OpenAI-compatible endpoint `https://api.x.ai/v1`. The call uses Chat Completions with a strict JSON schema: project name, country, city, industrial zone, owner, EPC or main contractor, package and awardee, stage, steel tonnage, investment, sector, summary, source URL, and date.
3. **Merge.** Records that describe the same project are deduplicated. A later source can move the stage or fill a blank field. Steel tonnage is kept only when the source text states a steel weight. Area, production capacity, and cost are never turned into tonnes. A null tonnage is shown as **Undisclosed**.
4. **Digest.** A weekly Markdown file lists projects that are new or changed since the previous snapshot.
5. **Dashboard.** [`docs/index.html`](docs/index.html) is a static page (no backend) with filters for country, stage, and sector, and sorting by date, name, tonnage, or US-dollar investment. Every row links to its source. The same file is the [live demo](https://mjz2812194894-sys.github.io/gulf-project-radar/).

## Architecture

```mermaid
flowchart LR
  subgraph sources [Sources]
    RSS[RSS feeds]
    X[Grok x_search]
    Sample[Bundled sample]
  end
  RSS --> Raw[Raw items]
  X --> Raw
  Sample --> Raw
  Raw --> Extract[Grok JSON extraction]
  Sample --> Extract
  Extract --> Dedup[Deduplicate and merge]
  Dedup --> Store[(projects.json)]
  Store --> Digest[Weekly Markdown]
  Store --> Site[docs/index.html]
```

In demo mode the sample's reference extractions stand in for the Grok response. Dedup, the digest, and the dashboard are the same code paths as live mode.

## Quick start (demo mode)

Requires Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
radar pipeline --demo
```

That writes:

- `digests/weekly-YYYY-MM-DD.md`
- `docs/index.html`

Open `docs/index.html` in a browser. No API key is required. If `XAI_API_KEY` is unset, `radar pipeline` without a flag does the same thing.

```bash
pytest
```

The first digest compares the sample with `data/sample/previous_snapshot.json`, an earlier slice of the same snapshot, so the file shows both new and changed projects. The command then saves the result under `data/previous/` (gitignored). A second run compares against that file. Delete `data/previous/projects.json` to reproduce the checked-in example.

## Use the Grok API

```bash
cp .env.example .env
```

Set `XAI_API_KEY` in `.env`. Optional: `XAI_MODEL` (default `grok-4.7`) and `XAI_BASE_URL` (default `https://api.x.ai/v1`). `.env` is gitignored.

```bash
radar pipeline --live
```

Live mode does two things with one key:

- **X search.** `radar collect` calls the Responses API with the `x_search` tool and a JSON schema of posts (text, URL, author, date). Queries, lookback, and optional handles are in `config/sources.yaml`. xAI bills X search separately from tokens.
- **Extraction.** `radar extract` calls Chat Completions with `response_format: json_schema`. The instructions tell the model to leave a field null when the item does not state it, and never to infer steel tonnage.

The model URL is not trusted as the record's source. The collector's URL is. If a tonnage comes back without steel-weight language in the text, or a US-dollar figure comes back without a dollar amount in the text, that number is dropped.

| Command | Role |
| --- | --- |
| `radar collect` | RSS, and in live mode X search |
| `radar extract` | Structured records, then dedup |
| `radar digest` | Weekly Markdown |
| `radar build-site` | Static dashboard |
| `radar pipeline` | All four |

## Example digest

From [`digests/weekly-2026-12-06.md`](digests/weekly-2026-12-06.md), against the bundled baseline:

```markdown
Compared with the bundled sample baseline (an earlier slice of this snapshot): 4 new, 1 changed, 0 no longer in the store, 19 tracked.

## New projects

| Project | Country | Stage | Sector | Investment | Steel | Source date |
| --- | --- | --- | --- | --- | --- | --- |
| Arctech Jeddah tracker factory | Saudi Arabia | land agreement | Solar equipment | — | Undisclosed | — |
| TrinaTracker Jeddah factory | Saudi Arabia | land agreement | Solar equipment | — | Undisclosed | 2025-02-19 |
| Sweet Night mattress factory | Oman | land agreement | Manufacturing | $70 million | Undisclosed | 2025-07-02 |
| Drinda Sohar solar-cell plant | Oman | land agreement | Solar cells | — | Undisclosed | 2024-10-31 |

## Changed projects

### SeAH Gulf Special Steel pipe factory

Source: https://dussur.com/seah-gulf-special-steel-industries-held-groundbreaking-ceremony-for-the-kingdoms-first-stainless-seamless-pipe-and-tube-production-plant/

- stage: awarded → under construction
```

Steel is Undisclosed on every row of this snapshot. None of the cited reports stated a structural steel weight. Pipe output, solar-cell gigawatts, and floor area are not converted into tonnes.

## Sample data

The demo set is a **snapshot of public reports**, not a live survey and not a claim about today's site status. Stage and figures are what the cited page said. Where a page did not state a field, the record leaves it empty.

Nineteen projects are built from 22 source items. Amiral, the NEOM hydrogen plant, and the SeAH pipe factory each have two pages, which the deduper merges.

Factories, warehouses, and logistics (16):

| Project | Where | Source date | Primary page |
| --- | --- | --- | --- |
| Ceer EV complex | KAEC | 2024-03-07 | [PIF](https://www.pif.gov.sa/en/news-and-insights/newswire/2024/ceer-awards-construction-contract-to-build-its-electric-car-complex-in-saudi-arabia/) |
| Lucid AMP-2 | KAEC | 2023-09-27 | [Arab News](https://www.arabnews.com/node/2381571/business-economy) |
| Bahri Bonded Zone warehouse | Jeddah Islamic Port | 2024-02-27 | [SaudiGulf Projects](https://www.saudigulfprojects.com/2024/02/zamil-steel-awarded-significant-contract-from-bahri-logistics-company/) |
| Maersk Arabia warehouses | Jeddah Islamic Port | 2023-03-05 | [Argaam / Tadawul](https://www.argaam.com/en/article/articledetail/id/1626167) |
| SeAH stainless pipe factory | SPARK | 2023-02-01 | [Dussur groundbreaking](https://dussur.com/seah-gulf-special-steel-industries-held-groundbreaking-ceremony-for-the-kingdoms-first-stainless-seamless-pipe-and-tube-production-plant/) |
| Arctech tracker factory | Jeddah | undated | [Arctech](https://en.arctechsolar.com/arctech-signs-land-lease-agreement-with-saudi-modon-strengthening-overseas-production/) |
| TrinaTracker factory | Jeddah 3rd Industrial City | 2025-02-19 | [Trinasolar](https://www.trinasolar.com/en-mea/resources/newsroom/wed-20250219-2000/) |
| Al-Omran industrial plot | Sudair City for Industry and Business | 2023-04-12 | [Argaam / Tadawul](https://www.argaam.com/en/article/articledetail/id/1636260) |
| Vale iron-ore hub | Ras Al-Khair | 2025-01-16 | [Vale](https://vale.com/w/vale-and-royal-comission-of-jubail-and-yanbu-sign-land-reservation-agreement-for-multi-million-dollar-mega-hub-at-ras-al-khair) |
| Ma'aden third phosphate plant | Ras Al-Khair and Wa'ad Al-Shamal | 2025-01-16 | [Arab News](https://www.arabnews.com/node/2586671/business-economy) |
| Amiral petrochemical complex | Jubail (SATORP) | 2023-06-24 | [Aramco](https://www.aramco.com/en/news-media/news/2023/aramco-and-totalenergies-award-contracts-for-$11-billion-amiral-project) |
| Advanced isopropanol plant | Jubail Industrial City | 2024-02-17 | [Argaam / Tadawul](https://www.argaam.com/en/article/articledetail/id/1706591) |
| Chemanol methanol expansion | Jubail Industrial City | 2024-09-19 | [Global Flow Control](https://globalflowcontrol.com/newsroom/chemanol-awards-methanol-plant-expansion-contract-to-mcdermott/) |
| Drinda solar-cell plant | Sohar Free Zone | 2024-10-31 | [Muscat Daily](https://www.muscatdaily.com/2024/11/02/chinese-firm-signs-deal-to-set-up-5gw-solar-panel-manufacturing-unit-in-suhar/) |
| Sweet Night mattress factory | SOHAR Freezone | 2025-07-02 | [Oman Observer](https://www.omanobserver.om/article/1172845/business/economy/mattress-manufacturing-plant-in-sohar-freezone) |
| GFCL EV battery-materials plant | Salalah Free Zone | issue month only | [OPAZ magazine, Oct 2025](https://setupoman.com/wp-content/uploads/2025/10/Duqm_Magazine_october2025_Issue41_En.pdf) |

Energy (3):

| Project | Where | Source date | Primary page |
| --- | --- | --- | --- |
| Duqm Refinery | Duqm SEZ | 2024-02-07 | [Foreign Ministry of Oman](https://www.fm.gov.om/en/1640/) |
| Marsa LNG | Port of Sohar | 2024-04-22 | [TotalEnergies](https://totalenergies.com/newsroom/oman-totalenergies-launches-marsa-lng-project-and-deploys-its-multi-energy) |
| NEOM Green Hydrogen plant | Oxagon, NEOM | 2026-03-26 | [NGHC](https://nghc.com/news/worlds-largest-green-hydrogen-plant-achieves-90-overall-construction-completion-across-all-sites/) |

### Fields and sources that were not filled

- **Steel tonnage.** Not stated on any of these pages. Stated floor or plot areas (Bahri about 37,000 m², Ceer, SeAH 177,845 m², Sweet Night 96,000 m², Al-Omran 56,274 m², GFCL about 370,000 m², Arctech's printed `97,00㎡`) are not converted into tonnes. Product figures are not steel either: SeAH's 20,000 tons a year of pipe, Vale's 12 million tons of cold-briquetted iron, Ma'aden's phosphate tonnes, Advanced's isopropanol tonnes, or gigawatts of cells and trackers.
- **Arctech Jeddah.** The company page does not date the lease, does not name the industrial city inside Jeddah, and prints the area as `97,00㎡`. No investment is stated.
- **TrinaTracker.** The headline says the factory opens. The body says a MODON land lease and that operations were set to begin in Q1 2025, so the stage is land agreement, not operating. The USD 125.2 billion figure on the page is a solar-market projection, not this factory.
- **Drinda Sohar.** Muscat Daily is reporting a JTPV social-media post, not the lease itself. The headline says a 5GW unit and the body says two phases of 5GW each. No investment is stated. The headline spells the city Suhar; the quoted lease name is Sohar Free Zone.
- **Al-Omran Sudair.** The Tadawul statement gives the plot and the rent. It does not say what will be manufactured, so product, contractor, and project investment are empty. Rent is not stored as the investment.
- **Vale Ras Al-Khair.** The page says "multi-million-dollar" and gives no number. It is a land reservation, not an EPC award.
- **GFCL Salalah.** The October 2025 OPAZ magazine does not give the signing day, so the source date is empty. It does not say the agreement is a lease or a construction contract, and it does not say work has started, so the stage is announced. Amounts are in Omani riyals.
- **SeAH.** More than 1 billion Saudi riyals is the project investment. The EPC contract is stated separately as more than 260 million Saudi riyals. The 20,000 tons a year are pipe output.
- **Maersk warehouses.** SAR 718.8 million includes VAT. No US-dollar figure and no steel tonnage.
- **Chemanol.** Contract value was not disclosed.
- **Marsa LNG.** The TotalEnergies release does not state a project investment.
- **Duqm Refinery.** Capital exceeding 3.5 billion Omani riyals is stated. The page's "more than 500,000 barrels per day" is the Sultanate's refining capacity, not a stated nameplate for this refinery. No EPC contractor is named. The page is an unofficial English version of an Arabic report.
- **Advanced isopropanol plant.** The Tadawul table, as relayed by Argaam, prints `USD 191,255,000 million`. The digits are kept and `investment_usd` is left empty because the unit word does not match the digits.
- **NEOM Green Hydrogen.** `$8.4 billion` is the May 2023 financial close on the company timeline. Other published cost figures were not used. The timeline says notice to proceed was in June 2023 and does not give a day, so that source item is dated 30 June 2023.
- **Bahri Bonded Zone.** September 2024 is the delivery date the company stated, not a confirmed completion. No contract value is stated.
- **Lucid AMP-2.** No investment and no contractor are stated in the Arab News report.
- **No tender-stage row.** `tender` is in the schema and the stage filter. This snapshot has no record in that stage. `announced` and `land agreement` do have rows.
- **Yanbu and Riyadh's 2nd Industrial City.** No page checked for this snapshot named a factory or warehouse there clearly enough to add. Arctech's own release says Jeddah and does not say Second Industrial City, so that city is not filled in.
- **Zawya RSS.** On 6 December 2026 no stable public RSS document was confirmed, so Zawya is not a default feed. Arab News, Saudi Gazette Business, and Times of Oman are enabled.

Default feeds, checked the same day:

- https://www.arabnews.com/rss.xml
- https://saudigazette.com.sa/rss/business
- https://timesofoman.com/feed

## Tests and GitHub Actions

`pytest` covers schema validation, tonnage and currency guards, dedup (including phase-two versus phase-three), RSS filtering, the X-search response parser, digest sections, and a demo pipeline. The Grok call is mocked. Tests do not hit the network.

- [`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs pytest on push and pull request.
- [`.github/workflows/weekly.yml`](.github/workflows/weekly.yml) is a Monday schedule. If the `XAI_API_KEY` secret is set it runs `--live`. If not, it runs the demo snapshot and uploads the digest and dashboard as artifacts.

## Roadmap

- Arabic-language sources and a bilingual digest
- Tender-board collectors (for example government procurement pages) behind the same collector interface
- A review step before a live merge overwrites a record
- Optional email of the weekly digest
- More Gulf countries, still with tonnage left Undisclosed unless a source states it

## License

MIT. Copyright 2026 Junzhe Ma.
