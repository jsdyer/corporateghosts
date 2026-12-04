import { businessSearchTerm } from './identifiers.mjs';
import { regions, normalize, matches } from './regions.mjs';

const byId = id => document.getElementById(id);
const province = byId('province'), source = byId('source'), term = byId('term');
const historyField = byId('history'), filter = byId('filter'), example = byId('example');
const state = new URLSearchParams(location.search);
const origin = 'https://orgbook.gov.bc.ca';
const pageSize = 10;
let current = 1, generation = 0, controller, cached;
const primary = {bc:'bc', ns:'ns', ab:'alberta', qc:'quebec'};
const moneyURL = 'https://fintrac-canafe.canada.ca/msb-esm/reg-eng';
const options = {
  bc:['OrgBook registrations', 'Current and historical registrations are separate. OrgBook BC receives this search.', 'Name, CRA business number or BC registry ID', 'telegraph', 'Try historical telegraph companies'],
  ns:['Co-operatives', 'Search Nova Scotia’s published co-operative directory.', 'Name, registry ID, town or type', 'Dartmouth housing', 'Try Dartmouth housing co-ops'],
  alberta:['Non-profits', 'Includes active, dissolved and struck organizations. Try a city and an activity together.', 'Name, city or organization type', 'Calgary curling', 'Try Calgary curling clubs'],
  quebec:['Co-operatives', 'Search current and earlier names together. Immatriculée means registered. Radiée means removed from the register. Check the NEQ for the full history.', 'Name or Québec enterprise number (NEQ)', 'habitation Joliette', 'Try housing co-ops in Joliette'],
  money:['Money services businesses', 'Only businesses that report incorporation here to FINTRAC. Status describes their money services registration. Check the local registry separately for corporate status.', 'Legal or operating name, incorporation number or FINTRAC number'],
  federal:['Federal corporations', 'Open the federal index filtered by the location of the registered office. This includes federally incorporated organizations. For provincial registrations, use the official registry link below.', 'Name, town, corporation number or CRA business number'],
};
const files = {ns:'./ns-coops.json', alberta:'./data/regional-alberta.json', quebec:'./data/regional-quebec.json', money:'./data/regional-money.json'};
function textElement(tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  return el;
}

function recordCard(name, detail, url, label) {
  const card = document.createElement('article');
  card.className = 'panel record';
  const link = textElement('a', label);
  link.href = url;
  card.append(textElement('h3', name), textElement('p', detail), link);
  return card;
}

function federalLink() {
  const params = new URLSearchParams({region:province.value});
  if (term.value.trim()) params.set('q', term.value.trim());
  byId('federal').href = './#' + params;
}

function choose(requested) {
  const code = province.value;
  const keys = [primary[code], code !== 'yt' && 'money', 'federal'].filter(Boolean);
  source.replaceChildren(...keys.map(key => new Option(options[key][0], key)));
  if (keys.includes(requested)) source.value = requested;
  const [name,url] = regions[code];
  byId('official').href = url;
  byId('official').textContent = name + ' official registry ↗';
  byId('federal').textContent = 'Federal offices in ' + name;
  byId('housing').hidden = code !== 'ns';
}

function explain() {
  const key = source.value;
  const [,scope,label,q,caption] = options[key];
  byId('scope').textContent = scope;
  byId('term-label').textContent = label;
  byId('status-field').hidden = key !== 'bc';
  byId('filter-field').hidden = true;
  filter.replaceChildren(new Option('All statuses',''));
  byId('filter-label').textContent = key === 'money' ? 'FINTRAC status' : 'Listed status';
  byId('submit').toggleAttribute('data-federal', key === 'federal');
  byId('submit').textContent = key === 'federal' ? 'Open federal search' : 'Search';
  byId('results').hidden = key === 'federal';
  byId('federal').hidden = key === 'federal';
  term.placeholder = q || '';
  example.hidden = !q;
  example.value = q || '';
  example.textContent = caption || '';
  federalLink();
}

function save() {
  const params = new URLSearchParams({province:province.value});
  if (source.selectedIndex > 0) params.set('source',source.value);
  if (term.value.trim()) params.set('q',term.value.trim());
  if (source.value === 'bc') params.set('historical',historyField.value);
  if (filter.value) params.set('status',filter.value);
  if (current > 1) params.set('page',String(current));
  window.history.replaceState(null,'','?' + params);
}

async function localEdition(key, code, request) {
  if (cached?.key === key && cached.code === code) return cached;
  const response = await fetch(files[key], {signal:controller.signal});
  if (!response.ok) throw Error('Edition unavailable');
  const data = await response.json();
  if (request !== generation) return;
  if (!Array.isArray(data.rows) || data.rows.length !== data.count) throw Error('Incomplete edition');
  const rows = [];
  for (const row of data.rows) {
    let [region,name,status,details] = row;
    if (key === 'ns') {
      const [id,,town,date,type,profit] = row;
      status = '';
      details = ['Registry ID ' + id,town,type,{N:'Non-profit',P:'For-profit'}[profit],date && 'Incorporated ' + date];
    } else if (region !== code) continue;
    rows.push({name,status,details,index:normalize([name,status,...details].join(' '))});
  }
  const stamp = key === 'ns' ? 'Listed ' + data.as_of
    : [data.retained && 'Latest refresh failed. Showing an earlier copy.',data.edition,'Downloaded ' + data.checked].filter(Boolean).join(' · ');
  cached = {key,code,rows,stamp};
  return cached;
}

function localCard(row,key,code) {
  const history = row.details.find(s => s?.startsWith('Other or earlier names'));
  const status = key === 'money' ? 'FINTRAC status — ' + row.status : row.status;
  const detail = [status,...row.details.filter(s => s !== history)].filter(Boolean).join(' · ');
  const card = recordCard(row.name,detail,key === 'money' ? moneyURL : regions[code][1],
    {money:'Check the FINTRAC number ↗',ns:'Look up this ID in RJSC Connect ↗',quebec:'Look up the NEQ in the Québec register ↗',alberta:'How to request the Alberta record ↗'}[key]);
  if (history) {
    const more = document.createElement('details');
    more.append(textElement('summary','Other or earlier names'),textElement('p',history.split(' — ').slice(1).join(' — ')));
    card.append(more);
  }
  return card;
}

async function search(page = 1, wanted = filter.value) {
  const request = ++generation;
  controller?.abort();
  controller = new AbortController();
  const key = source.value, code = province.value;
  const q = key === 'bc' ? businessSearchTerm(term.value) || term.value.trim() : term.value.trim();
  current = page;
  federalLink();
  save();
  const status = byId('result-status'), results = byId('matches');
  results.replaceChildren();
  byId('paging').hidden = true;
  if (key === 'federal') return;
  if (key === 'bc' && q.length < 2) {
    status.textContent = 'Enter at least two characters or try a historical telegraph company.';
    return;
  }
  status.textContent = 'Searching…';
  try {
    let cards, total, lastPage, stamp;
    if (key === 'bc') {
      const url = new URL('/api/v4/search/topic',origin);
      url.search = new URLSearchParams({q, inactive: historyField.value, page: String(page)});
      const response = await fetch(url,{signal:AbortSignal.any([controller.signal, AbortSignal.timeout(20000)]),credentials:'omit'});
      if (!response.ok) throw Error('OrgBook BC returned HTTP ' + response.status);
      const data = await response.json();
      if (!Array.isArray(data.results) || !Number.isFinite(data.total)) throw Error('Unexpected OrgBook BC response');
      cards = data.results.map(row => {
        const name = row.names.find(n => n.type === 'entity_name')?.text || row.names[0]?.text || row.source_id;
        const bn=row.names.find(n => n.type === 'business_number')?.text;
        const detail = [row.source_id, row.inactive ? 'Historical registration' : 'Current registration',bn && 'CRA business number '+bn].filter(Boolean);
        const registered = row.attributes.find(a => a.type === 'registration_date')?.value;
        if (registered) detail.push('Registered ' + registered.slice(0,10));
        return recordCard(name,detail.join(' · '),origin + '/entity/' + encodeURIComponent(row.source_id),'Open OrgBook record ↗');
      });
      total = data.total;
      lastPage = Math.ceil(total/data.page_size);
      stamp = 'OrgBook BC';
    } else {
      const edition = await localEdition(key,code,request);
      if (request !== generation) return;
      const statuses = [...new Set(edition.rows.map(r=>r.status).filter(Boolean))].sort();
      filter.replaceChildren(new Option('All statuses',''),...statuses.map(s=>new Option(s,s)));
      filter.value = statuses.includes(wanted) ? wanted : '';
      byId('filter-field').hidden = !statuses.length;
      if (key === 'money') {
        const sample = edition.rows.find(r=>r.status==='Registered' && /^[A-Z]/i.test(r.name)) || edition.rows[0];
        example.hidden = !sample;
        example.value = sample?.name.slice(0,100) || '';
        example.textContent = 'Try ' + example.value;
      }
      const selected = matches(edition.rows,q,filter.value);
      total = selected.length;
      lastPage = Math.ceil(total/pageSize);
      current = Math.min(page,Math.max(lastPage,1));
      cards = selected.slice((current-1)*pageSize,current*pageSize).map(row=>localCard(row,key,code));
      stamp = regions[code][0] + ' · ' + edition.rows.length.toLocaleString() + ' in this collection · ' + edition.stamp;
    }
    if (request !== generation) return;
    results.replaceChildren(...cards);
    status.textContent = total.toLocaleString() + ' matching ' + (total===1?'record':'records') + ' · ' + stamp + (total ? '' : '. Try another name, registry or status.');
    byId('paging').hidden = lastPage < 2;
    byId('page').textContent = 'Page ' + current + ' of ' + Math.max(1,lastPage);
    byId('prev').disabled = current === 1;
    byId('next').disabled = current >= lastPage;
    save();
  } catch {
    if (request === generation) status.textContent = 'Could not load these records. Try again or use the official registry link above.';
  }
}

for (const [code,[name]] of Object.entries(regions)) province.add(new Option(name,code));
province.value = Object.hasOwn(regions,state.get('province')) ? state.get('province') : 'bc';
choose(state.get('source'));
term.value = (state.get('q') || '').slice(0,120);
historyField.value = state.get('historical') === 'true' ? 'true' : 'false';
term.addEventListener('input', federalLink);
byId('regional-form').addEventListener('submit', e => {
  e.preventDefault();
  search();
  if (source.value === 'federal') location.assign(byId('federal').href);
});
province.addEventListener('change', () => {term.value = ''; choose(); explain(); search();});
source.addEventListener('change', () => {term.value = ''; explain(); search();});
historyField.addEventListener('change', () => search());
filter.addEventListener('change', () => search());
example.addEventListener('click', () => {
  term.value = example.value;
  if (source.value === 'bc') historyField.value = 'true';
  filter.value = '';
  search();
});
for (const [id,step] of [['prev',-1],['next',1]]) byId(id).addEventListener('click', () => {
  search(current+step);
  byId('result-status').scrollIntoView({block:'start'});
  byId('result-status').focus({preventScroll:true});
});
byId('result-status').tabIndex = -1;
explain();
const page = Number(state.get('page'));
search(Number.isSafeInteger(page) && page > 0 ? page : 1,state.get('status'));
