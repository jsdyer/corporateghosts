import test from 'node:test';
import assert from 'node:assert/strict';
import {regions,normalize,matches} from '../web/regions.mjs';

test('all jurisdictions have an official destination',()=>{
  assert.equal(Object.keys(regions).length,13);
  for (const [,url] of Object.values(regions)) assert.equal(new URL(url).protocol,'https:');
});
test('accent and punctuation insensitive terms combine with exact status',()=>{
  const rows=['Active','Inactive'].map(status=>({status,index:normalize("Coopérative d’habitation, Québec")}));
  assert.deepEqual(matches(rows,'quebec cooperative','Active'),[rows[0]]);
  assert.deepEqual(matches(rows,'other',''),[]);
});
