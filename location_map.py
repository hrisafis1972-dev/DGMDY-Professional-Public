"""TASK08: shared, read-only location inset for both diagram layouts."""
from pathlib import Path
from math import ceil
from qgis.core import (
    QgsCoordinateReferenceSystem, QgsFeatureRequest, QgsFillSymbol,
    QgsGeometryGeneratorSymbolLayer, QgsLayoutItem, QgsLayoutItemLabel,
    QgsLayoutItemMap, QgsLayoutItemPage, QgsLayoutPoint, QgsLayoutSize,
    QgsLayoutItemLegend, QgsLayoutItemPicture, QgsLayoutItemScaleBar,
    QgsMapLayerStyle, QgsMarkerSymbol, QgsRectangle, QgsSingleSymbolRenderer,
    QgsVectorLayer, QgsWkbTypes,
)
from qgis.PyQt.QtGui import QColor, QFont, QTextDocument
from qgis.PyQt.QtCore import QRectF

MAP_ID = 'DGMDY_LOCATION_MAP'
FRAME_ID = 'DGMDY_A2_FRAME'
W, H = 146., 83.
CRS = 'EPSG:2100'
REFERENCE_SCALES = {1: 500000., 2: 350000.}
TABLES = (
    ('municipalities', 'CODE', 'NAME_GR'),
    ('municipal_units', 'CODE', 'NAME_GR'),
    ('communities', 'KAL2022', 'LAU_LABEL3'),
)


def _regional_extent(municipalities, parcels, required, municipal_codes):
    """Frame the case's municipality and immediately adjacent land parts.

    Work from spatially matching current data, not from saved case coordinates.
    Limit expansion to one adjacency step so mainland cases do not expand
    transitively across Greece. Exclude distant components of multipolygons.
    """
    bounds=QgsRectangle(required)
    selected=[]
    for f in municipalities.getFeatures(QgsFeatureRequest().setFilterRect(required)):
        geom=f.geometry()
        if (str(f['CODE']) not in municipal_codes or str(f['qa_status'])!='OK'
                or geom.isEmpty() or not geom.isGeosValid()):
            continue
        parts=geom.asGeometryCollection() if geom.isMultipart() else [geom]
        for part in parts:
            if any(part.intersects(p) and part.intersection(p).area()>0 for p in parcels):
                selected.append(part)
                bounds.combineExtentWith(part.boundingBox())
    if not selected:
        # Keep valid municipal-unit context if no municipality component resolves.
        return bounds
    search=QgsRectangle(bounds);search.grow(50.)
    for f in municipalities.getFeatures(QgsFeatureRequest().setFilterRect(search)):
        geom=f.geometry()
        if str(f['qa_status'])!='OK' or geom.isEmpty() or not geom.isGeosValid():
            continue
        for part in (geom.asGeometryCollection() if geom.isMultipart() else [geom]):
            if any(0<=part.distance(seed)<=50. for seed in selected):
                bounds.combineExtentWith(part.boundingBox())
    return bounds


def _reference_extent(map_item, required, context, number):
    """Keep the supplied QPT reference scale, enlarging only for coverage."""
    ref=REFERENCE_SCALES[number]
    # Add a 1 m numeric safety margin around the already padded DE envelope.
    required=QgsRectangle(required);required.grow(1.)
    size=map_item.sizeWithUnits()
    w,h=size.width(),size.height()
    if min(w,h)<=0:raise ValueError('Χάρτης εντοπισμού: μη έγκυρο πλαίσιο.')
    # The manually approved nominal scales are physical sheet scales.
    minimum=max(required.width()*1000./w,required.height()*1000./h)
    scale=ref if minimum<=ref*(1-1e-8) else ceil(minimum*(1+1e-8)/50000.)*50000.
    halfw=w*scale/2000.;halfh=h*scale/2000.
    # Preserve the wider geographic center, but clamp it if needed to
    # retain every selected parcel and the complete intersected DE extent.
    c=context.center()
    x=max(required.xMaximum()-halfw,min(c.x(),required.xMinimum()+halfw))
    y=max(required.yMaximum()-halfh,min(c.y(),required.yMinimum()+halfh))
    map_item.zoomToExtent(QgsRectangle(x-halfw,y-halfh,x+halfw,y+halfh))
    if abs(map_item.scale()-scale)>1e-3:
        map_item.setScale(scale)
    return scale


def prepare(project, primary, path, added_ids):
    """Use actual selected parcel geometry and ELSTAT polygons; never alter data."""
    path = Path(path)
    if not path.is_file():
        raise ValueError('Χάρτης εντοπισμού: λείπει η πηγή ΕΛΣΤΑΤ 2021: '+str(path))
    if primary.crs().authid() != CRS:
        raise ValueError('Χάρτης εντοπισμού: απαιτείται ΕΓΣΑ87.')
    parcels = [f.geometry() for f in primary.getFeatures()]
    if not parcels or any(g.isEmpty() or not g.isGeosValid() for g in parcels):
        raise ValueError('Χάρτης εντοπισμού: μη έγκυρα ενεργά ΚΑΕΚ.')
    extent = QgsRectangle(primary.extent())
    layers = []
    for table, code, name in TABLES:
        uri = str(path.resolve())+'|layername='+table
        ly = next((l for l in project.mapLayers().values()
                   if l.customProperty('dgmdy_locator_source','') == uri and l.source() == uri), None)
        if ly is None:
            ly = QgsVectorLayer(uri, 'DGMDY Εντοπισμός — '+table, 'ogr')
        if (not ly.isValid() or ly.crs().authid() != CRS or
                QgsWkbTypes.geometryType(ly.wkbType()) != QgsWkbTypes.PolygonGeometry or
                not {code,name,'qa_status'}.issubset(ly.fields().names())):
            raise ValueError('Χάρτης εντοπισμού: μη έγκυρη πηγή '+table)
        layers.append(ly)
    # Fit the complete municipal units intersected by the selected parcels,
    # including multi-unit cases. Do not select one unit by a centroid.
    units = layers[1]
    matches = set()
    for f in units.getFeatures(QgsFeatureRequest().setFilterRect(primary.extent())):
        g = f.geometry()
        if g.isEmpty() or not any(g.intersects(p) and g.intersection(p).area()>0 for p in parcels):
            continue
        if str(f['qa_status']) != 'OK' or not g.isGeosValid():
            raise ValueError('Χάρτης εντοπισμού: μη ελεγμένη γεωμετρία ΔΕ.')
        matches.add(str(f['CODE']))
        extent.combineExtentWith(g.boundingBox())
    if not matches:
        raise ValueError('Χάρτης εντοπισμού: καμία τομή με Δημοτική Ενότητα ΕΛΣΤΑΤ.')
    extent.scale(1.12)
    context_extent=_regional_extent(layers[0],parcels,extent,{code[:4] for code in matches})
    # Register only dedicated data layers, not visible in the layer tree.
    for ly, (table, _, _) in zip(layers, TABLES):
        if project.mapLayer(ly.id()) is None:
            ly.setCustomProperty('dgmdy_locator_source', str(path.resolve())+'|layername='+table)
            project.addMapLayer(ly,False)
            added_ids.append(ly.id())
    # All symbology is scoped to the inset. In particular, the red point
    # is generated at the actual point-on-surface of each parcel.
    styles = {}
    from .eco_style import _label
    for ly, (_, _, name), color, line, fill, label in zip(
            layers, TABLES, ('#37473d','#657b68','#a0aa9b'),
            ('0.40','0.24','0.12'), ('no','no','solid'), (False,True,False)):
        clone = ly.clone()
        clone.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({
            'color':'#f1f3eb','style':fill,'outline_color':color,
            'outline_width':line,'outline_width_unit':'MM'})))
        clone.setLabelsEnabled(False)
        if label:
            _label(clone,name,'#344738',7,bold=True)
        s=QgsMapLayerStyle();s.readFromLayer(clone);styles[ly.id()]=s.xmlData()
    clone = primary.clone()
    symbol = QgsFillSymbol.createSimple({'color':'#c62828','outline_color':'#c62828','outline_width':'0.3'})
    marker = QgsGeometryGeneratorSymbolLayer.create({'geometryModifier':'point_on_surface($geometry)','SymbolType':'Marker'})
    marker.setSubSymbol(QgsMarkerSymbol.createSimple({
        'name':'circle','color':'#c62828','outline_color':'#ffffff',
        'outline_width':'0.35','size':'3.2'}))
    symbol.appendSymbolLayer(marker)
    clone.setRenderer(QgsSingleSymbolRenderer(symbol));clone.setLabelsEnabled(False)
    s=QgsMapLayerStyle();s.readFromLayer(clone);styles[primary.id()]=s.xmlData()
    return [primary,*layers],styles,extent,sorted(matches),context_extent


def _position(layout, main, frame):
    """Reuse a genuinely empty slot, or extend the sheet on the right."""
    page = layout.pageCollection().page(0)
    origin = page.scenePos()
    r = frame.sceneBoundingRect()
    left, top, right, bottom = r.left()-origin.x()+3, r.top()-origin.y()+3, r.right()-origin.x()-3, r.bottom()-origin.y()-3
    occupied=[]
    for item in layout.items():
        if isinstance(item,QgsLayoutItem) and not isinstance(item,QgsLayoutItemPage) and item is not frame and item.isVisible():
            rect=item.sceneBoundingRect()
            occupied.append((rect.left()-origin.x(),rect.top()-origin.y(),rect.right()-origin.x(),rect.bottom()-origin.y()))
    gap=3.
    xs=sorted({left, *(c+gap for a,b,c,d in occupied), *(a-gap-W for a,b,c,d in occupied)})
    ys=sorted({top, *(d+gap for a,b,c,d in occupied), *(b-gap-H for a,b,c,d in occupied)})
    def clear(x,y):
        return all(x+W+gap<=a or x>=c+gap or y+H+gap<=b or y>=d+gap for a,b,c,d in occupied)
    for x in xs:
        if x<left or x+W>right:continue
        for y in ys:
            if y>=top and y+H<=bottom and clear(x,y):
                return x,y
    old_width=page.pageSize().width()
    x=max(old_width+4.,max(c for a,b,c,d in occupied)+gap)
    new_width=x+W+12.
    if top+H>bottom:raise ValueError('Δεν υπάρχει χώρος για χάρτη εντοπισμού.')
    page.setPageSize(QgsLayoutSize(new_width,page.pageSize().height()))
    old=frame.sizeWithUnits()
    frame.attemptResize(QgsLayoutSize(old.width()+new_width-old_width,old.height()))
    return x,top


def _free(layout, frame, x, y, w, h):
    """Check all actual items against the proposed rectangular panel."""
    page=layout.pageCollection().page(0)
    origin=page.scenePos()
    rect=QRectF(origin.x()+x,origin.y()+y,w,h)
    if not frame.sceneBoundingRect().contains(rect) or not page.sceneBoundingRect().contains(rect):
        return False
    return not any(rect.intersects(o.sceneBoundingRect()) for o in layout.items()
                   if isinstance(o,QgsLayoutItem) and not isinstance(o,QgsLayoutItemPage)
                   and o is not frame and o.isVisible())


def _extend(layout, frame, right):
    page=layout.pageCollection().page(0)
    old=page.pageSize().width()
    if right>old:
        size=frame.sizeWithUnits()
        page.setPageSize(QgsLayoutSize(right,page.pageSize().height()))
        frame.attemptResize(QgsLayoutSize(size.width()+right-old,size.height()))


def arrange_a2(layout, main):
    """Reproduce the geometry of the approved A2 QPT before packing live tables."""
    frame=layout.itemById(FRAME_ID)
    if not isinstance(frame,QgsLayoutItemLabel):
        raise ValueError('Α2: δεν βρέθηκε το εξωτερικό πλαίσιο.')
    before=(QgsRectangle(main.extent()),main.scale(),main.sizeWithUnits())
    main.attemptMove(QgsLayoutPoint(199.835,70.771))
    # Preserve the manual QPT positions of map adornments and signatures.
    for obj in layout.items():
        if isinstance(obj,QgsLayoutItemScaleBar):
            obj.attemptMove(QgsLayoutPoint(215.017,458.644))
        elif isinstance(obj,QgsLayoutItemPicture) and 'north_arrow' in obj.picturePath().lower():
            obj.attemptMove(QgsLayoutPoint(524.967,75.5627))
        if isinstance(obj,QgsLayoutItemLabel):
            txt=obj.text().strip()
            if txt.startswith('ΚΛΙΜΑΚΑ'):
                obj.attemptMove(QgsLayoutPoint(221.924,451.333))
            elif txt.startswith(('ΕΛΕΓΧΘΗΚΕ','Ο ΠΡΟΪΣΤΑΜΕΝΟΣ ΤΜΗΜΑΤΟΣ')):
                obj.attemptMove(QgsLayoutPoint(260.,523.5))
            elif txt.startswith(('ΘΕΩΡΗΘΗΚΕ','Ο ΔΙΕΥΘΥΝΤΗΣ')):
                obj.attemptMove(QgsLayoutPoint(619.685,527.34))
            elif txt.startswith('ΨΗΦΙΑΚΗ ΥΠΟΓΡΑΦΗ ΣΥΝΤΑΚΤΗ'):
                obj.attemptMove(QgsLayoutPoint(443.541,506.3))
    legends=[o for o in layout.items() if isinstance(o,QgsLayoutItemLegend) and o.isVisible()]
    extras=[o for o in [layout.itemById('DGMDY_EXCLUSION_LEGEND'),layout.itemById('DGMDY_ECO_DXF_LEGEND')] if o is not None and o.isVisible()]
    panel=legends+extras
    y=311.95; positions=[]
    for obj in panel:
        size=obj.sizeWithUnits()
        if obj.id()=='DGMDY_ECO_DXF_LEGEND':
            y=max(y,489.5)
        positions.append((obj,16. if obj in extras else 14.6583,y))
        y+=size.height()+2.5
    # More extensive legends may need a separate right-hand column.
    fits=(y<=583. and all(x+o.sizeWithUnits().width()<=189. for o,x,_ in positions))
    declaration=layout.itemById('DGMDY_A2_DECLARATION')
    if declaration is None:raise ValueError('Α2: λείπει το πλαίσιο δήλωσης.')
    decx=736.841
    if fits:
        for obj,x,y in positions:obj.attemptMove(QgsLayoutPoint(x,y))
    else:
        x=main.sceneBoundingRect().right()+10.;y=70.771
        widest=0.
        for obj in panel:
            obj.attemptMove(QgsLayoutPoint(x,y))
            size=obj.sizeWithUnits();y+=size.height()+3.;widest=max(widest,size.width())
        if y>584.:raise ValueError('Α2: υπερβολικό ύψος υπομνήματος.')
        decx=max(decx,x+widest+10.)
    declaration.attemptMove(QgsLayoutPoint(decx,405.5))
    _extend(layout,frame,decx+declaration.sizeWithUnits().width()+12.)
    # Position changes can introduce sub-nanometre floating point roundoff.
    e,scale,size=before;actual=main.extent()
    if (max(abs(a-b) for a,b in zip((e.xMinimum(),e.yMinimum(),e.xMaximum(),e.yMaximum()),
            (actual.xMinimum(),actual.yMinimum(),actual.xMaximum(),actual.yMaximum())))>1e-6
            or abs(main.scale()-scale)>1e-6 or main.sizeWithUnits()!=size):
        raise ValueError('Α2: μεταβλήθηκε η κλίμακα ή έκταση του κύριου χάρτη.')


def _preferred_slot(layout,main,frame,number):
    """Reserve the user's left columns; keep room for long case metadata."""
    main_left=main.sceneBoundingRect().left()-layout.pageCollection().page(0).scenePos().x()
    if number==2:
        # Exact map rectangle from YPODEIGMA_2_FINAL.qpt.
        x,w,y,map_y,mh=8.44714,179.196,120.435,135.926,159.324
        w=min(w,main_left-x-2.)
        if _free(layout,frame,x,y,w,map_y-y+mh+13.):
            return x,y,w,map_y,mh
        return None
    decl=layout.itemById('DGMDY_A1_DECLARATION')
    author=layout.itemById('DGMDY_A1_AUTHOR')
    if decl is None or author is None:return None
    old=decl.sizeWithUnits()
    # Measure multiline case text at actual 9pt and available physical width;
    # preserve space for long KAEK lists instead of hiding any case data.
    f=QFont(decl.font());f.setPixelSize(max(1,round(f.pointSizeF()*96/72)))
    doc=QTextDocument();doc.setDefaultFont(f);doc.setDocumentMargin(0.)
    doc.setPlainText(decl.text());doc.setTextWidth((old.width()-2*decl.marginX())*96/25.4)
    h=max(51.4,doc.size().height()*25.4/96+2*decl.marginY()+3.)
    if h>old.height():return None
    decl.attemptResize(QgsLayoutSize(old.width(),h))
    x,w=10.15,157.7
    w=min(w,main_left-x-2.)
    y=max(149.55,decl.positionWithUnits().y()+h+1.)
    map_y=max(153.848,y+4.5); mh=min(143.302,author.positionWithUnits().y()-5.-map_y-13.)
    if mh>=70. and _free(layout,frame,x,y,w,map_y-y+mh+13.):
        return x,y,w,map_y,mh
    decl.attemptResize(old)
    return None


def add_inset(layout, main, prepared, number):
    if layout.itemById(MAP_ID) is not None:
        raise ValueError('Υπάρχει ήδη χάρτης εντοπισμού.')
    frame=layout.itemById('DGMDY_A1_FRAME' if number==1 else FRAME_ID)
    if not isinstance(frame,QgsLayoutItemLabel) or layout.pageCollection().pageCount()!=1:
        raise ValueError('Χάρτης εντοπισμού: μη αναγνωρισμένο εξωτερικό πλαίσιο.')
    layers,styles,extent,codes,context_extent=prepared
    slot=_preferred_slot(layout,main,frame,number)
    if slot is None:
        x,y=_position(layout,main,frame);w,map_y,mh=W,y+7,63.
    else:
        x,y,w,map_y,mh=slot
    page=layout.pageCollection().page(0)
    def label(id_,txt,dy,h,pt,bold=False,*,lx=None,lw=None):
        item=QgsLayoutItemLabel(layout);layout.addLayoutItem(item);item.setId(id_)
        item.setText(txt);font=QFont('Arial',pt);font.setBold(bold);item.setFont(font)
        item.setMargin(0);item.attemptMove(QgsLayoutPoint(x if lx is None else lx,y+dy));item.attemptResize(QgsLayoutSize(w if lw is None else lw,h))
        item.setBackgroundEnabled(True);item.setBackgroundColor(QColor('white'));item.setZValue(310)
        return item
    title=label(MAP_ID+'_TITLE','ΧΑΡΤΗΣ ΕΝΤΟΠΙΣΜΟΥ',0,min(7.,map_y-y),10,True,
                lx=16. if slot is not None and number==2 else None,
                lw=100. if slot is not None and number==2 else None)
    inset=QgsLayoutItemMap(layout);layout.addLayoutItem(inset);inset.setId(MAP_ID)
    inset.attemptMove(QgsLayoutPoint(x,map_y));inset.attemptResize(QgsLayoutSize(w,mh))
    inset.setCrs(QgsCoordinateReferenceSystem(CRS));inset.setLayers(layers)
    inset.setFollowVisibilityPreset(False);inset.setKeepLayerSet(True);inset.setKeepLayerStyles(True)
    inset.setLayerStyleOverrides(styles)
    inset.setBackgroundEnabled(True);inset.setBackgroundColor(QColor('#e5eff3'))
    inset.setFrameEnabled(True)
    target_scale=_reference_extent(inset,extent,context_extent,number)
    inset.setZValue(310);inset.refresh()
    caption=label(MAP_ID+'_SOURCE',
        'Κόκκινη σήμανση: ενεργά ΚΑΕΚ  |  Βορράς επάνω\n'
        'ΕΛΣΤΑΤ 2021 — διοικητικά/απογραφικά όρια',map_y-y+mh+1.,12,8)
    for item in (title,inset,caption):
        if not frame.sceneBoundingRect().contains(item.sceneBoundingRect()) or not page.sceneBoundingRect().contains(item.sceneBoundingRect()):
            raise ValueError('Χάρτης εντοπισμού: εκτός πλαισίου.')
    if not inset.extent().contains(extent):
        raise ValueError('Χάρτης εντοπισμού: ανεπαρκής έκταση.')
    if abs(inset.scale()-target_scale)>1e-2:
        raise ValueError('Χάρτης εντοπισμού: ασυμφωνία κλίμακας.')
    layout.setCustomProperty('dgmdy_locator_units',','.join(codes))
    layout.setCustomProperty('dgmdy_locator_scale',target_scale)
    return inset
