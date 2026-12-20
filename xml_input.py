"""Validate external QGIS XML before handing the same bytes to a reader."""
from xml.parsers import expat
from xml.etree import ElementTree as _ET  # nosec B405 - guarded parsing only, see functions below
from xml.dom import minidom as _DOM  # nosec B408 - guarded parsing only

ParseError = _ET.ParseError
SubElement = _ET.SubElement
tostring = _ET.tostring


MAX_XML_BYTES = 128 * 1024 * 1024


def _secure_parser():
    """Permit QGIS's inert DTD marker but reject DTD declarations and entities."""

    def reject(*_args):
        raise ValueError('Μη αποδεκτή δήλωση DTD ή εξωτερική οντότητα XML.')

    def check_doctype(name, system, public, has_internal_subset):
        if has_internal_subset or (name, system, public) not in (
            ('qgis', 'SYSTEM', 'http://mrcc.com/qgis.dtd'),
        ):
            reject()

    parser = expat.ParserCreate()
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.StartDoctypeDeclHandler = check_doctype
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    return parser


def validate_xml(data):
    if not 0 < len(data) <= MAX_XML_BYTES:
        raise ValueError('Μη αποδεκτό μέγεθος XML.')
    parser = _secure_parser()
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise ValueError('Μη αναγνώσιμο XML.') from exc


def validate_xml_stream(stream, max_bytes):
    """Validate a bounded, internally generated archive stream without loading it all."""
    parser = _secure_parser()
    size = 0
    try:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                raise ValueError('Μη αποδεκτό μέγεθος XML αρχειοθέτησης.')
            parser.Parse(chunk, False)
        if not size:
            raise ValueError('Μη αποδεκτό μέγεθος XML.')
        parser.Parse(b'', True)
    except expat.ExpatError as exc:
        raise ValueError('Μη αναγνωρίσιμο XML.') from exc


def read_xml(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_XML_BYTES + 1)
    validate_xml(data)
    return data


def parse_element(data):
    """Parse only bounded XML accepted by the independent Expat gate."""
    validate_xml(data)
    return _ET.fromstring(data)  # nosec B314 - same validated immutable input


def read_element(path):
    """Read and validate the same byte sequence, never reopen the file."""
    with path.open('rb') as stream:
        data = stream.read(MAX_XML_BYTES + 1)
    return parse_element(data)


def parse_dom(data):
    """Preserve ODT namespace/prefix/span semantics after validation."""
    validate_xml(data)
    return _DOM.parseString(data)  # nosec B318 - same validated immutable input


def iter_elements(stream, max_bytes, events=('start', 'end')):
    """Validate a bounded read-only stream before incrementally parsing it."""
    stream.seek(0)
    validate_xml_stream(stream, max_bytes)
    stream.seek(0)
    return _ET.iterparse(stream, events=events)  # nosec B314 - same bounded validated stream
