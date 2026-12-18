import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const fixture = name => readFile(new URL('fixtures/' + name, import.meta.url));
const gold = JSON.parse(await fixture('december19-independent-gold.json'));
const original = await fixture('2026-12-19-original.pdf');

function verify(day) {
  assert.equal(createHash('sha256').update(original).digest('hex'), gold.sourceHash);
  assert.equal(day.date, gold.date);
  assert.equal(day.source.url, gold.sourceUrl);
  assert.equal(day.source.revision, gold.sourceRevision);
  assert.equal(day.pages, gold.pagesReviewed);
  assert.equal(day.entries.length, 62);
  assert.deepEqual(day.sourceExceptions, []);
  const key = e => {
    const aliases = directory.find(h => h.id === e.facilityId).aliases.map(norm);
    const restrictions = e.restrictions ?? [...e.raw.matchAll(/\(([^)]*)\)/g)].map(m => m[1])
      .filter(s => !/\d{1,2}:\d{2}/.test(s) && !aliases.includes(norm(s)));
    return JSON.stringify([e.facilityId, e.specialty, e.start, e.end,
      e.note.replace(/\s+/g, ' ').trim(), restrictions.map(s => s.trim()).sort()]);
  };
  assert.deepEqual(day.entries.map(key).sort(), gold.entries.map(key).sort());
}

import {updateSite} from '../updater.mjs';
const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^Α-ΩA-Z0-9]/g,'');
const directory = JSON.parse(await fixture('hospital-directory.json'));

test('19 December: the bundled collector imports all independent records from the original PDF', async t => {
  t.mock.timers.enable({apis:['Date'],now:new Date('2026-12-18T12:00:00Z')});
  let saved;
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    switch (url.pathname) {
      case '/api/import/pdf': return Response.json({hash:gold.sourceHash});
      case '/api/pdf': return new Response(original);
      case '/api/import/day': saved=JSON.parse(opts.body); return Response.json({hash:saved.hash});
      case '/api/data': return Response.json({days:[{date:gold.date,check:{ok:true},data:saved}]});
      default: throw Error('Unexpected endpoint ' + url.pathname);
    }
  });
  const sourceFetch = async url => url === gold.sourceUrl ? new Response(original) :
    new Response('<a href="' + gold.sourceUrl + '">' + gold.sourceLabel + '</a>');
  const result = await updateSite('https://ondutymap.gr','x'.repeat(32),{offsets:[1],sourceFetch});
  assert.equal(result.ok,true,JSON.stringify(result.days));
  assert.equal(saved.hash,gold.sourceHash);
  verify(saved);
});
