# -*- coding: utf-8 -*-
"""Strict, read-only audit of RC20 source tables, without inventing geometry.

The drawing layer KORYFES_DIEKDIKOUMENON is NOT a guaranteed table source.
For a KAEK audit use the genuine RC20 TABLES GeoPackage: KORYFES_YPOD2,
DGMDY_VERTICES_DD and DGMDY_PARTS_CORRECTION.
"""
import json
import math
import re
import sqlite3
from collections import defaultdict
from pathlib import Path


def _part(value):
    if value is None:return None
    s=str(value).strip()
    match=re.fullmatch(r'(?:[ΔδDd]\s*)?(\d+)',s)
    return int(match.group(1)) if match else None


def _float(v):
    try:
        n=float(v)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):return None


TABLE_QUERIES = {
    'DGMDY_PARTS_CORRECTION': (
        'PRAGMA table_info("DGMDY_PARTS_CORRECTION")',
        'SELECT * FROM "DGMDY_PARTS_CORRECTION"',
    ),
    'KORYFES_YPOD2': (
        'PRAGMA table_info("KORYFES_YPOD2")',
        'SELECT * FROM "KORYFES_YPOD2"',
    ),
    'DGMDY_VERTICES_DD': (
        'PRAGMA table_info("DGMDY_VERTICES_DD")',
        'SELECT * FROM "DGMDY_VERTICES_DD"',
    ),
}


def _rows(conn, table):
    schema_query, data_query = TABLE_QUERIES[table]
    names=[x[1] for x in conn.execute(schema_query)]
    if not names:raise ValueError('Λείπει ο πίνακας '+table)
    conn.row_factory=sqlite3.Row
    return [dict(x) for x in conn.execute(data_query)],set(names)


def audit_gpkg(path, expected_kaek):
    """Read a single-KAEK _TABLES.gpkg; no geometries or data altered."""
    path=Path(path)
    expected=str(expected_kaek)
    issues=[]
    def add(level,code,detail):issues.append(dict(severity=level,code=code,detail=detail))
    with sqlite3.connect('file:'+str(path.resolve())+'?mode=ro',uri=True) as c:
        correction,cols_corr=_rows(c,'DGMDY_PARTS_CORRECTION')
        points,cols_point=_rows(c,'KORYFES_YPOD2')
        vertex_dd,cols_dd=_rows(c,'DGMDY_VERTICES_DD')
    for table,needed,available in [
        ('DGMDY_PARTS_CORRECTION',{'TMHMA','APO_KAEK','EMVADON_TM'},cols_corr),
        ('KORYFES_YPOD2',{'PART_ID','VNO','X','Y','ORD'},cols_point),
        ('DGMDY_VERTICES_DD',{'PART_ID','KAEK','X','Y'},cols_dd)]:
        if needed-available:raise ValueError(table+': λείπουν πεδία '+', '.join(sorted(needed-available)))
    cr=defaultdict(list);pt=defaultdict(list);dd=defaultdict(list)
    for row in correction:
        p=_part(row.get('TMHMA'))
        if p is None:add('FAIL','BAD_CORRECTION_PART',str(row.get('TMHMA')))
        else:cr[p].append(row)
    for row in points:
        p=_part(row.get('PART_ID'))
        if p is None:add('FAIL','BAD_VERTEX_PART',str(row.get('PART_ID')))
        else:pt[p].append(row)
    for row in vertex_dd:
        p=_part(row.get('PART_ID'))
        if p is None:add('FAIL','BAD_DD_PART',str(row.get('PART_ID')))
        else:dd[p].append(row)
    entries=[]
    for part in sorted(set(cr)|{x for x in pt if x!=0}|set(dd)):
        corrections=cr.get(part,[])
        verts=pt.get(part,[])
        ddverts=dd.get(part,[])
        if len(corrections)!=1:add('FAIL','CORRECTION_COUNT',f'Δ{part}: {len(corrections)} εγγραφές')
        if not verts:add('FAIL','NO_TABLE_VERTICES',f'Δ{part}: χωρίς εγγραφές KORYFES_YPOD2')
        if not ddverts:add('FAIL','NO_DD_VERTICES',f'Δ{part}: χωρίς εγγραφές DGMDY_VERTICES_DD')
        kaek= str(corrections[0].get('APO_KAEK') or '').strip() if corrections else ''
        if kaek!=expected:add('FAIL','WRONG_SOURCE_KAEK',f'Δ{part}: {kaek!r} αντί {expected}')
        dk={str(x.get('KAEK') or '').strip() for x in ddverts}
        if dk and dk!={expected}:add('FAIL','DD_KAEK_MISMATCH',f'Δ{part}: {sorted(dk)}')
        area= _float(corrections[0].get('EMVADON_TM')) if corrections else None
        if area is None or area<=0:add('FAIL','AREA_NONPOSITIVE',f'Δ{part}: {area}')
        for row in verts:
            if _float(row['X']) is None or _float(row['Y']) is None:
                add('FAIL','BAD_COORDINATES',f'Δ{part}: {row.get("VNO")}')
        order=[_float(v.get('ORD')) for v in verts]
        if any(v is None for v in order) or len(order)!=len(set(order)):
            add('CHECK','VERTEX_ORDER',f'Δ{part}: έλεγχος ακολουθίας ORD και δακτυλίων')
        if len(verts)<3:add('CHECK','FEW_VERTICES',f'Δ{part}: {len(verts)} γραμμές')
        # Independent area verification is NOT performed: a ring-wise polygon
        # reconstruction is necessary, including holes and shared boundaries.
        entries.append({'part':f'Δ{part}','kaek':kaek,'dkamk':corrections[0].get('SE_KAEK_DKAMK') if corrections else None,
                        'area_recorded_m2':area,'table_vertex_rows':len(verts),'dd_vertex_rows':len(ddverts),
                        'vertex_labels':[str(v.get('VNO')) for v in sorted(verts,key=lambda v: (_float(v.get('ORD')) or 0))]})
    if 0 in pt:add('INFO','ORIGINAL_VERTEX_GROUP',f'PART_ID=0: {len(pt[0])} γραμμές, όχι αυτομάτως διεκδικούμενο τμήμα')
    if not entries:add('FAIL','NO_PARTS','Δεν βρέθηκαν διεκδικούμενα τμήματα')
    result='FAIL' if any(x['severity']=='FAIL' for x in issues) else 'CHECK'
    return {'kaek':expected,'file':str(path),'result':result,'parts':entries,'issues':issues,
        'limitations':['Έλεγχος συνδεσιμότητας πινάκων, όχι επιβεβαίωση τομών/ενώσεων ή νέων ΚΑΕΚ.',
        'Δεν ανακατασκευάζεται ούτε πιστοποιείται εμβαδόν από τις συντεταγμένες.',
        'Δεν εξετάζεται η οπτική χαρτοσύνθεση ή η Υπεύθυνη Δήλωση.']}


def audit_case(root, kaeks):
    root=Path(root)
    results=[]
    for kaek in sorted(set(str(x).strip() for x in kaeks)):
        if not re.fullmatch(r'\d{12}',kaek):
            results.append({'kaek':kaek,'result':'FAIL','issues':[{'severity':'FAIL','code':'INVALID_KAEK','detail':kaek}]})
            continue
        folder=root/'05_exports'/'WORK'/('KAEK_'+kaek)
        matches=sorted(folder.glob('dgmdy_'+kaek+'_v*_TABLES.gpkg')) if folder.is_dir() else []
        if not matches:
            # Older RC20 exports may live directly under 05_exports/KAEK_<kaek>
            # or another case-specific subdirectory. Never cross KAEKs.
            exports=root/'05_exports'
            matches=sorted(set(exports.rglob('dgmdy_'+kaek+'_v*_TABLES.gpkg'))) if exports.is_dir() else []
            # Identical output saved at two distinct paths is ambiguous unless
            # the user chooses the source explicitly; we do not guess.
        if not matches:
            results.append({'kaek':kaek,'result':'MISSING','issues':[{'severity':'CHECK','code':'TABLES_NOT_FOUND',
              'detail':f'Δεν βρέθηκε RC20 TABLES για {kaek} στον φάκελο 05_exports. Δεν χρησιμοποιήθηκαν αρχεία άλλου ΚΑΕΚ.'}]})
        else:
            # Avoid silent version selection: only one canonical source permitted.
            if len(matches)!=1:
                results.append({'kaek':kaek,'result':'AMBIGUOUS','issues':[{'severity':'FAIL','code':'MULTIPLE_VERSIONS','detail':str([x.name for x in matches])}]})
            else:
                try:results.append(audit_gpkg(matches[0],kaek))
                except Exception as exc:results.append({'kaek':kaek,'result':'FAIL','issues':[{'severity':'FAIL','code':'AUDIT_ERROR','detail':str(exc)}]})
    return {'schema_version':2,'read_only':True,'status':'INCOMPLETE' if any(r['result']!='CHECK' for r in results) else 'NEEDS_GEOMETRIC_VALIDATION',
            'cases':results,'note':'Η αναφορά δεν πιστοποιεί τις γεωμετρίες ή την τελική χαρτοσύνθεση.'}


def format_report(report):
    out=['ΔΓΜΔΥ — ΕΛΕΓΧΟΣ ΠΗΓΩΝ ΠΙΝΑΚΩΝ RC20 (ΜΟΝΟ ΑΝΑΓΝΩΣΗ)',
         'Συνολική κατάσταση: '+report['status'],
         'Δεν αναπλάθονται γεωμετρίες, δεν αλλάζει κανένα δεδομένο ή πρότυπο.', '']
    for r in report['cases']:
        out.append('ΚΑΕΚ '+r['kaek']+' — '+r['result'])
        for p in r.get('parts',[]):out.append('  '+p['part']+': DKAMK='+str(p['dkamk'])+' · εμβαδόν πίνακα='+str(p['area_recorded_m2'])+' τ.μ. · κορυφές='+str(p['table_vertex_rows']))
        for x in r.get('issues',[]):out.append('  ['+x['severity']+'] '+x['code']+': '+x['detail'])
        out.append('')
    out.append('ΠΡΟΣΟΧΗ: Χωρίς γεωμετρική και οπτική επαλήθευση δεν παράγεται τελικό διάγραμμα.')
    return '\n'.join(out)+'\n'
