"""Import scoped Charles Darwin collaboration research without variant or module inheritance."""
import argparse,copy,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
import specs
REFERENCE='research/supplied-charles-darwin-2026-12-05.json'
IMPORT='imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-charles-darwin.json'
WEB='web/charles-darwin-data.mjs'
FIELD='charles_darwin_evidence'

def fact(notes,identifier,field,value,source_ids=(),scope='',locator=None):
    """Citations are claims, not a blanket verification decision."""
    sources=[{'kind':'user_provided','provided_by':notes['provided_by'],'permission':'user_provided','reference':REFERENCE,'source_sha256':specs.digest(notes),'accessed':notes['received'],'locator':locator or identifier+' / '+field,'evidence':scope or identifier+': '+field+' = '+json.dumps(value,ensure_ascii=False)}]
    for source_id in source_ids:
        source=notes['sources'].get(source_id,{})
        url=source.get('url');host=urlsplit(url).hostname if url else None
        official=host and any(host==d or host.endswith('.'+d) for d in ['casio.com','casio.jp','casio.co.jp','casio.com.cn','casio-europe.com'])
        if official and url.startswith('https://'):
            sources.append({'kind':'web','permission':'official_public_reference','url':url,'accessed':notes['received'],'locator':identifier+' / '+field,'evidence':scope or source.get('scope','Exact-model source claim'),'scope_note':'Supplied manufacturer citation; identity/content checks are independently scoped, not implied by the URL.'})
    return {'value':copy.deepcopy(value),'uncertainty':scope or 'Owner-supplied researched inventory; exact field scope and unresolved evidence are retained.','sources':sources}

def _record_specs(notes):
    records=[]
    for claim in notes['claims']:
        record=next((r for r in records if r['kind']==claim['kind'] and r['id']==claim['id']),None)
        if record is None:record={'kind':claim['kind'],'id':claim['id'],'specs':{}};records.append(record)
        if claim['field'] in record['specs']:raise ValueError('Duplicate exact claim field')
        value=claim['value'];refs=value.get('source_ids',[])
        if claim['kind']=='module':refs=list(dict.fromkeys(sid for row in value.get('reported_by_model',[]) for sid in row.get('source_ids',[])))
        record['specs'][claim['field']]=fact(notes,claim['id'],claim['field'],value,refs,'Supplied collaboration research; official identity, secondary historical claims and unresolved interpretation remain separately qualified.',claim['source_locator'])
    return records

def payload(root):
    notes=specs.load(root/REFERENCE);records=_record_specs(notes)
    variants=notes['variants'];aliases={alias:row['model'] for row in variants for alias in row['aliases']};ids=notes['models']+list(aliases)
    if len(variants)!=15 or len(set(ids))!=len(ids):raise ValueError('Unexpected collaboration inventory or duplicate identifier')
    if set(notes['models_2026'])!={row['model'] for row in variants if row['year']==2026}:raise ValueError('2026 subset does not match release-year scope')
    updates=[]
    for row in variants:
        identifier=row['model'];candidate=row['collaboration_category']=='candidate';physical=row['watch_specifications']
        values={'series':'G-SHOCK','release_date':{'date':row['release_japan'],'precision':row['release_precision'],'region':'Japan','evidence':row['release_evidence']}}
        if row['aliases']:values['supplied_aliases']=row['aliases']
        if candidate:
            values['reported_module_claim']=row['reported_module_claim']
        elif row.get('module') is not None:
            values['module_id']=str(row['module'])
        if not row['is_historical']:
            for field in ['dimensions_mm','weight_g','glass','band_material']:
                if physical.get(field) is not None:values[field]=physical[field]
            case,bezel=physical.get('case_material'),physical.get('bezel_material')
            if case is not None:values['case_material']=case+' case'+(' / '+bezel+' bezel' if bezel is not None else '')
            if physical.get('water_resistance_m') is not None:values['water_resistance_rating']=str(physical['water_resistance_m'])+' m nominal rating / '+str(physical['water_resistance_m']/10).removesuffix('.0')+' bar'
            if row.get('colors') is not None:values['color']=row['colors']
            if physical.get('lcd_polarity') in ('positive','negative'):values['display_polarity']=physical['lcd_polarity']
        scope=('Historical collaboration candidate; fitted module unresolved. ' if candidate else 'Historical collaboration/module/price claims are secondary; no modern reissue specifications are inherited. ' if row['is_historical'] else 'Exact supplied modern configuration; individual technical claims remain pending field-level source review. ')+'No physical specifications are copied from another variant; module functions are stored separately.'
        for field,value in values.items():updates.append({'kind':'model','id':identifier,'field':field,'fact':fact(notes,identifier,field,value,row['source_ids'],scope,row['source_input_locator']+' / '+field)})
    candidate_ids=[row['model'] for row in variants if row['collaboration_category']=='candidate']
    data={'schema_version':1,'source_reference':REFERENCE,'source_sha256':specs.digest(notes),'source_file_sha256':hashlib.sha256((root/REFERENCE).read_bytes()).hexdigest(),'received':notes['received'],'watch_identifiers':ids,'clock_identifiers':[],'uncertain_identifiers':[],'candidate_collaboration_identifiers':candidate_ids,'identifier_occurrences':ids,'category_resolutions':dict.fromkeys(ids,'watch'),'records':[{'kind':r['kind'],'id':r['id'],'specs':{field:fact['value'] for field,fact in r['specs'].items()}} for r in records],'updates':updates,'variants':variants,'aliases':aliases,'models_2026':notes['models_2026'],'counts':{**notes['counts'],'confirmed_collaboration_subtotal':len(variants)-len(candidate_ids),'candidate_collaboration_subtotal':len(candidate_ids)},'generations':notes['generations'],'foundation':notes['foundation'],'sources':notes['sources'],'cautions':notes['cautions'],'independent_source_checks':notes.get('independent_source_checks',[])}
    return records,data

def apply_to_catalog(catalog,root):
    """Source corrections preserve all prior facts, including new corroboration of equal values."""
    _,data=payload(root);history=[]
    for update in data['updates']:
        model=catalog['models'][update['id']];field=update['field'];current=model['specs'].get(field);incoming=update['fact']
        if current and current.get('status')=='verified':
            if current['value']!=incoming['value']:history.append({'kind':'model','id':update['id'],'field':field,'retained_verified':True,'incoming':copy.deepcopy(incoming)})
            continue
        # A secondary historical module claim cannot erase an existing ambiguous fitted-module record.
        if field=='module_id' and model['specs'].get('module_candidates'):
            history.append({'kind':'model','id':update['id'],'field':field,'retained_ambiguous':True,'incoming':copy.deepcopy(incoming)});continue
        if current and current['value']==incoming['value']:
            additions=[source for source in incoming['sources'] if source not in current['sources']]
            if additions:history.append({'kind':'model','id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'reason':'Additional exact-scope citations; value unchanged','date':data['received']})
            current['sources'].extend(copy.deepcopy(additions));continue
        if current:history.append({'kind':'model','id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'new':copy.deepcopy(incoming),'date':data['received']})
        model['specs'][field]={**copy.deepcopy(incoming),'status':'pending_review'}
    catalog['report']['charles_darwin_update']={'configurations_in_scope':15,'confirmed_collaboration_subtotal':14,'candidate_collaboration_subtotal':1,'year_2026_configurations':2,'source_reference':REFERENCE,'superseded_or_retained':history}
    return catalog

def artifacts(root):
    records,data=payload(root)
    return {IMPORT:json.dumps(records,ensure_ascii=False,indent=2)+'\n',WEB:'export const charlesDarwin='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args();root=Path(__file__).resolve().parent
    for name,text in artifacts(root).items():
        path=root/name
        if args.check:
            if path.read_text()!=text:raise ValueError('Stale Charles Darwin addendum: '+name)
        else:path.write_text(text)
if __name__=='__main__':main()
