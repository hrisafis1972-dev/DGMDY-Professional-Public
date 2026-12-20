"""Non-destructive experimental DXF annotations. No geometry changes.
The old exporter remains the fallback. Candidate is not a submission file.
"""
from pathlib import Path
from collections import defaultdict
import re, math, hashlib
try:
    from .dgmdy_dxf_validator import _read_pairs,_entities,_single,_parse_poly
    from .official_dxf import layer_records, section, table, records, val, path_metadata_indices
except ImportError:
    from dgmdy_dxf_validator import _read_pairs,_entities,_single,_parse_poly
    from official_dxf import layer_records, section, table, records, val, path_metadata_indices


def candidate(source, destination, part_geoms, geometry, ratification, expected_kaeks, area_layer, *, kyrosh_only=False, replace_kyrosh=False):
    """geometry supplies polygon(points), difference(a,b), interior(g), contains(g,pt).
    Match every part uniquely using symmetric difference, never order or area alone.
    Tolerance is internal (0.01 m²), not official acceptance tolerance.
    """
    source=Path(source); destination=Path(destination)
    if source.resolve()==destination.resolve() or destination.exists(): raise ValueError('Απαιτείται νέο αρχείο ελέγχου.')
    if area_layer not in ('AREA_A','AREA_D'):raise ValueError('Επιβεβαιώστε το είδος μεταβολής.')
    if not ratification.strip() or any(ord(x)<32 for x in ratification):raise ValueError('Απαιτείται συγκεκριμένη επιβεβαιωμένη απόφαση κύρωσης χωρίς αλλαγή γραμμής.')
    ratification.encode('cp1253',errors='strict')
    source_bytes=source.read_bytes()
    raw_lines=source_bytes.splitlines(keepends=True)
    if len(raw_lines)%2:
        raise ValueError('Μη έγκυρα ζεύγη κωδικών DXF.')
    pairs=[(int(raw_lines[i].strip()),raw_lines[i+1].decode('cp1253').strip())
           for i in range(0,len(raw_lines),2)]
    # New derivatives of older DXFs must not inherit the two known path fields.
    # Preserve the source and all original bytes outside these metadata values.
    for index in path_metadata_indices(pairs):
        line=raw_lines[2*index+1]
        raw_lines[2*index+1]=b'\r\n' if line.endswith(b'\r\n') else b'\n'
    if (9,'$ACADVER') not in pairs or (1,'AC1015') not in pairs or (3,'ANSI_1253') not in pairs:raise ValueError('Υποστηρίζεται μόνο ASCII RC20 AC1015 / ANSI_1253.')
    entities=list(_entities(pairs)); by=defaultdict(list)
    for e in entities:by[_single(e,8,'0')].append(e)
    if { _single(e,1) for e in by['PST_KAEK'] if e['type']=='TEXT'}!=set(expected_kaeks):raise ValueError('Ασυμφωνία ΚΑΕΚ DXF.')
    if by['KYROSH'] and kyrosh_only and replace_kyrosh:
        start,end=section(pairs,'ENTITIES')
        indices=[i for i in range(start,end) if pairs[i][0]==0]+[end]
        matches=[]
        for a,b in zip(indices,indices[1:]):
            record=pairs[a:b]
            if val(record,8)=='KYROSH' and val(record,0)=='TEXT':
                matches.extend(i for i in range(a,b) if pairs[i][0]==1)
        if len(by['KYROSH'])!=1 or len(matches)!=1:
            raise ValueError('Δεν βρέθηκε μοναδικό TEXT KYROSH για νέα έκδοση.')
        index=matches[0]
        if pairs[index][1]==ratification.strip():
            raise ValueError('Η απόφαση κύρωσης δεν άλλαξε.')
        line=raw_lines[2*index+1]
        newline=b'\r\n' if line.endswith(b'\r\n') else b'\n'
        raw_lines[2*index+1]=ratification.strip().encode('cp1253')+newline
        data=b''.join(raw_lines)
        destination.parent.mkdir(parents=True,exist_ok=True)
        with destination.open('xb') as f:f.write(data)
        return {'source_sha256':hashlib.sha256(source_bytes).hexdigest(),
                'candidate_sha256':hashlib.sha256(data).hexdigest(),
                'added_area_texts':0,'added_kyrosh':0,'changed_kyrosh':1,'status':'REVIEW_ONLY'}
    if by['KYROSH'] or (not kyrosh_only and any(e['type']=='TEXT' for e in by[area_layer])):raise ValueError('Τα TEXT υπάρχουν ήδη. Δεν γίνεται αντικατάσταση.')
    if not kyrosh_only and by['AREA_D' if area_layer=='AREA_A' else 'AREA_A']:raise ValueError('Μικτή ή διαφορετική ταξινόμηση AREA — απαιτείται χωριστός έλεγχος.')
    polies=[] if kyrosh_only else by[area_layer]
    if not kyrosh_only and (len(polies)!=len(part_geoms) or not polies):raise ValueError('Ασυμφωνία αριθμού πολυγώνων AREA.')
    if not {area_layer,'KYROSH'} <= layer_records(pairs).keys():
        raise ValueError('Λείπει δήλωση AREA ή KYROSH από το DXF. Απαιτείται πηγή με το επίσημο υπόδειγμα.')
    labels=[]; used=set(); area_geometries=[]
    for e in polies:
        if e['type']!='LWPOLYLINE' or not int(_single(e,70,0))&1:raise ValueError('Μη κλειστό AREA.')
        g=geometry.polygon(_parse_poly(e)); matches=[]
        area_geometries.append(g)
        for key,p in part_geoms.items():
            diff=geometry.difference(g,p)
            if math.isfinite(diff) and diff<=0.01:matches.append((key,diff))
        if len(matches)!=1 or matches[0][0] in used:raise ValueError('Μη μοναδική γεωμετρική ταύτιση AREA: '+str(matches))
        key,diff=matches[0]; used.add(key)
        if not re.fullmatch(r'A[1-9]\d*',key):raise ValueError('Μη έγκυρο αναγνωριστικό τμήματος.')
        pt=geometry.interior(g)
        # Round as written; enforce strict interior for the actual insertion point.
        pt=tuple(round(x,6) for x in pt)
        if not geometry.contains(g,pt):raise ValueError('Δεν βρέθηκε εσωτερικό σημείο TEXT.')
        labels.append((area_layer,('A' if area_layer=='AREA_A' else 'Δ')+key[1:],pt,diff))
    if any(sum(geometry.contains(g,pt) for g in area_geometries)!=1 for _,_,pt,_ in labels):
        raise ValueError('Μη μοναδικό εσωτερικό σημείο ετικέτας AREA.')
    start,end=table(pairs,'BLOCK_RECORD')
    owner=next((val(r,5) for r in records(pairs,start+2,end)
                if val(r,2,'').lower()=='*model_space'),None)
    start,end=table(pairs,'STYLE')
    if not owner or not any(val(r,2,'').lower()=='standard' for r in records(pairs,start+2,end)):
        raise ValueError('Λείπει εγγραφή χώρου μοντέλου ή γραμματοσειράς Standard στο DXF.')
    # Unique handles, update HANDSEED; no change to geometric entities.
    handles=[int(v,16) for k,v in pairs if k in (5,105) and re.fullmatch(r'[0-9A-Fa-f]+',v)]
    seed_index=next((i+1 for i,p in enumerate(pairs[:-1]) if p==(9,'$HANDSEED') and pairs[i+1][0]==5),None)
    if seed_index is None or not re.fullmatch(r'[0-9A-Fa-f]+',pairs[seed_index][1]):
        raise ValueError('Λείπει έγκυρο HANDSEED.')
    h=max(handles)+1
    def handle():
        nonlocal h
        v=f'{h:X}';h+=1;return v
    # KYROSH insertion uses an actual parcel interior (not a geometry change).
    sample=next((e for e in by['PST_KAEK'] if e['type']=='LWPOLYLINE'),None)
    if sample is None:raise ValueError('Λείπει πολύγωνο PST_KAEK για την τοποθέτηση KYROSH.')
    parcel=geometry.polygon(_parse_poly(sample))
    kypt=tuple(round(x,6) for x in geometry.interior(parcel))
    if not geometry.contains(parcel,kypt):raise ValueError('Δεν βρέθηκε εσωτερικό σημείο KYROSH.')
    addition=[]
    for layer,label,pt,_ in labels+[('KYROSH',ratification,kypt,0)]:
        addition.extend([(0,'TEXT'),(5,handle()),(330,owner),(100,'AcDbEntity'),(8,layer),
                         (100,'AcDbText'),(10,f'{pt[0]:.6f}'),(20,f'{pt[1]:.6f}'),(30,'0'),
                         (40,'3'),(1,label),(50,'0'),(41,'1'),(51,'0'),(7,'Standard'),
                         (71,'0'),(72,'0'),(100,'AcDbText'),(73,'0')])
    _,end=section(pairs,'ENTITIES')
    # Preserve other original bytes apart from the updated handle seed value and cleared metadata.
    newline=b'\r\n' if raw_lines[2*end].endswith(b'\r\n') else b'\n'
    payload=b''.join(f'{k:>3}'.encode('ascii')+newline+v.encode('cp1253')+newline for k,v in addition)
    seed_line=2*seed_index+1
    seed_value=raw_lines[seed_line]
    raw_lines[seed_line]=re.sub(rb'[0-9A-Fa-f]+',f'{h:X}'.encode('ascii'),seed_value,count=1)
    data=b''.join(raw_lines[:2*end])+payload+b''.join(raw_lines[2*end:])
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('xb') as f:f.write(data)
    return {'source_sha256':hashlib.sha256(source_bytes).hexdigest(),'candidate_sha256':hashlib.sha256(data).hexdigest(),'added_area_texts':len(labels),'added_kyrosh':1,'text_height_m':3,'matches':[{'label':label,'xy':pt,'difference_m2':diff} for _,label,pt,diff in labels],'status':'REVIEW_ONLY','unresolved':['DBOUND_FOR πρωτογενής πηγή','KORYFES ενιαία ονοματοδοσία','ειδικά δικαιώματα','επίσημη αποδοχή']}


def existing_kyrosh(path):
    texts=[_single(e,1,'') for e in _entities(_read_pairs(path))
           if e['type']=='TEXT' and _single(e,8,'')=='KYROSH']
    if len(texts)>1:
        raise ValueError('Βρέθηκαν πολλαπλά TEXT KYROSH.')
    return texts[0] if texts else ''


class QgisReviewGeometry:
    @staticmethod
    def polygon(points):
        from .dynamic_a2 import GeometryBackend
        return GeometryBackend.polygon([points])

    @staticmethod
    def interior(geometry):
        point=geometry.pointOnSurface().asPoint()
        return point.x(),point.y()

    @staticmethod
    def contains(geometry,point):
        from qgis.core import QgsGeometry,QgsPointXY
        return geometry.contains(QgsGeometry.fromPointXY(QgsPointXY(*point)))


def apply_initial_kyrosh(source,destination,template,decision,kaeks,geometry):
    from tempfile import TemporaryDirectory
    from .eco_registry import inventory
    from .official_dxf import apply_template
    if not decision:
        return apply_template(source,destination,template=template)
    with TemporaryDirectory(dir=Path(destination).parent) as tmp:
        styled=Path(tmp)/'styled.dxf'
        report=apply_template(source,styled,template=template)
        counts,_=inventory(styled)
        if 'AREA_A' not in counts or 'AREA_D' in counts or counts['AREA_A'].get('TEXT'):
            raise ValueError('Απαιτείται AREA_A χωρίς TEXT για την επαληθευμένη παραγωγή KYROSH.')
        result=candidate(styled,destination,{},geometry,decision,kaeks,'AREA_A',kyrosh_only=True)
        return {**report,'kyrosh':result}


def vertex_review(rows, dxf):
    """Audit exact millimetre position and names; no merging or renumbering."""
    nd=6 if rows and all("REG_ID" in r for r in rows) else 3
    def pos(x,y):return (round(float(x),nd),round(float(y),nd))
    expected=defaultdict(set); actual=defaultdict(set); names=defaultdict(set)
    for r in rows:
        p=pos(r['X'],r['Y']);expected[p].add(r['TXT']);names[r['TXT']].add(p)
    for e in _entities(_read_pairs(dxf)):
        if _single(e,8)=='KORYFES' and e['type']=='TEXT':actual[pos(_single(e,10),_single(e,20))].add(_single(e,1))
    return {'table_positions':len(expected),'dxf_positions':len(actual),'different_labels':[{'xy':p,'table':sorted(expected[p]),'dxf':sorted(actual[p])} for p in sorted(set(expected)&set(actual)) if expected[p]!=actual[p]],'missing_positions':sorted(set(expected)-set(actual)),'extra_positions':sorted(set(actual)-set(expected)),'table_name_collisions':{n:sorted(p) for n,p in names.items() if len(p)>1},'table_position_collisions':[{'xy':p,'names':sorted(n)} for p,n in expected.items() if len(n)>1]}
