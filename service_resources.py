"""Local, offline copies of approved Forest Service resources."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree

from qgis.PyQt.QtCore import QByteArray
from qgis.PyQt.QtSvg import QSvgRenderer
from .xml_input import validate_xml

EMBLEM_NAME = 'Coat_of_Arms_of_Greece_(Ministries).svg'
ODT_NAME = 'DIAVIVASTIKO.odt'
PLUGIN = Path(__file__).parent
PATHS = {
    'emblem': (Path('08_icons_logo') / EMBLEM_NAME, PLUGIN/'a2_rc20_preview'/'assets'/EMBLEM_NAME),
    'odt': (Path('04_layouts') / ODT_NAME, PLUGIN/'templates'/ODT_NAME),
}
LABELS = {'emblem': 'εγκεκριμένο εθνόσημο SVG', 'odt': 'υπηρεσιακό πρότυπο ODT'}
MAX_RESOURCE_BYTES = 16_000_000


def validate_resource(kind, path):
    if not 0 < path.stat().st_size <= MAX_RESOURCE_BYTES:
        raise ValueError('Μη αποδεκτό μέγεθος αρχείου.')
    if kind == 'emblem':
        with path.open('rb') as stream:
            data = stream.read(MAX_RESOURCE_BYTES + 1)
        if len(data) > MAX_RESOURCE_BYTES:
            raise ValueError('Μη αποδεκτό μέγεθος αρχείου.')
        validate_xml(data)
        root = ElementTree.fromstring(data)
        if root.tag != '{http://www.w3.org/2000/svg}svg' or any(
            (key.rsplit('}',1)[-1] == 'href' and not value.startswith('#'))
            for node in root.iter() for key,value in node.attrib.items()
        ) or not QSvgRenderer(QByteArray(data)).isValid():
            raise ValueError('Απαιτείται αυτοτελές και αναγνώσιμο SVG.')
        return
    from .deliverable_odt import approved_template
    approved_template(path.read_bytes())


def resolve_resource(root, kind):
    relative, legacy = PATHS[kind]
    target = Path(root) / relative
    if target.is_file():
        validate_resource(kind,target)
        return target
    if legacy.is_file():
        return install_resource(root,kind,legacy)
    raise FileNotFoundError(f'Λείπει το {LABELS[kind]}. Χρησιμοποιήστε «Αρχική παραμετροποίηση» στο Βήμα 01.')


def install_resource(root, kind, source):
    validate_resource(kind,Path(source))
    target = Path(root) / PATHS[kind][0]
    target.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=target.parent,delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(Path(source).read_bytes())
        validate_resource(kind,temporary)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target
