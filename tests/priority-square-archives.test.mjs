import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {applyPrioritySquareArchives,prioritySquareArchives as patch} from '../web/priority-square-archives.mjs';
import {moduleIds} from '../web/core.mjs';import {validateSearchIndex} from '../web/unified-search.mjs';
function oldSnapshot(){
 const models=Object.fromEntries(patch.models.map(row=>[row.id,{id:row.id,specs:Object.fromEntries(Object.entries(row.specs).map(([field,fact])=>[field,{value:structuredClone(fact.value),status:'pending_review',sources:[]}]))}]));
 const catalog={models,modules:{'3159':{id:'3159',specs:{}}}},index={schema_version:1,_sha256:'base',sources:[{path:'base',sha256:'base'}],records:patch.models.map(row=>({id:row.id,category:'watch',family:'G-SHOCK',catalog_id:row.id,module_ids:['3159'],origins:[[0,'/models/'+row.id,'base','watch']],has_specifications:true,has_checked_fields:false})),counts:{all_records:7,watch:7,family:0,clock:0,fitment:0,uncertain:0,package:0,watch_with_specifications:7,watch_reference_only:0}},report={index_sha256:'base',missing_model_count:0,total_imported_identifiers:7,distinct_raw_identifiers:7,distinct_individual_watch_identifiers:7};return {catalog,index,report};
}
test('bounded archived-square payload is exactly the existing seven-model automated review',()=>{
 const catalog=JSON.parse(fs.readFileSync(new URL('../data/catalog.json',import.meta.url)));
 assert.equal(patch.models.length,7);assert.equal(patch.models.reduce((n,r)=>n+Object.keys(r.specs).length,0),56);
 for(const row of patch.models)for(const[field,fact]of Object.entries(row.specs)){assert.deepEqual(fact,catalog.models[row.id].specs[field]);assert.equal(fact.review.method,'automated_source_cross_check');assert.match(fact.sources[0].url,/web\.archive\.org\/web\/\d{14}\//)}
});
test('older published snapshots receive the exact review without adding watches or mutating inputs',()=>{
 const old=oldSnapshot(),before=structuredClone(old),once=applyPrioritySquareArchives(old.catalog,old.index,old.report);validateSearchIndex(once.index,once.catalog);
 assert.deepEqual(old,before);assert.equal(once.index.records.length,7);assert.equal(once.report.missing_model_count,0);
 for(const row of patch.models)for(const[field,fact]of Object.entries(row.specs))assert.deepEqual(once.catalog.models[row.id].specs[field],fact);
 const again=applyPrioritySquareArchives(once.catalog,once.index,once.report);assert.deepEqual(again,once);assert.equal(again.catalog,once.catalog);
 const exact=oldSnapshot();for(const row of patch.models)exact.catalog.models[row.id].specs=structuredClone(row.specs);const noOp=applyPrioritySquareArchives(exact.catalog,exact.index,exact.report);assert.equal(noOp.catalog,exact.catalog);assert.equal(noOp.index,exact.index);assert.equal(noOp.report,exact.report);
});
test('prior reviewed facts, candidate modules, legacy assignments and old history survive',()=>{
 const p=oldSnapshot(),first=patch.models[0].id,second=patch.models[1].id,third=patch.models[2].id;
 const reviewed={value:999,status:'verified',sources:[],review:{method:'owner'}};p.catalog.models[first].specs.weight_g=structuredClone(reviewed);
 p.catalog.models[second].specs.module_candidates={value:['3159','9999'],status:'pending_review',sources:[]};p.catalog.models[third].module='9999';
 const sentinel={reason:'Earlier preserved history'};p.report.priority_square_archives_update={facts_sha256:'older',history:[sentinel]};
 const result=applyPrioritySquareArchives(p.catalog,p.index,p.report);assert.deepEqual(result.catalog.models[first].specs.weight_g,reviewed);assert.deepEqual(moduleIds(result.catalog.models[second]),['3159','9999']);assert.equal(result.catalog.models[third].module,'9999');assert.deepEqual(result.report.priority_square_archives_update.history[0],sentinel);
 assert.ok(result.report.priority_square_archives_update.history.some(r=>r.id===second&&r.field==='module_id'&&/candidates/.test(r.reason)));
 assert.deepEqual(applyPrioritySquareArchives(result.catalog,result.index,result.report),result);
});
