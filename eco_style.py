# -*- coding: utf-8 -*-
"""Read-only layout style snapshots. No changes to source layers or RC20."""
from .eco_registry import REGISTRY,BY_NAME,FOREST,DEFAULTS,entity_caption
from html import escape
from qgis.PyQt.QtGui import QColor,QFont
from qgis.core import (QgsFillSymbol,QgsMarkerSymbol,QgsLineSymbol,QgsSingleSymbolRenderer,
    QgsCategorizedSymbolRenderer,QgsRendererCategory,QgsMapLayerStyle,QgsPalLayerSettings,
    QgsTextFormat,QgsVectorLayerSimpleLabeling,QgsProperty,QgsLayoutItemLegend,QgsLayoutItemLabel,
    QgsLayoutPoint,QgsLayoutSize,QgsLinePatternFillSymbolLayer,QgsTextBufferSettings,Qgis)

def _label(layer,field,color,pt=8,expression=False,bold=False,priority=5,color_expression=None,vertex=False):
    s=QgsPalLayerSettings();s.fieldName=field;s.isExpression=expression
    font=QFont('Arial');font.setBold(bold and not vertex)
    fmt=QgsTextFormat();fmt.setFont(font);fmt.setSize(6 if vertex else pt);fmt.setColor(QColor(color));buffer=QgsTextBufferSettings();buffer.setEnabled(True);buffer.setSize(0.08 if vertex else 0.22);buffer.setColor(QColor('white'));fmt.setBuffer(buffer);s.setFormat(fmt);s.priority=priority
    if vertex:
        # Allow flexible placement and leader lines; never force overlapping text.
        from qgis.core import QgsSimpleLineCallout
        s.placement=Qgis.LabelPlacement.AroundPoint
        s.dist=1.2;s.distUnits=Qgis.RenderUnit.Millimeters
        placement=s.placementSettings()
        placement.setOverlapHandling(Qgis.LabelOverlapHandling.PreventOverlap)
        s.setPlacementSettings(placement)
        callout=QgsSimpleLineCallout()
        callout.setEnabled(True)
        callout.setLineSymbol(QgsLineSymbol.createSimple({'line_color':color,'line_width':'0.10','line_width_unit':'MM'}))
        callout.setMinimumLength(0.8)
        s.setCallout(callout)
    if color_expression:
        props=s.dataDefinedProperties();props.setProperty(QgsPalLayerSettings.Color,QgsProperty.fromExpression(color_expression));s.setDataDefinedProperties(props)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(s));layer.setLabelsEnabled(True)

def _fill(color,width,style='no',fill='#ffffff'):
    return QgsFillSymbol.createSimple({'color':fill,'style':style,'outline_color':color,'outline_width':str(width),'outline_width_unit':'MM','joinstyle':'miter'})

def _hatch(color,width,angle,spacing):
    symbol=_fill(color,width)
    hatch=QgsLinePatternFillSymbolLayer()
    hatch.setLineAngle(angle);hatch.setDistance(spacing);hatch.setDistanceUnit(Qgis.RenderUnit.Millimeters)
    hatch_color=_blend(color,10)
    hatch.setSubSymbol(QgsLineSymbol.createSimple({'line_color':hatch_color,'line_width':'0.13','line_width_unit':'MM'}))
    symbol.appendSymbolLayer(hatch)
    return symbol

def _blend(color,intensity):
    # Reference palette is already pale at intensity 12; blend linearly relative to white.
    c=QColor(color); factor=max(0,min(40,intensity))/12
    return QColor(*[max(0,min(255,round(255-(255-v)*factor))) for v in (c.red(),c.green(),c.blue())]).name()

def _base(name):
    if name.startswith('Εξαιρούμενα της κύρωσης'):return 'EXCLUSION'
    if name.startswith('Κορυφές ΕΞΚ'):return 'EXCLUSION_VERTICES'
    for b in ('DGMDY_VERTEX_MAP','KORYFES_DIEKDIKOUMENON','KORYFES_ARXIKOU_KAEK','KORYFES_NEON_KAEK','KORYFES_TELIKOU_KAEK','DGMDY_VERTICES_DD','FOREST_DD_IN_KAEK','FOREST_FINAL_SRC','DGM_PROP_FINAL_SRC','WORK_SELECTED','KAEK_CONTEXT','WORK_KAEK','DASIKOS_XARTIS'):
        if name.upper().startswith(b):return b
    return ''

def map_layers(active,selected,primary):
    # Avoid drawing duplicated raw vertex layers and duplicate KAEK boundaries.
    # No changes to the layer tree or source geometry.
    result=[]
    order=('KORYFES_DIEKDIKOUMENON','KORYFES_ARXIKOU_KAEK','FOREST_FINAL_SRC','FOREST_DD_IN_KAEK','DGM_PROP_FINAL_SRC','WORK_SELECTED','KAEK_CONTEXT','WORK_KAEK','DASIKOS_XARTIS')
    if any(_base(l.name())=='DGMDY_VERTEX_MAP' for l in selected):
        order=('DGMDY_VERTEX_MAP',)+order[2:]
    for b in order:
        candidates=[l for l in (selected if b not in ('KAEK_CONTEXT','WORK_KAEK','DASIKOS_XARTIS') else active) if _base(l.name())==b and l.isSpatial()]
        if b=='WORK_KAEK' and any(_base(l.name())=='KAEK_CONTEXT' for l in active):continue
        if b=='WORK_SELECTED':candidates=[primary]
        if len(candidates)>1:raise ValueError('Πολλαπλές πηγές συμβολισμού: '+b)
        result.extend(candidates)
    return result

def apply_style(layer,settings):
    b=_base(layer.name());s=settings
    if not b:return False
    if b=='EXCLUSION':
        layer.setRenderer(QgsSingleSymbolRenderer(_hatch('#397143',0.40,0,1.5)))
        if {'TMHMA','KAEK'}.issubset(layer.fields().names()):
            _label(layer,"\"TMHMA\" || ' · ' || \"KAEK\"",'#285331',8,True,priority=7)
    elif b=='EXCLUSION_VERTICES':
        label_exclusion_vertices(layer)
    elif b=='DASIKOS_XARTIS':
        field=next((f.name() for f in layer.fields() if f.name().upper()=='KATHGORDX'),None)
        if not field:raise ValueError('Λείπει KATHGORDX για οικονομικό συμβολισμό')
        categories=[]
        values=list(FOREST)
        # Eleven standard forest forms and one catch-all category.
        for v in values:
            fill,desc=FOREST.get(v,('#f0f0f0','Λοιπός χαρακτηρισμός'))
            categories.append(QgsRendererCategory(v,_fill('#a7b2a2',0.10,'solid',_blend(fill,s['forest_intensity'])),v+' — '+desc))
        categories.append(QgsRendererCategory(None,_fill('#aaaaaa',0.10,'solid',_blend('#f0f0f0',s['forest_intensity'])),'Λοιποί χαρακτηρισμοί'))
        layer.setRenderer(QgsCategorizedSymbolRenderer(field,categories));_label(layer,field,'#4b594b',8)
    elif b in ('WORK_SELECTED','WORK_KAEK','KAEK_CONTEXT'):
        from .kaek_import import kaek_text_field
        field=layer.fields().at(kaek_text_field(layer)).name()
        if b=='WORK_SELECTED':
            layer.setRenderer(QgsSingleSymbolRenderer(_hatch(s['blue'],s['kaek_width'],45,2)))
            _label(layer,field,QColor(s['blue_text']).darker(125).name(),10,bold=True,priority=7)
        else:
            layer.setRenderer(QgsSingleSymbolRenderer(_fill('#697d87',0.10)))
            # The selected parcels have their own higher-priority labels.
            from qgis.core import QgsExpression
            quoted=QgsExpression.quotedColumnRef(field)
            keys=','.join(QgsExpression.quotedString(k) for k in s.get('selected_kaeks',()))
            valid=f"regexp_match({quoted}, '^[0-9]{{12}}$') > 0"
            selected=f' AND {quoted} NOT IN ({keys})' if keys else ''
            expr=f'CASE WHEN {valid}{selected} THEN {quoted} ELSE NULL END'
            _label(layer,expr,'#495d67',8,expression=True,priority=4)
    elif b in ('FOREST_DD_IN_KAEK','FOREST_FINAL_SRC'):
        layer.setRenderer(QgsSingleSymbolRenderer(_hatch(s['red'],s['claim_width'],135,1.8) if b=='FOREST_DD_IN_KAEK' else _fill(s['red'],s['claim_width'])))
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
            cats.append(QgsRendererCategory(value,QgsMarkerSymbol.createSimple({'name':'circle','color':color,'outline_style':'no','size':'0.5','size_unit':'MM'}),title))
        layer.setRenderer(QgsCategorizedSymbolRenderer(role,cats))
        expr='CASE WHEN "IS_CLAIM"=1 THEN '+repr(red)+' WHEN "IS_ORIG"=1 THEN '+repr(blue)+' ELSE '+repr(purple)+' END'
        _label(layer,'TXT',red,8,bold=True,priority=9,color_expression=expr,vertex=True)
    else:
        color=s['blue_text'] if b=='KORYFES_ARXIKOU_KAEK' else QColor(s['red_text']).darker(135).name()
        symbol=QgsMarkerSymbol.createSimple({'name':'circle','color':color,'outline_style':'no','size':'0.5','size_unit':'MM'})
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))
        if 'TXT' in layer.fields().names():_label(layer,'TXT',color,8,vertex=True)
    return True

def overrides(layers,settings):
    result={}
    for source in layers:
        clone=source.clone()
        if not clone or not clone.isValid():raise ValueError('Αδυναμία ασφαλούς αντιγράφου '+source.name())
        if apply_style(clone,settings):
            style=QgsMapLayerStyle();style.readFromLayer(clone);result[source.id()]=style.xmlData()
    return result

EXCLUSION_LEGEND='<span style="color:#397143">——</span> ΕΞΑΙΡΟΥΜΕΝΕΣ ΤΗΣ ΚΥΡΩΣΗΣ'


def label_exclusion_vertices(layer):
    symbol=QgsMarkerSymbol.createSimple({'name':'circle','color':'#397143','outline_style':'no','size':'0.5'})
    layer.setRenderer(QgsSingleSymbolRenderer(symbol))
    _label(layer,'TXT','#285331',8,bold=True,priority=9,vertex=True)


def legend_html(counts,settings):
    # Explicitly distinguish the content of the real DXF from map overlay symbols.
    rows=['<b>ΕΠΙΠΕΔΑ DXF — ΠΙΝΑΚΑΣ Α</b>']
    rows.append('<span style="color:#555">Προδιαγραφές · [n] οντότητες πραγματικού DXF · χωριστός τεχνικός έλεγχος</span>' if counts is not None else '<span style="color:#555">Προδιαγραφές — πραγματικό DXF μη ταυτοποιημένο</span>')
    from .eco_registry import SPECIAL
    for num,n,desc,types,color,example in REGISTRY:
        if n in SPECIAL and (counts is None or n not in counts):continue
        if n in ('FOREST_FINAL','TOPO_PROP','AREA_A','AREA_D'):color=settings['red']
        if n=='PST_KAEK':color=settings['blue']
        if n=='KORYFES':color=settings['red_text']
        mark=('– – ' if n in ('BOUND_UNIMPL','TOPO_PROP') else '━━ ' if 'CLOSED' in types or 'LWPOLYLINE' in types else '● ' if 'POINT' in types else '')+escape(example)
        actual=f' [{sum(counts.get(n,{}).values())}]' if counts is not None else ''
        rows.append(f'<span style="color:{color}">{mark}</span> <b>{n}</b>{actual} — {escape(desc)} <span style="color:#555">{entity_caption(types)}'+(f' · TXT={escape(example)}' if example else '')+'</span>')
    if counts is not None and 'AREA_A' in counts:
        actual=counts['AREA_A']
        status=('TEXT παρόν — απαιτείται έλεγχος έναντι δοκιμής 16/12/2026' if actual.get('TEXT') else 'TEXT απουσιάζει — τεχνική επαλήθευση στο χωριστό report')
        rows.append('<span style="color:#555">AREA_A πραγματικό DXF: '+status+' · όχι πιστοποίηση</span>')
    if counts is not None and 'AUX_AREA_LABELS' in counts:
        rows.append('<b>AUX_AREA_LABELS</b> — Βοηθητική αρίθμηση τμημάτων (TEXT, εκτός Πίνακα Α)')

    return '<html><body style="font-family:Arial;font-size:9pt;line-height:112%">'+'<br>'.join(rows)+'</body></html>'

MAP_LEGEND_NAMES={
    'EXCLUSION':'Εξαιρούμενες της κύρωσης (ΕΞ)',
    'EXCLUSION_VERTICES':'Κορυφές εξαιρουμένων (ΕΞΚ)',
    'WORK_SELECTED':'Εξεταζόμενα ΚΑΕΚ',
    'WORK_KAEK':'Όμορα ΚΑΕΚ / υπόβαθρο',
    'KAEK_CONTEXT':'Όμορα ΚΑΕΚ / υπόβαθρο',
    'FOREST_DD_IN_KAEK':'Διεκδικούμενα τμήματα',
    'FOREST_FINAL_SRC':'Τελικά όρια διεκδίκησης',
    'DGM_PROP_FINAL_SRC':'Προτεινόμενα νέα γεωτεμάχια',
    'DGMDY_VERTEX_MAP':'Κορυφές γεωμετρικής μεταβολής',
    'KORYFES_ARXIKOU_KAEK':'Αρχικές κορυφές',
    'KORYFES_DIEKDIKOUMENON':'Διεκδικούμενες κορυφές',
    'DASIKOS_XARTIS':'Μορφές δασικού χάρτη',
}

def bind_map_legend(legend,main,layers,style_map):
    legend.setLinkedMap(main)
    legend.setAutoUpdateModel(False)
    model=legend.model()
    root=model.rootGroup();root.removeAllChildren()
    for layer in layers:
        caption=MAP_LEGEND_NAMES.get(_base(layer.name()))
        if caption:
            node=root.addLayer(layer)
            # Only the private legend tree changes, never the source name.
            node.setUseLayerName(False);node.setName(caption)
    model.setLayerStyleOverrides(style_map)
    from qgis.core import QgsMapLayerLegendUtils
    # A single-symbol legend displays the symbol's node label, which is not
    # always the layer-tree title. Override that private label as well.
    for node in root.findLayers():
        model.refreshLayerLegend(node)
        labels=model.layerLegendNodes(node)
        if len(labels)==1 and _base(node.layer().name()) not in ('DASIKOS_XARTIS','DGMDY_VERTEX_MAP'):
            QgsMapLayerLegendUtils.setLegendNodeUserLabel(node,0,node.name())
            model.refreshLayerLegend(node)
    legend.setTitle('ΥΠΟΜΝΗΜΑ ΧΑΡΤΗ')
    legend.refresh();legend.adjustBoxSize()

def restore_map_legends(layout):
    """Restore legend-only overrides lost by QGIS when a project is reopened."""
    for legend in [i for i in layout.items() if isinstance(i,QgsLayoutItemLegend)]:
        main=legend.linkedMap()
        if main is None or legend.autoUpdateModel():
            continue
        styles=main.layerStyleOverrides()
        if not styles or not any(_base(l.name())=='DASIKOS_XARTIS' and l.id() in styles for l in main.layers()):
            continue
        # The approved room, position and main map must be preserved.
        pos=legend.positionWithUnits()
        size=legend.sizeWithUnits()
        resize=legend.resizeToContents()
        bind_map_legend(legend,main,main.layers(),styles)
        legend.setResizeToContents(False)
        legend.attemptMove(pos)
        legend.attemptResize(size)
        legend.setResizeToContents(resize)
        legend.refresh()

def configure_map(layout,main,layers,style_map):
    main.setFollowVisibilityPreset(False);main.setLayers(layers);main.setKeepLayerSet(True);main.setKeepLayerStyles(True);main.setLayerStyleOverrides(style_map);main.refresh()
    for legend in [i for i in layout.items() if isinstance(i,QgsLayoutItemLegend)]:
        bind_map_legend(legend,main,layers,style_map)
    # Preserve the authentic legend item. The caller relocates it to a safe
    # non-overlapping area along with the independent DXF catalogue.

def add_catalogue(layout,counts,settings,x,y,w,h):
    item=QgsLayoutItemLabel(layout);layout.addLayoutItem(item);item.setId('DGMDY_ECO_DXF_LEGEND');item.setMode(QgsLayoutItemLabel.ModeHtml)
    item.setText(legend_html(counts,settings));item.attemptMove(QgsLayoutPoint(x,y));item.attemptResize(QgsLayoutSize(w,h));item.setBackgroundEnabled(True);item.setBackgroundColor(QColor('white'));item.setZValue(250)
    return item



def append_legend_panel(layout,counts,settings,*,forest_text=None):
    """Preserve native map legend and full original forest text outside map.

    Extend only the sheet and outer border. Existing map scale/extent and
    original template on disk stay unchanged.
    """
    pages=layout.pageCollection()
    if pages.pageCount()!=1:raise ValueError('Υπόμνημα: αναμενόταν ένα φύλλο.')
    page=pages.page(0);width=page.pageSize().width();height=page.pageSize().height()
    frame=layout.itemById('DGMDY_A1_FRAME')
    if frame is None:
        candidates=[item for item in layout.items() if isinstance(item,QgsLayoutItemLabel)
                    and not item.text().strip() and item.frameEnabled()
                    and item.sizeWithUnits().width()>width*.9 and item.sizeWithUnits().height()>550]
        if len(candidates)!=1:raise ValueError('Υπόμνημα: δεν αναγνωρίστηκε το εξωτερικό πλαίσιο.')
        frame=candidates[0]
    legends=[item for item in layout.items() if isinstance(item,QgsLayoutItemLegend)]
    if not legends:raise ValueError('Υπόμνημα: δεν βρέθηκε το αυθεντικό αντικείμενο QGIS.')
    main=legends[0].linkedMap()
    if main is None:
        raise ValueError('Legend has no linked map')
    origin=page.scenePos()
    x=main.sceneBoundingRect().right()-origin.x()+10.
    y=max(12.,main.sceneBoundingRect().top()-origin.y())
    largest=172.
    for legend in legends:
        legend.setVisibility(True);legend.setResizeToContents(True)
        legend.refresh();legend.adjustBoxSize()
        legend.attemptMove(QgsLayoutPoint(x,y))
        # Layout preview can underestimate style-overridden category rows
        # until first paint. Reserve a conservative physical footprint and
        # prevent automatic resizing from intruding on the technical catalogue.
        from qgis.core import QgsLegendRenderer
        measured=QgsLegendRenderer(legend.model(),legend.legendSettings()).minimumSize()
        node_count=sum((len(ns)+1 if len(ns)>1 else 1)
                       for n in legend.model().rootGroup().findLayers()
                       for ns in [legend.model().layerLegendNodes(n)])
        size=legend.sizeWithUnits()
        reserved_h=max(size.height(),measured.height(),node_count*6.8+12.)
        reserved_w=max(size.width(),measured.width(),106.)
        legend.setResizeToContents(False)
        legend.attemptResize(QgsLayoutSize(reserved_w,reserved_h))
        largest=max(largest,reserved_w);y+=reserved_h+8
    if forest_text is not None:
        forest_text.setVisibility(True)
        forest_text.attemptMove(QgsLayoutPoint(x,y))
        size=forest_text.sizeWithUnits();largest=max(largest,size.width());y+=size.height()+6
    # Wider than the longest original catalogue lines; keep the existing
    # 9pt wording and reserve ample additional vertical space.
    catalogue_height=max(90.,4.7*(legend_html(counts,settings).count('<br>')+6))
    catalogue=add_catalogue(layout,counts,settings,x,y,172.,catalogue_height)
    y+=catalogue_height
    if y+12.>height:raise ValueError('Υπόμνημα: το πλήρες περιεχόμενο υπερβαίνει το διαθέσιμο ύψος.')
    extra=max(0.,x+largest+12.-width)
    old=frame.sizeWithUnits();page.setPageSize(QgsLayoutSize(width+extra,height))
    frame.attemptResize(QgsLayoutSize(old.width()+extra,old.height()))
    for item in [*legends,*([forest_text] if forest_text is not None else []),catalogue]:
        if not frame.sceneBoundingRect().contains(item.sceneBoundingRect()):
            raise ValueError('Υπόμνημα: περιεχόμενο εκτός εξωτερικού πλαισίου.')
    return catalogue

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
