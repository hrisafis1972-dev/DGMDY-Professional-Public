from pathlib import Path

from qgis.PyQt.QtXml import QDomDocument
from qgis.core import QgsLayoutItemLabel, QgsLayoutItemMap, QgsPrintLayout, QgsReadWriteContext
from .xml_input import read_xml


def reconnect_qpt(path, project):
    """Import a portable copy against the exact layer IDs in an open snapshot."""
    document = QDomDocument()
    parsed = document.setContent(read_xml(Path(path)).decode("utf-8-sig"))
    if not (parsed[0] if isinstance(parsed, tuple) else parsed):
        raise ValueError("Το αρχείο QPT δεν είναι αναγνώσιμο.")
    root = document.documentElement()
    if root.tagName() != "Layout":
        raise ValueError("Το επιλεγμένο αρχείο δεν περιέχει χαρτοσύνθεση QGIS.")

    pictures = {}
    for existing in project.layoutManager().layouts():
        for item in existing.items():
            if hasattr(item, "picturePath") and item.picturePath().startswith("base64:"):
                pictures[item.uuid()] = item.picturePath()
    html_uuids = []
    maps = {}
    nodes = root.elementsByTagName("LayoutItem")
    for index in range(nodes.count()):
        node = nodes.at(index).toElement()
        uuid = node.attribute("uuid")
        if node.attribute("htmlState") == "1":
            html_uuids.append(uuid)
            node.setAttribute("htmlState", "0")
        if uuid in pictures:
            node.setAttribute("file", pictures[uuid])
        elif node.attribute("file").startswith("./"):
            node.setAttribute("file", str((Path(path).parent / node.attribute("file")).resolve()))
        if node.attribute("type") != "65639":
            continue
        layers = node.firstChildElement("LayerSet")
        ordered_ids = []
        layer_node = layers.firstChildElement("Layer")
        while not layer_node.isNull():
            layer = project.mapLayer(layer_node.text().strip())
            if layer is None or not layer.isValid():
                raise ValueError("Λείπει έγκυρο επίπεδο: " + layer_node.attribute("name")
                                 + ". Ανοίξτε πρώτα το αντίστοιχο αρχειοθετημένο QGZ.")
            ordered_ids.append(layer.id())
            layer_node.removeAttribute("source")
            layer_node = layer_node.nextSiblingElement("Layer")
        if ordered_ids:
            maps[uuid] = ordered_ids
    if not maps:
        raise ValueError("Το QPT δεν περιέχει αποθηκευμένη αντιστοίχιση επιπέδων.")
    layout = QgsPrintLayout(project)
    if not layout.readXml(root, document, QgsReadWriteContext()):
        raise ValueError("Απέτυχε η εισαγωγή της χαρτοσύνθεσης.")
    for uuid in html_uuids:
        item = layout.itemByUuid(uuid)
        if not isinstance(item, QgsLayoutItemLabel):
            raise ValueError("Δεν ανακτήθηκε ετικέτα HTML του QPT.")
        item.setMode(QgsLayoutItemLabel.ModeHtml)
    for uuid, ordered_ids in maps.items():
        item = layout.itemByUuid(uuid)
        if not isinstance(item, QgsLayoutItemMap):
            raise ValueError("Δεν ανακτήθηκε ο αρχικός χάρτης του QPT.")
        item.setLayers([project.mapLayer(layer_id) for layer_id in ordered_ids])
    from .eco_style import restore_map_legends
    restore_map_legends(layout)
    return layout
