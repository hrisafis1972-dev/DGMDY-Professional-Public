"""Read-only validation of an input GeoPackage before use by the wizard."""
from contextlib import closing
from pathlib import Path
import re
import sqlite3

from qgis.core import QgsProviderRegistry, QgsVectorLayer, QgsWkbTypes
from qgis.PyQt.QtCore import QVariant

POLYGON_TYPES = (QgsWkbTypes.Polygon,QgsWkbTypes.MultiPolygon)


def kaek_text_field(layer):
    field = next((layer.fields().indexFromName(name) for name in ('KAEK','kaek','ΚΑΕΚ')
                  if name in layer.fields().names()),-1)
    if field < 0 or layer.fields().at(field).type() != QVariant.String:
        raise ValueError('Απαιτείται πεδίο κειμένου KAEK, kaek ή ΚΑΕΚ.')
    return field


def selected_parcels(layer, features):
    if not features:
        return {}
    if not layer.isValid() or layer.crs().authid()!='EPSG:2100':
        raise ValueError('Απαιτείται έγκυρο επίπεδο ΚΑΕΚ σε EPSG:2100.')
    field=kaek_text_field(layer)
    parcels={}
    for feature in features:
        value=feature[field]
        if not isinstance(value,str) or re.fullmatch(r'[0-9]{12}',value) is None:
            raise ValueError(f'Επιλεγμένη εγγραφή {feature.id()}: απαιτείται ΚΑΕΚ με ακριβώς 12 ψηφία.')
        geometry=feature.geometry()
        if (geometry.isEmpty() or QgsWkbTypes.flatType(geometry.wkbType()) not in POLYGON_TYPES
                or not geometry.isGeosValid() or geometry.area()<=0):
            raise ValueError(f'Επιλεγμένη εγγραφή {feature.id()}: μη έγκυρη πολυγωνική γεωμετρία.')
        # One actual exterior ring only; single-part MultiPolygon storage is supported.
        parts=geometry.asMultiPolygon() if geometry.isMultipart() else [geometry.asPolygon()]
        if len(parts)!=1:
            raise ValueError(f'ΚΑΕΚ {value}: πολυμερές γεωτεμάχιο δεν υποστηρίζεται ακόμη στο DXF. Δεν τροποποιήθηκε η πηγή.')
        if len(parts[0])!=1:
            raise ValueError(f'ΚΑΕΚ {value}: εσωτερικές οπές δεν υποστηρίζονται ακόμη στο DXF. Δεν τροποποιήθηκε η πηγή.')
        if value in parcels:
            raise ValueError('Διπλότυπο ΚΑΕΚ στην επιλογή: '+value)
        parcels[value]=geometry
    return parcels


def validated_kaek_layer(path):
    path = Path(path)
    if path.suffix.lower() != '.gpkg' or not path.is_file():
        raise ValueError('Επιλέξτε υπαρκτό αρχείο GeoPackage (.gpkg).')
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            if db.execute('PRAGMA application_id').fetchone()[0] not in (0x47504B47,0x47503130,0x47503131):
                raise ValueError('Το αρχείο δεν έχει αναγνωριστικό μορφής GeoPackage.')
            layers = db.execute("SELECT table_name FROM gpkg_contents WHERE data_type='features'").fetchall()
    except sqlite3.Error as exc:
        raise ValueError('Το αρχείο δεν είναι αναγνώσιμο GeoPackage ΚΑΕΚ.') from exc
    if len(layers) != 1:
        raise ValueError('Απαιτείται ακριβώς ένα διανυσματικό επίπεδο γεωμετρίας στο GeoPackage ΚΑΕΚ.')
    uri = QgsProviderRegistry.instance().encodeUri('ogr', {'path':str(path),'layerName':layers[0][0]})
    layer = QgsVectorLayer(uri,'WORK_KAEK','ogr')
    if not layer.isValid() or layer.crs().authid() != 'EPSG:2100':
        raise ValueError('Απαιτείται έγκυρο επίπεδο ΚΑΕΚ σε EPSG:2100.')
    if QgsWkbTypes.flatType(layer.wkbType()) not in POLYGON_TYPES:
        raise ValueError('Απαιτείται γεωμετρία Polygon ή MultiPolygon.')
    kaek_text_field(layer)
    if layer.featureCount() == 0:
        raise ValueError('Το επίπεδο ΚΑΕΚ είναι κενό.')
    return layer
