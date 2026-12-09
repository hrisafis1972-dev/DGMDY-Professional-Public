# -*- coding: utf-8 -*-
"""DGMDY Professional — guided QGIS 3.44 compatibility pilot."""
from pathlib import Path
import json
import os
import math
import re
import traceback
from datetime import datetime
from functools import partial

from qgis.PyQt.QtCore import Qt, QSettings, QUrl
from qgis.PyQt.QtGui import QIcon, QAction, QDesktopServices, QFont
from qgis.PyQt.QtXml import QDomDocument
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QFileDialog, QMessageBox, QTextEdit,
    QStackedWidget, QGroupBox, QCheckBox, QProgressBar, QWidget
)
from qgis.core import (QgsProject, QgsVectorLayer, QgsWkbTypes, Qgis, QgsFeatureRequest, QgsGeometry,
    QgsPrintLayout, QgsReadWriteContext, QgsLayoutItemMap, QgsLayoutItemLabel, QgsRectangle,
    QgsLayoutItemLegend, QgsLayoutItemPicture, QgsLayoutItemShape, QgsLayoutItemPolyline,
    QgsLayoutItemAttributeTable, QgsLayoutTableColumn, QgsLayoutPoint, QgsLayoutSize,
    QgsLayoutFrame, QgsLayoutItemPage, QgsLayoutMultiFrame)
from .kaek_import import selected_parcels

SCRIPT_REL = Path('03_scripts') / 'DGM_SCRIPT_NX_QGIS344_COMPAT_TEST.py'
ROOT_KEY = 'DGMDYGeniki32/portableRoot'
MAX_SELECTED_KAEK = 20
TEST_VERSION = '0.11.41 TEST'
# Same forms as CLAIMED_FORMS in the protected RC20 engine.
CLAIMED_FOREST_FORMS = frozenset(('ΔΔ','ΔΑ','ΧΧ','ΠΔ'))
STEPS = [
    ('01 · Υπόθεση και φάκελος', 'Ορίστε τον φάκελο DGMDY_PORTABLE και δώστε κωδικό στην υπόθεση.'),
    ('02 · Ενσωματωμένα δεδομένα', 'Επιλέξτε το αρχείο ΚΑΕΚ. Πατήστε «Φόρτωση καθαρού έργου» για να φορτωθούν ΚΑΕΚ και Δασικός Χάρτης από το πακέτο.'),
    ('03 · Επιλογή συγκεκριμένων ΚΑΕΚ', 'Πληκτρολογήστε/επικολλήστε 1–20 ΚΑΕΚ και πατήστε «Εύρεση και επιλογή», ή επιλέξτε απευθείας στον χάρτη.'),
    ('04 · Έλεγχος προϋποθέσεων', 'Επαληθεύστε EPSG:2100, ορθότητα αρχείων και αντιστοιχία ΚΑΕΚ/Δασικού Χάρτη.'),
    ('05 · Δοκιμαστική ανάλυση / DXF', 'Η δοκιμαστική έκδοση εκτελεί τον πυρήνα RC20 για QGIS 3.44. Τα DXF απαιτούν ανεξάρτητη επαλήθευση.'),
    ('06 · Χάρτες και διαβιβαστικό', 'Ελέγξτε τις χαρτοσυνθέσεις και δημιουργήστε το προσχέδιο διαβιβαστικού ODT.'),
    ('07 · Παραδοτέα και ολοκλήρωση', 'Ελέγξτε DXF, GeoPackage, πίνακες, PDF, τεκμηρίωση και ιστορικό εργασίας.'),
]


class DGMDYPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.a2_action = None

    def initGui(self):
        icon = Path(__file__).parent / 'icons' / 'icon.png'
        self.action = QAction(QIcon(str(icon)) if icon.exists() else QIcon(),
                              'ΔΓΜΔΥ Professional — Γενική έκδοση', self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu('ΔΓΜΔΥ Professional (Γενική)', self.action)
        # The RC20 reference action is not exposed in the production workflow.

    def unload(self):
        if self.a2_action:
            self.iface.removePluginMenu('ΔΓΜΔΥ Professional (Γενική)', self.a2_action)
        if self.action:
            self.iface.removeToolBarIcon(self.action)
            self.iface.removePluginMenu('ΔΓΜΔΥ Professional (Γενική)', self.action)
        if self.dialog:
            self.dialog.close()

    def run(self):
        if self.dialog is None:
            self.dialog = DGMDYWizard(self.iface, self.iface.mainWindow())
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()


class DGMDYWizard(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.step = 0
        self.case_dir = None
        self.loaded_work_id = None
        self.loaded_forest_id = None
        self.passed_preflight = False
        self.run_completed = False
        self.dxf_report = None
        self.latest_dxf = None
        self.imported_layouts = []
        self.setWindowTitle(f'ΔΓΜΔΥ Professional — QGIS 3.44 — Οδηγός {TEST_VERSION} — ΚΕΝΤΡΙΚΗ ΑΡΧΕΙΟΘΕΤΗΣΗ / ΥΠΟΔΕΙΓΜΑΤΑ')
        self.resize(820, 620)
        self.setMinimumWidth(730)
        self.setWindowModality(Qt.NonModal)
        outer = QVBoxLayout(self)
        title = QLabel('ΔΓΜΔΥ Professional  |  Οδηγός εργασίας  |  QGIS 3.44')
        title.setStyleSheet('font-size:16px;font-weight:600')
        outer.addWidget(title)
        credit = QLabel('Σχεδιασμός και ανάπτυξη: Νίκος Χρυσάφης | Πολιτικός Μηχανικός ΤΕ – Γεωγράφος, MSc GIS')
        credit.setWordWrap(True)
        credit.setStyleSheet('font-size:11px;')
        outer.addWidget(credit)
        warning = QLabel('ΔΟΚΙΜΑΣΤΙΚΟ: ο πυρήνας RC20 στο QGIS 3.44 δεν έχει πιστοποιηθεί από την πλατφόρμα. ΟΧΙ χρήση για υποβολή.')
        warning.setWordWrap(True)
        warning.setStyleSheet('color:#a34b24;font-weight:600;')
        outer.addWidget(warning)
        self.progress = QProgressBar()
        self.progress.setTextVisible(True)
        outer.addWidget(self.progress)
        self.heading = QLabel()
        self.heading.setStyleSheet('font-size:14px;font-weight:bold')
        outer.addWidget(self.heading)
        self.explain = QLabel()
        self.explain.setWordWrap(True)
        outer.addWidget(self.explain)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack,1)
        self._make_pages()
        readiness=QPushButton("Έλεγχος ετοιμότητας / εγκατάσταση βοηθητικών αρχείων");readiness.clicked.connect(self.install_resources);self.stack.widget(0).layout().addWidget(readiness)
        setup=QPushButton('Αρχική παραμετροποίηση')
        setup.clicked.connect(self.configure_workspace)
        self.stack.widget(0).layout().addWidget(setup)
        service=QPushButton("Επιβεβαίωση υπηρεσιακών στοιχείων");service.clicked.connect(self.edit_case_variables);self.stack.widget(0).layout().addWidget(service)
        resume=QPushButton('Συνέχεια στο Βήμα 06 από υπάρχοντα αποτελέσματα RC20');resume.clicked.connect(self.resume_existing);self.stack.widget(0).layout().addWidget(resume)
        self.msg = QTextEdit()
        self.msg.setReadOnly(True)
        self.msg.setMaximumHeight(145)
        outer.addWidget(self.msg)
        buttons=QHBoxLayout()
        self.back=QPushButton('← Προηγούμενο')
        self.back.clicked.connect(self.previous_step)
        buttons.addWidget(self.back)
        buttons.addStretch()
        self.next=QPushButton('Επόμενο →')
        self.next.clicked.connect(self.next_step)
        buttons.addWidget(self.next)
        outer.addLayout(buttons)
        self._restore_state()
        self.resize(880,720)
        self._render_step()

    def _page(self):
        w=QWidget()
        w.setLayout(QVBoxLayout())
        self.stack.addWidget(w)
        return w.layout()

    def _make_pages(self):
        p=self._page()
        row=QHBoxLayout()
        self.root_edit=QLineEdit(str(QSettings().value(ROOT_KEY,'')))
        self.root_edit.setPlaceholderText('Επίλεξε τον φάκελο DGMDY_PORTABLE…')
        self.root_edit.editingFinished.connect(self._save_state)
        row.addWidget(self.root_edit)
        b=QPushButton('Επιλογή φακέλου…');b.clicked.connect(self.pick_root);row.addWidget(b)
        p.addWidget(QLabel('Φάκελος εφαρμογής (περιλαμβάνει 01_project, 02_data, 03_scripts):'))
        p.addLayout(row)
        p.addWidget(QLabel('Κωδικός / τίτλος νέας υπόθεσης:'))
        self.case_edit=QLineEdit('')
        self.case_edit.editingFinished.connect(self._save_state)
        p.addWidget(self.case_edit)
        self.summary=QLabel('Τα αρχικά δεδομένα δεν αλλάζουν. Κάθε δοκιμή αποθηκεύεται σε ξεχωριστό φάκελο.')
        self.summary.setWordWrap(True);p.addWidget(self.summary)
        p.addStretch()

        p=self._page()
        p.addWidget(QLabel('Επίλεξε το ενιαίο αρχείο ΚΑΕΚ της υπηρεσίας ή άλλο δείγμα:'))
        self.data_combo=QComboBox();p.addWidget(self.data_combo)
        r=QHBoxLayout()
        b=QPushButton('Ανανέωση διαθέσιμων ΚΑΕΚ');b.clicked.connect(self.refresh_data);r.addWidget(b)
        b=QPushButton('Προσθήκη αρχείου ΚΑΕΚ…');b.clicked.connect(self.add_kaek_file);r.addWidget(b)
        b=QPushButton('Φόρτωση καθαρού έργου');b.clicked.connect(self.load_clean_project);r.addWidget(b)
        p.addLayout(r)
        self.data_note=QLabel('Η φόρτωση νέου έργου αντικαθιστά το τρέχον έργο QGIS μόνο μετά από επιβεβαίωση.')
        self.data_note.setWordWrap(True);p.addWidget(self.data_note)
        p.addStretch()

        p=self._page()
        hint=QLabel('Πληκτρολόγησε ή επικόλλησε 1 έως 20 ΚΑΕΚ: έναν ανά γραμμή, ή χωρισμένους με κόμμα, κενό ή ελληνικό ερωτηματικό. Οι ΚΑΕΚ πρέπει να είναι πλήρεις αριθμοί.')
        hint.setWordWrap(True);p.addWidget(hint)
        self.kaek_input=QTextEdit()
        self.kaek_input.setPlaceholderText('12 ψηφία ανά ΚΑΕΚ — μία γραμμή ανά γεωτεμάχιο')
        self.kaek_input.setMaximumHeight(116)
        p.addWidget(self.kaek_input)
        r=QHBoxLayout()
        b=QPushButton('Εύρεση και επιλογή ΚΑΕΚ');b.clicked.connect(self.select_kaek_by_numbers);r.addWidget(b)
        b=QPushButton('Καθαρισμός λίστας και επιλογής');b.clicked.connect(self.clear_kaek_selection);r.addWidget(b)
        p.addLayout(r)
        p.addWidget(QLabel('Εναλλακτικά: χειροκίνητη επιλογή γεωτεμαχίων στον χάρτη.'))
        r=QHBoxLayout()
        b=QPushButton('Επιλογή στον χάρτη');b.clicked.connect(self.activate_selection);r.addWidget(b)
        b=QPushButton('Έλεγχος επιλογής');b.clicked.connect(self.check_selection);r.addWidget(b)
        p.addLayout(r)
        self.selection_info=QTextEdit();self.selection_info.setReadOnly(True);p.addWidget(self.selection_info)

        p=self._page()
        b=QPushButton('Έλεγχος προϋποθέσεων');b.clicked.connect(self.preflight);p.addWidget(b)
        self.preflight_info=QTextEdit();self.preflight_info.setReadOnly(True);p.addWidget(self.preflight_info)

        p=self._page()
        self.test_ack=QCheckBox('Κατανοώ ότι το DXF είναι δοκιμαστικό και απαιτεί ανεξάρτητο έλεγχο πριν από υποβολή.')
        p.addWidget(self.test_ack)
        b=QPushButton('ΕΚΤΕΛΕΣΗ RC20 — ΔΟΚΙΜΗ QGIS 3.44');b.clicked.connect(self.execute);p.addWidget(b)
        self.execution_info=QLabel('Δεν έχει γίνει εκτέλεση σε αυτή τη συνεδρία.')
        self.execution_info.setWordWrap(True);p.addWidget(self.execution_info)
        row=QHBoxLayout()
        b=QPushButton('Επιλογή DXF και ανεξάρτητος έλεγχος');b.clicked.connect(self.validate_dxf);row.addWidget(b)
        b=QPushButton('Έλεγχος νεότερου DXF');b.clicked.connect(lambda:self.validate_dxf(latest=True));row.addWidget(b)
        p.addLayout(row)
        b=QPushButton('Επιλογή επίσημου DXF Πίνακα Α');b.clicked.connect(self.install_official_template);p.addWidget(b)
        b=QPushButton('Δοκιμή επίσημου προτύπου σε υπάρχον DXF (χωρίς νέο RC20)');b.clicked.connect(self.test_official_template);p.addWidget(b)
        self.dxf_status=QLabel('Δεν έχει ελεγχθεί DXF σε αυτή τη συνεδρία.')
        self.dxf_status.setWordWrap(True);p.addWidget(self.dxf_status)
        self.dxf_results=QTextEdit();self.dxf_results.setReadOnly(True);p.addWidget(self.dxf_results)
        p.addWidget(QLabel('Η αναφορά είναι εσωτερικός προέλεγχος. Δεν αποτελεί αποδοχή από την πλατφόρμα Κτηματολογίου.'))
        p.addStretch()

        p=self._page()
        p.addWidget(QLabel('ΠΡΟΕΤΟΙΜΑΣΙΑ ΧΑΡΤΩΝ: εισαγωγή των δύο αυθεντικών προτύπων QPT, σύνδεση κύριου χάρτη με τα αποτελέσματα και έλεγχος παλιών στατικών στοιχείων. Η εξαγωγή PDF γίνεται ΜΟΝΟ μετά από έλεγχο.'))
        b=QPushButton('Στοιχεία υπόθεσης / μεταβλητές — καταχώριση και έλεγχος');b.clicked.connect(self.edit_case_variables);p.addWidget(b)
        b=QPushButton('Έλεγχος κατανομής μορφών και υποψήφιων ΕΞ');b.clicked.connect(self.audit_forest_allocation);p.addWidget(b)
        p.addWidget(QLabel('Οι μεταβλητές εφαρμόζονται στα δύο προσχέδια. Κοινός οικονομικός συμβολισμός και κατάλογος DXF.'))
        b=QPushButton('Έλεγχος αντιστοίχισης ΚΑΕΚ / τμημάτων / κορυφών (χωρίς αλλαγές)');b.clicked.connect(self.audit_case_tables);p.addWidget(b)
        b=QPushButton('Δημιουργία χαρτοσυνθέσεων Υπόδειγμα 1 και 2 (προσχέδια)');b.clicked.connect(self.create_case_layouts);p.addWidget(b)
        self.eco_enabled=QCheckBox('Ενιαίος οικονομικός συμβολισμός και κατάλογος DXF (και στα δύο υποδείγματα)');self.eco_enabled.setChecked(True);p.addWidget(self.eco_enabled)
        b=QPushButton('Ρυθμίσεις οικονομικού συμβολισμού');b.clicked.connect(self.edit_eco_style);p.addWidget(b)
        b=QPushButton('Επίπεδα πραγματικού DXF — Πίνακας Α / προεπισκόπηση');b.clicked.connect(self.preview_dxf_layers);p.addWidget(b)
        b=QPushButton('Αφαίρεση προσωρινής προεπισκόπησης DXF');b.clicked.connect(self.clear_dxf_preview);p.addWidget(b)
        b=QPushButton('Δοκιμαστικό DXF — AREA TEXT / KYROSH και έλεγχος κορυφών');b.clicked.connect(self.make_technical_review);p.addWidget(b)
        b=QPushButton('Δοκιμαστικό DXF — μόνο KYROSH');b.clicked.connect(lambda:self.make_technical_review(kyrosh_only=True));p.addWidget(b)
        b=QPushButton('Νέα ενεργή έκδοση DXF με KYROSH');b.clicked.connect(lambda:self.make_technical_review(kyrosh_only=True, production=True));p.addWidget(b)
        b=QPushButton('Χρήση βασικού DXF RC20');b.clicked.connect(self.use_base_dxf);p.addWidget(b)
        b=QPushButton('Δημιουργία διαβιβαστικού LibreOffice (ODT)');b.clicked.connect(self.make_letter);p.addWidget(b)
        b=QPushButton('Τελική Δήλωση — μετά την υποβολή');b.clicked.connect(self.make_final_declaration);p.addWidget(b)
        b=QPushButton('Υπόδειγμα 2 με τελική Δήλωση — μετά την υποβολή')
        b.clicked.connect(lambda:self.make_final_declaration(in_layout=True));p.addWidget(b)
        self.layout_status=QTextEdit();self.layout_status.setReadOnly(True);p.addWidget(self.layout_status)
        b=QPushButton('Άνοιγμα φακέλου προτύπων χαρτών');b.clicked.connect(lambda:self._open_folder('04_layouts'));p.addWidget(b)
        b=QPushButton('Άνοιγμα προτύπων διαβιβαστικού');b.clicked.connect(lambda:self._open_folder('06_docs'));p.addWidget(b)
        b=QPushButton('Άνοιγμα οδηγιών / προδιαγραφών');b.clicked.connect(lambda:self._open_folder('09_instructions'));p.addWidget(b)
        p.addWidget(QLabel('Το RC20 δεν εξάγει αυτόματα PDF. Το ODT δημιουργείται από τα επιβεβαιωμένα στοιχεία της υπόθεσης.'))
        p.addStretch()

        p=self._page()
        b=QPushButton('Ανανέωση λίστας παραδοτέων');b.clicked.connect(self.scan_outputs);p.addWidget(b)
        b=QPushButton('Δημιουργία / ενημέρωση διαβιβαστικού ODT');b.clicked.connect(self.make_letter);p.addWidget(b)
        self.outputs_info=QTextEdit();self.outputs_info.setReadOnly(True);p.addWidget(self.outputs_info)
        b=QPushButton('Συγκέντρωση DXF, χαρτών, PDF και ODT υπόθεσης');b.clicked.connect(self.archive_deliverables);p.addWidget(b)
        b=QPushButton('Καταχώριση PDF επίσημου ηλεκτρονικού ελέγχου')
        b.clicked.connect(self.attach_official_check)
        p.addWidget(b)
        b=QPushButton('Άνοιγμα φακέλου εξεταζόμενης υπόθεσης');b.clicked.connect(self.open_case_archive);p.addWidget(b)
        b=QPushButton('Επανασύνδεση αρχειοθετημένου QPT');b.clicked.connect(self.reopen_archive_qpt);p.addWidget(b)
        b=QPushButton('Άνοιγμα ιστορικού εφαρμογής');b.clicked.connect(lambda:self._open_folder('10_app_logs'));p.addWidget(b)
        self.final_ack=QCheckBox('Έλεγξα χειροκίνητα το DXF, τους πίνακες, τους χάρτες και το διαβιβαστικό.')
        self.final_ack.stateChanged.connect(self._save_state)
        p.addWidget(self.final_ack)
        b=QPushButton('Αποθήκευση και κλείσιμο προσχεδίου');b.clicked.connect(self.save_draft_and_close);p.addWidget(b)

    def _render_step(self):
        self.stack.setCurrentIndex(self.step)
        self.heading.setText(STEPS[self.step][0])
        self.explain.setText(STEPS[self.step][1])
        self.progress.setValue(round(self.step*100/(len(STEPS)-1)))
        self.progress.setFormat(f'Βήμα {self.step+1} από {len(STEPS)} · %p%')
        self.back.setEnabled(self.step>0)
        self.next.setText('Ολοκλήρωση' if self.step==len(STEPS)-1 else 'Επόμενο →')
        if self.step==1:self.refresh_data()
        if self.step==2:self.check_selection()
        if self.step==6:self.scan_outputs()
        self._save_state()

    def resume_existing(self):
        try:
            if not self._check_root():return
            if not self._case_name():raise ValueError('Ορίστε τον κωδικό υπάρχουσας υπόθεσης.')
            project=QgsProject.instance()
            if not project.fileName() or self._root().resolve() not in Path(project.fileName()).resolve().parents:
                raise ValueError('Ανοίξτε πρώτα το έργο QGIS της σωστής υπόθεσης μέσα στο DGMDY_PORTABLE.')
            vf=self._variable_file()
            recorded=json.loads(vf.read_text(encoding='utf8')) if vf.is_file() else {}
            if recorded.get('case',self._case_name())!=self._case_name():
                raise ValueError('Το αρχείο μεταβλητών ανήκει σε άλλη υπόθεση.')
            saved=recorded.get('kaek','').strip()
            expected={v for v in re.split(r'[,;\s]+',saved) if v}
            selected=set(self._selected_kaek_geometry())
            if not selected and expected:
                if QMessageBox.question(self,'Ανάκτηση επιλογής ΚΑΕΚ',
                        'Να αναζητηθούν στο ανοικτό έργο τα αποθηκευμένα ΚΑΕΚ της υπόθεσης;\n'+saved,
                        QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
                self.kaek_input.setPlainText(saved)
                self.select_kaek_by_numbers()
                selected=set(self._selected_kaek_geometry())
            if not selected:raise ValueError('Επιλέξτε τα ΚΑΕΚ της υπόθεσης στο Βήμα 03.')
            if expected and selected!=expected:raise ValueError('Η επιλογή ΚΑΕΚ διαφέρει από τα στοιχεία της υπόθεσης.')
            try:active=self._active_rc20()
            except ValueError as exc:
                if 'Δεν βρέθηκε WORK_SELECTED' not in str(exc):raise
                filename,_=QFileDialog.getOpenFileName(self,'Επιλογή υπάρχοντος TABLES.gpkg της υπόθεσης',str(self._root()/'05_exports'),'GeoPackage (*_TABLES.gpkg)')
                if not filename:return
                self._restore_rc20_layers(project,filename)
                active=self._active_rc20()
            code=str(recorded.get('dossier','')).strip()
            base_code=active[3].lstrip('_')
            active_code=self._verify_resume_version(base_code,code,selected)
            self.case_dir=self._root()/'10_app_logs'/'cases'/self._case_name()
            self.step=5;self._render_step()
            self.setWindowTitle('ΔΓΜΔΥ Professional — Ανάκτηση υπόθεσης '+self._case_name())
            self._message('Γεωμετρική πηγή RC20: '+base_code+' · Ενεργό DXF: '+active_code+' · Αντιστοιχία επαληθεύτηκε.')
            self._message('Επαναχρησιμοποίηση ενεργών πηγών RC20 χωρίς νέα γεωμετρική επεξεργασία. Ο έλεγχος DXF δεν μεταφέρεται αυτόματα.')
        except Exception as exc:self._message(str(exc))

    def _verify_resume_version(self, base_code, recorded, kaeks):
        # Distinguish the immutable RC20 source from a verified derivative DXF.
        from .dgmdy_dxf_validator import _entities,_read_pairs,_single
        base=self._case_dxf(base_code,base_only=True)
        active=self._case_dxf(base_code)
        if base is None or active is None:
            raise ValueError('Δεν βρέθηκε μοναδικό βασικό και ενεργό DXF της υπόθεσης.')
        if recorded and recorded.casefold()!=active.stem.casefold():
            raise ValueError('Η ενεργή έκδοση DXF '+active.stem+' δεν συμφωνεί με τις μεταβλητές της υπόθεσης: '+recorded)
        for path in (base,active) if base!=active else (base,):
            actual={_single(e,1,'') for e in _entities(_read_pairs(path)) if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
            if actual!=set(kaeks):
                raise ValueError('Τα ΚΑΕΚ του DXF '+path.stem+' δεν συμφωνούν με την υπόθεση.')
        return active.stem

    def _restore_rc20_layers(self,project,filename):
        from .recover_layers import inspect_gpkg,same_source_table
        path,code,tables=inspect_gpkg(filename,self._root(),self._selected_kaek_geometry())
        variables=self._variable_file()
        if variables.is_file():
            recorded=str(json.loads(variables.read_text(encoding='utf8')).get('dossier','')).strip()
            self._verify_resume_version(code,recorded,self._selected_kaek_geometry())
        layers=list(project.mapLayers().values());plans=[]
        for table in tables:
            name=table+'_'+code
            found=[ly for ly in layers if isinstance(ly,QgsVectorLayer) and same_source_table(ly.source(),path)==table]
            conflicts=[ly for ly in layers if ly.name().lower()==name.lower() and ly not in found]
            if len(found)>1 or conflicts:raise ValueError('Διπλή ή αντικρουόμενη πηγή: '+name)
            if found:ly=found[0];is_new=False
            else:ly=QgsVectorLayer(str(path)+'|layername='+table,name,'ogr');is_new=True
            if not ly.isValid():raise ValueError('Αποτυχία φόρτωσης πηγής: '+table)
            plans.append((ly,name,is_new))
        if QMessageBox.question(self,'Ανάκτηση πηγών RC20','Θα αναγνωριστούν/φορτωθούν μόνο οι πηγές του '+path.name+' στο ανοικτό έργο. Δεν θα εκτελεστεί ο RC20 ούτε θα τροποποιηθεί το GeoPackage. Συνέχεια;',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            raise ValueError('Ακυρώθηκε η ανάκτηση.')
        added=[];renamed=[]
        try:
            for ly,name,is_new in plans:
                if is_new:
                    project.addMapLayer(ly);added.append(ly.id())
                    node=project.layerTreeRoot().findLayer(ly.id())
                    if node and name.startswith(('KORYFES_','DGMDY_VERTICES_DD','DGMDY_VERTEX_REGISTRY')):node.setItemVisibilityChecked(False)
                elif ly.name()!=name:renamed.append((ly,ly.name()));ly.setName(name)
            active=self._active_rc20()
            if active[3].lstrip('_').lower()!=code.lower():raise ValueError('Ασυμφωνία ανακτημένης έκδοσης.')
        except Exception:
            for id_ in reversed(added):project.removeMapLayer(id_)
            for ly,old in renamed:ly.setName(old)
            raise
        self._message('Ανακτήθηκαν οι πηγές '+code+'. Ελέγξτε τον συμβολισμό και αποθηκεύστε το έργο.')

    def previous_step(self):
        if self.step>0:self.step-=1;self._render_step()

    def next_step(self):
        if self.step==0:
            if not self._check_root():return
            case=self._case_name()
            if not case:
                self._message('Συμπλήρωσε όνομα υπόθεσης με γράμματα ή αριθμούς.');return
            self.case_dir=self._root()/'10_app_logs'/'cases'/case
            self.case_dir.mkdir(parents=True,exist_ok=True)
        elif self.step==1:
            if not self._correct_layers():
                self._message('Πρέπει πρώτα να φορτώσεις το επιλεγμένο ΚΑΕΚ και τον δασικό χάρτη.');return
        elif self.step==2:
            if not self.check_selection():return
        elif self.step==3:
            if not self.preflight():return
        elif self.step==4:
            if not self.run_completed:
                if QMessageBox.question(self,'Παράκαμψη δοκιμής',
                   'Δεν έγινε επιτυχής δοκιμαστική εκτέλεση σε αυτή τη συνεδρία. Να προχωρήσουμε μόνο για να δούμε τα πρότυπα;',
                   QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        elif self.step==6:
            if not self.final_ack.isChecked():
                self._message('Για την ολοκλήρωση επιβεβαίωσε τους χειροκίνητους ελέγχους.');return
            self._save_state(production_completed=True)
            report=self.dxf_report or {}
            status=report.get('overall','Δεν υπάρχει έκθεση DXF')
            counts=', '.join(f'{key}: {value}' for key,value in report.get('counts',{}).items())
            QMessageBox.information(self,'ΔΓΜΔΥ','Καταγράφηκε η ολοκλήρωση της εργασίας παραγωγής και συγκέντρωσης. '
                                    'Η τεχνική αξιολόγηση παραμένει χωριστή.\n'+status+('\n'+counts if counts else ''))
            return
        self.step+=1;self._render_step()

    def save_draft_and_close(self):
        self.final_ack.setChecked(False)
        self._save_state()
        self.reject()

    def _root(self):return Path(self.root_edit.text().strip())

    def _case_name(self):
        raw=self.case_edit.text().strip()
        return re.sub(r'[^A-Za-z0-9_-]','_',raw)[:80].strip('_')

    def install_resources(self):
        from .release_support import provision
        try:
            if not self.root_edit.text().strip():raise ValueError('Επιλέξτε φάκελο DGMDY_PORTABLE.')
            if QMessageBox.question(self,'Ετοιμότητα','Να δημιουργηθούν οι απαραίτητοι φάκελοι και να αντιγραφούν μόνο τα βοηθητικά αρχεία που λείπουν;',QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
            added=provision(self._root(),Path(__file__).parent)
            self._message('Προστέθηκαν: '+str(added)+'\nΤα υφιστάμενα αρχεία δεν αντικαταστάθηκαν.')
            data=self._root()/'02_data'
            if not any(data.glob('WORK_KAEK*.gpkg')) and not (data/'Periferia_Voriou_Egaiou_20251125.shp').is_file():
                self._message('Λείπει αρχείο ΚΑΕΚ: '+str(data/'WORK_KAEK*.gpkg')+' (ΕΓΣΑ87, πεδίο KAEK). Μπορείτε να το προσθέσετε στο Βήμα 02.')
            if self._check_root():self._message("Οι βασικοί φάκελοι και ο πυρήνας είναι διαθέσιμοι. Απαιτείται έλεγχος δεδομένων στο Βήμα 04.")
        except Exception as exc:self._message(str(exc))

    def configure_workspace(self):
        from .official_dxf import workspace_template
        from .service_resources import resolve_resource
        from zipfile import BadZipFile
        from xml.etree.ElementTree import ParseError
        dlg=QDialog(self)
        dlg.setWindowTitle('Αρχική παραμετροποίηση DGMDY_PORTABLE')
        form=QVBoxLayout(dlg)
        info=QLabel('Χρησιμοποιήστε το εγκεκριμένο SVG και το πλήρες υπηρεσιακό ODT που παρέχει η Δασική Υπηρεσία. Το υπόδειγμα Πίνακα Α παρέχεται χωριστά από το Ελληνικό Κτηματολόγιο.')
        info.setWordWrap(True)
        form.addWidget(info)
        status=QLabel()
        status.setWordWrap(True)
        form.addWidget(status)
        def refresh():
            root=self._root()
            if root.name.casefold()!='dgmdy_portable' or not root.is_dir():
                status.setText('Επιλέξτε πρώτα τον φάκελο εργασίας στο Βήμα 01.')
                return
            lines=[]
            for name,check in (
                ('Εθνόσημο',lambda:resolve_resource(root,'emblem')),
                ('Διαβιβαστικό',lambda:resolve_resource(root,'odt')),
                ('Επίσημο DXF Πίνακα Α',lambda:workspace_template(root)),
            ):
                try:
                    check()
                    lines.append(name+' · έτοιμο')
                except (OSError,ValueError,BadZipFile,ParseError,KeyError):
                    lines.append(name+' · απαιτείται επιλογή έγκυρου αρχείου')
            status.setText('\n'.join(lines))
        def run(action):
            action()
            refresh()
        for label,action in (
            ('Έλεγχος ετοιμότητας / εγκατάσταση βοηθητικών αρχείων',self.install_resources),
            ('Επιλογή εθνοσήμου SVG και υπηρεσιακού ODT',self.configure_service_resources),
            ('Επιλογή επίσημου DXF Πίνακα Α',self.install_official_template),
            ('Τοπικές προεπιλογές υπηρεσίας και συντάκτη',self.edit_service_profile),
        ):
            button=QPushButton(label)
            button.clicked.connect(lambda _,action=action:run(action))
            form.addWidget(button)
        close=QPushButton('Κλείσιμο')
        close.clicked.connect(dlg.accept)
        form.addWidget(close)
        refresh()
        dlg.exec_()

    def configure_service_resources(self):
        from .service_resources import LABELS,install_resource,resolve_resource
        root=self._root()
        if root.name.lower()!='dgmdy_portable' or not root.is_dir():
            self._message('Επιλέξτε πρώτα τον φάκελο DGMDY_PORTABLE.')
            return
        from zipfile import BadZipFile
        from xml.etree.ElementTree import ParseError
        errors=(OSError,ValueError,BadZipFile,ParseError,KeyError)
        for kind,filters in (('emblem','SVG (*.svg)'),('odt','ODT (*.odt)')):
            try:
                resolve_resource(root,kind)
                continue
            except errors as exc:
                self._message(str(exc))
            source,_=QFileDialog.getOpenFileName(self,'Επιλογή '+LABELS[kind],str(root),filters)
            if source:
                try:
                    install_resource(root,kind,source)
                except errors as exc:
                    self._message(str(exc))
                    continue
                self._message('Αποθηκεύτηκε για επόμενες χρήσεις: '+LABELS[kind])

    def _check_root(self):
        root=self._root()
        required=('01_project','02_data','03_scripts','04_layouts','05_exports','06_docs','09_instructions')
        problems=[]
        if root.name.lower()!='dgmdy_portable' or not root.is_dir():
            problems.append('Επιλέξτε τον φάκελο DGMDY_PORTABLE (όχι το ZIP).')
        else:
            for f in required:
                if not (root/f).is_dir():problems.append('Λείπει ο φάκελος '+f)
            if not (Path(__file__).parent/'engine'/SCRIPT_REL.name).is_file():problems.append('Λείπει ο ενσωματωμένος πυρήνας RC20.')
            if not ((root/'02_data'/'33_2_dx_mk_new_g.shp').is_file() or (root/'02_data'/'DASIKOS_XARTIS.gpkg').is_file()):problems.append('Λείπει ο Δασικός Χάρτης: '+str(root/'02_data'/'DASIKOS_XARTIS.gpkg')+' (ΕΓΣΑ87, KATHGORDX και DKA/DKAMK).')
            if not os.access(str(root),os.W_OK):problems.append('Ο φάκελος δεν επιτρέπει εγγραφή.')
        if problems:
            self._message('\n'.join(problems));return False
        QSettings().setValue(ROOT_KEY,str(root))
        return True

    def pick_root(self):
        folder=QFileDialog.getExistingDirectory(self,'Επιλογή DGMDY_PORTABLE ή γονικού φακέλου',str(self._root() if self._root().exists() else Path.home()))
        if not folder:
            return
        selected=Path(folder)
        root=selected if selected.name.casefold()=='dgmdy_portable' else selected/'DGMDY_PORTABLE'
        try:
            root.mkdir(exist_ok=True)
        except OSError as exc:
            self._message('Αδυναμία δημιουργίας του DGMDY_PORTABLE: '+str(exc))
            return
        self.root_edit.setText(str(root))
        self.refresh_data()
        self._save_state()

    def refresh_data(self):
        self.data_combo.clear()
        root=self._root()
        for p in ([root/'02_data'/'Periferia_Voriou_Egaiou_20251125.shp'] if (root/'02_data'/'Periferia_Voriou_Egaiou_20251125.shp').is_file() else []) + (sorted((root/'02_data').glob('WORK_KAEK*.gpkg')) if root.is_dir() else []):
            self.data_combo.addItem(p.name,str(p))
        self.data_note.setText(f'Διαθέσιμα αρχεία ΚΑΕΚ: {self.data_combo.count()}. Επίλεξε 1–20 ΚΑΕΚ. Χρησιμοποίησε το τοπικό WORK_KAEK*.gpkg και τον αντίστοιχο δασικό χάρτη (DASIKOS_XARTIS.gpkg).')

    def add_kaek_file(self):
        """Import a multiparcel GPKG into the portable data folder without editing its source."""
        if not self._check_root():return
        filename,_=QFileDialog.getOpenFileName(
            self, 'Επιλογή GeoPackage ΚΑΕΚ με πολλά γεωτεμάχια',
            str(Path.home()), 'GeoPackage (*.gpkg)')
        if not filename:return
        source=Path(filename)
        from .kaek_import import validated_kaek_layer
        try:validated_kaek_layer(source)
        except ValueError as exc:self._message(str(exc));return
        target_dir=self._root()/'02_data'
        target_name=source.name if source.stem.upper().startswith('WORK_KAEK') else 'WORK_KAEK_'+source.name
        destination=target_dir/target_name
        try:
            if source.resolve()!=destination.resolve():
                if destination.exists():
                    self._message('Υπάρχει ήδη αρχείο με αυτό το όνομα: '+str(destination)+' — δεν θα αντικατασταθεί.');return
                import shutil
                shutil.copy2(str(source),str(destination))
            self.refresh_data()
            idx=self.data_combo.findData(str(destination))
            if idx>=0:self.data_combo.setCurrentIndex(idx)
            self._message('Το GeoPackage προστέθηκε στο φορητό πακέτο. Θα επιλέξεις 1–20 ΚΑΕΚ από τον χάρτη, όχι όλα τα γεωτεμάχια.')
        except Exception:
            self._message(traceback.format_exc())

    def load_clean_project(self):
        if not self._check_root():return
        selected=self.data_combo.currentData()
        if not selected:
            self._message('Δεν υπάρχουν αρχεία ΚΑΕΚ στο πακέτο.');return
        # Guard user edits; do not overwrite/open original QGIS projects.
        if QMessageBox.question(self,'Νέο έργο',
           'Θα δημιουργηθεί καθαρό έργο QGIS με τον Δασικό Χάρτη και το επιλεγμένο ΚΑΕΚ. Το τρέχον έργο θα κλείσει. Αποθήκευσέ το πρώτα αν έχει αλλαγές. Συνέχεια;',
           QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        root=self._root()
        project=QgsProject.instance()
        from .kaek_import import validated_kaek_layer
        try:work=validated_kaek_layer(selected)
        except ValueError as exc:self._message(str(exc));return
        forest_shp=root/'02_data'/'33_2_dx_mk_new_g.shp'
        forest_gpkg=root/'02_data'/'DASIKOS_XARTIS.gpkg'
        forest_source=(str(forest_shp) if not forest_gpkg.is_file() and forest_shp.is_file()
                       else str(forest_gpkg)+'|layername=DASIKOS_XARTIS_2026')
        forest=QgsVectorLayer(forest_source,'DASIKOS_XARTIS_2026','ogr')
        if not work.isValid() or not forest.isValid():
            self._message('Αποτυχία φόρτωσης. Έλεγχος αρχείων GeoPackage και επιπέδων. Το DASIKOS_XARTIS.gpkg πρέπει να περιέχει επίπεδο DASIKOS_XARTIS_2026.')
            return
        self._forest_encoding(forest)
        project.clear()
        project.addMapLayer(forest)
        project.addMapLayer(work)
        self.loaded_work_id=work.id()
        self.loaded_forest_id=forest.id()
        try:
            project.setCrs(work.crs())
            self.iface.mapCanvas().setExtent(work.extent());self.iface.mapCanvas().refresh()
            case=self._case_name() or 'DOKIMI'
            folder=root/'01_project'/'wizard_projects'
            folder.mkdir(parents=True,exist_ok=True)
            stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
            path=folder/(case+'_'+stamp+'.qgz')
            project.setFileName(str(path))
            if not project.write():
                self._message('Τα layers φορτώθηκαν, αλλά δεν αποθηκεύτηκε το έργο QGIS.');return
            self._message('Δημιουργήθηκε ΝΕΟ έργο: '+str(path)+'\nΠλήθος γεωτεμαχίων WORK_KAEK: '+str(work.featureCount()))
            self.passed_preflight=False
            self._save_state()
        except Exception:
            self._message(traceback.format_exc())

    def _layers(self):
        layers=QgsProject.instance().mapLayers().values()
        works=[l for l in layers if l.name().lower().startswith('work_kaek')]
        forests=[l for l in layers if 'dasikos_xartis' in l.name().lower()]
        return works,forests

    def _correct_layers(self):
        works,forests=self._layers()
        return len(works)==1 and len(forests)==1 and works[0].isValid() and forests[0].isValid()

    def _selection(self):
        works,_=self._layers()
        if len(works)!=1 or not works[0].isValid():return None,[]
        work=works[0]
        feats=list(work.selectedFeatures())
        if not feats and work.featureCount()==1:feats=list(work.getFeatures())
        return work,feats

    def activate_selection(self):
        works,_=self._layers()
        if len(works)!=1:
            self._message('Φόρτωσε πρώτα ακριβώς ένα επίπεδο WORK_KAEK.');return
        self.iface.setActiveLayer(works[0])
        self.iface.actionSelect().trigger()
        self._message('Το εργαλείο επιλογής ενεργοποιήθηκε στο QGIS. Επίλεξε ΚΑΕΚ και επέστρεψε στον οδηγό.')

    def select_kaek_by_numbers(self):
        """Resolve up to 20 exact KAEK strings in the current WORK_KAEK layer.

        Works with the full regional shapefile; never alters original data.
        All-or-nothing: no partial selection if one or more KAEK are absent.
        """
        work, _ = self._selection()
        if work is None or not work.isValid():
            self._message('Δεν βρέθηκε φορτωμένο επίπεδο WORK_KAEK. Επέστρεψε στο Βήμα 2 και πάτησε «Φόρτωση καθαρού έργου».')
            return
        raw=self.kaek_input.toPlainText().strip()
        if not raw:
            self._message('Συμπλήρωσε έναν ή περισσότερους αριθμούς ΚΑΕΚ.')
            return
        identifiers=re.split(r'[,;\s]+',raw)
        identifiers=[v.strip() for v in identifiers if v.strip()]
        invalid=[v for v in identifiers if not v.isascii() or not v.isdecimal() or len(v)!=12]
        if invalid:
            self._message('Οι αριθμοί ΚΑΕΚ πρέπει να έχουν 12 ψηφία, χωρίς γράμματα ή σημεία: '+', '.join(invalid[:6]))
            return
        if len(identifiers)!=len(set(identifiers)):
            self._message('Η λίστα έχει διπλότυπους αριθμούς ΚΑΕΚ. Αφαίρεσέ τους και δοκίμασε ξανά.')
            return
        if not 1<=len(identifiers)<=MAX_SELECTED_KAEK:
            self._message(f'Επιτρέπονται 1–{MAX_SELECTED_KAEK} ΚΑΕΚ (δόθηκαν {len(identifiers)}).')
            return
        field=next((f for f in ('KAEK','kaek','ΚΑΕΚ') if f in work.fields().names()),None)
        if field is None:
            self._message('Το επίπεδο WORK_KAEK δεν περιέχει πεδίο KAEK.')
            return
        # Exact match on a quoted field, string literals already validated as digits.
        escaped_field='"'+field.replace('"','""')+'"'
        expr=escaped_field+' IN ('+','.join("'"+v+"'" for v in identifiers)+')'
        found={k:[] for k in identifiers}
        try:
            request=QgsFeatureRequest().setFilterExpression(expr)
            for feature in work.getFeatures(request):
                code=feature[field]
                if isinstance(code,str) and code in found:found[code].append(feature)
        except Exception as exc:
            self._message('Αποτυχία αναζήτησης ΚΑΕΚ: '+str(exc));return
        missing=[v for v,ids in found.items() if not ids]
        repeated=[v for v,ids in found.items() if len(ids)>1]
        if missing or repeated:
            detail=[]
            if missing:detail.append('ΔΕΝ ΒΡΕΘΗΚΑΝ: '+', '.join(missing))
            if repeated:detail.append('ΠΟΛΛΑΠΛΕΣ ΕΓΓΡΑΦΕΣ (χρειάζεται έλεγχος): '+', '.join(repeated))
            self.selection_info.setPlainText('Η επιλογή ΔΕΝ εφαρμόστηκε.\n'+'\n'.join(detail))
            self._message('Η λίστα ΚΑΕΚ χρειάζεται διόρθωση. Δεν έγινε μερική επιλογή.')
            return
        chosen=[found[k][0] for k in identifiers]
        try:selected_parcels(work,chosen)
        except ValueError as exc:self._message(str(exc));return
        ids=[feature.id() for feature in chosen]
        work.selectByIds(ids)
        self.passed_preflight=False
        self.run_completed=False
        self.dxf_report=None
        self.latest_dxf=None
        self.dxf_status.setText('Απαιτείται νέος έλεγχος μετά την αλλαγή επιλογής.')
        self.dxf_results.clear()
        self.iface.setActiveLayer(work)
        try:
            self.iface.mapCanvas().zoomToSelected(work)
            self.iface.mapCanvas().refresh()
        except Exception:
            pass
        self.check_selection()
        self._message(f'Επιλέχθηκαν {len(ids)} ΚΑΕΚ από το επίπεδο {work.name()}.')
        self._save_state()

    def clear_kaek_selection(self):
        """Clear typed KAEKs AND selection in QGIS, without editing source data."""
        self.kaek_input.clear()
        works, _ = self._layers()
        cleared = 0
        for layer in works:
            if layer.isValid():
                cleared += layer.selectedFeatureCount()
                layer.removeSelection()
        self.selection_info.setPlainText(
            'Πλήθος επιλεγμένων: 0 / 20\nΚΑΕΚ: —\n'
            'ΠΡΟΒΛΗΜΑ: Επίλεξε 1 έως 20 ΚΑΕΚ για να συνεχίσεις.'
        )
        self.passed_preflight = False
        self.run_completed = False
        self.dxf_report = None
        self.latest_dxf = None
        self.imported_layouts = []
        self.dxf_status.setText("Η προηγούμενη αναφορά ακυρώθηκε λόγω αλλαγής ΚΑΕΚ.")
        self.dxf_results.clear()
        self.execution_info.setText('Η προηγούμενη επιλογή ακυρώθηκε. Απαιτείται νέα εκτέλεση.')
        self.preflight_info.clear()
        self.iface.mapCanvas().refresh()
        self._message(f'Καθαρίστηκε η λίστα και αποεπιλέχθηκαν {cleared} ΚΑΕΚ από τον χάρτη.')
        self._save_state()

    def check_selection(self):
        work,feats=self._selection()
        issues=[]
        if work is None:issues.append('Δεν βρέθηκε μοναδικό επίπεδο WORK_KAEK.')
        if not (1<=len(feats)<=MAX_SELECTED_KAEK):issues.append('Επίλεξε 1 έως 20 ΚΑΕΚ (τώρα: '+str(len(feats))+').')
        values=[]
        if work is not None:
            try:values=list(selected_parcels(work,feats))
            except ValueError as exc:issues.append(str(exc))
        self.selection_info.setPlainText('Πλήθος επιλεγμένων: '+str(len(feats))+' / '+str(MAX_SELECTED_KAEK)+'\nΚΑΕΚ: '+(', '.join(values) if values else '—')+'\n'+('\n'.join('ΠΡΟΒΛΗΜΑ: '+x for x in issues) if issues else 'ΕΠΙΤΥΧΙΑ — επιτρέπεται συνέχεια'))
        if issues:self._message('Η επιλογή δεν είναι έτοιμη. '+', '.join(issues))
        return not issues

    def _forest_encoding(self, forest):
        # The supplied forest shapefile is confirmed Windows-1253. Never change the DBF.
        if Path(forest.source().split('|')[0]).name.lower()=='33_2_dx_mk_new_g.shp':
            forest.setProviderEncoding('Windows-1253')
            forest.triggerRepaint()

    def preflight(self):
        issues=[]
        if not self._check_root():issues.append('Λανθασμένος φάκελος εφαρμογής.')
        if not Qgis.QGIS_VERSION.startswith('3.44.'):
            issues.append('Η έκδοση δοκιμής απαιτεί QGIS 3.44.x, βρέθηκε '+Qgis.QGIS_VERSION)
        project=QgsProject.instance()
        filename=project.fileName()
        if not filename or self._root() not in Path(filename).parents:
            issues.append('Αποθήκευσε έργο QGIS μέσα στο DGMDY_PORTABLE. Χρησιμοποίησε «Φόρτωση καθαρού έργου».')
        works,forests=self._layers()
        if len(works)!=1:issues.append('Απαιτείται ακριβώς ένα layer WORK_KAEK (βρέθηκαν '+str(len(works))+').')
        if len(forests)!=1:issues.append('Απαιτείται ακριβώς ένα layer DASIKOS_XARTIS (βρέθηκαν '+str(len(forests))+').')
        for layer in works+forests:
            if not layer.isValid():issues.append('Μη έγκυρο επίπεδο: '+layer.name());continue
            if layer.crs().authid()!='EPSG:2100':issues.append('Το '+layer.name()+' δεν έχει EPSG:2100.')
        if forests and forests[0].isValid() and forests[0].geometryType()!=QgsWkbTypes.PolygonGeometry:
            issues.append('Απαιτείται πολυγωνικό επίπεδο δασικού χάρτη.')
        if works and works[0].isValid():
            w=works[0]
            if not any(c in w.fields().names() for c in ('KAEK','kaek','ΚΑΕΚ')):issues.append('Λείπει το πεδίο ΚΑΕΚ.')
        if forests and forests[0].isValid() and 'KATHGORDX' not in forests[0].fields().names():
            issues.append('Λείπει το πεδίο KATHGORDX στον Δασικό Χάρτη.')
        dka_field=None
        if forests and forests[0].isValid():
            field_names={n.lower():n for n in forests[0].fields().names()}
            dka_field=field_names.get('dkamk') or field_names.get('dka')
            if not dka_field:issues.append('Λείπει πεδίο DKA ή DKAMK στον Δασικό Χάρτη.')
        work,feats=self._selection()
        if not (1<=len(feats)<=MAX_SELECTED_KAEK):issues.append('Απαιτείται επιλογή 1–20 ΚΑΕΚ.')
        if work is not None:
            try:selected_parcels(work,feats)
            except ValueError as exc:issues.append(str(exc))
        if not issues:
            try:
                forest=forests[0]
                self._forest_encoding(forest)
                categories=set();intersecting_categories=set();bad_codes=set()
                for feat in feats:
                    geom=feat.geometry()
                    req=QgsFeatureRequest().setFilterRect(geom.boundingBox())
                    for f in forest.getFeatures(req):
                        form=str(f['KATHGORDX']).strip()
                        categories.add(form)
                        other=f.geometry()
                        if other.isEmpty() or not geom.intersects(other):continue
                        intersection=geom.intersection(other)
                        if intersection.lastError():raise ValueError('Αποτυχία δασικής τομής στην εγγραφή '+str(f.id()))
                        if intersection.area()<=0:continue
                        intersecting_categories.add(form)
                        if form in CLAIMED_FOREST_FORMS and not re.fullmatch(r'[0-9]{15}',str(f[dka_field]).strip()):
                            bad_codes.add(f.id())
                if bad_codes:issues.append('Μη έγκυροι DKA/DKAMK (απαιτούνται 15 ψηφία για το υφιστάμενο ODT) σε '+str(len(bad_codes))+' τέμνοντα δασικά πολύγωνα διεκδικούμενων μορφών. Επιβεβαιώστε τους πραγματικούς κωδικούς στην υπηρεσιακή πηγή.')
                invalid={v for v in intersecting_categories if not re.fullmatch(r'[Α-Ω]{2}',v)}
                if invalid:issues.append('Μη αναγνωρίσιμες μορφές Δασικού Χάρτη: '+repr(sorted(invalid)))
                self._message('Κωδικοποίηση Δασικού Χάρτη: '+forest.dataProvider().encoding()+' | Μορφές BBOX (όχι αναγκαστικά πραγματικές τομές): '+', '.join(sorted(categories)))
            except Exception as exc:issues.append('Έλεγχος κωδικοποίησης: '+str(exc))
        self.passed_preflight=not issues
        self.preflight_info.setPlainText('ΠΡΟΕΛΕΓΧΟΣ: '+('ΕΠΙΤΥΧΙΑ' if not issues else 'ΕΚΚΡΕΜΟΤΗΤΕΣ')+'\n'+('\n'.join('• '+p for p in issues) if issues else 'ΚΑΕΚ, δασικός χάρτης, πεδία και EPSG:2100: OK.\nΑυτό ΔΕΝ εγγυάται σωστό DXF.'))
        self._save_state()
        return self.passed_preflight

    def install_official_template(self):
        from .official_dxf import TEMPLATE_URL,install_workspace_template
        try:
            root=self._root()
            if not self.root_edit.text().strip() or not root.is_dir():
                raise ValueError('Επιλέξτε πρώτα τον φάκελο DGMDY_PORTABLE στο Βήμα 01.')
            box=QMessageBox(QMessageBox.Information,'Επίσημο DXF Πίνακα Α',
                'Λήψη του υποδείγματος γραμμογράφησης από το <a href="'+TEMPLATE_URL+
                '">Ελληνικό Κτηματολόγιο</a>. Έπειτα επιλέξτε το αποθηκευμένο αρχείο DXF.',
                QMessageBox.Ok|QMessageBox.Cancel,self)
            box.setTextFormat(Qt.RichText)
            box.setTextInteractionFlags(Qt.TextBrowserInteraction)
            for label in box.findChildren(QLabel):
                label.setOpenExternalLinks(True)
            if box.exec()!=QMessageBox.Ok:
                return
            source,_=QFileDialog.getOpenFileName(self,'Επιλογή επίσημου DXF Πίνακα Α',str(root),'DXF (*.dxf)')
            if source:
                target=install_workspace_template(root,source)
                self._message('Το επίσημο DXF επαληθεύτηκε και αποθηκεύτηκε για χρήση εκτός σύνδεσης: '+str(target))
        except (OSError,ValueError) as exc:
            self._message(str(exc))

    def execute(self):
        if not self.preflight():
            self._message('Δεν επιτρέπεται εκτέλεση: αποτυχία προελέγχου.');return
        if not self.test_ack.isChecked():
            self._message('Επίλεξε πρώτα την επιβεβαίωση δοκιμαστικής λειτουργίας.');return
        from .official_dxf import workspace_template
        from .service_resources import resolve_resource
        try:
            template=workspace_template(self._root())
            resolve_resource(self._root(),'emblem')
        except (OSError,ValueError) as exc:
            self._message(str(exc))
            return
        if QMessageBox.question(self,'Επιβεβαίωση δοκιμής',
              'Ο πυρήνας RC20 δεν έχει επαληθευθεί σε QGIS 3.44.15. Θα δημιουργήσει αρχεία στο 05_exports. Συνέχεια;',
              QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        root=self._root();script=Path(__file__).parent/"engine"/SCRIPT_REL.name
        self.run_completed=False;self.dxf_report=None;self.latest_dxf=None
        logdir=root/'10_app_logs';logdir.mkdir(parents=True,exist_ok=True)
        logpath=logdir/('wizard_run_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.txt')
        oldcwd=Path.cwd()
        try:
            previous_group=self._active_rc20()[3]
        except ValueError:
            previous_group=None
        try:
            os.chdir(str(root))
            from .unified_vertices import apply_qgis,verify_export
            from .technical_review import apply_initial_kyrosh, QgisReviewGeometry
            from .rc20_loader import run_rc20
            initial={}
            variables=self._variable_file()
            if variables.is_file():
                initial=self._load_case_variables()
            selected=self._selected_kaek_geometry()
            decision=initial.get('ratification','').strip()
            if (not initial.get('service_confirmed')
                    or initial.get('ratification_confirmed') is not True
                    or initial.get('case') not in (self._case_name(),self.case_edit.text().strip())
                    or set(re.findall(r'[0-9]{12}',initial.get('kaek','')))!=set(selected)
                    or not re.search(r'[0-9]',decision)):
                decision=''
            hook=partial(apply_initial_kyrosh,template=template,decision=decision,
                         kaeks=tuple(selected),geometry=QgisReviewGeometry)
            run_rc20(hook,apply_qgis,verify_export)
            self.run_completed=True  # ONLY indicates script returned; not verified outputs
            self.dxf_report=None
            self.latest_dxf=None
            self.dxf_status.setText('Ο πυρήνας επέστρεψε. Απαιτείται ανεξάρτητος έλεγχος παραγόμενου DXF.')
            self.dxf_results.clear()
            self.execution_info.setText('Ολοκληρώθηκε η κλήση του δοκιμαστικού RC20. Έλεγξε αρχεία/ιστορικό. ΟΧΙ πιστοποίηση DXF.')
            logpath.write_text('Script: '+str(script)+'\n'+'status=SCRIPT_RETURNED\n',encoding='utf8')
            self._message('Ο κώδικας επέστρεψε χωρίς Python exception. Έλεγξε παραδοτέα και τα logs του RC20.')
            try:
                _,_,_,group,kaeks,_=self._active_rc20()
                if group!=previous_group:
                    from .active_dxf import activate
                    from .case_archive import digest
                    from .dgmdy_dxf_validator import _entities,_read_pairs,_single
                    base=self._case_dxf(group.lstrip('_'),base_only=True)
                    if base is not None:
                        identity=digest(base)
                        actual={_single(e,1,'') for e in _entities(_read_pairs(base))
                                if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
                        if actual==set(kaeks):
                            activate(root,self._case_name(),base,base,
                                     {'source_sha256':identity,'candidate_sha256':identity})
                            self._refresh_active_dxf_report(base,kaeks)
            except (OSError,ValueError):
                self._log_case_error('ACTIVE_DXF_ERROR',traceback.format_exc())
        except Exception:
            detail=traceback.format_exc()
            logpath.write_text(detail,encoding='utf8')
            self.execution_info.setText('ΣΦΑΛΜΑ — δες το ιστορικό '+str(logpath))
            self._message(detail)
        finally:
            os.chdir(str(oldcwd))
            self._save_state()

    def test_official_template(self):
        """Create a separate comparison file; no changes to source or active case."""
        from .official_dxf import apply_template,workspace_template
        from .dgmdy_dxf_validator import run_validation,save_report
        from .release_support import atomic_json
        try:
            template=workspace_template(self._root())
            file,_=QFileDialog.getOpenFileName(self,'Επιλέξτε υπάρχον δοκιμαστικό DXF',str(self._root()/'05_exports'),'DXF (*.dxf)')
            if not file:return
            source=Path(file)
            if QMessageBox.question(self,'Δοκιμή γραμμογράφησης','Θα δημιουργηθεί ανεξάρτητο αντίγραφο με την επίσημη γραμμογράφηση. Δεν θα αλλάξουν οι γεωμετρίες ή οι ετικέτες. Δεν είναι νέα υποβολή. Συνέχεια;',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            base=self._root()/'05_exports'/'TEMPLATE_TEST'/source.stem
            for n in range(1,1000):
                folder=base/f'test{n:03d}'
                try:folder.mkdir(parents=True,exist_ok=False);break
                except FileExistsError:continue
            else:raise ValueError('Εξαντλήθηκαν οι εκδόσεις δοκιμής.')
            dest=folder/source.name
            report=apply_template(source,dest,template=template)
            atomic_json(folder/'TEMPLATE_REPORT.json',report)
            checked=run_validation(dest,workspace_root=self._root())
            save_report(checked,folder)
            self.dxf_results.setPlainText('ΔΟΚΙΜΗ ΓΡΑΜΜΟΓΡΑΦΗΣΗΣ — ΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ\n'+str(dest)+'\n'+json.dumps(report,ensure_ascii=False,indent=2)+'\n'+json.dumps(checked['counts'],ensure_ascii=False))
            self._message('Δημιουργήθηκε χωριστό DXF: '+str(dest))
        except Exception as exc:self._message('Δοκιμή προτύπου: '+str(exc))

    def _selected_kaek_geometry(self):
        work, features = self._selection()
        if len(features)>MAX_SELECTED_KAEK:raise ValueError('Επιτρέπονται έως 20 επιλεγμένα ΚΑΕΚ.')
        return selected_parcels(work,features)

    def validate_dxf(self, latest=False):
        from .dgmdy_dxf_validator import run_validation, save_report
        root=self._root()
        if not self._check_root():return
        export_root=root/'05_exports'/'PARADOTEA'
        try:selected=self._selected_kaek_geometry()
        except ValueError as exc:self._message(str(exc));return
        expected=list(selected.keys())
        if not expected:
            self._message('Απαιτείται προηγουμένως επιλογή ΚΑΕΚ από το Βήμα 3.');return
        if latest:
            from .eco_registry import is_archive_copy
            try:
                _,_,_,group,_,_=self._active_rc20()
            except ValueError:
                group=None
            if group:
                try:
                    active=self._case_dxf(group.lstrip('_'))
                except ValueError as exc:
                    self._message(str(exc));return
                candidates=[active] if active else []
            else:
                candidates=sorted((p for p in export_root.rglob('*.dxf') if not is_archive_copy(p)),key=lambda p:p.stat().st_mtime,reverse=True) if export_root.is_dir() else []
            # Never silently take a different case, identify by nNN and 6-digit suffix.
            if not candidates:
                self._message('Δεν βρέθηκε DXF στα PARADOTEA.');return
            hint='n{:02d}v'.format(len(expected)) if len(expected)>1 else None
            candidates=[p for p in candidates if (hint is None or hint in p.stem.lower())]
            if not candidates:
                self._message('Δεν εντοπίστηκε DXF με πλήθος ΚΑΕΚ ίσο με την τρέχουσα επιλογή. Χρησιμοποίησε «Επιλογή DXF».');return
            file=str(candidates[0])
            if QMessageBox.question(self,'Επιβεβαίωση DXF',
                'Θέλεις να ελέγξεις αυτό το DXF;\n'+file+'\n\nΕπιβεβαίωσε ότι ανήκει στην τρέχουσα υπόθεση.',
                QMessageBox.Yes|QMessageBox.No)!=QMessageBox.Yes:return
        else:
            file,_=QFileDialog.getOpenFileName(self,'Επιλογή DXF προς έλεγχο',str(export_root if export_root.exists() else root),'DXF (*.dxf)')
            if not file:return
        try:
            report=run_validation(file,expected_kaek=expected,source_kaek_geometries=selected,workspace_root=root)
            report_dir=(self.case_dir or root/'10_app_logs'/'cases'/(self._case_name() or 'DOKIMI'))/'DXF_CHECKS'
            jp,tp=save_report(report,report_dir)
            self.dxf_report=report
            self.latest_dxf=str(file)
            counts=report['counts']
            self.dxf_status.setText(
                f'ΕΣΩΤΕΡΙΚΟΣ ΕΛΕΓΧΟΣ: {report["overall"]} | '
                f'PASS={counts.get("PASS",0)}, WARN={counts.get("WARN",0)}, '
                f'FAIL={counts.get("FAIL",0)}, ΔΕΝ ΕΠΑΛΗΘΕΥΤΗΚΕ={counts.get("NOT_VERIFIED",0)}. '
                'ΟΧΙ πιστοποίηση υποβολής.')
            self.dxf_results.setPlainText('\n'.join(
                f'[{c["status"]}] {c["code"]}: {c["detail"]}' for c in report['checks']))
            self._message('Αναφορά ελέγχου DXF: '+str(tp)+'\nΑναφορά JSON: '+str(jp))
        except Exception:
            self.dxf_report=None
            self.dxf_status.setText('Ο έλεγχος DXF απέτυχε. Δεν θεωρείται έγκυρο.')
            self._message(traceback.format_exc())

    def _layout_label(self, layout, text, x, y, w, h, font_size=8, strong=False):
        """Create a bounded, editable annotation; no guessed cadastral values."""
        obj=QgsLayoutItemLabel(layout)
        obj.setText(str(text))
        font=QFont('Arial',font_size)
        font.setBold(strong)
        obj.setFont(font)
        layout.addLayoutItem(obj)
        obj.attemptMove(QgsLayoutPoint(x,y))
        obj.attemptResize(QgsLayoutSize(w,h))
        return obj

    def _layout_dynamic_tables(self, layout, layers, name, result):
        """A2: identify REAL template tables by their immutable QPT UUIDs.

        Uses only RC20 sources. Neither the RC20 geometry/DXF nor the QPT files
        are modified. All table sources/fields/frame geometry must pass validation
        before a layout is accepted. NEVER fill a table with guessed values.
        """
        if name != '2':
            return
        from qgis.core import QgsLayoutItemAttributeTable

        # Verified against 04_layouts/YPODEIGMA_2_A1_BASE.qpt, 1000 x 594 mm.
        # These are multi-frame UUIDs, not incidental order in layout.multiFrames().
        assignments = {
            'e7d31804-c95f-4971-bf57-c4f426e88610': (
                'KORYFES_ARXIKOU_KAEK', ('TXT', 'X', 'Y'),
                [(549.634, 31.9488, 72, 252.06),
                 (627.398, 31.9488, 72, 166.955),
                 (627.398, 207.103, 72, 76.9063)]),
            '6836dd75-5c31-417c-91e8-af0ebe3f997c': (
                'KORYFES_DIEKDIKOUMENON', ('TXT', 'X', 'Y'),
                [(725.557,39.3491,79,170.91),
                 (725.557,227.514,79,32.193),
                 (905.939,32.4423,79,37.8466),
                 (905.939,87.584,79,40.268),
                 (814.205,38.5257,79,33.7542),
                 (814.205,91.2562,79,164.273)]),
            '4af72472-dfb4-4f60-8d94-0f61ceba83c6': (
                'DGMDY_PARTS_CORRECTION',
                ('TMHMA','MORFH','PERIGRAFH','EMVADON_TM','APO_KAEK'),
                [(540.18,310.204,450,109.3)]),
            '185504e6-0f8c-4545-84f8-be48c4ae57f2': (
                'DGMDY_AREA_BALANCE',
                ('AA','PERIGRAFH','KAEK_REF','EMVADON_PRIN','METAVOLI','EMVADON_META'),
                [(542.796,431.178,445,69.93)]),
        }
        obsolete_uuid = '40af5a96-9816-4f17-bc0e-7bed9208d285'
        def canonical_uuid(obj):
            for accessor in ('templateUuid','uuid'):
                method = getattr(obj,accessor,None)
                if method is not None:
                    try:
                        value=str(method()).strip('{}').lower()
                        if value in assignments or value==obsolete_uuid:
                            return value
                    except Exception:pass
            return ''

        tables=[obj for obj in layout.multiFrames()
                if isinstance(obj,QgsLayoutItemAttributeTable)]
        # QGIS 3.44 may regenerate multi-frame UUIDs while importing a QPT.
        # If neither uuid() nor templateUuid() matches, use a STRICT, unambiguous
        # two-part fingerprint: number of frames + position of first frame.
        # Never use multiFrame iteration order to bind cadastral data.
        template_fingerprints = {
            'e7d31804-c95f-4971-bf57-c4f426e88610': (3,549.634,31.9488),
            '6836dd75-5c31-417c-91e8-af0ebe3f997c': (6,725.557,39.3491),
            '4af72472-dfb4-4f60-8d94-0f61ceba83c6': (1,540.18,310.204),
            '185504e6-0f8c-4545-84f8-be48c4ae57f2': (1,542.796,431.178),
            '40af5a96-9816-4f17-bc0e-7bed9208d285': (1,561.06,31.95),
        }
        required=set(template_fingerprints)
        if len(tables)!=len(required):
            raise ValueError('Το Α2 έχει '+str(len(tables))+' Attribute Tables αντί για 5. '
                'Δεν έγινε αυτόματη ανάθεση δεδομένων.')
        by_uuid={}
        for tab in tables:
            uid=canonical_uuid(tab)
            if not uid:
                if tab.frameCount()<1:
                    raise ValueError('Α2: βρέθηκε πίνακας χωρίς πλαίσιο. Δεν έγινε ανάθεση δεδομένων.')
                first=tab.frame(0)
                pos=first.positionWithUnits()
                x,y=float(pos.x()),float(pos.y())
                # Tolerance is only for identifying untouched template positions,
                # NEVER for moving cadastral geometry or altering values.
                options=[key for key,(count,tx,ty) in template_fingerprints.items()
                    if count==tab.frameCount() and abs(x-tx)<1.0 and abs(y-ty)<1.0]
                if len(options)!=1:
                    raise ValueError('Α2: αδύνατη η ασφαλής αναγνώριση πίνακα '
                        f'(πλαίσια={tab.frameCount()}, θέση={x:.3f},{y:.3f}, '
                        f'αντιστοιχίες={len(options)}). Καμία αλλαγή σε δεδομένα.')
                uid=options[0]
                result.append('Α2: αναγνώριση πίνακα από σταθερή θέση προτύπου '
                              +uid[:8]+' (τα UUID άλλαξαν στην εισαγωγή QPT).')
            if uid in by_uuid:
                raise ValueError('Διπλή αντιστοίχιση πίνακα '+uid)
            by_uuid[uid]=tab
        if set(by_uuid)!=required:
            raise ValueError('Το Α2 δεν ταιριάζει με το ελεγμένο QPT: '
                +'λείπουν '+str(sorted(required-set(by_uuid)))
                +'; άγνωστα '+str(sorted(set(by_uuid)-required)))

        plans=[]
        for uid,(base,columns,geometries) in assignments.items():
            table=by_uuid[uid]
            source_candidates=[ly for ly in layers
                if ly.name().upper().startswith(base+'_')]
            if len(source_candidates)!=1:
                raise ValueError(base+': αναμένονται ακριβώς 1 πηγή RC20, βρέθηκαν '+str(len(source_candidates)))
            source=source_candidates[0]
            existing=set(source.fields().names())
            missing=[col for col in columns if col not in existing]
            if base=='DGMDY_PARTS_CORRECTION' and missing==['MORFH']:
                columns=tuple(col for col in columns if col!='MORFH')
                result.append('ΕΛΕΓΧΟΣ ΠΕΔΙΩΝ: DGMDY_PARTS_CORRECTION δεν διαθέτει MORFH. '
                              'Δεν δημιουργείται εικονική τιμή· εμφανίζονται μόνο τα πραγματικά πεδία.')
                missing=[]
            if missing:raise ValueError(base+': λείπουν πεδία '+', '.join(missing))
            n=source.featureCount()
            if n<=0:raise ValueError(base+': μηδενικές εγγραφές')
            if table.frameCount()!=len(geometries):
                raise ValueError(base+': αναμενόμενα '+str(len(geometries))
                    +' πλαίσια, βρέθηκαν '+str(table.frameCount()))
            # Conservative estimate only: layout row heights depend on font, text wrapping,
            # borders and renderer. Never silently assert full pagination from this check.
            capacity=sum(max(0,int((g[3]-9)/5.0)) for g in geometries)
            # The original A2 has space for around 92 rows of initial vertices.
            # Preserve every original frame, and continue long coordinate tables on
            # separate supplementary pages with TWO SIDE-BY-SIDE COLUMNS per source.
            # Do not redistribute cadastral records manually or alter RC20 layers.
            extra_count=0
            if n>capacity:
                if base not in ('KORYFES_ARXIKOU_KAEK','KORYFES_DIEKDIKOUMENON'):
                    raise ValueError(base+': '+str(n)+' γραμμές, χωρητικότητα '
                        +str(capacity)+'. Ο βοηθητικός πίνακας δεν χωρά. Χωρίς ελλιπές προσχέδιο.')
                # 490mm frame at a conservative 7mm/row; never reduce text size.
                extra_capacity=int((490-16)/7.0)
                extra_count=math.ceil((n-capacity)/extra_capacity)
                if extra_count>16:
                    raise ValueError(base+': απαιτούνται πάρα πολλές συμπληρωματικές σελίδες. '
                                     'Χρειάζεται ξεχωριστό τεύχος συντεταγμένων.')
                result.append(base+': '+str(n)+' σειρές > '+str(capacity)+
                    ' στο βασικό Α2. Θα προστεθούν '+str(extra_count)+
                    ' πλαίσια σε συμπληρωματική/ές σελίδα/ες.')
            plans.append((table,base,columns,geometries,source,n,capacity,extra_count))
        # One horizontal sheet: never paginate vertically or move legal/agency blocks.
        # Extras are arranged left-to-right in a dedicated strip beyond the 1000 mm
        # reference page, always at the same 594 mm sheet height.
        extras=sum(p[7] for p in plans)
        if extras:
            if layout.pageCollection().pageCount()!=1:
                raise ValueError('Α2: αναμενόταν ένα φύλλο αναφοράς. Δεν έγινε επέκταση.')
            original_page=layout.pageCollection().page(0)
            width=float(original_page.sizeWithUnits().width())
            height=float(original_page.sizeWithUnits().height())
            if abs(width-1000)>2 or abs(height-594)>2:
                raise ValueError('Μη αναμενόμενες διαστάσεις Α2: '+str(width)+' x '+str(height)+' mm.')
            # 190 mm table column, 12 mm gutter, 20 mm right margin.
            target_width=max(width,1020 + 202*extras + 20)
            if target_width>3000:
                raise ValueError('Απαιτούμενο μήκος '+str(target_width)+' mm: '
                    'υπερβαίνει το συντηρητικό εσωτερικό όριο 3000 mm. '
                    'Δεν κατασκευάστηκε ελλιπές διάγραμμα.')
            original_page.setPageSize(QgsLayoutSize(target_width,594))
            self._layout_label(layout,
                'ΠΡΟΣΧΕΔΙΟ — ΣΥΝΕΧΕΙΑ ΠΙΝΑΚΩΝ ΚΟΡΥΦΩΝ — ΕΛΕΓΧΟΣ ΠΛΗΡΟΤΗΤΑΣ ΑΠΑΙΤΕΙΤΑΙ',
                1020,14,min(target_width-1040,1000),17,10,True)
            result.append('Α2: οριζόντια επέκταση ΕΝΟΣ φύλλου σε '
                +str(round(target_width,1))+' × 594 mm, '+str(extras)+' πρόσθετα πλαίσια.')
        next_extra=0
        for table,base,columns,geometries,source,n,capacity,extra_count in plans:
            table.setVectorLayer(source)
            newcolumns=[]
            for field in columns:
                column=QgsLayoutTableColumn()
                column.setAttribute(field)
                column.setHeading('Ψ' if field=='Y' else field)
                # Do not set widths for the wide auxiliary fields; their space is
                # negotiated by QGIS within the fixed frame rectangle.
                if base.startswith('KORYFES_'):
                    column.setWidth(12 if field=='TXT' else 25)
                newcolumns.append(column)
            table.setColumns(newcolumns)
            table.setDisplayOnlyVisibleFeatures(False)
            table.setFilterFeatures(False)
            table.setUniqueRowsOnly(False)
            table.setMaximumNumberOfFeatures(n)
            # Use existing positioned frames; prevent QGIS from creating stray frames.
            table.setResizeMode(QgsLayoutMultiFrame.UseExistingFrames)
            # Original QPT frames remain on the original page, unmoved except
            # for the previously audited positions and widths.
            for frame,(x,y,w,h) in zip(list(table.frames()),geometries):
                frame.attemptMove(QgsLayoutPoint(x,y), page=0)
                frame.attemptResize(QgsLayoutSize(w,h))
                frame.setVisibility(True)
            if extra_count:
                for index in range(extra_count):
                    x=1020+202*next_extra
                    next_extra+=1
                    new_frame=QgsLayoutFrame(layout,table)
                    layout.addLayoutItem(new_frame)
                    new_frame.attemptMove(QgsLayoutPoint(x,42), page=0)
                    new_frame.attemptResize(QgsLayoutSize(190,490))
                    table.addFrame(new_frame,False)
                    new_frame.setVisibility(True)
                result.append(base+': '+str(extra_count)+
                    ' πρόσθετα διαδοχικά πλαίσια στα δεξιά του ίδιου φύλλου.')
            table.refresh()
            result.append('Α2 '+base+': '+str(n)+' σειρές, '+str(table.frameCount())
                +' πλαίσια, θεωρητική χωρητικότητα '+str(capacity+extra_count*int((490-16)/7.0))
                +'. ΑΠΑΙΤΕΙΤΑΙ οπτικός έλεγχος όλων των γραμμών στο QGIS/PDF.')
        for frame in by_uuid[obsolete_uuid].frames():
            frame.setVisibility(False)
        result.append('Αποκρύφθηκε ο παλιός διπλός πίνακας (UUID 40af5a96).')

    def _variable_file(self):
        """Per-case storage, never a global Qt setting or another case's file."""
        import hashlib
        root=self._root()
        case_name=self.case_edit.text().strip()
        if not case_name or not re.fullmatch(r'[A-Za-z0-9_\-]{1,80}', case_name):
            raise ValueError('Δώστε ασφαλή κωδικό υπόθεσης (λατινικά, αριθμοί, _ ή -).')
        directory=root/'01_project'/'case_variables'
        directory.mkdir(parents=True,exist_ok=True)
        return directory/(case_name+'.json')

    def edit_service_profile(self):
        from .release_support import SERVICE_KEYS, validate_service
        settings=QSettings()
        key='DGMDYGeniki32/serviceProfile'
        try:
            profile=json.loads(str(settings.value(key,'{}')))
            if not isinstance(profile,dict):
                raise ValueError('Μη έγκυρο αποθηκευμένο προφίλ.')
        except ValueError as exc:
            self._message(str(exc))
            return
        labels=('Διεύθυνση Δασών','Επιθεώρηση','Τμήμα','Έδρα','Συντάκτης',
                'Ιδιότητα συντάκτη','ΑΜ ΤΕΕ','Προϊστάμενος','Ιδιότητα προϊσταμένου',
                'Προϊστάμενος Διεύθυνσης','Ιδιότητα προϊσταμένου Διεύθυνσης',
                'Διεύθυνση','Τηλέφωνο','Email υπηρεσίας','Συνήθης παραλήπτης')
        dlg=QDialog(self)
        dlg.setWindowTitle('Τοπικές προεπιλογές υπηρεσίας και συντάκτη')
        form=QFormLayout(dlg)
        fields={}
        for field,label in zip(SERVICE_KEYS,labels):
            fields[field]=QLineEdit(str(profile.get(field,'')))
            form.addRow(label,fields[field])
        save=QPushButton('Αποθήκευση προεπιλογών')
        form.addRow(save)
        def store():
            values={field:edit.text().strip() for field,edit in fields.items()}
            try:validate_service(values,True,require_ratification=False)
            except ValueError as exc:
                QMessageBox.warning(dlg,'Υπηρεσιακές προεπιλογές',str(exc))
                return
            settings.setValue(key,json.dumps(values,ensure_ascii=False))
            dlg.accept()
        save.clicked.connect(store)
        dlg.exec_()

    def edit_case_variables(self):
        """Collect typed values, do not mutate geometry, declarations or QPT."""
        from .release_support import SERVICE_KEYS, validate_service, atomic_json
        try:
            filepath=self._variable_file()
            data=json.loads(filepath.read_text(encoding='utf-8')) if filepath.exists() else {}
            profile=json.loads(str(QSettings().value('DGMDYGeniki32/serviceProfile','{}')))
            for key in SERVICE_KEYS:
                if key in profile:data.setdefault(key,profile[key])
        except Exception as exc:
            QMessageBox.warning(self,'Στοιχεία υπόθεσης',str(exc));return
        try:
            project,_,_,group,kaeks,_=self._active_rc20()
            dxf=self._case_dxf(group.lstrip('_'))
            code=dxf.stem if dxf else group.lstrip('_')
            if data.get('dossier','').casefold()!=code.casefold():
                data['submit_code']=''
            data['dossier']=code
            if not data.get('kaek'):data['kaek']=', '.join(kaeks)
            if not data.get('lawsuit'):
                from .release_support import rc20_lawsuit
                data['lawsuit']=rc20_lawsuit(project.layoutManager().layouts(),group)
        except ValueError:pass
        dlg=QDialog(self)
        dlg.setWindowTitle('Στοιχεία υπόθεσης — μόνο καταχώριση / έλεγχος')
        dlg.resize(720,800)
        outer=QVBoxLayout(dlg)
        info=QLabel('Κάθε τιμή είναι ανά υπόθεση. Ο γνωστός ΚΑΗΥ μπορεί να καταχωριστεί και σε προσχέδιο. Καταχωρίστε το στάδιο όταν είναι γνωστό.')
        info.setWordWrap(True);outer.addWidget(info)
        from qgis.PyQt.QtWidgets import QScrollArea
        scroll=QScrollArea(dlg);scroll.setWidgetResizable(True)
        fields=QWidget();form=QFormLayout(fields);scroll.setWidget(fields);outer.addWidget(scroll)
        keys=[('lawsuit','Αριθμός / ημερομηνία αγωγής'),('new_lawsuit','Νέα αγωγή (εάν υπάρχει)'),
              ('kaek','ΚΑΕΚ υπόθεσης (λίστα χωρισμένη με κόμμα)'),
              ('location','Περιοχή / θέση'),('tk','Τοπική Κοινότητα'),('de','Δημοτική Ενότητα'),
              ('date','Ημερομηνία σύνταξης (ΗΗ-ΜΜ-ΕΕΕΕ)'),
              ('submit_code','ΚΑΗΥ (προαιρετικός σε προσχέδιο)'),
              ('dossier','Κωδική ονομασία διαγράμματος'),
              ('author','Ονοματεπώνυμο συντάκτη'),
              ('capacity','Ιδιότητα / ειδικότητα συντάκτη'),('tee_number','ΑΜ ΤΕΕ (προαιρετικό)'),
              ('address','Ταχυδρομική διεύθυνση υπηρεσίας'),('phone','Τηλέφωνο υπηρεσίας'),
              ('email','Email υπηρεσίας'),('recipient','Συνήθης παραλήπτης'),
              ('municipality','Δήμος (γενική)'),
              ('service','Διεύθυνση Δασών'),('inspection','Επιθεώρηση'),('department','Τμήμα (εάν εφαρμόζεται)'),('seat','Έδρα'),('supervisor','Προϊστάμενος (εάν απαιτείται)'),('supervisor_role','Ιδιότητα προϊσταμένου'),('ratification','Απόφαση κύρωσης δασικού χάρτη'),('director','Προϊστάμενος Διεύθυνσης (εάν απαιτείται)'),('director_role','Ιδιότητα προϊσταμένου Διεύθυνσης')]
        form.addRow('Υπουργείο:',QLabel('Υπουργείο Περιβάλλοντος και Ενέργειας'))
        form.addRow('Γενική Γραμματεία:',QLabel('Γενική Γραμματεία Δασών'))
        edits={}
        for key,title in keys:
            field=QLineEdit(str(data.get(key,'')))
            if key=='service':field.setPlaceholderText('ΔΙΕΥΘΥΝΣΗ ΔΑΣΩΝ ……………')
            if key=='inspection':field.setPlaceholderText('ΕΠΙΘΕΩΡΗΣΗ ΕΦΑΡΜΟΓΗΣ ΔΑΣΙΚΗΣ ΠΟΛΙΤΙΚΗΣ ……………')
            form.addRow(title+':',field);edits[key]=field
        confirmed=QCheckBox("Επιβεβαιώνω τα υπηρεσιακά στοιχεία της υπόθεσης")
        form.addRow(confirmed)
        ratification_confirmed=QCheckBox('Επιβεβαιώνω την πραγματική απόφαση κύρωσης για τα ΚΑΕΚ της υπόθεσης')
        ratification_confirmed.setChecked(data.get('ratification_confirmed') is True)
        form.addRow(ratification_confirmed)
        for key in ('ratification','kaek'):
            edits[key].textChanged.connect(lambda _:ratification_confirmed.setChecked(False))
        edits['dossier'].textChanged.connect(lambda _:edits['submit_code'].clear())
        for field in edits.values():field.textChanged.connect(lambda _:confirmed.setChecked(False))
        state=QComboBox()
        state.addItem('Προσχέδιο — ΔΕΝ έχει υποβληθεί', 'draft')
        state.addItem('Έχει υποβληθεί — πληροφορία υπόθεσης', 'submitted')
        state.setCurrentIndex(max(0,state.findData(data.get('state','draft'))))
        form.addRow('Στάδιο διαγράμματος:',state)
        warning=QLabel('Δεν επιτρέπεται τελική δήλωση περί υποβολής/ελέγχου χωρίς πραγματικά αποδεικτικά. Η καταχώριση ΚΑΗΥ από μόνη της δεν πιστοποιεί αποδοχή.')
        warning.setWordWrap(True);outer.addWidget(warning)
        actions=QHBoxLayout();save=QPushButton('Αποθήκευση μεταβλητών');cancel=QPushButton('Άκυρο')
        actions.addWidget(save);actions.addWidget(cancel);outer.addLayout(actions)
        cancel.clicked.connect(dlg.reject)
        def do_save():
            values={key:field.text().strip() for key,field in edits.items()}
            values['state']=state.currentData()
            if values['kaek']:
                parts=[t.strip() for t in re.split(r'[,;\n]+',values['kaek']) if t.strip()]
                if not parts or any(not re.fullmatch(r'\d{12}',x) for x in parts) or len(set(parts))!=len(parts):
                    QMessageBox.warning(dlg,'Έλεγχος ΚΑΕΚ','Κάθε ΚΑΕΚ πρέπει να έχει 12 ψηφία, χωρίς διπλότυπα.');return
            if values['date']:
                try:datetime.strptime(values['date'],'%d-%m-%Y')
                except ValueError:
                    QMessageBox.warning(dlg,'Έλεγχος ημερομηνίας','Απαιτείται ημερομηνία ΗΗ-ΜΜ-ΕΕΕΕ.');return
            kahy=values['submit_code']
            if kahy and not re.fullmatch(r'[1-9][0-9]*',kahy):
                QMessageBox.warning(dlg,'Έλεγχος ΚΑΗΥ','Καταχωρίστε έγκυρο αριθμητικό ΚΑΗΥ όταν είναι διαθέσιμος.');return
            values['case']=self._case_name()
            values['schema_version']=2
            values['ratification_confirmed']=bool(values['kaek'] and re.search(r'[0-9]',values['ratification'])
                                                   and ratification_confirmed.isChecked())
            try:validate_service(values,confirmed.isChecked(),require_ratification=False)
            except ValueError as exc:QMessageBox.warning(dlg,'Υπηρεσιακά στοιχεία',str(exc));return
            values['service_confirmed']=True
            atomic_json(filepath,values)
            dlg.accept()
        save.clicked.connect(do_save)
        if dlg.exec_()==QDialog.Accepted:
            self._message('Αποθηκεύτηκαν οι μεταβλητές για την υπόθεση '+self.case_edit.text().strip()+'.')
            latest=json.loads(filepath.read_text(encoding='utf-8'))
            if (latest.get('ratification_confirmed')
                    and (latest['ratification']!=data.get('ratification','')
                         or data.get('ratification_confirmed') is not True)):
                try:
                    _,_,_,group,_,_=self._active_rc20()
                    base=self._case_dxf(group.lstrip('_'),base_only=True)
                    if base is not None:self.make_technical_review(kyrosh_only=True,production=True,automatic=True)
                except ValueError:
                    pass

    def _review_exclusions(self, candidates, confirmable):
        from qgis.PyQt.QtWidgets import QTableWidget,QTableWidgetItem,QDialogButtonBox
        from qgis.gui import QgsRubberBand
        dlg=QDialog(self)
        dlg.setWindowTitle('Έλεγχος εξαιρούμενων τμημάτων')
        dlg.resize(740,460)
        box=QVBoxLayout(dlg)
        note=QLabel('Επιλέξτε αιτία ανά τμήμα. Για μαζική εφαρμογή, επιλέξτε γραμμές και αιτία. Η εξαίρεση από κύρωση απαιτεί επιβεβαίωση.')
        note.setWordWrap(True);box.addWidget(note)
        keys=sorted((key for key in candidates if candidates[key].area()!=0 or key in confirmable),key=lambda key:(key[0],int(key[1][2:])))
        note.setText(note.text()+f' Κρυφές μηδενικές μη επιβεβαιώσιμες εγγραφές: {len(candidates)-len(keys)} (διατηρούνται στην τεκμηρίωση).')
        reasons=('', 'ΚΥΡΩΣΗ','ΑΝΑΡΤΗΣΗ','ΔΙΟΙΚΗΤΙΚΗ ΠΡΑΞΗ','ΠΡΟΒΛΗΜΑ ΠΗΓΗΣ')
        table=QTableWidget(len(keys),4)
        table.setHorizontalHeaderLabels(['ΚΑΕΚ','Τμήμα','Εμβαδόν (τ.μ.)','Αιτία'])
        table.setSelectionBehavior(QTableWidget.SelectRows)
        edits=[]
        for row,key in enumerate(keys):
            area=candidates[key].area()
            display=(f'{area:,.2f}'.replace(',',' ').replace('.',',').replace(' ','.')
                     if area>=0.005 else f'{area:.9g}'.replace('.',','))
            for col,value in enumerate((*key,display)):
                item=QTableWidgetItem(value);item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col==2:item.setTextAlignment(Qt.AlignRight|Qt.AlignVCenter)
                table.setItem(row,col,item)
            edit=QComboBox()
            for reason in reasons:
                if reason!='ΚΥΡΩΣΗ' or key in confirmable:edit.addItem(reason or 'Ανεπιβεβαίωτο',reason)
            table.setCellWidget(row,3,edit);edits.append(edit)
        table.horizontalHeader().setStretchLastSection(True)
        table.resizeColumnsToContents();box.addWidget(table)
        total=QLabel();box.addWidget(total)
        def update_total():
            from math import fsum
            from .a2_rc20_preview.GENERATE_A2_ENIAIO_QGIS import el_num
            areas=[candidates[key].area() for key,edit in zip(keys,edits) if edit.currentData()=='ΚΥΡΩΣΗ']
            total.setText(f'Επιβεβαιωμένα ΕΞ: {len(areas)} · {el_num(fsum(areas))} τ.μ.')
        for edit in edits:edit.currentIndexChanged.connect(update_total)
        update_total()
        actions=QHBoxLayout()
        bulk=QComboBox()
        for reason in reasons:bulk.addItem(reason or 'Ανεπιβεβαίωτο',reason)
        apply=QPushButton('Εφαρμογή στις επιλεγμένες γραμμές')
        locate=QPushButton('Εντοπισμός στον χάρτη')
        actions.addWidget(bulk);actions.addWidget(apply);actions.addWidget(locate);box.addLayout(actions)
        canvas=self.iface.mapCanvas()
        forest=self._layers()[1][0]
        band=QgsRubberBand(canvas,QgsWkbTypes.PolygonGeometry)
        from qgis.PyQt.QtGui import QColor
        band.setColor(QColor('#397143'));band.setWidth(2)
        def batch():
            for selected in table.selectionModel().selectedRows():
                edit=edits[selected.row()]
                index=edit.findData(bulk.currentData())
                if index>=0:edit.setCurrentIndex(index)
        def zoom():
            row=table.currentRow()
            if row<0:return
            geom=candidates[keys[row]]
            band.setToGeometry(geom,forest)
            extent=canvas.mapSettings().layerExtentToOutputExtent(forest,geom.boundingBox())
            extent.scale(1.3);canvas.setExtent(extent);canvas.refresh()
        apply.clicked.connect(batch);locate.clicked.connect(zoom)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText('Επιβεβαίωση')
        buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);box.addWidget(buttons)
        try:
            if dlg.exec_()!=QDialog.Accepted:return None
            return {key:edit.currentData() for key,edit in zip(keys,edits) if edit.currentData()}
        finally:
            canvas.scene().removeItem(band)

    def audit_forest_allocation(self):
        import csv
        from uuid import uuid4
        from math import fsum
        from .dynamic_a2 import _poly_groups, _source, validate_sources
        from .forest_allocation import allocate, gap_vertices, review_gaps, write_gap_layer
        from .release_support import atomic_json
        try:
            project, layers, primary, group, kaeks, _ = self._active_rc20()
            _, _, _, _, audit = validate_sources(layers, primary, group, kaeks)
            _, forests = self._layers()
            if len(forests) != 1 or primary.crs().authid() != 'EPSG:2100':
                raise ValueError('Απαιτείται μία πηγή δασικού χάρτη και ΚΑΕΚ σε ΕΓΣΑ87.')
            originals = _poly_groups(primary, 'KAEK', str)
            results = allocate(originals, forests[0])
            claims = _poly_groups(_source(layers, 'FOREST_DD_IN_KAEK', group), 'PART_ID', str)
            claim_geometry = QgsGeometry.unaryUnion(list(claims.values())) if claims else None
            if claim_geometry is not None and (claim_geometry.isNull() or claim_geometry.lastError()):
                raise ValueError('Αποτυχία ένωσης διεκδικούμενων τμημάτων.')
            candidates = {}
            from .forest_allocation import gap_area_diagnostic
            diagnostics = {}
            confirmable = set()
            for kaek, result in results.items():
                parcel = originals[kaek]
                claimed = parcel.intersection(claim_geometry) if claims else None
                remainder = parcel.difference(claim_geometry) if claims else parcel
                if remainder.lastError() or (claimed is not None and claimed.lastError()):
                    raise ValueError('Αποτυχία ισοζυγίου διεκδίκησης για ' + kaek)
                result['claimed'] = claimed.area() if claimed is not None else 0.
                result['remaining'] = remainder.area()
                result['claim_difference'] = result['initial'] - fsum((result['claimed'], result['remaining']))
                for key, geometry in result['gaps'].items():
                    candidates[kaek, key] = geometry
                    diagnostics[kaek,key] = gap_area_diagnostic(geometry)
                    overlap = geometry.intersection(claim_geometry) if claim_geometry is not None else None
                    if overlap is not None and overlap.lastError():
                        raise ValueError('Αποτυχία ελέγχου επικάλυψης υποψήφιου ΕΞ.')
                    if (diagnostics[kaek,key]['status']=='POSITIVE_AREA'
                            and audit['schema'] == 'DGMDY_VERTEX_REGISTRY_1'
                            and (overlap is None or overlap.area() <= result['tolerance'])):
                        confirmable.add((kaek,key))
            decisions = {}
            if candidates:
                decisions=self._review_exclusions(candidates,confirmable)
                if decisions is None:return
                decisions=review_gaps('\n'.join(f'{k}/{part} = {reason}' for (k,part),reason in decisions.items()),
                                      candidates,confirmable)
            confirmed = {key for key, reason in decisions.items() if reason=='ΚΥΡΩΣΗ'}
            selected_gaps = {key: candidates[key] for key in confirmed}
            registry = []
            if confirmed:
                source = _source(layers, 'DGMDY_VERTEX_REGISTRY', group)
                registry = [(f['X'],f['Y'],str(f['TXT'])) for f in source.getFeatures()]
            vertices = gap_vertices(candidates, registry) if confirmed else []
            vertices = [row for row in vertices if row[:2] in selected_gaps]
            for kaek, result in results.items():
                result['gaps'] = {key: {'area': geometry.area(), 'confirmed': (kaek,key) in confirmed,
                                       'review': decisions.get((kaek,key),''),
                                       'wkt': geometry.asWkt(),'area_diagnostic':diagnostics[kaek,key]}
                                  for key, geometry in result['gaps'].items()}
            path = self._root()/'10_app_logs'/'cases'/self._case_name()/(group.lstrip('_')+'_allocation.json')
            totals = {key: fsum(row[key] for row in results.values())
                      for key in ('initial', 'overlap', 'difference', 'claimed', 'remaining', 'claim_difference')}
            forms = sorted({key for row in results.values() for key in row['forms']})
            totals['forms'] = {key: fsum(row['forms'].get(key, 0.) for row in results.values()) for key in forms}
            totals['unconfirmed'] = fsum(gap['area'] for row in results.values() for gap in row['gaps'].values() if not gap['confirmed'])
            totals['excluded'] = fsum(geometry.area() for geometry in selected_gaps.values())
            run = path.parent/(path.stem+'_'+uuid4().hex)
            run.mkdir(parents=True,exist_ok=False)
            csv_path = run/'KORYFES_EXAIRETEON_TMHMATON.csv'
            with csv_path.open('w',encoding='utf-8-sig',newline='') as stream:
                writer = csv.writer(stream,delimiter=';')
                writer.writerow(('KAEK','TMHMA','RING_ID','ORD','TXT','X','Y'))
                writer.writerows(vertices)
            gpkg_path = run/'DGMDY_EXAIRETEA.gpkg'
            if selected_gaps:
                write_gap_layer(gpkg_path, selected_gaps, project, vertices)
            allocation = {'status':'REVIEW_REQUIRED','version':group.lstrip('_'),
                               'totals':totals,'auxiliary':run.name,
                               'parcel_source':primary.source(),'forest_source':forests[0].source(),
                               'parcels':results,'vertices':vertices}
            atomic_json(run/'allocation.json',allocation)
            atomic_json(path,allocation)
            self.layout_status.setPlainText('Έλεγχος κατανομής ανά ΚΑΕΚ\n'+str(path)+
                '\nΕπιβεβαιωμένα ΕΞ: '+str(len(confirmed))+
                '\nΕλέγξτε επικαλύψεις και διαφορές ισοζυγίων.')
        except Exception as exc:
            self.layout_status.setPlainText('Αποτυχία ελέγχου κατανομής: '+str(exc))

    def _allocation_for_layouts(self, primary, group, kaeks):
        from .dynamic_a2 import _poly_groups
        from .forest_allocation import allocate
        path = self._root()/'10_app_logs'/'cases'/self._case_name()/(group.lstrip('_')+'_allocation.json')
        if not path.is_file():
            return None, None
        report = json.loads(path.read_text(encoding='utf-8'))
        _, forests = self._layers()
        def same_source(old, current):
            old_path, _, old_options = old.partition('|')
            current_path, _, current_options = current.partition('|')
            return (old_options == current_options
                    and Path(old_path).resolve() == Path(current_path).resolve())
        if (report['version'] != group.lstrip('_') or not same_source(report['parcel_source'], primary.source())
                or set(report['parcels']) != set(kaeks) or len(forests) != 1
                or not same_source(report['forest_source'], forests[0].source())):
            raise ValueError('Επαναλάβετε τον έλεγχο κατανομής για τις ενεργές πηγές.')
        current = allocate(_poly_groups(primary,'KAEK',str), forests[0])
        confirmed = {}
        for kaek, record in report['parcels'].items():
            row = current[kaek]
            if (any(row[key] != record[key] for key in ('initial','forms','overlap','difference'))
                    or {key: geom.asWkt() for key,geom in row['gaps'].items()}
                    != {key: gap['wkt'] for key,gap in record['gaps'].items()}):
                raise ValueError('Άλλαξε η κατανομή. Απαιτείται νέος έλεγχος ΕΞ.')
            confirmed.update({(kaek,key): row['gaps'][key] for key,gap in record['gaps'].items()
                              if gap['confirmed']})
        if not confirmed:
            return report, None
        folder = report['auxiliary']
        if not re.fullmatch(re.escape(path.stem)+r'_[0-9a-f]{32}',folder):
            raise ValueError('Μη αναγνωρίσιμος φάκελος βοηθητικών ΕΞ.')
        source = str(path.parent/folder/'DGMDY_EXAIRETEA.gpkg')+'|layername=EXAIRETEA_TMHMATA'
        layer = QgsVectorLayer(source,'Εξαιρούμενα της κύρωσης','ogr')
        actual = {(str(f['KAEK']),str(f['TMHMA'])): f.geometry() for f in layer.getFeatures()}
        if (not layer.isValid() or layer.crs().authid()!='EPSG:2100' or layer.featureCount()!=len(confirmed)
                or actual.keys()!=confirmed.keys() or any(not actual[key].isGeosEqual(geom) for key,geom in confirmed.items())):
            raise ValueError('Το βοηθητικό GeoPackage ΕΞ διαφέρει από την επιβεβαιωμένη κατανομή.')
        from .eco_style import _hatch,_label
        from qgis.core import QgsSingleSymbolRenderer
        layer.setRenderer(QgsSingleSymbolRenderer(_hatch('#397143',0.18,0,5)))
        _label(layer,'"TMHMA" || \' · \' || "KAEK"','#285331',8,True,priority=7)
        return report, layer

    def _active_rc20(self):
        project=QgsProject.instance()
        all_layers=[ly for ly in project.mapLayers().values() if isinstance(ly,QgsVectorLayer) and ly.isValid()]
        expected=set(self._selected_kaek_geometry())
        if not expected:raise ValueError('Επιλέξτε τα ΚΑΕΚ στο WORK_KAEK πριν από τον έλεγχο.')
        matches=[]
        for ly in all_layers:
            m=re.fullmatch(r'WORK_SELECTED(_d\d{6}(?:_n\d{2}|_)v(\d{3}))',ly.name(),re.I)
            if not m:continue
            fld=next((f.name() for f in ly.fields() if f.name().upper()=='KAEK'),None)
            if fld and {str(f[fld]).strip() for f in ly.getFeatures()}==expected:
                matches.append((int(m.group(2)),m.group(1),ly))
        if not matches:raise ValueError('Δεν βρέθηκε WORK_SELECTED που αντιστοιχεί ακριβώς στα επιλεγμένα ΚΑΕΚ.')
        if len({g.lower().rsplit('v',1)[0] for _,g,_ in matches})!=1:raise ValueError('Αμφίσημες υποθέσεις RC20.')
        ver=max(v for v,_,_ in matches)
        chosen=[(g,ly) for v,g,ly in matches if v==ver]
        if len(chosen)!=1:raise ValueError('Διπλή πηγή WORK_SELECTED της ίδιας έκδοσης.')
        group,primary=chosen[0]
        selected=[ly for ly in all_layers if ly.name().lower().endswith(group.lower())]
        path=Path(primary.source().split('|')[0]).resolve()
        if path.name.lower()!=(group.lstrip('_')+'_TABLES.gpkg').lower() or not path.is_file():
            raise ValueError('Μη αναγνωρίσιμο GeoPackage της ενεργής έκδοσης: '+str(path))
        if (self._root()/'05_exports').resolve() not in path.parents:raise ValueError('Η ενεργή πηγή δεν ανήκει στον φάκελο εφαρμογής.')
        return project,selected,primary,group,sorted(expected),ver

    def audit_case_tables(self):
        """Read-only RC20 source table audit per selected KAEK (no QPT or DXF changes)."""
        from .dynamic_a2 import validate_sources
        try:
            project,selected,primary,group,kaeks,ver=self._active_rc20()
            rows,parts,balance,mapping,audit=validate_sources(selected,primary,group,kaeks)
            result={'read_only':True,'status':'REVIEW_REQUIRED','version':group.lstrip('_'),
                    'source':primary.source(),'kaeks':kaeks,'mapping':mapping,
                    'rows':{k:len(v) for k,v in rows.items()},'vertex_audit':audit}
            dest=self._root()/'10_app_logs'/'cases'/self._case_name()/'TABLE_AUDIT'
            dest.mkdir(parents=True,exist_ok=True)
            human='ΕΛΕΓΧΟΣ ΕΝΙΑΙΩΝ ΠΗΓΩΝ RC20 — '+group.lstrip('_')+'\n'+json.dumps(result,ensure_ascii=False,indent=2)
            (dest/(group.lstrip('_')+'_audit_v3.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
            (dest/(group.lstrip('_')+'_audit_v3.txt')).write_text(human,encoding='utf8')
            self.layout_status.setPlainText(human+'\nΑπαιτείται οπτικός έλεγχος. Δεν αποτελεί πιστοποίηση.')
        except Exception:
            self.layout_status.setPlainText('ΔΕΝ ΕΓΙΝΕ ΕΛΕΓΧΟΣ ΠΙΝΑΚΩΝ:\n'+traceback.format_exc()+'\nΓια ελλιπή στοιχεία τμήματος ελέγξτε και το πεδίο DKA/DKAMK στις πρωτογενείς πηγές.')

    def _eco_settings(self):
        from .eco_registry import DEFAULTS
        settings=dict(DEFAULTS)
        try:
            raw=json.loads(str(QSettings().value('DGMDYGeniki32/ecoStyle21','{}')))
            for k in ('blue','blue_text','red','red_text'):
                if re.fullmatch(r'#[0-9a-fA-F]{6}',str(raw.get(k,''))):settings[k]=raw[k]
            for k in ('kaek_width','claim_width'):
                val=float(raw.get(k,settings[k]))
                if 0.08<=val<=0.50:settings[k]=val
            val=int(raw.get('forest_intensity',settings['forest_intensity']))
            if 0<=val<=40:settings['forest_intensity']=val
            for k in ('scale_a1','scale_a2'):
                val=int(raw.get(k,0))
                if 0<=val<=1000000 and val%500==0:settings[k]=val
        except Exception:pass
        return settings

    def edit_eco_style(self):
        from .eco_registry import DEFAULTS
        from qgis.PyQt.QtWidgets import QDialogButtonBox,QDoubleSpinBox,QSpinBox,QColorDialog
        from qgis.PyQt.QtGui import QColor
        current=self._eco_settings();dlg=QDialog(self);dlg.setWindowTitle('Κοινός οικονομικός συμβολισμός Υποδειγμάτων 1 / 2');box=QVBoxLayout(dlg);form=QFormLayout();box.addLayout(form)
        edits={}
        for k,title in [('blue','Γραμμές ΚΑΕΚ'),('blue_text','Κείμενα ΚΑΕΚ'),('red','Γραμμές διεκδίκησης'),('red_text','Κείμενα και κορυφές')]:
            b=QPushButton(current[k]);edits[k]=b
            def choose(checked=False,key=k,button=b,caption=title):
                c=QColorDialog.getColor(QColor(button.text()),dlg,caption)
                if c.isValid():button.setText(c.name());button.setStyleSheet('background-color:'+c.name())
            b.clicked.connect(choose);b.setStyleSheet('background-color:'+current[k]);form.addRow(title,b)
        for k,title in [('kaek_width','Πάχος ΚΑΕΚ (mm)'),('claim_width','Πάχος διεκδίκησης (mm)')]:
            w=QDoubleSpinBox();w.setRange(.08,.50);w.setDecimals(2);w.setSingleStep(.01);w.setValue(current[k]);edits[k]=w;form.addRow(title,w)
        w=QSpinBox();w.setRange(0,40);w.setValue(current['forest_intensity']);edits['forest_intensity']=w;form.addRow('Ένταση δασικού χάρτη (%)',w)
        for k,title in [('scale_a1','Κλίμακα Υποδείγματος 1'),('scale_a2','Κλίμακα Υποδείγματος 2')]:
            w=QSpinBox();w.setRange(0,1000000);w.setSingleStep(500);w.setSpecialValueText('Αυτόματη');w.setValue(current[k]);edits[k]=w;form.addRow(title,w)
        reset=QPushButton('Επαναφορά οικονομικού προτύπου');box.addWidget(reset)
        def restore():
            for k,v in DEFAULTS.items():
                if isinstance(v,str):edits[k].setText(v);edits[k].setStyleSheet('background-color:'+v)
                else:edits[k].setValue(v)
        reset.clicked.connect(restore)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);box.addWidget(buttons)
        if dlg.exec_()==QDialog.Accepted:
            if any(edits[k].value()%500 for k in ('scale_a1','scale_a2')):
                self._message('Η κλίμακα πρέπει να είναι πολλαπλάσιο του 500 ή 0 για αυτόματη. Δεν αποθηκεύτηκαν αλλαγές.');return
            QSettings().setValue('DGMDYGeniki32/ecoStyle21',json.dumps({k:(w.text() if k in ('blue','blue_text','red','red_text') else w.value()) for k,w in edits.items()}))
            self._message('Ο κοινός συμβολισμός αποθηκεύτηκε. Εφαρμόζεται κατά τη νέα δημιουργία των δύο προσχεδίων. Τα υπάρχοντα δεν τροποποιούνται.')

    def clear_dxf_preview(self):
        project=QgsProject.instance();root=project.layerTreeRoot()
        for group in list(root.children()):
            if not hasattr(group,'findLayers') or not group.customProperty('dgmdy/dxf_preview',False):continue
            nodes=list(group.findLayers())
            for node in nodes:
                ly=node.layer()
                if ly is not None and ly.customProperty('dgmdy/dxf_preview',False):project.removeMapLayer(ly.id())
            if not group.children() and group.parent():group.parent().removeChildNode(group)
        self._message('Αφαιρέθηκαν μόνο τα προσωρινά επίπεδα DXF της εφαρμογής.')

    def preview_dxf_layers(self):
        from .eco_registry import inventory,REGISTRY,entity_caption
        from .eco_style import load_dxf_preview
        try:
            project,selected,primary,group,kaeks,ver=self._active_rc20()
            path=self._case_dxf(group.lstrip('_'))
            if path is None:
                file,_=QFileDialog.getOpenFileName(self,'Επιλογή πραγματικού DXF της ενεργής έκδοσης',str(self._root()/'05_exports'),'DXF (*.dxf)')
                if not file:return
                path=Path(file)
                if path.stem.lower()!=group.lstrip('_').lower():raise ValueError('Το DXF δεν έχει τον κωδικό της ενεργής έκδοσης.')
            counts,issues=inventory(path)
            # Compare the actual PST_KAEK texts, not only the file name.
            from .dgmdy_dxf_validator import _read_pairs,_entities,_single
            actual={_single(e,1,'') for e in _entities(_read_pairs(path)) if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
            if actual!=set(kaeks):raise ValueError('Τα ΚΑΕΚ του πραγματικού DXF δεν ταυτίζονται με την ενεργή υπόθεση.')
            n,skipped=load_dxf_preview(project,path,self._eco_settings())
            lines=['ΠΡΑΓΜΑΤΙΚΟ DXF: '+str(path),'Προσωρινά επίπεδα: '+str(n)+' (αρχικά κρυφά — ενεργοποιήστε κατά περίπτωση). Αφαιρέστε τα πριν την αποθήκευση του έργου.','Πίνακας Α — παρουσία και τύποι οντοτήτων:']
            for i,name,desc,types,color,example in REGISTRY:
                lines.append(f'{i:02d} {name} — {desc} | {entity_caption(types)} | '+(', '.join(f'{k}: {v}' for k,v in counts[name].items()) if name in counts else 'Δεν περιέχει πληροφορία'))
            lines+=['ΕΚΚΡΕΜΟΤΗΤΕΣ:']+issues+skipped+['Η απουσία ειδικού επιπέδου δεν πιστοποιεί ότι δεν απαιτείται. Προεπισκόπηση χωρίς μεταβολή DXF, όχι πλήρης γεωμετρική σύγκριση.']
            self.layout_status.setPlainText('\n'.join(lines))
        except Exception as exc:self.layout_status.setPlainText('Προεπισκόπηση DXF: '+str(exc))

    def create_case_layouts(self):
        """Recreate EDITABLE, NOT FOR SUBMISSION, layouts from authentic templates.

        Preserves RC20 geometry; removes stale annotations; binds existing RC20
        tables, without inventing cadastral coordinates or legal statements.
        """
        if QMessageBox.warning(self,'Προειδοποίηση για παλιές μεταβλητές',
                'Το Υπόδειγμα 2 ενημερώνεται από τα στοιχεία της υπόθεσης. '
                'Το Υπόδειγμα 1 χρησιμοποιεί ρητές αντιστοιχίσεις πεδίων. '
                'Οι χάρτες θα είναι ΜΟΝΟ προσχέδια ελέγχου, ΟΧΙ για υποβολή. '
                'Να συνεχιστεί η δοκιμαστική δημιουργία;',
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
            self.layout_status.setPlainText('Ακυρώθηκε η δημιουργία: δεν έχουν επικαιροποιηθεί οι μεταβλητές των QPT.')
            return
        root=self._root()
        templates=[root/'04_layouts'/'YPODEIGMA_1_A1_BASE.qpt',
                   root/'04_layouts'/'YPODEIGMA_2_A1_BASE.qpt']
        missing=[str(p) for p in templates[:1] if not p.is_file()]
        if missing:
            self.layout_status.setPlainText('Λείπουν τα αυθεντικά QPT:\n'+'\n'.join(missing))
            return
        try:
            project,selected,primary,group,kaeks,ver=self._active_rc20()
            suffix=f'v{ver:03d}'
        except Exception as exc:
            self.layout_status.setPlainText(str(exc));return
        try:
            variables=self._load_case_variables()
        except Exception as exc:
            self.layout_status.setPlainText('Σφάλμα μητρώου μεταβλητών υπόθεσης: '+str(exc))
            return
        from .release_support import validate_service
        try:
            validate_service(variables,variables.get('service_confirmed') is True)
            dxf=self._case_dxf(group.lstrip('_'))
            code=dxf.stem if dxf else group.lstrip('_')
            from .case_archive import digest
            dxf_hash=digest(dxf) if dxf else ''
        except ValueError as exc:self.layout_status.setPlainText(str(exc));return
        entered=[x.strip() for x in re.split(r'[,;\n]+',str(variables.get('kaek',''))) if x.strip()]
        if entered and set(entered)!=set(kaeks):
            self.layout_status.setPlainText('ΑΣΥΜΦΩΝΙΑ ΚΑΕΚ: Το WORK_SELECTED ('
                +', '.join(kaeks)+') δεν συμφωνεί με τις μεταβλητές της υπόθεσης ('
                +', '.join(entered)+'). Δεν δημιουργήθηκαν χάρτες.')
            return
        if variables.get('dossier','').casefold()!=code.casefold():
            variables['submit_code']=''
        variables['dossier']=code
        variables['kaek']=', '.join(kaeks)
        from .dynamic_a2 import _case_values
        try:_case_values(variables,kaeks)
        except ValueError as exc:self.layout_status.setPlainText(str(exc));return
        active=[]
        for tree_item in project.layerTreeRoot().findLayers():
            ly=tree_item.layer()
            if ly is None or not tree_item.isVisible() or not ly.isValid():continue
            nm=ly.name()
            if re.search(r'_d\d{6}(?:_n\d{2}|_)v\d{3}$',nm,re.I):
                if nm.lower().endswith(group.lower()):active.append(ly)
            elif nm.startswith('WORK_KAEK') or 'DASIKOS_XARTIS' in nm.upper():
                active.append(ly)
        for ly in selected:
            if ly not in active:active.insert(0,ly)
        if primary not in active:active.insert(0,primary)
        report=[];added_layouts=[];added_gap_layers=[]
        try:
            # Build A2 entirely in memory before changing any existing layout.
            from .dynamic_a2 import build_layout
            allocation, gap_layer = self._allocation_for_layouts(primary,group,kaeks)
            styled=active;eco_payload=None
            if self.eco_enabled.isChecked():
                from .eco_registry import inventory
                from .eco_style import map_layers,overrides,configure_map,add_catalogue
                eco=self._eco_settings();counts=None
                if dxf is not None:
                    try:
                        from .dgmdy_dxf_validator import _read_pairs,_entities,_single
                        actual={_single(e,1,'') for e in _entities(_read_pairs(dxf)) if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
                        if actual!=set(kaeks):raise ValueError('Ασυμφωνία ΚΑΕΚ DXF')
                        counts,issues=inventory(dxf);report.append('DXF Πίνακας Α: '+('; '.join(issues) if issues else 'Έλεγχος παρουσίας/τύπων ολοκληρώθηκε.'))
                    except Exception as exc:report.append('DXF κατάλογος μη επαληθευμένος: '+str(exc))
                if counts is not None:
                    eco['area_prefix']='A' if 'AREA_A' in counts and 'AREA_D' not in counts else 'Δ' if 'AREA_D' in counts and 'AREA_A' not in counts else ''
                else:report.append('DXF κατάλογος: δεν βρέθηκε μοναδικό DXF της έκδοσης.')
                styled=map_layers(active,selected,primary);style_map=overrides(styled,eco)
                eco['excluded']=gap_layer is not None
                eco_payload=(eco,counts,style_map)
            if gap_layer is not None:
                existing_gap=next((layer for layer in project.mapLayers().values()
                                   if layer.source()==gap_layer.source()),None)
                if existing_gap is None:
                    project.addMapLayer(gap_layer,False)
                    added_gap_layers.append(gap_layer.id())
                else:
                    gap_layer=existing_gap
                styled=[gap_layer,*styled]
                from .eco_style import label_exclusion_vertices
                source=gap_layer.source().split('|',1)[0]+'|layername=KORYFES_EXAIRETEON'
                points=next((layer for layer in project.mapLayers().values() if layer.source()==source),None)
                if points is None:
                    points=QgsVectorLayer(source,'Κορυφές ΕΞΚ','ogr')
                    if points.isValid() and points.featureCount():
                        label_exclusion_vertices(points)
                        project.addMapLayer(points,False)
                        added_gap_layers.append(points.id())
                if points.isValid() and points.featureCount():
                    styled=[points,*styled]
            from .service_resources import resolve_resource
            emblem=resolve_resource(root,'emblem')
            live_a2, a2_audit = build_layout(project, selected, styled, primary, group, kaeks, variables,eco=eco_payload,allocation=allocation,diagram_code=code,emblem=emblem)
            report.append('Α2: επιβεβαιώθηκαν οι ζωντανές πηγές της υπόθεσης. '+json.dumps(a2_audit,ensure_ascii=False))
            for no,source in enumerate(templates[:1],1):
                # In-memory sanitization: originals on disk remain untouched.
                from xml.etree import ElementTree as ET
                from .xml_input import read_xml
                qpt=ET.fromstring(read_xml(source))
                from .dynamic_a1 import bind_a1
                bound=bind_a1(qpt,variables,kaeks,emblem=emblem)
                report.append('Α1: ενημερώθηκαν '+str(len(bound))+' ρητά πεδία, αφαιρέθηκαν παλιές σημάνσεις και οδηγίες DXF.')
                dom=QDomDocument()
                ok=dom.setContent(ET.tostring(qpt,encoding='unicode'))
                if isinstance(ok,tuple):ok=ok[0]
                if not ok:raise ValueError('Αδύνατη η ανάγνωση του QPT: '+source.name)
                layout=QgsPrintLayout(project)
                layout.initializeDefaults()
                loaded=layout.loadFromTemplate(dom,QgsReadWriteContext(),True)
                if not loaded:raise ValueError('Αποτυχία εισαγωγής QPT '+source.name)
                from .layout_names import unique_name
                name=unique_name(no,code,[l.name() for l in project.layoutManager().layouts()])
                existing=None
                layout.setName(name)
                maps=[item for item in layout.items() if isinstance(item,QgsLayoutItemMap)]
                if not maps:raise ValueError('Δεν υπάρχει κύριος χάρτης στο '+source.name)
                main=max(maps,key=lambda m:m.sizeWithUnits().width()*m.sizeWithUnits().height())
                from .map_scale import restore_template_map_size
                map_item=next(e for e in qpt.findall('LayoutItem') if e.get('type')=='65639')
                map_width,map_height=map(float,map_item.get('size').split(',')[:2])
                map_x,map_y=map(float,map_item.get('position').split(',')[:2])
                restore_template_map_size(main,map_width,map_height,map_x,map_y)
                main.setLayers(styled)
                main.setKeepLayerSet(True)
                ext=QgsRectangle(primary.extent())
                ext.scale(1.18)
                main.zoomToExtent(ext)
                from .map_scale import fit_map
                scale=fit_map(layout,main,primary,styled,1,eco.get('scale_a1',0)) if eco_payload else round(main.scale())
                restore_template_map_size(main,map_width,map_height,map_x,map_y)
                if not main.extent().contains(primary.extent()):raise ValueError('Το πλαίσιο του Υποδείγματος 1 δεν καλύπτει όλα τα ΚΑΕΚ.')
                report.append('Α1: κλίμακα 1:'+str(scale))
                main.refresh()
                for obj in layout.items():
                    if isinstance(obj,QgsLayoutItemLabel) and obj.id()=='DGMDY_A1_SCALE':
                        obj.setText('ΚΛΙΜΑΚΑ 1:'+str(round(main.scale())))
                # Avoid stale legend references from original QPT, with an explicit warning.
                for item in layout.items():
                    if isinstance(item,QgsLayoutItemLegend):
                        try:
                            item.setLinkedMap(main)
                            item.setAutoUpdateModel(False)
                            group_root=item.model().rootGroup()
                            group_root.removeAllChildren()
                            for layer in [ly for ly in styled if ly is gap_layer or ly.name().startswith('WORK_SELECTED') or
                                ly.name().startswith('FOREST_DD_IN_KAEK') or 'DASIKOS_XARTIS' in ly.name().upper()]:
                                group_root.addLayer(layer)
                            item.refresh()
                            if eco_payload is None and gap_layer is None:
                                from .eco_style import add_exclusion_legend
                                item.adjustBoxSize()
                                add_exclusion_legend(layout,item)
                        except Exception as e:
                            item.setVisibility(False)
                            report.append('Υπόμνημα απαιτεί χειροκίνητο έλεγχο: '+str(e))
                    if isinstance(item,QgsLayoutItemPicture):
                        try:
                            pth=item.picturePath()
                            if pth and not pth.startswith(':/') and not Path(pth).is_file():
                                image_path=root/'08_icons_logo'/Path(pth).name
                                if image_path.is_file():
                                    item.setPicturePath(str(image_path))
                                    report.append('Επανασυνδέθηκε εικόνα: '+image_path.name)
                                else:
                                    raise ValueError('Λείπει λογότυπο/εικόνα: '+str(image_path))
                        except ValueError:
                            raise
                        except Exception as exc:
                            raise ValueError('Αδύνατη η επαλήθευση εικόνας/λογοτύπου: '+str(exc))
                # Do not hide legacy shapes/lines wholesale: some belong to the
                # official diagram. Their exact roles require visual review.
                # A2 tables refer to the RC20 case's own *data*, never the QPT's old source.
                if eco_payload is not None:
                    configure_map(layout,main,styled,style_map)
                    for obj in layout.items():
                        if isinstance(obj,QgsLayoutItemLabel):
                            if obj.id()=='DGMDY_A1_DECLARATION':obj.attemptResize(QgsLayoutSize(158,88))
                            if str(obj.uuid()).strip('{}').startswith('f218f220') or obj.text().startswith('ΔΔ ->ΔΑΣΗ'):obj.setVisibility(False)
                    add_catalogue(layout,counts,eco,10,188,158,143)
                self._layout_dynamic_tables(layout,selected,str(no),report)
                area=sum(f.geometry().area() for f in primary.getFeatures() if f.hasGeometry())
                kaek_text=', '.join(kaeks)
                if existing is not None:raise ValueError('Σύγκρουση ονόματος: το προηγούμενο σχέδιο διατηρήθηκε.')
                if not project.layoutManager().addLayout(layout):raise ValueError('Αδυναμία προσθήκης Α1')
                added_layouts.append(layout)
                report.append(f'{name}: ενημερώθηκε ο κύριος χάρτης, Το αντίγραφο ενημερώθηκε· το αυθεντικό QPT διατηρήθηκε.')
                report.append('ΚΑΕΚ από πραγματικό WORK_SELECTED: '+kaek_text)
            live_a2.setName(unique_name(2,code,[l.name() for l in project.layoutManager().layouts()]))
            if not project.layoutManager().addLayout(live_a2):
                raise ValueError('Αδυναμία προσθήκης της νέας χαρτοσύνθεσης Α2')
            added_layouts.append(live_a2)
            report.append(live_a2.name()+': ζωντανοί πίνακες, δυναμικές μεταβλητές, σειριακή διάταξη.')
            for draft in added_layouts:
                draft.setCustomProperty('dgmdy_case',self._case_name())
                draft.setCustomProperty('dgmdy_code',code)
                draft.setCustomProperty('dgmdy_dxf_sha256',dxf_hash)
                draft.setCustomProperty('dgmdy_allocation',allocation['auxiliary'] if allocation else '')
            project.setDirty(True)
            report.append('Αυθεντικά QPT και πηγές γεωμετρίας ΔΕΝ άλλαξαν. Α2: ενημερωμένα στοιχεία υπόθεσης. Α1: απαιτείται οπτικός έλεγχος ενημερωμένων μεταβλητών.')
            report.append('Κοινός οικονομικός συμβολισμός: εφαρμόστηκε μόνο στα δύο νέα προσχέδια.' if eco_payload is not None else 'Ο οικονομικός συμβολισμός απενεργοποιήθηκε — χρησιμοποιήθηκε η προηγούμενη εμφάνιση.')
            report.append('Οι πηγές και τα παλιά σχέδια δεν τροποποιήθηκαν. Η ονοματοδοσία κορυφών παραμένει προς έλεγχο.')
            report.append('ΟΧΙ εξαγωγή ή χρήση PDF ως επίσημου παραδοτέου χωρίς έλεγχο.')
            self.layout_status.setPlainText('\n'.join(report))
            project_path=Path(project.fileName()).resolve() if project.fileName() else None
            saved=False
            if project_path and project_path.stem.startswith(self._case_name()+'_') and (self._root()/'01_project'/'wizard_projects').resolve() in project_path.parents:
                try:saved=bool(project.write())
                except Exception:pass
            self._message('Ετοιμάστηκαν τα προσχέδια. '+('Το έργο αποθηκεύτηκε.' if saved else 'Αποθηκεύστε το έργο QGIS χειροκίνητα.')+' Απαιτείται συνολικός οπτικός έλεγχος.')
        except Exception as exc:
            error=traceback.format_exc()
            for layer_id in added_gap_layers:
                project.removeMapLayer(layer_id)
            for draft in reversed(added_layouts):
                try:project.layoutManager().removeLayout(draft)
                except Exception:pass
            self._log_case_error('LAYOUT_ERROR',error)
            detail=str(exc) if isinstance(exc,ValueError) else 'Ελέγξτε την τεχνική καταγραφή της υπόθεσης.'
            self.layout_status.setPlainText('Η δημιουργία χαρτοσύνθεσης απέτυχε. '+detail)
            self._message('Η παραγωγή προσχεδίου απέτυχε. Η υπάρχουσα γεωμετρία δεν τροποποιήθηκε.')

    def _log_case_error(self, operation, detail):
        folder=self._root()/'10_app_logs'/'cases'/self._case_name()
        try:
            folder.mkdir(parents=True,exist_ok=True)
            with (folder/(operation+'.log')).open('a',encoding='utf-8') as stream:
                stream.write(datetime.now().isoformat()+'\n'+detail+'\n')
        except OSError:
            self._message('Δεν ήταν δυνατή η εγγραφή της τεχνικής καταγραφής.')

    def _load_case_variables(self):
        try:
            values=json.loads(self._variable_file().read_text(encoding='utf-8'))
            if not isinstance(values,dict):raise ValueError('Invalid case JSON object')
        except (OSError,ValueError) as exc:
            self._log_case_error('CASE_VARIABLES_ERROR',traceback.format_exc())
            raise ValueError('Δεν βρέθηκαν αναγνώσιμα στοιχεία υπόθεσης. Στο Βήμα 06 συμπληρώστε, επιβεβαιώστε και αποθηκεύστε τα στοιχεία υπόθεσης.') from exc
        return values

    def _case_dxf(self, code, *, base_only=False):
        from .eco_registry import find_case_dxf
        from .active_dxf import resolve
        root=self._root()
        base=find_case_dxf(root,code)
        return base if base_only or base is None else resolve(root,self._case_name(),base)

    def use_base_dxf(self):
        from .active_dxf import activate
        from .case_archive import digest
        try:
            _,_,_,group,_,_=self._active_rc20()
            base=self._case_dxf(group.lstrip('_'),base_only=True)
            if base is None:
                raise ValueError('Δεν βρέθηκε μοναδικό βασικό DXF RC20.')
            if QMessageBox.question(self,'Ενεργό DXF','Χρήση του βασικού DXF '+base.name+';',
                                     QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
                return
            identity=digest(base)
            activate(self._root(),self._case_name(),base,base,
                     {'source_sha256':identity,'candidate_sha256':identity})
            self.layout_status.setPlainText('Ενεργό βασικό DXF: '+str(base)+'\nSHA-256: '+identity)
        except (ValueError,OSError) as exc:
            self.layout_status.setPlainText(str(exc))

    def _letter_context(self, *, base_only=False, exact_version=False, allow_incomplete=False):
        from .dynamic_a2 import validate_sources
        from .release_support import validate_service
        project,selected,primary,group,kaeks,ver=self._active_rc20()
        code=group.lstrip('_'); path=self._case_dxf(code,base_only=base_only)
        if path is None:raise ValueError('Δεν βρέθηκε μοναδικό DXF της ενεργής έκδοσης στα PARADOTEA.')
        from .dgmdy_dxf_validator import _entities,_read_pairs,_single
        actual={_single(e,1,'') for e in _entities(_read_pairs(path)) if e['type']=='TEXT' and _single(e,8)=='PST_KAEK'}
        if actual!=set(kaeks):raise ValueError('Τα ΚΑΕΚ DXF και υπόθεσης δεν συμφωνούν.')
        case={} if allow_incomplete and not self._variable_file().is_file() else self._load_case_variables()
        if case.get('case') and case['case']!=self._case_name():
            raise ValueError('Τα αποθηκευμένα στοιχεία ανήκουν σε άλλη υπόθεση.')
        if not allow_incomplete:
            validate_service(case,case.get('service_confirmed') is True)
        active=self._case_dxf(code)
        if case.get('dossier','').lower()!=(active or path).stem.lower():
            stored=case.get('dossier','').lower()
            if exact_version or (stored and not re.fullmatch(re.escape(code.lower()[:-3])+r'\d{3}',stored)):
                raise ValueError('Ενημερώστε τα στοιχεία υπόθεσης με τον ενεργό κωδικό '+(active or path).stem)
            case={**case,'dossier':(active or path).stem,'submit_code':''}
        rows,parts,balance,mapping,audit=validate_sources(selected,primary,group,kaeks)
        return selected,group,kaeks,path,case,rows,parts,audit

    def make_final_declaration(self, *, in_layout=False):
        from .final_declaration import declaration_text, evidence_hashes, export_declaration, submitted_layout
        try:
            _,_,kaeks,dxf,case,_,_,_=self._letter_context(exact_version=True)
            if case.get('state')!='submitted' or not re.fullmatch(r'[1-9][0-9]*',case.get('submit_code','')):
                raise ValueError('Η τελική Δήλωση απαιτεί υποβολή και επιβεβαιωμένο ΚΑΗΥ από το πραγματικό ΑΗΥ.')
            paths=[]
            for title in ('Υπογεγραμμένο και υποβληθέν PDF της ίδιας έκδοσης',
                          'Οριστικό Αποδεικτικό Ηλεκτρονικής Υποβολής',
                          'Θετική Αναφορά Εφαρμογής της ίδιας μεταβολής'):
                selected,_=QFileDialog.getOpenFileName(self,title,str(dxf.parent),'PDF (*.pdf)')
                if not selected:return
                paths.append(Path(selected))
            evidence=evidence_hashes(dxf,*paths)
            dlg=QDialog(self);dlg.setWindowTitle('Τελική Δήλωση — '+dxf.stem)
            form=QFormLayout(dlg)
            form.addRow('Ενεργά ΚΑΕΚ',QLabel(', '.join(kaeks)))
            form.addRow('ΚΑΗΥ',QLabel(case['submit_code']))
            fields=[]
            for label,initial in (
                ('Αριθμός ΑΗΥ (προαιρετικός)',''),('Ημερομηνία ΑΗΥ (ΗΗ-ΜΜ-ΕΕΕΕ)',''),
                ('Ονοματεπώνυμο συντάκτη',case.get('author','')),('Ιδιότητα',case.get('capacity','')),
                ('ΑΜ ΤΕΕ (προαιρετικό)',case.get('tee_number','')),('Υπηρεσία',case.get('service','')),
                ('Ημερομηνία υπογραφής Δήλωσης (ΗΗ-ΜΜ-ΕΕΕΕ)','')):
                field=QLineEdit(initial);form.addRow(label,field);fields.append(field)
            check=QCheckBox('Επιβεβαιώνω όλες τις παραπάνω βεβαιώσεις.')
            output_note=('Θα δημιουργηθεί χωριστό αντίγραφο της χαρτοσύνθεσης για αρχειοθέτηση.'
                         if in_layout else 'Το νέο PDF είναι χωριστό έγγραφο προς ψηφιακή υπογραφή.')
            info=QLabel('Ελέγξτε τη συμμόρφωση, την πραγματική υποβολή, την υπογραφή και την ταυτότητα DXF/PDF, τη συμφωνία ΑΗΥ και ΚΑΗΥ και τη θετική τεχνική εφαρμοσιμότητα της ίδιας μεταβολής. '+output_note)
            info.setWordWrap(True);form.addRow(info);form.addRow(check)
            save=QPushButton('Δημιουργία χωριστής Δήλωσης');save.setEnabled(False)
            check.toggled.connect(save.setEnabled);save.clicked.connect(dlg.accept);form.addRow(save)
            if dlg.exec_()!=QDialog.Accepted:return
            text=declaration_text(kaeks,case['submit_code'],*(f.text() for f in fields))
            if in_layout:
                from qgis.PyQt.QtWidgets import QInputDialog
                from .layout_names import matches
                project=QgsProject.instance()
                manager=project.layoutManager()
                choices={l.name():l for l in manager.layouts() if matches(l.name(),2,dxf.stem)
                         and l.customProperty('dgmdy_case','')==self._case_name()
                         and l.customProperty('dgmdy_dxf_sha256','')==evidence['dxf']['sha256']
                         and l.customProperty('dgmdy_declaration_stage','')!='after_submission'}
                if not choices:raise ValueError('Δεν βρέθηκε Υπόδειγμα 2 με ταυτότητα της υποβληθείσας έκδοσης.')
                name,ok=QInputDialog.getItem(self,'Υπόδειγμα 2','Αντίγραφο χαρτοσύνθεσης προς αρχειοθέτηση',list(choices),len(choices)-1,False)
                if not ok:return
                if evidence!=evidence_hashes(dxf,*paths):
                    raise ValueError('Τα τεκμήρια άλλαξαν μετά την επιλογή τους.')
                prefix='ΑΡΧΕΙΟ_ΜΕΤΑ_ΥΠΟΒΟΛΗ_'+name
                target=prefix
                n=1
                while manager.layoutByName(target) is not None:
                    n+=1;target=f'{prefix}_{n:03d}'
                layout=submitted_layout(choices[name],target,text,kaeks,case['submit_code'])
                layout.setCustomProperty('dgmdy_declaration_evidence',json.dumps(
                    {key:value['sha256'] for key,value in evidence.items()}))
                if not manager.addLayout(layout):raise ValueError('Αδυναμία αποθήκευσης αντιγράφου Υποδείγματος 2.')
                project.setDirty(True)
                self._message('Δημιουργήθηκε αντίγραφο Υποδείγματος 2 για αρχειοθέτηση: '+target)
                return
            folder=QFileDialog.getExistingDirectory(self,'Φάκελος χωριστής Δήλωσης',str(dxf.parent))
            if not folder:return
            if evidence!=evidence_hashes(dxf,*paths):
                raise ValueError('Τα τεκμήρια άλλαξαν μετά την επιλογή τους.')
            for n in range(1,1000):
                output=Path(folder)/(f'{dxf.stem}_DILOSI_{n:03d}.pdf')
                if not output.exists() and not output.with_suffix('.json').exists():
                    export_declaration(output,text,evidence)
                    self._message('Δημιουργήθηκε χωριστή Δήλωση προς υπογραφή: '+str(output))
                    return
            raise ValueError('Εξαντλήθηκαν οι διαθέσιμες ονομασίες Δήλωσης.')
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,'Τελική Δήλωση',str(exc))

    def make_letter(self):
        from .deliverable_odt import EXTRA,PROFILE_KEYS,defaults_for,newer_versions,values_for,generate
        from .release_support import atomic_json
        from .case_archive import digest
        try:
            from .service_resources import resolve_resource
            selected,group,kaeks,path,case,rows,parts,audit=self._letter_context(allow_incomplete=True)
            source_hash=digest(path)
            newer=newer_versions(self._root(),path.stem)
            if newer:raise ValueError('Βρέθηκε νεότερο DXF: '+', '.join(newer)+'. Ανοίξτε το έργο με τις αντίστοιχες ενεργές πηγές. Δεν θα δημιουργηθεί διαβιβαστικό παλαιότερης έκδοσης.')
            extra_path=self._variable_file().with_name(self._variable_file().stem+'_letter.json')
            old=json.loads(extra_path.read_text(encoding='utf8')) if extra_path.exists() else {}
            import hashlib
            identity=[case.get(key,'').strip().casefold() for key in ('inspection','service','department')]
            profile_key='DGMDYGeniki32/letterProfile36/'+hashlib.sha256(json.dumps(identity).encode()).hexdigest()
            legacy_key='DGMDYGeniki32/letterProfile23/'+case.get('service','').strip().upper()
            settings=QSettings()
            profile=json.loads(str(settings.value(profile_key,settings.value(legacy_key,'{}')))) if identity[1] else {}
            shared={k:case[k] for k in ('address','phone','email','recipient') if case.get(k)}
            if shared.get('recipient') and profile.get('recipient') and shared['recipient']!=profile['recipient']:
                profile={k:v for k,v in profile.items() if not k.startswith('rec_') and k!='recipient'}
            if case.get('municipality') and 'municipality' not in old:
                old['municipality']=case['municipality']
            old=defaults_for(case,{**shared,**profile},old)
            dlg=QDialog(self);dlg.setWindowTitle('Διαβιβαστικό LibreOffice — '+path.stem);dlg.resize(780,850)
            layout=QVBoxLayout(dlg);info=QLabel('ΚΑΕΚ: '+', '.join(kaeks)+'\nDKAMK: '+', '.join(sorted({p['DKA_DKAMK'] for p in parts}))+'\nΤα υπόλοιπα κοινά στοιχεία αντλούνται από τις μεταβλητές της υπόθεσης.');info.setWordWrap(True);layout.addWidget(info)
            from qgis.PyQt.QtWidgets import QScrollArea
            scroll=QScrollArea();scroll.setWidgetResizable(True);fields=QWidget();form=QFormLayout(fields);scroll.setWidget(fields);layout.addWidget(scroll);edits={}
            for k,label in EXTRA.items():
                e=QLineEdit(str(old.get(k,'')));form.addRow(label,e);edits[k]=e
                if k in ('inspection_full','directorate_full'):e.setReadOnly(True)
            label=QLabel('Τα ελλιπή πεδία μένουν κενά. Ελέγξτε και συμπληρώστε το επεξεργάσιμο ODT στο LibreOffice Writer πριν από χρήση.');label.setWordWrap(True);layout.addWidget(label)
            actions=QHBoxLayout();save=QPushButton('Αποθήκευση πεδίων');produce=QPushButton('Παραγωγή ODT');cancel=QPushButton('Άκυρο')
            for button in (save,produce,cancel):actions.addWidget(button)
            layout.addLayout(actions)
            cancel.clicked.connect(dlg.reject)
            save.clicked.connect(dlg.accept)
            produce.clicked.connect(lambda:dlg.done(2))
            choice=dlg.exec_()
            if choice not in (QDialog.Accepted,2):return
            extra={k:e.text().strip() for k,e in edits.items()}
            atomic_json(extra_path,extra)
            if choice==QDialog.Accepted:
                self._message('Αποθηκεύτηκαν τα πεδία του διαβιβαστικού.')
                return
            dkamks=sorted({p['DKA_DKAMK'] for p in parts})
            warnings=[]
            values=values_for(case,extra,path.stem,kaeks,dkamks,warnings=warnings)
            template=resolve_resource(self._root(),'odt')
            if source_hash!=digest(path):
                raise ValueError('Το ενεργό DXF άλλαξε πριν από την παραγωγή.')
            submitted=(case.get('state')=='submitted' and bool(values['KAHY']) and bool(values['AHY_DAY']) and bool(values['AHY_YEAR']))
            if submitted:
                submitted=QMessageBox.question(self,'Επιβεβαίωση υποβολής','Επιβεβαιώνετε από πραγματικό ΑΗΥ ότι η υπόθεση έχει υποβληθεί με τον συγκεκριμένο ΚΑΗΥ και ημερομηνία;',QMessageBox.Yes|QMessageBox.No)==QMessageBox.Yes
            out=generate(template,path.parent/'DIAVIVASTIKO',values,submitted=submitted)
            if identity[1]:
                QSettings().setValue(profile_key,json.dumps({k:extra[k] for k in PROFILE_KEYS},ensure_ascii=False))
            atomic_json(out.with_suffix('.json'),{'case':self._case_name(),'code':path.stem,'status':'GENERATED','source_dxf':str(path),'source_dxf_sha256':source_hash,'generated_at':datetime.now().isoformat()})
            self._message('Δημιουργήθηκε: '+str(out))
            if warnings:
                self._message('Ενημέρωση για συμπλήρωση του ODT:\n'+'\n'.join(warnings))
            self.scan_outputs()
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(out)))
        except Exception as exc:
            self._log_case_error('LETTER_ERROR',traceback.format_exc())
            QMessageBox.warning(self,'Διαβιβαστικό ODT',str(exc) if isinstance(exc,(ValueError,FileNotFoundError))
                                else 'Η δημιουργία διαβιβαστικού απέτυχε. Ελέγξτε την τεχνική καταγραφή της υπόθεσης.')

    def _refresh_active_dxf_report(self,path,kaeks,checked=None):
        from .dgmdy_dxf_validator import run_validation,save_report
        if checked is None:
            checked=run_validation(path,expected_kaek=kaeks,
                                   source_kaek_geometries=self._selected_kaek_geometry(),
                                   workspace_root=self._root())
            save_report(checked,path.parent)
        self.dxf_report=checked
        self.latest_dxf=str(path)
        self.dxf_status.setText('Ενεργό DXF — εσωτερικός έλεγχος: '+checked['overall'])
        self.dxf_results.setPlainText(str(path)+'\n'+json.dumps(checked,ensure_ascii=False,indent=2))
        return checked

    def make_technical_review(self, *, kyrosh_only=False, production=False, automatic=False):
        from .technical_review import candidate,existing_kyrosh,vertex_review
        from .dynamic_a2 import _source,_poly_groups,GeometryBackend,part_id,CLAIMS
        from .dgmdy_dxf_validator import run_validation,save_report
        from .compact_tables import coordinate_audit
        from .release_support import atomic_json
        from qgis.core import QgsGeometry,QgsPointXY
        try:
            selected,group,kaeks,path,case,rows,parts,audit=self._letter_context(base_only=True)
            from .eco_registry import inventory
            counts,issues=inventory(path)
            area=[k for k in ('AREA_A','AREA_D') if k in counts]
            if len(area)!=1:raise ValueError('Απαιτείται χωριστή επιβεβαίωση AREA_A / AREA_D.')
            if not re.search(r'\d',case.get('ratification','')):raise ValueError('Απαιτείται πραγματική απόφαση κύρωσης με αριθμό ή ΦΕΚ, όχι δοκιμαστικό κείμενο.')
            if production:
                active=self._case_dxf(group.lstrip('_')) or path
                if existing_kyrosh(active)==case['ratification'].strip():
                    self.layout_status.setPlainText('Η απόφαση κύρωσης είναι ίδια με το ενεργό DXF. Δεν δημιουργήθηκε νέα έκδοση.')
                    return
            mode=('Θα προστεθεί μόνο KYROSH.' if kyrosh_only else
                  'Διαγνωστικό AREA TEXT και KYROSH. Ο επίσημος έλεγχος έχει απορρίψει TEXT στο AREA_A.')
            purpose='Νέα ενεργή αριθμημένη έκδοση προς έλεγχο.' if production else 'Το αντίγραφο προορίζεται για τεχνική δοκιμή.'
            prompt='Πηγή: '+str(path)+'\n'+mode+'\nΕπίπεδο '+area[0]+' — επιβεβαιώστε την ταξινόμηση.\nΑπόφαση κύρωσης: '+case['ratification']+'\nΕπιβεβαιώστε την πραγματική απόφαση της ενεργής υπόθεσης. '+purpose+' Συνέχεια;'
            if not automatic and QMessageBox.question(self,'Έλεγχος DXF',prompt,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            class Geo:
                @staticmethod
                def polygon(pts):return GeometryBackend.polygon([pts])
                @staticmethod
                def difference(a,b):return GeometryBackend.difference_area(a,b)+GeometryBackend.difference_area(b,a)
                @staticmethod
                def interior(g):
                    p=g.pointOnSurface().asPoint();return (p.x(),p.y())
                @staticmethod
                def contains(g,pt):return g.contains(QgsGeometry.fromPointXY(QgsPointXY(*pt)))
            part_geoms={} if kyrosh_only else _poly_groups(_source(selected,'FOREST_DD_IN_KAEK',group),'PART_ID',part_id)
            if production:
                if set(re.findall(r'\d{12}',case.get('kaek','')))!=set(kaeks):
                    raise ValueError('Η απόφαση κύρωσης πρέπει να επιβεβαιωθεί στα στοιχεία των ενεργών ΚΑΕΚ.')
                if area!=['AREA_A'] or counts['AREA_A'].get('TEXT'):
                    raise ValueError('Η κανονική παραγωγή KYROSH απαιτεί AREA_A χωρίς TEXT. Το AREA_D παραμένει προς επαλήθευση.')
                from .active_dxf import activate,reserve
                dest=reserve(self._root(),path)
                result=candidate(active,dest,{},Geo,case['ratification'],kaeks,area[0],kyrosh_only=True,replace_kyrosh=True)
                checked=run_validation(dest,expected_kaek=kaeks,source_kaek_geometries=self._selected_kaek_geometry(),workspace_root=self._root())
                save_report(checked,dest.parent)
                from .case_archive import digest
                if digest(active)!=result['source_sha256']:
                    raise ValueError('Το προηγούμενο DXF άλλαξε κατά την παραγωγή.')
                activate(self._root(),self._case_name(),path,dest,{**result,'source_sha256':digest(path)})
                self._refresh_active_dxf_report(dest,kaeks,checked)
                self.layout_status.setPlainText('Ενεργό DXF προς έλεγχο: '+str(dest)+'\nSHA-256: '+result['candidate_sha256']+
                    '\n'+json.dumps(checked['counts'],ensure_ascii=False)+
                    '\nΔημιουργήστε τις χαρτοσυνθέσεις της νέας ενεργής έκδοσης στο Βήμα 06. Οι προηγούμενες παραμένουν διαθέσιμες.'+
                    '\nΑπαιτείται χωριστός επίσημος έλεγχος.')
                return
            base=self._root()/'05_exports'/'TECH_REVIEW'/self._case_name()/path.stem
            for n in range(1,1000):
                folder=base/f'review{n:03d}'
                try:folder.mkdir(parents=True,exist_ok=False);break
                except FileExistsError:continue
            else:raise ValueError('Εξαντλήθηκαν οι εκδόσεις ελέγχου.')
            dest=folder/path.name
            report={'source':str(path),'status':'REVIEW_ONLY','vertex_comparison':vertex_review(rows[CLAIMS],path),'coordinate_warnings':coordinate_audit(rows),'vertex_audit':audit}
            atomic_json(folder/'VERTEX_REVIEW.json',report)
            try:
                additions=candidate(path,dest,part_geoms,Geo,case['ratification'],kaeks,area[0],kyrosh_only=kyrosh_only)
                report['candidate']=additions
                checked=run_validation(dest,expected_kaek=kaeks,source_kaek_geometries=self._selected_kaek_geometry(),workspace_root=self._root())
                save_report(checked,folder);report['check_counts']=checked['counts']
                atomic_json(folder/'TECH_REVIEW.json',report)
                self.layout_status.setPlainText('ΔΟΚΙΜΑΣΤΙΚΟ DXF: '+str(dest)+'\nAREA TEXT: '+str(additions['added_area_texts'])+' | KYROSH: 1\n'+json.dumps(checked['counts'],ensure_ascii=False)+'\nΑναφορά κορυφών: '+str(folder/'VERTEX_REVIEW.json')+'\nΟΧΙ ΓΙΑ ΥΠΟΒΟΛΗ. Ο RC20 και τα αρχικά παραδοτέα δεν άλλαξαν.')
            except Exception as exc:
                self._log_case_error('TECH_REVIEW_ERROR',traceback.format_exc())
                self.layout_status.setPlainText('Δοκιμή DXF δεν ολοκληρώθηκε: '+str(exc)+'\nΑποθηκεύτηκε μόνο η αναφορά κορυφών: '+str(folder/'VERTEX_REVIEW.json'))
        except Exception as exc:self.layout_status.setPlainText('Τεχνικός έλεγχος: '+str(exc))

    def reopen_archive_qpt(self):
        project=QgsProject.instance()
        if not project.fileName():
            return self._message('Ανοίξτε πρώτα το αντίστοιχο αρχειοθετημένο QGZ.')
        path,_=QFileDialog.getOpenFileName(self,'Επιλογή αρχειοθετημένου QPT',
                                          str(Path(project.fileName()).parent),'QGIS (*.qpt)')
        if not path:
            return
        try:
            from .reconnect_qpt import reconnect_qpt
            layout=reconnect_qpt(path,project)
            manager=project.layoutManager()
            name=layout.name()+' — Ανάκτηση'
            candidate=name
            number=2
            while manager.layoutByName(candidate) is not None:
                candidate=f'{name} {number}'
                number+=1
            layout.setName(candidate)
            if not manager.addLayout(layout):
                raise ValueError('Δεν προστέθηκε το αντίγραφο της χαρτοσύνθεσης.')
            self._message('Επανασυνδέθηκε: '+candidate)
        except (OSError,ValueError) as exc:
            self._message(str(exc))

    def open_case_archive(self):
        from .case_archive import case_manifests, manifest_folder
        records=case_manifests(self._root(),self._case_name())
        if records:QDesktopServices.openUrl(QUrl.fromLocalFile(str(manifest_folder(records[-1][0]))))
        else:self._message('Δεν υπάρχει ακόμη συγκεντρωτικός φάκελος της υπόθεσης.')

    def attach_official_check(self):
        from .case_archive import digest
        from .official_check import store_official_check
        try:
            _,_,_,group,_,_=self._active_rc20()
            dxf=self._case_dxf(group.lstrip('_'))
            if dxf is None:
                raise ValueError('Δεν βρέθηκε ενεργό DXF για την υπόθεση.')
            identity=digest(dxf)
            pdf,_=QFileDialog.getOpenFileName(self,'PDF επίσημου ηλεκτρονικού ελέγχου',str(dxf.parent),'PDF (*.pdf)')
            if not pdf:return
            prompt=('Επιβεβαιώστε ότι το PDF αφορά τον επίσημο έλεγχο του '+dxf.name+
                    ' με τοπικό SHA-256 '+identity+'. Η καταχώριση δεν αποτελεί ΑΗΥ ή οριστική υποβολή.')
            if QMessageBox.question(self,'Συσχέτιση επίσημου ελέγχου',prompt,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            store_official_check(self._root(),self._case_name(),dxf,pdf,identity)
            self._message('Καταχωρίστηκε το PDF επίσημου ελέγχου για '+dxf.name+'.')
        except (OSError,ValueError) as exc:
            QMessageBox.warning(self,'Επίσημος ηλεκτρονικός έλεγχος',str(exc))

    def archive_deliverables(self):
        from qgis.core import QgsLayoutExporter
        from qgis.PyQt.QtWidgets import QInputDialog
        from .case_archive import archive_case, digest, existing_archive_group, geographic_base, ordered_group
        from .allocation_archive import allocation_archive_sources
        from .layout_names import matches, unique_name
        try:
            selected,group,kaeks,path,case,rows,parts,audit=self._letter_context()
            code=path.stem;project=QgsProject.instance();layouts=[]
            dxf_hash=digest(path)
            legacy_hash=dxf_hash if code.lower()==group.lstrip('_').lower() else ''
            raw_order=self.kaek_input.toPlainText()
            try:kaek_group,ordered=ordered_group(raw_order,kaeks)
            except ValueError:
                raw_order,ok=QInputDialog.getMultiLineText(self,'Σειρά ΚΑΕΚ για αρχειοθέτηση','Καταχωρίστε τα ενεργά ΚΑΕΚ με την επιθυμητή σειρά (πρώτο = όνομα φακέλου):', '\n'.join(kaeks))
                if not ok:return
                kaek_group,ordered=ordered_group(raw_order,kaeks)
                self.kaek_input.setPlainText(raw_order)
            (self._root()/'05_exports'/'PARADOTEA').mkdir(parents=True,exist_ok=True)
            kaek_group=existing_archive_group(self._root(),self._case_name(),case.get('tk',''),kaek_group,ordered)
            target=geographic_base(self._root(),case.get('tk',''),kaek_group,code)
            primary=next(l for l in selected if l.name().upper()==('WORK_SELECTED'+group).upper())
            def correct_map(layout):
                maps=[i for i in layout.items() if isinstance(i,QgsLayoutItemMap)]
                return bool(maps and primary.id() in {l.id() for l in max(maps,key=lambda m:m.sizeWithUnits().width()*m.sizeWithUnits().height()).layers()})
            for no in (1,2):
                candidates=[l for l in project.layoutManager().layouts() if isinstance(l,QgsPrintLayout) and
                    matches(l.name(),no,code) and
                    str(l.customProperty('dgmdy_case',self._case_name()))==self._case_name() and
                    str(l.customProperty('dgmdy_code',code))==code and
                    (l.customProperty('dgmdy_dxf_sha256','') or legacy_hash)==dxf_hash and correct_map(l)]
                if not candidates:
                    continue
                name,ok=QInputDialog.getItem(self,'Χάρτης υπόθεσης','Επιλέξτε ελεγμένο Υπόδειγμα '+str(no),[l.name() for l in candidates],len(candidates)-1,False)
                if not ok:return
                layouts.append((no,next(l for l in candidates if l.name()==name)))
            letters=[]
            for odt in (path.parent/'DIAVIVASTIKO').glob(code+'_DIAVIVASTIKO_*.odt'):
                meta=odt.with_suffix('.json')
                if meta.is_file():
                    data=json.loads(meta.read_text(encoding='utf8'))
                    if (data.get('case')==self._case_name() and data.get('code')==code
                            and Path(data.get('source_dxf','')).resolve()==path.resolve()
                            and data.get('source_dxf_sha256',legacy_hash)==dxf_hash
                            and data.get('status') in ('DRAFT','REVIEW','GENERATED')):
                        letters.append(odt)
            letter=None
            if letters:
                name,ok=QInputDialog.getItem(self,'Διαβιβαστικό','Επιλέξτε ODT της υπόθεσης',[p.name for p in sorted(letters)],len(letters)-1,False)
                if not ok:return
                letter=next(p for p in letters if p.name==name)
            prompt='Φάκελος: '+str(target)+'\nΕπιβεβαιώστε τις επιλεγμένες χαρτοσυνθέσεις και τα διαθέσιμα παραδοτέα.'
            if len(layouts)<2:
                prompt+='\nΔιαθέσιμα Υποδείγματα της ενεργής έκδοσης: '+str(len(layouts))+'/2. Θα καταγραφούν όσα υπάρχουν.'
            if QMessageBox.question(self,'Αρχειοθέτηση υπόθεσης',prompt,QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:return
            if digest(path)!=dxf_hash:raise ValueError('Το ενεργό DXF άλλαξε πριν την αρχειοθέτηση.')
            def render(folder):
                if case.get('dossier')==code:
                    from .release_support import atomic_json
                    atomic_json(folder/'CASE_VARIABLES.json',case)
                old_names=[l.name() for _,l in layouts]
                was_dirty_before=project.isDirty()
                try:
                    for no,layout in layouts:
                        other_names=[l.name() for l in project.layoutManager().layouts() if l is not layout]
                        # Keep existing canonical names; convert legacy names in archived snapshot.
                        if not layout.name().startswith('ΥΠΟΔΕΙΓΜΑ_'+str(no)+'_'+code):
                            layout.setName(unique_name(no,code,other_names))
                    render_named(folder)
                finally:
                    for (_,layout),old in zip(layouts,old_names):
                        if layout.name()!=old:layout.setName(old)
                    project.setDirty(was_dirty_before)
            def render_named(folder):
                for no,layout in layouts:
                    if not layout.saveAsTemplate(str(folder/(code+'_YPOD_'+str(no)+'.qpt')),QgsReadWriteContext()):raise ValueError('Αποτυχία αποθήκευσης QPT')
                    settings=QgsLayoutExporter.PdfExportSettings();settings.dpi=200
                    settings.forceVectorOutput=False
                    if hasattr(Qgis,'TextRenderFormat') and hasattr(settings,'textRenderFormat'):settings.textRenderFormat=Qgis.TextRenderFormat.AlwaysText
                    name=code+'_YPOD_1.pdf' if no==1 else code+'.pdf'
                    result=QgsLayoutExporter(layout).exportToPdf(str(folder/name),settings)
                    if result!=QgsLayoutExporter.Success:raise ValueError('Αποτυχία PDF '+name+': '+str(result))
                # Save an editable snapshot of the current project, not an overwrite
                # of the working QGZ. Stage and final archive share the same depth.
                original_name=project.fileName();was_dirty=project.isDirty();storage=project.filePathStorage()
                try:
                    project.setFilePathStorage(Qgis.FilePathType.Absolute)
                    if not project.write(str(folder/(code+'.qgz'))):raise ValueError('Αποτυχία αποθήκευσης στιγμιοτύπου QGIS')
                finally:
                    project.setFilePathStorage(storage);project.setFileName(original_name);project.setDirty(was_dirty)
            sources={path.name:path}
            if letter:
                sources.update({letter.name:letter,letter.with_suffix('.json').name:letter.with_suffix('.json')})
            field_record=self._variable_file().with_name(self._variable_file().stem+'_letter.json')
            if field_record.is_file():
                sources['LETTER_FIELDS.json']=field_record
            from .official_check import official_check_sources
            sources.update(official_check_sources(self._root(),self._case_name(),path))
            gpkg=Path(primary.source().split('|')[0]);sources[gpkg.name]=gpkg
            if any(l.isEditable() and l.isModified() for l in selected):raise ValueError('Αποθηκεύστε ή αναιρέστε τις εκκρεμείς επεξεργασίες των πηγών πριν την αντιγραφή.')
            sources.update(allocation_archive_sources(self._root(),self._case_name(),group.lstrip('_'),project))
            from .allocation_archive import rc20_table_sources
            base_dxf=self._case_dxf(group.lstrip('_'),base_only=True)
            table_sources, table_origin=rc20_table_sources(gpkg,base_dxf)
            sources.update(table_sources)
            variables=self._variable_file();sources['CASE_VARIABLES.json']=variables
            checkdir=self._root()/'10_app_logs'/'cases'/self._case_name()/'DXF_CHECKS'
            for ext in ('.txt','.json'):
                p=checkdir/(code+'_DXF_CHECK'+ext)
                if not p.is_file():
                    p=path.parent/(code+'_DXF_CHECK'+ext)
                if p.is_file():sources[p.name]=p
            identity_report=path.parent/(code+'_VERSION.json')
            if identity_report.is_file():sources[identity_report.name]=identity_report
            folder,manifest=archive_case(self._root(),self._case_name(),code,sources,render,metadata={'project':project.fileName(),'layouts':[l.name() for _,l in layouts],'kaeks':ordered,'vertex_audit':audit,'rc20_table_origin':table_origin,'qpt_note':'Το QGZ χρησιμοποιεί σχετικές διαδρομές για τις πηγές εντός PARADOTEA. Οι εξωτερικές εξαρτήσεις καταγράφονται χωριστά. Τα QPT δεν επανασυνδέονται αυτόματα.','signature_verified_by_plugin':False},community=case['tk'],group=kaek_group,available_layouts=tuple(no for no,_ in layouts))
            warning='\nΠΡΟΣΟΧΗ: PDF + DXF πάνω από 10.000.000 bytes.' if manifest['dxf_pdf_bytes']>10000000 else ''
            self._message('Ενιαίος φάκελος υπόθεσης: '+str(folder)+warning)
            self.outputs_info.setPlainText(str(folder)+'\n'+ '\n'.join(manifest['files'])+warning)
            dependencies=manifest['qgz_external_dependencies']
            if dependencies:
                labels={'layer':'Επίπεδο','layout_picture':'Εικόνα χαρτοσύνθεσης'}
                detail='\n'.join(labels[item['kind']]+' — '+item['name'] for item in dependencies)
                self.outputs_info.append('\nΕξαρτήσεις QGZ εκτός του φορητού αρχείου:\n'+detail)
                self._message('Το QGZ έχει εξαρτήσεις που απαιτούν πρόσβαση εκτός του φορητού PARADOTEA.')
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        except Exception as exc:QMessageBox.warning(self,'Αρχειοθέτηση υπόθεσης',str(exc))

    def scan_outputs(self):
        from .case_archive import case_manifests, manifest_folder
        records=case_manifests(self._root(),self._case_name())
        lines=['ΠΑΡΑΔΟΤΕΑ ΕΞΕΤΑΖΟΜΕΝΗΣ ΥΠΟΘΕΣΗΣ:',self._case_name()]
        if not records:lines.append('Δεν έχει δημιουργηθεί συγκεντρωτικός φάκελος. Πατήστε «Συγκέντρωση DXF, χαρτών, PDF και ODT υπόθεσης».')
        for p,data in records:
            lines.append('\n'+str(manifest_folder(p))+' — '+data.get('status','Άγνωστη κατάσταση'))
            files=list(data.get('files',{}))
            for label,check in (
                ('DXF',lambda n:n.lower().endswith('.dxf')),
                ('PDF',lambda n:n.lower().endswith('.pdf')),
                ('ODT',lambda n:n.lower().endswith('.odt')),
                ('QPT',lambda n:n.lower().endswith('.qpt')),
                ('GeoPackage',lambda n:n.lower().endswith('.gpkg')),
                ('Πίνακες CSV',lambda n:n.lower().endswith('.csv')),
                ('Αναφορές DXF',lambda n:'DXF_CHECK' in n.upper()),
            ):
                count=sum(check(n) for n in files)
                lines.append(f'{label}: {count} καταχωρισμένα στο μητρώο (όχι πιστοποίηση)')
            lines.extend('  '+n for n in files)
        lines.append('Προσχέδια προς έλεγχο — όχι πιστοποίηση υποβολής.')
        self.outputs_info.setPlainText('\n'.join(lines))

    def _open_folder(self,relative):
        folder=self._root()/relative
        if folder.is_dir():QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        else:self._message('Δεν υπάρχει φάκελος: '+str(folder))

    def _state_path(self):
        root=self._root()
        case=self._case_name()
        if not root.is_dir() or not case:return None
        return root/'10_app_logs'/'cases'/case/'wizard_state.json'

    def _save_state(self,*args,production_completed=False):
        if not hasattr(self,'case_edit'):return
        p=self._state_path()
        if p is None:return
        try:
            p.parent.mkdir(parents=True,exist_ok=True)
            record={'wizard_version':TEST_VERSION,'step':self.step,'case_title':self.case_edit.text(),
                    'saved_at':datetime.now().isoformat(timespec='seconds'),
                    'project_path':QgsProject.instance().fileName(),
                    'run_completed_in_session':self.run_completed,
                    'final_ack':self.final_ack.isChecked() if hasattr(self,'final_ack') else False,
                    'dxf_report_file':self.latest_dxf,
                    'dxf_precheck_status':self.dxf_report.get('overall') if self.dxf_report else 'NOT_CHECKED'}
            if production_completed:
                record['production_completed_at']=record['saved_at']
            elif p.is_file() and record['final_ack']:
                try:
                    prior=json.loads(p.read_text(encoding='utf8'))
                except (OSError,ValueError):
                    prior={}
                if (prior.get('production_completed_at') and
                        all(prior.get(k)==record[k] for k in ('project_path','dxf_report_file','dxf_precheck_status'))):
                    record['production_completed_at']=prior['production_completed_at']
            p.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
        except OSError:pass

    def _restore_state(self):
        root=self._root()
        if root.is_dir():self.refresh_data()
        # State is per case. No silent resume after QGIS restart; require rechecking layers.

    def _message(self,detail):
        self.msg.append(str(detail).replace('\n','<br/>'))
