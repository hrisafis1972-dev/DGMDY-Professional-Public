"""Presentation and contextual help only. Does not execute workflow actions."""
from qgis.PyQt.QtCore import QObject, QEvent, Qt
from qgis.PyQt.QtWidgets import (QLabel, QPushButton, QLineEdit, QTextEdit, QComboBox,
                                 QCheckBox, QFrame, QVBoxLayout, QScrollArea, QWidget, QAbstractSpinBox)

FOREST_STYLE = """
QDialog { background: #f3f7f3; color: #233b30; }
QWidget#dgmdyPage { background: #f8faf8; }
QScrollArea#dgmdyScroll { border: 1px solid #d5e0d7; border-radius: 6px; background: #f8faf8; }
QLabel { color: #263d32; }
QLabel#dgmdyTitle { color: #1c5139; font-size: 19px; font-weight: 700; }
QLabel#dgmdyHeading { color: #1c5139; font-size: 15px; font-weight: 700; }
QLabel#dgmdySection { color: #315e46; font-weight: 700; padding-top: 6px; }
QLabel#dgmdyWarning { color: #88451d; background: #fff3e5; border: 1px solid #e6ccac; border-radius: 5px; padding: 5px; font-weight: 600; }
QFrame#dgmdyHelp { background: #e6f0e8; border: 1px solid #b9d1c0; border-radius: 6px; }
QLabel#dgmdyHelpTitle { color: #214f38; font-weight: 700; }
QLabel#dgmdyHelpText { color: #213e2f; }
QPushButton { color: #244b36; background: #ffffff; border: 1px solid #9fb9a6; border-radius: 5px; padding: 5px 9px; text-align: center; }
QPushButton:hover { background: #e5f1e7; border-color: #4a805c; }
QPushButton:focus { border: 2px solid #397448; padding: 4px 8px; }
QPushButton:pressed { background: #d3e6d7; }
QPushButton:disabled { background: #ecefec; color: #66756a; border-color: #c9d1ca; }
QPushButton[primary="true"] { background: #326748; border-color: #326748; color: white; font-weight: 600; }
QPushButton[primary="true"]:hover { background: #28573c; }
QPushButton[primary="true"]:focus { border-color: #a7d7a8; }
QPushButton[primary="true"]:disabled { background: #ecefec; border-color: #c9d1ca; color: #66756a; }
QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget { color: #223b2e; background: white; border: 1px solid #b4c7b9; border-radius: 4px; padding: 4px; selection-background-color: #397448; selection-color: white; }
QLineEdit:focus, QTextEdit:focus, QComboBox:focus { border-color: #397448; }
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled { background: #e9eee9; color: #55665a; }
QCheckBox { color: #233b30; spacing: 6px; }
QProgressBar { background: #e0ebe2; color: #203d2d; border: 1px solid #aebfb2; border-radius: 4px; text-align: center; min-height: 18px; }
QProgressBar::chunk { background: #7ab68b; border-radius: 3px; }
QToolTip { color: #253e2e; background: #f4fbf1; border: 1px solid #739a7e; padding: 5px; }
"""

STEP_HELP = (
    "Νέα υπόθεση: επιλέξτε φάκελο και κωδικό, ελέγξτε την ετοιμότητα. Για ήδη παραχθέντα αποτελέσματα χρησιμοποιήστε τη Συνέχεια στο Βήμα 06.",
    "Επιλέξτε το αρχείο ΚΑΕΚ. Αν δεν υπάρχει στη λίστα, προσθέστε το. Με τη φόρτωση καθαρού έργου ανοίγουν τα δεδομένα εργασίας.",
    "Επικολλήστε 1–20 δωδεκαψήφιους ΚΑΕΚ και πατήστε Εύρεση και επιλογή. Εναλλακτικά επιλέξτε στον χάρτη και ελέγξτε την επιλογή.",
    "Πατήστε Έλεγχος προϋποθέσεων. Διαβάστε τα ευρήματα· διορθώστε τις ελλείψεις πριν προχωρήσετε.",
    "Επιβεβαιώστε τον δοκιμαστικό χαρακτήρα, εκτελέστε RC20 και διαβάστε τον ανεξάρτητο έλεγχο DXF. Δεν πρόκειται για αποδοχή της πλατφόρμας.",
    "Συμπληρώστε τα στοιχεία και τον ΚΑΗΥ, ελέγξτε κατανομή και κορυφές. Δημιουργήστε τα ολοκληρωμένα υποδείγματα και το ODT. Ελέγξτε τους χάρτες πριν μεταβείτε στο Βήμα 07.",
    "Ελέγξτε τα παραδοτέα και συγκεντρώστε τα στην υπόθεση. Τυχόν PDF επίσημου ελέγχου είναι προαιρετικό. Ολοκλήρωση μετά τους χειροκίνητους ελέγχους, χωρίς ΑΗΥ.",
)

BUTTON_HELP = {
    'Επιλογή φακέλου…':'Επιλέξτε τον DGMDY_PORTABLE ή τον γονικό φάκελο. Αν λείπει, δημιουργείται ο υποφάκελος DGMDY_PORTABLE.',
    'Έλεγχος ετοιμότητας / εγκατάσταση βοηθητικών αρχείων':'Δημιουργεί τους απαραίτητους φακέλους και προσθέτει μόνο βοηθητικά αρχεία που λείπουν. Δεν αντικαθιστά τα υπάρχοντα.',
    'Αρχική παραμετροποίηση':'Ελέγξτε εθνόσημο SVG, ODT, επίσημο DXF Πίνακα Α και τοπικά υπηρεσιακά προφίλ.',
    'Επιβεβαίωση υπηρεσιακών στοιχείων':'Συμπληρώστε ή ανακτήστε υπηρεσιακό προφίλ, και επιβεβαιώστε τα στοιχεία για τη συγκεκριμένη υπόθεση.',
    'Συνέχεια στο Βήμα 06 από υπάρχοντα αποτελέσματα RC20':'Για ανάκτηση υπάρχουσας υπόθεσης με σωστό έργο και ΚΑΕΚ. Δεν εκτελεί ξανά τον RC20.',
    'Ανανέωση διαθέσιμων ΚΑΕΚ':'Ενημερώνει τη λίστα από τον φάκελο 02_data χωρίς νέα φόρτωση.',
    'Προσθήκη αρχείου ΚΑΕΚ…':'Εισάγετε έγκυρο GeoPackage πολυγώνων σε ΕΓΣΑ87, με πεδίο ΚΑΕΚ τύπου κειμένου.',
    'Φόρτωση καθαρού έργου':'Δημιουργεί έργο με το επιλεγμένο αρχείο ΚΑΕΚ και τον δασικό χάρτη. Απαιτεί επιβεβαίωση πριν αντικαταστήσει το ανοικτό έργο.',
    'Εύρεση και επιλογή ΚΑΕΚ':'Αναζητά ακριβείς 12ψήφιους αριθμούς, ελέγχει ελλείψεις/διπλότυπα και επιλέγει μόνο αν βρεθούν όλοι.',
    'Καθαρισμός λίστας και επιλογής':'Καθαρίζει την εισαγωγή και την επιλογή στον χάρτη. Απαιτείται νέα επιλογή και έλεγχος.',
    'Επιλογή στον χάρτη':'Ενεργοποιεί το εργαλείο επιλογής QGIS. Επιλέξτε 1–20 γεωτεμάχια και επιστρέψτε στον οδηγό.',
    'Έλεγχος επιλογής':'Ελέγχει την τρέχουσα επιλογή και εμφανίζει τα στοιχεία της. Δεν εκτελεί ανάλυση.',
    'Έλεγχος προϋποθέσεων':'Ελέγχει πηγές, CRS, γεωμετρίες και απαραίτητα δεδομένα πριν από τον RC20.',
    'ΕΚΤΕΛΕΣΗ RC20 — ΔΟΚΙΜΗ QGIS 3.44':'Εκτελεί δοκιμαστική ανάλυση και παράγει DXF/πίνακες. Προηγείται επιτυχής έλεγχος και ρητή αποδοχή δοκιμής.',
    'Επιλογή DXF και ανεξάρτητος έλεγχος':'Επιλέξτε αρχείο DXF για εσωτερικό έλεγχο layer, τύπων και γεωμετρίας. Δεν το τροποποιεί.',
    'Έλεγχος νεότερου DXF':'Ελέγχει το νεότερο αναγνωρισμένο DXF της υπόθεσης. Ελέγξτε ποια έκδοση εμφανίζεται.',
    'Επιλογή επίσημου DXF Πίνακα Α':'Επιλέξτε το αυθεντικό υπόδειγμα από το Ελληνικό Κτηματολόγιο, όχι DXF άλλης υπόθεσης.',
    'Δοκιμή επίσημου προτύπου σε υπάρχον DXF (χωρίς νέο RC20)':'Συγκρίνει υπάρχον DXF με το επίσημο πρότυπο. Δεν επαναλαμβάνει γεωμετρική παραγωγή.',
    'Στοιχεία υπόθεσης / μεταβλητές — καταχώριση και έλεγχος':'Καταχωρίστε αγωγή, περιοχή, Δήμο/ΔΕ/ΔΚ, στοιχεία υπογραφής και κύρωση. Επιβεβαιώστε τη διοικητική υπαγωγή και τον ΚΑΗΥ μόνο όταν είναι γνωστός.',
    'Έλεγχος κατανομής μορφών και υποψήφιων ΕΞ':'Προβάλλει την κατανομή ανά ΚΑΕΚ, τις επικαλύψεις, τα κενά και τις διαφορές. Επιβεβαιώστε ΕΞ μόνο με πραγματική τεκμηρίωση.',
    'Πηγή ΚΑΕΚ υποβάθρου χαρτών (όλα τα γεωτεμάχια)':'Προαιρετική πλήρης πηγή των όμορων ΚΑΕΚ για εμφάνιση στους χάρτες. Δεν συμμετέχει στη γεωμετρία ή στο DXF.',
    'Έλεγχος αντιστοίχισης ΚΑΕΚ / τμημάτων / κορυφών (χωρίς αλλαγές)':'Διασταυρώνει πίνακες, αρίθμηση και γεωμετρικές πηγές. Δεν αλλάζει αποτελέσματα.',
    'Δημιουργία χαρτοσυνθέσεων Υπόδειγμα 1 και 2 (προσχέδια)':'Δημιουργεί επεξεργάσιμες χαρτοσυνθέσεις από επιβεβαιωμένα στοιχεία και πηγές. Ελέγξτε οπτικά πριν την εξαγωγή PDF.',
    'Ολοκληρωμένα Υποδείγματα 1 και 2 με ΚΑΗΥ — προς υπογραφές':'Δημιουργεί τα δύο υποδείγματα με τον ΚΑΗΥ και τη δήλωση στο Υπόδειγμα 2. Ελέγξτε οπτικά πριν την εξαγωγή PDF.',
    'Προαιρετικές τεχνικές ενέργειες DXF':'Εμφανίζει εργαλεία διάγνωσης, προεπισκόπησης και διαχείρισης ενεργής έκδοσης. Δεν απαιτούνται σε κάθε υπόθεση.',
    'Ρυθμίσεις χαρτών, προσχέδιο και πρότυπα':'Προαιρετική επιλογή υποβάθρου ΚΑΕΚ, ρυθμίσεις συμβολισμού, προσχέδια και πρόσβαση σε πρότυπα.',
    'Ρυθμίσεις οικονομικού συμβολισμού':'Ρυθμίστε την εμφάνιση στους χάρτες. Δεν αλλάζει κατηγορίες, εμβαδά, κορυφές ή DXF.',
    'Επίπεδα πραγματικού DXF — Πίνακας Α / προεπισκόπηση':'Προσθέτει προσωρινή απεικόνιση των επιπέδων του πραγματικού DXF για έλεγχο.',
    'Αφαίρεση προσωρινής προεπισκόπησης DXF':'Αφαιρεί μόνο τα προσωρινά επίπεδα προεπισκόπησης, όχι το αρχείο DXF.',
    'Δοκιμαστικό DXF — AREA TEXT / KYROSH και έλεγχος κορυφών':'Δημιουργεί χωριστό διαγνωστικό DXF. Δεν μετατρέπει το δοκιμαστικό αρχείο σε αποδεκτό παραδοτέο.',
    'Δοκιμαστικό DXF — μόνο KYROSH':'Δημιουργεί χωριστό δοκιμαστικό αρχείο με την κύρωση, χωρίς νέα γεωμετρική παραγωγή.',
    'Νέα ενεργή έκδοση DXF με KYROSH':'Δημιουργεί νέα ενεργή αριθμημένη έκδοση μετά από έλεγχο κύρωσης. Επανελέγξτε ΚΑΗΥ, DXF και χάρτες για τη νέα έκδοση.',
    'Χρήση βασικού DXF RC20':'Επαναφέρει ως ενεργό το βασικό DXF μετά από επιβεβαίωση. Οι προηγούμενες εκδόσεις διατηρούνται· επανελέγξτε τον ΚΑΗΥ της ενεργής έκδοσης.',
    'Δημιουργία διαβιβαστικού LibreOffice (ODT)':'Χρησιμοποιεί κοινά στοιχεία υπόθεσης και το εγκεκριμένο ODT. FINAL με πλήρη στοιχεία και ΚΑΗΥ της ενεργής έκδοσης· REVIEW αν εκκρεμούν στοιχεία.',
    'Άνοιγμα φακέλου προτύπων χαρτών':'Ανοίγει τον φάκελο 04_layouts. Δεν αλλάζει πρότυπα.',
    'Άνοιγμα προτύπων διαβιβαστικού':'Ανοίγει τον φάκελο 06_docs με τα υπηρεσιακά πρότυπα.',
    'Άνοιγμα οδηγιών / προδιαγραφών':'Ανοίγει τον φάκελο 09_instructions με τις διαθέσιμες οδηγίες.',
    'Ανανέωση λίστας παραδοτέων':'Αναζητά τα διαθέσιμα παραδοτέα της υπόθεσης· δεν παράγει νέα αρχεία.',
    'Συγκέντρωση DXF, χαρτών, PDF και ODT υπόθεσης':'Αρχειοθετεί τα επιλεγμένα παραδοτέα και την προέλευσή τους. Ελέγξτε έκδοση και ταυτότητα αρχείων.',
    'Δημιουργία / ενημέρωση διαβιβαστικού ODT':'Δημιουργεί νέο ODT από τα κοινά στοιχεία. Ελέγξτε την κατάσταση REVIEW ή FINAL.',
    'Καταχώριση PDF επίσημου ηλεκτρονικού ελέγχου':'Προαιρετική αρχειοθέτηση πραγματικού PDF προελέγχου, εφόσον υπάρχει. Δεν είναι ΑΗΥ ούτε προϋπόθεση ολοκλήρωσης.',
    'Άνοιγμα φακέλου εξεταζόμενης υπόθεσης':'Ανοίγει το αρχείο της υπόθεσης για επιθεώρηση.',
    'Επανασύνδεση αρχειοθετημένου QPT':'Ανακτά τις αποθηκευμένες χαρτοσυνθέσεις και συνδέει τις πηγές τους χωρίς νέα εκτέλεση RC20.',
    'Άνοιγμα ιστορικού εφαρμογής':'Ανοίγει τα αρχεία καταγραφής 10_app_logs για διάγνωση.',
    'Αποθήκευση και κλείσιμο προσχεδίου':'Αποθηκεύει την κατάσταση εργασίας και κλείνει χωρίς να τη χαρακτηρίσει ολοκληρωμένη.',
    '← Προηγούμενο':'Επιστροφή στο προηγούμενο βήμα. Δεν αναιρεί τις ήδη αποθηκευμένες ενέργειες.',
    'Επόμενο →':'Μετάβαση μετά τους υπάρχοντες ελέγχους του τρέχοντος βήματος. Διαβάστε το μήνυμα αν υπάρχει εκκρεμότητα.',
    'Ολοκλήρωση':'Καταγράφει ολοκλήρωση συγκέντρωσης μόνο μετά την επιβεβαίωση χειροκίνητων ελέγχων. Δεν αποδεικνύει επίσημη αποδοχή.',
    'Επιλογή εθνοσήμου SVG και υπηρεσιακού ODT':'Επιλέξτε τα εγκεκριμένα υπηρεσιακά αρχεία. Τα ήδη έγκυρα αρχεία επαναχρησιμοποιούνται.',
    'Τοπικές προεπιλογές υπηρεσίας και συντάκτη':'Δημιουργεί φορητό προφίλ με στοιχεία υπηρεσίας και προσώπων, χωρίς στοιχεία υπόθεσης.',
    'Επιλογή / εισαγωγή υπάρχοντος προφίλ':'Επιλέξτε ρητά το κατάλληλο προφίλ ή εισαγάγετε μόνο υπηρεσιακά στοιχεία από παλαιά υπόθεση.',
    'Αποθήκευση φορητού προφίλ':'Αποθηκεύει τις υπηρεσιακές τιμές για τη συγκεκριμένη ταυτότητα, όχι ΚΑΗΥ, αγωγή ή κύρωση.',
    'Αποθήκευση μεταβλητών':'Αποθηκεύει τα επιβεβαιωμένα στοιχεία της συγκεκριμένης υπόθεσης. Δεν υποβάλλει διάγραμμα.',
    'Επιβεβαίωση επιλογής':'Αποδέχεται τη ρητή επιλογή διοικητικής υπαγωγής. Ελέγξτε τις προειδοποιήσεις και τις ονομασίες.',
    'Άκυρο':'Κλείνει χωρίς επιβεβαίωση της τρέχουσας επιλογής.',
    'Κλείσιμο':'Κλείνει το παράθυρο.',
}

FIELD_HELP = {
    'lawsuit':'Αριθμός και ημερομηνία της πραγματικής αγωγής· όχι απόφαση κύρωσης.',
    'new_lawsuit':'Συμπληρώστε μόνο εάν υπάρχει νέα αγωγή.',
    'kaek':'12 ψηφία ανά ΚΑΕΚ, χωρίς διπλότυπα. Τα στοιχεία πρέπει να συμφωνούν με την ενεργή επιλογή.',
    'location':'Τοπωνύμιο ή θέση όπως τεκμηριώνεται για τη συγκεκριμένη υπόθεση.',
    'tk':'Δημοτική/Τοπική Κοινότητα. Επιβεβαιώστε μετά τη χωρική αναγνώριση.',
    'de':'Δημοτική Ενότητα. Να συμφωνεί με τη ΔΚ και τον Δήμο.',
    'municipality':'Δήμος στη σωστή γραμματική πτώση για το διαβιβαστικό.',
    'date':'Ημερομηνία σύνταξης σε μορφή ΗΗ-ΜΜ-ΕΕΕΕ, όχι ημερομηνία υποβολής.',
    'submit_code':'Πραγματικός αριθμητικός ΚΑΗΥ της ενεργής έκδοσης, εφόσον υπάρχει.',
    'kahy_date':'Προαιρετική πραγματική ημερομηνία απόδοσης του ΚΑΗΥ, όχι ημερομηνία ΑΗΥ ή οριστικής υποβολής.',
    'dossier':'Κωδικός ενεργού διαγράμματος. Αλλάζοντας έκδοση επανελέγξτε τον ΚΑΗΥ και τα παραδοτέα.',
    'author':'Ονοματεπώνυμο του συντάκτη της υπόθεσης.',
    'capacity':'Πλήρης ιδιότητα ή ειδικότητα του συντάκτη.',
    'tee_number':'Αριθμός μητρώου ΤΕΕ, μόνο εφόσον εφαρμόζεται.',
    'address':'Ταχυδρομική διεύθυνση της επιλεγμένης υπηρεσίας.',
    'phone':'Τηλέφωνο της επιλεγμένης υπηρεσίας.',
    'email':'Υπηρεσιακή διεύθυνση ηλεκτρονικού ταχυδρομείου.',
    'recipient':'Ο πραγματικός παραλήπτης του διαβιβαστικού. Μην αντιγράφετε άσχετο παραλήπτη.',
    'service':'Πλήρης ονομασία Διεύθυνσης Δασών.',
    'inspection':'Πλήρης ονομασία Επιθεώρησης Εφαρμογής Δασικής Πολιτικής.',
    'department':'Πλήρης ονομασία Τμήματος εφόσον εφαρμόζεται.',
    'seat':'Έδρα της υπηρεσίας.',
    'supervisor':'Ονοματεπώνυμο προϊσταμένου, εφόσον απαιτείται.',
    'supervisor_role':'Ιδιότητα προϊσταμένου· συμπληρώστε μαζί με το ονοματεπώνυμο.',
    'director':'Ονοματεπώνυμο προϊσταμένου Διεύθυνσης, εφόσον απαιτείται.',
    'director_role':'Πλήρης ιδιότητα προϊσταμένου Διεύθυνσης.',
    'ratification':'Πραγματική απόφαση κύρωσης που αφορά τα επιλεγμένα ΚΑΕΚ, με αριθμό ή ΦΕΚ.',
}
from .release_support import LETTER_SERVICE_LABELS
FIELD_HELP.update({key: 'Σταθερό πεδίο της συγκεκριμένης υπηρεσιακής ταυτότητας: '+label+
                   '. Καταχωρίστε την πραγματική τιμή μία φορά.' for key,label in LETTER_SERVICE_LABELS.items()})
PRIMARY = frozenset(('Έλεγχος ετοιμότητας / εγκατάσταση βοηθητικών αρχείων','Φόρτωση καθαρού έργου',
                     'Εύρεση και επιλογή ΚΑΕΚ','Έλεγχος προϋποθέσεων','ΕΚΤΕΛΕΣΗ RC20 — ΔΟΚΙΜΗ QGIS 3.44',
                     'Στοιχεία υπόθεσης / μεταβλητές — καταχώριση και έλεγχος',
                     'Ολοκληρωμένα Υποδείγματα 1 και 2 με ΚΑΗΥ — προς υπογραφές','Δημιουργία διαβιβαστικού LibreOffice (ODT)',
                     'Συγκέντρωση DXF, χαρτών, PDF και ODT υπόθεσης','Επόμενο →','Ολοκλήρωση'))

def section(layout, text):
    label=QLabel(text);label.setObjectName('dgmdySection');label.setWordWrap(True);layout.addWidget(label)

def optional_actions(layout, title):
    button=QPushButton(title)
    button.setCheckable(True)
    button.setProperty('dgmdyOptionalToggle',True)
    content=QWidget()
    box=QVBoxLayout(content);box.setContentsMargins(0,0,0,0);box.setSpacing(6)
    content.setProperty('dgmdyOptionalContent',True)
    content.hide()
    button.toggled.connect(content.setVisible)
    layout.addWidget(button);layout.addWidget(content)
    return box

def scroll_page(stack):
    scroll=QScrollArea();scroll.setObjectName('dgmdyScroll');scroll.setWidgetResizable(True)
    page=QWidget();page.setObjectName('dgmdyPage');layout=QVBoxLayout(page)
    layout.setSpacing(6);layout.setContentsMargins(10,8,10,8)
    scroll.setWidget(page);stack.addWidget(scroll)
    return layout

class HelpPanel(QObject):
    def __init__(self,parent,layout,default=''):
        super().__init__(parent)
        self.default=default
        frame=QFrame(parent);frame.setObjectName('dgmdyHelp')
        box=QVBoxLayout(frame);box.setContentsMargins(9,5,9,5);box.setSpacing(2)
        self.heading=QLabel('Οδηγία');self.heading.setObjectName('dgmdyHelpTitle')
        self.text=QLabel(default);self.text.setObjectName('dgmdyHelpText')
        self.text.setTextFormat(Qt.PlainText);self.text.setWordWrap(True)
        box.addWidget(self.heading);box.addWidget(self.text);layout.addWidget(frame)
    def reset(self,text=None):
        if text is not None:self.default=text
        self.heading.setText('Οδηγία');self.text.setText(self.default)
    def bind(self,widget,tip,title=None):
        if not tip:return
        widget.setToolTip(tip)
        widget.setWhatsThis(tip)
        widget.setAccessibleDescription(tip)
        widget.setProperty('dgmdyHelp',tip)
        widget.setProperty('dgmdyHelpTitle',title or (widget.text() if isinstance(widget,(QPushButton,QCheckBox)) else 'Οδηγία πεδίου'))
        widget.installEventFilter(self)
    def eventFilter(self,obj,event):
        if event.type() in (QEvent.Enter,QEvent.FocusIn):
            tip=obj.property('dgmdyHelp')
            if tip:
                self.heading.setText(obj.property('dgmdyHelpTitle') or 'Οδηγία')
                self.text.setText(tip)
        elif event.type() in (QEvent.Leave,QEvent.FocusOut):
            self.reset()
        return False

def bind_controls(parent,panel):
    """Use authored help for all named actions; preserve explicit tooltips."""
    for button in parent.findChildren(QPushButton):
        tip=button.toolTip() or BUTTON_HELP.get(button.text(),'')
        if tip:panel.bind(button,tip)
        if button.text() in PRIMARY:button.setProperty('primary',True)
    for widget in parent.findChildren(QCheckBox)+parent.findChildren(QComboBox)+parent.findChildren(QLineEdit)+parent.findChildren(QAbstractSpinBox):
        if widget.toolTip():panel.bind(widget,widget.toolTip())
    for label in parent.findChildren(QLabel):
        label.setWordWrap(True)

def dialog_help(parent,layout,default):
    """Attach to dialogs assembled by the wizard; no global application style."""
    panel=HelpPanel(parent,layout,default)
    bind_controls(parent,panel)
    screen=parent.screen().availableGeometry()
    parent.resize(min(max(parent.width(),620),screen.width()-30),
                  min(max(parent.height(),450),screen.height()-45))
    return panel

EXCLUSION_HELP={
    '':'Ανεπιβεβαίωτο: το τμήμα παραμένει προς διερεύνηση και δεν προσμετράται στα επιβεβαιωμένα ΕΞ.',
    'ΚΥΡΩΣΗ':'Μόνο όταν τεκμηριώνεται εξαίρεση της κύρωσης και η επιλογή επιτρέπεται από τον έλεγχο. Καταγράφεται ως επιβεβαιωμένο ΕΞ.',
    'ΑΝΑΡΤΗΣΗ':'Καταγραφή αιτίας σχετικής με ανάρτηση· δεν επιβεβαιώνει ΕΞ της κύρωσης.',
    'ΔΙΟΙΚΗΤΙΚΗ ΠΡΑΞΗ':'Καταγραφή σχετικής διοικητικής πράξης προς έλεγχο· δεν επιβεβαιώνει αυτόματα ΕΞ.',
    'ΠΡΟΒΛΗΜΑ ΠΗΓΗΣ':'Καταγραφή προβλήματος διαθέσιμης πηγής· παραμένει προς τεχνικό έλεγχο.',
}

def bind_choices(panel, combo, descriptions, default):
    combo.setToolTip(default)
    panel.bind(combo,default,'Επιλογές και συνέπειες')
    def update():
        choice=combo.currentData()
        tip=descriptions.get(choice,default)
        panel.bind(combo,tip,'Επιλογές και συνέπειες')
        panel.heading.setText('Επιλογές και συνέπειες')
        panel.text.setText(tip)
    combo.currentIndexChanged.connect(lambda _:update())
    for i in range(combo.count()):
        combo.setItemData(i,descriptions.get(combo.itemData(i),default),Qt.ToolTipRole)
