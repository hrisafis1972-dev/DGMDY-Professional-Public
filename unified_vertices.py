"""Versioned naming registry. No geometry edits and no distance-based snapping.
The key is the existing RC20 TEXT serialization (six decimal metres).
Legacy labels and exact input coordinates remain available as aliases.
"""
from collections import defaultdict
from math import isfinite
import json

SCHEMA='DGMDY_VERTEX_REGISTRY_1'
DIGITS=6

def point_key(x,y):
    v=(float(x),float(y))
    if not all(isfinite(c) for c in v):raise ValueError('Non-finite vertex')
    return tuple(float(format(c,'.6f')) for c in v)


def build_registry(rows):
    """rows: dictionaries with role, owner, legacy, x, y; no mutation."""
    buckets=defaultdict(list)
    for r in rows:
        buckets[point_key(r['x'],r['y'])].append(dict(r))
    if not buckets:raise ValueError('Empty vertex registry')
    # Preserve the first original vertex number wherever possible, and retain
    # EVERY original owner-specific alias, including common-boundary aliases.
    result={}; used=set(); pending=[]
    for xy,rr in sorted(buckets.items()):
        orig=sorted({str(r['legacy']) for r in rr if r['role']=='original'},key=lambda s:(not s.isdigit(),int(s) if s.isdigit() else s))
        if orig:
            name=orig[0]
            if name in used:raise ValueError('Original vertex name identifies different positions: '+name)
            used.add(name);result[xy]={'name':name,'rows':rr}
        else:pending.append((xy,rr))
    counters=defaultdict(int)
    for xy,rr in sorted(pending,key=lambda a:(not any(r['role']=='claim' for r in a[1]),not any(r['role']=='new' for r in a[1]),a[0])):
        roles={r['role'] for r in rr}
        prefix='Δ' if 'claim' in roles else 'Ν' if 'new' in roles else 'Τ'
        while True:
            counters[prefix]+=1;name=prefix+str(counters[prefix])
            if name not in used:break
        used.add(name);result[xy]={'name':name,'rows':rr}
    return result


def registry_report(reg):
    mm=defaultdict(list); precision_collisions=[]
    for xy,entry in sorted(reg.items()):
        mm[tuple(round(c,3) for c in xy)].append({'name':entry['name'],'xy':list(xy)})
        exact={ (r['x'],r['y']) for r in entry['rows'] }
        if len(exact)>1:precision_collisions.append({'name':entry['name'],'source_positions':sorted(exact)})
    return {'schema':SCHEMA,'coordinate_key_decimals':DIGITS,'geometry_changed':False,
            'unique_positions':len(reg),'claim_positions':sum(any(r['role']=='claim' for r in e['rows']) for e in reg.values()),
            'distinct_positions_same_mm':[v for v in mm.values() if len(v)>1],
            'source_positions_same_serialized_key':precision_collisions,
            'vertices':[{'name':e['name'],'xy':list(k),'aliases':e['rows']} for k,e in sorted(reg.items())]}


def apply_qgis(layers, crs):
    """Assign canonical names before any GPKG/CSV/DXF output. Preserve rows and geometries."""
    from qgis.core import QgsVectorLayer,QgsFeature,QgsField,QgsGeometry,QgsPointXY,QgsMarkerSymbol,QgsSingleSymbolRenderer,QgsPalLayerSettings,QgsVectorLayerSimpleLabeling,QgsTextFormat
    from qgis.PyQt.QtCore import QMetaType
    from qgis.PyQt.QtGui import QColor,QFont
    primary_roles={'original','claim','new','final'}
    rows=[]; snapshots=[]
    for role,layer in layers:
        feats=list(layer.getFeatures()); snapshots.append((role,layer,feats))
        if role not in primary_roles:continue
        for f in feats:
            p=f.geometry().asPoint(); owner=str(f['GEOM_ID'])
            rows.append(dict(role=role,owner=owner,ring=int(f['RING_ID']),order=int(f['ORD']),legacy=str(f['TXT']),x=float(p.x()),y=float(p.y())))
    reg=build_registry(rows)
    for role,layer,feats in snapshots:
        if role in ('claim_points','original_points'):
            ref='claim' if role=='claim_points' else 'original'
            expected={k for k,e in reg.items() if any(r['role']==ref for r in e['rows'])}
            actual={point_key(f.geometry().asPoint().x(),f.geometry().asPoint().y()) for f in feats}
            if actual!=expected:raise ValueError('Vertex source/table mismatch: '+role)
    for role,layer,feats in snapshots:
        provider=layer.dataProvider()
        if not provider.addAttributes([QgsField('SRC_TXT',QMetaType.Type.QString,'string',40),QgsField('REG_ID',QMetaType.Type.QString,'string',40)]):raise ValueError('Cannot add registry fields: '+layer.name())
        layer.updateFields(); idx={n:layer.fields().indexFromName(n) for n in ('TXT','X','Y','SRC_TXT','REG_ID')}
        if min(idx.values())<0:raise ValueError('Missing registry fields')
        updates={}
        for f in feats:
            p=f.geometry().asPoint(); k=point_key(p.x(),p.y())
            if k not in reg:raise ValueError('Vertex not present in source registry: '+layer.name())
            e=reg[k]; updates[f.id()]={idx['TXT']:e['name'],idx['X']:k[0],idx['Y']:k[1],idx['SRC_TXT']:str(f['TXT']),idx['REG_ID']:e['name']}
        if updates and not provider.changeAttributeValues(updates):raise ValueError('Cannot assign registry: '+layer.name())
        layer.updateFields()
    def make_layer(name,visible_only):
        layer=QgsVectorLayer('Point?crs='+crs,name,'memory');pr=layer.dataProvider()
        pr.addAttributes([QgsField('TXT',QMetaType.Type.QString,'string',40),QgsField('X',QMetaType.Type.Double,'double',20,6),QgsField('Y',QMetaType.Type.Double,'double',20,6),QgsField('IS_CLAIM',QMetaType.Type.Int),QgsField('IS_ORIG',QMetaType.Type.Int),QgsField('IS_NEW',QMetaType.Type.Int),QgsField('IS_FINAL',QMetaType.Type.Int)])
        layer.updateFields(); features=[]
        for xy,e in sorted(reg.items()):
            roles={r['role'] for r in e['rows']}
            if visible_only and not roles.intersection({'original','claim','new'}):continue
            f=QgsFeature(layer.fields());f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*xy)))
            f.setAttributes([e['name'],*xy,*[int(r in roles) for r in ('claim','original','new','final')]]);features.append(f)
        ok,_=pr.addFeatures(features)
        if not ok:raise ValueError('Cannot create registry point layer')
        layer.updateExtents()
        layer.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name':'circle','color':'#a00000','outline_style':'no','size':'0.8'})))
        s=QgsPalLayerSettings();s.fieldName='TXT'; fmt=QgsTextFormat();fmt.setFont(QFont('Arial'));fmt.setSize(8);fmt.setColor(QColor('#a00000'));s.setFormat(fmt);layer.setLabeling(QgsVectorLayerSimpleLabeling(s));layer.setLabelsEnabled(True)
        return layer
    return make_layer('DGMDY_VERTEX_REGISTRY',False),make_layer('DGMDY_VERTEX_MAP',True),registry_report(reg)


def validate_canonical(rows,registry_rows):
    """Fail closed on mismatching name/position; no second naming pass."""
    index={};names=set()
    for r in registry_rows:
        k=point_key(r['X'],r['Y']); name=r['TXT']
        if k in index or name in names or not name:raise ValueError('Duplicate canonical registry position or name')
        index[k]=name;names.add(name)
    for category,rr in rows.items():
        for r in rr:
            k=point_key(r['X'],r['Y'])
            if index.get(k)!=r['TXT'] or r.get('REG_ID')!=r['TXT']:raise ValueError('Canonical vertex mismatch: '+category+' '+str(k))
    return index


def verify_export(dxf,report):
    """Check actual serialized model-space text and coverage before publication."""
    from .official_dxf import read,section,records,val
    p=read(dxf);a,b=section(p,'ENTITIES');actual={};forest=set()
    for rec in records(p,a,b):
        if val(rec,67,'0')=='1':continue
        if val(rec,0)=='TEXT' and val(rec,8)=='KORYFES':
            k=point_key(val(rec,10),val(rec,20))
            if k in actual:raise ValueError('Duplicate exported KORYFES position')
            actual[k]=val(rec,1)
        if val(rec,0)=='LWPOLYLINE' and val(rec,8)=='FOREST_FINAL':
            xx=[v for c,v in rec if c==10];yy=[v for c,v in rec if c==20]
            if len(xx)!=len(yy):raise ValueError('Invalid FOREST_FINAL coordinates')
            forest.update(point_key(x,y) for x,y in zip(xx,yy))
    expected={point_key(*r['xy']):r['name'] for r in report['vertices'] if any(a['role']=='claim' for a in r['aliases'])}
    if actual!=expected:raise ValueError('Exported KORYFES differs from canonical registry')
    if not forest or forest-set(actual):raise ValueError('FOREST_FINAL has unregistered vertices — review needed')
    return {'claim_texts':len(actual),'forest_vertex_positions':len(forest),'missing':0,'dxf_match':True}
