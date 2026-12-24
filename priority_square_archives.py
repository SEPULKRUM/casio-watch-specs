"""Package only the 56 existing archived-square reviewed facts for older sites.

The current source catalog already contains the reviewed objects. Checking uses
present tracked inputs and works in a depth-one checkout; the fixed commit is
provenance, never a requirement to fetch old Git history.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SOURCE_COMMIT='0676e1b463a3d512c78fa41f4376c6566bca638e'
REFERENCE='research/legacy-square-archive-source-checks-2026-12-21.json'
IDS=['GW-M5610-1B','GW-M5610BA-1','GW-M5610BC-1','GW-M5610MD-7','GW-M5610NV-2','GW-M5610R-1','GW-M5610RB-4']
FIELDS=['dimensions_mm','weight_g','case_material','band_material','glass','water_resistance_rating','water_resistance_bar','module_id']
EXPECTED_FACTS_SHA256='c757c9f68cfac26f7aab8b72eaf7815576d11f19d071c134f619a26ae7743a6a'
OUTPUT=ROOT/'web/priority-square-archives-data.mjs'

def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def build():
    catalog=json.loads((ROOT/'data/catalog.json').read_text())
    proof_bytes=(ROOT/REFERENCE).read_bytes();proof=json.loads(proof_bytes)
    assert proof['method']=='automated_source_cross_check'
    assert proof['checked_on']=='2026-12-21'
    by_id={row['id']:row for row in proof['models']}
    rows=[]
    for identifier in IDS:
        evidence=by_id[identifier]
        checks={row['field']:row for row in evidence['field_checks']}
        facts={field:catalog['models'][identifier]['specs'][field] for field in FIELDS}
        for field,fact in facts.items():
            assert fact['status']=='verified',(identifier,field)
            assert fact['candidate_sha256']==evidence['candidate_sha256']
            assert checks[field]['result']=='matched' and checks[field]['catalog_value']==fact['value']
            review=fact['review']
            assert review['evidence_reference']==REFERENCE and review['evidence_sha256']==digest(proof)
            assert review['checked_on']=='2026-12-21' and review['method']=='automated_source_cross_check'
            assert fact['sources'][0]['displayed_model']==identifier+'JF'
        rows.append({'id':identifier,'specs':facts})
    assert digest(rows)==EXPECTED_FACTS_SHA256,'The fixed archived review changed; review this bounded payload deliberately.'
    return {'schema_version':1,'source_commit':SOURCE_COMMIT,'checked_on':proof['checked_on'],'source_reference':REFERENCE,'source_file_sha256':hashlib.sha256(proof_bytes).hexdigest(),'source_sha256':digest(proof),'facts_sha256':digest(rows),'fields':FIELDS,'models':rows,'review_evidence_references':[REFERENCE],'scope':'Existing automated exact archived Casio Japan review of seven original-module GW-M5610 variants. Exact 56 reviewed fact objects only; no new verification, sibling inheritance, module functions, color or release-date promotion.'}

def render():return 'export const prioritySquareArchives='+json.dumps(build(),ensure_ascii=False,separators=(',',':'))+';\n'

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    expected=render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=expected:raise SystemExit('Generated priority-square-archives data is stale.')
        print('Priority-square archive payload matches the existing 56 reviewed facts.')
    else:OUTPUT.write_text(expected);print(OUTPUT.relative_to(ROOT))
