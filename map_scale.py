"""Pure scale policy, with QGIS integration imported only at runtime."""
import math

def rounded_scale(required):
    required=float(required)
    if not math.isfinite(required) or required<=0:raise ValueError('Μη έγκυρη κλίμακα')
    return max(500,500*math.ceil(required/500-1e-10))

def grid_interval(scale):
    target=scale*0.05
    p=10**math.floor(math.log10(target))
    return min((p,2*p,5*p,10*p),key=lambda x:abs(x-target))

def fit_map(layout,main,primary,layers,number,requested=0):
    from qgis.core import QgsRectangle,QgsLayoutItemLabel,QgsLayoutItemScaleBar,QgsLineSymbol
    from qgis.PyQt.QtGui import QColor
    extent=QgsRectangle(primary.extent())
    for layer in layers:
        if layer.name().upper().startswith(('FOREST_FINAL_SRC','FOREST_DD_IN_KAEK','DGM_PROP_FINAL_SRC')):
            if layer.crs()!=primary.crs():raise ValueError('Ασυμφωνία CRS πλαισίου')
            extent.combineExtentWith(layer.extent())
    if main.crs()!=primary.crs():main.setCrs(primary.crs())
    extent.scale(1.25 if number==1 else 1.12)
    main.zoomToExtent(extent)
    minimum=rounded_scale(main.scale());chosen=int(requested or minimum)
    if chosen<minimum or chosen%500:raise ValueError(f'Υπόδειγμα {number}: η κλίμακα 1:{chosen} δεν χωρά με ασφάλεια. Ελάχιστη 1:{minimum}.')
    main.setScale(chosen);main.refresh()
    if not main.extent().contains(extent):raise ValueError(f'Υπόδειγμα {number}: το πλαίσιο δεν καλύπτει την έκταση με περιθώριο.')
    for grid in main.grids().asList():
        grid.setLineSymbol(QgsLineSymbol.createSimple({'line_color':'#cccccc','line_width':'0.10','line_width_unit':'MM'}))
        # Existing coordinate grid is in map units (EPSG:2100).
        grid.setIntervalX(grid_interval(chosen));grid.setIntervalY(grid_interval(chosen))
    for item in layout.items():
        if isinstance(item,QgsLayoutItemLabel) and (item.id()=='DGMDY_A1_SCALE' or item.text().startswith('ΚΛΙΜΑΚΑ —')):
            item.setText('ΚΛΙΜΑΚΑ 1:'+str(chosen))
        elif isinstance(item,QgsLayoutItemScaleBar):
            item.setLinkedMap(main);item.refresh()
    main.refresh()
    return chosen


def normalize_template_extent(root):
    """Keep the original map item dimensions when QGIS reads its initial extent."""
    maps=[e for e in root.findall('LayoutItem') if e.get('type')=='65639']
    if len(maps)!=1:raise ValueError('Αναμένεται ένας κύριος χάρτης στο QPT')
    item=maps[0]; w,h=map(float,item.get('size').split(',')[:2]); ext=item.find('Extent')
    if ext is None or not (w>0 and h>0):raise ValueError('Μη έγκυρο πλαίσιο χάρτη QPT')
    x0,x1,y0,y1=(float(ext.get(k)) for k in ('xmin','xmax','ymin','ymax'))
    if not (x1>x0 and y1>y0):raise ValueError('Μη έγκυρη έκταση QPT')
    mid=(y0+y1)/2; half=(x1-x0)*h/w/2
    ext.set('ymin',str(mid-half));ext.set('ymax',str(mid+half))
    return w,h


def restore_template_map_size(main, width, height, x=None, y=None):
    from qgis.core import QgsLayoutSize, QgsLayoutPoint
    size=main.sizeWithUnits()
    if abs(size.width()-width)>0.01 or abs(size.height()-height)>0.01:
        main.attemptResize(QgsLayoutSize(width,height))
    size=main.sizeWithUnits()
    if abs(size.width()-width)>0.05 or abs(size.height()-height)>0.05:
        raise ValueError('Το πλαίσιο χάρτη δεν συμφωνεί με τις διαστάσεις του QPT.')
    if x is not None and y is not None:
        pos=main.positionWithUnits()
        if abs(pos.x()-x)>0.01 or abs(pos.y()-y)>0.01:
            main.attemptMove(QgsLayoutPoint(x,y))
        pos=main.positionWithUnits()
        if abs(pos.x()-x)>0.05 or abs(pos.y()-y)>0.05:
            raise ValueError('Η θέση του πλαισίου χάρτη δεν συμφωνεί με το QPT.')
