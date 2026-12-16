import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {module3525,applyModule3525,canonicalModule3525Reference,module3525Record,decodeModule3525} from '../web/module3525.mjs';
import {applyMaster2026} from '../web/master-2026.mjs';
import {decodeModel} from '../web/decoder.mjs';
import {searchUnified,validateSearchIndex} from '../web/unified-search.mjs';
import {regionalGroupFor,regionalModelSummary} from '../web/regional-models.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';

const read=path=>JSON.parse(fs.readFileSync(new URL(path,import.meta.url)));
const catalog=read('../data/catalog.json'),index=read('../data/search-index.json');
const configurations=[
 ['DW-5600UE-1','DW-5600UE-1JF',['DW','5600','UE','1','JF']],
 ['DW-5600MTM-8','DW-5600MTM-8JF',['DW','5600','MTM','8','JF']],
 ['DWE-5600MTM-8','DWE-5600MTM-8JF',['DWE','5600','MTM','8','JF']],
 ['DW-5600UBB-1','DW-5600UBB-1JF',['DW','5600','UBB','1','JF']],
 ['DW-5600BCE-1','DW-5600BCE-1JF',['DW','5600','BCE','1','JF']],
 ['DW-5600RW-1','DW-5600RW-1JF',['DW','5600','RW','1','JF']],
 ['DW-5600RGM-1','DW-5600RGM-1JR',['DW','5600','RGM','1','JR']],
 ['DW-5600MNC-1','DW-5600MNC-1JF',['DW','5600','MNC','1','JF']],
 ['DW-5610UU-8','DW-5610UU-8JF',['DW','5610','UU','8','JF']],
 ['DW-5750UE-1','DW-5750UE-1JF',['DW','5750','UE','1','JF']],
 ['GM-5600U-1','GM-5600U-1JF',['GM','5600','U','1','JF']],
 ['GM-5600UB-1','GM-5600UB-1JF',['GM','5600','UB','1','JF']],
 ['DWE-5657RE-1','DWE-5657RE-1JR',['DWE','5657','RE','1','JR']],
];
const rowFor=base=>module3525.variants.find(row=>row.model_base===base);
const within=(node,ancestor)=>{for(let current=node;current;current=current.parent)if(current===ancestor)return true;return false};
const sectionFor=(root,heading)=>{
 const title=root.querySelectorAll('h3').find(node=>node.textContent===heading);
 assert.ok(title,heading+' must remain available');
 return title.parent;
};

test('13 exact physical configurations preserve complete Japanese, base and compact tokens',()=>{
 assert.equal(module3525.variants.length,13);
 assert.equal(new Set(module3525.variants.map(row=>row.model_base)).size,13);
 const groups=new Set();
 for(const [base,japan,tokens] of configurations){
  const row=rowFor(base);assert.ok(row,base);assert.equal(row.japan_reference,japan);
  assert.equal(row.module_association.status,'individually_confirmed',base);
  for(const reference of [base,japan]){
   const expected=reference===japan?tokens:tokens.slice(0,-1);
   assert.equal(canonicalModule3525Reference(reference),row.model);
   assert.equal(module3525Record(reference),row);
   for(const query of [reference,reference.replaceAll('-','')]){
    const decoded=decodeModel(query,catalog),scoped=decodeModule3525(query,catalog);
    assert.equal(decoded.normalized,reference,query);assert.equal(scoped.normalized,reference,query);
    assert.deepEqual(decoded.segments.map(segment=>segment.token),expected,query);
    assert.equal(decoded.segments.map(segment=>segment.token).join(''),query.replaceAll('-',''));
    assert.equal(decoded.moduleAssociation.module_id,'3525',query);
    assert.equal(canonicalModule3525Reference(query),row.model);
    const found=searchUnified(index,catalog,{query,groupRegional:true});
    assert.equal(found.total,1,query);
    assert.ok(found.records[0].regional_ids.includes(reference),reference);
   }
  }
  const group=regionalGroupFor(index,catalog,base);assert.ok(group,base);
  assert.equal(group.key,regionalGroupFor(index,catalog,japan).key,base);
  groups.add(group.key);
 }
 assert.equal(groups.size,13,'JF/JR endings must not create additional physical configurations');
});

test('similar unregistered references receive no inferred Module 3525 association',()=>{
 for(const id of ['DW-5600ZZ-1','DW-5600UE-9JF','DW-5900MTM-8JF','DW-6900MTM-8JF','GM-5600-1','DWE-5657RE-9JR']){
  assert.equal(module3525Record(id),null,id);
  assert.equal(decodeModule3525(id,catalog),null,id);
  assert.notEqual(decodeModel(id,catalog).moduleAssociation?.module_id,'3525',id);
  assert.ok(!module3525.watch_identifiers.includes(id),id);
 }
});

test('the exact Remaster Black anniversary keeps its earlier edition evidence through all reference forms',()=>{
 for(const reference of ['DWE-5657RE-1','DWE-5657RE-1JR'])for(const query of [reference,reference.replaceAll('-','')]){
  const decoded=decodeModel(query,catalog);
  assert.ok(decoded.editionNotes?.length,query);
  assert.match(JSON.stringify(decoded.editionNotes),/remaster black/i,query);
  assert.deepEqual(decoded.segments.map(segment=>segment.token),['DWE','5657','RE','1',...(reference.endsWith('JR')?['JR']:[])]);
  assert.equal(decoded.moduleAssociation.module_id,'3525');
 }
 assert.doesNotMatch(JSON.stringify(decodeModel('DWE-5657RE-9JR',catalog).editionNotes||[]),/remaster black/i);
});

test('letter interpretations remain scoped and DWE is preserved as a complete prefix',()=>{
 for(const id of ['DWE-5600MTM-8JF','DWE-5657RE-1JR']){
  const prefix=decodeModel(id,catalog).segments[0];
  assert.equal(prefix.token,'DWE');
  assert.match(prefix.description+' '+prefix.status,/user.supplied|SEPULKRUM|interpret/i);
 }
 for(const [id,token] of [['DW-5600BCE-1JF','BCE'],['DW-5600UBB-1JF','UBB'],['DW-5600RGM-1JR','RGM'],['DWE-5657RE-1JR','RE']]){
  const suffix=decodeModel(id,catalog).segments.find(segment=>segment.token===token);
  assert.ok(suffix,id);
  assert.match(suffix.description+' '+suffix.status,/unverified|not.*published|no.*expansion|not.*official|interpretation/i,id);
 }
});

test('published module functions keep the 24-hour stopwatch transition and separate exact watch construction',()=>{
 const functions=catalog.modules['3525'].specs;
 assert.equal(functions.battery_cell.value,'CR2016');assert.equal(functions.battery_runtime.value.years_approx,5);
 assert.equal(functions.stopwatch.value.resolution_seconds_first_hour,.01);
 assert.equal(functions.stopwatch.value.resolution_seconds_after_first_hour,1);
 assert.equal(functions.stopwatch.value.measuring_capacity,'23:59:59');
 assert.equal(functions.stopwatch.value.capacity_hours,24);
 assert.equal(functions.timer.value.range_hours,24);assert.equal(functions.timer.value.auto_repeat,true);
 for(const field of ['dimensions_mm','weight_g','case_material','band_material','glass','display_polarity','water_resistance_rating','water_resistance_m','water_resistance_bar'])assert.equal(functions[field],undefined,field);
 const dw=catalog.models[rowFor('DW-5600MTM-8').model].specs,dwe=catalog.models[rowFor('DWE-5600MTM-8').model].specs;
 assert.equal(dw.weight_g.value,58);assert.equal(dwe.weight_g.value,94);
 assert.equal(dw.dimensions_mm.value.width,42.8);assert.equal(dwe.dimensions_mm.value.width,43.8);
 assert.match(dwe.case_material.value,/carbon/i);
 assert.doesNotMatch(dw.case_material.value,/carbon/i);
 const remaster=catalog.models[rowFor('DWE-5657RE-1').model].specs;
 assert.equal(remaster.weight_g.value,58);assert.match(remaster.case_material.value,/bio.based resin/i);
 for(const field of ['stopwatch','timer','battery_cell','battery_runtime'])assert.equal(remaster[field],undefined,field);
});

test('bounded runtime overlay is immutable, idempotent and keeps every regional identifier searchable',()=>{
 const originalCatalog={models:{},modules:{}},originalIndex={schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}};
 const originalReport={index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0};
 const once=applyModule3525(originalCatalog,originalIndex,originalReport);
 validateSearchIndex(once.index,once.catalog);
 const twice=applyModule3525(once.catalog,once.index,once.report);
 assert.deepEqual(twice,once);
 assert.deepEqual(originalCatalog,{models:{},modules:{}});assert.equal(originalIndex.records.length,0);
 assert.equal(twice.report.missing_model_count,0);
 for(const id of module3525.watch_identifiers)assert.ok(twice.index.records.some(row=>row.id===id&&row.category==='watch'),id);
 assert.equal(regionalModelSummary(twice.index,twice.catalog).watch_groups,13);
});

test('runtime retains verified watch facts, ambiguous modules, detailed materials and the union of aliases',()=>{
 const row=rowFor('DW-5600UE-1'),verified={value:777,status:'verified',sources:[{url:'https://www.casio.com/prior-exact-source'}]};
 const candidates={value:['9991','9992'],status:'pending_review',sources:[]},aliases={value:['DW-5600UE-1ER'],status:'pending_review',sources:[]};
 const detail={value:'Earlier exact-model material detail',status:'pending_review',sources:[]};
 const originalCatalog={models:{[row.model]:{id:row.model,specs:{weight_g:structuredClone(verified),module_candidates:structuredClone(candidates),supplied_aliases:structuredClone(aliases),case_material:structuredClone(detail)}},'DWE-5600MTM-8':{id:'DWE-5600MTM-8',module:'9999',specs:{}}},modules:{}};
 const originalIndex={schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}},originalReport={index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0};
 const once=applyModule3525(originalCatalog,originalIndex,originalReport),current=once.catalog.models[row.model].specs;
 assert.deepEqual(current.weight_g,verified);assert.deepEqual(current.module_candidates,candidates);assert.equal(current.module_id,undefined);
 assert.deepEqual(current.case_material,detail);
 assert.deepEqual(current.supplied_aliases.value,[...aliases.value,...row.aliases]);
 assert.equal(once.catalog.models['DWE-5600MTM-8'].module,'9999');assert.equal(once.catalog.models['DWE-5600MTM-8'].specs.module_id,undefined);
 for(const id of [row.model,...row.aliases])assert.equal(decodeModel(id,once.catalog).moduleAssociation,undefined,id);
 const history=once.report.module3525_update.superseded_or_retained;
 for(const [flag,field] of [['retained_verified','weight_g'],['retained_ambiguous','module_id'],['retained_prior_detail','case_material']])assert.ok(history.some(event=>event[flag]&&event.id===row.model&&event.field===field),flag);
 assert.deepEqual(originalCatalog.models[row.model].specs.supplied_aliases,aliases);
 assert.deepEqual(applyModule3525(once.catalog,once.index,once.report),once);
});

test('the master overlay preserves module ambiguity before the Module 3525 overlay runs',()=>{
 for(const base of ['DW-5600MTM-8','DWE-5600MTM-8'])for(const scenario of ['candidates','legacy']){
  const row=rowFor(base),candidates={value:['3525','3229'],status:'pending_review',sources:[]};
  const model={id:row.model,specs:scenario==='candidates'?{module_candidates:structuredClone(candidates)}:{}};
  if(scenario==='legacy')model.module='3229';
  const originalCatalog={models:{[row.model]:model},modules:{}},before=structuredClone(originalCatalog);
  const originalIndex={schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}},originalReport={index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0};
  const master=applyMaster2026(originalCatalog,originalIndex,originalReport);
  const updated=applyModule3525(master.catalog,master.index,master.report);
  for(const [label,result] of [['master',master],['module',updated]]){
   const retained=result.catalog.models[row.model];
   assert.equal(retained.specs.module_id,undefined,base+' '+scenario+' '+label);
   if(scenario==='candidates')assert.deepEqual(retained.specs.module_candidates,candidates);
   else assert.equal(retained.module,'3229');
   const history=result.report[label==='master'?'master_2026_corrections':'module3525_update'].superseded_or_retained;
   assert.ok(history.some(event=>event.id===row.model&&event.field==='module_id'&&event.retained_ambiguous),base+' '+scenario+' '+label);
   for(const reference of [row.model,...row.aliases])assert.equal(decodeModel(reference,result.catalog).moduleAssociation,undefined,reference+' '+scenario+' '+label);
  }
  assert.deepEqual(originalCatalog,before);
 }
});

test('official module functions stay visible while source research and all variants remain collapsed',async()=>{
 const h=await createDetailHarness(catalog,index);
 for(const [base,japan] of configurations){
  const row=rowFor(base);h.open(japan.replaceAll('-',''),false);
  assert.equal(h.dialog.open,true);assert.equal(h.body.querySelector('h2').textContent,row.model);
  const notes=h.body.querySelectorAll('.detail-source-notes');assert.equal(notes.length,1);
  assert.equal(notes[0].open,false);assert.equal(h.body.children.at(-1),notes[0]);
  const functions=sectionFor(h.body,'Module functions');assert.equal(within(functions,notes[0]),false);
  assert.match(functions.textContent,/3525/,base);
  const research=notes[0].querySelector('.module3525-detail');assert.ok(research,base);
  const variants=research.querySelectorAll('.module3525-variant');assert.equal(variants.length,13);
  const links=research.querySelectorAll('a').map(link=>link.href);
  assert.ok(links.includes(row.official_product_url),base+' product citation');
  assert.ok(links.includes(row.official_support_url),base+' support citation');
 }
 h.open('DW-5600UE-1',false);
 const target=h.body.querySelectorAll('.module3525-variant').find(button=>button.textContent.includes('DWE-5657RE-1'));
 assert.ok(target);target.click();assert.equal(h.body.querySelector('h2').textContent,rowFor('DWE-5657RE-1').model);
 assert.equal(h.body.querySelector('.detail-source-notes').open,false);
});
