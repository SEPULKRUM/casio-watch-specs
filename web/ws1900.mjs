import {ws1900} from './ws1900-data.mjs';
import {applyCatalog1983} from './catalog-1983.mjs';
import {moduleIds} from './core.mjs';
import {familyForModel} from './family-classification.mjs';
export {ws1900};

const compact=value=>String(value??'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const clean=value=>String(value??'').trim().toUpperCase().replace(/[−–—]/g,'-').replace(/\s+/g,'');
const stable=value=>JSON.stringify(value,(_,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))):item);
const equal=(a,b)=>stable(a)===stable(b);
const physicalFields=new Set(['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish','display_polarity','supplied_model_details']);
const known=new Map(),compactKnown=new Map();
const allRows=[...ws1900.variants,...ws1900.context_examples];
for(const row of allRows)for(const id of [row.model,...(row.aliases||[])].filter(Boolean)){
 known.set(clean(id),{id,row});const key=compact(id);if(!compactKnown.has(key))compactKnown.set(key,{id,row});
}
function match(input){const text=clean(input);if(!/^[A-Z0-9-]+$/.test(text))return null;return known.get(text)||compactKnown.get(compact(text))||null}
export function normalizeWs1900Input(input){const text=clean(input);return match(input)?.id||(compact(text)==='WS1900H'?'WS-1900H':input)}
export function canonicalWs1900Reference(input){return match(input)?.row.model||input}
export function ws1900Record(input){return match(input)?.row||null}
export function ws1900MainRecord(input){const row=ws1900Record(input);return ws1900.variants.includes(row)?row:null}

// Mirror the importer: reviewed facts, older physical detail and documented
// module disagreements survive; different incoming observations remain dated.
export function applyWs1900(catalog,index,report){
 const patch=applyCatalog1983(catalog,index,report,ws1900,'ws1900_evidence');
 const next=structuredClone(patch.catalog),search=structuredClone(patch.index),summary=structuredClone(patch.report);
 const history=structuredClone(summary.ws1900_update?.superseded_or_retained||next.report?.ws1900_update?.superseded_or_retained||[]);
 const remember=change=>{if(!history.some(prior=>equal(prior,change)))history.push(structuredClone(change))};
 for(const update of ws1900.updates||[]){
  const {kind,id,field}=update,bucket=next[kind==='module'?'modules':'models'];
  const target=bucket[id]??={id,specs:{}},current=target.specs[field],incoming=structuredClone(update.fact);
  if(field==='module_id'&&(target.specs.module_candidates||(target.module!==undefined&&target.module!==null&&String(target.module)!==String(incoming.value)))){
   remember({kind,id,field,retained_ambiguous:true,incoming,reason:'Existing documented module ambiguity or legacy association requires separate review; candidates are retained.'});
   continue;
  }
  if(current?.status==='verified'){
   if(!equal(current.value,incoming.value))remember({kind,id,field,retained_verified:true,incoming});
   continue;
  }
  if((kind==='module'||physicalFields.has(field))&&current&&current.value!==null&&current.value!==undefined&&!equal(current.value,incoming.value)){
   remember({kind,id,field,retained_prior_detail:true,retained_fact:current,incoming,date:ws1900.received,reason:'Prior exact-model physical detail retained; new differing or shorter wording remains a dated source observation.'});
   continue;
  }
  if(field==='supplied_aliases'&&current)incoming.value=[...new Set([...current.value,...incoming.value])];
  if(current&&equal(current.value,incoming.value)){
   const additions=(incoming.sources||[]).filter(source=>!(current.sources||[]).some(prior=>equal(prior,source)));
   if(additions.length){
    remember({kind,id,field,superseded_fact:current,date:ws1900.received,reason:'Additional exact-source corroboration; value unchanged.'});
    current.sources=[...(current.sources||[]),...additions];
   }
   continue;
  }
  if(current)remember({kind,id,field,superseded_fact:current,new:incoming,date:ws1900.received});
  target.specs[field]={...incoming,status:'pending_review'};
 }
 const identifiers=new Set(ws1900.watch_identifiers);
 for(const row of search.records)if(identifiers.has(row.id)){
  const model=next.models[row.catalog_id||row.id]||next.models[row.id];
  if(!model)continue;
  row.module_ids=moduleIds(model);
  row.family=familyForModel(row.id,row.family,model.specs.series?.value);
  row.has_specifications=Boolean(row.has_specifications||[...physicalFields].some(field=>model.specs[field]));
 }
 search.counts.watch_with_specifications=search.records.filter(row=>row.category==='watch'&&row.has_specifications).length;
 search.counts.watch_reference_only=search.counts.watch-search.counts.watch_with_specifications;
 summary.models_with_specifications=search.counts.watch_with_specifications;
 summary.reference_only_models=search.counts.watch_reference_only;
 const updateSummary={...structuredClone(ws1900.reconciliation),source_reference:ws1900.source_reference,superseded_or_retained:history};
 summary.ws1900_update=updateSummary;
 (next.report??={}).ws1900_update=structuredClone(updateSummary);
 return {catalog:next,index:search,report:summary};
}

export function ws1900GuideSource(){
 const entry=Object.values(ws1900.sources).find(source=>(source.original_url||source.url||'').includes('casiosupport.zendesk.com')&&(source.archive_url||source.url?.startsWith('https://web.archive.org/')));
 return entry?.archive_url||entry?.url||'https://casiosupport.zendesk.com/hc/en-us/articles/360000656711-Timepiece-Model-Number-Explanation';
}
const notesSource='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/'+ws1900.source_reference;
export function ws1900Segment(part,row){
 const code=part.code,role=part.role;
 const basic={token:code,scopedInterpretation:true,source:notesSource,communityMeaning:null};
 if(role==='prefix')return {...basic,type:'prefix',title:'Water Resistant Sports',description:'Owner-approved WS reading: W = Water Resistant; S = Sports. It covers marine, fishing, running and other sporting uses. The letters alone do not establish water depth, tide data or an exclusively aquatic purpose.',status:'community_interpretation',letterReadings:[{code:'W',meaning:'Water Resistant',status:'community_interpretation'},{code:'S',meaning:'Sports',status:'community_interpretation'}]};
 if(role==='series')return {...basic,type:'series',title:'Model series',description:code+' is the model-series designation, not a module number, production date or depth rating.',status:'Model identifier'};
 if(code==='H'&&role==='post_series_modifier')return {...basic,type:'series-suffix',title:'Resin case (working interpretation)',description:'Owner-approved provisional H interpretation: resin case in comparable Casio Standard post-series H contexts. This is not an official universal Casio definition and never supplies the band material. The manufacturer lists Resin / Aluminum together for the WS-1900H case and bezel; separate component assignment is qualified by secondary reporting.',status:'community_interpretation'};
 if(role==='color_config')return {...basic,type:'variant',title:'Color / configuration',description:part.interpretation+' bezel configuration for this exact WS-1900H. Its printed accent and positive LCD are individual product-image observations.',status:'official_observed',source:row.official_product_url};
 if(role==='variant')return {...basic,type:'order',title:'First sub-variant / trim identifier',description:'A is the owner-approved working reading for this variation. Casio has not established the exact meaning of A for these models.',status:'community_interpretation'};
 if(role==='dial_code')return {...basic,type:'modifier',title:'Digital dial code',description:'Casio’s model-number guide explicitly lists V as Digital under the dial-code suffix. An export-market association is a separate interpretation; V is not automatically a regional suffix. The guide warns that exceptions exist.',status:'official_observed',source:ws1900GuideSource()};
 return {...basic,type:'market',title:'Documented retail reference ending',description:code+' is a separately observed retail reference ending for this exact watch. It does not establish manufacturing country or guaranteed packaging.',status:code==='EF'?'official_observed':'secondary_reported',source:code==='EF'?row.official_product_url:notesSource};
}
export function decodeWs1900(input,data=null,references=[]){
 const found=match(input),family=compact(clean(input))==='WS1900H';
 if(!found&&!family)return null;
 if(found&&!ws1900.variants.includes(found.row))return null;
 const row=found?.row||ws1900.variants[0],id=found?.id||'WS-1900H',parts=row.reference_parts.map(part=>({...part}));
 if(family)parts.splice(3);
 else{
  const body=compact(row.model),ending=compact(id).slice(body.length);
  if(ending)parts.push({code:ending,role:'market_suffix'});
 }
 const exact=family?null:data?.models?.[row.model]||data?.models?.[id]||null;
 const association=row.module_association,number=String(association?.module_number||'');
 const proof=(association?.proof_source_ids||[]).map(key=>ws1900.sources[key]).find(source=>source&&source.url?.includes('/product.'+row.model+'/')&&source.observed_model_reference===row.model&&String(source.observed_source_moduleNumber||source.observed_module_number||source.module_number||'')===number);
 const records=[data?.models?.[row.model],data?.models?.[id]],conflict=records.some(model=>model?.specs?.module_candidates||model?.specs?.module_id&&String(model.specs.module_id.value)!==number||model?.module&&String(model.module)!==number);
 const moduleAssociation=!family&&association?.primary_association_confirmed&&association.proof_kind==='exact_live_product_metadata'&&proof&&!conflict?{module_id:number,status:'official_live_metadata_observed_archive_pending',source:row.official_product_url,scope:association.scope,archive_status:association.archive_status}:undefined;
 const actualCase=exact?.specs?.case_material?.value,caseConflict=Boolean(actualCase&&!/resin/i.test(String(actualCase)));
 const segments=parts.map(part=>{const segment=ws1900Segment(part,row);return part.code==='H'&&caseConflict?{...segment,caseConflict:true,description:segment.description+' This interpretation conflicts with the recorded exact case specification: '+actualCase+'. The specification is preserved.'}:segment});
 return {recognized:true,prefix:'WS',family:'CASIO STANDARD',normalized:id,canonicalModel:family?id:row.model,segments,exact,references,ws1900:true,moduleAssociation,...(caseConflict?{caseInterpretationConflict:{field:'case_material',actual:actualCase,proposed:'Resin'}}:{}),...(family?{familyOnly:true,familyVariants:ws1900.variants.map(item=>item.model)}:{}),guideNotes:[{text:'WS and H letter expansions are owner-approved research interpretations. Exact technical construction, functions, water resistance and retail availability are separate evidence. Select an individual color configuration for its observations.',source:notesSource},{text:'V is a documented digital dial code. Regional reference endings are separate; a market ending does not identify the manufacturing plant. '+(family?'No color, module or individual exterior specification is assigned by this family-only view.':association.scope),source:ws1900GuideSource()}],editionNotes:[]};
}
