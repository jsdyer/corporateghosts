# Dated regional extracts

Each compressed JSON file contains its source URL, retrieval date, source SHA-256, credit, count and selected fields. These are standby copies for days when a publisher or the previous deployment cannot supply the file. The site compares available dates and labels retained copies. Their original dates never advance after a failed check.

- Alberta Non-Profit Listing, Government of Alberta, adapted under the [Open Government Licence – Alberta](https://open.alberta.ca/licence). Postal codes omitted.
- Québec co-operative extract. By Jeffrey Dyer. Adapted from the [Registraire des entreprises du Québec](https://donneesquebec.ca/recherche/dataset/registre-des-entreprises) under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This extract selects legal form COP and joins names and registration details by NEQ. The same licence applies to the extract.
- Money services records are a partial unofficial copy of the [FINTRAC Money Services Business Registry](https://fintrac-canafe.canada.ca/msb-esm/reg-eng) for non-commercial use. Only records naming a Canadian province or territory as jurisdiction of incorporation are included. Names, identifiers, dates and registration status are retained.

For an independent refresh, run the following from the repository root with the build requirements installed. Replace the key with `quebec` or `money` for those extracts. Review counts and dates before committing. If the public download is unavailable, keep the existing copy.

```sh
PYTHONPATH=scripts python3 - <<'PY'
import gzip, json, shutil, tempfile
from pathlib import Path
from regional import URLS, collect, fetch
key = 'alberta'
with tempfile.TemporaryDirectory() as tmp:
    raw = Path(tmp) / key
    with fetch(URLS[key]) as response, raw.open('wb') as target:
        shutil.copyfileobj(response, target)
    data = collect(key, raw)
    print(data['count'], data['checked'], data['edition'])
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    Path(f'snapshots/regional-{key}.json.gz').write_bytes(gzip.compress(payload, mtime=0))
PY
```
