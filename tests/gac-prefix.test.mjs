import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {decodeModel} from '../web/decoder.mjs';
import {validateMaster,mergeMasterReferences} from '../web/master-research.mjs';
import {validateReferences} from '../web/model-references.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url)));
const catalog=read('../data/catalog.json'),index=read('../data/search-index.json');
const references=validateReferences(mergeMasterReferences(read('../data/model-references.json'),validateMaster(read('../research/casio-master-research-2026-11-16.json'))));
const inventory=index.records.filter(row=>row.id.startsWith('GAC-'));
const compact=s=>s.toUpperCase().replace(/[^A-Z0-9]/g,'');
function assertExplained(result,input){assert.equal(result.prefix,'GAC',input);assert.deepEqual(result.segments.slice(0,3).map(s=>s.token),['G','A','C'],input);assert.match(result.segments[1].description,/analog/i);assert.match(result.segments[2].description,/chronograph/i);for(const part of result.segments.slice(1,3))assert.match(part.status+' '+part.description,/infer|interpretation/i,input);assert.equal(result.segments.map(s=>compact(s.token)).join(''),compact(input),input)}

test('all registered GAC references receive the same qualified letter explanations after guide precedence',()=>{
 assert.ok(inventory.length>=23);const categories=new Map(inventory.map(row=>[row.id,row.category]));
 for(const row of inventory)for(const query of [row.id,row.id.replaceAll('-',''),row.id.replace(/^GAC-/,'GAC'),row.id.toLowerCase().replaceAll('-', ' – ')]){
  const result=decodeModel(query,catalog,references);assertExplained(result,query);assert.equal(result.normalized,row.id,'Exact known reference boundaries are restored: '+query);
  if(!row.id.startsWith('GAC-2500')){assert.notEqual(result.moduleAssociation?.module_id,'5757',row.id);assert.ok(!result.exact?.specs?.series2500_evidence,'Earlier GAC must not borrow a 2500 watch record');assert.doesNotMatch(result.segments.slice(0,3).map(s=>s.description).join(' '),/GAC-2500 chronograph family reported/)}
 }
 assert.deepEqual(new Map(inventory.map(row=>[row.id,row.category])),categories,'Decoder interpretation must not promote uncertain identifiers');
});

test('bare and numeric GAC family input has no invented variant, regional ending or 2500 specifications',()=>{
 for(const query of ['GAC','GAC-100','GAC100','GAC-110','GAC110','GAC-1000','GAC1000']){
  const result=decodeModel(query,catalog,references);assertExplained(result,query);assert.ok(!result.exact,query);assert.ok(!result.segments.some(s=>['variant','order','market'].includes(s.type)),query);assert.equal(result.moduleAssociation,undefined,query);assert.ok(!result.familyVariants?.some(id=>id.startsWith('GAC-2500')),query);
  if(compact(query)!=='GAC')assert.equal(result.normalized,'GAC-'+compact(query).slice(3));const withoutData=decodeModel(query);assertExplained(withoutData,query);assert.ok(!withoutData.exact);assert.equal(withoutData.moduleAssociation,undefined);
 }
 const before=Object.keys(catalog.models);for(const query of ['GAC-1000-1A','GAC10001A','GAC1000A1']){const result=decodeModel(query,catalog,references);assertExplained(result,query);assert.ok(!result.exact);assert.equal(result.moduleAssociation,undefined);if(!query.includes('-'))assert.equal(result.normalized,query,'Do not guess compact color/series boundaries for an unknown watch')}
 assert.deepEqual(Object.keys(catalog.models),before);assert.ok(!index.records.some(row=>row.id==='GAC-1000'));
});

test('older suffixes, observed regional references and OCR readings retain raw identity and uncertainty',()=>{
 for(const id of ['GAC-100AC-2A','GAC-100BR-1A','GAC-100GW-7A','GAC-100RG-7A','GAC-110-6AJF']){const result=decodeModel(id.replaceAll('-',''),catalog,references);assertExplained(result,id);assert.equal(result.normalized,id);assert.equal(result.moduleAssociation,undefined);assert.equal(result.segments.some(s=>s.token==='JF'),id.endsWith('JF'))}
 const ocr='GAC-1OOGW-7AJF';const result=decodeModel(ocr.replaceAll('-',''),catalog,references);assertExplained(result,ocr);assert.equal(result.normalized,ocr);assert.equal(index.records.find(row=>row.id===ocr).category,'uncertain');assert.equal(compact(result.normalized).includes('1OO'),true,'Letter O is retained, not silently converted to numeric zero');assert.equal(result.moduleAssociation,undefined);
 for(const id of ['GAC-100-1A2JF','GAC-100-BAJF','GAC-100AC-2AJF','GAC-100RG-7AJF','GAC-110-1AJF','GAC-110-6AJF'])assert.equal(index.records.find(row=>row.id===id).category,'uncertain',id);
});

test('historical-catalog and clock early returns keep their own scope instead of receiving modern GAC explanations',()=>{
 const historical={models:{'GAC-1000-1A':{id:'GAC-1000-1A',specs:{catalog_year:{value:1985}}}},modules:{}};const history=decodeModel('GAC-1000-1A',historical,references);assert.equal(history.historicalReference,true);assert.equal(history.segments[0].token,'GAC');assert.ok(!history.segments.some(s=>s.token==='A'||s.token==='C'));
 const clocks={models:{'GAC-1000-1A':{id:'GAC-1000-1A',specs:{reference_scope:{value:'2011_clock_index'}}}},modules:{}};const clock=decodeModel('GAC-1000-1A',clocks,references);assert.equal(clock.family,'2011 CLOCK INDEX');assert.equal(clock.segments[0].token,'GAC');assert.ok(!clock.segments.some(s=>s.token==='A'||s.token==='C'));
});

test('real prefix cards show general GAC explanations for earlier families and known compact references',async()=>{
 const h=await createDetailHarness(catalog,index);h.query('GAC-1000');h.render();assert.deepEqual(h.roots.get('#prefix-result').querySelectorAll('.decode-chip').slice(0,3).map(chip=>chip.textContent),['G','A','C'],'Prefix explanations work before optional research references load');h.context.gacTestReferences=references;vm.runInContext('references=gacTestReferences',h.context);
 for(const query of ['GAC','GAC-100','GAC-110','GAC-1000','GAC1000','GAC-100-1A','GAC100AC2A','GAC1106AJF']){h.query(query);h.render();const root=h.roots.get('#prefix-result');assert.equal(root.hidden,false,query);assert.deepEqual(root.querySelectorAll('.decode-chip').slice(0,3).map(chip=>chip.textContent),['G','A','C'],query);assert.match(root.textContent,/analog/i);assert.match(root.textContent,/chronograph/i);assert.match(root.textContent,/infer|interpretation/i);assert.doesNotMatch(root.textContent,/GAC-2500 chronograph family reported|page\s+undefined/i);assert.ok(!root.querySelectorAll('.decode-chip').some(chip=>chip.textContent==='JF')||compact(query).endsWith('JF'))}
});
