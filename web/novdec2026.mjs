import {novdec2026} from './novdec2026-data.mjs';
import {applyCatalog1983} from './catalog-1983.mjs';
import {moduleIds} from './core.mjs';
import {familyForModel} from './family-classification.mjs';
export {novdec2026};

const compact=value=>String(value||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const clean=value=>String(value||'').trim().toUpperCase().replace(/[−–—]/g,'-').replace(/\s+/g,'');
const known=new Map(),families=new Map();
const partsFor=row=>row.reference_parts||[];
const isMarket=part=>part.role==='regional_suffix'||part.role==='market_suffix';
function addKnown(id,row){const key=compact(id),matches=known.get(key)||[];if(!matches.some(match=>match.id===id&&match.row.model===row.model))matches.push({id,row});known.set(key,matches)}
function addFamily(id,parts,row){const key=compact(id);if(!families.has(key))families.set(key,{id,parts,rows:[]});const family=families.get(key);if(!family.rows.some(prior=>prior.model===row.model))family.rows.push(row)}
for(const row of novdec2026.variants){
 for(const id of new Set([row.model,...(row.aliases||[])]))addKnown(id,row);
 const parts=partsFor(row),colorIndex=parts.findIndex(part=>part.role==='color_config'),seriesIndex=parts.findIndex(part=>part.role==='series');
 if(colorIndex<0||seriesIndex<1)continue;
 const baseParts=parts.slice(0,colorIndex),prefix=parts[0].code,separator=row.model.startsWith(prefix+'-')?'-':'';
 for(const selected of [parts.slice(0,seriesIndex+1),baseParts])addFamily(prefix+separator+selected.slice(1).map(part=>part.code).join(''),selected,row);
}
function match(input){const text=clean(input);if(!/^[A-Z0-9-]+$/.test(text))return null;const found=known.get(compact(text));return found?.length===1?found[0]:null}
function familyMatch(input){const text=clean(input);return /^[A-Z0-9-]+$/.test(text)?families.get(compact(text)):null}
export function normalizeNovDec2026Input(input){return match(input)?.id||familyMatch(input)?.id||input}
export function canonicalNovDec2026Reference(input){return match(input)?.row.model||input}
export function novdec2026Record(input){return match(input)?.row||null}
export function novdec2026StatusUpdate(input){const key=compact(input);return (novdec2026.status_updates||[]).find(row=>[row.model,row.alias,...(row.aliases||[])].filter(Boolean).some(id=>compact(id)===key))||null}

// Compose the small source patch on either the canonical catalog or the older
// published base. Preserve reviewed facts and record every replaced claim.
export function applyNovDec2026(catalog,index,report){
 const p=applyCatalog1983(catalog,index,report,novdec2026,'novdec2026_evidence'),next=structuredClone(p.catalog),search=structuredClone(p.index),summary=structuredClone(p.report),history=structuredClone(p.report.novdec2026_update?.superseded_or_retained||[]);
 const remember=change=>{if(!history.some(prior=>JSON.stringify(prior)===JSON.stringify(change)))history.push(change)};
 const existingModels=new Set(novdec2026.reconciliation.existing_models),physicalFields=new Set(['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish']);
 for(const update of novdec2026.updates||[]){
  const bucket=next[update.kind==='module'?'modules':'models'],target=bucket[update.id]??={id:update.id,specs:{}},current=target.specs[update.field];let incoming=update.fact;
  if(current?.status==='verified'){if(JSON.stringify(current.value)!==JSON.stringify(incoming.value))remember({kind:update.kind,id:update.id,field:update.field,retained_verified:true,incoming:structuredClone(incoming)});continue}
  if(current&&existingModels.has(update.id)&&physicalFields.has(update.field)&&JSON.stringify(current.value)!==JSON.stringify(incoming.value)){remember({kind:update.kind,id:update.id,field:update.field,retained_prior_detail:true,incoming:structuredClone(incoming),date:novdec2026.received});continue}
  if(update.field==='module_id'&&target.specs.module_candidates){remember({kind:update.kind,id:update.id,field:update.field,retained_ambiguous:true,incoming:structuredClone(incoming)});continue}
  if(update.field==='supplied_aliases'&&current){incoming=structuredClone(incoming);incoming.value=[...new Set([...current.value,...incoming.value])]}
  if(current&&JSON.stringify(current.value)===JSON.stringify(incoming.value)){
   const additions=(incoming.sources||[]).filter(source=>!(current.sources||[]).some(prior=>JSON.stringify(prior)===JSON.stringify(source)));
   if(additions.length){remember({kind:update.kind,id:update.id,field:update.field,superseded_fact:structuredClone(current),reason:'Additional exact-model citations; value unchanged',date:novdec2026.received});current.sources=[...(current.sources||[]),...structuredClone(additions)]}
   continue;
  }
  if(current)remember({kind:update.kind,id:update.id,field:update.field,superseded_fact:structuredClone(current),new:structuredClone(incoming),date:novdec2026.received});
  target.specs[update.field]={...structuredClone(incoming),status:'pending_review'};if(update.field==='module_id')delete target.specs.module_candidates;
 }
 const ids=new Set(novdec2026.watch_identifiers),technical=['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','color','display_polarity'];
 for(const row of search.records)if(ids.has(row.id)){
  const model=next.models[row.id];if(!model)continue;row.module_ids=moduleIds(model);row.family=familyForModel(row.id,row.family,model.specs.series?.value);row.has_specifications=Boolean(row.has_specifications||technical.some(field=>model.specs[field]));
 }
 search.counts.watch_with_specifications=search.records.filter(row=>row.category==='watch'&&row.has_specifications).length;search.counts.watch_reference_only=search.counts.watch-search.counts.watch_with_specifications;
 summary.models_with_specifications=search.counts.watch_with_specifications;summary.reference_only_models=search.counts.watch_reference_only;
 summary.novdec2026_update={canonical_candidates:novdec2026.variants.length,status_updates:(novdec2026.status_updates||[]).length,source_reference:novdec2026.source_reference,reconciliation:novdec2026.reconciliation,superseded_or_retained:history};
 return {catalog:next,index:search,report:summary};
}

const roles={prefix:['prefix','Model family'],pre_series_modifier:['modifier','Feature / series modifier'],series:['series','Model series'],post_series_modifier:['series-suffix','Configuration / edition'],color_config:['variant','Color / configuration'],regional_suffix:['market','Market reference'],market_suffix:['market','Market reference']};
const noteSource='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/'+novdec2026.source_reference;
function segment(part){const [type,title]=roles[part.role]||['unknown','Unresolved model portion'],description=part.interpretation||part.meaning||part.details||'Literal model-code token; no independent expansion is established.';return {type,token:part.code,title,description:description+(part.role==='series'?' A model series is not a module number or production date.':isMarket(part)?' The market reference does not establish manufacturing country, guaranteed packaging or another physical watch.':/unverified|interpretation|not_official/i.test(part.certainty||'')?' The letter expansion is not an official universal Casio definition.':''),status:part.certainty||'Source-qualified interpretation',source:noteSource,scopedInterpretation:true}}
function enteredParts(row,id){
 const sourceParts=partsFor(row),parts=sourceParts.filter(part=>!isMarket(part)).map(part=>({...part}));
 const body=parts.map(part=>part.code).join(''),key=compact(id),ending=key.slice(body.length);
 if(ending&&key.startsWith(body)){
  const original=[...sourceParts,...(row.source_reference_parts||[])].find(part=>isMarket(part)&&part.code===ending);
  parts.push(original||{code:ending,role:'regional_suffix',interpretation:ending==='JF'||ending==='JR'?'Japanese retail-market reference documented for this exact watch; retained as an alias rather than an additional physical model.':'Documented retail-market reference for this exact watch; retained as an alias rather than an additional physical model.',certainty:'regional_reference_confirmed'});
 }
 return parts;
}
export function decodeNovDec2026(input,data=null,references=[]){
 const found=match(input),base=found?null:familyMatch(input);if(!found&&!base)return null;
 if(base){
  const first=base.rows[0];return {recognized:true,prefix:base.parts[0].code,family:first.brand_line||'Casio',normalized:base.id,segments:base.parts.map(segment),exact:null,references,novdec2026:true,familyOnly:true,familyVariants:base.rows.map(row=>row.model),guideNotes:[{text:'This family view shows only shared model-code portions and links to the documented configurations in this update. It does not select a color, regional suffix, fitted module or exterior specifications from one watch.',source:noteSource}],editionNotes:[]};
 }
 const {id,row}=found,exact=data?.models?.[id]||data?.models?.[row.model]||null,canonical=data?.models?.[row.model],recordedModule=canonical?.specs?.module_id?.value||exact?.specs?.module_id?.value||row.module_number,ambiguous=[canonical,exact].some(model=>(model?.specs?.module_candidates?.value||[]).length>0);
 const moduleAssociation=!ambiguous&&recordedModule?{module_id:String(recordedModule),status:'Exact-model module association; see the individual manufacturer source and scope'}:undefined;
 return {recognized:true,prefix:partsFor(row)[0].code,family:row.brand_line||'Casio',normalized:id,canonicalModel:row.model,segments:enteredParts(row,id).map(segment),exact,references,novdec2026:true,moduleAssociation,
  guideNotes:[{text:'Complete exact-model reference and configuration tokens are retained. Regional listing, announcement, preorder, lottery and scheduled release evidence are separate observations; a local NEW label does not establish the first worldwide release. '+(row.verification_note||''),source:row.official_product_url||row.source_url||noteSource}],editionNotes:[]};
}
