"""Reproduce the nine exact 2500-series variants without module/exterior inheritance."""
import argparse,copy,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
import specs
REFERENCE='research/supplied-series2500-2026-12-07.json'
IMPORT='imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-series2500.json'
WEB='web/series2500-data.mjs'
FIELD='series2500_evidence'

def fact(notes,identifier,field,value,source_ids=(),scope='',locator=None):
    sources=[{'kind':'user_provided','provided_by':notes['provided_by'],'permission':'user_provided','reference':REFERENCE,'source_sha256':specs.digest(notes),'accessed':notes['received'],'locator':locator or identifier+' / '+field,'evidence':scope or identifier+': '+field+' = '+json.dumps(value,ensure_ascii=False)}]
    for source_id in source_ids:
        source=notes['sources'].get(source_id,{});url=source.get('url');host=urlsplit(url).hostname if url else None
        official=host and any(host==d or host.endswith('.'+d) for d in ['casio.com','casio.jp','casio.co.jp','casio.com.cn','casio-europe.com'])
        if official and url.startswith('https://'):
            sources.append({'kind':'web','permission':'official_public_reference','url':url,'accessed':notes['received'],'locator':identifier+' / '+field,'evidence':scope or source.get('scope','Exact-model source claim'),'scope_note':'Manufacturer source citation. Independent content-check scope is recorded in the normalized source notes; no blanket verification promotion.'})
    return {'value':copy.deepcopy(value),'uncertainty':scope or 'Supplied researched reference; field-specific source confidence and unresolved literal meanings remain qualified.','sources':sources}

def payload(root):
    notes=specs.load(root/REFERENCE);records=[]
    for claim in notes['claims']:
        value=claim['value'];records.append({'kind':claim['kind'],'id':claim['id'],'specs':{claim['field']:fact(notes,claim['id'],claim['field'],value,value.get('source_ids',[]),'Scoped 2500-series research. Inferred acronym meanings, regional release precision and uncorroborated launch claims remain distinct from checked specifications.',claim['source_locator'])}})
    variants=notes['variants'];aliases={alias:row['model'] for row in variants for alias in row['aliases']};ids=notes['models']+list(aliases)
    if len(variants)!=9 or len(set(ids))!=18:raise ValueError('Expected nine canonical2500 variants and nine distinct JF references')
    if any(row['family_key'] not in ['GAC','GMC'] or row['module_id']!='5757' for row in variants):raise ValueError('Invalid family/module scope')
    if any(''.join(row['prefix_tokens'])!=row['model'].replace('-','') or ''.join(row['jdm_prefix_tokens'])!=row['jdm_model'].replace('-','') for row in variants):raise ValueError('Exact tokenization does not reconstruct a documented reference')
    updates=[]
    for row in variants:
        physical=row['watch_specifications'];values={'series':'G-SHOCK','module_id':'5757','supplied_aliases':row['aliases'],'release_date':{'date':row['release_japan'],'precision':'month','region':'Japan','evidence':'Casio Japanese catalog month; regional Europe/Singapore November7 availability is separately retained'},'dimensions_mm':physical['dimensions_mm'],'weight_g':physical['weight_g'],'case_material':row['case_bezel_material'],'band_material':row['band_material'],'glass':physical['glass'],'water_resistance_rating':'20 bar / 200 m nominal rating','color':row['dial_color']+' dial / '+row['bezel_color']+' bezel'}
        if row['model_modifier']=='G':values['case_finish']='Gold ion-plated stainless steel bezel; exact GMC-2500G-9A configuration'
        for field,value in values.items():
            scope='Exact model '+row['model']+'. Supplied manufacturer specification, independently checked only to the scope recorded with its source. Module functions and exterior facts remain separate; no unrelated variant is used to fill a missing field.'
            updates.append({'kind':'model','id':row['model'],'field':field,'fact':fact(notes,row['model'],field,value,row['source_ids'],scope,row['source_input_locator']+' / '+field)})
    for field,value in notes['module_specifications'].items():
        if field not in specs.MODULE_FIELDS:raise ValueError('Unsupported or physical module field: '+field)
        updates.append({'kind':'module','id':'5757','field':field,'fact':fact(notes,'5757',field,value,['S5','S5_specifications','S1','S6'],'Module5757 function evidence only. Physical case, band, glass, water resistance, size and weight are exact-watch facts. The supplied up-to5year extension is separately qualified and not applied as a verified baseline.','Common specifications / Module5757 / '+field)})
    data={'schema_version':1,'source_reference':REFERENCE,'source_sha256':specs.digest(notes),'source_file_sha256':hashlib.sha256((root/REFERENCE).read_bytes()).hexdigest(),'received':notes['received'],'watch_identifiers':ids,'clock_identifiers':[],'uncertain_identifiers':[],'identifier_occurrences':ids,'category_resolutions':dict.fromkeys(ids,'watch'),'records':[{'kind':r['kind'],'id':r['id'],'specs':{field:fact['value'] for field,fact in r['specs'].items()}} for r in records],'updates':updates,'variants':variants,'aliases':aliases,'counts':notes['counts'],'sources':notes['sources'],'cautions':notes['cautions'],'module_evidence':notes['module_evidence'],'independent_source_checks':notes.get('independent_source_checks',[])}
    return records,data

def apply_to_catalog(catalog,root):
    _,data=payload(root);history=[]
    for update in data['updates']:
        bucket='modules' if update['kind']=='module' else 'models';model=catalog[bucket][update['id']];field=update['field'];current=model['specs'].get(field);incoming=update['fact']
        if current and current.get('status')=='verified':
            if current['value']!=incoming['value']:history.append({'kind':update['kind'],'id':update['id'],'field':field,'retained_verified':True,'incoming':copy.deepcopy(incoming)})
            continue
        if field=='module_id' and model['specs'].get('module_candidates'):
            history.append({'kind':update['kind'],'id':update['id'],'field':field,'retained_ambiguous':True,'incoming':copy.deepcopy(incoming)});continue
        if current and current['value']==incoming['value']:
            additions=[source for source in incoming['sources'] if source not in current['sources']]
            if additions:history.append({'kind':update['kind'],'id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'reason':'Additional exact-scope corroboration; value unchanged','date':data['received']})
            current['sources'].extend(copy.deepcopy(additions));continue
        if current:history.append({'kind':update['kind'],'id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'new':copy.deepcopy(incoming),'date':data['received']})
        model['specs'][field]={**copy.deepcopy(incoming),'status':'pending_review'}
    catalog['report']['series2500_update']={'canonical_configurations_in_scope':9,'documented_JF_references':9,'source_reference':REFERENCE,'superseded_or_retained':history}
    return catalog

def artifacts(root):
    records,data=payload(root);return {IMPORT:json.dumps(records,ensure_ascii=False,indent=2)+'\n',WEB:'export const series2500='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args();root=Path(__file__).resolve().parent
    for name,text in artifacts(root).items():
        path=root/name
        if args.check:
            if path.read_text()!=text:raise ValueError('Stale2500-series source artifact: '+name)
        else:path.write_text(text)
if __name__=='__main__':main()
