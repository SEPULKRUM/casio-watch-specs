import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {mnt,applyMnt,canonicalMntReference,normalizeMntInput,mntRecord,decodeMnt} from '../web/mnt.mjs';
import {decodeModel} from '../web/decoder.mjs';
import {searchUnified,validateSearchIndex} from '../web/unified-search.mjs';
import {regionalGroupFor,regionalModelSummary} from '../web/regional-models.mjs';
import {master2026} from '../web/master-2026-data.mjs';
import {officialCasioForModel} from '../web/official-casio-links.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';

const read=path=>JSON.parse(fs.readFileSync(new URL(path,import.meta.url)));
const catalog=read('../data/catalog.json'),index=read('../data/search-index.json');
const configurations=[
 ['DW-5600MNT-1','DW-5600MNT-1JR',['DW','5600','MNT','1']],
 ['DW-5600MNT-8','DW-5600MNT-8JR',['DW','5600','MNT','8']],
 ['AW-500MNT-1A','AW-500MNT-1AJR',['AW','500','MNT','1A']],
 ['AW-500MNT-8A','AW-500MNT-8AJR',['AW','500','MNT','8A']],
];
const forms=id=>[id,id.toLowerCase(),id.replaceAll('-',''),id.replaceAll('-','').toLowerCase()];
const rowFor=id=>mnt.variants.find(row=>row.model===id);
const within=(node,ancestor)=>{for(let current=node;current;current=current.parent)if(current===ancestor)return true;return false};
const emptyIndex=()=>({schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}});
const emptyReport=()=>({index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0});

test('four historical watches retain every full, JR, lower-case and compact spelling',()=>{
 assert.deepEqual(mnt.variants.map(row=>row.model).sort(),configurations.map(([base])=>base).sort());
 assert.equal(mnt.watch_identifiers.length,8);assert.equal(new Set(mnt.watch_identifiers).size,8);
 const groups=new Set();
 for(const [base,japan,tokens] of configurations){
  const row=rowFor(base);assert.ok(row,base);assert.equal(row.japan_reference,japan);
  for(const reference of [base,japan])for(const query of forms(reference)){
   assert.equal(canonicalMntReference(query),base,query);assert.equal(normalizeMntInput(query),reference,query);
   assert.equal(mntRecord(query),row,query);
   const decoded=decodeModel(query,catalog),scoped=decodeMnt(query,catalog);
   assert.equal(decoded.normalized,reference,query);assert.equal(scoped.normalized,reference,query);
   assert.equal(decoded.canonicalModel,base,query);
   assert.deepEqual(decoded.segments.map(part=>part.token),[...tokens,...(reference===japan?['JR']:[])],query);
   assert.equal(decoded.segments.map(part=>part.token).join(''),reference.replaceAll('-',''),query);
   const found=searchUnified(index,catalog,{query,groupRegional:true});
   assert.equal(found.total,1,query);assert.ok(found.records[0].regional_ids.includes(reference),query);
   assert.equal(regionalGroupFor(index,catalog,reference).key,regionalGroupFor(index,catalog,base).key,query);
  }
  groups.add(regionalGroupFor(index,catalog,base).key);
 }
 assert.equal(groups.size,4,'JR spellings are aliases; different color configurations remain separate watches');
 for(const id of mnt.watch_identifiers)assert.ok(index.records.some(row=>row.id===id&&row.category==='watch'),id);
});

test('MNT collection search remains separate from the four 2026 Monotone Mix watches',()=>{
 const expected=configurations.map(([base])=>regionalGroupFor(index,catalog,base).key).sort();
 for(const query of ['MNT','MUSIC NIGHT TOKYO']){
  const found=searchUnified(index,catalog,{query,groupRegional:true});assert.equal(found.total,4,query);
  assert.deepEqual(found.records.map(row=>regionalGroupFor(index,catalog,row.id).key).sort(),expected,query);
 }
 const mtm=searchUnified(index,catalog,{query:'MONOTONE MIX',groupRegional:true});assert.equal(mtm.total,4);
 assert.ok(mtm.records.every(row=>!row.regional_ids.some(id=>mnt.watch_identifiers.includes(id))));
 for(const [base] of configurations){
  const edition=decodeModel(base,catalog).segments.find(part=>part.token==='MNT');assert.ok(edition);
  assert.match(edition.description,/Music Night Tokyo/i);assert.match(edition.description,/interpret|not.*official|not.*published/i);
  assert.doesNotMatch(edition.description,/Monotone Mix/i);
 }
});

test('unknown neighboring MNT references inherit neither collection-specific decoding nor a module',()=>{
 for(const id of ['DW-5600MNT-9','DW-5600MNT-8A','DW-5600MNT-8AJR','AW-500MNT-1','AW-500MNT-9A','AW-500MNT-8AJF']){
  assert.equal(mntRecord(id),null,id);assert.equal(decodeMnt(id,catalog),null,id);
  assert.equal(decodeModel(id,catalog).moduleAssociation,undefined,id);
  assert.ok(!mnt.watch_identifiers.includes(id),id);
 }
});

test('single-module associations require exact archived product proof and never follow a combined guide alone',()=>{
 for(const [base] of configurations){
  const row=rowFor(base),association=row.module_association,module=base.startsWith('DW-')?'3229':'5416';
  assert.equal(association.status,'individually_confirmed',base);assert.equal(association.module_number,module,base);
  assert.equal(association.proof_kind,'exact_archived_product_metadata',base);
  assert.ok(association.proof_source_ids.length,base);
  for(const sourceId of association.proof_source_ids){
   const source=mnt.sources[sourceId];assert.ok(source,sourceId);
   assert.equal(source.kind,'product',sourceId);assert.equal(source.observed_module_number,module,sourceId);
   assert.ok([base,row.japan_reference].includes(source.observed_model_reference),sourceId);
   assert.match(source.original_url,new RegExp('/product\\.'+base+'/'),sourceId);
   assert.match(source.archive_timestamp,/^\d{14}$/,sourceId);assert.match(source.snapshot_sha256,/^[a-f0-9]{64}$/,sourceId);
  }
  for(const reference of [base,...row.aliases])assert.equal(decodeModel(reference,catalog).moduleAssociation?.module_id,module,reference);
 }
 const row=rowFor('DW-5600MNT-1'),association=structuredClone(row.module_association);
 try{
  row.module_association={...association,proof_kind:'combined_guide_only',proof_source_ids:[]};
  assert.equal(decodeMnt(row.model,catalog).moduleAssociation,undefined,'A combined 3229/3421/3489 guide cannot choose its fitted module');
  row.module_association={...association};delete row.module_association.proof_kind;
  assert.equal(decodeMnt(row.model,catalog).moduleAssociation,undefined,'A module number without independent proof must remain unconfirmed');
 }finally{row.module_association=association}
 const proofSources=association.proof_source_ids.map(id=>mnt.sources[id]),sourceBackups=proofSources.map(source=>structuredClone(source));
 for(const scenario of ['missing_archive_timestamp','missing_snapshot_checksum','different_exact_model']){
  try{
   for(const source of proofSources){
    if(scenario==='missing_archive_timestamp')delete source.archive_timestamp;
    if(scenario==='missing_snapshot_checksum')delete source.snapshot_sha256;
    if(scenario==='different_exact_model')source.observed_model_reference='DW-5600MNT-9';
   }
   assert.equal(decodeMnt(row.model,catalog).moduleAssociation,undefined,scenario);
  }finally{
   for(const [n,source] of proofSources.entries()){for(const key of Object.keys(source))delete source[key];Object.assign(source,sourceBackups[n])}
  }
 }
});

test('the 2021 collection adds no identity to the cumulative 2026 release master',()=>{
 const wsModels=['WS-1900H-1AV','WS-1900H-2AV','WS-1900H-3AV'];
 assert.equal(master2026.current_identifiers.length,237);
 assert.equal(master2026.current_identifiers.filter(id=>!wsModels.includes(id)).length,234);
 assert.ok(mnt.watch_identifiers.every(id=>!master2026.current_identifiers.includes(id)));
 for(const row of mnt.variants){assert.equal(row.japan_market_release_month,'2021-06');assert.match(row.release_classification,/historical|2021/i)}
});

test('bounded overlay is immutable, idempotent and retains all eight eligible references',()=>{
 const originalCatalog={models:{},modules:{}},originalIndex=emptyIndex(),originalReport=emptyReport();
 const once=applyMnt(originalCatalog,originalIndex,originalReport);validateSearchIndex(once.index,once.catalog);
 assert.deepEqual(originalCatalog,{models:{},modules:{}});assert.deepEqual(originalIndex,emptyIndex());assert.deepEqual(originalReport,emptyReport());
 assert.deepEqual(applyMnt(once.catalog,once.index,once.report),once);
 assert.equal(once.report.missing_model_count,0);assert.equal(regionalModelSummary(once.index,once.catalog).watch_groups,4);
 for(const id of mnt.watch_identifiers)assert.ok(once.index.records.some(row=>row.id===id&&row.category==='watch'),id);
});

test('older overlays preserve reviewed facts, material detail, module candidates, aliases and retained history',()=>{
 const base='AW-500MNT-1A',row=rowFor(base);
 const reviewed={value:777,status:'verified',sources:[{url:'https://www.casio.com/prior-exact-source'}]};
 const detail={value:'Earlier detailed resin case and bezel observation',status:'pending_review',sources:[]};
 const watchDetails={value:{display:'Earlier detailed analog-digital description',scope:'Prior exact-watch source observation'},status:'pending_review',sources:[]};
 const candidates={value:['9991','9992'],status:'pending_review',sources:[]};
 const aliases={value:['AW-500MNT-1AER'],status:'pending_review',sources:[]};
 const functionFact={value:{years_approx:99,condition:'Previously checked usage detail'},status:'verified',sources:[]};
 const functionDetail={value:{type:'EL backlight',afterglow:true,usage_note:'Earlier exact module usage detail'},status:'pending_review',sources:[]};
 const originalCatalog={models:{[base]:{id:base,specs:{weight_g:structuredClone(reviewed),case_material:structuredClone(detail),supplied_model_details:structuredClone(watchDetails),module_candidates:structuredClone(candidates),supplied_aliases:structuredClone(aliases)}},'UNRELATED-1':{id:'UNRELATED-1',specs:{weight_g:structuredClone(reviewed)}}},modules:{'5416':{id:'5416',specs:{battery_runtime:structuredClone(functionFact),illumination:structuredClone(functionDetail)}}}};
 const oldHistory={date:'2021-06-01',kind:'model',id:base,field:'case_material',retained_prior_detail:true,reason:'Earlier exact-source review retained'};
 const originalIndex=emptyIndex(),originalReport={...emptyReport(),mnt_update:{superseded_or_retained:[structuredClone(oldHistory)]}},before=structuredClone(originalCatalog),reportBefore=structuredClone(originalReport);
 const once=applyMnt(originalCatalog,originalIndex,originalReport),current=once.catalog.models[base].specs;
 assert.deepEqual(originalCatalog,before);assert.deepEqual(originalReport,reportBefore);assert.deepEqual(current.weight_g,reviewed);assert.deepEqual(current.case_material,detail);
 assert.deepEqual(current.supplied_model_details,watchDetails);
 assert.deepEqual(current.module_candidates,candidates);assert.equal(current.module_id,undefined);
 assert.deepEqual(current.supplied_aliases.value,[...aliases.value,...row.aliases]);
 assert.deepEqual(once.catalog.models['UNRELATED-1'],before.models['UNRELATED-1']);
 assert.deepEqual(once.catalog.modules['5416'].specs.battery_runtime,functionFact);
 assert.deepEqual(once.catalog.modules['5416'].specs.illumination,functionDetail);
 for(const id of [base,...row.aliases])assert.equal(decodeModel(id,once.catalog).moduleAssociation,undefined,id);
 const history=once.report.mnt_update.superseded_or_retained;
 assert.deepEqual(history[0],oldHistory);
 for(const [flag,field] of [['retained_verified','weight_g'],['retained_ambiguous','module_id'],['retained_prior_detail','case_material'],['retained_prior_detail','supplied_model_details']])assert.ok(history.some(event=>event[flag]&&event.id===base&&event.field===field),flag+' '+field);
 assert.ok(history.some(event=>event.field==='supplied_aliases'&&JSON.stringify(event.superseded_fact)===JSON.stringify(aliases)));
 assert.ok(history.some(event=>event.id==='5416'&&event.field==='illumination'&&event.retained_prior_detail));
 assert.deepEqual(applyMnt(once.catalog,once.index,once.report),once);
 for(const [id] of configurations){
  const legacy={models:{[id]:{id,module:'9999',specs:{}}},modules:{}},patched=applyMnt(legacy,emptyIndex(),emptyReport());
  assert.equal(patched.catalog.models[id].module,'9999',id);assert.equal(patched.catalog.models[id].specs.module_id,undefined,id);
  assert.equal(decodeModel(id,patched.catalog).moduleAssociation,undefined,id);
 }
});

test('actual detail dialogs open all aliases with official links and four variants inside closed bottom source notes',async()=>{
 const h=await createDetailHarness(catalog,index);
 for(const [base,japan] of configurations)for(const reference of [base,japan])for(const query of forms(reference)){
  h.open(query,false);assert.equal(h.dialog.open,true,query);assert.equal(h.body.querySelector('h2').textContent,base,query);
  const disclosures=h.body.querySelectorAll('.detail-source-notes');assert.equal(disclosures.length,1,query);
  const notes=disclosures[0];assert.equal(notes.tagName,'DETAILS');assert.equal(notes.open,false,query);assert.equal(h.body.children.at(-1),notes,query);
  assert.match(notes.querySelector('summary')?.textContent||'',/Source notes/i);
  const section=notes.querySelector('.mnt-detail');assert.ok(section,query);assert.ok(within(section,notes));
  assert.match(section.textContent,/Music Night Tokyo/i);assert.match(section.textContent,/2021-06|June 2021/i);
  assert.equal(section.querySelectorAll('.mnt-variant').length,4,query);
  const links=section.querySelectorAll('a').map(anchor=>anchor.href);
  assert.ok(links.some(url=>url?.includes('/product.'+base+'/')),query+' product');
  assert.ok(links.some(url=>url?.includes('/support.'+base+'/')),query+' support');
  assert.ok(links.some(url=>url?.includes('/manuals/watches/pdf/')),query+' operation guide');
  assert.match(officialCasioForModel(query)?.url||'',new RegExp('product\\.'+base+'/'),query);
  assert.doesNotMatch(h.body.textContent,/\bundefined\b|page\s+undefined|\[object Object\]/i,query);
 }
 const buttons=h.body.querySelector('.mnt-detail').querySelectorAll('.mnt-variant');
 for(const [n,button] of buttons.entries()){button.click();assert.equal(h.body.querySelector('h2').textContent,mnt.variants[n].model);assert.equal(h.body.querySelector('.detail-source-notes').open,false)}
});
