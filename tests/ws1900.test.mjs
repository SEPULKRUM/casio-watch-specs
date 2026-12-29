import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {ws1900,applyWs1900,decodeWs1900,canonicalWs1900Reference,normalizeWs1900Input,ws1900Record} from '../web/ws1900.mjs';
import {applyStandardCaseInterpretations} from '../web/standard-case-interpretations.mjs';
import {decodeModel} from '../web/decoder.mjs';
import {searchUnified,validateSearchIndex} from '../web/unified-search.mjs';
import {regionalGroupFor,regionalModelSummary} from '../web/regional-models.mjs';
import {officialCasioForModel} from '../web/official-casio-links.mjs';
import {presentationFacts} from '../web/specification-display.mjs';
import {master2026} from '../web/master-2026-data.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';

const read=path=>JSON.parse(fs.readFileSync(new URL(path,import.meta.url)));
const catalog=read('../data/catalog.json'),index=read('../data/search-index.json');
if(!index.source_composition)index._sha256=createHash('sha256').update(fs.readFileSync(new URL('../data/search-index.json',import.meta.url))).digest('hex');
const models=['WS-1900H-1AV','WS-1900H-2AV','WS-1900H-3AV'];
const colors=['black','blue','green'];
const forms=id=>[id,id.toLowerCase(),id.replaceAll('-',''),id.replaceAll('-','').toLowerCase()];
const emptyIndex=()=>({schema_version:1,_sha256:'base',sources:[],records:[],counts:{watch:0}});
const emptyReport=()=>({index_sha256:'base',missing_model_count:0,distinct_individual_watch_identifiers:0,total_imported_identifiers:0});
const fact=(value,status='pending_review')=>({value,status,sources:[]});
const within=(node,ancestor)=>{for(let current=node;current;current=current.parent)if(current===ancestor)return true;return false};

test('three distinct Standard watches keep exact, compact and independently documented regional spellings',()=>{
 assert.deepEqual(ws1900.physical_model_ids.slice().sort(),models);
 assert.equal(ws1900.variants.length,3);
 const groups=new Set();
 for(const [n,base] of models.entries()){
  const row=ws1900Record(base);assert.ok(row,base);
  for(const reference of [base,...row.aliases])for(const query of forms(reference)){
   assert.equal(canonicalWs1900Reference(query),base,query);
   assert.equal(normalizeWs1900Input(query),reference,query);
   assert.equal(ws1900Record(query),row,query);
   const result=decodeModel(query,catalog),scoped=decodeWs1900(query,catalog);
   assert.equal(result.normalized,reference,query);assert.equal(scoped.normalized,reference,query);
   assert.equal(result.canonicalModel,base,query);assert.doesNotMatch(result.family,/G-SHOCK/i);
   const suffix=reference.slice(base.length);
   assert.deepEqual(result.segments.map(part=>part.token),['WS','1900','H',String(n+1),'A','V',...(suffix?[suffix]:[])],query);
   assert.equal(result.segments.map(part=>part.token).join(''),reference.replaceAll('-',''),query);
   const found=searchUnified(index,catalog,{query,groupRegional:true});
   assert.equal(found.total,1,query);assert.ok(found.records[0].regional_ids.includes(reference),query);
   assert.equal(regionalGroupFor(index,catalog,reference).key,regionalGroupFor(index,catalog,base).key,query);
   assert.ok(index.records.some(entry=>entry.id===reference&&entry.category==='watch'),reference);
  }
  groups.add(regionalGroupFor(index,catalog,base).key);
 }
 assert.equal(groups.size,3,'Colorways remain three physical watches');
 assert.equal(new Set(ws1900.watch_identifiers).size,ws1900.watch_identifiers.length);
 assert.equal(searchUnified(index,catalog,{query:'WS-1900H',groupRegional:true}).total,3);
});

test('letter readings retain owner interpretation labels while V keeps Casio’s published digital-dial meaning',()=>{
 for(const [n,base] of models.entries()){
  const result=decodeModel(base,catalog),part=token=>result.segments.find(item=>item.token===token);
  for(const token of ['WS','H','A'])assert.equal(part(token).status,'community_interpretation',base+' '+token);
  assert.match(part('WS').title+' '+part('WS').description,/Water Resistant Sports/i);
  assert.deepEqual(part('WS').letterReadings.map(reading=>reading.code),['W','S']);
  for(const reading of part('WS').letterReadings)assert.equal(reading.status,'community_interpretation');
  assert.match(JSON.stringify(part('WS').letterReadings[0]),/Water Resistant/i);
  assert.match(JSON.stringify(part('WS').letterReadings[1]),/Sports/i);
  assert.match(part('H').description,/resin case/i);
  assert.match(part('H').description,/provisional|interpretation/i);
  assert.doesNotMatch(part('H').description,/H (?:means|denotes|identifies) (?:a )?resin (?:band|strap)/i);
  assert.match(part('A').title+' '+part('A').description,/first.*(?:sub.?variant|trim)/i);
  assert.match(part('V').description,/digital.*dial|digital.*display/i);
  assert.match(part('V').description,/export.*interpret|interpret.*export/i);
  assert.match(part('V').source,/casiosupport\.zendesk\.com/);
  assert.equal(part('V').source,ws1900.sources.casio_model_guide_archive.url);
  assert.match(part('V').status,/official/);
  assert.match(part(String(n+1)).description,new RegExp(colors[n],'i'));
  assert.match(part('1900').description,/not.*(?:module|year)/i);
 }
 const h=decodeModel(models[0],catalog).segments.find(part=>part.token==='H');
 assert.doesNotMatch(h.description,/H (?:means|stands for) Houshi|(?:proven|confirmed) Japanese etymology/i);
});

test('a fitted 3598 association requires independent exact-product proof and never follows the old retailer claim alone',()=>{
 for(const base of models){
  const result=decodeModel(base,catalog),row=ws1900Record(base);
  assert.equal(result.moduleAssociation?.module_id,'3598',base);
  assert.equal(row.module_association.proof_kind,'exact_live_product_metadata');
  assert.equal(row.module_association.status,'pending_review');
  assert.equal(row.module_association.manual_url,null,'A support landing page does not establish guide contents');
  assert.match(JSON.stringify(row.original_module_claim),/secondary_reported_pending_casio_confirmation/);
 }
 const row=ws1900Record(models[0]),association=structuredClone(row.module_association);
 try{
  row.module_association={...association,primary_association_confirmed:false,proof_kind:'secondary_retailer_only',proof_source_ids:[]};
  assert.equal(decodeWs1900(row.model,catalog).moduleAssociation,undefined);
  row.module_association={...association,proof_source_ids:[]};
  assert.equal(decodeWs1900(row.model,catalog).moduleAssociation,undefined);
 }finally{row.module_association=association}
 for(const sourceId of association.proof_source_ids){
  const source=ws1900.sources[sourceId],before=structuredClone(source);
  try{
   source.observed_model_reference='WS-1900H-4AV';
   assert.equal(decodeWs1900(row.model,catalog).moduleAssociation,undefined,'A sibling product does not prove this fitted module');
  }finally{for(const key of Object.keys(source))delete source[key];Object.assign(source,before)}
 }
});

const contexts=[
 ['WS-1300H-1AV',['WS','1300','H','1','A','V']],
 ['WS-1400H-1AV',['WS','1400','H','1','A','V']],
 ['AE-1200WH-1AV',['AE','1200','W','H','1','A','V']],
 ['AE-1200WHD-1AV',['AE','1200','W','H','D','1','A','V']],
 ['W-89HB-5AV',['W','89','H','B','5','A','V']],
 ['W-89HL-2AV',['W','89','H','L','2','A','V']],
];
test('six construction examples separate the case H reading from D, B and L band readings',()=>{
 for(const [id,tokens] of contexts)for(const query of forms(id)){
  const result=decodeModel(query,catalog);assert.deepEqual(result.segments.map(part=>part.token),tokens,query);
  const h=result.segments.find(part=>part.token==='H');assert.equal(h.status,'community_interpretation',query);assert.match(h.description,/resin case/i);
 }
 for(const [id,token,meaning] of [['AE-1200WHD-1AV','D',/metal|stainless steel/i],['W-89HB-5AV','B',/nylon|cloth/i],['W-89HL-2AV','L',/leather/i]]){
  const band=decodeModel(id,catalog).segments.find(part=>part.token===token);
  assert.match(band.description,meaning,id);assert.match(band.status,/official/,id);
 }
 for(const id of ['AE-1200WH-1AV','AE-1200WHD-1AV']){
  const result=decodeModel(id,catalog),ae=result.segments.find(part=>part.token==='AE');
  assert.doesNotMatch(ae.description,/^analog-digital|AE (?:means|denotes|is) analog-digital/i);
  assert.match(JSON.stringify(result),/digital|LCD/i);
  assert.match(catalog.models[id].specs.case_material.value,/resin/i);
 }
 assert.match(catalog.models['AE-1200WHD-1AV'].specs.band_material.value,/stainless steel/i);
 assert.equal(catalog.models['W-89HB-5AV'].specs.water_resistance_m.value,50);
 assert.equal(catalog.models['W-89HL-2AV'].specs.case_material,undefined,'Case-family evidence is not an exact colorway construction verification');
 const running=decodeModel('WS-1400H-1AV',catalog);
 assert.match(JSON.stringify(running),/running|lap/i);
 assert.doesNotMatch(JSON.stringify(running.guideNotes||[]),/tide (?:data|graph) (?:is |are )?confirmed/i);
});

test('the two independently proved AE A/AV pairs share their watch while unrelated A spellings remain unresolved',()=>{
 for(const base of ['AE-1200WH-1AV','AE-1200WHD-1AV']){
  const row=ws1900Record(base);assert.equal(row.aliases.length,2,base);
  for(const alias of row.aliases)for(const query of forms(alias)){
   assert.equal(canonicalWs1900Reference(query),base,query);
   const found=searchUnified(index,catalog,{query,groupRegional:true});assert.equal(found.total,1,query);
   assert.ok(found.records[0].regional_ids.includes(base),query);assert.ok(found.records[0].regional_ids.includes(alias),query);
   assert.equal(regionalGroupFor(index,catalog,alias).key,regionalGroupFor(index,catalog,base).key,query);
  }
 }
 for(const id of ['WS-1300H-1A','WS-1400H-1A','W-89HB-5A','W-89HL-2A'])assert.equal(ws1900Record(id),null,id);
});

test('contextual H never leaks to unknown neighbors, H inside a family key or unrelated historical references',()=>{
 for(const id of ['WS-1900H-4AV','WS-1900H-1A','WS-1900H-1AVZZ','WS-1900H-2AVDF']){
  if(ws1900.watch_identifiers.includes(id))continue;
  assert.equal(ws1900Record(id),null,id);assert.equal(decodeWs1900(id,catalog),null,id);
 }
 for(const id of ['WS-9999H-1AV','AE-9999WH-1AV','W-89HB-6AV','GBD-H2000-1','GWF-H1000-1','H-101-1','DW-5000C-1A']){
  const result={normalized:id,prefix:id.split('-')[0],segments:[{token:'H',type:'series-suffix',status:'unverified',description:'Existing scoped meaning'}],guideNotes:[]};
  const before=structuredClone(result);
  assert.deepEqual(applyStandardCaseInterpretations(result,catalog),before,id);
 }
 const historical={models:{'WS-1300H-1AV':{id:'WS-1300H-1AV',specs:{catalog_year:fact(1985)}}},modules:{}};
 const history=decodeModel('WS-1300H-1AV',historical);
 assert.ok(!history.segments.some(part=>part.token==='H'&&part.status==='community_interpretation'),'Historical references retain their own interpretation scope');
 for(const [id,prefix] of [['GAC-2500-1A','GAC'],['GMC-2500-1A','GMC'],['DWE-5600MTM-8','DWE'],['GBX-100-1','GBX']])assert.equal(decodeModel(id,catalog).prefix,prefix,id);
 assert.equal(officialCasioForModel('WS-1900H-4AV').url,'https://www.casio.com/','An unknown color must not acquire a guessed official product URL');
});

test('bare WS-1900H family input lists the three variants without inventing a color or fitted module',()=>{
 for(const query of ['WS-1900H','WS1900H','ws1900h']){
  const result=decodeModel(query,catalog);
  assert.equal(result.familyOnly,true,query);
  assert.deepEqual(result.segments.map(part=>part.token),['WS','1900','H'],query);
  assert.deepEqual(result.familyVariants.slice().sort(),models,query);
  assert.ok(!result.exact,query);assert.equal(result.moduleAssociation,undefined,query);
  assert.ok(!models.includes(result.canonicalModel),'Family input must not acquire the first colorway identity');
 }
});

test('an exact conflicting case specification remains unchanged and the H discrepancy is visible',()=>{
 const id='WS-1300H-1AV',steel=fact('Stainless steel','verified');
 const custom={models:{[id]:{id,specs:{case_material:steel}}},modules:{}};
 const before=structuredClone(custom),result=decodeModel(id,custom);
 assert.deepEqual(custom,before);
 assert.deepEqual(result.exact.specs.case_material,steel);
 assert.match(JSON.stringify(result),/conflict|discrepanc|contradict/i);
 const resinWithoutH=decodeModel('F-91W-1',catalog);
 assert.match(resinWithoutH.exact.specs.case_material.value,/resin/i);
 assert.ok(!resinWithoutH.segments.some(part=>part.token==='H'),'H is not required for a valid resin-case watch');
 const comparable=decodeModel('W-800H-1AV',catalog);
 assert.match(comparable.segments.find(part=>part.token==='H')?.description||'',/resin case/i);
 assert.equal(comparable.segments.find(part=>part.token==='H')?.status,'community_interpretation');
});

test('main WS colorways flag exact case conflicts without replacing the recorded fact',()=>{
 for(const id of models){
  const steel=fact('Stainless steel','verified');
  const custom={models:{[id]:{id,specs:{case_material:steel}}},modules:{}},before=structuredClone(custom);
  for(const reference of [id,...ws1900Record(id).aliases]){
   const result=decodeModel(reference,custom),h=result.segments.find(part=>part.token==='H');
   assert.deepEqual(custom,before,reference);assert.deepEqual(result.exact.specs.case_material,steel,reference);
   assert.equal(h.caseConflict,true,reference);assert.match(h.description,/conflict.*Stainless steel/i,reference);
   assert.deepEqual(result.caseInterpretationConflict,{field:'case_material',actual:'Stainless steel',proposed:'Resin'},reference);
  }
 }
});

test('dynamic band-guide readings keep comparison materials separate from the current watch',()=>{
 for(const [letter,guide] of [['D',/Metal/],['B',/Nylon/],['L',/Leather/]]){
  const id='W-800H'+letter+'-1AV',model={id,specs:{case_material:fact('Resin','verified'),band_material:fact('Prior exact material','verified')}};
  const original={recognized:true,normalized:id,prefix:'W',exact:model,segments:[{token:'W',type:'prefix',description:'Existing W interpretation'}],guideNotes:[]};
  const before=structuredClone(original),result=applyStandardCaseInterpretations(original,{models:{[id]:model},modules:{}});
  const band=result.segments.find(part=>part.token===letter);
  assert.deepEqual(original,before,id);assert.deepEqual(result.exact.specs.band_material,model.specs.band_material,id);
  assert.match(band.description,guide,id);assert.match(band.description,/comparison/i,id);
  assert.doesNotMatch(band.description,/this exact (?:AE-1200WHD|W-89HB-5AV)|The exact case material remains unconfirmed/i,id);
 }
});

test('bounded overlays are immutable, idempotent and keep every old watch, module and source identifier',()=>{
 const sentinel={id:'EXISTING-1',specs:{weight_g:fact(777,'verified')}},module={id:'9999',specs:{battery_cell:fact('Prior cell','verified')}};
 const originalCatalog={models:{'EXISTING-1':sentinel},modules:{'9999':module}};
 const originalIndex={...emptyIndex(),sources:[{path:'prior-source',sha256:'prior'}],records:[{id:sentinel.id,category:'watch',catalog_id:sentinel.id,module_ids:[],origins:[[0,'/existing']],has_specifications:true}],counts:{all_records:1,watch:1}};
 const originalReport={...emptyReport(),distinct_individual_watch_identifiers:1,total_imported_identifiers:1};
 const before=structuredClone(originalCatalog),indexBefore=structuredClone(originalIndex),reportBefore=structuredClone(originalReport);
 const once=applyWs1900(originalCatalog,originalIndex,originalReport);
 assert.deepEqual(originalCatalog,before);assert.deepEqual(originalIndex,indexBefore);assert.deepEqual(originalReport,reportBefore);
 assert.deepEqual(once.catalog.models['EXISTING-1'],sentinel);assert.deepEqual(once.catalog.modules['9999'],module);
 assert.deepEqual(applyWs1900(once.catalog,once.index,once.report),once);
 validateSearchIndex(once.index,once.catalog);assert.equal(once.report.missing_model_count,0);
 for(const id of ws1900.watch_identifiers)assert.ok(once.index.records.some(row=>row.id===id&&row.category==='watch'),id);
 assert.ok(regionalModelSummary(once.index,once.catalog).watch_groups>=3);
 const merged=applyWs1900(catalog,index,read('../data/reconciliation-report.json'));
 for(const id of Object.keys(catalog.models))assert.ok(merged.catalog.models[id],id);
 for(const id of Object.keys(catalog.modules))assert.ok(merged.catalog.modules[id],id);
 assert.deepEqual(index.records.map(row=>row.id).filter(id=>!merged.index.records.some(row=>row.id===id)),[]);
});

test('reviewed facts, rich prior material details, ambiguous modules, alias unions and old history survive',()=>{
 const base=models[0],row=ws1900Record(base),verified=fact(777,'verified'),detail=fact('Earlier exact detailed resin construction'),candidates=fact(['9991','9992']),aliases=fact(['WS-1900H-1AVER']);
 const moduleDetail=fact({years_approx:99,condition:'Prior checked usage'},'verified');
 const previous={id:base,kind:'model',field:'case_material',date:'2026-12-01',retained_prior_detail:true,reason:'Prior review'};
 const source={models:{[base]:{id:base,specs:{weight_g:verified,case_material:detail,module_candidates:candidates,supplied_aliases:aliases}}},modules:{'3598':{id:'3598',specs:{battery_runtime:moduleDetail}}}};
 const report={...emptyReport(),ws1900_update:{superseded_or_retained:[previous]}},before=structuredClone(source),reportBefore=structuredClone(report);
 const once=applyWs1900(source,emptyIndex(),report),current=once.catalog.models[base].specs;
 assert.deepEqual(source,before);assert.deepEqual(report,reportBefore);
 assert.deepEqual(current.weight_g,verified);assert.deepEqual(current.case_material,detail);assert.deepEqual(current.module_candidates,candidates);assert.equal(current.module_id,undefined);
 assert.deepEqual(current.supplied_aliases.value,[...aliases.value,...row.aliases]);
 assert.deepEqual(once.catalog.modules['3598'].specs.battery_runtime,moduleDetail);
 const history=once.report.ws1900_update.superseded_or_retained;assert.deepEqual(history[0],previous);
 for(const [field,flag] of [['weight_g','retained_verified'],['case_material','retained_prior_detail'],['module_id','retained_ambiguous']])assert.ok(history.some(event=>event.id===base&&event.field===field&&event[flag]),field);
 assert.deepEqual(applyWs1900(once.catalog,once.index,once.report),once);
 for(const reference of [base,...row.aliases])assert.equal(decodeModel(reference,once.catalog).moduleAssociation,undefined,reference);
});

test('watch exteriors, restrained unknowns and one English water-resistance row remain separate from module functions',()=>{
 const profile=catalog.modules['3598'].specs;
 for(const field of ['dimensions_mm','weight_g','case_material','band_material','glass','display_polarity','water_resistance_rating','water_resistance_m','water_resistance_bar'])assert.equal(profile[field],undefined,field);
 assert.equal(profile.battery_cell.value,'CR2032');assert.equal(profile.battery_runtime.value.years_approx,10);assert.equal(profile.accuracy_seconds_per_month.value,30);
 for(const id of models){
  const specs=catalog.models[id].specs;
  assert.deepEqual(specs.dimensions_mm.value,{length:54.9,width:47.3,thickness:14.3});assert.equal(specs.weight_g.value,60);
  assert.match(specs.case_material.value,/resin/i);assert.match(specs.band_material.value,/resin/i);assert.match(specs.glass.value,/resin/i);
  const water=presentationFacts(catalog.models[id]).filter(([field])=>field==='water_resistance');assert.equal(water.length,1,id);assert.match(water[0][1].value,/100 m/);assert.match(water[0][1].value,/10 bar/);
  for(const field of ['lug_width_mm','lcd_technology','bezel_clicks','bezel_rotation_direction','manufacturing_plant'])assert.equal(specs[field],undefined,id+' '+field);
  assert.doesNotMatch(JSON.stringify(specs.water_resistance_rating.value),/ISO|certified/i);
 }
 assert.equal(master2026.current_identifiers.length,237);
 for(const id of models)assert.ok(master2026.current_identifiers.includes(id),id);
 for(const [id] of contexts)assert.ok(!master2026.current_identifiers.includes(id),id+' is historical context');
});

test('actual detail dialogs open every spelling with three variant buttons inside closed bottom source notes',async()=>{
 const h=await createDetailHarness(catalog,index);
 for(const base of models)for(const reference of [base,...ws1900Record(base).aliases])for(const query of forms(reference)){
  h.open(query,false);assert.equal(h.dialog.open,true,query);assert.equal(h.body.querySelector('h2').textContent,base,query);
  const notes=h.body.querySelectorAll('.detail-source-notes');assert.equal(notes.length,1,query);assert.equal(notes[0].open,false,query);assert.equal(h.body.children.at(-1),notes[0],query);
  const detail=notes[0].querySelector('.ws1900-detail');assert.ok(detail,query);assert.ok(within(detail,notes[0]));
  assert.equal(detail.querySelectorAll('.ws1900-variant').length,3,query);assert.equal(detail.querySelectorAll('img').length,0,query);
  assert.match(detail.textContent,/coming.?soon|listed.*launch|launch.*window/i);assert.match(detail.textContent,/GBP.*45|45.*GBP/);assert.match(detail.textContent,/57\.62/);assert.match(detail.textContent,/not (?:a |an )?US MSRP/i);
  assert.match(officialCasioForModel(query)?.url||'',new RegExp('product\\.'+base+'/'),query);
  assert.ok(detail.querySelectorAll('a').some(anchor=>anchor.href?.includes('/product.'+base+'/')),query);
  assert.doesNotMatch(h.body.textContent,/\bundefined\b|page\s+undefined|\[object Object\]/i,query);
 }
 for(const [n,button] of h.body.querySelector('.ws1900-detail').querySelectorAll('.ws1900-variant').entries()){
  button.click();assert.equal(h.body.querySelector('h2').textContent,models[n]);assert.equal(h.body.querySelector('.detail-source-notes').open,false);
 }
 for(const base of models){h.query(base.replaceAll('-',''));h.render();const root=h.roots.get('#prefix-result');assert.match(root.textContent,/Owner|community.*interpretation/i);assert.match(root.textContent,/Water Resistant Sports/i);assert.match(root.textContent,/Digital|digital/)}
});
