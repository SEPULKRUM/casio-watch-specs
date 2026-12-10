import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {decodeModel} from '../web/decoder.mjs';
import {englishText} from '../web/english.mjs';
import {createDetailHarness} from './helpers/detail-harness.mjs';

const read=path=>JSON.parse(fs.readFileSync(new URL(path,import.meta.url)));
const catalog=read('../data/catalog.json'),index=read('../data/search-index.json');
const within=(node,ancestor)=>{for(let current=node;current;current=current.parent)if(current===ancestor)return true;return false};
const directChild=(root,node)=>{while(node?.parent&&node.parent!==root)node=node.parent;return node?.parent===root?node:null};
const before=(root,first,second)=>{
 const a=directChild(root,first),b=directChild(root,second);
 assert.ok(a&&b,'Both items must remain in the rendered content');
 assert.ok(root.children.indexOf(a)<root.children.indexOf(b),'Primary model content must precede source notes');
};
const sectionFor=(root,heading)=>{
 const title=root.querySelectorAll('h3').find(node=>node.textContent===heading);
 assert.ok(title,heading+' must remain available');
 return title.parent;
};
const closedNotes=(root,selector)=>{
 const notes=root.querySelectorAll(selector);
 assert.equal(notes.length,1,'Research must have one disclosure entry point');
 assert.equal(notes[0].tagName,'DETAILS');
 assert.equal(notes[0].open,false,'Source notes must be collapsed when a model is opened');
 assert.ok(notes[0].querySelector('summary')?.textContent,'The disclosure needs a readable summary');
 return notes[0];
};

test('prefix source notes follow the model action while preserving long guide and edition content',async()=>{
 const h=await createDetailHarness(catalog,index);
 for(const id of ['GWR-B3000SC-1AER','GMC-2500D-1A','MRG-B5000SA-2','GPW-2000TFB-1A']){
  const decoded=decodeModel(id,catalog);
  h.query(id);h.render();
  const root=h.roots.get('#prefix-result'),notes=closedNotes(root,'.prefix-source-notes');
  const action=root.querySelectorAll('button').find(button=>/Open (?:watch specifications|indexed model record)/.test(button.textContent));
  assert.ok(action,id+' must provide a model action');before(root,action,notes);
  assert.equal(root.children.at(-1),notes,'Source notes must finish the prefix result');
  const expected=[...(decoded.guideNotes||[]),...(decoded.editionNotes||[])];
  assert.equal(notes.querySelectorAll('.guide-context').length,expected.length,id);
  assert.equal(root.querySelectorAll('.guide-context').length,expected.length,'Every note must live inside the disclosure');
  for(const item of expected)assert.ok(notes.textContent.includes(englishText(item.text||item.description)),id+' must retain its source note');
  for(const item of decoded.editionNotes||[])assert.ok(notes.querySelectorAll('a').some(anchor=>anchor.href===item.source),'Edition citation must remain accessible');
 }
 h.query('MRG-B5000SA-2');h.render();
 assert.ok(h.roots.get('#prefix-result').querySelectorAll('.guide-context').length>10,'Exercise the long generic guide result');
});

test('creator videos remain visible before prefix notes and the specification action still opens the watch',async()=>{
 const h=await createDetailHarness(catalog,index);h.query('GPW-2000TFB-1A');h.render();
 const root=h.roots.get('#prefix-result'),notes=closedNotes(root,'.prefix-source-notes'),videos=root.querySelector('.creator-videos');
 assert.ok(videos);assert.equal(within(videos,notes),false);before(root,videos,notes);
 assert.ok(videos.querySelectorAll('a').some(anchor=>anchor.href==='https://www.youtube.com/playlist?list=PLDqbRJ4qDRs0'));
 root.querySelectorAll('button').find(button=>button.textContent==='Open watch specifications').click();
 assert.equal(h.dialog.open,true);assert.equal(h.body.querySelector('h2').textContent,'GPW-2000TFB-1A');
});

test('watch and module specifications precede one closed source group at the end of the dialog',async()=>{
 const h=await createDetailHarness(catalog,index);
 for(const id of ['GWR-B3000SC-1AER','GMC-2500D-1A','GPW-2000TFB-1A']){
  h.open(id,false);
  const notes=closedNotes(h.body,'.detail-source-notes'),watch=sectionFor(h.body,'Watch specifications'),module=sectionFor(h.body,'Module functions');
  assert.equal(within(watch,notes),false);assert.equal(within(module,notes),false);
  before(h.body,watch,module);before(h.body,module,notes);
  const parts=sectionFor(h.body,'Parts & service');before(h.body,module,parts);before(h.body,parts,notes);
  assert.equal(h.body.children.at(-1),notes,'Source notes must finish the dialog');
  assert.ok(watch.querySelectorAll('.fact').length,'Actual watch fields must remain directly available');
  assert.ok(module.querySelectorAll('.module-option').length,'The fitted module profile must remain available');
  const sources=sectionFor(h.body,'Identifier sources');assert.ok(within(sources,notes));
  assert.ok(sources.querySelectorAll('a').some(anchor=>anchor.href?.includes('/blob/main/')),'Identifier source citations must remain usable');
 }
});

test('SC availability stays visible while exact research, citations and variant selection remain in source notes',async()=>{
 const h=await createDetailHarness(catalog,index);h.open('GWR-B3000SC-1AER',false);
 const notes=closedNotes(h.body,'.detail-source-notes'),availability=h.body.querySelector('.availability-observation');
 assert.ok(availability);assert.equal(within(availability,notes),false);
 assert.match(availability.textContent,/Officially available in United Kingdom/);assert.match(availability.textContent,/2026-12-09/);assert.match(availability.textContent,/GBP 920/);
 before(h.body,availability,notes);
 const monthly=notes.querySelector('.novdec2026-detail');assert.ok(monthly);
 assert.match(monthly.textContent,/November–December 2026 · exact model research/);
 assert.ok(monthly.querySelectorAll('a').some(anchor=>anchor.href?.includes('casio.com/')),'Official research citations must remain in the disclosure');
 assert.ok(within(sectionFor(h.body,'Current 2026 master specifications and corrections'),notes));
 const comparison=notes.querySelector('.gwr-family-comparison');assert.ok(comparison);
 const variants=monthly.querySelectorAll('.novdec2026-variant');assert.ok(variants.length>1);
 const target=variants.find(button=>button.textContent==='LF-40W-2A');assert.ok(target);target.click();
 assert.equal(h.body.querySelector('h2').textContent,'LF-40W-2A');closedNotes(h.body,'.detail-source-notes');
});

test('expanded 2500 research is contained by the closed source group and its variants still open',async()=>{
 const h=await createDetailHarness(catalog,index);h.open('GMC-2500D-1A',false);
 const notes=closedNotes(h.body,'.detail-source-notes'),research=notes.querySelector('.series2500-detail');
 assert.ok(research);assert.match(research.textContent,/G-SHOCK 2500 · exact variant and Module 5757/);
 assert.ok(research.querySelectorAll('details').some(detail=>detail.open),'Exercise nested research that would otherwise start expanded');
 assert.match(research.textContent,/Exact specifications, ordered code breakdown and sources/);
 const target=research.querySelectorAll('.series2500-variant').find(button=>button.textContent.startsWith('GMC-2500D-1A2 ·'));assert.ok(target);target.click();
 assert.equal(h.body.querySelector('h2').textContent,'GMC-2500D-1A2');closedNotes(h.body,'.detail-source-notes');
 h.open('GPW-2000TFB-1A',false);
 const videos=h.body.querySelector('.creator-videos'),videoNotes=closedNotes(h.body,'.detail-source-notes');
 assert.ok(videos);assert.equal(within(videos,videoNotes),false);before(h.body,videos,videoNotes);
});
