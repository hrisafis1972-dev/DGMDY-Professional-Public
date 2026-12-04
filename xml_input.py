"""Validate external QGIS XML before handing the same bytes to a reader."""
from xml.parsers import expat


MAX_XML_BYTES = 128 * 1024 * 1024


def validate_xml(data):
    """Permit QGIS's inert DTD marker but reject DTD declarations and entities."""
    if not 0 < len(data) <= MAX_XML_BYTES:
        raise ValueError('Μη αποδεκτό μέγεθος XML.')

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
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise ValueError('Μη αναγνώσιμο XML.') from exc


def read_xml(path):
    with path.open('rb') as stream:
        data = stream.read(MAX_XML_BYTES + 1)
    validate_xml(data)
    return data
