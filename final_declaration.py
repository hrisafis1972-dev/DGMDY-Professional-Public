"""Render the approved service declaration as a separate document."""
from datetime import datetime
from html import escape
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .case_archive import digest
from .release_support import atomic_json


BODY = """ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ / ΕΞΟΥΣΙΟΔΟΤΗΜΕΝΟΥ ΧΡΗΣΤΗ ΔΑΣΙΚΗΣ ΥΠΗΡΕΣΙΑΣ

Δηλώνεται ότι το παρόν Διάγραμμα Γεωμετρικών Μεταβολών Δασικών Υπηρεσιών (ΔΓΜΔΥ) συντάχθηκε σύμφωνα με την υπ’ αριθ. ΥΠΕΝ/ΔΔΕΥ/113980/3763/06-11-2023 κοινή υπουργική απόφαση, ΦΕΚ Β΄ 6493/15-11-2023, καθώς και τις ισχύουσες τεχνικές προδιαγραφές και οδηγίες ηλεκτρονικής υποβολής ΔΓΜΔΥ του Φορέα «Ελληνικό Κτηματολόγιο».

Το παρόν ΔΓΜΔΥ αφορά την αποτύπωση της αιτούμενης γεωμετρικής μεταβολής επί των γεωτεμαχίων με ΚΑΕΚ {kaek} και έχει συνταχθεί στο Ελληνικό Γεωδαιτικό Σύστημα Αναφοράς ΕΓΣΑ ’87. Οι συντεταγμένες των κορυφών των ορίων και των επιμέρους γεωμετρικών στοιχείων του διαγράμματος είναι εξαρτημένες από το ανωτέρω κρατικό σύστημα συντεταγμένων.

Το υποβαλλόμενο διανυσματικό αρχείο DXF και το ψηφιακά υπογεγραμμένο αρχείο PDF-εικόνα είναι ταυτόσημα ως προς το περιεχόμενο του διαγράμματος.

Το ΔΓΜΔΥ υποβλήθηκε ηλεκτρονικά στη βάση δεδομένων του Φορέα «Ελληνικό Κτηματολόγιο» και έλαβε Κωδικό Αποδεικτικού Ηλεκτρονικής Υποβολής (ΚΑΗΥ): {receipt}, σύμφωνα με το εκδοθέν Αποδεικτικό Ηλεκτρονικής Υποβολής (ΑΗΥ).

Η γεωμετρική μεταβολή που απεικονίζεται στο παρόν ΔΓΜΔΥ ελέγχθηκε μέσω της διαδικασίας ηλεκτρονικής υποβολής, του ελέγχου του διανυσματικού αρχείου και της αντίστοιχης Αναφοράς Εφαρμογής του συστήματος ηλεκτρονικών ελέγχων του Φορέα «Ελληνικό Κτηματολόγιο» και είναι τεχνικά εφαρμόσιμη και δεκτική εισαγωγής στην τηρούμενη κτηματολογική βάση.

Η παρούσα δήλωση αφορά την τεχνική και γεωμετρική δυνατότητα εφαρμογής της απεικονιζόμενης μεταβολής στη χωρική κτηματολογική βάση και δεν υποκαθιστά τον έλεγχο ή την κρίση ως προς την κυριότητα, τη βασιμότητα του επικαλούμενου δικαιώματος ή λοιπά ζητήματα ουσιαστικού δικαίου.

Ο/Η Συντάκτης / Εξουσιοδοτημένος Χρήστης
Ονοματεπώνυμο: {author}
Ιδιότητα: {capacity}
{tee_line}Υπηρεσία: {service}
Ημερομηνία: {signature_date}
Ψηφιακή υπογραφή"""


DRAFT_DECLARATION_NOTICE = ('ΠΡΟΣΧΕΔΙΟ — ΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ · Η ΔΗΛΩΣΗ ΔΕΝ ΕΧΕΙ ΕΠΙΒΕΒΑΙΩΘΕΙ')


def draft_declaration_text(kaeks, values, *, include_notice=True):
    """Render a non-affirmative draft; final BODY is reserved for verified workflow."""
    kahy = str(values.get('submit_code') or '').strip()
    known = bool(re.fullmatch(r'[1-9][0-9]*', kahy))
    date = str(values.get('submission_date') or '').strip()
    if known and date:
        try:
            date = datetime.strptime(date.replace('/', '-'), '%d-%m-%Y').strftime('%d-%m-%Y')
        except ValueError:
            date = ''
    else:
        date = ''
    receipt = (kahy + ('/' + date if date else '')) if known else '—'
    # A recorded KAHY, even with a date, is not evidence of submission.
    # Do NOT render the affirmative final BODY in a draft.
    draft = (
        "ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ / ΕΞΟΥΣΙΟΔΟΤΗΜΕΝΟΥ ΧΡΗΣΤΗ ΔΑΣΙΚΗΣ ΥΠΗΡΕΣΙΑΣ\n\n"
        "Το παρόν προσχέδιο αφορά την αιτούμενη γεωμετρική μεταβολή των γεωτεμαχίων "
        "με ΚΑΕΚ " + ', '.join(kaeks) + ". Σύστημα συντεταγμένων: ΕΓΣΑ ’87.\n\n"
        "Καταχωρισμένος ΚΑΗΥ / ημερομηνία (μη επαληθευμένα στοιχεία): " + receipt + ".\n\n"
        "Η ηλεκτρονική υποβολή, η ταύτιση DXF και υπογεγραμμένου PDF και "
        "η τεχνική δυνατότητα εφαρμογής της μεταβολής δεν βεβαιώνονται με το παρόν. "
        "Απαιτούνται τα πραγματικά τεκμήρια της ίδιας έκδοσης πριν από την τελική δήλωση.\n\n"
        "Η τελική δήλωση δεν υποκαθιστά την κρίση για την κυριότητα ή λοιπά ζητήματα ουσιαστικού δικαίου.\n\n"
        "Ο/Η Συντάκτης / Εξουσιοδοτημένος Χρήστης\n"
        "Ονοματεπώνυμο: " + values.get('author','') + "\n"
        "Ιδιότητα: " + values.get('capacity','') + "\n"
        + (('ΑΜ ΤΕΕ '+values['tee_number']+'\n') if values.get('tee_number') else '')
        + "Υπηρεσία: " + values.get('service','') + "\n"
        "Ημερομηνία: —\nΘέση ψηφιακής υπογραφής μετά την επιβεβαίωση"
    )
    # Layout A2 displays the same notice separately in DGMDY_A2_STAGE.
    if not include_notice:
        return draft
    title, rest = draft.split('\n\n', 1)
    return title + '\n' + DRAFT_DECLARATION_NOTICE + '\n\n' + rest


def preparation_declaration(kaeks, values):
    """Fill the approved, unaltered unsigned declaration for the author."""
    kahy = str(values.get('submit_code') or '').strip()
    if not re.fullmatch(r'[1-9][0-9]*', kahy):
        raise ValueError('Καταχωρίστε τον ΚΑΗΥ που έχει αποδοθεί στη μερίδα.')
    if not kaeks or any(not re.fullmatch(r'[0-9]{12}', k) for k in kaeks):
        raise ValueError('Μη έγκυρα ενεργά ΚΑΕΚ.')
    for key in ('author','capacity','service','date'):
        if not str(values.get(key,'')).strip():
            raise ValueError('Λείπουν στοιχεία συντάκτη ή ημερομηνίας.')
    date = datetime.strptime(values['date'], '%d-%m-%Y').strftime('%d/%m/%Y')
    receipt_date = str(values.get('kahy_date') or '').strip()
    receipt = kahy
    if receipt_date:
        receipt += '/' + datetime.strptime(receipt_date.replace('/','-'), '%d-%m-%Y').strftime('%d-%m-%Y')
    # Never rewrite or paraphrase the approved declaration. Its statements
    # are the signer's responsibility; preparing a file is not verification.
    return BODY.format(kaek=', '.join(kaeks), receipt=receipt, author=values['author'],
        capacity=values['capacity'], tee_line=('ΑΜ ΤΕΕ '+values['tee_number']+'\n') if values.get('tee_number') else '',
        service=values['service'], signature_date=date)


def declaration_text(kaeks, kahy, ahy_number, ahy_date, author, capacity, tee, service, signature_date):
    values = {k: v.strip() for k, v in dict(kahy=kahy, ahy_number=ahy_number,
              ahy_date=ahy_date, author=author, capacity=capacity, tee=tee,
              service=service, signature_date=signature_date).items()}
    if any(not values[k] for k in ('author','capacity','service','ahy_date','signature_date')):
        raise ValueError('Συμπληρώστε τα στοιχεία συντάκτη και τις δύο ημερομηνίες.')
    if any(any(ord(c)<32 for c in value) for value in values.values()):
        raise ValueError('Τα πεδία της Δήλωσης πρέπει να έχουν μία γραμμή.')
    if not kaeks or any(not re.fullmatch(r'[0-9]{12}', x) for x in kaeks):
        raise ValueError('Μη έγκυρα ενεργά ΚΑΕΚ.')
    if not re.fullmatch(r'[1-9][0-9]*', values['kahy']):
        raise ValueError('Απαιτείται πραγματικός ΚΑΗΥ.')
    ahy_day = datetime.strptime(values['ahy_date'].replace('/','-'), '%d-%m-%Y')
    signed_day = datetime.strptime(values['signature_date'].replace('/','-'), '%d-%m-%Y')
    if signed_day < ahy_day:
        raise ValueError('Η ημερομηνία υπογραφής της Δήλωσης προηγείται του ΑΗΥ.')
    values['ahy_date'] = ahy_day.strftime('%d-%m-%Y')
    values['signature_date'] = signed_day.strftime('%d/%m/%Y')
    values['kaek'] = ' και '.join((', '.join(kaeks[:-1]),kaeks[-1])) if len(kaeks)>1 else kaeks[0]
    values['receipt'] = values['kahy']+'/'+values['ahy_date']
    if values['ahy_number']:
        values['receipt'] += ' (ΑΗΥ '+values['ahy_number']+')'
    values['tee_line'] = 'ΑΜ ΤΕΕ '+values['tee']+'\n' if values['tee'] else ''
    return BODY.format_map(values)


def evidence_hashes(dxf, signed, ahy, application_report):
    files = {'dxf': dxf.resolve(), 'signed_pdf': signed.resolve(), 'ahy': ahy.resolve(),
             'application_report': application_report.resolve()}
    if len(set(files.values())) != len(files) or signed.stem.casefold()!=dxf.stem.casefold():
        raise ValueError('Απαιτούνται διακριτά τεκμήρια και PDF του ίδιου κωδικού με το ενεργό DXF.')
    from .letter_evidence import inspect_pdf
    for key in ('signed_pdf','ahy','application_report'):
        inspect_pdf(files[key])
    return {key: {'path':str(path),'sha256':digest(path)} for key,path in files.items()}


def submitted_layout(source, name, text, kaeks, kahy):
    """Make an archival copy of A2 without saving over the submitted PDF."""
    from qgis.PyQt.QtXml import QDomDocument
    from qgis.core import QgsLayoutItemLabel, QgsPrintLayout, QgsReadWriteContext
    from .release_support import case_identifiers

    context = QgsReadWriteContext()
    context.setPathResolver(source.project().pathResolver())
    document = QDomDocument()
    root = source.writeXml(document, context)
    document.appendChild(root)
    html_uuids = set()
    nodes = root.elementsByTagName("LayoutItem")
    for index in range(nodes.count()):
        node = nodes.at(index).toElement()
        if node.attribute("htmlState") == "1":
            html_uuids.add(node.attribute("uuid"))
            # Preserve live HTML labels through QGIS's legacy template migration.
            node.setAttribute("htmlState", "0")
    layout = QgsPrintLayout(source.project())
    if not layout.readXml(root, document, context):
        raise ValueError("Αποτυχία αντιγραφής του Υποδείγματος 2.")
    for uuid in html_uuids:
        item = layout.itemByUuid(uuid)
        if not isinstance(item, QgsLayoutItemLabel):
            raise ValueError("Αποτυχία αντιγραφής ετικέτας HTML του Υποδείγματος 2.")
        item.setMode(QgsLayoutItemLabel.ModeHtml)
    statement = layout.itemById('DGMDY_A2_DECLARATION')
    if statement is None:
        candidates = [i for i in layout.items() if isinstance(i, QgsLayoutItemLabel)
                      and i.text().startswith('ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ')]
        statement = candidates[0] if len(candidates)==1 else None
    stage = layout.itemById('DGMDY_A2_STAGE')
    if stage is None:
        candidates = [i for i in layout.items() if isinstance(i, QgsLayoutItemLabel)
                      and i.text().startswith('ΠΡΟΣΧΕΔΙΟ — ΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ · ΑΠΑΙΤΕΙΤΑΙ')]
        stage = candidates[0] if len(candidates)==1 else None
    identifiers = layout.itemById('DGMDY_A2_IDENTIFIERS_TITLE')
    if statement is None or stage is None or identifiers is None:
        raise ValueError('Δεν αναγνωρίστηκαν τα πλαίσια του Υποδείγματος 2.')
    statement.setId('DGMDY_A2_DECLARATION')
    statement.setText(text)
    stage.setText('ΑΝΤΙΓΡΑΦΟ ΜΕΤΑ ΤΗΝ ΥΠΟΒΟΛΗ — ΓΙΑ ΑΡΧΕΙΟΘΕΤΗΣΗ')
    identifiers.setText(case_identifiers(kaeks,kahy,columns=10))
    for item in layout.items():
        if isinstance(item,QgsLayoutItemLabel) and item.text().endswith('Δεν έχει πιστοποιηθεί η ηλεκτρονική υποβολή.'):
            item.setText(item.text().rsplit('\n',1)[0].removeprefix('ΠΡΟΣΧΕΔΙΟ — '))
    layout.setName(name)
    layout.setCustomProperty('dgmdy_declaration_stage','after_submission')
    return layout


def export_declaration(output, text, evidence):
    from qgis.PyQt.QtGui import QFont, QTextDocument
    from qgis.PyQt.QtPrintSupport import QPrinter

    doc = QTextDocument()
    doc.setDefaultFont(QFont('Arial', 10))
    blocks = text.split('\n\n')
    doc.setHtml('<h3>'+escape(blocks[0])+'</h3>'+
                ''.join('<p>'+escape(block).replace('\n','<br/>')+'</p>' for block in blocks[1:]))
    with TemporaryDirectory(dir=output.parent) as stage:
        pdf = Path(stage)/'declaration.pdf'
        printer = QPrinter()
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPageSize(QPrinter.A4)
        printer.setPageMargins(18,18,18,18,QPrinter.Millimeter)
        printer.setOutputFileName(str(pdf))
        doc.setPageSize(printer.pageRect(QPrinter.Point).size())
        doc.print_(printer)
        data = pdf.read_bytes()
        if not data.startswith(b'%PDF-'):
            raise ValueError('Αποτυχία παραγωγής PDF Δήλωσης.')
        with output.open('xb') as stream:
            stream.write(data)
        atomic_json(output.with_suffix('.json'),
                    {'evidence_confirmed_by_operator': True, 'declaration_sha256': digest(output),
                     'evidence': evidence})
