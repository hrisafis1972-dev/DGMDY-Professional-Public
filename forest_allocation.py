"""Read-only allocation of original parcels against the complete forest map."""
from math import fsum, ulp

from qgis.core import QgsFeatureRequest, QgsGeometry, QgsVariantUtils, QgsWkbTypes


def _polygons(geometry):
    if geometry.isNull() or geometry.isEmpty():
        return []
    if geometry.type() == QgsWkbTypes.PolygonGeometry:
        return geometry.asGeometryCollection() if geometry.isMultipart() else [geometry]
    if geometry.wkbType() == QgsWkbTypes.GeometryCollection:
        return [polygon for part in geometry.asGeometryCollection() for polygon in _polygons(part)]
    return []


def _result(geometry, context):
    if geometry.lastError():
        raise ValueError(context + ': ' + geometry.lastError())
    return geometry


def gap_area_diagnostic(geometry):
    """Compare the same polygon in map and local coordinates without snapping."""
    bounds=geometry.boundingBox()
    localized=QgsGeometry(geometry)
    if localized.translate(-bounds.xMinimum(),-bounds.yMinimum()) != 0:
        raise ValueError('Αποτυχία μεταφοράς αντιγράφου γεωμετρίας για έλεγχο ΕΞ.')
    area,local_area=geometry.area(),localized.area()
    if area==0 and local_area==0:
        status='ZERO_BOTH'
    elif area>0 and local_area>0:
        status='POSITIVE_AREA'
    else:
        status='AREA_SIGN_UNSTABLE'
    return {'status':status,'local_area':local_area}


def allocate(originals, forest):
    """Return exclusive areas, overlaps and candidate gaps for each original KAEK."""
    if not originals or not forest.isValid() or forest.crs().authid() != 'EPSG:2100':
        raise ValueError('Απαιτούνται ΚΑΕΚ και έγκυρος δασικός χάρτης σε ΕΓΣΑ87.')
    field = forest.fields().indexFromName('KATHGORDX')
    if field < 0:
        raise ValueError('Λείπει το πεδίο μορφής KATHGORDX.')
    results = {}
    for kaek, parcel in sorted(originals.items()):
        if not _polygons(parcel) or not parcel.isGeosValid() or parcel.area() <= 0:
            raise ValueError('Μη έγκυρη γεωμετρία ΚΑΕΚ ' + kaek)
        request = QgsFeatureRequest().setFilterRect(parcel.boundingBox())
        request.setSubsetOfAttributes([field])
        by_form = {}
        for feature in forest.getFeatures(request):
            geometry = feature.geometry()
            if not geometry.intersects(parcel):
                continue
            if not geometry.isGeosValid():
                raise ValueError(f'Μη έγκυρη γεωμετρία δασικού χάρτη {feature.id()} για {kaek}')
            pieces = _polygons(_result(parcel.intersection(geometry), kaek))
            if not pieces:
                continue
            value = feature[field]
            form = '' if QgsVariantUtils.isNull(value) else str(value).strip()
            if not form:
                raise ValueError(f'Λείπει η μορφή του δασικού πολυγώνου {feature.id()} για {kaek}')
            by_form.setdefault(form, []).extend(pieces)
        forms = {form: _result(QgsGeometry.unaryUnion(pieces), kaek)
                 for form, pieces in sorted(by_form.items())}
        covered = _result(QgsGeometry.unaryUnion(list(forms.values())), kaek) if forms else None
        gaps = _polygons(_result(parcel.difference(covered), kaek)) if forms else _polygons(parcel)
        gaps.sort(key=lambda geom: (geom.boundingBox().xMinimum(), geom.boundingBox().yMinimum(),
                                    -geom.area(), bytes(geom.asWkb())))
        exclusive = {}
        for form, geometry in forms.items():
            others = [other for key, other in forms.items() if key != form]
            if others:
                union = _result(QgsGeometry.unaryUnion(others), kaek)
                geometry = _result(geometry.difference(union), kaek)
            exclusive[form] = geometry.area()
        area = parcel.area()
        # Compare accumulated area at double precision. Keep every polygonal gap.
        tolerance = 128 * ulp(area) * (1 + len(forms) + len(gaps))
        overlap = (covered.area() - fsum(exclusive.values())) if forms else 0.0
        gap_area = fsum(gap.area() for gap in gaps)
        results[kaek] = dict(initial=area, forms=exclusive, overlap=max(0.0, overlap),
                             gaps={f'ΕΞ{i}': gap for i, gap in enumerate(gaps, 1)},
                             difference=area - fsum([*exclusive.values(), max(0.0, overlap), gap_area]),
                             tolerance=tolerance)
    return results


def gap_vertices(gaps, registry):
    """Use the RC20 position key while retaining each exact coordinate."""
    from .unified_vertices import point_key
    positions = {}
    for x, y, name in registry:
        key = point_key(x, y)
        if key in positions and positions[key] != name:
            raise ValueError('Αντικρουόμενες ονομασίες κορυφής στο μητρώο RC20.')
        positions[key] = name
    coordinates = []
    for (kaek, identifier), geometry in sorted(gaps.items()):
        for ring_index, ring in enumerate(geometry.asPolygon(), 1):
            for index, point in enumerate(ring[:-1], 1):
                coordinates.append((kaek, identifier, ring_index, index, point.x(), point.y()))
    used = set(positions.values())
    serial = 0
    new_keys = {point_key(x, y) for _, _, _, _, x, y in coordinates} - positions.keys()
    for key in sorted(new_keys):
        while True:
            serial += 1
            name = 'ΕΞΚ' + str(serial)
            if name not in used:
                break
        positions[key] = name
        used.add(name)
    return [(kaek, identifier, ring, index, positions[point_key(x, y)], x, y)
            for kaek, identifier, ring, index, x, y in coordinates]

def review_gaps(text, candidates, confirmable):
    """Record compiler decisions against the exact per-parcel candidates."""
    allowed={'ΚΥΡΩΣΗ','ΑΝΑΡΤΗΣΗ','ΔΙΟΙΚΗΤΙΚΗ ΠΡΑΞΗ','ΠΡΟΒΛΗΜΑ ΠΗΓΗΣ'}
    decisions={}
    for line in filter(None,map(str.strip,text.splitlines())):
        identifier, separator, reason=line.partition('=')
        key=tuple(identifier.strip().split('/'))
        reason=reason.strip().upper() if separator else 'ΚΥΡΩΣΗ'
        if key not in candidates or key in decisions or reason not in allowed:
            raise ValueError('Μη έγκυρη ή διπλή καταχώριση ελέγχου: '+line)
        if reason=='ΚΥΡΩΣΗ' and key not in confirmable:
            raise ValueError('Το τμήμα δεν επαληθεύεται ως ΕΞ στο εναπομένον: '+identifier)
        decisions[key]=reason
    return decisions


def write_gap_layer(path, gaps, project, vertices=()):
    from qgis.core import QgsFeature, QgsGeometry, QgsPointXY, QgsVectorFileWriter, QgsVectorLayer
    layer = QgsVectorLayer('Polygon?crs=EPSG:2100&field=KAEK:string&field=TMHMA:string',
                           'EXAIRETEA_TMHMATA', 'memory')
    features = []
    for (kaek, identifier), geometry in sorted(gaps.items()):
        feature = QgsFeature(layer.fields())
        feature.setAttributes([kaek, identifier])
        feature.setGeometry(geometry)
        features.append(feature)
    if not layer.dataProvider().addFeatures(features)[0]:
        raise ValueError('Αποτυχία δημιουργίας βοηθητικού επιπέδου ΕΞ.')
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = 'GPKG'
    options.layerName = 'EXAIRETEA_TMHMATA'
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, str(path), project.transformContext(), options)
    if result[0] != QgsVectorFileWriter.NoError:
        raise ValueError('Αποτυχία εγγραφής βοηθητικού GeoPackage: '+result[1])
    if not vertices:
        return
    points = QgsVectorLayer('Point?crs=EPSG:2100&field=TXT:string', 'KORYFES_EXAIRETEON', 'memory')
    features = []
    seen = set()
    for _, _, _, _, label, x, y in vertices:
        if (label, x, y) in seen:
            continue
        seen.add((label, x, y))
        if not label.startswith('ΕΞΚ'):
            continue
        feature = QgsFeature(points.fields())
        feature.setAttributes([label])
        feature.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        features.append(feature)
    if not points.dataProvider().addFeatures(features)[0]:
        raise ValueError('Αποτυχία δημιουργίας σημάνσεων ΕΞΚ.')
    options.layerName = 'KORYFES_EXAIRETEON'
    options.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    result = QgsVectorFileWriter.writeAsVectorFormatV3(points, str(path), project.transformContext(), options)
    if result[0] != QgsVectorFileWriter.NoError:
        raise ValueError('Αποτυχία εγγραφής σημάνσεων ΕΞΚ: '+result[1])
