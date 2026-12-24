import {mnt} from './mnt-data.mjs';
import {applyCatalog1983} from './catalog-1983.mjs';
import {moduleIds} from './core.mjs';
import {familyForModel} from './family-classification.mjs';
import {applyAnniversary} from './anniversary.mjs';
export {mnt};

const compact=value=>String(value??'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const clean=value=>String(value??'').trim().toUpperCase().replace(/[−–—]/g,'-').replace(/\s+/g,'');
const stable=value=>JSON.stringify(value,(_,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))):item);
const equal=(a,b)=>stable(a)===stable(b);
const physicalFields=new Set(['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish','display_polarity','supplied_model_details']);
const known=new Map(),compactKnown=new Map();

// Register only the supplied physical configurations and their documented spellings.
// A compact query has one preferred base spelling even where an older catalog key
// omits a hyphen or uses the Japanese retail reference as its canonical record.
for(const row of mnt.variants){
 for(const id of new Set([row.model_base,row.japan_reference,row.model,...(row.aliases||[])])){
  if(!id)continue;
  const normalized=id===row.japan_reference?row.japan_reference:row.model_base;
  known.set(clean(id),{id:normalized,row});
 }
 for(const id of [row.model_base,row.japan_reference]){
  const key=compact(id),prior=compactKnown.get(key);
  if(prior&&prior.row!==row)throw Error('Ambiguous MUSIC NIGHT TOKYO reference: '+id);
  compactKnown.set(key,{id,row});
 }
}
function match(input){
 const text=clean(input);
 if(!/^[A-Z0-9-]+$/.test(text))return null;
 return known.get(text)||(/^[A-Z0-9]+$/.test(text)?compactKnown.get(text):null)||null;
}
export function normalizeMntInput(input){return match(input)?.id||input}
export function canonicalMntReference(input){return match(input)?.row.model||input}
export function mntRecord(input){return match(input)?.row||null}

// Mirror the importer: reviewed facts, older physical detail and documented
// module disagreements survive; different incoming observations remain dated.
export function applyMnt(catalog,index,report){
 const patch=applyCatalog1983(catalog,index,report,mnt,'mnt_evidence');
 const next=structuredClone(patch.catalog),search=structuredClone(patch.index),summary=structuredClone(patch.report);
 const history=structuredClone(summary.mnt_update?.superseded_or_retained||next.report?.mnt_update?.superseded_or_retained||[]);
 const remember=change=>{if(!history.some(prior=>equal(prior,change)))history.push(structuredClone(change))};
 for(const update of mnt.updates||[]){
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
   remember({kind,id,field,retained_prior_detail:true,retained_fact:current,incoming,date:mnt.received,reason:'Prior exact-model physical detail retained; new differing or shorter wording remains a dated source observation.'});
   continue;
  }
  if(field==='supplied_aliases'&&current)incoming.value=[...new Set([...current.value,...incoming.value])];
  if(current&&equal(current.value,incoming.value)){
   const additions=(incoming.sources||[]).filter(source=>!(current.sources||[]).some(prior=>equal(prior,source)));
   if(additions.length){
    remember({kind,id,field,superseded_fact:current,date:mnt.received,reason:'Additional exact-source corroboration; value unchanged.'});
    current.sources=[...(current.sources||[]),...additions];
   }
   continue;
  }
  if(current)remember({kind,id,field,superseded_fact:current,new:incoming,date:mnt.received});
  target.specs[field]={...incoming,status:'pending_review'};
 }
 const identifiers=new Set(mnt.watch_identifiers);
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
 const updateSummary={...structuredClone(mnt.reconciliation),source_reference:mnt.source_reference,superseded_or_retained:history};
 summary.mnt_update=updateSummary;
 (next.report??={}).mnt_update=structuredClone(updateSummary);
 return {catalog:next,index:search,report:summary};
}

const roles={prefix:['prefix','Model family'],series:['series','Model series'],edition:['series-suffix','Collection / edition'],color:['variant','Color / configuration'],region:['market','Market reference']};
const noteSource='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/'+mnt.source_reference;
const marketPart=part=>part.type==='region';
function productProof(row){
 const association=row.module_association;
 if(association?.status!=='individually_confirmed'||association.proof_kind!=='exact_archived_product_metadata')return null;
 const number=String(association.module_number||'');
 if(!number)return null;
 const source=(association.proof_source_ids||[]).map(id=>mnt.sources[id]).find(source=>{
  if(!source||source.kind!=='product'||!source.archive_url||!/^\d{14}$/.test(source.archive_timestamp||'')||!source.snapshot_sha256||String(source.observed_module_number)!==number)return false;
  if(![row.model,row.model_base,row.japan_reference].includes(source.observed_model_reference))return false;
  try{return new URL(source.original_url||source.url).pathname.endsWith('/product.'+row.model_base+'/')}catch{return false}
 });
 return source?{association,number,source}:null;
}
function segment(part,row){
 const [type,title]=roles[part.type]||['unknown','Unresolved model portion'];
 const interpretation=part.type==='prefix'||part.type==='edition';
 let description=part.meaning||'Literal model-code portion; its expansion remains unverified.';
 if(interpretation)description+=' SEPULKRUM interpretation grounded in this collection; Casio has not published a universal letter-by-letter naming glossary.';
 if(part.type==='prefix')description+=' Water resistance is an individually checked watch specification; it is not established by this prefix alone.';
 if(part.type==='series')description+=' A series number is not a release year or module number.';
 if(part.type==='region')description+=' This documented Japanese reference identifies the same physical configuration; it does not prove manufacturing country or guaranteed packaging.';
 return {type,token:part.component,title,description,status:interpretation?'community_interpretation':'official_observed',source:interpretation?noteSource:row.official_product_url,scopedInterpretation:true,communityMeaning:null};
}
function enteredParts(row,id){
 const parts=(row.model_code_breakdown||[]).filter(part=>!marketPart(part)),body=parts.map(part=>part.component).join(''),key=compact(id),ending=key.slice(body.length);
 if(ending&&key.startsWith(body)){const suffix=(row.model_code_breakdown||[]).find(part=>marketPart(part)&&part.component===ending);if(suffix)parts.push(suffix)}
 return parts;
}
function hasModuleDisagreement(row,data,number){
 return [row.model,row.model_base,row.japan_reference,...(row.aliases||[])].some(id=>{
  const model=data?.models?.[id];if(!model)return false;
  if(model.specs?.module_candidates)return true;
  const assigned=model.specs?.module_id?.value;
  return assigned!==undefined&&assigned!==null&&String(assigned)!==number||model.module!==undefined&&model.module!==null&&String(model.module)!==number;
 });
}
export function decodeMnt(input,data=null,references=[]){
 const found=match(input);if(!found)return null;
 const {id,row}=found,parts=enteredParts(row,id),exact=data?.models?.[id]||data?.models?.[row.model]||null,proof=productProof(row);
 const moduleAssociation=proof&&!hasModuleDisagreement(row,data,proof.number)?{module_id:proof.number,status:'individually_confirmed',source:proof.source.archive_url,manual_url:proof.association.manual_url,scope:'Exact archived Casio product metadata identifies this model and module independently of a shared operation guide.'}:undefined;
 return applyAnniversary({recognized:true,prefix:parts[0]?.component,family:'G-SHOCK',normalized:id,canonicalModel:row.model,segments:parts.map(part=>segment(part,row)),exact,references,mnt:true,moduleAssociation,
  guideNotes:[{text:'MUSIC NIGHT TOKYO is the June 2021 Japan collaboration with YOSHIROTTEN. These four historical configurations are separate from the 2026 MONOTONE MIX (MTM) collection. Model-specific exterior details and common module functions remain separate.',source:row.official_product_url},{text:row.module_association?.guide_scope||'The fitted module is established by exact archived product metadata. A multi-module operation guide alone does not establish an individual fitted module.',source:proof?.source.archive_url||row.official_support_url}],editionNotes:[]});
}
