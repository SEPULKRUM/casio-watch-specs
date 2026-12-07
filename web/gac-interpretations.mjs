import {exactReferences} from './model-references.mjs';

export const gacInterpretationSource='https://github.com/SEPULKRUM/casio-watch-specs/blob/main/docs/gac-prefix-coverage.md';
const compact=value=>String(value||'').toUpperCase().replace(/[^A-Z0-9]/g,'');

// Restore boundaries only from an exact stored identifier. Numeric compact
// strings can otherwise confuse the series number with the color number.
export function normalizeGacInput(input,data=null,references=null){
 const text=String(input||'').toUpperCase();if(!/^GAC(?:[0-9-]|$)/.test(text)||!/^[A-Z0-9-]+$/.test(text))return input;
 const key=compact(text),ids=new Set(exactReferences(references,text).map(row=>row.id));
 for(const row of Object.values(data?.models||{}))if(compact(row.id)===key)ids.add(row.id);
 if(ids.size===1)return [...ids][0];
 if(/^GAC\d+$/.test(text))return 'GAC-'+text.slice(3);
 return input;
}

// Keep GAC as the matching/storage key. The separate cards explain the
// proposed acronym; they never assign module functions or exterior facts.
export function applyGacInterpretation(result){
 if(result.prefix!=='GAC'||result.exact?.specs?.catalog_year||result.exact?.specs?.reference_scope?.value==='2011_clock_index')return result;
 const index=result.segments.findIndex(segment=>segment.type==='prefix'&&segment.token==='GAC');
 if(index<0)return result; // Exact 2500 interpretations already show G / A / C.
 const common={source:gacInterpretationSource,scopedInterpretation:true};
 result.segments.splice(index,1,
  {...common,type:'prefix',token:'G',title:'G-SHOCK line',description:'G identifies the G-SHOCK line under Casio’s general naming convention. GAC remains the complete family key for matching.',status:'official_observed'},
  {...common,type:'modifier',token:'A',title:'Analog display association',description:'A is read as Analog in the supplied GAC interpretation. Archived Casio GAC-100 and GAC-110 pages describe analog watches, but Casio does not define this individual letter as a universal acronym.',status:'community_interpretation'},
  {...common,type:'modifier',token:'C',title:'Chronograph association',description:'C is read as Chronograph in the supplied GAC interpretation. Archived Casio GAC-100 and GAC-110 pages document chronographs; the letter expansion remains inferred. Functions, module, materials and measurements require exact-model evidence.',status:'community_interpretation'}
 );
 result.guideNotes=[...(result.guideNotes||[]),{text:'GAC is used across multiple G-SHOCK analog chronograph families, including GAC-100, GAC-110 and GAC-2500. The explanatory G / A / C split does not establish the existence, fitted module or specifications of an undocumented model number. Colorways, regional references and uncertain source readings keep their existing identifiers and categories.',source:gacInterpretationSource}];
 return result;
}
