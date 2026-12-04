# Corporate Ghosts

Search federal corporations by office location and explore selected provincial and territorial records. Retrieve current federal status, directors, filing history and published significant-control person statements by corporation number or an exactly matched published CRA business number, then save dated captures to compare later. Search legal-name forms, corporation numbers, governing laws, locality and status descriptions. Use the four register subsets, reported status and anniversary-date sorting to investigate historical patterns. Inactive status alone does not indicate wrongdoing.

<!-- coolcode:guide -->
Try the two numbers for Air Canada Rouge General Partner Inc. in the current federal record panel. Both lead to the same filings. For a name search, filter by office province and open a result. Save a capture to compare later. In the regional search, try historical BC telegraph companies, Calgary curling clubs, Québec housing co-ops or Dartmouth housing. FINTRAC lists money services businesses by reported jurisdiction of incorporation. Its registration status applies only to money services. For other companies, follow the local registry link. Coverage varies by place.
<!-- /coolcode:guide -->

[Check a current federal record](https://coolcode.ca/corporateghosts/#current-record) by either identifier. The example buttons make the same on-demand queries as the form. To change the example, verify both numbers against the federal index and live register, update `lookupExample` in `web/config.js` and run the browser tests. Set it to null to hide the example if the match becomes unavailable.

The [provincial search](https://coolcode.ca/corporateghosts/provinces.html) calls the documented [OrgBook BC v4 API](https://bcgov.github.io/orgbook-bc-api-docs/api/) on submission, with separate current and historical queries and upstream pagination. Each BC result opens the official organization profile. The Nova Scotia search runs locally against [the province's co-operative register](https://data.novascotia.ca/d/k29k-n2db), retaining name, ID, town, incorporation date, organization type and profit classification. The June 8, 2026 edition has 369 records. Refresh the bundled edition with `python3 scripts/ns_coops.py`. Each Pages build also renders [housing co-operatives by registered community](https://coolcode.ca/corporateghosts/ns-housing-coops.html) from that same edition. Contains information licensed under the [Open Government Licence – Nova Scotia](https://novascotia.ca/opendata/licence.asp).

### Regional coverage

Every province and territory has an official registry link and a separate federal office filter. The office filter uses the Canadian province field in the federal CSV. It does not establish where a business trades. The regional picker offers different sources by place.

- [Alberta non-profits](https://coolcode.ca/corporateghosts/provinces.html?province=ab&q=Calgary+curling) include active, struck, dissolved and other listed statuses. Adapted from the Government of Alberta’s [Alberta Non-Profit Listing](https://open.alberta.ca/opendata/bcc15e72-fe46-4215-8de0-33951662465e) under the [Open Government Licence – Alberta](https://open.alberta.ca/licence). Postal codes omitted.
- [Québec co-operatives](https://coolcode.ca/corporateghosts/provinces.html?province=qc&q=habitation+Joliette) include historical names and registrations. By Jeffrey Dyer. This extract adapts the [Registraire des entreprises du Québec register](https://donneesquebec.ca/recherche/dataset/registre-des-entreprises) and is shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). It selects legal form COP, joins names by NEQ and displays the latest preferred legal name where available. Other names remain searchable. The original French registration status is retained.
- [Money services businesses](https://coolcode.ca/corporateghosts/provinces.html?province=on) are a partial, unofficial copy of the [FINTRAC Money Services Business Registry](https://fintrac-canafe.canada.ca/msb-esm/reg-eng) for non-commercial use. Select entries explicitly naming a Canadian province or territory as jurisdiction of incorporation. A listing naming multiple places appears under each. Business addresses and websites are omitted. A money services registration gives no licence or endorsement. A ceased, revoked or expired registration does not establish corporate dissolution. The initial extract covers ten provinces, the Northwest Territories and Nunavut.

Daily builds check the three new sources independently. Each table shows its own download date. If validation or retrieval fails, the build warns and uses the newest validated copy it can read from the previous deployment or the compressed standby editions under `snapshots/`. The original date and a visible refresh warning remain. See [standby edition notes](snapshots/README.md) for independent refresh instructions and reuse terms. Without a valid fallback publication stops. The [regional manifest](https://coolcode.ca/corporateghosts/data/regional.json) contains source URLs, dates, hashes, credits, counts and retention flags. The Nova Scotia edition remains separate.

For other NS entity types, open [RJSC Connect](https://rjsc.novascotia.ca/). For Alberta, British Columbia, Manitoba, Nova Scotia, Ontario, Québec and Saskatchewan, use [Canada’s Business Registries](https://ised-isde.canada.ca/cbr-rec/en/) directly. Its service restricts automated search and copying. Federal results remain a distinct index.

The published [Federal Corporations dataset](https://open.canada.ca/data/en/dataset/0032ce54-c5dd-4b66-99a0-320a7b5e99f2) supplies four typically daily CSVs in each official language. This build uses the four English CSVs and keeps both legal name forms where published. The search snapshot includes publicly published nine-digit business numbers but omits street addresses and director information. The separate current-record API lookup adds directors’ names, annual-return compliance, filing events and significant-control person statements when available; residential addresses and birth dates are not forwarded. This is federal coverage, so provincial, territorial and financial-sector incorporations may be absent. The CSV does not provide a complete history of legal names. Follow the record's link to Corporations Canada and search its corporation number for the current official profile.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build.py
python3 -m http.server --directory dist 8000
```

Open http://127.0.0.1:8000/. Python 3.11+ is used at build time. A recent browser with worker and gzip decompression support is needed to query the published shards.

Use `--inputs` with a folder of four locally downloaded CSVs (`active-cbca.csv`, `active-non-cbca.csv`, `inactive-or-dissolved-cbca.csv`, `inactive-or-dissolved-non-cbca.csv`) and the three published regional JSON files (regional-alberta.json, regional-quebec.json and regional-money.json from the deployed data directory) to reproduce a source snapshot. Source SHA-256 hashes, downloads, and update dates are in `dist/data/manifest.json`. The GitHub Pages workflow builds and refreshes the dataset daily, on relevant source changes, and on manual runs without committing raw CSV files. Searches across all four groups require more data than a single-subset search. A failed download or invalid schema stops publication, keeping the last successful site available.

Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada/). Source: Innovation, Science and Economic Development Canada.

<!-- schedule-reliability -->
## Schedule reliability

Public GitHub repositories can have scheduled workflows disabled after 60 days of inactivity. A separate weekly [schedule guard](.github/workflows/schedule-guard.yml) calls GitHub's enable-workflow API for an explicit list of refresh workflows and itself. It can restore workflows disabled for inactivity, preserves manually disabled workflows, and runs independently of collection failures.

This is an interim mitigation, not a scheduling guarantee: GitHub does not document active-workflow renewal as a permanent exemption, and scheduled runs can be delayed or dropped. The GitHub-managed CoolCode watchdog on our Linux server is the independent trigger; it reads the generated operations inventory. The guard does not collect data, create dummy commits, or change source/check timestamps; successful collection and published data freshness still need monitoring.
<!-- /schedule-reliability -->

## Current federal record and saved comparisons

The current [ISED Federal Corporation API](https://api.ised-isde.canada.ca/en/docs?api=corporation) is called by federal corporation number. For a CRA BN, the browser first resolves an exact match in the published federal CSV snapshot; it never submits a BN as a corporation number. Its API does not offer a name-search parameter, so the existing daily CSV index remains the name-search source. BC and Nova Scotia searches keep their existing, separate coverage. An absent federal match does not prove a business is fictitious: provincial, territorial and financial-sector registers are distinct. Active legal status does not establish that a business is currently trading or that a website belongs to it.

The gateway uses the current JSON endpoint `/cc/api/v1/corporations/{id}` with `include=directors`, `include=filings` and `include=isc`. Set **`ISED_CORPORATIONS_API_KEY`** in the shared CoolCode Cloudflare Worker to the API `user_key`; never put it in this public repo or browser config. The header is attached server-side. Existing `DB` supplies caching and request limits; no new binding is needed. The API retrieval timestamp is distinct from the CSV edition and index build timestamp. Detailed API fields may be up to 15 minutes old at the source, with an additional maximum five-minute gateway cache. Missing optional details are labeled not returned, not silently interpreted as empty or compliant.

Filing events show received and effective dates separately; the anniversary date is not automatically the incorporation date. Significant-control output consists of dated BODS person statements, retaining lifecycle status such as closed, rather than making a claim about current ownership. The public adapter returns names but omits personal addresses, birth dates and tax information. It bounds output to 500 filings, 500 control statements and 200 directors; truncated filing/statement results are labeled. Consult the official register for full evidence.

Save explicitly records the normalized federal record and original retrieval time under `coolcode:corporateghosts:captures` in device storage. Refreshing keeps it. Later lookups compare legal names, status/detail, legislation/type, locality, anniversary, directors, annual returns and person statements with the latest older saved capture of the same corporation. This is a comparison of returned fields, not proof that no other change occurred. Export a current capture or all saved captures as JSON; Clear removes local copies. No cookies, account, background monitoring or cloud-saved watchlist are used. Shared browsers share saved records. The corporation number is sent through CoolCode’s gateway to ISED on lookup; application logs contain no credentials or query values.

## Expand or customize

Edit `web/config.js` to change name-search examples, API gateway or `maxSavedCaptures` (default 30, hard cap 100). Example terms are starting points: arbitrary names, published CRA BNs and federal IDs remain searchable, and any valid federal corporation number can be requested without appearing in the snapshot. Existing captures retain their original retrieval date when settings change. Source group definitions and schema are in `scripts/build.py`; changing their coverage requires reviewing the collector validation and manifest. Keep the four official datasets complete rather than substituting a small list. See `web/provinces.mjs`, `scripts/regional.py` and `scripts/ns_coops.py` for the regional sources.

After edits run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, then `python3 scripts/build.py`. The last command refreshes all four official CSVs unless `--inputs` is supplied. It preserves the previous deployment on failure. Modules/styles/manifests/provincial data use one content version; federal shards have content hashes in filenames so a new manifest cannot load old cached records. Source changes and the daily schedule deploy through GitHub Pages. Update the hub guide, catalogue, operations inventory and watchdog freshness checks under its lifecycle procedure. The current-record API is on demand and adds no collector schedule.

## CRA business numbers and provincial coverage

The current API specification names `/api/v1/corporations/{id}` as a corporation-number
lookup. Older ISED documentation describes a legacy endpoint that also accepted BN9;
these contracts are not interchangeable. The source CSV’s `Business number (BN)`
column supplies exact BN-to-corporation mappings for this application. Content-hashed
prefix shards let the current lookup fetch just the relevant portion. Missing BNs
are not invented; if a BN links to multiple corporations, the visitor chooses a
corporation explicitly. A snapshot match is dated evidence, not a live CRA check.

The main index also searches published BNs. Spaces, hyphens and program-account
suffixes such as `RC0001` normalize to the nine-digit base BN. Automatic detection
treats nine digits as a BN; choose Federal corporation number to override it.
Saved records remain keyed to the resolved corporation number, preserving earlier
comparisons. Neither program-account details nor private CRA account information
are queried or published.

OrgBook BC accepts legal names, BC registry IDs and CRA BNs. Provincial search now
defaults to **Current** registrations; historical registrations remain a separate
explicit selection. Each result shows the source-published BN when available.
A missing federal match offers a link carrying the BN to the current BC search;
other provincial coverage still uses the official registries linked on the page.

The BN change kept the daily workflow, guard, Worker routes, keys and watchdog target unchanged. Build and browser tests cover exact mapping,
normalization, absent/ambiguous BNs, matching-ID checks and the current-BC path.
