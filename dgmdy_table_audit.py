# -*- coding: utf-8 -*-
"""Read-only RC20 vertex/part linkage checks; standard-library core.

No cadastral area or coordinates are inferred. This is a diagnostic stage,
not authorization to create or submit diagrams.
"""
import json
import re
from collections import defaultdict


def _part(value):
    if value is None:
        return None
    value = str(value).strip()
    if re.fullmatch(r'\d+', value):
        return int(value)
    match = re.fullmatch(r'[ΔδD d]+\s*(\d+)', value)
    return int(match.group(1)) if match else None


def _normalised_kaek(value):
    return str(value or '').strip()


def audit_records(vertices, corrections, expected_kaek=None):
    """Return auditable findings from row dictionaries, without mutation.

    Input vertices: PART_ID,VNO,X,Y,ORD, optionally KAEK.
    Input corrections: TMHMA,APO_KAEK,EMVADON_TM.
    The official vertex identifier/order is retained verbatim; no areas computed.
    """
    expected = set(expected_kaek or [])
    groups = defaultdict(list)
    checks = []
    for row in vertices:
        p = _part(row.get('PART_ID'))
        if p is None:
            checks.append({'severity':'FAIL','code':'VERTEX_PART_MISSING','detail':str(row.get('PART_ID'))})
            continue
        groups[p].append(row)
        for key in ('X','Y'):
            try:
                float(row[key])
            except (ValueError, TypeError, KeyError):
                checks.append({'severity':'FAIL','code':'VERTEX_COORD_INVALID','detail':f'PART_ID={p}, {key}={row.get(key)}'})
    part_map = defaultdict(list)
    for row in corrections:
        p = _part(row.get('TMHMA'))
        if p is None:
            checks.append({'severity':'FAIL','code':'CORRECTION_PART_UNKNOWN','detail':str(row.get('TMHMA'))})
            continue
        part_map[p].append(row)
    output = []
    for p in sorted(set(groups)|set(part_map)):
        if p == 0 and p not in part_map:
            checks.append({'severity':'WARN','code':'BASE_GEOMETRY_SEPARATE',
                'detail':'PART_ID=0 may represent the original geometry; explicit original-KAEK/area mapping is needed.'})
            continue
        vr = groups.get(p, [])
        cr = part_map.get(p, [])
        status = 'OK'
        if len(cr)!=1:
            status = 'FAIL'
            checks.append({'severity':'FAIL','code':'PART_CORRECTION_CARDINALITY','detail':f'Δ{p}: {len(cr)} rows in correction table'})
        if not vr:
            status = 'FAIL'
            checks.append({'severity':'FAIL','code':'PART_WITHOUT_VERTICES','detail':f'Δ{p}'})
        kaek = _normalised_kaek(cr[0].get('APO_KAEK')) if len(cr)==1 else ''
        area = cr[0].get('EMVADON_TM') if len(cr)==1 else None
        if not kaek or not re.fullmatch(r'\d{12}',kaek):
            status='FAIL'
            checks.append({'severity':'FAIL','code':'PART_KAEK_INVALID','detail':f'Δ{p}: {kaek!r}'})
        elif expected and kaek not in expected:
            # Some RC20 samples may legitimately reference more KAEKs than the
            # current selection: signal mismatch, do not assume wrongdoing.
            status='CHECK' if status=='OK' else status
            checks.append({'severity':'WARN','code':'PART_KAEK_NOT_SELECTED','detail':f'Δ{p}: {kaek}'})
        try:
            if area is None or float(area)<=0:
                status='FAIL'
                checks.append({'severity':'FAIL','code':'PART_AREA_NONPOSITIVE','detail':f'Δ{p}: {area}'})
        except (TypeError,ValueError):
            status='FAIL'
            checks.append({'severity':'FAIL','code':'PART_AREA_INVALID','detail':f'Δ{p}: {area}'})
        ord_values = []
        for v in vr:
            val=v.get('ORD', v.get('vertex_index'))
            if val is not None:
                ord_values.append(str(val))
        if ord_values and len(ord_values)!=len(set(ord_values)):
            checks.append({'severity':'WARN','code':'REPEATED_VERTEX_ORDER','detail':f'Δ{p}: check ring structures; duplicated ordinal'})
            if status=='OK':status='CHECK'
        output.append({'part_id':p,'part_label':f'Δ{p}','kaek':kaek,
            'area_from_correction':area,'vertex_count':len(vr),
            'vertex_order_preview':ord_values[:5], 'status':status})
    if not output:
        checks.append({'severity':'FAIL','code':'NO_PARTS','detail':'No PART_ID/TMHMA groups found'})
    return {'schema_version':1,'parts':output,'checks':checks,
            'result':'FAIL' if any(c['severity']=='FAIL' for c in checks) else
                     'CHECK' if checks else 'OK',
            'note':'Diagnostic only; area is from DGMDY_PARTS_CORRECTION, NOT recalculated geometry.'}


def format_report(result):
    lines=['ΔΓΜΔΥ — ΕΣΩΤΕΡΙΚΟΣ ΕΛΕΓΧΟΣ ΑΝΤΙΣΤΟΙΧΙΣΗΣ ΠΙΝΑΚΩΝ',
           'ΑΠΟΤΕΛΕΣΜΑ: '+result['result'],
           'Το εμβαδόν προέρχεται από τον πίνακα διορθώσεων, όχι από νέο υπολογισμό.', '']
    for p in result['parts']:
        lines.append(f"{p['part_label']}: ΚΑΕΚ={p['kaek'] or 'ΑΓΝΩΣΤΟ'}, "
                     f"εμβαδόν={p['area_from_correction']}, κορυφές={p['vertex_count']}, "
                     f"κατάσταση={p['status']}")
    lines.extend(['', 'ΠΑΡΑΤΗΡΗΣΕΙΣ / ΑΣΥΜΦΩΝΙΕΣ:'])
    lines += [f"[{c['severity']}] {c['code']}: {c['detail']}" for c in result['checks']]
    return '\n'.join(lines)+'\n'
