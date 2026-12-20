"""Read-only forest allocation display for DGMDY; no geometry or file changes."""
from math import isfinite, fsum
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QPushButton, QWidget,
)

MISSING = '—'
STYLE = """
QDialog#allocationReview { background: #f2f6f3; color: #172f28; }
QLabel#reviewTitle { font-size: 19px; font-weight: bold; color: #174c40; }
QLabel#reviewNotice { background: #fff3d8; color: #654516; padding: 10px;
                     border: 1px solid #e1c88c; border-radius: 6px; }
QTabWidget::pane { border: 1px solid #cad9d0; background: white; }
QTabBar::tab { background: #e2ece6; padding: 9px 14px; color: #244c3c; }
QTabBar::tab:selected { background: #174c40; color: white; }
QTableWidget { background: white; alternate-background-color: #edf4ef;
               color: #172f28; gridline-color: #dce6e0; }
QHeaderView::section { background: #dcebe1; color: #163d30; padding: 6px;
                      border: 1px solid #c8dacf; font-weight: bold; }
QPushButton { background: #174c40; color: white; padding: 8px 18px;
              border-radius: 5px; }
QPushButton:hover { background: #286552; }
"""


def number(value):
    """Finite report number, never coerce missing/bool/string data to zero."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if isfinite(value) else None
    except (OverflowError, TypeError):
        return None


def area_text(value):
    value = number(value)
    if value is None:
        return MISSING
    if value != 0 and round(value, 2) == 0:
        return "≈ 0,00"+(" (−)" if value<0 else "")
    return format(value, ',.2f').translate(str.maketrans(',.', '.,'))


def diagnostic_text(value):
    value = number(value)
    if value is None:return MISSING
    if 0 < abs(value) < 0.01:
        from decimal import Decimal
        return format(Decimal(str(value)), 'f').replace('.', ',')
    return repr(value).replace('.', ',')


def gap_sum(gaps, confirmed):
    if not isinstance(gaps, dict):
        return None
    values = []
    for gap in gaps.values():
        if not isinstance(gap, dict) or type(gap.get('confirmed')) is not bool:
            return None
        if gap['confirmed'] == confirmed:
            area = number(gap.get('area'))
            if area is None:
                return None
            values.append(area)
    return fsum(values)


def exceeds(value, tolerance):
    value, tolerance = number(value), number(tolerance)
    return value is not None and tolerance is not None and tolerance >= 0 and abs(value) > tolerance


class ForestAllocationDialog(QDialog):
    """Display the completed allocation report, not allocate()'s raw geometries."""

    def __init__(self, data, parent=None):
        super().__init__(parent)
        if not isinstance(data, dict) or not isinstance(data.get('parcels'), dict):
            raise ValueError('Απαιτείται ολοκληρωμένη αναφορά allocation.json.')
        self.setObjectName('allocationReview')
        self.setWindowTitle('ΔΓΜΔΥ Professional — Έλεγχος κατανομής')
        self.resize(1120, 620)
        self.setMinimumSize(540, 380)
        self.setStyleSheet(STYLE)
        self.tables = {}
        root = QVBoxLayout(self)
        title = QLabel('Κατανομή δασικών μορφών και ισοζύγια')
        title.setObjectName('reviewTitle')
        title.setWordWrap(True)
        root.addWidget(title)
        identity = QLabel('Έκδοση πηγής: ' + str(data.get('version') or MISSING)
                          + '  |  ΚΑΕΚ: ' + str(len(data['parcels'])))
        identity.setTextFormat(Qt.TextFormat.PlainText)
        root.addWidget(identity)
        notice = QLabel('Απαιτείται έλεγχος — η αναφορά δεν αποτελεί πιστοποίηση. '
                        'Τα εμβαδά σε m² εμφανίζονται με δύο δεκαδικά, '
                        'οι μη μηδενικές τιμές κάτω από 0,005 σημειώνονται ≈ 0,00· οι διαφορές και ανοχές χωρίς στρογγυλοποίηση. '
                        'Πορτοκαλί: υπέρβαση καταγεγραμμένης ανοχής. '
                        '—: μη διαθέσιμο στοιχείο.')
        notice.setObjectName('reviewNotice')
        notice.setWordWrap(True)
        root.addWidget(notice)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self._summary(data)
        self._forms(data)
        self._gaps(data)
        button = QPushButton('Κλείσιμο')
        button.clicked.connect(self.accept)
        root.addWidget(button, 0, Qt.AlignmentFlag.AlignRight)

    def _table(self, key, label, headers, rows, info):
        page = QWidget()
        layout = QVBoxLayout(page)
        message = QLabel(info)
        message.setWordWrap(True)
        layout.addWidget(message)
        table = QTableWidget(len(rows), len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.setWordWrap(False)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for i, row in enumerate(rows):
            for j, (display, raw, warning) in enumerate(row):
                item = QTableWidgetItem(str(display))
                if raw is not None:
                    item.setToolTip(str(raw))
                if warning:
                    item.setBackground(QColor('#ffe3a3'))
                    item.setForeground(QColor('#5b3500'))
                if raw is not None:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    if key == 'summary' and j >= 6:
                        item.setText(format(raw, '.8g').replace('.', ','))
                elif j == 0 or (key in ('forms', 'gaps') and j == 1):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if str(row[0][0]) == '??????':
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    if not warning:
                        item.setBackground(QColor('#dcebe1'))
                elif key in ('forms', 'gaps') and not warning:
                    group = list(dict.fromkeys(str(r[0][0]) for r in rows)).index(str(row[0][0]))
                    item.setBackground(QColor('#edf4ef' if group % 2 else '#ffffff'))
                if key == 'gaps' and j == 3:
                    if str(display) == '????????????? ??':
                        item.setForeground(QColor('#174c40'))
                        item.setBackground(QColor('#dcebe1'))
                    elif str(display) == '?? ?????????????':
                        item.setForeground(QColor('#654516'))
                        item.setBackground(QColor('#fff3d8'))
                table.setItem(i, j, item)
        table.resizeColumnsToContents()
        for col in range(table.columnCount()):
            if key == 'summary':
                table.setColumnWidth(col, max(85, min(165, table.columnWidth(col) + 8)))
            else:
                table.setColumnWidth(col, max(110, min(360, table.columnWidth(col) + 16)))
        if key != 'summary':
            table.horizontalHeader().setStretchLastSection(False)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table, 1)
        self.tabs.addTab(page, label)
        self.tables[key] = table

    @staticmethod
    def _label(value):
        return (value if value is not None else MISSING, None, False)

    @staticmethod
    def _area(value):
        return (area_text(value), number(value), False)

    @staticmethod
    def _diag(value, tolerance=None):
        return (diagnostic_text(value), number(value), exceeds(value, tolerance))

    def _summary(self, data):
        rows = []
        for kaek, row in sorted(data['parcels'].items()):
            if not isinstance(row, dict):
                raise ValueError('Μη έγκυρη εγγραφή ΚΑΕΚ: ' + str(kaek))
            tol = row.get('tolerance')
            rows.append([self._label(kaek), self._area(row.get('initial')),
                         self._area(row.get('claimed')), self._area(row.get('remaining')),
                         self._area(gap_sum(row.get('gaps'), True)),
                         self._area(gap_sum(row.get('gaps'), False)),
                         self._diag(row.get('overlap'), tol),
                         self._diag(row.get('difference'), tol),
                         self._diag(row.get('claim_difference'), tol),
                         self._diag(tol)])
        totals = data.get('totals')
        if isinstance(totals, dict):
            rows.append([self._label('ΣΥΝΟΛΟ'), self._area(totals.get('initial')),
                         self._area(totals.get('claimed')), self._area(totals.get('remaining')),
                         self._area(totals.get('excluded')), self._area(totals.get('unconfirmed')),
                         self._diag(totals.get('overlap')), self._diag(totals.get('difference')),
                         self._diag(totals.get('claim_difference')), self._label(MISSING)])
        self._table('summary', '1 · Σύνοψη ανά ΚΑΕΚ',
                    ['ΚΑΕΚ', 'Αρχικό', 'Διεκδίκηση', 'Υπόλοιπο', 'ΕΞ επιβ.',
                     'ΕΞ μη επιβ.', 'Επικάλυψη', 'Διαφορά κατανομής',
                     'Διαφορά διεκδίκησης', 'Ανοχή'], rows,
                    'Τα σύνολα προέρχονται από την αναφορά. '
                    'Η ανοχή ελέγχεται ανά ΚΑΕΚ, όχι στο συνολικό άθροισμα.')

    def _forms(self, data):
        rows = []
        for kaek, row in sorted(data['parcels'].items()):
            forms = row.get('forms')
            if not isinstance(forms, dict):
                rows.append([self._label(kaek), self._label(MISSING), self._area(None)])
                continue
            if not forms:
                rows.append([self._label(kaek), self._label('Καμία καταγεγραμμένη μορφή'), self._area(None)])
            for form, value in sorted(forms.items()):
                rows.append([self._label(kaek), self._label(form), self._area(value)])
        totals = data.get('totals')
        forms = totals.get('forms') if isinstance(totals, dict) else None
        if isinstance(forms, dict):
            for form, value in sorted(forms.items()):
                rows.append([self._label('ΣΥΝΟΛΟ'), self._label(form), self._area(value)])
        self._table('forms', '2 · Δασικές μορφές', ['ΚΑΕΚ', 'Μορφή', 'Εμβαδόν (m²)'],
                    rows, 'Αποκλειστικά εμβαδά μορφών όπως καταγράφηκαν από τον έλεγχο. '
                    'Επικαλύψεις και κενά εμφανίζονται χωριστά.')

    def _gaps(self, data):
        rows = []
        for kaek, row in sorted(data['parcels'].items()):
            gaps = row.get('gaps')
            if not isinstance(gaps, dict):
                rows.append([self._label(kaek), self._label(MISSING), self._area(None),
                             self._label('Μη διαθέσιμα στοιχεία'), self._label(MISSING)])
                continue
            if not gaps:
                rows.append([self._label(kaek), self._label(MISSING), self._area(None),
                             self._label('Δεν καταγράφηκαν κενά'), self._label(MISSING)])
            for gap_id, gap in sorted(gaps.items()):
                if not isinstance(gap, dict):
                    gap = {}
                state = gap.get('confirmed')
                status = 'Επιβεβαιωμένο ΕΞ' if state is True else (
                    'Μη επιβεβαιωμένο' if state is False else 'Μη διαθέσιμη κατάσταση')
                rows.append([self._label(kaek), self._label(gap_id), self._area(gap.get('area')),
                             self._label(status), self._label(gap.get('review') or MISSING)])
        self._table('gaps', '3 · Εξαιρούμενα / κενά', ['ΚΑΕΚ', 'Τμήμα', 'Εμβαδόν (m²)',
                    'Κατάσταση', 'Αιτιολογία'], rows,
                    'Τα υποψήφια κενά δεν θεωρούνται αυτομάτως εξαιρούμενα της κύρωσης.')
