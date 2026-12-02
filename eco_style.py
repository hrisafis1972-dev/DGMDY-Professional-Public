# -*- coding: utf-8 -*-
"""Read-only layout style snapshots. No changes to source layers or RC20."""
from .eco_registry import REGISTRY,BY_NAME,FOREST,DEFAULTS,entity_caption
from html import escape
from qgis.PyQt.QtGui import QColor,QFont
from qgis.core import (QgsFillSymbol,QgsMarkerSymbol,QgsLineSymbol,QgsSingleSymbolRenderer,
    QgsCategorizedSymbolRenderer,QgsRendererCategory,QgsMapLayerStyle,QgsPalLayerSettings,
    QgsTextFormat,QgsVectorLayerSimpleLabeling,QgsProperty,QgsLayoutItemLegend,QgsLayoutItemLabel,
    QgsLayoutPoint,QgsLayoutSize,QgsLinePatternFillSymbolLayer,QgsTextBufferSettings,Qgis)

def _label(layer,field,color,pt=8,expression=False,bold=False,priority=5,color_expression=None):
    s=QgsPalLayerSettings();s.fieldName=field;s.isExpression=expression
    font=QFont('Arial');font.setBold(bold)
    fmt=QgsTextFormat();fmt.setFont(font);fmt.setSize(pt);fmt.setColor(QColor(color));buffer=QgsTextBufferSettings();buffer.setEnabled(True);buffer.setSize(0.22);buffer.setColor(QColor('white'));fmt.setBuffer(buffer);s.setFormat(fmt);s.priority=priority
    if color_expression:
        props=s.dataDefinedProperties();props.setProperty(QgsPalLayerSettings.Color,QgsProperty.fromExpression(color_expression));s.setDataDefinedProperties(props)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(s));layer.setLabelsEnabled(True)

def _fill(color,width,style='no',fill='#ffffff'):
    return QgsFillSymbol.createSimple({'color':fill,'style':style,'outline_color':color,'outline_width':str(width),'outline_width_unit':'MM','joinstyle':'miter'})

def _hatch(color,width,angle,spacing):
    symbol=_fill(color,width)
    hatch=QgsLinePatternFillSymbolLayer()
    hatch.setLineAngle(angle);hatch.setDistance(spacing);hatch.setDistanceUnit(Qgis.RenderUnit.Millimeters)
    hatch_color=_blend(color,6)
    hatch.setSubSymbol(QgsLineSymbol.createSimple({'line_color':hatch_color,'line_width':'0.08','line_width_unit':'MM'}))
    symbol.appendSymbolLayer(hatch)
    return symbol

def _blend(color,intensity):
    # Reference palette is already pale at intensity 12; blend linearly relative to white.
    c=QColor(color); factor=max(0,min(40,intensity))/12
    return QColor(*[max(0,min(255,round(255-(255-v)*factor))) for v in (c.red(),c.green(),c.blue())]).name()

def _base(name):
    for b in ('DGMDY_VERTEX_MAP','KORYFES_DIEKDIKOUMENON','KORYFES_ARXIKOU_KAEK','KORYFES_NEON_KAEK','KORYFES_TELIKOU_KAEK','DGMDY_VERTICES_DD','FOREST_DD_IN_KAEK','FOREST_FINAL_SRC','DGM_PROP_FINAL_SRC','WORK_SELECTED','WORK_KAEK','DASIKOS_XARTIS'):
        if name.upper().startswith(b):return b
    return ''

def map_layers(active,selected,primary):
    # Avoid drawing duplicated raw vertex layers and duplicate KAEK boundaries.
    # No changes to the layer tree or source geometry.
    result=[]
    order=('KORYFES_DIEKDIKOUMENON','KORYFES_ARXIKOU_KAEK','FOREST_FINAL_SRC','FOREST_DD_IN_KAEK','DGM_PROP_FINAL_SRC','WORK_SELECTED','WORK_KAEK','DASIKOS_XARTIS')
    if any(_base(l.name())=='DGMDY_VERTEX_MAP' for l in selected):
        order=('DGMDY_VERTEX_MAP',)+order[2:]
    for b in order:
        candidates=[l for l in (selected if b not in ('WORK_KAEK','DASIKOS_XARTIS') else active) if _base(l.name())==b and l.isSpatial()]
        if b=='WORK_SELECTED':candidates=[primary]
        if len(candidates)>1:raise ValueError('Πολλαπλές πηγές συμβολισμού: '+b)
        result.extend(candidates)
    return result

def apply_style(layer,settings):
    b=_base(layer.name());s=settings
    if not b:return False
    if b=='DASIKOS_XARTIS':
        field=next((f.name() for f in layer.fields() if f.name().upper()=='KATHGORDX'),None)
        if not field:raise ValueError('Λείπει KATHGORDX για οικονομικό συμβολισμό')
        categories=[]
        values=list(FOREST)
        old=layer.renderer()
        if isinstance(old,QgsCategorizedSymbolRenderer):
            for cat in old.categories():
                v=cat.value()
                if isinstance(v,str) and v and v not in values:values.append(v)
        for v in values:
            fill,desc=FOREST.get(v,('#f0f0f0','Λοιπός χαρακτηρισμός'))
            categories.append(QgsRendererCategory(v,_fill('#a7b2a2',0.10,'solid',_blend(fill,s['forest_intensity'])),v+' — '+desc))
        categories.append(QgsRendererCategory(None,_fill('#aaaaaa',0.10,'solid',_blend('#f0f0f0',s['forest_intensity'])),'Λοιποί χαρακτηρισμοί'))
        layer.setRenderer(QgsCategorizedSymbolRenderer(field,categories));_label(layer,field,'#4b594b',8)
    elif b in ('WORK_SELECTED','WORK_KAEK'):
        layer.setRenderer(QgsSingleSymbolRenderer(_hatch(s['blue'],s['kaek_width'],45,7) if b=='WORK_SELECTED' else _fill(s['blue'],0.10)))
        field=next((f.name() for f in layer.fields() if f.name().upper()=='KAEK'),None)
        if field and b=='WORK_SELECTED':_label(layer,field,QColor(s['blue_text']).darker(125).name(),10,bold=True,priority=7)
        else:layer.setLabelsEnabled(False)
    elif b in ('FOREST_DD_IN_KAEK','FOREST_FINAL_SRC'):
        layer.setRenderer(QgsSingleSymbolRenderer(_hatch(s['red'],s['claim_width'],135,6) if b=='FOREST_DD_IN_KAEK' else _fill(s['red'],s['claim_width'])))
        if b=='FOREST_DD_IN_KAEK' and 'PART_ID' in layer.fields().names() and s.get('area_prefix') in ('A','Δ'):_label(layer,"'"+s['area_prefix']+"' || to_string(\"PART_ID\")",s['red_text'],9,True)
        else:layer.setLabelsEnabled(False)
    elif b=='DGM_PROP_FINAL_SRC':
        layer.setRenderer(QgsSingleSymbolRenderer(_fill('#9874ad',0.15)));layer.setLabelsEnabled(False)
    elif b=='DGMDY_VERTEX_MAP' and {'IS_CLAIM','IS_ORIG','IS_NEW'}.issubset(layer.fields().names()):
        # Keep one canonical feature per position; distinguish the roles visually.
        blue=QColor(s['blue_text']).darker(125).name();red=QColor(s['red_text']).darker(135).name();purple='#604478'
        role="CASE WHEN \"IS_CLAIM\"=1 THEN 'claim' WHEN \"IS_ORIG\"=1 THEN 'original' ELSE 'new' END"
        cats=[]
        for value,color,title in [('claim',red,'Διεκδικούμενες / κοινές κορυφές'),('original',blue,'Λοιπές αρχικές κορυφές'),('new',purple,'Λοιπές νέες κορυφές')]:
            cats.append(QgsRendererCategory(value,QgsMarkerSymbol.createSimple({'name':'circle','color':color,'outline_style':'no','size':'0.9','size_unit':'MM'}),title))
        layer.setRenderer(QgsCategorizedSymbolRenderer(role,cats))
        expr='CASE WHEN "IS_CLAIM"=1 THEN '+repr(red)+' WHEN "IS_ORIG"=1 THEN '+repr(blue)+' ELSE '+repr(purple)+' END'
        _label(layer,'TXT',red,9,bold=True,priority=9,color_expression=expr)
    else:
        color=s['blue_text'] if b=='KORYFES_ARXIKOU_KAEK' else QColor(s['red_text']).darker(135).name()
        symbol=QgsMarkerSymbol.createSimple({'name':'circle','color':color,'outline_style':'no','size':'0.8','size_unit':'MM'})
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))
        if 'TXT' in layer.fields().names():_label(layer,'TXT',color,9)
    return True

def overrides(layers,settings):
    result={}
    for source in layers:
        clone=source.clone()
        if not clone or not clone.isValid():raise ValueError('Αδυναμία ασφαλούς αντιγράφου '+source.name())
        if apply_style(clone,settings):
            style=QgsMapLayerStyle();style.readFromLayer(clone);result[source.id()]=style.xmlData()
    return result

EXCLUSION_LEGEND='<span style="color:#397143">——</span> Εξαιρούμενα της κύρωσης'


def label_exclusion_vertices(layer):
    symbol=QgsMarkerSymbol.createSimple({'name':'circle','color':'#397143','outline_style':'no','size':'0.9'})
    layer.setRenderer(QgsSingleSymbolRenderer(symbol))
    _label(layer,'TXT','#285331',8,bold=True,priority=8)


def legend_html(counts,settings):
    # Explicitly distinguish the content of the real DXF from map overlay symbols.
    rows=['<b>ΕΠΙΠΕΔΑ DXF — ΠΙΝΑΚΑΣ Α</b>']
    rows.append('<span style="color:#555">Κατάλογος αρχείου — όχι όλα τα επίπεδα απεικονίζονται</span>' if counts is not None else '<span style="color:#555">Προδιαγραφές — πραγματικό DXF μη ταυτοποιημένο</span>')
    from .eco_registry import SPECIAL
    for num,n,desc,types,color,example in REGISTRY:
        if n in SPECIAL and (counts is None or n not in counts):continue
        if n in ('FOREST_FINAL','TOPO_PROP','AREA_A','AREA_D'):color=settings['red']
        if n=='PST_KAEK':color=settings['blue']
        if n=='KORYFES':color=settings['red_text']
        mark=('– – ' if n in ('BOUND_UNIMPL','TOPO_PROP') else '━━ ' if 'CLOSED' in types or 'LWPOLYLINE' in types else '● ' if 'POINT' in types else '')+escape(example)
        note=''
        if counts is not None:
            if n not in counts:note=' · χωρίς πληροφορία'
            else:
                missing=set(types)-set(counts[n]);note=' · λείπει '+entity_caption(sorted(missing)) if missing else ''
        rows.append(f'<span style="color:{color}">{mark}</span> <b>{n}</b> — {escape(desc)} <span style="color:#555">{entity_caption(types)}'+(f' · TXT={escape(example)}' if example else '')+escape(note)+'</span>')
    if counts is not None and 'AUX_AREA_LABELS' in counts:
        rows.append('<b>AUX_AREA_LABELS</b> — Βοηθητική αρίθμηση τμημάτων (TEXT, εκτός Πίνακα Α)')
    rows.append(f'<span style="color:{settings["blue"]}">////</span> Εξεταζόμενα ΚΑΕΚ · μπλε διαγράμμιση')
    rows.append(f'<span style="color:{settings["red"]}">&#92;&#92;&#92;&#92;</span> Διεκδικούμενα · κόκκινη διαγράμμιση')
    rows.append(EXCLUSION_LEGEND + (' · <span style="color:#285331">● ΕΞΚ</span> Νέες κορυφές' if settings.get('excluded') else ''))
    rows.append(f'<span style="color:{QColor(settings["red_text"]).darker(135).name()}">● Δ1</span> Διεκδικούμενες / κοινές κορυφές')
    rows.append(f'<span style="color:{QColor(settings["blue_text"]).darker(125).name()}">● 12</span> Λοιπές αρχικές κορυφές &nbsp; <span style="color:#604478">● N1</span> Λοιπές νέες κορυφές')
    rows.append('<b>ΜΟΡΦΕΣ ΔΑΣΙΚΟΥ ΧΑΡΤΗ</b>')
    for k,(color,desc) in FOREST.items():
        rows.append(f'<span style="background-color:{_blend(color,settings["forest_intensity"])}">&nbsp; {k} &nbsp;</span> {escape(desc)}')
    rows.append('<span style="background-color:#f0f0f0">&nbsp; Λοιπά &nbsp;</span> Άλλοι χαρακτηρισμοί')
    return '<html><body style="font-family:Arial;font-size:8pt;line-height:105%">'+'<br>'.join(rows)+'</body></html>'

def configure_map(layout,main,layers,style_map):
    main.setFollowVisibilityPreset(False);main.setLayers(layers);main.setKeepLayerSet(True);main.setKeepLayerStyles(True);main.setLayerStyleOverrides(style_map);main.refresh()
    for item in list(layout.items()):
        if isinstance(item,QgsLayoutItemLegend):
            layout.removeLayoutItem(item)

def add_catalogue(layout,counts,settings,x,y,w,h):
    item=QgsLayoutItemLabel(layout);layout.addLayoutItem(item);item.setId('DGMDY_ECO_DXF_LEGEND');item.setMode(QgsLayoutItemLabel.ModeHtml)
    item.setText(legend_html(counts,settings));item.attemptMove(QgsLayoutPoint(x,y));item.attemptResize(QgsLayoutSize(w,h));item.setBackgroundEnabled(True);item.setBackgroundColor(QColor('white'));item.setZValue(250)
    return item


def add_exclusion_legend(layout, legend):
    label=QgsLayoutItemLabel(layout)
    label.setId('DGMDY_EXCLUSION_LEGEND')
    label.setMode(QgsLayoutItemLabel.ModeHtml)
    label.setText('<span style="font-size:8pt">'+EXCLUSION_LEGEND+'</span>')
    layout.addLayoutItem(label)
    rect=legend.sceneBoundingRect()
    label.attemptMove(QgsLayoutPoint(rect.x(),rect.bottom()+1))
    label.attemptResize(QgsLayoutSize(65,8))
    label.setBackgroundEnabled(True);label.setBackgroundColor(QColor('white'))
    label.setZValue(250)

def load_dxf_preview(project,path,settings):
    """Actual ASCII DXF entities, read-only memory preview. No new DXF is written.
    Closed polylines shown as outlines (no assumption about shells/holes).
    """
    from .dgmdy_dxf_validator import _read_pairs,_entities,_single,_parse_poly
    from qgis.core import QgsVectorLayer,QgsFeature,QgsField,QgsGeometry,QgsPointXY
    from qgis.PyQt.QtCore import QVariant
    from collections import defaultdict
    from math import isfinite
    from pathlib import Path
    from uuid import uuid4
    groups=defaultdict(list); skipped=[]
    for e in _entities(_read_pairs(path)):
        name=_single(e,8,'0');t=e['type']
        if name not in BY_NAME:continue
        try:
            if t=='LWPOLYLINE':
                if any(k==42 and float(v)!=0 for k,v in e['data']):raise ValueError('καμπύλη bulge — δεν αποδίδεται ως ευθύγραμμη')
                pts=_parse_poly(e)
                if len(pts)<2 or not all(isfinite(x) and isfinite(y) for x,y in pts):raise ValueError('μη έγκυρη πολυγραμμή')
                if int(_single(e,70,0))&1 and pts[0]!=pts[-1]:pts.append(pts[0])
                geom=QgsGeometry.fromPolylineXY([QgsPointXY(x,y) for x,y in pts]);kind='LineString';txt=''
            elif t in ('TEXT','POINT'):
                x,y=float(_single(e,10)),float(_single(e,20))
                if not (isfinite(x) and isfinite(y)):raise ValueError('μη έγκυρο σημείο')
                geom=QgsGeometry.fromPointXY(QgsPointXY(x,y));kind='Point';txt=_single(e,1,'') if t=='TEXT' else ''
            else:raise ValueError('μη υποστηριζόμενη οντότητα '+t)
            groups[(name,kind,t)].append((geom,txt))
        except Exception as exc:skipped.append(name+': '+str(exc))
    prepared=[]
    for _,name,desc,types,color,example in REGISTRY:
        for (n,kind,t),features in groups.items():
            if n!=name:continue
            c=settings['blue'] if n=='PST_KAEK' else settings['red'] if n in ('FOREST_FINAL','TOPO_PROP','AREA_A','AREA_D','KORYFES') else color
            ly=QgsVectorLayer(kind+'?crs=EPSG:2100',f'{name} — {desc} [{t}: {len(features)}]','memory')
            if not ly.isValid():raise ValueError('Αδυναμία δημιουργίας προσωρινού επιπέδου '+name)
            provider=ly.dataProvider();provider.addAttributes([QgsField('TXT',QVariant.String)]);ly.updateFields()
            fs=[]
            for geom,txt in features:
                f=QgsFeature(ly.fields());f.setGeometry(geom);f.setAttributes([txt]);fs.append(f)
            ok,_=provider.addFeatures(fs)
            if not ok:raise ValueError('Αποτυχία εισαγωγής προσωρινών αντικειμένων '+name)
            ly.updateExtents()
            if kind=='LineString':
                sym=QgsLineSymbol.createSimple({'line_color':c,'line_width':str(settings['kaek_width'] if n=='PST_KAEK' else settings['claim_width'] if n in ('FOREST_FINAL','TOPO_PROP','AREA_A','AREA_D') else 0.10),'line_style':'dash' if n in ('BOUND_UNIMPL','TOPO_PROP') else 'solid'})
            else:
                sym=QgsMarkerSymbol.createSimple({'name':'circle','color':c,'outline_style':'no','size':'0.8' if t=='POINT' else '0','size_unit':'MM'})
                if t=='TEXT':_label(ly,'TXT',settings['blue_text'] if n=='PST_KAEK' else settings['red_text'] if n in ('KORYFES','AREA_A','AREA_D') else c,8)
            ly.setRenderer(QgsSingleSymbolRenderer(sym));ly.setCustomProperty('dgmdy/dxf_preview',True)
            prepared.append(ly)
    if not prepared:raise ValueError('Δεν βρέθηκαν αναγνώσιμα αντικείμενα Πίνακα Α')
    tree=project.layerTreeRoot();group=tree.insertGroup(0,'DXF — ΕΛΕΓΧΟΣ '+Path(path).stem+' · προσωρινό '+uuid4().hex[:4]);group.setCustomProperty('dgmdy/dxf_preview',True);ids=[]
    try:
        for ly in prepared:
            project.addMapLayer(ly,False);ids.append(ly.id());node=group.addLayer(ly);node.setItemVisibilityChecked(False)
    except Exception:
        for lid in ids:project.removeMapLayer(lid)
        tree.removeChildNode(group);raise
    group.setExpanded(True)
    return len(prepared),skipped
