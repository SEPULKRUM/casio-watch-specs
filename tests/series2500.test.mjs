import {novdec2026} from '../web/novdec2026-data.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {series2500,applySeries2500,canonicalSeries2500Reference,series2500Record} from '../web/series2500.mjs';
import {decodeModel} from '../web/decoder.mjs';
import {searchUnified,validateSearchIndex} from '../web/unified-search.mjs';
import {regionalGroupFor} from '../web/regional-models.mjs';
import {master2026} from '../web/master-2026-data.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';
const c=JSON.parse(fs.readFileSync(new URL('../data/catalog.json',import.meta.url))),i=JSON.parse(fs.readFileSync(new URL('../data/search-index.json',import.meta.url)));
const expected=[['GAC-2500-1A',47,145,20900],['GAC-2500-3A',47,145,20900],['GAC-2500-7A',47,145,20900],['GAC-2500-9A',47,145,20900],['GMC-2500-1A',68,280,37400],['GMC-2500-1A8',68,280,37400],['GMC-2500G-9A',68,300,39600],['GMC-2500D-1A',138,350,49500],['GMC-2500D-1A2',138,350,49500]];
const codes=expected.map(([id])=>id);

test('nine existing canonical variants, nine JF references and known US/compact spellings stay searchable as nine physical groups',()=>{
 assert.equal(series2500.variants.length,9);assert.equal(master2026.current_identifiers.filter(id=>!/^WS-1900H-[123]AV$/.test(id)).length,novdec2026.reconciliation.resulting_master_records);assert.deepEqual(series2500.variants.map(r=>r.model).sort(),codes.slice().sort());
 const groups=new Set();for(const [id]of expected){const row=series2500Record(id);assert.equal(row.family_key,id.split('-')[0]);assert.equal(c.models[id].specs.module_id.value,'5757');assert.ok(master2026.current_identifiers.includes(id));
  for(const q of [id,id+'JF',id.replace(/^([A-Z]+)-/,'$1'),id.replaceAll('-',''),(id+'JF').replaceAll('-','')]){assert.equal(canonicalSeries2500Reference(q),id);const found=searchUnified(i,c,{query:q,groupRegional:true});assert.ok(found.records.some(r=>r.regional_ids.includes(id)),q);assert.equal(decodeModel(q,c).moduleAssociation.module_id,'5757')}
  const base=regionalGroupFor(i,c,id),jp=regionalGroupFor(i,c,id+'JF');assert.equal(base.key,jp.key);groups.add(base.key);
 }
 assert.equal(groups.size,9);assert.equal(series2500.watch_identifiers.length,18);assert.ok(!series2500.watch_identifiers.some(id=>/^(?:GAC|GMC)2500/.test(id)),'US presentation spellings normalize without extra indexed watches');
 assert.notEqual(regionalGroupFor(i,c,'GMC-2500D-1A').key,regionalGroupFor(i,c,'GMC-2500D-1A2').key);assert.notEqual(regionalGroupFor(i,c,'GMC-2500-1A').key,regionalGroupFor(i,c,'GMC-2500-1A8').key);
});

test('atomic GAC/GMC family keys display separate inferred letters, scoped modifiers, full colors and entered JF only',()=>{
 for(const [id]of expected){const row=series2500Record(id),short=decodeModel(id,c),jp=decodeModel(id+'JF',c);assert.equal(short.prefix,row.family_key);assert.deepEqual(short.segments.slice(0,3).map(s=>s.token),row.family_key.split(''));assert.deepEqual(short.segments.map(s=>s.token),row.prefix_tokens);assert.deepEqual(jp.segments.map(s=>s.token),row.jdm_prefix_tokens);assert.equal(short.segments.map(s=>s.token).join(''),id.replaceAll('-',''));assert.equal(jp.segments.at(-1).token,'JF');assert.ok(!short.segments.some(s=>s.type==='market'));
  assert.match(row.family_interpretation.status,/inferred/i);assert.match(short.segments[1].status,/inferred/i);assert.match(short.segments[2].status,/inferred/i);const a=short.segments.find((s,n)=>s.token==='A'&&n>3);assert.ok(a);assert.match(a.description+' '+a.status,/unresolved/i);
  if(row.model_modifier==='D')assert.match(short.segments.find((s,n)=>s.token==='D'&&n>3).description,/stainless|steel|bracelet/i);if(row.model_modifier==='G')assert.match(short.segments.find((s,n)=>s.token==='G'&&n>3).description,/gold.*(?:IP|ion)|ion.*gold/i);
 }
 assert.equal(series2500Record('GMC2500D-1A2').colorway,'1A2');assert.equal(series2500Record('GMC2500-1A8').colorway,'1A8');assert.equal(series2500Record('GAC-2500-9A').dial_color,'Yellow');assert.equal(series2500Record('GMC-2500G-9A').dial_color,'Gold');
});

test('model-specific exterior, bracelet, wrist, price and regional date evidence remain separate',()=>{
 for(const [id,weight,usd,jpy]of expected){const row=series2500Record(id),m=c.models[id];assert.equal(m.specs.weight_g.value,weight);assert.equal(row.price_us.amount,usd);assert.equal(row.price_us.currency,'USD');assert.equal(row.price_japan.amount,jpy);assert.equal(row.price_japan.currency,'JPY');assert.equal(row.price_japan.tax_included,true);assert.equal(row.release_japan,'2026-11');assert.equal(row.release_precision,'month');assert.equal(row.announcement_date,'2026-10-22');
  assert.deepEqual(m.specs.dimensions_mm.value,id.startsWith('GAC')?{length:46.7,width:44.5,thickness:12.7}:{length:46.7,width:43.8,thickness:12.9});assert.deepEqual(row.wrist_range_mm,id.startsWith('GMC-2500D')?[150,205]:[145,215]);
  if(id.startsWith('GMC-2500D')){assert.match(m.specs.band_material.value,/stainless.*steel/i);assert.match(m.specs.case_material.value,/resin/i);assert.match(row.construction_caveat,/not.*(?:full|all).?metal/i)}else assert.match(m.specs.band_material.value,/bio.based resin/i);
  assert.match(row.manufacturing_scope,/does not establish|not establish/i);assert.ok(row.regional_availability.some(r=>r.market==='Japan'&&r.precision==='month'));assert.ok(row.regional_availability.some(r=>r.market==='Europe'&&r.date==='2026-11-07'));assert.ok(row.regional_availability.some(r=>r.market==='Singapore'&&r.date==='2026-11-07'));
 }
 assert.equal(series2500Record('GAC-2500-1A').dial_material,'resin');assert.equal(series2500Record('GMC-2500-1A').dial_material,'brass');
});

test('5757 functions have exact battery, sleep and stopwatch claims without inheriting physical specifications or unsupported features',()=>{
 const s=c.modules['5757'].specs;assert.equal(s.battery_cell.value,'CR1025');assert.equal(s.battery_runtime.value.normal_battery_life_years,2);assert.equal(s.battery_runtime.value.seconds_sleep_battery_life_years,undefined,'Uncorroborated five-year extension is not an active verified baseline');assert.equal(series2500.module_evidence.supplied_launch_battery_extension_claim.claimed_years,5);assert.match(series2500.module_evidence.supplied_launch_battery_extension_claim.verification_status,/not independently confirmed|not independently verified/i);assert.equal(s.stopwatch.value.resolution_seconds,1);assert.equal(s.stopwatch.value.max_display,'29:59');assert.equal(s.stopwatch.value.max_display_seconds,1799);assert.equal(s.supplied_module_specifications.value.minute_hand_step_seconds,20);assert.equal(s.supplied_module_specifications.value.seconds_sleep,true);assert.equal(s.supplied_module_specifications.value.hand_shift,true);
 for(const field of ['dimensions_mm','weight_g','band_material','case_material','glass','water_resistance_rating','wrist_range_mm'])assert.equal(s[field],undefined);assert.equal(s.timer,undefined);if(s.alarm_count)assert.equal(s.alarm_count.value,0);if(s.radio_reception)assert.ok(!Object.values(s.radio_reception.value).includes('Yes'));assert.match(JSON.stringify(s.power_supply.value),/CR1025/);assert.doesNotMatch(JSON.stringify(s.power_supply.value),/Tough Solar|Bluetooth|Multi Band/);
});

test('unsupported 2500 combinations stay unregistered and unrelated GBX/SFJ and GWR/SC tokens remain intact',()=>{
 for(const id of ['GAC-2500D-1A','GAC-2500D','GMC-2500G-1A','GMC2500G1A','GMC-2500-9A']){assert.equal(series2500Record(id),null);assert.ok(!series2500.watch_identifiers.includes(id));assert.equal(decodeModel(id,c).moduleAssociation?.module_id,undefined)}
 assert.ok(decodeModel('GBX-100SFJ-1JR',c).segments.some(s=>s.token==='GBX'));assert.ok(decodeModel('GBX-100SFJ-1JR',c).segments.some(s=>s.token==='SFJ'));assert.ok(decodeModel('GWR-B3000SC-1AJR',c).segments.some(s=>s.token==='GWR'));assert.ok(decodeModel('GWR-B3000SC-1AJR',c).segments.some(s=>s.token==='SC'));
});

test('real details open all alias spellings and expose a nine-variant selector with individual prices and wrist sizes',async()=>{
 const h=await createDetailHarness(c,i);for(const [id,weight,usd,jpy]of expected)for(const q of [id,id+'JF',id.replace(/^([A-Z]+)-/,'$1'),id.replaceAll('-','')]){h.open(q,false);assert.ok(h.dialog.open);assert.equal(h.body.querySelector('h2').textContent,id);assert.match(h.body.textContent,/G-SHOCK 2500 · exact variant and Module 5757/);assert.ok(h.body.textContent.includes(String(jpy)));assert.ok(h.body.textContent.includes(String(usd)));assert.ok(h.body.textContent.includes(String(weight)));const section=h.body.querySelector('.series2500-detail'),buttons=section.querySelectorAll('.series2500-variant');assert.equal(buttons.length,9);buttons.at(-1).click();assert.equal(h.body.querySelector('h2').textContent,'GMC-2500D-1A2')}
});

test('bounded update is immutable and idempotent, retains verified facts and earlier evidence, and omits zero eligible identifiers',()=>{
 const verified={value:999,status:'verified',sources:[]},catalog={models:{'GMC-2500D-1A2':{id:'GMC-2500D-1A2',specs:{weight_g:structuredClone(verified)}}},modules:{}},index={schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}},report={index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0};const before=structuredClone(catalog),p=applySeries2500(catalog,index,report);validateSearchIndex(p.index,p.catalog);assert.deepEqual(catalog,before);assert.deepEqual(p.catalog.models['GMC-2500D-1A2'].specs.weight_g,verified);assert.ok(p.report.series2500_update.superseded_or_retained.some(r=>r.id==='GMC-2500D-1A2'&&r.field==='weight_g'&&r.retained_verified));const twice=applySeries2500(p.catalog,p.index,p.report);assert.equal(twice.index.records.length,p.index.records.length);assert.equal(twice.report.total_imported_identifiers,p.report.total_imported_identifiers);assert.equal(twice.report.missing_model_count,0);for(const id of series2500.watch_identifiers)assert.ok(twice.index.records.some(r=>r.id===id&&r.category==='watch'),id);
});

test('family-only 2500 references explain their own letters without borrowing a watch color or regional ending',()=>{
 const families=[
  ['GAC-2500',['G','A','C','2500'],['GAC-2500-1A','GAC-2500-3A','GAC-2500-7A','GAC-2500-9A']],
  ['GMC-2500',['G','M','C','2500'],['GMC-2500-1A','GMC-2500-1A8','GMC-2500G-9A','GMC-2500D-1A','GMC-2500D-1A2']],
  ['GMC-2500D',['G','M','C','2500','D'],['GMC-2500D-1A','GMC-2500D-1A2']],
  ['GMC-2500G',['G','M','C','2500','G'],['GMC-2500G-9A']]
 ];
 for(const [family,tokens,variants]of families)for(const query of [family,family.replaceAll('-','').toLowerCase()])for(const catalog of [c,null]){
  const result=decodeModel(query,catalog);assert.equal(result.familyOnly,true,query);assert.ok(!result.prefixOnly,'A numeric family is separate from a bare prefix');assert.equal(result.prefix,family.startsWith('GAC')?'GAC':'GMC');assert.equal(result.normalized,family);assert.equal(result.exact,null,'Family lookup must not select one arbitrary watch');assert.deepEqual(result.segments.map(s=>s.token),tokens);assert.deepEqual(result.familyVariants.slice().sort(),variants.slice().sort());assert.equal(result.moduleAssociation.module_id,'5757');assert.ok(!result.segments.some(s=>['variant','order','market'].includes(s.type)),'Base-family result must not borrow color, trim or JF');assert.ok(!result.familyVariants.some(id=>id.endsWith('JF')),'Regional aliases do not inflate a family selector');
 }
});

test('real prefix renderer shows family chips, relevant selectable watches and source headers without undefined pages',async()=>{
 const hasId=(button,id)=>new RegExp('(?:^|\\s)'+id+'(?:\\s|$)').test(button.textContent);const h=await createDetailHarness(c,i),families=[['GAC-2500',['G','A','C','2500'],expected.filter(([id])=>id.startsWith('GAC')).map(([id])=>id)],['GMC-2500',['G','M','C','2500'],expected.filter(([id])=>id.startsWith('GMC')).map(([id])=>id)],['GMC-2500D',['G','M','C','2500','D'],['GMC-2500D-1A','GMC-2500D-1A2']],['GMC-2500G',['G','M','C','2500','G'],['GMC-2500G-9A']]];
 for(const [family,tokens,variants]of families){h.query(family);h.render();const root=h.roots.get('#prefix-result');assert.equal(root.hidden,false);assert.doesNotMatch(root.textContent,/undefined/i);assert.deepEqual(root.querySelectorAll('.decode-chip').map(chip=>chip.textContent),tokens);assert.doesNotMatch(root.textContent,/This exact model is not yet/,'A known family must provide its watches instead of a missing-model message');const buttons=root.querySelectorAll('button').filter(button=>variants.some(id=>hasId(button,id)));assert.equal(buttons.length,variants.length);
  for(const id of variants){const button=buttons.find(item=>hasId(item,id));assert.ok(button,id);h.dialog.close();button.click();assert.ok(h.dialog.open,id);assert.equal(h.body.querySelector('h2').textContent,id)}
 }
 for(const [id]of expected){h.query(id);h.render();const root=h.roots.get('#prefix-result');assert.doesNotMatch(root.textContent,/page\s+undefined/i,id);const contexts=root.querySelectorAll('.guide-context');assert.ok(contexts.length,id);for(const box of contexts){const header=box.querySelector('h4');assert.ok(header?.textContent.trim(),id);assert.doesNotMatch(header.textContent,/undefined|null/i,id)}}
});
