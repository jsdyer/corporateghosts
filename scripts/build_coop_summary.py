"""Summarize housing co-operatives from the bundled Nova Scotia registry."""
from collections import defaultdict
from html import escape
import json
from urllib.parse import urlencode


def build_coop_summary(output):
    edition = json.loads((output / "ns-coops.json").read_text(encoding="utf-8"))
    by_community = defaultdict(list)
    display_names = {}
    for registry_id, name, town, incorporated, category, _ in edition["rows"]:
        if category.casefold() != "housing":
            continue
        town = town.strip() or "Unspecified community"
        key = town.casefold()
        display_names.setdefault(key, town.title() if town.isupper() else town)
        by_community[key].append((registry_id, name, incorporated))
    if not by_community:
        raise ValueError("The Nova Scotia snapshot contains no housing co-operatives.")

    total = sum(map(len, by_community.values()))
    summary = ", ".join(
        f'{display_names[key]} ({len(by_community[key])})'
        for key in sorted(by_community, key=lambda key: (-len(by_community[key]), key))[:3]
    )
    date = escape(edition["as_of"])
    sections = []
    for key, records in sorted(by_community.items()):
        town = display_names[key]
        rows = "".join(
            f"<tr><th scope=\"row\">{escape(name)}</th><td>{escape(registry_id)}</td><td>{escape(incorporated or 'Unspecified')}</td></tr>"
            for registry_id, name, incorporated in sorted(records, key=lambda row: row[1].casefold())
        )
        query = urlencode({"province": "ns", "q": f"{town} housing"})
        sections.append(f"""<details class="panel coop-list">
        <summary>{escape(town)} · {len(records)}</summary>
        <div class="coop-table" tabindex="0" role="region" aria-label="{escape(town)} registrations"><table>
          <thead><tr><th scope="col">Registered name</th><th scope="col">Registry ID</th><th scope="col">Incorporated</th></tr></thead>
          <tbody>{rows}</tbody>
        </table></div>
        <p><a href="./provinces.html?{escape(query)}">Search {escape(town)} housing co-ops in Corporate Ghosts</a></p>
      </details>""")

    (output / "ns-housing-coops.html").write_text(f"""<!doctype html>
<html lang="en-CA">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nova Scotia Housing Co-operatives by Community · CoolCode</title>
  <meta name="description" content="Browse Nova Scotia’s registered housing co-operatives by community. Find legal names, registry IDs and incorporation dates from the provincial register.">
  <link rel="canonical" href="https://coolcode.ca/corporateghosts/ns-housing-coops.html">
  <link rel="stylesheet" href="./style.css">
</head>
<body>
  <header><div class="wrap mast"><a class="brand" href="./">Corporate Ghosts</a><a href="https://coolcode.ca/">CoolCode</a></div></header>
  <main id="main">
    <section class="hero"><div class="wrap hero-inner"><div>
      <h1>Nova Scotia housing co-operatives by community</h1>
      <p>Find legal names and provincial registry IDs from the Nova Scotia co-operative register.</p>
    </div></div></section>
    <div class="wrap">
      <section class="panel">
        <h2>Housing co-operatives in the saved register</h2>
        <p>The snapshot from <time datetime="{date}">{date}</time> contains <strong>{total} records classified as housing</strong>. The highest counts by registered community are {escape(summary)}.</p>
        <p>Open a community below and copy the registry ID into <a href="https://rjsc.novascotia.ca/">RJSC Connect</a> to check current registration information. For applications or availability, contact the co-operative directly.</p>
      </section>
      <section aria-labelledby="directory"><h2 id="directory">Browse registered communities</h2>{"".join(sections)}</section>
      <section class="panel"><h2>Sources and related searches</h2>
        <p>The table groups the provincial Housing classification by its recorded community, ignoring differences in capitalization. The registered community may be a mailing address.</p>
        <p>Source data from the <a href="{escape(edition["source"])}">Nova Scotia co-operative register</a>, under the <a href="https://novascotia.ca/opendata/licence.asp">Open Government Licence – Nova Scotia</a>.</p>
        <p><a href="./provinces.html?province=ns">Search all captured Nova Scotia co-operative records</a> · <a href="/businessbench/">Look up Canadian industry benchmarks and registration resources</a></p>
      </section>
    </div>
  </main>
</body>
</html>
""", encoding="utf-8")
