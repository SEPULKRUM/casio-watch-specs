import {ws1900,ws1900Record,ws1900MainRecord,ws1900GuideSource,ws1900Segment} from './ws1900.mjs';
const compact=value=>String(value||'').toUpperCase().replace(/[^A-Z0-9]/g,'');
const source='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/'+ws1900.source_reference;
// This interpretation layer never writes technical facts. Historical and unrelated
// H usages retain their existing decoding; only comparable Standard watches qualify.
export function applyStandardCaseInterpretations(result,data){
 if(!result?.recognized||result.historicalReference||result.novdec2026||result.mnt||result.module3525||!['WS','W','AE'].includes(result.prefix)||ws1900MainRecord(result.normalized))return result;
 const id=result.normalized,row=ws1900Record(id),exact=result.exact||data?.models?.[id];
 if(exact?.specs?.catalog_year||String(exact?.specs?.reference_scope?.value||'').startsWith('2011'))return result;
 const match=compact(id).slice(result.prefix.length).match(/^(\d+)([A-Z]*H[A-Z]*)([1-9])([A-Z]+)$/);
 if(!match)return result;
 const [,number,tail,color,ending]=match,caseFact=exact?.specs?.case_material;
 const comparable=row&&ws1900.context_examples.includes(row);
 if(!comparable&&(!caseFact||!(caseFact.status==='verified'||caseFact.sources?.length)))return result;
 const actual=caseFact?.value??row?.checked_case_material;
 const conflict=Boolean(actual&&!/resin/i.test(String(actual)));
 const prefix=result.segments.find(item=>item.type==='prefix')||{token:result.prefix,type:'prefix',title:'Model family'};
 const segments=[result.prefix==='WS'?ws1900Segment({code:'WS',role:'prefix'},row):{...prefix}];
 segments.push({token:number,type:'series',title:'Model series',description:number+' is the series designation, not a production year, module number or depth rating.',status:'Model identifier'});
 for(const token of tail){
  if(token==='H')segments.push({token,type:'series-suffix',title:'Resin case (working interpretation)',description:'Owner-approved provisional H reading: resin case in comparable modern Casio Standard model codes. This is not an official universal definition and does not establish band material.'+(conflict?' This reading conflicts with the recorded exact case specification: '+actual+'. The specification is preserved.':!actual?' The exact case material for this colorway has not been confirmed.':' The separately recorded exact case specification is '+actual+'.'),status:'community_interpretation',source,caseConflict:conflict,scopedInterpretation:true});
  else if(['D','B','L'].includes(token))segments.push({token,type:'series-suffix',title:'Band code · contextual guide',description:token==='D'?'Casio’s guide lists D as Metal for the band. '+(row?.model==='AE-1200WHD-1AV'?'Stainless steel is separately documented for this exact AE-1200WHD example.':'The AE-1200WHD comparison separately has a documented stainless steel bracelet; its material is not assigned to this watch by the letter alone.'):token==='B'?'Casio’s guide lists B as Nylon using a W-89HB example. '+(row?.model==='W-89HB-5AV'?'This exact W-89HB-5AV page labels its band Leather/Cloth and Cloth Band; a specific nylon fiber composition is not independently established.':'The separately checked W-89HB-5AV comparison has Leather/Cloth and Cloth Band labels. Neither its material nor a particular fiber composition is assigned to this watch by the code alone.'):'Casio’s guide lists L as Leather and illustrates W-89HL-2AV. '+(row?.model==='W-89HL-2AV'?'The exact case material remains unconfirmed.':'That comparison does not establish this watch’s exact case or band material.'),status:'official_observed',source:ws1900GuideSource(),scopedInterpretation:true});
  else segments.push({token,type:'series-suffix',title:'Series designation',description:'This letter is retained as part of the exact series designation. Its individual meaning has not been established for this model.',status:'unverified'});
 }
 segments.push({token:color,type:'variant',title:'Color / configuration',description:'Color / configuration code for this reference. Exact appearance follows the individual model’s sources.',status:'Model identifier'});
 // Keep every entered letter; never turn V into a regional ending or append it to an A-only alias.
 let remaining=ending;
 if(remaining.startsWith('A')){segments.push({token:'A',type:'order',title:'First sub-variant / trim identifier',description:'Owner-approved working reading for A; not an official universal definition.',status:'community_interpretation',source});remaining=remaining.slice(1)}
 if(remaining.startsWith('V')){segments.push(ws1900Segment({code:'V',role:'dial_code'},row));remaining=remaining.slice(1)}
 if(remaining)segments.push({token:remaining,type:'market',title:'Reference ending',description:'Remaining reference ending; its exact market context needs its own documentation.',status:'unverified'});
 const guideNotes=[...(result.guideNotes||[]),{text:row?.details?.function_scope||'Case-letter interpretation is separate from exact band, display, functions and water resistance. No depth rating or tide function is inferred.',source}];
 return {...result,segments,guideNotes,...(conflict?{caseInterpretationConflict:{field:'case_material',actual,proposed:'Resin'}}:{})};
}
