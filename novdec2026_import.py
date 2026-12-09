"""Reconcile dated regional November/December observations without sibling specifications."""
import argparse,copy,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
import specs
REFERENCE='research/supplied-novdec2026-2026-12-08.json'
IMPORT='imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-novdec2026.json'
WEB='web/novdec2026-data.mjs'
MASTER='research/supplied-2026-master-corrections-2026-11-17.json'
FIELD='novdec2026_evidence'

def fact(notes,identifier,field,value,source_ids=(),scope='',locator=None):
    sources=[{'kind':'user_provided','provided_by':notes['provided_by'],'permission':'user_provided','reference':REFERENCE,'source_sha256':specs.digest(notes),'accessed':notes.get('updated',notes['received']),'locator':locator or identifier+' / '+field,'evidence':scope or identifier+': '+field+' = '+json.dumps(value,ensure_ascii=False)}]
    for source_id in source_ids:
        source=notes['sources'].get(source_id,{});url=source.get('url');host=urlsplit(url).hostname if url else None
        official=host and any(host==d or host.endswith('.'+d) for d in ['casio.com','casio.jp','casio.co.jp','casio.com.cn','casio-europe.com'])
        if official and url.startswith('https://'):
            sources.append({'kind':'web','permission':'official_public_reference','url':url,'accessed':source.get('independent_check',{}).get('checked_on',notes['received']),'locator':identifier+' / '+field,'evidence':scope or source.get('scope','Exact official-source observation'),'scope_note':'Regional/product identity and field-level checks have separate scope; a URL alone does not authenticate all specifications.'})
    return {'value':copy.deepcopy(value),'uncertainty':scope or 'Regional observation, not necessarily first worldwide release; unknown physical fields are not inherited.','sources':sources}

def payload(root):
    notes=specs.load(root/REFERENCE);records=[]
    for claim in notes['claims']:
        value=claim['value'];records.append({'kind':claim['kind'],'id':claim['id'],'specs':{claim['field']:fact(notes,claim['id'],claim['field'],value,value.get('source_ids',[]),'Official-source regional observations with exact-model checked fields; dates retain market and scheduled/preorder/lottery status.',claim['source_locator'])}})
    rows=[*notes['variants'],*notes['status_updates']];aliases={alias:row['model'] for row in rows for alias in row['aliases']};ids=list(dict.fromkeys([*[row['model'] for row in rows],*aliases]));updates=[]
    for row in rows:
        values={'series':row['family']}
        if row['aliases']:values['supplied_aliases']=row['aliases']
        # Only independently checked fields authorize active physical or fitted-module updates.
        if row.get('module_number') is not None:values['module_id']=str(row['module_number'])
        for field,value in row.get('checked_fields',{}).items():
            if field in {'dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish'} and value is not None:values[field]=value
        # A regional listing month is not promoted into a worldwide release date scalar.
        for field,value in values.items():
            scope='Exact model '+row['model']+'. '+('Manufacturer field checked on this exact product; no sibling inheritance. ' if field in row.get('checked_fields',{}) or field=='module_id' else 'Family/reference presentation only. ')+'Regional new-listing, preorder, lottery and future schedules do not establish a common global launch day.'
            updates.append({'kind':'model','id':row['model'],'field':field,'fact':fact(notes,row['model'],field,value,[row.get('field_evidence',{}).get('module_number' if field=='module_id' else field,{}).get('source_id')] if row.get('field_evidence',{}).get('module_number' if field=='module_id' else field,{}).get('source_id') else row['source_ids'],scope,row['source_input_locator']+' / '+field)})
    data={'schema_version':1,'source_reference':REFERENCE,'source_sha256':specs.digest(notes),'source_file_sha256':hashlib.sha256((root/REFERENCE).read_bytes()).hexdigest(),'received':notes['received'],'updated':notes.get('updated',notes['received']),'availability_updates':notes.get('availability_updates',[]),'archive_checks':notes.get('archive_checks',[]),'watch_identifiers':ids,'physical_model_ids':notes['physical_model_ids'],'clock_identifiers':[],'uncertain_identifiers':[],'identifier_occurrences':ids,'category_resolutions':dict.fromkeys(ids,'watch'),'records':[{'kind':r['kind'],'id':r['id'],'specs':{field:f['value'] for field,f in r['specs'].items()}} for r in records],'updates':updates,'variants':notes['variants'],'status_updates':notes['status_updates'],'aliases':aliases,'sources':notes['sources'],'already_present':notes['already_present'],'cautions':notes['cautions'],'reconciliation':notes['reconciliation'],'independent_source_checks':notes.get('independent_source_checks',[])}
    return records,data

def apply_to_catalog(catalog,root):
    _,data=payload(root);history=copy.deepcopy(catalog.get('report',{}).get('novdec2026_update',{}).get('superseded_or_retained',[]))
    def remember(change):
        if change not in history:history.append(copy.deepcopy(change))
    prior_models=set(data['reconciliation']['existing_models'])
    physical_fields={'dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_m','water_resistance_bar','color','case_finish'}
    for update in data['updates']:
        model=catalog['models'][update['id']];field=update['field'];current=model['specs'].get(field);incoming=update['fact']
        if current and current.get('status')=='verified':
            if current['value']!=incoming['value']:remember({'kind':'model','id':update['id'],'field':field,'retained_verified':True,'incoming':copy.deepcopy(incoming)})
            continue
        # An exact page can use a shorter label than earlier model-specific research.
        # Keep existing nonmissing detail for the three reconciled physical watches;
        # retain the new observation in dated evidence rather than downgrading it.
        if update['id'] in prior_models and field in physical_fields and current and current.get('value') is not None and current['value']!=incoming['value']:
            remember({'kind':'model','id':update['id'],'field':field,'retained_prior_detail':True,'retained_fact':copy.deepcopy(current),'incoming':copy.deepcopy(incoming),'reason':'Prior model-specific physical detail retained; newer differing/generic wording remains a separate exact-page observation','date':data.get('updated',data['received'])})
            continue
        if field=='module_id' and model['specs'].get('module_candidates'):
            remember({'kind':'model','id':update['id'],'field':field,'retained_ambiguous':True,'incoming':copy.deepcopy(incoming)});continue
        if field=='supplied_aliases' and current:
            incoming=copy.deepcopy(incoming);incoming['value']=list(dict.fromkeys([*current['value'],*incoming['value']]))
        if current and current['value']==incoming['value']:
            additions=[source for source in incoming['sources'] if source not in current['sources']]
            if additions:remember({'kind':'model','id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'reason':'Additional exact-scope corroboration; value unchanged','date':data['received']})
            current['sources'].extend(copy.deepcopy(additions));continue
        if current:remember({'kind':'model','id':update['id'],'field':field,'superseded_fact':copy.deepcopy(current),'new':copy.deepcopy(incoming),'date':data['received']})
        model['specs'][field]={**copy.deepcopy(incoming),'status':'pending_review'}
    catalog['report']['novdec2026_update']={**copy.deepcopy(data['reconciliation']),'source_reference':REFERENCE,'superseded_or_retained':history}
    return catalog

def _decoded_parts(parts):
    roles={'prefix':'family_prefix','pre_series_modifier':'pre_series_modifier','series':'series_number','post_series_modifier':'post_series_modifier','color_config':'color_design_code','market_suffix':'regional_reference','regional_suffix':'regional_reference'}
    decoded={}
    for part in parts:
        role=roles.get(part['role'])
        if role:decoded[role]={'code':part['code'],'meaning':part['interpretation'],'evidence':part['certainty']}
    return decoded

def _apply_availability_updates(master,notes,path):
    """Append dated retail observations without changing physical identity or older market history."""
    changed=False
    for observation in notes.get('availability_updates',[]):
        event_key='GWR-B3000SC UK retail availability observation2026-12-09';checksum=observation['source_sha256']
        if any(e.get('type')==event_key and e.get('source_sha256')==checksum for e in master['update_history']):continue
        record=next(r for r in master['models'] if r['model']==observation['model']);old=copy.deepcopy(record);alias=observation.get('documented_regional_reference')
        record['latest_availability_observation']=copy.deepcopy(observation);record['release_status_as_of_2026_12_09']='officially_available_in_uk_other_markets_separate';record['latest_regional_observation_as_of_2026_12_09']=copy.deepcopy(observation)
        record['regional_evidence']=list(record.get('regional_evidence',[]))+[copy.deepcopy(observation)]
        if alias:
            record['regional_aliases']=list(dict.fromkeys([*record.get('regional_aliases',[]),alias]));record.setdefault('regional_references_verified',[]).append({'model_reference':alias,'region':'United Kingdom','source_url':observation['source_url'],'checked_on':observation['checked_on'],'separate_physical_watch':False,'evidence':'Exact official UK product JSON-LD SKU; physical identity retained'})
        master['dated_field_changes'].append({'model':record['model'],'field':'regional_availability_uk_2026_12_09','previous_value':old,'new_value':copy.deepcopy(record),'date':observation['checked_on'],'reason':'New exact UK manufacturer retail availability observation; preserve Japan schedule and earlier UK catalog month','source_url':observation['source_url'],'source_sha256':checksum})
        master['update_history'].append({'type':event_key,'date':observation['checked_on'],'source_sha256':checksum,'starting_records':len(master['models']),'resulting_records':len(master['models']),'newly_added_models':0,'updated_models':[record['model']],'new_documented_regional_references':[alias] if alias else [],'market_scope':'United Kingdom only; Japan and worldwide release status are not inferred'})
        master['received']=observation['checked_on'];changed=True
    if changed:path.write_text(json.dumps(master,ensure_ascii=False,indent=2)+'\n')
    return master

def update_master(root):
    """Append only missing physical identities and preserve full dated snapshots for changes."""
    notes=specs.load(root/REFERENCE);path=root/MASTER;master=specs.load(path);event_key='November/December regional-source reconciliation2026-12-08';checksum=notes['source_documents'][0]['sha256']
    if any(e.get('type')==event_key and e.get('source_document_sha256')==checksum for e in master['update_history']):return _apply_availability_updates(master,notes,path)
    prior_ids={r['model'] for r in master['models']};by_id={r['model']:r for r in master['models']};new_ids=[];updated=[]
    for row in notes['variants']:
        identifier=row['model'];old=copy.deepcopy(by_id.get(identifier));record=by_id.get(identifier)
        if record is None:
            record={'model':identifier,'brand_line':row['brand_line'],'release_year':2026,'release_month':row['month_in_research'],'release_date_scope':'Regional listing/announcement observation; not first worldwide launch','market':row['documented_market'],'description':row['description'],'source_url':row['source_url'],'official_product_url':row['official_product_url'],'module_number':None,'model_specific_measurements':{},'model_code_breakdown':[{'component':p['code'],'kind':p['role'],'interpretation':p['interpretation'],'confidence':p['certainty']} for p in row['reference_parts']],'decoded_model_code':_decoded_parts(row['reference_parts']),'prefer_supplied_interpretations':True,'source_confidence':'Official model identity/source observation; field-level verification is separately scoped','outstanding_model_specific_verification_fields':['First worldwide launch date','Untranscribed exact specifications']};master['models'].append(record);by_id[identifier]=record;new_ids.append(identifier)
        else:updated.append(identifier)
        record['latest_regional_observation_as_of_2026_12_08']=copy.deepcopy(row)
        record['release_status_as_of_2026_12_08']=row['release_status_research_2026_12_08'];record['regional_evidence']=list(record.get('regional_evidence',[]))+[e for e in row['regional_evidence'] if e not in record.get('regional_evidence',[])];record['regional_aliases']=list(dict.fromkeys([*record.get('regional_aliases',[]),*row['aliases']]))
        record['regional_reference_claims_2026_12_08']=[{'model_reference':alias,'source_url':row['source_url'],'scope':'Same physical model; supplied/documented regional reference, source confidence separately recorded'} for alias in row['aliases']]
        # Existing detailed physical and function records are not replaced by packet nulls.
        if row.get('module_number') is not None and record.get('module_number') is None:record['module_number']=str(row['module_number'])
        physical=row.get('checked_fields',{});m=record.setdefault('model_specific_measurements',{})
        if physical.get('dimensions_mm'):
            for field,key in [('length_mm','length'),('width_mm','width'),('thickness_mm','thickness')]:
                if m.get(field) is None:m[field]=physical['dimensions_mm'][key]
        if physical.get('weight_g') is not None and m.get('weight_g') is None:m['weight_g']=physical['weight_g']
        if old is None and physical:
            record['official_model_specifications']={key:physical[field] for field,key in [('case_material','case_bezel_material'),('band_material','band_material'),('glass','crystal'),('water_resistance_rating','water_resistance')] if physical.get(field) is not None};record['official_model_specifications'].update(verified_from=row['source_url'],checked_on=notes['received'],scope='Exact product field transcription checked; does not authorize sibling inheritance or a universal release date')
        record['novdec_field_verification_2026_12_08']=copy.deepcopy(row.get('field_evidence',{}))
        master['dated_field_changes'].append({'model':identifier,'field':'novdec_regional_observation','previous_value':old,'new_value':copy.deepcopy(record),'date':notes['received'],'reason':'Add exact missing physical identity' if old is None else 'Add latest regional observation without replacing existing detailed research','source_url':row['source_url'],'source_document_sha256':checksum})
    for row in notes['status_updates']:
        record=by_id[row['model']];old=copy.deepcopy(record);record['release_status_as_of_2026_12_08']=row['release_status_research_2026_12_08'];record['latest_release_status_as_of_2026_12_08']=copy.deepcopy(row);record['regional_evidence']=list(record.get('regional_evidence',[]))+[e for e in row['regional_evidence'] if e not in record.get('regional_evidence',[])];record['regional_aliases']=list(dict.fromkeys([*record.get('regional_aliases',[]),*row['aliases']]))
        if row.get('scheduled_release_date'):
            record['scheduled_release_date']=row['scheduled_release_date'];record['scheduled_release_market']=row['scheduled_release_market'];record['release_month']='December';record['future_as_of_2026_12_08']=True;record['postponement_history']=list(record.get('postponement_history',[]))+copy.deepcopy(row['postponement_history']);record['description']=record.get('description','')+'; Japan rescheduled for December11,2026, still future as of December8.'
        master['dated_field_changes'].append({'model':row['model'],'field':'novdec_existing_record_status','previous_value':old,'new_value':copy.deepcopy(record),'date':notes['received'],'reason':row['action'],'source_url':row['source_url'],'source_document_sha256':checksum})
    expected=notes['reconciliation'];actual_new=set(by_id)-prior_ids
    if actual_new!=set(expected['new_models']) or len(by_id)!=expected['resulting_master_records']:raise ValueError('Current master does not match reconciled physical identity delta')
    master['received']=notes['received'];master['status']='Cumulative2026 database; '+str(len(by_id))+' canonical records after exact-key and documented regional-reference reconciliation. Historical source snapshots and partial verification limits remain explicit.';master['supplemental_sources'].append({'filename':notes['source_documents'][0]['filename'],'sha256':checksum,'received':notes['received'],'reference':REFERENCE,'new_physical_models':len(new_ids),'existing_physical_observations':len(updated),'existing_status_updates':len(notes['status_updates'])});master['update_history'].append({'type':event_key,'date':notes['received'],'source_document_sha256':checksum,'starting_records':len(prior_ids),'resulting_records':len(by_id),'newly_added_models':len(new_ids),'added_models':new_ids,'updated_models':updated,'status_updates':[r['model'] for r in notes['status_updates']],'regional_alias_policy':'Preserve known physical canonical keys; market endings remain references, not additional watches','release_scope':'Regional listing/announcement observations, not automatically first worldwide launches'});path.write_text(json.dumps(master,ensure_ascii=False,indent=2)+'\n');return _apply_availability_updates(master,notes,path)

def artifacts(root):
    records,data=payload(root);return {IMPORT:json.dumps(records,ensure_ascii=False,indent=2)+'\n',WEB:'export const novdec2026='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');parser.add_argument('--update-master',action='store_true');args=parser.parse_args();root=Path(__file__).resolve().parent
    if args.update_master:update_master(root)
    for name,text in artifacts(root).items():
        path=root/name
        if args.check:
            if path.read_text()!=text:raise ValueError('Stale Nov/Dec source artifact: '+name)
        else:path.write_text(text)
if __name__=='__main__':main()
