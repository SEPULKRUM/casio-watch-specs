import {prioritySquareArchives} from './priority-square-archives-data.mjs';
import {moduleIds} from './core.mjs';
export {prioritySquareArchives};

const stable=value=>JSON.stringify(value,(_,item)=>item&&typeof item==='object'&&!Array.isArray(item)?Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))):item);
const equal=(a,b)=>stable(a)===stable(b);
const label='priority_square_archives_update';

// Publish an existing exact-model review over older immutable base artifacts.
// Matching current source data is a true no-op, including object references and
// raw index hashes. A replay never manufactures a new source verification.
export function applyPrioritySquareArchives(catalog,index,report){
 const raw=typeof index?._sha256==='string'&&index._sha256===report?.index_sha256;
 const prior=index?.source_composition;
 const composed=prior&&typeof prior.base_index_sha256==='string'&&prior.base_index_sha256.length>0&&Array.isArray(prior.addenda)&&prior.addenda.length>0&&equal(prior,report?.source_composition)&&!index._sha256&&!report.index_sha256;
 if((!raw&&!composed)||report.missing_model_count!==0||index.counts.watch!==report.distinct_individual_watch_identifiers)throw Error('Invalid base reconciliation for archived square review');
 const rows=new Map(index.records.map(row=>[row.id,row]));
 for(const incoming of prioritySquareArchives.models){
  if(!catalog.models[incoming.id]||rows.get(incoming.id)?.category!=='watch')throw Error('Archived square review requires its existing exact watch: '+incoming.id);
  for(const [field,fact] of Object.entries(incoming.specs)){
   if(!prioritySquareArchives.fields.includes(field)||fact.status!=='verified'||fact.review?.method!=='automated_source_cross_check'||fact.review?.checked_on!==prioritySquareArchives.checked_on||fact.sources?.[0]?.displayed_model!==incoming.id+'JF')throw Error('Invalid bounded archived-square fact: '+incoming.id+'/'+field);
  }
 }
 if(prioritySquareArchives.models.every(incoming=>Object.entries(incoming.specs).every(([field,fact])=>equal(catalog.models[incoming.id].specs[field],fact))))return {catalog,index,report};
 if(report[label]?.facts_sha256===prioritySquareArchives.facts_sha256)return {catalog,index,report};
 const next=structuredClone(catalog),search=structuredClone(index),summary=structuredClone(report),history=structuredClone(report[label]?.history||[]);
 let promoted=0,retained=0;
 for(const incoming of prioritySquareArchives.models){
  const target=next.models[incoming.id];
  for(const [field,fact] of Object.entries(incoming.specs)){
   const current=target.specs[field];
   if(equal(current,fact))continue;
   const conflict=field==='module_id'&&(target.specs.module_candidates||(target.module!==undefined&&target.module!==null&&String(target.module)!==String(fact.value)));
   if(conflict||current?.status==='verified'){
    retained++;history.push({id:incoming.id,field,retained_fact:current??null,incoming_fact:structuredClone(fact),reason:conflict?'Existing module candidates or legacy assignment retained for separate review.':'Previously verified fact object preserved; differing archive observation retained separately.'});continue;
   }
   if(current)history.push({id:incoming.id,field,superseded_fact:current,incoming_fact:structuredClone(fact),reason:'Existing 2026-12-21 exact archived-model automated review applied to an older site snapshot.'});
   target.specs[field]=structuredClone(fact);promoted++;
  }
 }
 const sourceIndex=search.sources.length;
 search.sources.push({path:prioritySquareArchives.source_reference,sha256:prioritySquareArchives.source_file_sha256});
 const byId=new Map(search.records.map(row=>[row.id,row]));
 for(const [position,incoming]of prioritySquareArchives.models.entries()){
  const row=byId.get(incoming.id),target=next.models[incoming.id];
  row.module_ids=moduleIds(target);
  row.has_specifications=Boolean(row.has_specifications||target.specs.dimensions_mm||target.specs.weight_g);
  row.has_checked_fields=Object.values(target.specs).some(fact=>fact.status==='verified');
  row.origins.push([sourceIndex,'/models/'+position+'/id','archived_exact_model_review','watch']);
 }
 search.counts.watch_with_specifications=search.records.filter(row=>row.category==='watch'&&row.has_specifications).length;
 search.counts.watch_reference_only=search.counts.watch-search.counts.watch_with_specifications;
 const lineage={base_index_sha256:prior?.base_index_sha256||index._sha256,addenda:[...(prior?.addenda||[]),{addendum_file_sha256:prioritySquareArchives.source_file_sha256,source_reference:prioritySquareArchives.source_reference}]};
 search.source_composition=lineage;delete search._sha256;
 summary.source_composition=structuredClone(lineage);delete summary.index_sha256;
 summary.models_with_specifications=search.counts.watch_with_specifications;
 summary.reference_only_models=search.counts.watch_reference_only;
 summary.total_imported_identifiers=(summary.total_imported_identifiers||0)+prioritySquareArchives.models.length;
 summary.distinct_raw_identifiers=search.records.length;
 summary.duplicate_exact_identifiers=summary.total_imported_identifiers-summary.distinct_raw_identifiers;
 const duplicates=new Map((summary.duplicate_identifier_details||[]).map(row=>[row.id,row.occurrences]));
 for(const row of prioritySquareArchives.models)duplicates.set(row.id,(duplicates.get(row.id)??1)+1);
 summary.duplicate_identifier_details=[...duplicates].filter(([,n])=>n>1).map(([id,occurrences])=>({id,occurrences}));
 summary.identifiers_with_exact_duplicates=summary.duplicate_identifier_details.length;
 const observation={source_reference:prioritySquareArchives.source_reference,source_commit:prioritySquareArchives.source_commit,checked_on:prioritySquareArchives.checked_on,facts_sha256:prioritySquareArchives.facts_sha256,models:prioritySquareArchives.models.map(row=>row.id),reviewed_fields_in_scope:56,promoted_fields:promoted,retained_conflicts:retained,new_watch_identifiers:0,new_watch_groups:0,scope:prioritySquareArchives.scope,history};
 summary[label]=observation;
 summary.source_addenda=[...(summary.source_addenda||[]),{source_reference:prioritySquareArchives.source_reference,watch_references:7,new_watch_references:0,archived_review:observation}];
 (next.report??={})[label]=structuredClone(observation);
 return {catalog:next,index:search,report:summary};
}
