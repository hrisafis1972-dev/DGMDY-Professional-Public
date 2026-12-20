# -*- coding: utf-8 -*-
"""Offline DXF pre-submission checks for DGMDY. No third-party dependencies.

This module DOES NOT certify compliance with the Hellenic Cadastre portal.
QGIS QgsGeometry (when available) performs additional topological tests.
"""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import json
import math
import re

REQUIRED = ('DBOUND_FOR', 'BOUND_UNIMPL', 'FOREST_FINAL', 'TOPO_PROP',
            'PST_KAEK', 'KORYFES', 'DGM_PROP_FINAL')
AREA_OPTIONS = ('AREA_A', 'AREA_D')
POLY_LAYERS = set(REQUIRED) - {'KORYFES'} | set(AREA_OPTIONS)
TEXT_ALLOWED = {'DBOUND_FOR', 'PST_KAEK', 'KORYFES', 'AREA_A', 'AREA_D','KYROSH'}
SUBMISSION_NAME = re.compile(r'^[a-z0-9_]{1,15}$')


def _read_pairs(file):
    # ASCII DXF; modern CAD format DXF may require alternate parser.
    with open(file, 'rb') as f:
        prefix=f.read(24)
    if prefix.startswith(b'AutoCAD Binary DXF'):
        raise ValueError('Binary DXF: απαιτείται ASCII DXF.')
    raw=Path(file).read_bytes()
    try:
        data=raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        data=raw.decode('cp1253', errors='replace')
    lines=data.splitlines()
    if len(lines) % 2:
        raise ValueError('Μη έγκυρος αριθμός γραμμών DXF.')
    pairs=[]
    for i in range(0,len(lines),2):
        try: code=int(lines[i].strip())
        except (TypeError,ValueError):
            raise ValueError(f'Μη έγκυρος DXF group code στη γραμμή {i+1}.')
        pairs.append((code,lines[i+1].strip()))
    return pairs


def _entities(pairs):
    inside=False
    current=None
    for code,value in pairs:
        if code==0 and value=='SECTION':
            current=None
        if code==2 and value=='ENTITIES':
            inside=True
            continue
        if not inside:continue
        if code==0 and value=='ENDSEC':
            if current and _single(current,67,'0')!='1':yield current
            break
        if code==0:
            if current and _single(current,67,'0')!='1':yield current
            current={'type':value,'data':[]}
        elif current:
            current['data'].append((code,value))


def _single(e,code,default=None):
    return next((v for k,v in e['data'] if k==code),default)


def _parse_poly(e):
    pts=[]; x=None
    for code,value in e['data']:
        if code==10:
            x=float(value)
        elif code==20 and x is not None:
            pts.append((x,float(value)));x=None
    return pts


def _ring_area(coords):
    if len(coords)<3:return 0.
    x,y=coords[0]
    local=[(a-x,b-y) for a,b in coords]
    return abs(math.fsum(local[i][0]*local[(i+1)%len(local)][1]-local[(i+1)%len(local)][0]*local[i][1] for i in range(len(local)))/2)


def run_validation(dxf_path, expected_kaek=None, source_kaek_geometries=None,
                   area_tolerance=0.01, positional_tolerance=0.001, *, workspace_root=None):
    """Return report dictionary, optionally with QGIS source geometries keyed by KAEK.

    Source geometry comparison uses EPSG:2100 positions. Treat warnings cautiously;
    'PASS' in the report means only an internal check passed.
    """
    dxf_path=Path(dxf_path)
    checks=[]
    from hashlib import sha256
    checked_hash=None
    def record(key,status,detail):
        checks.append({'code':key,'status':status,'detail':detail})
    try:
        checked_hash=sha256(dxf_path.read_bytes()).hexdigest()
        pairs=_read_pairs(dxf_path)
        entities=list(_entities(pairs))
        record('DXF_READ','PASS',f'Αναγνώστηκαν {len(entities)} οντότητες ASCII DXF.')
    except Exception as exc:
        record('DXF_READ','FAIL',str(exc))
        return _report(dxf_path,checks,{})
    try:
        try: from .official_dxf import compare_template,workspace_template
        except ImportError: from official_dxf import compare_template,workspace_template
        differences=(compare_template(dxf_path) if workspace_root is None else
                     compare_template(dxf_path,workspace_template(workspace_root)))
        record('OFFICIAL_DXF_TEMPLATE','WARN' if differences else 'PASS', 'Διαφορές: '+', '.join(differences) if differences else '17/17 επίσημα layers, πίνακες STYLE/LTYPE, έκδοση, κωδικοποίηση και μονάδες ταυτίζονται.')
    except Exception as exc:
        record('OFFICIAL_DXF_TEMPLATE','NOT_VERIFIED','Σύγκριση προτύπου: '+str(exc))
    name=dxf_path.stem
    if SUBMISSION_NAME.fullmatch(name) and re.search(r'v\d{3}$', name):
        record('FILENAME','PASS',f'Όνομα {name} σύμφωνα με τον προέλεγχο μορφής.')
    else:
        record('FILENAME','WARN','Επαλήθευσε όνομα DXF (πεζά λατινικά/αριθμοί/underscore, έως 15 χαρακτήρες και έκδοση vNNN).')
    grouped=defaultdict(list)
    for e in entities:
        grouped[_single(e,8,'0')].append(e)
    counters={layer:dict(Counter(e['type'] for e in values)) for layer,values in sorted(grouped.items())}
    missing=[layer for layer in REQUIRED if layer not in grouped]
    if not any(x in grouped for x in AREA_OPTIONS):missing.append('AREA_A ή AREA_D')
    if missing:record('REQUIRED_LAYERS','FAIL','Απουσιάζουν: '+', '.join(missing))
    else:record('REQUIRED_LAYERS','PASS','Βρέθηκαν τα βασικά layers για τη συγκεκριμένη ροή ΔΓΜΔΥ.')
    invalid_types=[]; open_lines=[]; invalid_rings=[]; short_edges=[]
    polygons=defaultdict(list);texts=defaultdict(list)
    for layer, items in grouped.items():
        for e in items:
            t=e['type']
            if layer in POLY_LAYERS and t not in ('LWPOLYLINE','TEXT'):
                invalid_types.append(f'{layer}: {t}')
            if layer=='KORYFES' and t!='TEXT':invalid_types.append(f'{layer}: {t}')
            if layer=='KYROSH' and t!='TEXT':invalid_types.append(f'{layer}: {t}')
            if t=='TEXT':
                if layer in POLY_LAYERS and layer not in TEXT_ALLOWED:
                    invalid_types.append(f'{layer}: μη προβλεπόμενο TEXT')
                try:point=(float(_single(e,10)),float(_single(e,20)))
                except (ValueError,TypeError):point=None
                texts[layer].append({'value':_single(e,1,''),'point':point})
            if t=='LWPOLYLINE':
                try:
                    pts=_parse_poly(e)
                    flags=int(_single(e,70,0))
                except (TypeError,ValueError):
                    invalid_rings.append(layer+': μη αριθμητικές συντεταγμένες');continue
                if not flags&1:open_lines.append(layer)
                if len(pts)<3 or len(set(pts))<3 or _ring_area(pts)<1e-10:
                    invalid_rings.append(layer+': εκφυλισμένος δακτύλιος')
                for i in range(len(pts)):
                    if math.dist(pts[i],pts[(i+1)%len(pts)])<positional_tolerance:
                        short_edges.append(layer)
                polygons[layer].append(pts)
    record('ENTITY_TYPES','FAIL' if invalid_types else 'PASS',
           '; '.join(invalid_types[:12]) if invalid_types else 'Οι βασικοί τύποι οντοτήτων είναι συμβατοί με τον προέλεγχο.')
    record('CLOSED_POLYLINES','FAIL' if open_lines or invalid_rings else 'PASS',
           f'Ανοικτές: {len(open_lines)}, εκφυλισμένες: {len(invalid_rings)}.')
    record('SHORT_EDGES','WARN' if short_edges else 'PASS',
           f'Εντοπίστηκαν {len(short_edges)} πλευρές μικρότερες από {positional_tolerance} m.' if short_edges
           else f'Δεν βρέθηκαν πλευρές μικρότερες από {positional_tolerance} m.')
    for a,b in [('DBOUND_FOR','BOUND_UNIMPL'),('FOREST_FINAL','TOPO_PROP')]:
        if a in polygons and b in polygons:
            # Rotations/reversals do not affect geometry; defer precise comparison to QGIS.
            record(f'MIRROR_{a}', 'NOT_VERIFIED',f'{a} / {b}: θα ελεγχθεί γεωμετρικά με QGIS.')
    if 'AREA_A' in polygons and 'AREA_D' in polygons:
        record('AREA_A_D','WARN','Υπάρχουν και AREA_A και AREA_D: έλεγξε το είδος μεταβολής.')
    elif 'AREA_A' in polygons:
        record('AREA_A_D','WARN','Χρησιμοποιείται AREA_A. Επιβεβαίωσε αν η μεταβολή απαιτεί AREA_A ή AREA_D.')
    elif 'AREA_D' in polygons:
        record('AREA_A_D','WARN','Χρησιμοποιείται AREA_D. Επιβεβαίωσε αν η μεταβολή απαιτεί AREA_A ή AREA_D.')
    # AREA_A: comparative portal checks on 16/12/2026, following the earlier
    # rejection on 29/11/2026, distinguished from the written Table A rule.
    # This is a conservative local preflight policy, not official certification.
    if polygons['AREA_A'] and not texts['AREA_A']:
        record('AREA_TEXT_AREA_A','WARN',
               'AREA_A χωρίς TEXT: απόκλιση από τη γραπτή απαίτηση TEXT του Πίνακα Α. '
               'Ωστόσο, η συγκριτική επίσημη δοκιμή 16/12/2026 αποδέχθηκε αυτή τη μορφή. '
               'Απαιτείται έλεγχος του παρόντος αρχείου.')
    if polygons['AREA_D'] and not texts['AREA_D']:
        record('AREA_TEXT_AREA_D','FAIL',
               'AREA_D περιέχει πολύγωνα αλλά κανένα TEXT. Η συμπεριφορά της πλατφόρμας για AREA_D δεν έχει επαληθευτεί.')
    if texts['AREA_A']:
        record('PORTAL_AREA_TEXT','FAIL',
               'Εσωτερική παρεμπόδιση: TEXT στο AREA_A. Η επίσημη δοκιμή 16/12/2026 '
               'απέρριψε αρχείο για αυτόν τον λόγο (όπως και στις 29/11/2026). '
               'Η κρίση για το παρόν αρχείο ανήκει αποκλειστικά στον επίσημο ελεγκτή.')
    elif polygons['AREA_A'] and not polygons['AREA_D'] and not texts['AREA_D']:
        record('PORTAL_AREA_TEXT','PASS',
               'Η απουσία TEXT στο AREA_A συμφωνεί με τη μορφή της αποδεκτής δοκιμής 16/12/2026. '
               'Δεν πιστοποιείται η αποδοχή του παρόντος DXF.')
    else:
        record('PORTAL_AREA_TEXT','NOT_VERIFIED',
               'Η συμπεριφορά της πλατφόρμας για AREA_D ή μικτή περίπτωση δεν έχει επαληθευτεί.')
    record('OFFICIAL_RESULT','NOT_VERIFIED','Δεν έχει συσχετιστεί επίσημο αποδεικτικό με το SHA-256 του παρόντος DXF.')
    if grouped.get('AUX_AREA_LABELS'):
        aux=texts['AUX_AREA_LABELS']; area_count=sum(len(polygons[k]) for k in AREA_OPTIONS)
        valid=len(aux)==area_count and len(aux)==len(grouped['AUX_AREA_LABELS']) and all(t['point'] is not None and t['value'] for t in aux)
        record('AUX_AREA_LABELS','PASS' if valid else 'FAIL',f'{len(aux)} βοηθητικά TEXT για {area_count} πολύγωνα AREA. Δεν υποκαθιστούν την απαίτηση του Πίνακα Α.')
    if not texts['PST_KAEK']:

        record('PST_TEXT','FAIL','Δεν βρέθηκαν κείμενα ΚΑΕΚ στο PST_KAEK.')
    else:record('PST_TEXT','PASS',f'{len(texts["PST_KAEK"])} κείμενα PST_KAEK.')
    for layer in ('DBOUND_FOR','PST_KAEK','AREA_A','AREA_D'):
        if polygons[layer]:
            detail=f'{len(polygons[layer])} πολύγωνα / {len(texts[layer])} TEXT (έλεγχος πλήθους).'
            if layer=='AREA_A' and not texts[layer]:
                record('PAIR_COUNT_'+layer,'WARN',detail+
                       ' Η γραπτή αντιστοιχία 1:1 δεν πληρούται· '
                       'δεν αποτελεί FAIL στην εσωτερική πολιτική για AREA_A χωρίς TEXT μετά τη δοκιμή 16/12/2026.')
            else:
                record('PAIR_COUNT_'+layer,'PASS' if len(texts[layer])==len(polygons[layer]) else 'FAIL',detail)
    for layer in REQUIRED:
        if layer in grouped:
            good=bool(texts[layer]) if layer=='KORYFES' else bool(polygons[layer])
            record('CONTENT_'+layer,'PASS' if good else 'FAIL','Έλεγχος περιεχομένου απαιτούμενου επιπέδου.')
    names=[t['value'] for t in texts['KORYFES']]
    positions=[t['point'] for t in texts['KORYFES']]
    record('KORYFES_UNIQUE_NAMES','PASS' if names and len(names)==len(set(names)) and all(names) else 'FAIL','Έλεγχος μοναδικότητας ονομάτων.')
    record('KORYFES_UNIQUE_POSITIONS','PASS' if positions and all(p is not None and all(math.isfinite(c) for c in p) for p in positions) and len(positions)==len(set(positions)) else 'FAIL','Πολλαπλά TEXT στην ίδια θέση ή άκυρη θέση.')
    distinct={p for p in positions if p is not None and all(math.isfinite(c) for c in p)}
    mm=defaultdict(set)
    for p in distinct:mm[tuple(round(c,3) for c in p)].add(p)
    close=sum(len(ps)>1 for ps in mm.values())
    record('KORYFES_CLOSE_POSITIONS','WARN' if close else 'PASS',f'{close} ομάδες διακριτών θέσεων στο ίδιο εμφανιζόμενο χιλιοστό. Δεν συγχωνεύονται.')
    forest_vertices={tuple(round(c,6) for c in p) for ring in polygons['FOREST_FINAL'] for p in ring}
    missing_forest=forest_vertices-{tuple(round(c,6) for c in p) for p in distinct}
    record('KORYFES_FOREST_COVERAGE','PASS' if forest_vertices and not missing_forest else 'FAIL',f'{len(missing_forest)} κορυφές FOREST_FINAL χωρίς αντίστοιχο TEXT KORYFES (έλεγχος 6 δεκαδικών).')
    kyrosh=texts['KYROSH']
    record('KYROSH',('PASS' if all(t['value'].strip() for t in kyrosh) else 'FAIL') if kyrosh else 'WARN',
           'Πίνακας Α α/α 16: απαιτείται μη κενό TEXT της απόφασης κύρωσης. Η γνησιότητα ελέγχεται χωριστά.')
    record('DBOUND_SOURCE','NOT_VERIFIED','Απαιτείται αντιπαραβολή με πρωτογενή κυρωμένο δασικό χάρτη.')
    record('PDF_MATCH','NOT_VERIFIED','Απαιτείται αντιπαραβολή PDF και ενιαίου μητρώου κορυφών.')
    expected=[str(k) for k in (expected_kaek or [])]
    actual=[t['value'].strip() for t in texts['PST_KAEK']]
    if expected:
        missing_kaek=sorted(set(expected)-set(actual));extras=sorted(set(actual)-set(expected))
        record('KAEK_MATCH','FAIL' if missing_kaek or extras else 'PASS',
               f'Λείπουν: {missing_kaek or "κανένα"}; Επιπλέον: {extras or "κανένα"}.')
    else:record('KAEK_MATCH','NOT_VERIFIED','Δεν παρέχεται λίστα επιλεγμένων ΚΑΕΚ.')
    try:
        from qgis.core import QgsGeometry, QgsPointXY
        qgis_available=True
    except ImportError:qgis_available=False
    if not qgis_available:
        record('TOPOLOGY','NOT_VERIFIED','Απαιτείται η βιβλιοθήκη QGIS για χωρική αντιπαραβολή.')
    else:
        def qpolys(layer):
            out=[]
            for ring in polygons[layer]:
                pts=[QgsPointXY(x,y) for x,y in ring]
                if pts[0]!=pts[-1]:pts.append(QgsPointXY(pts[0]))
                g=QgsGeometry.fromPolygonXY([pts])
                out.append(g)
            return out
        geoms={layer:qpolys(layer) for layer in polygons}
        for layer,gs in geoms.items():
            bad=sum(1 for g in gs if not g.isGeosValid())
            record('VALID_'+layer,'FAIL' if bad else 'PASS',f'{layer}: {bad} άκυρα από {len(gs)} πολύγωνα.')
        def union(layer):
            gs=geoms.get(layer,[])
            return QgsGeometry.unaryUnion(gs) if gs else None
        def symmetric(a,b):
            ga,gb=union(a),union(b)
            if ga is None or gb is None:return None
            return ga.symDifference(gb).area()
        def overlaps(layer):
            gs=geoms.get(layer,[])
            area_sum=sum(g.area() for g in gs)
            ug=union(layer)
            return max(0.0,area_sum-(ug.area() if ug is not None else 0.0))
        for a,b in [('DBOUND_FOR','BOUND_UNIMPL'),('FOREST_FINAL','TOPO_PROP'),('PST_KAEK','DGM_PROP_FINAL')]:
            delta=symmetric(a,b)
            if delta is not None:
                record('GEOM_'+a+'_'+b,'FAIL' if delta>area_tolerance else 'PASS',
                       f'Διαφορά κάλυψης {delta:.9f} m² (εσωτερική ανοχή {area_tolerance} m²).')
        for layer in POLY_LAYERS:
            if geoms.get(layer):
                overlap=overlaps(layer)
                record('OVERLAP_'+layer,'FAIL' if overlap>area_tolerance else 'PASS',
                       f'Συνολική επικάλυψη {overlap:.9f} m².')
        if geoms.get('FOREST_FINAL') and (geoms.get('AREA_A') or geoms.get('AREA_D')):
            areas=[union(k) for k in AREA_OPTIONS if union(k) is not None]
            combined=QgsGeometry.unaryUnion(areas)
            delta=union('FOREST_FINAL').symDifference(combined).area()
            record('FOREST_AREA_COVERAGE','WARN' if delta>1e-8 else 'PASS',
                   f'Συμμετρική διαφορά FOREST_FINAL και AREA_A/AREA_D: {delta:.9f} m²; απαιτείται γεωμετρικός/νομικός έλεγχος εφόσον δεν μηδενίζεται.')
        for layer in ['DBOUND_FOR','PST_KAEK','AREA_A','AREA_D']:
            if geoms.get(layer) and texts.get(layer):
                if layer in AREA_OPTIONS:
                    areas=geoms[layer]
                    points=[QgsGeometry.fromPointXY(QgsPointXY(*t['point'])) if t['point'] else None
                            for t in texts[layer]]
                    hits=[sum(g.contains(pt) for g in areas) if pt else 0 for pt in points]
                    per_poly=[sum(g.contains(pt) for pt in points if pt) for g in areas]
                    names=[t['value'].replace('Α','A') for t in texts[layer]]
                    pattern=r'A[1-9][0-9]*' if layer=='AREA_A' else r'Δ[1-9][0-9]*'
                    ok=all(n==1 for n in hits+per_poly) and len(set(names))==len(names) and all(re.fullmatch(pattern,n) for n in names)
                    record('TEXT_INSIDE_'+layer,'PASS' if ok else 'FAIL',layer+': μοναδικό Ai/Δi, αυστηρά εσωτερικό, ένα TEXT ανά πολύγωνο.')
                    continue
                outside=0
                for t in texts[layer]:
                    if t['point'] is None:outside+=1;continue
                    pt=QgsGeometry.fromPointXY(QgsPointXY(*t['point']))
                    if not any(g.intersects(pt) for g in geoms[layer]):outside+=1
                record('TEXT_INSIDE_'+layer,'FAIL' if outside else 'PASS',f'{layer}: {outside} κείμενα εκτός όλων των πολυγώνων.')
        if texts.get('AUX_AREA_LABELS'):
            areas=[g for k in AREA_OPTIONS for g in geoms.get(k,[])]
            hits=[sum(g.contains(QgsGeometry.fromPointXY(QgsPointXY(*t['point']))) for g in areas) if t['point'] else 0 for t in texts['AUX_AREA_LABELS']]
            per_poly=[sum(g.contains(QgsGeometry.fromPointXY(QgsPointXY(*t['point']))) for t in texts['AUX_AREA_LABELS'] if t['point']) for g in areas]
            record('AUX_LABEL_INSIDE','PASS' if all(n==1 for n in hits+per_poly) else 'FAIL','Ένα βοηθητικό TEXT αυστηρά εντός κάθε πολυγώνου AREA.')
        if source_kaek_geometries:

            all_ok=True; notes=[]
            for kaek,src_geom in source_kaek_geometries.items():
                matching=[t for t in texts['PST_KAEK'] if t['value'].strip()==str(kaek) and t['point'] is not None]
                if len(matching)!=1:
                    all_ok=False;notes.append(str(kaek)+': μη μοναδικό/απόν TEXT');continue
                pt=QgsGeometry.fromPointXY(QgsPointXY(*matching[0]['point']))
                possible=[g for g in geoms.get('PST_KAEK',[]) if g.intersects(pt)]
                if len(possible)!=1:
                    all_ok=False;notes.append(str(kaek)+': ασαφές πολύγωνο PST');continue
                difference=possible[0].symDifference(src_geom).area()
                if difference>area_tolerance:all_ok=False
                notes.append(f'{kaek}: διαφορά {difference:.9f} m²')
            record('SOURCE_KAEK','FAIL' if not all_ok else 'PASS','; '.join(notes))
        else:
            record('SOURCE_KAEK','NOT_VERIFIED','Δεν δόθηκαν οι αυθεντικές γεωμετρίες ΚΑΕΚ για αντιπαραβολή.')
    evaluated={c['code'] for c in checks if c['status'] in {'PASS','FAIL'}}
    redundant={f'MIRROR_{a}' for a,b in (
        ('DBOUND_FOR','BOUND_UNIMPL'),('FOREST_FINAL','TOPO_PROP'))
        if f'GEOM_{a}_{b}' in evaluated}
    checks=[c for c in checks if c['code'] not in redundant]
    record('OFFICIAL_PORTAL','NOT_VERIFIED','Η αποδοχή DXF καθορίζεται από τον επίσημο ηλεκτρονικό ελεγκτή Κτηματολογίου.')
    details={'entity_counts':counters,'total_entities':len(entities),
             'polyline_count':sum(len(v) for v in polygons.values()),
             'text_count':sum(len(v) for v in texts.values())}
    try:
        if checked_hash!=sha256(dxf_path.read_bytes()).hexdigest():
            record('DXF_IDENTITY','FAIL','Το DXF άλλαξε κατά τον έλεγχο.')
            checked_hash=None
    except OSError:
        record('DXF_IDENTITY','FAIL','Το DXF δεν είναι πλέον αναγνώσιμο.')
        checked_hash=None
    return {**_report(dxf_path,checks,details),'dxf_sha256':checked_hash}


def _report(path,checks,details):
    statuses=Counter(x['status'] for x in checks)
    # Never declare SUBMISSION_READY: portal remains the authority.
    return {'file':str(path),'checked_at':datetime.now().isoformat(timespec='seconds'),
            'overall':'FAIL' if statuses['FAIL'] else 'REVIEW_REQUIRED',
            'disclaimer':'ΕΣΩΤΕΡΙΚΟΣ ΠΡΟΕΛΕΓΧΟΣ — ΟΧΙ ΠΙΣΤΟΠΟΙΗΣΗ Ή ΕΓΚΡΙΣΗ ΥΠΟΒΟΛΗΣ',
            'counts':dict(statuses),'checks':checks,'details':details,
            'assessment':{'official_result':'NOT_VERIFIED',
                          'platform_observation_codes':['PORTAL_AREA_TEXT'],
                          'written_specification_codes':['AREA_TEXT_AREA_A','AREA_TEXT_AREA_D','PAIR_COUNT_AREA_A','PAIR_COUNT_AREA_D','KYROSH']}}


def save_report(report, report_dir):
    folder=Path(report_dir);folder.mkdir(parents=True,exist_ok=True)
    filename=Path(report['file']).stem+'_DXF_CHECK'
    j=folder/(filename+'.json');t=folder/(filename+'.txt')
    j.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=[report['disclaimer'],'DXF: '+report['file'],'Εσωτερικό αποτέλεσμα: '+report['overall'],'']
    lines += [f"[{c['status']}] {c['code']}: {c['detail']}" for c in report['checks']]
    lines+=['','Η αναφορά δεν υποκαθιστά τον επίσημο ηλεκτρονικό έλεγχο ή τον μηχανικό.']
    t.write_text('\n'.join(lines),encoding='utf-8')
    return j,t
