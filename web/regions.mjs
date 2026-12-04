// Postal codes also identify the province field in the federal CSV.
export const regions = {
  ab:['Alberta','https://www.alberta.ca/find-corporation-details'],
  bc:['British Columbia','https://orgbook.gov.bc.ca/'],
  mb:['Manitoba','https://companiesoffice.gov.mb.ca/'],
  nb:['New Brunswick','https://www.gnb.ca/content/snb/en/sites/corporate-registry/registry.html'],
  nl:['Newfoundland and Labrador','https://cado.eservices.gov.nl.ca/'],
  ns:['Nova Scotia','https://rjsc.novascotia.ca/'],
  nt:['Northwest Territories','https://www.justice.gov.nt.ca/en/corporate-registries/'],
  nu:['Nunavut','https://nunavutlegalregistries.ca/'],
  on:['Ontario','https://www.ontario.ca/page/ontario-business-registry'],
  pe:['Prince Edward Island','https://www.princeedwardisland.ca/en/topic/business-search-features'],
  qc:['Québec','https://www.quebec.ca/entreprises-et-travailleurs-autonomes/obtenir-renseignements-entreprise/recherche-registre-entreprises/acceder-registre-entreprises'],
  sk:['Saskatchewan','https://www.saskregistries.ca/CorporateRegistry'],
  yt:['Yukon','https://yukon.ca/en/how-use-yukon-corporate-online-registry'],
};

export function normalize(text) {
  return text.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
}
export function matches(rows, query, status) {
  const terms = normalize(query).split(' ').filter(Boolean);
  return rows.filter(r => (!status || r.status === status) && terms.every(word => r.index.includes(word)));
}
