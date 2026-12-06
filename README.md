# Gulf Project Radar

Gulf Project Radar tracks industrial construction in **Saudi Arabia** and **Oman** for people who sell steel structures: plants, factory buildings, and warehouses. It collects public signals, asks the xAI Grok API for a structured project record, merges duplicates, writes a weekly Markdown digest, and publishes a one-page dashboard.

This is a portfolio project for the xAI Grok for Builders program. With no API key it runs entirely on a bundled snapshot of public reports.

![Gulf Project Radar dashboard](docs/dashboard.png)

## What it does

1. **Collect.** RSS feeds listed in [`config/sources.yaml`](config/sources.yaml), plus X posts through Grok's `x_search` tool. Collectors are registered in code, so another source is a new class plus a YAML entry.
2. **Extract.** Each item is sent to the Grok API on the OpenAI-compatible endpoint `https://api.x.ai/v1`. The call uses Chat Completions with a strict JSON schema: project name, country, city, industrial zone, owner, EPC or main contractor, package and awardee, stage, steel tonnage, investment, sector, summary, source URL, and date.
3. **Merge.** Records that describe the same project are deduplicated. A later source can move the stage or fill a blank field. Steel tonnage is kept only when the source text states a steel weight. Area, production capacity, and cost are never turned into tonnes. A null tonnage is shown as **Undisclosed**.
4. **Digest.** A weekly Markdown file lists projects that are new or changed since the previous snapshot.
5. **Dashboard.** `docs/index.html` is a static page (no backend) with filters for country, stage, and sector, and sorting by date, name, tonnage, or US-dollar investment. Every row links to its source. GitHub Pages can serve the `docs/` folder as-is.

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
Compared with the bundled sample baseline (an earlier slice of this snapshot): 4 new, 1 changed, 0 no longer in the store, 16 tracked.

## New projects

| Project | Country | Stage | Sector | Investment | Steel | Source date |
| --- | --- | --- | --- | --- | --- | --- |
| Ceer Electric Vehicle Manufacturing Complex | Saudi Arabia | under construction | Automotive | SAR 5 billion (USD 1.3 billion) construction contract | Undisclosed | 2024-03-07 |
| Bahri Bonded Zone | Saudi Arabia | awarded | Logistics | — | Undisclosed | 2024-02-27 |
| Sipchem EVA plant expansion | — | awarded | Petrochemicals | $187 million (SAR 701.25 million) | Undisclosed | 2024-07-02 |
| Chemanol methanol plant expansion | Saudi Arabia | awarded | Petrochemicals | — | Undisclosed | 2024-09-19 |

## Changed projects

### NEOM Green Hydrogen plant

Source: https://nghc.com/news/worlds-largest-green-hydrogen-plant-achieves-90-overall-construction-completion-across-all-sites/

- progress note: — → 90 percent overall construction completion as of 26 March 2026; renewable generation assets about 95 percent complete; first green ammonia planned for 2027.
```

Steel is Undisclosed on every row of this snapshot. None of the cited reports stated a structural steel weight.

## Sample data

The demo set is a **snapshot of public reports**, not a live survey and not a claim about today's site status. Stage and figures are what the cited page said. Where a page did not state a field, the record leaves it empty.

Sixteen projects are built from eighteen source items (Amiral and the NEOM hydrogen plant each have two pages, which the deduper merges).

| Project | Source date | Primary page |
| --- | --- | --- |
| Amiral petrochemical complex | 2023-06-24 | [Aramco](https://www.aramco.com/en/news-media/news/2023/aramco-and-totalenergies-award-contracts-for-$11-billion-amiral-project) |
| Jafurah phase two | 2024-06-30 | [Aramco](https://www.aramco.com/en/news-media/news/2024/aramcos-strategic-gas-expansion-progresses-with-25bn-contract-awards) |
| Master Gas System phase three | 2024-06-30 | Same Aramco release as Jafurah phase two |
| Ma'aden third phosphate plant | 2025-01-16 | [Arab News](https://www.arabnews.com/node/2586671/business-economy) |
| Marsa LNG | 2024-04-22 | [TotalEnergies](https://totalenergies.com/newsroom/oman-totalenergies-launches-marsa-lng-project-and-deploys-its-multi-energy) |
| Duqm Refinery, Marafiq Duqm, Ras Markaz storage | 2024-02-07 | [Foreign Ministry of Oman](https://www.fm.gov.om/en/1640/) |
| NEOM Green Hydrogen plant | 2026-03-26 | [NGHC](https://nghc.com/news/worlds-largest-green-hydrogen-plant-achieves-90-overall-construction-completion-across-all-sites/) |
| Lucid AMP-2 | 2023-09-27 | [Arab News](https://www.arabnews.com/node/2381571/business-economy) |
| Ceer EV complex | 2024-03-07 | [PIF](https://www.pif.gov.sa/en/news-and-insights/newswire/2024/ceer-awards-construction-contract-to-build-its-electric-car-complex-in-saudi-arabia/) |
| Bahri Bonded Zone | 2024-02-27 | [SaudiGulf Projects](https://www.saudigulfprojects.com/2024/02/zamil-steel-awarded-significant-contract-from-bahri-logistics-company/) |
| Advanced isopropanol plant | 2024-02-17 | [Argaam / Tadawul](https://www.argaam.com/en/article/articledetail/id/1706591) |
| HYPORT Duqm | 2024-07-31 | [DEME PDF](https://www.deme-group.com/sites/default/files/2024-07/P2024%20HYPORT%20ENERGY%20DUQM%2020240731%20ENG_0.pdf) |
| Sipchem EVA expansion | 2024-07-02 | [Argaam / Tadawul](https://www.argaam.com/en/article/articledetail/id/1738238) |
| Chemanol methanol expansion | 2024-09-19 | [Global Flow Control](https://globalflowcontrol.com/newsroom/chemanol-awards-methanol-plant-expansion-contract-to-mcdermott/) |

### Fields and sources that were not filled

- **Steel tonnage.** Not stated in any of these pages. Bahri states about 37,000 m². Ceer states site area. Several pages state tonnes of product (isopropanol, EVA, hydrogen, phosphate). Those are not steel.
- **Sipchem EVA expansion.** The Argaam report of the Tadawul statement does not give country, city, or industrial zone.
- **Chemanol.** Contract value was not disclosed. The report describes EPC-related services, including earlier engineering and cost estimation.
- **Marsa LNG.** The TotalEnergies release does not state a project investment.
- **Jafurah phase two and Master Gas System phase three.** The Aramco release does not name the individual contractors. The "$100 billion" lifecycle comment is an expectation for Jafurah as a whole and is not stored as the phase-two investment.
- **Duqm Refinery.** The Foreign Ministry page describes capital of more than 3.5 billion Omani riyals. It also says the project raises the Sultanate's refining capacity above 500,000 barrels per day. That is the Sultanate's figure, not a stated nameplate for this refinery, so it is not stored as plant capacity. No EPC contractor is named. The page is an unofficial English version of an Arabic report.
- **Advanced isopropanol plant.** The Tadawul table, as relayed by Argaam, prints `USD 191,255,000 million`. The digits are kept and `investment_usd` is left empty because the unit word does not match the digits.
- **NEOM Green Hydrogen.** `$8.4 billion` is the May 2023 financial close on the company timeline. Other published cost figures were not used. The timeline says notice to proceed was in June 2023 and does not give a day, so that source item is dated 30 June 2023.
- **HYPORT Duqm.** bp's 49% stake was an agreement expected to complete in the third quarter of 2024. The 31 July 2024 release does not confirm that the transaction had closed. No investment is stated.
- **Bahri Bonded Zone.** September 2024 is the delivery date the company stated, not a confirmed completion. No contract value is stated.
- **Lucid AMP-2.** No investment and no contractor are stated in the Arab News report.
- **Stages with no sample row.** `announced`, `land agreement`, and `tender` are in the schema and the dashboard filters. This snapshot has no record in those stages.
- **Zawya RSS.** Zawya project pages are useful, but on 6 December 2026 no stable public RSS document was confirmed, so Zawya is not a default feed. Add a working URL under `collectors` in `config/sources.yaml`. Arab News, Saudi Gazette Business, and Times of Oman returned RSS documents and are enabled.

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
