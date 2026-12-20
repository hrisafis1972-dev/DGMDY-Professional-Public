"""Independent, read-only cadastral map context, never a computational source."""
from .kaek_import import validated_kaek_layer, kaek_text_field, POLYGON_TYPES
from qgis.core import QgsFeatureRequest, QgsRectangle, QgsWkbTypes
import re
from .eco_registry import DEFAULTS
from .eco_style import overrides

NAME='KAEK_CONTEXT'

def context_layers(project, active):
    layers=list(project.mapLayers().values())
    explicit=[l for l in layers if l.name()==NAME]
    work=[l for l in layers if l.name().upper().startswith('WORK_KAEK')]
    choices=explicit or work
    if len(choices)>1:
        raise ValueError('Πολλαπλές πηγές ΚΑΕΚ υποβάθρου. Απαιτείται μία μοναδική πηγή.')
    context=choices[0] if choices else None
    if context is not None:
        if not context.isValid() or context.crs().authid()!='EPSG:2100' or QgsWkbTypes.flatType(context.wkbType()) not in POLYGON_TYPES:
            raise ValueError('Μη έγκυρη πηγή ΚΑΕΚ υποβάθρου σε EPSG:2100.')
        kaek_text_field(context)
        if context.subsetString():
            raise ValueError('Η πηγή ΚΑΕΚ υποβάθρου έχει φίλτρο. Απαιτείται αφιλτράριστη πηγή.')
    result=[l for l in active if l not in work and l not in explicit]
    if context is not None:
        pos=next((i for i,l in enumerate(result) if 'DASIKOS_XARTIS' in l.name().upper()),len(result))
        result.insert(pos,context)
    return result,context

def add_context(project,path):
    context=validated_kaek_layer(path)
    existing=[l for l in project.mapLayers().values() if l.name()==NAME]
    if existing:
        if len(existing)==1 and existing[0].source()==context.source():return existing[0]
        raise ValueError('Υπάρχει ήδη διαφορετική πηγή ΚΑΕΚ υποβάθρου. Δεν αντικαθίσταται ώστε να διατηρηθούν οι παλιοί χάρτες.')
    context.setName(NAME)
    project.addMapLayer(context,False)
    return context

def style_overrides(context,kaeks,primary=None):
    result=overrides([context],{**DEFAULTS,'selected_kaeks':kaeks}) if context is not None else {}
    if primary is not None:
        from qgis.core import QgsMapLayerStyle
        from .eco_style import _label
        clone=primary.clone()
        field=clone.fields().at(kaek_text_field(clone)).name()
        _label(clone,field,DEFAULTS['blue_text'],10,bold=True,priority=7)
        style=QgsMapLayerStyle();style.readFromLayer(clone);result[primary.id()]=style.xmlData()
    return result

def coverage_note(context,extent,kaeks,*,exact=False):
    if context is None:return 'ΠΡΟΣΟΧΗ: δεν βρέθηκε πηγή ΚΑΕΚ υποβάθρου.'
    field=context.fields().at(kaek_text_field(context)).name()
    ext=QgsRectangle(extent)
    if not exact:ext.scale(2)
    selected=set(kaeks);neighbors=0;bad=0
    request=QgsFeatureRequest().setFilterRect(ext).setSubsetOfAttributes([field],context.fields())
    if exact:request.setFlags(request.flags() | QgsFeatureRequest.ExactIntersect)
    for f in context.getFeatures(request):
        k=f[field]
        if not isinstance(k,str) or not re.fullmatch(r'[0-9]{12}',k):bad+=1
        elif k not in selected:neighbors+=1
    msg='ΚΑΕΚ υποβάθρου: '+context.name()+' · '+str(context.featureCount())+' εγγραφές. Γειτονικά στο '+('τελικό' if exact else 'ενδεικτικό')+' πλαίσιο: '+str(neighbors)+'.'
    if not neighbors:msg+=' ΠΡΟΣΟΧΗ: δεν βρέθηκαν γειτονικά ΚΑΕΚ. Επιλέξτε πλήρη πηγή υποβάθρου.'
    if bad:msg+=' ΠΡΟΣΟΧΗ: '+str(bad)+' εγγραφές στο πλαίσιο δεν έχουν έγκυρο 12ψήφιο ΚΑΕΚ.'
    return msg+' Η πληρότητα στο τελικό πλαίσιο απαιτεί οπτικό έλεγχο.'
