# -*- coding: utf-8 -*-
"""ΔΓΜΔΥ / ΠΥΚΝΗ ΔΙΑΤΑΞΗ ΠΙΝΑΚΩΝ — ΔΟΚΙΜΗ, ΟΧΙ ΥΠΟΒΟΛΗ.

Αυτόνομο εργαλείο που φορτώνει το αυθεντικό αντίγραφο Α2 χωρίς αλλαγή
στις παλιές διατάξεις/δεδομένα και προσθέτει *μόνο* νέες ετικέτες-πίνακες.
Εκτελείται από την κονσόλα QGIS με runpy.run_path(..., run_name='__main__').
Δεν απαιτεί παγκόσμια μεταβλητή iface.
"""
import csv
import importlib.util
import json
import math
import re
import uuid
from collections import OrderedDict
from pathlib import Path
from html import escape as _html_escape

from qgis.core import (QgsProject, QgsPrintLayout, QgsLayoutItemLabel,
                       QgsLayoutPoint, QgsLayoutSize, QgsReadWriteContext,
                       QgsUnitTypes, QgsLayoutItemMap, QgsRectangle)
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import (QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QMessageBox, QComboBox)
from qgis.PyQt.QtXml import QDomDocument
from qgis.utils import iface


def escape(value):
    return _html_escape(value, quote=False)

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE / 'data'
QPT = HERE / 'A2_BASE_SAFE.qpt'
EMBLEM = HERE / 'assets' / 'Coat_of_Arms_of_Greece_(Ministries).svg'
FILES = (
    ('ΑΡΧΙΚΟ ΚΑΕΚ', 'KORYFES_ARXIKOU_KAEK.csv', 180),
    ('ΔΙΕΚΔΙΚΟΥΜΕΝΟ ΤΜΗΜΑ', 'KORYFES_DIEKDIKOUMENON_TMHMATON.csv', 225),
    ('ΠΡΟΤΕΙΝΟΜΕΝΟ ΝΕΟ ΚΑΕΚ', 'KORYFES_NEON_KAEK.csv', 215),
)
PARTS_CSV = DATA_DIR / 'DGMDY_PARTS_TABLE.csv'
BALANCE_CSV = DATA_DIR / 'DGMDY_AREA_BALANCE.csv'
EXPECTED_KAEK = set()  # Reference-only data are not distributed.

# Μονάδα: χιλιοστά πραγματικού φύλλου. Κενό 10 mm σε κάθε κατεύθυνση.
GAP_MM = 10.0
TABLE_WIDTH_MM = 128.0
START_X_MM = 1105.0  # Προστατευμένη περιοχή: όλο το αρχικό Α2 έως x=1100
TOP_Y_MM = 18.0
BOTTOM_Y_MM = 575.0
PAGE_HEIGHT_MM = 594.0
RIGHT_MARGIN_MM = 15.0
# ΠΡΟΣΕΚΤΙΚΗ εκτίμηση για σταθερή CSS μορφοποίηση· η πραγματική απόδοση
# πρέπει να ελεγχθεί στο QGIS (τυχόν μεγάλη γραμματοσειρά απαιτεί αύξηση).
HEADER_MM = 23.0
ROW_MM = 4.8
FOOTER_MM = 9.0


def source_rows(name, expected):
    path = DATA_DIR / name
    if not path.is_file():
        raise FileNotFoundError('Δεν υπάρχει το απαραίτητο CSV: ' + str(path))
    with path.open(encoding='utf-8-sig', newline='') as fh:
        reader = csv.DictReader(fh, delimiter=';')
        fields = set(reader.fieldnames or [])
        needed = {'PINAKAS', 'GEOM_ID', 'GEOM_LABEL', 'RING_ID', 'ORD',
                  'TXT', 'X', 'Y', 'EMVADON_TM'}
        if not needed.issubset(fields):
            raise ValueError('{}: λείπουν στήλες {}'.format(name, sorted(needed-fields)))
        rows = list(reader)
    if len(rows) != expected:
        raise ValueError('{}: αναμένονται {} εγγραφές, βρέθηκαν {}'.format(name, expected, len(rows)))
    for i, r in enumerate(rows, 1):
        try:
            for key in ('X','Y','EMVADON_TM'):
                if not math.isfinite(float(r[key])):
                    raise ValueError('nonfinite')
            int(r['ORD']); int(r['RING_ID'] or '1')
            if not r['TXT'].strip() or not r['PINAKAS'].strip():
                raise ValueError('missing title/vertex')
        except Exception as ex:
            raise ValueError('Λανθασμένη εγγραφή {} του {}'.format(i, name)) from ex
    return rows


def groups_from(rows):
    groups = OrderedDict()
    for r in rows:
        key = (r['GEOM_ID'].strip(), r['GEOM_LABEL'].strip(), r['PINAKAS'].strip())
        groups.setdefault(key, []).append(r)
    for k, g in groups.items():
        g.sort(key=lambda r: (int(r['RING_ID'] or '1'), int(r['ORD'])))
        areas = {round(float(r['EMVADON_TM']), 2) for r in g}
        if len(areas) != 1:
            raise ValueError('Ασυμφωνία εμβαδού στην ομάδα {}'.format(k))
        if any(a <= 0 for a in areas):
            raise ValueError('Μη θετικό εμβαδόν στην ομάδα {}'.format(k))
        # Δεν εξαλείφουμε όμοιες κορυφές: πιθανόν σηματοδοτούν δακτυλίους.
    return groups


def safe_split(rows):
    available = BOTTOM_Y_MM - TOP_Y_MM
    maximum = int((available - HEADER_MM - FOOTER_MM) // ROW_MM)
    if maximum < 1:
        raise ValueError('Το διαθέσιμο ύψος δεν επαρκεί για πίνακα')
    return [rows[i:i+maximum] for i in range(0, len(rows), maximum)]


def el_num(number, decimals=2):
    text = f'{number:,.{decimals}f}'
    if text.startswith('-') and not any(c in '123456789' for c in text):
        text = text[1:]
    return text.replace(',', 'TEMP').replace('.', ',').replace('TEMP', '.')


def html_table(category, key, rows, part, parts, context=None):
    geom_id, geom_label, title = key
    continuation = ' — ΣΥΝΕΧΕΙΑ {}/{}'.format(part + 1, parts) if parts > 1 else ''
    area = el_num(float(rows[0]['EMVADON_TM']))
    # Ο τίτλος του διεκδικούμενου τμήματος συνδέεται με τον ΕΛΕΓΜΕΝΟ πίνακα τμημάτων.
    if category == 'ΔΙΕΚΔΙΚΟΥΜΕΝΟ ΤΜΗΜΑ' and context:
        seg = geom_id.strip().upper()
        if seg not in context['part_headers']:
            raise ValueError('Δεν βρέθηκε αντιστοίχιση τμήματος: ' + seg)
        title = 'ΤΜΗΜΑ {} — {}'.format(seg, context['part_headers'][seg])
    title_html = escape(title + continuation)
    vertex_rows = []
    for r in rows:
        vertex_rows.append('<tr><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
            escape(r['TXT']), el_num(float(r['X']), 3), el_num(float(r['Y']), 3)))
    return '''<html><head><meta charset="UTF-8"/><style>
    body {{font-family:Arial,sans-serif;color:#111;margin:0;padding:0;}}
    .cat {{font-size:7pt;line-height:1.1;margin:0 0 2px 0;}}
    .heading {{font-size:7.6pt;line-height:1.15;font-weight:bold;margin:0 0 3px 0;}}
    table {{border-collapse:collapse; width:100%; table-layout:fixed; font-size:7.2pt;}}
    th,td {{border:0.5px solid #555;padding:1px 3px;line-height:1.08;}}
    th {{font-weight:bold;background-color:#eee;}}
    td:nth-child(2),td:nth-child(3) {{text-align:right;}}
    .area {{font-size:7.5pt; font-weight:bold; margin-top:3px;}}
    </style></head><body>
    <div class="cat">{}</div><div class="heading">{}</div>
    <table><thead><tr><th>Κορυφή</th><th>X</th><th>Y</th></tr></thead><tbody>{}</tbody></table>
    <div class="area">Εμβαδόν γεωμετρίας: {} τ.μ.</div>
    </body></html>'''.format(escape(category), title_html, ''.join(vertex_rows), area)


def ask_case_values():
    """Η φόρμα ΔΕΝ προεπιλέγει ποτέ παλιό ΚΑΗΥ/αγωγή/κωδική ονομασία."""
    dialog = QDialog(iface.mainWindow())
    dialog.setWindowTitle('ΔΓΜΔΥ Α2 — Μεταβλητές υπόθεσης (προσχέδιο)')
    form = QFormLayout(dialog)
    labels = [
        ('lawsuit', 'Αγωγή / αριθμός'), ('code', 'Κωδική ονομασία'),
        ('place', 'Θέση'), ('tk', 'Τοπική Κοινότητα'),
        ('de', 'Δημοτική Ενότητα'), ('date', 'Ημερομηνία (ΗΗ-ΜΜ-ΕΕΕΕ)'),
        ('name', 'Συντάκτης'), ('role', 'Ιδιότητα'), ('service', 'Υπηρεσία'),
        ('kahy', 'ΚΑΗΥ (μόνο μετά την υποβολή)')]
    inputs={}
    for key,label in labels:
        widget=QLineEdit(dialog)
        if key=='service':widget.setText('')
        if key=='kahy':widget.setPlaceholderText('Κενό για προσχέδιο')
        form.addRow(label,widget)
        inputs[key]=widget
    stage=QComboBox(dialog)
    stage.addItems(['Προσχέδιο — ΔΕΝ έχει υποβληθεί','Υποβλημένο — Υπάρχει πραγματικό ΑΗΥ'])
    form.addRow('Στάδιο',stage)
    buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel, parent=dialog)
    form.addRow(buttons)
    buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
    if dialog.exec_()!=QDialog.Accepted: return None
    values={k: w.text().strip() for k,w in inputs.items()}
    values['submitted']=(stage.currentIndex()==1)
    mandatory=('lawsuit','code','place','tk','de','date','name','role','service')
    missing=[k for k in mandatory if not values[k]]
    if missing:raise ValueError('Δεν συμπληρώθηκαν υποχρεωτικές μεταβλητές: '+', '.join(missing))
    if values['submitted'] and not values['kahy']:
        raise ValueError('Το στάδιο «Υποβλημένο» απαιτεί πραγματικό ΚΑΗΥ.')
    if not values['submitted'] and values['kahy']:
        raise ValueError('ΚΑΗΥ καταχωρίζεται μόνο μετά την πραγματική υποβολή.')
    if not re.fullmatch(r'\d{2}-\d{2}-\d{4}',values['date']):
        raise ValueError('Η ημερομηνία πρέπει να είναι ΗΗ-ΜΜ-ΕΕΕΕ.')
    return values


def change_a2_qpt_safely(case, *, emblem=EMBLEM):
    """Αλλάζει μόνον αναγνωρισμένα items και επιλεγμένες μεταβλητές.
    Αν το αρχικό πρότυπο αλλάξει και δεν ταιριάζει, ΣΤΑΜΑΤΑ αντί να διαγράψει.
    """
    if __package__:
        from ..xml_input import read_element, tostring
    else:
        # Documented standalone QGIS console invocation: fixed bundled helper.
        spec = importlib.util.spec_from_file_location('dgmdy_xml_input', HERE.parent / 'xml_input.py')
        if spec is None or spec.loader is None:
            raise ImportError('DGMDY XML validator unavailable')
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        read_element, tostring = helper.read_element, helper.tostring
    root=read_element(QPT)
    # Στο template υπάρχει διακριτή δέσμη 3 κύκλων/3 πολυγραμμών.
    items=list(root.findall('LayoutItem'))
    shapes=[e for e in items if e.get('type')=='65643']
    arrows=[e for e in items if e.get('type')=='65645']
    if len(shapes)!=3 or len(arrows)!=3:
        raise ValueError('Μη αναμενόμενα βοηθητικά σύμβολα: κύκλοι {}, γραμμές {}. Ακύρωση.'.format(len(shapes),len(arrows)))
    for e in shapes+arrows:root.remove(e)
    # Υπάρχουν ακριβώς 9 βοηθητικές επιγραφές στον χάρτη (5 A + 3 νέο KAEK + 1 A1).
    labels=[e for e in root.findall('LayoutItem') if e.get('type')=='65641']
    label_remove=[e for e in labels if re.fullmatch(r'Α[1-7]',e.get('labelText','').strip())
                  or re.fullmatch(r'νεο\s*KAEK\s*\d+', e.get('labelText','').strip(),re.I)]
    if len(label_remove)!=9:
        raise ValueError('Μη αναμενόμενες επιγραφές: {} αντί 9. Ακύρωση για ασφάλεια.'.format(len(label_remove)))
    for e in label_remove:root.remove(e)
    # Οι παλιοί πίνακες έχουν στατικές ετικέτες ΚΑΕΚ που αναφέρονται σε άλλη υπόθεση.
    # Κρύβουμε ΜΟΝΟ τις 8 γνωστές επιγραφές δεξιά (όχι την κεφαλίδα, τη δήλωση, τη λεζάντα).
    old_table_labels=[e for e in root.findall('LayoutItem') if e.get('type')=='65641'
         and float(e.get('position','0,0').split(',')[0])>540
         and re.search(r'(?:ΑΠΟ\s+ΚΑΕΚ|^ΚΑΕΚ)',e.get('labelText',''))]
    if len(old_table_labels)!=9:
        raise ValueError('Μη αναμενόμενες παλιές επιγραφές πινάκων: {} αντί 9'.format(len(old_table_labels)))
    for e in old_table_labels:root.remove(e)
    # Η κεφαλίδα και η δήλωση αντικαθίστανται στοχευμένα. Το υπόλοιπο κείμενο παραμένει αυτούσιο.
    def one_label(prefix):
        candidates=[e for e in root.findall('LayoutItem') if e.get('type')=='65641'
                    and e.get('labelText','').startswith(prefix)]
        if len(candidates)!=1:raise ValueError('Δεν αναγνωρίστηκε με ασφάλεια το κείμενο: '+prefix)
        return candidates[0]
    head=one_label('ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ')
    head.set('labelText',head.get('labelText')+'\nΑΓΩΓΗ '+case['lawsuit']+'\nΚΩΔΙΚΗ ΟΝΟΜΑΣΙΑ '+case['code'])
    title=one_label('ΔΙΑΓΡΑΜΜΑ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ')
    title.set('labelText',title.get('labelText')+' κωδική ονομασία "'+case['code']+'"')
    cert=one_label('ΠΡΟΣΑΡΤΑΤΑΙ ΣΤΟ ΜΕ ΑΡ.ΠΡΩΤ')
    cert.set('labelText','ΠΡΟΣΑΡΤΑΤΑΙ ΣΤΟ ΜΕ ΑΡ.ΠΡΩΤ — ΠΡΟΣΧΕΔΙΟ')
    statement=one_label('ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ')
    dt=statement.get('labelText')
    if not case.get('kaeks'):raise ValueError('Απαιτούνται ΚΑΕΚ ενεργής υπόθεσης.')
    dt=dt.replace('[[KAEK]]',', '.join(case['kaeks']))
    if case['submitted']:
        dt=dt.replace('[[KAHY]]',case['kahy'])
    else:
        dt=dt.replace('Το υποβαλλόμενο διανυσματικό αρχείο DXF και το ψηφιακά υπογεγραμμένο αρχείο PDF-εικόνα είναι ταυτόσημα ως προς το περιεχόμενο του διαγράμματος.', 'ΠΡΟΣΧΕΔΙΟ — Δεν έχει βεβαιωθεί ακόμη η ταυτότητα υποβαλλόμενου DXF και ψηφιακά υπογεγραμμένου PDF.')
        begin=dt.index('Το ΔΓΜΔΥ υποβλήθηκε ηλεκτρονικά')
        end=dt.index('Η παρούσα δήλωση αφορά την τεχνική',begin)
        dt=dt[:begin]+'ΠΡΟΣΧΕΔΙΟ — Δεν έχει γίνει ηλεκτρονική υποβολή, δεν υπάρχει ΚΑΗΥ και δεν έχει ολοκληρωθεί ο ηλεκτρονικός έλεγχος του Κτηματολογίου.\n\n'+dt[end:]
    signature='Ο Συντάξας / Εξουσιοδοτημένος Χρήστης'
    if dt.count(signature)!=1:raise ValueError('Δεν αναγνωρίστηκε η υπογραφή της δήλωσης.')
    dt=dt.split(signature,1)[0]+'Ο Συντάξας/ Εξουσιοδοτημένος χρήστης'
    if '[[' in dt:raise ValueError('Ανεπίλυτο πεδίο δήλωσης.')
    statement.set('labelText',dt)
    # Το εξωτερικό SVG πρέπει να υπάρχει εντός πακέτου, όχι στην παλιά σχετική διαδρομή.
    emblems=[e for e in root.findall('LayoutItem') if e.get('type')=='65640'
            and 'Coat_of_Arms' in e.get('file','')]
    if len(emblems)!=1 or not emblem.is_file():raise ValueError('Δεν βρέθηκε με ασφάλεια το εθνόσημο')
    emblems[0].set('file',str(emblem.resolve()))
    # Ασφαλής απομάκρυνση μη συνδεδεμένων κενών παλιών πλαισίων (όχι δήλωση/εικόνα).
    return tostring(root,encoding='unicode'), {'removed_symbols':6,'removed_labels':9,'removed_old_table_labels':9}


def validate_part_mapping(parts_list):
    # Η σύνδεση βασίζεται σε επιβεβαιωμένα επιμέρους εμβαδά και connected groups.
    source={r['TMHMA'].strip().upper():r for r in parts_list}
    mapping={'A1':1,'A2':1,'A3':1,'A4':2,'A5':3,'A6':3,'A7':4}
    if set(source)!=set(mapping):raise ValueError('Αναπάντεχη λίστα τμημάτων')
    totals={n:0.0 for n in range(1,5)}
    for part,n in mapping.items(): totals[n]+=float(source[part]['EMVADON_TM'])
    expected={1:129478.75,2:56695.00,3:58693.28,4:25.66}
    for n in expected:
        if abs(totals[n]-expected[n])>0.01:
            raise ValueError('Ασυμφωνία συνένωσης για Νέο ΚΑΕΚ {}'.format(n))
    for part, n in mapping.items():
        # Διασταύρωση με τα δηλωμένα πεδία προορισμού μόνο ως ένδειξη
        # ασυμφωνίας — το αρχικό RC20 τα αριθμεί 1–7, ενώ οι συνδεδεμένες
        # γεωμετρίες είναι τέσσερις. Δεν αλλοιώνουμε το CSV.
        if not source[part]['APO_KAEK'].strip() in EXPECTED_KAEK:
            raise ValueError('Άγνωστο αρχικό ΚΑΕΚ στο τμήμα ' + part)
    return {part:'Από ΚΑΕΚ {} προς Νέο ΚΑΕΚ {} | ΔΚΑ/ΔΚΑΜΚ {}'.format(
              source[part]['APO_KAEK'],mapping[part],source[part]['DKA_DKAMK'])
              for part in mapping}



def extent_from_original_kaek():
    """Εστίαση αποκλειστικά από τις καταγεγραμμένες κορυφές των τριών ΚΑΕΚ.

    Οι συντεταγμένες είναι στο σύστημα αναφοράς των πηγών RC20.
    Το map item διατηρεί το CRS του QPT. Αν δεν ταυτίζεται με τις πηγές,
    ακυρώνουμε, δεν εφαρμόζουμε λάθος γεωγραφική εστίαση.
    """
    rows = source_rows('KORYFES_ARXIKOU_KAEK.csv', 180)
    ids = {r['GEOM_ID'].strip() for r in rows}
    if ids != EXPECTED_KAEK:
        raise ValueError('Ασυμφωνία αρχικών ΚΑΕΚ: ' + str(sorted(ids)))
    xs=[float(r['X']) for r in rows]
    ys=[float(r['Y']) for r in rows]
    xmin,xmax=min(xs),max(xs); ymin,ymax=min(ys),max(ys)
    if not (650000 < xmin < xmax < 850000 and 4000000 < ymin < ymax < 4600000):
        raise ValueError('Οι συντεταγμένες δεν μοιάζουν με ΕΓΣΑ87: ελέγξτε τα CSV')
    dx=xmax-xmin; dy=ymax-ymin
    padding=max(15.0,0.07*max(dx,dy))
    return QgsRectangle(xmin-padding,ymin-padding,xmax+padding,ymax+padding)


def restore_map_focus(layout):
    maps=[i for i in layout.items() if isinstance(i,QgsLayoutItemMap)]
    if len(maps)!=1:
        raise ValueError('Αναμένονταν ακριβώς ένας κύριος χάρτης, βρέθηκαν '+str(len(maps)))
    main=maps[0]
    crs=main.crs()
    # Ο κώδικας/CSV προέρχονται από ΕΓΣΑ87 (EPSG:2100).
    # Αποφυγή σιωπηρής εστίασης σε λάθος CRS.
    if crs.isValid() and crs.authid() != 'EPSG:2100':
        raise ValueError('Το CRS του κύριου χάρτη είναι {}, όχι EPSG:2100. Ελέγξτε το έργο.'.format(crs.authid()))
    rect=extent_from_original_kaek()
    main.zoomToExtent(rect)
    main.refresh()
    return (main.id(),rect.toString(),main.scale())


SUMMARY_WIDTH_MM = 440.0


def summary_html(title, headers, records, widths, actual_width=None, numeric_columns=(), total_row=False):
    # Explicit breaks for long descriptions; sizes in mm at layout level.
    import textwrap
    wrapped = []
    for row in records:
        cells = []
        for value, width in zip(row, widths):
            limit = max(8, int((width - 5) / 1.8))
            lines = [line for paragraph in str(value).split('\n')
                     for line in (textwrap.wrap(paragraph, width=limit, break_long_words=False,
                                               break_on_hyphens=False) or [''])]
            cells.append(lines)
        wrapped.append(cells)
    header_lines = [textwrap.wrap(c, width=max(8,int((w-4)/1.7)),
                                  break_long_words=False,break_on_hyphens=False) or ['']
                    for c,w in zip(headers,widths)]
    h = ''.join('<th width="{}%">{}</th>'.format(100*w/(actual_width or SUMMARY_WIDTH_MM),
                                              '<br/>'.join(escape(line) for line in lines))
                for lines,w in zip(header_lines,widths))
    rr = ''.join(('<tr class="total">' if total_row and index==len(wrapped)-1 else '<tr>')+
                 ''.join(('<td class="num">' if i in numeric_columns else '<td>')+
                               '<br/>'.join(escape(v) for v in cell)+'</td>'
                               for i,cell in enumerate(row))+'</tr>' for index,row in enumerate(wrapped))
    html = """<html><head><meta charset="UTF-8"/><style>
    body {font-family:Arial,sans-serif;margin:0;padding:0;color:#111;}
    .heading {font-size:10pt;font-weight:bold;margin:0 0 6px;}
    table {border-collapse:collapse;width:100%;table-layout:fixed;font-size:8pt;}
    th,td {border:0.5px solid #555;padding:2px 3px;vertical-align:top;line-height:1.2;}
    th {background:#ececec;} .num {text-align:right;} .total td {font-weight:bold;background:#ececec;}
    </style></head><body><div class="heading">"""+escape(title)+"""</div>
    <table><thead><tr>"""+h+"""</tr></thead><tbody>"""+rr+"""</tbody></table></body></html>"""
    # Conservative estimate, dependent on the actual multiline contents.
    height = 26.0 + 4.5*(max(map(len,header_lines),default=1)-1) + sum(3.0 + 4.5*max(map(len,row)) for row in wrapped)
    return html,height


def summaries(parts_list, claim_rows):
    from decimal import Decimal
    with BALANCE_CSV.open(encoding='utf-8-sig',newline='') as fh:
        balance=list(csv.DictReader(fh,delimiter=';'))
    if len(balance)!=8 or len(parts_list)!=7:
        raise ValueError('Μη αναμενόμενο πλήθος γραμμών συγκεντρωτικών πινάκων')
    mapping={'A1':1,'A2':1,'A3':1,'A4':2,'A5':3,'A6':3,'A7':4}
    validate_part_mapping(parts_list)
    claimed=[]
    for r in parts_list:
        t=r['TMHMA'].strip().upper()
        vertices=sorted((v for v in claim_rows if v['GEOM_ID'].strip().upper()==t),
                        key=lambda v:(int(v['RING_ID'] or '1'),int(v['ORD'])))
        if not vertices: raise ValueError('Λείπουν κορυφές '+t)
        rings=OrderedDict()
        for v in vertices: rings.setdefault(v['RING_ID'] or '1',[]).append(v['TXT'])
        desc='Μορφή {} - ΔΚΑ/ΔΚΑΜΚ {}: '.format(r['MORFH'],r['DKA_DKAMK'])
        desc+=' / '.join(('Δακτύλιος '+k+': ' if len(rings)>1 else '')+'('+', '.join(v)+')' for k,v in rings.items())
        claimed.append((t,r['MORFH'],desc,el_num(float(r['EMVADON_TM'])),r['APO_KAEK'],r['DKA_DKAMK'],
                        'ΔΗΜΙΟΥΡΓΙΑ ΝΕΟΥ ΚΑΕΚ '+str(mapping[t])))
    first=summary_html('ΠΙΝΑΚΑΣ ΓΙΑ ΤΗ ΔΙΟΡΘΩΣΗ ΓΕΩΤΕΜΑΧΙΩΝ',
        ['Τμήμα','Μορφή','Περιγραφή','Εμβαδόν (τ.μ.)','Από ΚΑΕΚ','ΔΚΑ/ΔΚΑΜΚ','Σε ΚΑΕΚ / ΔΚΑΜΚ'],
        claimed,[22,22,180,43,55,55,63])
    relevant=[]
    def fmt(v): return '—' if v.strip().upper() in ('NULL','') else el_num(float(v))
    for r in balance:
        relevant.append((r['AA'],r['PERIGRAFH'],r['KAEK_REF'] or '—',fmt(r['EMVADON_PRIN']),
                         fmt(r['METAVOLI']),fmt(r['EMVADON_META']),r['PARATHRHSH']))
    total=sum(Decimal(r['EMVADON_TM']) for r in parts_list)
    if total != Decimal(balance[-1]['METAVOLI']): raise ValueError('Ασυμφωνία συνολικού εμβαδού')
    second=summary_html('ΠΙΝΑΚΑΣ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ / ΙΣΟΖΥΓΙΟ',
        ['Α/Α','Περιγραφή','ΚΑΕΚ αναφοράς','Πριν (τ.μ.)','Μεταβολή (τ.μ.)','Μετά (τ.μ.)','Παρατήρηση'],
        relevant,[16,90,55,43,43,43,150])
    return [('ΣΥΓΚΕΝΤΡΩΤΙΚΟ ΔΙΕΚΔΙΚΗΣΕΩΝ',*first),('ΙΣΟΖΥΓΙΟ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ',*second)]


def compact_positions(blocks):
    # Αυστηρή σειριακή ροή ανά στήλη.
    # 1) Οι συγκεντρωτικοί πίνακες μπαίνουν σε αποκλειστική πρώτη στήλη,
    #    ο ένας κάτω από τον άλλον.
    # 2) Οι πίνακες κορυφών τοποθετούνται ΜΕ ΤΗ ΣΕΙΡΑ που παράγονται,
    #    από πάνω προς τα κάτω.
    # 3) Όταν δεν χωρά ο επόμενος πίνακας, ξεκινά νέα στήλη δεξιά.
    # Έτσι καταργείται το προηγούμενο packing κατά ύψος που έδινε
    # απρόβλεπτη και "πεταμένη" διάταξη.
    usable = BOTTOM_Y_MM - TOP_Y_MM
    placements = []

    # Αποκλειστική πρώτη στήλη για συγκεντρωτικούς.
    y = TOP_Y_MM
    for block in (b for b in blocks if b['kind'] == 'summary'):
        if y + block['height'] > BOTTOM_Y_MM + 1e-5:
            raise ValueError('Οι συγκεντρωτικοί δεν χωρούν καθ’ ύψος')
        placements.append((START_X_MM, y, block))
        y += block['height'] + GAP_MM

    # Αυστηρή ροή των coordinate tables ανά στήλη.
    column = 0
    y = TOP_Y_MM
    first_x = START_X_MM + SUMMARY_WIDTH_MM + GAP_MM
    for block in (b for b in blocks if b['kind'] != 'summary'):
        height = block['height']
        if height > usable + 1e-5:
            raise ValueError('Πίνακας ψηλότερος από διαθέσιμο ύψος')

        # Αν δεν χωρά στην τρέχουσα στήλη, πήγαινε στην επόμενη.
        if y > TOP_Y_MM and (y + height > BOTTOM_Y_MM + 1e-5):
            column += 1
            y = TOP_Y_MM

        x = first_x + column * (TABLE_WIDTH_MM + GAP_MM)
        placements.append((x, y, block))
        y += height + GAP_MM

    return placements, column + 2  # +1 για 0-based, +1 για στήλη summaries

def make_layout():
    project = QgsProject.instance()
    if not project.fileName():
        raise RuntimeError('Ανοίξτε πρώτα αντίγραφο του έργου DOKIMI στο QGIS.')
    case=ask_case_values()
    if case is None:
        print('Ακύρωση: δεν έγινε καμία αλλαγή στο έργο.');return None
    xml_text, changes=change_a2_qpt_safely(case)
    doc = QDomDocument('A2-template')
    if not doc.setContent(xml_text):
        raise ValueError('Το τροποποιημένο QPT δεν είναι έγκυρο XML')

    # Κοινό μητρώο κορυφών με κληρονόμηση ονομασίας του *αρχικού* ΚΑΕΚ.
    # Τα RC20 CSV παραμένουν απαράλλακτα· μεταβάλλεται μόνο η στήλη TXT σε αντίγραφα μνήμης.
    spec = importlib.util.spec_from_file_location('dgmdy_vertex_registry', str(HERE / 'vertex_registry.py'))
    if spec is None or spec.loader is None:
        raise RuntimeError('Λείπει το απαιτούμενο vertex_registry.py')
    vertex_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vertex_module)
    raw = {filename:source_rows(filename, expected) for category,filename,expected in FILES}
    with PARTS_CSV.open(encoding='utf-8-sig', newline='') as fh:
        parts_list = list(csv.DictReader(fh, delimiter=';'))
    reconciled, vertex_audit = vertex_module.reconcile(raw, parts_list)
    print('ΕΛΕΓΧΟΣ ΟΝΟΜΑΣΙΩΝ ΚΟΡΥΦΩΝ:', json.dumps(vertex_audit, ensure_ascii=False))

    all_blocks = []
    summary = {}
    for category, filename, expected in FILES:
        rows = reconciled[filename]
        groups = groups_from(rows)
        summary[filename] = {'rows': len(rows), 'groups': len(groups)}
        for key, grp in groups.items():
            portions = safe_split(grp)
            for idx, subset in enumerate(portions):
                all_blocks.append((category, key, subset, idx, len(portions)))

    # Αρχικοί έλεγχοι σύνδεσης με πίνακα τμημάτων (μόνο αναφορά).
    known_parts = {str(r.get('TMHMA', '')).strip().upper() for r in parts_list}
    claim_groups = {key[0].strip().upper() for category, key, _, _, _ in all_blocks
                    if category == 'ΔΙΕΚΔΙΚΟΥΜΕΝΟ ΤΜΗΜΑ'}
    if claim_groups != known_parts:
        raise ValueError('Διαφορά τμημάτων CSV: κορυφές {}, διορθώσεις {}'.format(
            sorted(claim_groups), sorted(known_parts)))

    context={'part_headers':validate_part_mapping(parts_list)}
    layout = QgsPrintLayout(project)
    layout.initializeDefaults()
    if not layout.loadFromTemplate(doc, QgsReadWriteContext(), True):
        raise RuntimeError('Δεν φορτώθηκε το αυθεντικό υπόδειγμα Α2')
    layout.setName('A2_ENIAIO_ELEGXOS_' + uuid.uuid4().hex[:6].upper())
    page = layout.pageCollection().page(0)
    if page is None:
        raise RuntimeError('Το QPT δεν περιέχει φύλλο')

    # Το κύριο map item του QPT έχει αποθηκευμένη έκταση παλαιάς υπόθεσης.
    # Αλλάζουμε ΜΟΝΟ τη γεωγραφική εστίαση, όχι γεωμετρίες/layers/RC20.
    map_details = restore_map_focus(layout)

    blocks=[]
    if vertex_audit['unmatched_new']:
        issue=vertex_audit['unmatched_new'][0]
        warning_text=('ΠΡΟΣΟΧΗ — ΕΚΚΡΕΜΕΙ ΤΟΠΟΛΟΓΙΚΟΣ ΕΛΕΓΧΟΣ: '
                      '{} κορυφή/ές νέου ΚΑΕΚ δεν ταυτίζονται με τις κορυφές των διεκδικούμενων τμημάτων. '
                      'Παράδειγμα: Νέο ΚΑΕΚ {}, Χ={}, Υ={}. ΜΗ ΧΡΗΣΙΜΟΠΟΙΗΣΕΤΕ ΓΙΑ ΥΠΟΒΟΛΗ.'.format(
                         len(vertex_audit['unmatched_new']), issue['new_kaek'],
                         issue['coordinate'][0],issue['coordinate'][1]))
        print('!!! '+warning_text)
        blocks.append({'kind':'summary','title':'ΕΚΚΡΕΜΟΤΗΤΑ ΚΟΡΥΦΩΝ',
            'html':('<html><body style="font-family:Arial;color:#a00000;">'
                    '<b>'+escape(warning_text)+'</b></body></html>'),'height':36.0})
    for title,content,height in summaries(parts_list, reconciled[FILES[1][1]]):
        blocks.append({'kind':'summary','title':title,'html':content,'height':height})
    for category,key,chunk,idx,pieces in all_blocks:
        height=HEADER_MM+ROW_MM*len(chunk)+FOOTER_MM
        blocks.append({'kind':'coordinates','title':str(key),
                       'html':html_table(category,key,chunk,idx,pieces,context),
                       'height':height})
    placements,ncols=compact_positions(blocks)
    sheet_width=max(px+(SUMMARY_WIDTH_MM if block['kind']=='summary' else TABLE_WIDTH_MM) for px,py,block in placements)+RIGHT_MARGIN_MM
    page.setPageSize(QgsLayoutSize(sheet_width,PAGE_HEIGHT_MM,QgsUnitTypes.LayoutMillimeters))
    for n,(px,py,block) in enumerate(placements,1):
        item=QgsLayoutItemLabel(layout)
        layout.addLayoutItem(item)
        item.setId('RC20_REVISED_TABLE_{:03d}'.format(n))
        item.setMode(QgsLayoutItemLabel.ModeHtml)
        item.setText(block['html'])
        item.attemptMove(QgsLayoutPoint(px,py))
        item.attemptResize(QgsLayoutSize(SUMMARY_WIDTH_MM if block['kind']=='summary' else TABLE_WIDTH_MM,block['height']))
        item.setBackgroundEnabled(True)
        item.setBackgroundColor(QColor('#FFFFFF'))
        item.setZValue(300)

    project.layoutManager().addLayout(layout)
    iface.openLayoutDesigner(layout)
    print('ΠΙΝΑΚΕΣ: {} (2 συγκεντρωτικοί + {} συντεταγμένων)'.format(len(placements),len(all_blocks)))
    print('ΕΣΤΙΑΣΗ ΧΑΡΤΗ:',map_details)
    print('ΣΤΗΛΕΣ:',ncols)
    print('Αντικείμενα προτύπου:',changes)
    print('Μεταβλητές:',{k:('***' if k=='kahy' and v else v) for k,v in case.items()})
    print('ΚΕΝΟ: {:.0f} mm, οριζόντια και κατακόρυφα'.format(GAP_MM))
    print('ΦΥΛΛΟ: {:.1f} × {:.1f} mm'.format(sheet_width, PAGE_HEIGHT_MM))
    print('ΕΓΓΡΑΦΕΣ ΠΗΓΩΝ: {}'.format(summary))
    print('ΠΡΟΣΟΧΗ: ΝΕΑ χαρτοσύνθεση για οπτικό έλεγχο. ΟΧΙ ΥΠΟΒΟΛΗ.')
    if vertex_audit['unmatched_new']:
        QMessageBox.warning(iface.mainWindow(), 'ΔΓΜΔΥ — Τοπολογική εκκρεμότητα',
            'Η χαρτοσύνθεση περιλαμβάνει {} αταυτοποίητη/ες κορυφή/ές νέου ΚΑΕΚ. '
            'Στους πίνακες αναγράφονται ως ΕΛΕΓΧΟΣ_1 κ.ο.κ. '
            'ΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ. Δείτε τον συνοδευτικό έλεγχο.'.format(
                len(vertex_audit['unmatched_new'])))
    return layout


if __name__ == '__main__':
    raise SystemExit('Η αυτόνομη προεπισκόπηση αναφοράς δεν διανέμεται. Χρησιμοποιήστε το Βήμα 06 της εφαρμογής.')
