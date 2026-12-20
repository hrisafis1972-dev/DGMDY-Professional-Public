"""Live A2 layout integration; does not write source GeoPackages or templates."""
from collections import defaultdict
from pathlib import Path
import re
import uuid
from .xml_input import parse_element, read_element, tostring
from datetime import datetime
from qgis.core import (QgsGeometry,QgsPointXY,QgsVariantUtils,QgsPrintLayout,QgsReadWriteContext,
    QgsLayoutItemMap,QgsLayoutItemLegend,QgsLayoutItemLabel,QgsLayoutPoint,QgsLayoutSize,QgsRectangle,
    QgsCoordinateReferenceSystem,QgsLayoutItem,QgsLayoutItemPage)
from qgis.PyQt.QtXml import QDomDocument
from qgis.PyQt.QtGui import QColor, QFont, QFontMetricsF, QImage
from qgis.PyQt.QtCore import Qt
from .compact_tables import coordinate_blocks, coordinate_audit, adaptive_positions, COLS, ROW, LINE
from .dynamic_case_data import (prepare,part_id,ORIGINAL,CLAIMS,NEW,VERTEX_FIELDS,PART_FIELDS,BALANCE_FIELDS)
from .a2_rc20_preview import GENERATE_A2_ENIAIO_QGIS as render
from .a2_rc20_preview import vertex_registry

class GeometryBackend:
    @staticmethod
    def valid(g):return not g.isNull() and not g.isEmpty() and g.isGeosValid()
    @staticmethod
    def area(g):return g.area()
    @staticmethod
    def perimeter(g):return g.length()
    @staticmethod
    def polygon(rings):
        polys=[]
        for ring in rings:
            pts=[QgsPointXY(x,y) for x,y in ring]
            if pts[0]!=pts[-1]:pts.append(pts[0])
            p=QgsGeometry.fromPolygonXY([pts])
            if not GeometryBackend.valid(p):raise ValueError('Μη έγκυρος δακτύλιος')
            polys.append(p)
        # Ring IDs alone do not encode holes. Accept only non-crossing disjoint
        # or wholly nested rings; even/odd nesting gives shell/hole parity.
        for i,p in enumerate(polys):
            for q in polys[:i]:
                if p.intersects(q) and not (p.contains(q) or q.contains(p) or p.touches(q)):
                    raise ValueError('Δακτύλιοι τέμνονται ή συμπίπτουν')
                if p.equals(q):raise ValueError('Διπλός δακτύλιος')
        g=polys[0]
        for p in polys[1:]:g=g.symDifference(p)
        return g
    @staticmethod
    def union(geoms):return QgsGeometry.unaryUnion(geoms)
    @staticmethod
    def difference_area(a,b):
        d=a.difference(b)
        if d.isNull() or d.lastError():raise ValueError('Αποτυχία γεωμετρικής διαφοράς')
        return d.area()


def _text(v):return '' if QgsVariantUtils.isNull(v) else str(v).strip()

def _source(layers,base,group):
    matches=[ly for ly in layers if ly.name().upper()==(base+group).upper()]
    if len(matches)!=1:raise ValueError(base+': απαιτείται μία ακριβώς πηγή της ίδιας έκδοσης')
    return matches[0]

def _rows(layer,required):
    fields=set(layer.fields().names())
    if required-fields:raise ValueError(layer.name()+': λείπουν '+', '.join(sorted(required-fields)))
    rows=[{f:_text(feat[f]) for f in required} for feat in layer.getFeatures()]
    if not rows:raise ValueError('Κενή πηγή '+layer.name())
    return rows

def _poly_groups(layer,field,normalize):
    if layer.crs().authid()!='EPSG:2100':raise ValueError('Απαιτείται ΕΓΣΑ87: '+layer.name())
    if field not in layer.fields().names():raise ValueError('Λείπει '+field+' από '+layer.name())
    groups=defaultdict(list)
    for f in layer.getFeatures():
        g=f.geometry()
        if not GeometryBackend.valid(g):raise ValueError('Μη έγκυρη πρωτογενής γεωμετρία '+layer.name())
        groups[normalize(_text(f[field]))].append(g)
    return {k:GeometryBackend.union(v) for k,v in groups.items()}

def _case_values(variables,kaeks):
    aliases={'lawsuit':'lawsuit','code':'dossier','place':'location','tk':'tk','de':'de','date':'date','name':'author','role':'capacity','service':'service'}
    case={k:str(variables.get(v,'')).strip() for k,v in aliases.items()}
    missing=[k for k,v in case.items() if not v]
    titles=dict(lawsuit='Αγωγή',code='Κωδικός διαγράμματος',place='Θέση',tk='Τοπική Κοινότητα',
                de='Δημοτική Ενότητα',date='Ημερομηνία',name='Συντάκτης',role='Ιδιότητα',service='Διεύθυνση Δασών')
    if missing:raise ValueError('Συμπληρώστε τα στοιχεία υπόθεσης στο Βήμα 06: '+', '.join(titles[k] for k in missing))
    datetime.strptime(case['date'],'%d-%m-%Y')
    case.update(submitted=False,kahy=str(variables.get('submit_code','')).strip(),kaeks=sorted(kaeks),service_values=variables)
    return case

PRE_SUBMISSION = ('ΠΡΟΣΧΕΔΙΟ ΠΡΟΫΠΟΒΟΛΗΣ — ΓΙΑ ΤΕΧΝΙΚΟ ΕΛΕΓΧΟ\n'
                  'Το παρόν αφορά την προετοιμασία του διαγράμματος. Οι βεβαιώσεις ηλεκτρονικής '
                  'υποβολής, ΚΑΗΥ και τεχνικής εφαρμοσιμότητας τεκμηριώνονται στο αντίστοιχο στάδιο '
                  'από τα επίσημα αποδεικτικά.')


def _xml(case, *, emblem=None):
    # Refactor the verified reference-template routine to accept the current KAEK.
    xml,_=render.change_a2_qpt_safely(case,emblem=render.EMBLEM if emblem is None else emblem)
    root=parse_element(xml.encode('utf-8'))
    statement=next(item for item in root.findall('LayoutItem')
                   if item.get('labelText','').startswith('ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ'))
    statement.set('id','DGMDY_A2_DECLARATION')
    from .final_declaration import preparation_declaration
    statement.set('labelText',preparation_declaration(case['kaeks'],case['service_values']) if case['service_values'].get('_dgmdy_prepared') else '')
    from copy import deepcopy
    from .release_support import case_identifiers, compiler_lines, update_service_labels
    update_service_labels(root,case["service_values"],2)
    for prefix,x,y,width,height in (
        ('ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ', 16,29,108,32),
        (case['service_values']['service'], 400,10,137,43),
    ):
        item=next(item for item in root.findall('LayoutItem') if item.get('labelText','').startswith(prefix))
        item.set('referencePoint','0')
        item.set('position',f'{x},{y},mm')
        item.set('positionOnPage',f'{x},{y},mm')
        item.set('size',f'{width},{height},mm')
    title=next(item for item in root.findall('LayoutItem')
               if item.get('labelText','').startswith('ΔΙΑΓΡΑΜΜΑ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ'))
    title.set('referencePoint','0')
    title.set('position','126,54,mm')
    title.set('positionOnPage','126,54,mm')
    title.set('size','408,7,mm')
    for identifier,y in (('TITLE',14),):
        label=deepcopy(title)
        label.set('id','DGMDY_A2_IDENTIFIERS_'+identifier)
        label.set('uuid','{'+str(uuid.uuid4())+'}')
        label.attrib.pop('templateUuid',None)
        label.set('labelText',case_identifiers(case['kaeks'],case['kahy'],columns=10))
        label.set('referencePoint','0')
        label.set('position',f'126,{y},mm')
        label.set('positionOnPage',f'126,{y},mm')
        label.set('size','268,21,mm')
        style=label.find('text-style')
        if style is not None:
            style.set('fontSize','8')
        root.append(label)
    for item in root.findall('LayoutItem'):
        label=item.get('labelText','')
        if label.startswith('ΨΗΦΙΑΚΗ ΥΠΟΓΡΑΦΗ ΣΥΝΤΑΚΤΗ'):
            item.set('labelText',label.strip()+'\n'+compiler_lines(case['service_values']))
    # The 5 verified legacy attribute tables (12 frames) must be removed,
    # otherwise old blank/stale frames remain behind newly generated tables.
    old=root.findall('LayoutMultiFrame');frames=[e for e in root.findall('LayoutItem') if e.get('type')=='65647']
    if len(old)!=5 or len(frames)!=12:raise ValueError('Μη αναμενόμενα παλαιά πλαίσια Α2')
    for e in old+frames:root.remove(e)
    titles=[e for e in root.findall('LayoutItem') if e.get('labelText')=='ΠΙΝΑΚΑΣ ΓΙΑ ΤΗ ΔΙΟΡΘΩΣΗ ΓΕΩΤΕΜΑΧΙΩΝ']
    if len(titles)!=1:raise ValueError('Δεν αναγνωρίστηκε η παλιά επικεφαλίδα πίνακα')
    root.remove(titles[0])
    # Static scale text cannot be kept when the map is re-focused.
    for e in root.findall('LayoutItem'):
        if e.get('labelText','').startswith('ΚΛΙΜΑΚΑ 1:'):e.set('labelText','ΚΛΙΜΑΚΑ — βλ. γραφική κλίμακα')
    frame=next(e for e in root.findall('LayoutItem') if e.get('uuid','').startswith('{a5a830c3'))
    frame.set('id','DGMDY_A2_FRAME')
    from .map_scale import normalize_template_extent
    normalize_template_extent(root)
    doc=QDomDocument('A2-live');ok=doc.setContent(tostring(root,encoding='unicode'))
    if isinstance(ok,tuple):ok=ok[0]
    if not ok:raise ValueError('Μη έγκυρο XML Α2')
    return doc

def _summary_blocks(parts,balance,claims,mapping):
    bypart=defaultdict(list)
    for v in claims:bypart[v['GEOM_ID']].append(v)
    rows=[]
    for r in parts:
        t=r['TMHMA'];rings=defaultdict(list)
        for v in sorted(bypart[t],key=lambda v:(int(v['RING_ID']),int(v['ORD']))):rings[v['RING_ID']].append(v['TXT'])
        desc='Μορφή {} - ΔΚΑ/ΔΚΑΜΚ {}:\n'.format(r['MORFH'],r['DKA_DKAMK'])
        desc+=' / '.join(('Δακτύλιος '+k+': ' if len(rings)>1 else '')+'('+', '.join(v)+')' for k,v in rings.items())
        rows.append((t,r['MORFH'],desc,display_area(r['EMVADON_TM']),r['APO_KAEK'],r['DKA_DKAMK'],'ΔΗΜΙΟΥΡΓΙΑ ΝΕΟΥ ΚΑΕΚ '+str(mapping[t])))
    title='ΠΙΝΑΚΑΣ ΓΙΑ ΤΗ ΔΙΟΡΘΩΣΗ ΓΕΩΤΕΜΑΧΙΩΝ'
    headers=['Τμήμα','Μορφή','Περιγραφή','Εμβαδόν (τ.μ.)','Από ΚΑΕΚ','ΔΚΑ/ΔΚΑΜΚ','Σε ΚΑΕΚ / ΔΚΑΜΚ']
    fallback=[22,22,160,43,55,55,63]
    widths=[max(_text_width_mm(header,True),*(_text_width_mm(row[i]) for row in rows))
            if rows and i not in (2,6) else fallback[i] for i,header in enumerate(headers)]
    # If an exceptionally long row no longer fits, retain the original width.
    available=render.BOTTOM_Y_MM-render.TOP_Y_MM
    if any(render.summary_html(title,headers,[r],widths,sum(widths))[1]>available for r in rows):
        widths=fallback.copy();widths[2]=180
    blocks=[];batch=[];groups=[]
    for row in rows:
        _,h=render.summary_html(title,headers,batch+[row],widths,sum(widths))
        if h>available:
            if not batch:raise ValueError('Μία γραμμή συγκεντρωτικού υπερβαίνει το ύψος φύλλου')
            groups.append(batch);batch=[row]
        else:batch.append(row)
    if batch:groups.append(batch)
    for i,b in enumerate(groups,1):
        htm,h=render.summary_html(title+(' — ΣΥΝΕΧΕΙΑ {}/{}'.format(i,len(groups)) if len(groups)>1 else ''),headers,b,widths,sum(widths),numeric_columns=(3,))
        if h>available:raise ValueError('Υπερβολικό ύψος γραμμής πίνακα')
        blocks.append(dict(kind='summary',title=title,html=htm,height=h,width=sum(widths)))
    from .balance_layout import balance_blocks
    blocks.extend(balance_blocks(parts,balance,mapping,available))
    return blocks

def validate_sources(layers,primary,group,kaeks):
    raw={};sources=[]
    for name in (ORIGINAL,CLAIMS,NEW):
        ly=_source(layers,'KORYFES_DIEKDIKOUMENON' if name==CLAIMS else name[:-4],group);sources.append(ly)
        if ly.crs().authid()!='EPSG:2100':raise ValueError('Μη έγκυρο CRS κορυφών '+ly.name())
        raw[name]=_rows(ly,VERTEX_FIELDS | ({"REG_ID","SRC_TXT"} if "REG_ID" in ly.fields().names() else set()))
    part_layer=_source(layers,'DGMDY_PARTS_CORRECTION',group);bal_layer=_source(layers,'DGMDY_AREA_BALANCE',group)
    forest=_source(layers,'FOREST_DD_IN_KAEK',group)
    # All six generated sources and the selected original must belong to the same GPKG.
    paths={str(Path(ly.source().split('|')[0]).resolve()).lower() for ly in sources+[part_layer,bal_layer,forest,primary]}
    if len(paths)!=1 or not next(iter(paths)).endswith('.gpkg'):raise ValueError('Οι πηγές πινάκων δεν προέρχονται από το ίδιο GeoPackage υπόθεσης')
    raw,parts,balance,mapping=prepare(raw,_rows(part_layer,PART_FIELDS),_rows(bal_layer,BALANCE_FIELDS),kaeks,GeometryBackend,
        _poly_groups(primary,'KAEK',str),_poly_groups(forest,'PART_ID',part_id))
    canonical=all(all('REG_ID' in r for r in rr) for rr in raw.values())
    if canonical:
        from .unified_vertices import validate_canonical,point_key,SCHEMA
        registry=_source(layers,'DGMDY_VERTEX_REGISTRY',group)
        vertex_map=_source(layers,'DGMDY_VERTEX_MAP',group)
        for ly in (registry,vertex_map):
            if str(Path(ly.source().split('|')[0]).resolve()).lower() not in paths:raise ValueError('Different registry source')
        index=validate_canonical(raw,_rows(registry,{'TXT','X','Y'}))
        expected_map={point_key(r['X'],r['Y']):r['TXT'] for rr in raw.values() for r in rr}
        actual_map={point_key(r['X'],r['Y']):r['TXT'] for r in _rows(vertex_map,{'TXT','X','Y'})}
        if expected_map!=actual_map or vertex_map.featureCount()!=len(actual_map):raise ValueError('Vertex map differs from source tables')
        # Match the actual DXF from the same version, not another case or review.
        from .eco_registry import find_case_dxf
        from .official_dxf import read,section,records,val
        gpkg=Path(primary.source().split('|')[0]).resolve()
        root=next((q for q in gpkg.parents if q.name.lower()=='dgmdy_portable'),None)
        dxf=find_case_dxf(root,group.lstrip('_')) if root else None
        if dxf is None:raise ValueError('Δεν βρέθηκε μοναδικό DXF της έκδοσης για έλεγχο μητρώου')
        pairs=read(dxf);a,b=section(pairs,'ENTITIES');actual={}
        for rec in records(pairs,a,b):
            if val(rec,0)=='TEXT' and val(rec,8)=='KORYFES' and val(rec,67,'0')!='1':
                k=point_key(val(rec,10),val(rec,20))
                if k in actual:raise ValueError('Duplicate DXF vertex')
                actual[k]=val(rec,1)
        expected={point_key(r['X'],r['Y']):r['TXT'] for r in raw[CLAIMS]}
        if actual!=expected:raise ValueError('Ασυμφωνία DXF και μητρώου κορυφών')
        return raw,parts,balance,mapping,{'schema':SCHEMA,'unique_positions':len(index),'claim_positions':len(expected),'dxf_match':True,'unmatched_new':[]}
    if any('REG_ID' in r for rr in raw.values() for r in rr):raise ValueError('Mixed legacy and canonical vertex sources')
    reconciled,audit=vertex_registry.reconcile(raw,parts,destination=mapping)
    audit['schema']='LEGACY_REVIEW_ONLY'
    if audit['unmatched_new']:raise ValueError('Υπάρχουν αταυτοποίητες νέες κορυφές: '+str(audit['unmatched_new']))
    return reconciled,parts,balance,mapping,audit

def _text_width_mm(text,bold=False):
    from math import ceil
    device=QImage(8,8,QImage.Format_ARGB32)
    device.setDotsPerMeterX(round(720/0.0254));device.setDotsPerMeterY(round(720/0.0254))
    font=QFont('Arial',8);font.setBold(bold)
    metrics=QFontMetricsF(font,device)
    text=str(text)
    pixels=max(metrics.horizontalAdvance(text),metrics.boundingRect(text).width())
    return ceil((pixels*25.4/device.logicalDpiX()+3.0)*2)/2

def _measure_coordinate_block(block):
    """Measure the exact displayed strings at a known physical DPI.

    Keep font, rows and formatting unchanged; reserve label margins and a
    conservative extra allowance. Long titles expand the table, never clip.
    """
    from math import ceil
    device=QImage(8,8,QImage.Format_ARGB32)
    device.setDotsPerMeterX(round(720/0.0254));device.setDotsPerMeterY(round(720/0.0254))
    regular=QFont('Arial',8);bold=QFont(regular);bold.setBold(True)
    normal_metrics=QFontMetricsF(regular,device);bold_metrics=QFontMetricsF(bold,device)
    def width(text,metrics):
        text=str(text)
        rect=metrics.boundingRect(text)
        return ceil((max(metrics.horizontalAdvance(text),rect.width())*25.4/device.logicalDpiX()+3.0)*2)/2
    labels=('Ενιαία','Αρχική','X','Y') if block.get('show_alias') else ('Κορυφή','X','Y')
    cols=[width(t,bold_metrics) for t in labels]
    for r in block['rows']:
        names=(r['TXT'],r['SRC_TXT']) if block.get('show_alias') else (r['TXT'],)
        values=names+(render.el_num(float(r['X']),block.get('decimals',2)),render.el_num(float(r['Y']),block.get('decimals',2)))
        cols=[max(w,width(v,normal_metrics)) for w,v in zip(cols,values)]
    footer='Εμβαδόν: '+display_area(block['rows'][0]['EMVADON_TM'])+' τ.μ.'
    minimum=max(width(t,bold_metrics) for t in block['lines']+[footer])
    if sum(cols)<minimum:
        # Equal spare space preserves measured cell minima and the full title.
        extra=ceil((minimum-sum(cols))/len(cols)*2)/2
        cols=[w+extra for w in cols]
    block['cols']=tuple(cols);block['width']=sum(cols)
    return block

def _native_coordinate_table(layout,x,y,w,b,n):
    """One editable native QGIS manual table and one frame per block.

    Only presentation strings are rounded. The original source rows are
    never written or modified, including equal displayed coordinates.
    """
    from qgis.core import (QgsLayoutItemManualTable,QgsLayoutFrame,QgsTableCell,
                           QgsTextFormat,QgsLayoutTable)
    table=QgsLayoutItemManualTable.create(layout)
    if table is None:raise ValueError('Αδυναμία δημιουργίας εγγενούς πίνακα QGIS.')
    layout.addMultiFrame(table)
    margin=.35;grid=.12
    table.setCellMargin(margin);table.setGridStrokeWidth(grid)
    table.setShowGrid(True);table.setGridColor(QColor('#333333'))
    table.setIncludeTableHeader(False);table.setHeaderMode(QgsLayoutTable.NoHeaders)
    table.setShowEmptyRows(False)
    regular=QgsTextFormat();regular_font=QFont('Arial',8);regular.setFont(regular_font);regular.setSize(8)
    bold=QgsTextFormat(regular);bold_font=QFont(regular_font);bold_font.setBold(True);bold.setFont(bold_font)
    table.setContentTextFormat(regular)
    cols=b.get('cols',COLS);num_cols=len(cols)
    def cell(text,header=False,alignment=Qt.AlignLeft,shade=False):
        result=QgsTableCell(str(text));result.setTextFormat(bold if header else regular)
        result.setHorizontalAlignment(alignment);result.setVerticalAlignment(Qt.AlignVCenter)
        if shade:result.setBackgroundColor(QColor('#eeeeee'))
        return result
    def full(text,shade=False):
        first=cell(text,True,Qt.AlignLeft,shade);first.setSpan(1,num_cols)
        return [first]+[QgsTableCell() for _ in range(num_cols-1)]
    contents=[full(line,True) for line in b['lines']]
    contents.append([cell(v,True,Qt.AlignCenter,True) for v in
                     (('Ενιαία','Αρχική','X','Y') if b.get('show_alias') else ('Κορυφή','X','Y'))])
    for r in b['rows']:
        names=(r['TXT'],r['SRC_TXT']) if b.get('show_alias') else (r['TXT'],)
        values=names+(render.el_num(float(r['X']),2),render.el_num(float(r['Y']),2))
        contents.append([cell(v,False,Qt.AlignCenter if j<len(names) else Qt.AlignRight) for j,v in enumerate(values)])
    contents.append(full('Εμβαδόν: '+display_area(b['rows'][0]['EMVADON_TM'])+' τ.μ.'))
    table.setTableContents(contents)
    # Column widths are content widths; reserve cell margins and all grid lines.
    table.setColumnWidths([v-2*margin-grid-grid/num_cols for v in cols])
    # The existing placement reserves ROW/LINE per row, including margins/grid.
    table.setRowHeights([3.35]*len(contents))
    frame=QgsLayoutFrame(layout,table);table.addFrame(frame)
    frame.setId('DGMDY_COORDINATES_{:03d}'.format(n));frame.setZValue(300)
    frame.attemptMove(QgsLayoutPoint(x,y));frame.attemptResize(QgsLayoutSize(w,b['height']))
    table.recalculateTableSize();table.recalculateFrameSizes()
    if table.frameCount()!=1 or len(table.tableContents())!=len(contents):
        raise ValueError('Ασυμφωνία πλαισίων/γραμμών πίνακα συντεταγμένων.')
    if frame.sizeWithUnits().width()>w+.01 or table.totalSize().height()>b['height']+.01:
        raise ValueError('Ο εγγενής πίνακας απαιτεί περισσότερο χώρο από τον διαθέσιμο.')
    return table


def display_area(value):
    """Keep non-zero sub-centimetre values visible in printed balances."""
    value=float(value)
    if 0<abs(value)<.005:return '≈ 0,00 (−)' if value<0 else '≈ 0,00'
    return render.el_num(value)

def _allocation_blocks(allocation):
    from math import fsum
    parcels=sorted(allocation['parcels'].items())
    forms=sorted({form for _,record in parcels for form in record['forms']})
    rows=[]; diagnostic=[]
    for owner,record in [*parcels,('ΣΥΝΟΛΟ',allocation['totals'])]:
        gaps=record.get('gaps',{}).values()
        excluded=record.get('excluded',fsum(g['area'] for g in gaps if g['confirmed']))
        coverage=[record['forms'].get(form,0) for form in forms]
        rows.append([owner,record['initial'],*coverage,excluded,fsum([*coverage,excluded])])
        unconfirmed=record.get('unconfirmed',fsum(g['area'] for g in gaps if not g['confirmed']))
        diagnostic.append([owner,unconfirmed,record['overlap'],record['difference'],
                           record['claimed'],record['remaining'],record['claim_difference']])
    tables=[
        ('ΚΑΤΑΝΟΜΗ ΔΑΣΙΚΩΝ ΜΟΡΦΩΝ ΑΝΑ ΚΑΕΚ',['ΚΑΕΚ','Αρχικό (τ.μ.)',*forms,'ΕΞ','Άθροισμα (τ.μ.)'],rows),
        ('ΙΣΟΖΥΓΙΑ ΚΑΙ ΔΙΑΓΝΩΣΤΙΚΑ (τ.μ.)',
         ['ΚΑΕΚ','Ανεπιβεβαίωτα','Επικαλύψεις','Διαφορά κατανομής','Διεκδικούμενο','Εναπομένον','Διαφορά διεκδίκησης'],diagnostic)]
    for title,headers,data in tables:
        formatted=[[row[0],*(display_area(value) for value in row[1:])] for row in data]
        widths=[max(18.,_text_width_mm(header,True),*(_text_width_mm(row[i],row[0]=='ΣΥΝΟΛΟ')
                     for row in formatted)) for i,header in enumerate(headers)]
        html,height=render.summary_html(title,headers,formatted,widths,sum(widths),
                                       numeric_columns=range(1,len(headers)),total_row=True)
        yield dict(kind='summary',title=title,html=html,height=height,width=sum(widths))


def build_layout(project,layers,active,primary,group,kaeks,variables,eco=None,allocation=None,*,diagram_code=None,emblem=None,context_styles=None,locator=None):
    case=_case_values(variables,kaeks)
    if case['code'].lower()!=(diagram_code or group.lstrip('_')).lower():
        raise ValueError('Ο κωδικός διαγράμματος δεν συμφωνεί με την έκδοση των ενεργών πηγών: '+group.lstrip('_'))
    reconciled,parts,balance,mapping,audit=validate_sources(layers,primary,group,kaeks)
    headers={r['TMHMA']:dict(r,destination=mapping[r['TMHMA']]) for r in parts}
    blocks=_summary_blocks(parts,balance,reconciled[CLAIMS],mapping)
    if allocation is not None:
        blocks.extend(_allocation_blocks(allocation))
    for category,name in [('ΑΡΧΙΚΟ ΚΑΕΚ',ORIGINAL),('ΔΙΕΚΔΙΚΟΥΜΕΝΟ ΤΜΗΜΑ',CLAIMS),('ΠΡΟΤΕΙΝΟΜΕΝΟ ΝΕΟ ΚΑΕΚ',NEW)]:
        for key,rows in render.groups_from(reconciled[name]).items():
            blocks.extend(_measure_coordinate_block(b) for b in coordinate_blocks(category,key,rows,headers))
    if allocation is not None:
        by_gap=defaultdict(list)
        for kaek,identifier,ring,order,name,x,y in allocation['vertices']:
            area=allocation['parcels'][kaek]['gaps'][identifier]['area']
            by_gap[(kaek,identifier)].append(dict(RING_ID=ring,ORD=order,TXT=name,X=x,Y=y,EMVADON_TM=area))
        for (kaek,identifier),rows in sorted(by_gap.items(),key=lambda item:(item[0][0],int(item[0][1][2:]))):
            key=(identifier,identifier+' · ΚΑΕΚ '+kaek,'')
            blocks.extend(_measure_coordinate_block(b) for b in coordinate_blocks('ΕΞΑΙΡΟΥΜΕΝΟ ΤΗΣ ΚΥΡΩΣΗΣ',key,rows,{}))
    layout=QgsPrintLayout(project);layout.initializeDefaults()
    if not layout.loadFromTemplate(_xml(case,emblem=emblem),QgsReadWriteContext(),True):raise ValueError('Αποτυχία φόρτωσης Α2')
    maps=[i for i in layout.items() if isinstance(i,QgsLayoutItemMap)]
    if len(maps)!=1:raise ValueError('Αναμένεται ένας κύριος χάρτης')
    if audit.get('schema')=='DGMDY_VERTEX_REGISTRY_1':
        vertex_map=_source(layers,'DGMDY_VERTEX_MAP',group)
        active=[vertex_map]+[ly for ly in active if ly is not vertex_map and not ly.name().startswith(('KORYFES_','DGMDY_VERTICES_DD','DGMDY_VERTEX_REGISTRY'))]
    from .map_scale import restore_template_map_size
    template_map=next(e for e in read_element(render.QPT).findall('LayoutItem') if e.get('type')=='65639')
    map_width,map_height=map(float,template_map.get('size').split(',')[:2])
    map_x,map_y=map(float,template_map.get('position').split(',')[:2])
    main=maps[0];restore_template_map_size(main,map_width,map_height,map_x,map_y);main.setCrs(QgsCoordinateReferenceSystem('EPSG:2100'))
    main.setLayers(active);main.setKeepLayerSet(True)
    if context_styles:
        main.setFollowVisibilityPreset(False);main.setKeepLayerStyles(True);main.setLayerStyleOverrides(context_styles)
    ext=QgsRectangle(primary.extent());ext.scale(1.18);main.zoomToExtent(ext);main.refresh()
    for item in layout.items():
        if isinstance(item,QgsLayoutItemLegend):
            item.setLinkedMap(main);item.setAutoUpdateModel(False);root=item.model().rootGroup();root.removeAllChildren()
            for ly in active:
                if ly.name().startswith(('WORK_SELECTED','FOREST_DD_IN_KAEK','Εξαιρούμενα της κύρωσης')) or 'DASIKOS_XARTIS' in ly.name().upper():root.addLayer(ly)
            item.refresh()
            if eco is None and not any(ly.name()=='Εξαιρούμενα της κύρωσης' for ly in active):
                from .eco_style import add_exclusion_legend
                item.adjustBoxSize()
                add_exclusion_legend(layout,item)
    if eco is not None:
        from .eco_style import configure_map,append_legend_panel
        settings,counts,style_map=eco
        configure_map(layout,main,active,style_map)
        append_legend_panel(layout,counts,settings)
    from .map_scale import fit_map
    scale=fit_map(layout,main,primary,active,2,eco[0].get("scale_a2",0)) if eco else round(main.scale())
    restore_template_map_size(main,map_width,map_height,map_x,map_y)
    if not main.extent().contains(primary.extent()):raise ValueError('Το πλαίσιο του Υποδείγματος 2 δεν καλύπτει όλα τα ΚΑΕΚ.')
    if locator is not None:
        from .location_map import arrange_a2,add_inset
        arrange_a2(layout,main)
        add_inset(layout,main,locator,2)
    page=layout.pageCollection().page(0)
    if layout.pageCollection().pageCount()!=1:raise ValueError('Αναμενόταν ένα φύλλο')
    # Use actual template bounds, not the old hard-coded x=1105.
    # Page and the known decorative outer border are not content obstacles.
    origin=page.scenePos();base_width=page.pageSize().width()
    obstacles=[];outer_border=None
    for obj in layout.items():
        if not isinstance(obj,QgsLayoutItem) or isinstance(obj,QgsLayoutItemPage):continue
        r=obj.sceneBoundingRect();x=r.x()-origin.x();y=r.y()-origin.y();w=r.width();h=r.height()
        if isinstance(obj,QgsLayoutItemLabel) and not obj.text().strip() and w>base_width*0.9 and h>550:
            outer_border=obj;continue
        if w>0 and h>0:obstacles.append((x,y,w,h))
    left=main.sceneBoundingRect().right()-origin.x()+10.
    # Reserve the draft banner in the free upper-right header area.
    banner_x=556.841 if locator is not None else left
    banner=(banner_x,8.,min(440.,base_width-banner_x-12.),8.)
    if banner[2]<=0:raise ValueError('No room for draft banner')
    obstacles.append(banner)
    if locator is not None:
        from .compact_tables import reference_a2_positions
        placements,sheet_width=reference_a2_positions(blocks,obstacles,base_width,left)
    else:
        placements,sheet_width=adaptive_positions(blocks,obstacles,base_width,left)
    # Grow only if the full measured table rectangle needs it.

    page.setPageSize(QgsLayoutSize(sheet_width,594.))
    if outer_border is not None and sheet_width>base_width:
        old=outer_border.sizeWithUnits()
        outer_border.attemptResize(QgsLayoutSize(old.width()+sheet_width-base_width,old.height()))
    for n,(x,y,w,b) in enumerate(placements,1):
        if b['kind']=='coordinates':
            _native_coordinate_table(layout,x,y,w,b,n)
            continue
        item=QgsLayoutItemLabel(layout);layout.addLayoutItem(item);item.setId('DGMDY_LIVE_TABLE_{:03d}'.format(n))
        item.setMode(QgsLayoutItemLabel.ModeHtml);item.setText(b['html']);item.attemptMove(QgsLayoutPoint(x,y));item.attemptResize(QgsLayoutSize(w,b['height']));item.setBackgroundEnabled(True);item.setBackgroundColor(QColor('#FFFFFF'));item.setZValue(300)
    from .final_declaration import DRAFT_DECLARATION_NOTICE
    label=QgsLayoutItemLabel(layout);layout.addLayoutItem(label);label.setId('DGMDY_A2_STAGE');label.setText('' if variables.get('_dgmdy_prepared') else DRAFT_DECLARATION_NOTICE);label.attemptMove(QgsLayoutPoint(banner[0],banner[1]));label.attemptResize(QgsLayoutSize(banner[2],banner[3]));label.setZValue(301)
    layout.setName('DGMDY_YPOD_2'+group+'_DRAFT_'+uuid.uuid4().hex[:6])
    return layout,{'scale':scale,'mapping':mapping,'rows':{k:len(v) for k,v in reconciled.items()},'vertex_audit':audit,'sheet_width':sheet_width,'base_width':base_width,'table_positions_mm':[{'kind':b['kind'],'x':x,'y':y,'width':w,'height':b['height']} for x,y,w,b in placements],'blocks':len(blocks),'coordinate_warnings':coordinate_audit(reconciled),'coordinate_rows_rendered':sum(len(b['rows']) for b in blocks if b['kind']=='coordinates')}
