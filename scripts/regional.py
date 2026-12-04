"""Small searchable extracts from three public releases. Never forward street addresses."""
import csv
import datetime as dt
import hashlib
import io
import json
import re
import shutil
import tempfile
import time
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

PROVINCES = dict(ab="Alberta", bc="British Columbia", mb="Manitoba", nb="New Brunswick",
                 nl="Newfoundland and Labrador", ns="Nova Scotia", nt="Northwest Territories",
                 nu="Nunavut", on="Ontario", pe="Prince Edward Island", qc="Quebec",
                 sk="Saskatchewan", yt="Yukon")
URLS = {
    "alberta": "https://open.alberta.ca/dataset/bcc15e72-fe46-4215-8de0-33951662465e/resource/48fee3cc-6a25-452e-be65-11bd05cc00ab/download/non_profit_name_list_for_open_data_portal.xlsx",
    "quebec": "https://www.registreentreprises.gouv.qc.ca/RQAnonymeGR/GR/GR03/GR03A2_22A_PIU_RecupDonnPub_PC/FichierDonneesOuvertes.aspx",
    "money": "https://fintrac-canafe.canada.ca/msb-esm/reg-eng.csv",
}
CREDITS = {
    "alberta": "Adapted from Government of Alberta, Alberta Non-Profit Listing. Open Government Licence – Alberta. Postal codes omitted.",
    "quebec": "Adapted by Jeffrey Dyer from Registraire des entreprises du Québec, Registre des entreprises. Co-operative names, dates and registration statuses selected and joined by NEQ. This extract is licensed under CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).",
    "money": "Partial copy of FINTRAC’s Money Services Business Registry. Selected fields grouped by reported jurisdiction of incorporation. Unofficial, non-commercial reproduction.",
}
MINIMUM = {"alberta": 50000, "quebec": 2000, "money": 3500}
PUBLIC = "https://coolcode.ca/corporateghosts/data/"


def clean(v):
    return ' '.join(str(v or '').split())


def alberta(path):
    import openpyxl
    rows = []
    with path.open('rb') as stream:
        book = openpyxl.load_workbook(stream, read_only=True, data_only=True)
        lines = iter(book.active.values)
        header = next(line for line in lines if any(line))
        if list(map(clean, header[:5])) != ['Legal Entity Type Description', 'Legal Entity Name', 'Status', 'Registration Date', 'City']:
            raise ValueError('Alberta columns changed')
        for line in lines:
            if not any(line):
                continue
            kind, name, status, registered, city = map(clean, line[:5])
            date = dt.date.fromisoformat(registered[:10].replace('/', '-')).isoformat()
            rows.append(['ab', name, status, [kind, city, 'Registered ' + date]])
        stamp = book.properties.modified
        book.close()
    return rows, 'Workbook modified ' + stamp.date().isoformat() if stamp else ''


def table(archive, name):
    with archive.open(name + '.csv') as raw, io.TextIOWrapper(raw, encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def quebec(path):
    with zipfile.ZipFile(path) as archive:
        codes = {(r['TYP_DOM_VAL'], r['COD_DOM_VAL']): r['VAL_DOM_FRAN'] for r in table(archive, 'DomaineValeur')}
        if codes['FORM_JURI', 'COP'] != 'Coopérative':
            raise ValueError('Review Québec legal forms')
        records = {}
        for row in table(archive, 'Entreprise'):
            if row['COD_FORME_JURI'] == 'COP':
                key = row['NEQ']
                if not re.fullmatch(r'\d{10}', key) or key in records:
                    raise ValueError('Unexpected Québec enterprise number')
                records[key] = (codes['STAT_IMMAT', row['COD_STAT_IMMAT']], row['DAT_STAT_IMMAT'], row['DAT_IMMAT'])
        names = defaultdict(list)
        for row in table(archive, 'Nom'):
            key = row['NEQ']
            if key in records and clean(row['NOM_ASSUJ']):
                rank = (row['TYP_NOM_ASSUJ'] in ('M', 'N'), row['STAT_NOM'] == 'V', row['DAT_INIT_NOM_ASSUJ'])
                names[key].append((rank, clean(row['NOM_ASSUJ']), clean(row['NOM_ASSUJ_LANG_ETRNG'])))
        rows = []
        for key, (status, changed, start) in records.items():
            labels = list(dict.fromkeys(s for _, first, other in sorted(names[key], reverse=True) for s in (first, other) if s))
            details = ['NEQ ' + key, 'Status dated ' + changed if changed else '', 'Registered ' + start if start else '']
            if len(labels) > 1:
                details.append('Other or earlier names — ' + ' / '.join(labels[1:]))
            rows.append(['qc', labels[0] if labels else 'Name unavailable', status, details])
        if len(names) < .95 * len(records):
            raise ValueError('Too few Québec names matched')
        stamp = dt.date(*archive.getinfo('Entreprise.csv').date_time[:3])
    return rows, 'Registry file dated ' + stamp.isoformat()


def money(path):
    lookup = {name.lower(): code for code, name in PROVINCES.items()}
    lookup.update(newfoundland='nl', québec='qc')
    rows = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        columns = list(map(clean, next(reader)))
        jurisdiction = next(x for x in columns if x in ('Jurisdication of Incorporation', 'Jurisdiction of Incorporation'))
        for line in reader:
            row = dict(zip(columns, line, strict=True))
            region = clean(row[jurisdiction]).lower()
            prefix = 'provincial or territorial (canada): '
            if not region.startswith(prefix):
                continue
            place = region[len(prefix):]
            regions = [place] if place in lookup else re.split(r',\s*| and | & ', place)
            names = re.split(r'\s*Operating Name:\s*', row['Organization Names (Legal and Operating)'], maxsplit=1)
            name = clean(names[0].removeprefix('Legal Name:')).rstrip(',')
            alias = clean(names[1]) if len(names) > 1 else ''
            status = clean(row['MSB Registration Status'])
            number = clean(row['MSB Registration Number'])
            details = ['FINTRAC ' + number, 'Operating name ' + alias if alias and alias != name else '']
            for field, label in [('Incorporation Number', 'Incorporation number'), ('Incorporation Date', 'Incorporated'),
                                 ('Date Initial MSB Registration Approval', 'First MSB approval'),
                                 ('MSB Registration Expiry Date', 'Listed expiry'), ('MSB Registration Cessation Date', 'Cessation'),
                                 ('MSB Registration Revocation Date', 'Revocation')]:
                if value := clean(row[field]):
                    details.append(label + ' ' + value)
            if len(regions) > 1:
                details.append('Multiple jurisdictions listed — ' + ', '.join(PROVINCES[lookup[x]] for x in regions))
            for region in regions:
                rows.append([lookup[region], name or alias, status, details])
    return rows, ''


def validate(key, data):
    rows = data['rows']
    if data['source'] != URLS[key] or len(rows) != data['count'] or len(rows) < MINIMUM[key]:
        raise ValueError('Unexpected source or incomplete ' + key + ' edition')
    dt.date.fromisoformat(data['checked'])
    for code, name, status, details in rows:
        if code not in PROVINCES or not name or not status or not isinstance(details, list) or not all(isinstance(d, str) for d in details):
            raise ValueError('Invalid ' + key + ' row')
    return data


def collect(key, path):
    rows, stamp = {'alberta': alberta, 'quebec': quebec, 'money': money}[key](path)
    rows.sort(key=lambda r: r[1].casefold())
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return validate(key, dict(source=URLS[key], credit=CREDITS[key], sha256=digest, edition=stamp,
                              checked=dt.datetime.now(dt.timezone.utc).date().isoformat(), retained=False,
                              count=len(rows), rows=rows))


def refresh(staging, inputs=None):
    summary = {}
    for key, url in URLS.items():
        filename = 'regional-' + key + '.json'
        if inputs:
            data = validate(key, json.loads((inputs / filename).read_text()))
        else:
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / key
                    for attempt in range(2):
                        try:
                            with urlopen(url, timeout=150) as source, path.open('wb') as target:
                                shutil.copyfileobj(source, target)
                            data = collect(key, path)
                            break
                        except Exception:
                            if attempt:
                                raise
                            time.sleep(3)
            except Exception as exc:
                print(f'::warning::{key} refresh failed ({type(exc).__name__}). Checking earlier published edition.', flush=True)
                with urlopen(PUBLIC + filename, timeout=90) as previous:
                    data = validate(key, json.load(previous))
                data['retained'] = True
        (staging / 'data' / filename).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n')
        summary[key] = {k:v for k,v in data.items() if k != 'rows'}
        print(key, data['count'], data['checked'], 'retained' if data['retained'] else 'checked', flush=True)
    (staging / 'data/regional.json').write_text(json.dumps(summary, ensure_ascii=False)+'\n')
