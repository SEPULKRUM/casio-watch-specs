"""Import the scoped Module 3410 registry without inheriting watch exteriors."""
import argparse,copy,hashlib,json
from pathlib import Path
import specs
from series_pdf_import import convert
REFERENCE='research/supplied-rangeman3410-2026-12-02.json'
IMPORT='imports/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-rangeman3410.json'
WEB='web/rangeman3410-data.mjs'
FIELD='rangeman_3410_evidence'
def fact(n,id,field,value,refs,scope):
 sources=[{'kind':'user_provided','provided_by':n['provided_by'],'permission':'user_provided','reference':REFERENCE,'source_sha256':specs.digest(n),'accessed':n['received'],'locator':id+' / exact '+field,'evidence':scope}]
 for ref in refs:
  source=n['sources'][ref-1];sources.append({'kind':'web','url':source['url'],'accessed':n['received'],'locator':id+' / '+field,'evidence':scope,'scope_note':source['classification']+'; source check: '+str(source.get('http_status',source.get('error','supplied citation')))})
 return {'value':value,'uncertainty':scope,'sources':sources}
def payload(root):
 n=specs.load(root/REFERENCE);records=convert(n,REFERENCE,uncertainty='Scoped supplied Rangeman research. Official facts, paired-model interpretations and reported private issues retain separate confidence; no platform exterior inheritance.')
 aliases={alias:r['model'] for r in n['variants'] for alias in r['aliases']};canon=set(n['models'])
 for alias,id in aliases.items():
  if alias not in {r['id'] for r in records}:records.append({'kind':'model','id':alias,'specs':{FIELD:fact(n,alias,FIELD,{'model':alias,'related_canonical_model':id,'scope':'Documented market/short reference, not another physical configuration'},[], 'Alias lookup only; physical data remain on the canonical watch')}})
 updates=[]
 for row in n['variants']:
  id=row['model'];values={'series':'G-SHOCK','module_id':'3410','supplied_aliases':row['aliases'],'release_date':{'date':row['release_date'],'precision':row['release_date_precision'],'region':row['release_region']}}
  if row['band_type']:values['band_material']=row['band_type']
  if row['lcd_polarity']:values['display_polarity']=row['lcd_polarity']
  for field,value in row.get('independently_checked_physical_specifications',{}).items():values[field]=value
  for field,value in values.items():
   refs=row.get('physical_source_ids',row['source_ids']) if field in row.get('independently_checked_physical_specifications',{}) else row['source_ids']
   scope=('Reported private issue; caseback and fitted module confirmation pending. ' if 'FSD' in id else '')+'Exact supplied variant scope: '+row['verification_status']+'. Source IDs '+str(refs)+'. No other configuration is used to infer physical specifications.'
   updates.append({'kind':'model','id':id,'field':field,'fact':fact(n,id,field,value,refs,scope)})
 for field,value in n['module_specifications'].items():updates.append({'kind':'module','id':'3410','field':field,'fact':fact(n,'3410',field,value,[21] if field=='battery_cell' else [1,2,3],'QW-3410 movement functions; manual takes priority over the anniversary stopwatch typo. Cell designation is from the service-manual reproduction, not the consumer guide.')})
 ids=n['models']+list(aliases);data={'schema_version':1,'source_reference':REFERENCE,'source_sha256':specs.digest(n),'source_file_sha256':hashlib.sha256((root/REFERENCE).read_bytes()).hexdigest(),'received':n['received'],'watch_identifiers':ids,'clock_identifiers':[],'identifier_occurrences':ids,'category_resolutions':dict.fromkeys(ids,'watch'),'records':[{'kind':r['kind'],'id':r['id'],'specs':{k:f['value'] for k,f in r['specs'].items()}} for r in records],'updates':updates,'variants':n['variants'],'aliases':aliases,'cautions':n['cautions'],'sources':n['sources'],'excluded_module_mappings':n['excluded_module_mappings']}
 return records,data

def apply_to_catalog(catalog,root):
 _,data=payload(root);history=[]
 for u in data['updates']:
  m=catalog['modules' if u['kind']=='module' else 'models'][u['id']];current=m['specs'].get(u['field']);incoming=u['fact']
  if current and current['status']=='verified':
   if current['value']!=incoming['value']:history.append({'kind':u['kind'],'id':u['id'],'field':u['field'],'retained_verified':True,'incoming':incoming})
   continue
  if current and current['value']==incoming['value']:
   additions=[source for source in incoming['sources'] if source not in current['sources']]
   if additions:history.append({'kind':u['kind'],'id':u['id'],'field':u['field'],'superseded_fact':copy.deepcopy(current),'reason':'Additional exact-scope corroborating citations; value unchanged','date':data['received']})
   for source in incoming['sources']:
    if source not in current['sources']:current['sources'].append(copy.deepcopy(source))
   continue
  if current:history.append({'kind':u['kind'],'id':u['id'],'field':u['field'],'superseded_fact':copy.deepcopy(current),'new':copy.deepcopy(incoming),'date':data['received']})
  m['specs'][u['field']]={**copy.deepcopy(incoming),'status':'pending_review'}
  if u['field']=='module_id':m['specs'].pop('module_candidates',None)
 catalog['report']['rangeman3410_update']={'physical_configurations_in_scope':31,'source_reference':REFERENCE,'superseded_or_retained':history}
 return catalog

def artifacts(root):
 records,data=payload(root);return {IMPORT:json.dumps(records,ensure_ascii=False,indent=2)+'\n',WEB:'export const rangeman3410='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args();root=Path(__file__).resolve().parent
 for name,text in artifacts(root).items():
  f=root/name
  if args.check:
   if f.read_text()!=text:raise ValueError('Stale Module 3410 addendum: '+name)
  else:f.write_text(text)
if __name__=='__main__':main()
