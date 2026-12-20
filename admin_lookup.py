"""Read-only spatial lookup of ELSTAT 2021 census boundaries; never edits RC20."""
from pathlib import Path
import hashlib
from qgis.core import QgsVectorLayer, QgsFeatureRequest, QgsGeometry, QgsWkbTypes
from .case_archive import digest

LAYERS=(('municipalities','CODE','NAME_GR',4),('municipal_units','CODE','NAME_GR',6),
        ('communities','KAL2022','LAU_LABEL3',8))
FIELDS=('municipality','de','tk')

def source(root):
    return Path(root)/'02_data'/'DGMDY_ADMIN_ELSTAT_2021.gpkg'

def signature(parcels, path):
    return {'source_sha256':digest(path) if path.is_file() else None,
            'parcels':{k:hashlib.sha256(bytes(g.asWkb())).hexdigest() for k,g in sorted(parcels.items())}}

def analyze(parcels,path):
    path=Path(path)
    if not parcels:raise ValueError('Επιλέξτε ΚΑΕΚ πριν από τη χωρική αναγνώριση.')
    sig=signature(parcels,path)
    if not path.is_file():return {'source':'ΕΛΣΤΑΤ 2021 — απογραφικά όρια','signature':sig,'rows':[],'options':[],'warnings':['Απουσία GeoPackage ΕΛΣΤΑΤ — χειροκίνητη τεκμηρίωση.']}
    rows=[]; warnings=[]; options={}
    per_parcel={k:{} for k in parcels}
    for table,field,name,n in LAYERS:
        layer=QgsVectorLayer(str(path)+'|layername='+table,table,'ogr')
        if (not layer.isValid() or layer.crs().authid()!='EPSG:2100'
                or QgsWkbTypes.geometryType(layer.wkbType())!=QgsWkbTypes.PolygonGeometry
                or not {field,name,'qa_status'}.issubset(layer.fields().names())):
            raise ValueError('Μη έγκυρο επίπεδο διοικητικής υπαγωγής: '+table)
        for kaek,geom in sorted(parcels.items()):
            clipped={}; per_parcel[kaek][n]=clipped
            for feat in layer.getFeatures(QgsFeatureRequest().setFilterRect(geom.boundingBox())):
                code=str(feat[field]); title=str(feat[name]); g=feat.geometry()
                if len(code)!=n or not code.isascii() or not code.isdecimal():
                    warnings.append(f'{kaek}: μη έγκυρος κωδικός {table}/{code}');continue
                if g.isEmpty() or not g.isGeosValid() or str(feat['qa_status'])!='OK':
                    warnings.append(f'{kaek}: προβληματική υποψήφια εγγραφή {code} {title}');continue
                part=geom.intersection(g)
                if part.lastError():
                    warnings.append(f'{kaek}: αποτυχία τομής {code}');continue
                area=part.area()
                if area<=0:continue
                if code in clipped:
                    warnings.append(f'{kaek}: διπλή εγγραφή {code}');continue
                clipped[code]=(title,part)
                rows.append({'kaek':kaek,'level':table,'code':code,'name':title,'area':area,'percent':100*area/geom.area()})
            if clipped:
                union=QgsGeometry.unaryUnion([p for _,p in clipped.values()])
                if union.lastError() or union.isEmpty():
                    warnings.append(f'{kaek}: αποτυχία ένωσης {table}');continue
                gap=geom.difference(union).area()
                overlap=sum(p.area() for _,p in clipped.values())-union.area()
                # Diagnostic rounding only; no positive intersection is discarded.
                if gap>0 or overlap>0:
                    warnings.append(f'{kaek}: {table} ακάλυπτο {gap:.9f} m², επικάλυψη {max(0,overlap):.9f} m²')
            else:warnings.append(f'{kaek}: καμία θετική τομή {table}')
    for kaek,levels in per_parcel.items():
        for code,(title,g) in levels[8].items():
            if code[:6] not in levels[6] or code[:4] not in levels[4]:
                warnings.append(f'{kaek}: ασυμφωνία ιεραρχίας {code}');continue
            de,dg=levels[6][code[:6]]; mun,mg=levels[4][code[:4]]
            common=g.intersection(dg).intersection(mg)
            if common.lastError() or common.area()<=0:
                warnings.append(f'{kaek}: μη κοινή χωρική ιεραρχία {code}');continue
            if g.difference(common).area()>0:
                warnings.append(f'{kaek}: μερική ασυμφωνία ιεραρχίας {code}')
            options[code]={'codes':[code[:4],code[:6],code],
                           'values':dict(zip(FIELDS,(mun,de,title)))}
        for n in (4,6):
            for code in levels[n]:
                if not any(c.startswith(code) for c in levels[8]):
                    warnings.append(f'{kaek}: {code} χωρίς αντίστοιχη ΔΚ')
    if signature(parcels,path)!=sig:raise ValueError('Η πηγή ΕΛΣΤΑΤ άλλαξε κατά τον έλεγχο.')
    return {'source':'ΕΛΣΤΑΤ 2021 — απογραφικά όρια','signature':sig,'rows':rows,'options':[options[k] for k in sorted(options)],'warnings':warnings}

def validate_record(record, values, parcels, path):
    if not isinstance(record,dict) or record.get('signature')!=signature(parcels,path):
        raise ValueError('Απαιτείται νέα επιβεβαίωση διοικητικής υπαγωγής (ΚΑΕΚ ή πηγή άλλαξαν).')
    if not record.get('selection') or record.get('confirmed')!={k:values.get(k,'') for k in FIELDS}:
        raise ValueError('Τα διοικητικά στοιχεία άλλαξαν. Απαιτείται νέα επιβεβαίωση.')
