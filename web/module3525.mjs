import {module3525} from './module3525-data.mjs';
import {applyCatalog1983} from './catalog-1983.mjs';
import {moduleIds} from './core.mjs';
import {familyForModel} from './family-classification.mjs';
import {applyAnniversary} from './anniversary.mjs';
export {module3525};

const compact=value=>String(value??'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const clean=value=>String(value??'').trim().toUpperCase().replace(/[−–—]/g,'-').replace(/\s+/g,'');
const stable=value=>JSON.stringify(value,(_,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))):item);
const equal=(a,b)=>stable(a)===stable(b);
const physicalFields=new Set(['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish','display_polarity']);
const known=new Map(),compactKnown=new Map();

// Register only the supplied physical configurations and their documented spellings.
// A compact query has one preferred base spelling even where an older catalog key
// omits a hyphen or uses the Japanese retail reference as its canonical record.
for(const row of module3525.variants){
 for(const id of new Set([row.model_base,row.japan_reference,row.model,...(row.aliases||[])])){
  if(!id)continue;
  const normalized=id===row.japan_reference?row.japan_reference:row.model_base;
  known.set(clean(id),{id:normalized,row});
 }
 for(const id of [row.model_base,row.japan_reference]){
  const key=compact(id),prior=compactKnown.get(key);
  if(prior&&prior.row!==row)throw Error('Ambiguous Module 3525 reference: '+id);
  compactKnown.set(key,{id,row});
 }
}
function match(input){
 const text=clean(input);
 if(!/^[A-Z0-9-]+$/.test(text))return null;
 return known.get(text)||(/^[A-Z0-9]+$/.test(text)?compactKnown.get(text):null)||null;
}
export function normalizeModule3525Input(input){return match(input)?.id||input}
export function canonicalModule3525Reference(input){return match(input)?.row.model||input}
export function module3525Record(input){return match(input)?.row||null}

// Mirror the importer: reviewed facts, older physical detail and documented
// module disagreements survive; different incoming observations remain dated.
export function applyModule3525(catalog,index,report){
 const patch=applyCatalog1983(catalog,index,report,module3525,'module_3525_evidence');
 const next=structuredClone(patch.catalog),search=structuredClone(patch.index),summary=structuredClone(patch.report);
 const history=structuredClone(summary.module3525_update?.superseded_or_retained||next.report?.module3525_update?.superseded_or_retained||[]);
 const remember=change=>{if(!history.some(prior=>equal(prior,change)))history.push(structuredClone(change))};
 for(const update of module3525.updates||[]){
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
  if(kind==='model'&&physicalFields.has(field)&&current&&current.value!==null&&current.value!==undefined&&!equal(current.value,incoming.value)){
   remember({kind,id,field,retained_prior_detail:true,retained_fact:current,incoming,date:module3525.received,reason:'Prior exact-model physical detail retained; new differing or shorter wording remains a dated source observation.'});
   continue;
  }
  if(field==='supplied_aliases'&&current)incoming.value=[...new Set([...current.value,...incoming.value])];
  if(current&&equal(current.value,incoming.value)){
   const additions=(incoming.sources||[]).filter(source=>!(current.sources||[]).some(prior=>equal(prior,source)));
   if(additions.length){
    remember({kind,id,field,superseded_fact:current,date:module3525.received,reason:'Additional exact-source corroboration; value unchanged.'});
    current.sources=[...(current.sources||[]),...additions];
   }
   continue;
  }
  if(current)remember({kind,id,field,superseded_fact:current,new:incoming,date:module3525.received});
  target.specs[field]={...incoming,status:'pending_review'};
 }
 const identifiers=new Set(module3525.watch_identifiers);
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
 const updateSummary={...structuredClone(module3525.reconciliation),source_reference:module3525.source_reference,superseded_or_retained:history};
 summary.module3525_update=updateSummary;
 (next.report??={}).module3525_update=structuredClone(updateSummary);
 return {catalog:next,index:search,report:summary};
}

const roles={family_prefix:['prefix','Model family'],series_number:['series','Model series'],variant_modifier:['series-suffix','Configuration / edition'],color_configuration:['variant','Color / configuration'],regional_suffix:['market','Market reference']};
const noteSource='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/'+module3525.source_reference;
const marketPart=part=>part.type==='regional_suffix';
function segment(part,row){
 const [type,title]=roles[part.type]||['unknown','Unresolved model portion'];
 const interpretation=/interpretation|unverified/i.test(part.confidence||'')||part.type==='variant_modifier';
 let description=part.meaning||'Literal model-code token; no independent expansion is established.';
 if(part.type==='series_number')description+=' A model series is not a module number or production date.';
 if(marketPart(part))description+=' This exact reference does not establish manufacturing country, guaranteed packaging or another physical watch.';
 if(interpretation)description+=' SEPULKRUM supplied interpretation; the literal letter expansion is not an official universal Casio definition.';
 if(part.component==='DWE')description+=' Carbon Core Guard is documented for DWE-5600MTM-8; the prefix does not establish that structure for DWE-5657RE-1.';
 return {type,token:part.component,title,description,status:part.confidence||'unverified',source:interpretation?noteSource:row.official_product_url||noteSource,scopedInterpretation:true,communityMeaning:null};
}
function enteredParts(row,id){
 const parts=(row.model_code_breakdown||[]).filter(part=>!marketPart(part));
 const body=parts.map(part=>part.component).join(''),key=compact(id),ending=key.slice(body.length);
 if(ending&&key.startsWith(body)){
  const suffix=(row.model_code_breakdown||[]).find(part=>marketPart(part)&&part.component===ending);
  if(suffix)parts.push(suffix);
 }
 return parts;
}
function hasModuleDisagreement(row,data){
 const ids=new Set([row.model,row.model_base,row.japan_reference,...(row.aliases||[])]);
 return [...ids].some(id=>{
  const record=data?.models?.[id];
  if(!record)return false;
  if(record.specs?.module_candidates)return true;
  const assigned=record.specs?.module_id?.value;
  return (assigned!==undefined&&assigned!==null&&String(assigned)!=='3525')||(record.module!==undefined&&record.module!==null&&String(record.module)!=='3525');
 });
}
export function decodeModule3525(input,data=null,references=[]){
 const found=match(input);if(!found)return null;
 const {id,row}=found,parts=enteredParts(row,id),exact=data?.models?.[id]||data?.models?.[row.model]||null;
 const confirmed=row.module_association?.status==='individually_confirmed'&&!hasModuleDisagreement(row,data);
 const moduleAssociation=confirmed?{module_id:'3525',status:'individually_confirmed',source:row.official_support_url,support_url:row.official_support_url,manual_url:row.module_association.manual_url,scope:row.module_association.scope}:undefined;
 return applyAnniversary({recognized:true,prefix:parts[0]?.component,family:'G-SHOCK',normalized:id,canonicalModel:row.model,segments:parts.map(part=>segment(part,row)),exact,references,module3525:true,moduleAssociation,
  guideNotes:[{text:'This exact model has an individually checked Casio support guide. Module functions remain separate from case, band, glass, dimensions, weight, display polarity and water resistance. Shared Module 3525 does not establish physical interchangeability. '+(row.release_date_scope||''),source:row.official_support_url||noteSource}],editionNotes:[]});
}
