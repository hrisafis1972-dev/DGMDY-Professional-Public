# -*- coding: utf-8 -*-
"""
DGMDY_PORTABLE - DGM_SCRIPT_NX_QGIS326_RC20_MANUAL_SYMBOLS_MATCH

Έκδοση ειδικά για QGIS 3.26.2 / Python 3.9.

Σκοπός:
- Να ΜΗΝ χρησιμοποιεί processing.run() για extract/fix/intersection/dissolve.
- Να αποφεύγει native:dxfexport.
- Να δουλεύει μόνο feature-by-feature στα λίγα features του δασικού χάρτη
  που πέφτουν στο bbox των επιλεγμένων ΚΑΕΚ.
- Να παράγει σταθερή μόνιμη βάση εργασίας GPKG, βοηθητικά SHP, DXF και CSV.
- Να φορτώνει στο QGIS τα τελικά επίπεδα από το GPKG και όχι από προσωρινή μνήμη.
- Να αυξάνει αυτόματα την έκδοση κάθε νέας εκτέλεσης της ίδιας υπόθεσης
  (v001, v002, v003...), χωρίς αντικατάσταση των προηγούμενων παραδοτέων.
- Να απορρίπτει πρώτα ως καθαρά αριθμητικό κατάλοιπο κάθε τομή έως
  0,01 m², όπως ακριβώς η αποδεκτή FIX32.
- Να απορρίπτει διεκδικούμενο τμήμα από 0,01 έως 1,00 m² μόνο όταν είναι
  απομονωμένο και δεν εφάπτεται με κανένα άλλο διεκδικούμενο τμήμα.
- Το απορριπτόμενο τμήμα δεν αφαιρείται από το αρχικό PST_KAEK και επομένως
  επιστρέφει αυτόματα στο υπόλοιπο τελικό ΚΑΕΚ, χωρίς να δημιουργείται κενό.
- Τμήμα κάτω από 1,00 m² που εφάπτεται με πραγματικό διεκδικούμενο τμήμα
  του ίδιου ΚΑΕΚ συγχωνεύεται σε αυτό και δεν παίρνει δικό του PART_ID.
- Οι πραγματικές οπές ανοίγουν με τον σταθερό μηχανισμό ορθογωνικών τομών,
  μία θέση τομής ανά οπή. Επιλέγεται οριζόντια ή κατακόρυφη λύση με τα
  λιγότερα πολύγωνα και τη μικρότερη πρόσθετη γραμμή.
- Τα PDF/layouts παραμένουν χειροκίνητα· το script δίνει GPKG-backed layers για τους πίνακες.
- FIX19: δημιουργεί μοναδικά project layers και editable layouts ανά υπόθεση,
  χωρίς αυτόματη εξαγωγή PDF, ώστε τα παλιά layouts να μη μεταβάλλονται από επόμενα runs.
- FIX20 DXF SAFE: αφαιρεί TEXT από AREA_A/AREA_D και DGM_PROP_FINAL στο επίσημο DXF,
  και γράφει χαρακτηρισμό DBOUND_FOR τύπου ΔΔ_0 / ΧΧ_0 αντί για ΔΔ_DKAMK.
- FIX21: συνδέει ακόμη και αποσυνδεδεμένους πίνακες του YPODEIGMA_2_A1
- FIX22: γράφει τα υποχρεωτικά TEXT A1..An στο AREA_A, χρησιμοποιεί A1..An
  στους πίνακες τμημάτων, διατηρεί Δ1..Δn μόνο για τις κορυφές και ελέγχει
  αυστηρά την αντιστοιχία πολυγώνων/TEXT πριν παραδώσει το DXF.
- FIX23: διατηρεί τις στήλες και τα πλάτη των Attribute Tables του προτύπου
  (δεν καλεί resetColumns) και αναδημιουργεί καθαρά το case layout όταν αυτό
  υπάρχει ήδη, ώστε να επισκευάζονται layouts που δημιουργήθηκαν από FIX21/22.
- FIX24: διασπά κάθε multipart τομή σε αυτοτελή τμήματα πριν αποδοθούν PART_ID,
  ώστε κάθε κλειστό AREA_A να έχει μοναδική ετικέτα A1..An και αντίστοιχη
  εγγραφή στους πίνακες. Αν τα βασικά layouts λείπουν από το έργο, φορτώνει
  αυτόματα τα YPODEIGMA_1_A1_BASE.qpt και YPODEIGMA_2_A1_BASE.qpt.
- FIX25: προσαρμογή στον πραγματικό ηλεκτρονικό έλεγχο του Κτηματολογίου
  (24/07/2026): το AREA_A γράφεται χωρίς TEXT. Οι ετικέτες A1..An παραμένουν
  στους πίνακες και στο PDF/layout, αλλά δεν εισάγονται στο επίσημο DXF.
- FIX26: καθαρίζει αποκλειστικά τα παραγόμενα δακτυλίδια DGM_PROP_FINAL:
  απορρίπτει slivers κάτω από 0,01 m² και συγχωνεύει διαδοχικές κορυφές σε
  απόσταση κάτω από 1 mm. Δεν μεταβάλλει το PST_KAEK. Δηλώνει επίσης τα
  πρόσθετα τυποποιημένα layers που ζήτησε ο πραγματικός έλεγχος της πλατφόρμας.
- FIX27: πριν από τον έλεγχο εμβαδού αφαιρεί όλες τις επαναλαμβανόμενες σχεδόν
  ταυτόσημες κορυφές κάθε παραγόμενου δακτυλίου DGM_PROP_FINAL, όχι μόνο τις
  διαδοχικές. Έτσι επισκευάζονται οι αναδιπλωμένοι δακτύλιοι και διατηρείται
  το συνολικό περίμετρο του PST_KAEK, ενώ απορρίπτονται μόνο τα πραγματικά
  μηδενικά υπολείμματα.
- FIX28: το DGM_PROP_FINAL εξάγεται ως πραγματική μη επικαλυπτόμενη
  διαμέριση του PST_KAEK. Κάθε επόμενο τελικό γεωτεμάχιο αφαιρείται από την
  ήδη καλυμμένη επιφάνεια, τυχόν κενό συμπληρώνεται από το PST_KAEK και τα
  πολύγωνα με εσωτερικούς δακτυλίους διασπώνται σε απλά μη επικαλυπτόμενα
  πολύγωνα. Πριν γραφτεί το DXF ελέγχεται ότι δεν υπάρχει επικάλυψη και ότι
  η ένωση του DGM_PROP_FINAL ταυτίζεται με την ένωση του PST_KAEK.
- FIX29: συμβατότητα του τοπολογικού αυτοελέγχου με QGIS 3.26.2
  (QgsGeometry.symDifference αντί QgsGeometry.symmetricDifference).
- FIX30: αφαιρεί από το DXF τα άσχετα κενά layers BLD/DBOUND_*/MINE/OT/ROAD,
  τα οποία δεν ανήκουν στον υποχρεωτικό Πίνακα Α του ΔΓΜΔΥ και αναφέρονταν
  από την πλατφόρμα ως layers χωρίς πληροφορία. Επίσης συγχωνεύει θέσεις
  τομής της διαμέρισης που απέχουν λιγότερο από 1 mm, ώστε να μη δημιουργούνται
  στενές εκφυλισμένες λωρίδες με σχεδόν ταυτόσημες κορυφές.
- FIX31: πριν γραφτούν οι πολυγραμμές DGM_PROP_FINAL, όλες οι κορυφές τους
  κανονικοποιούνται με ενιαίο τρόπο. Όταν βρίσκονται εντός 1 mm από αυθεντική
  κορυφή PST_KAEK, παίρνουν ακριβώς τη συντεταγμένη PST_KAEK. Οι υπόλοιπες
  σχεδόν ταυτόσημες κορυφές συγχωνεύονται στην ίδια κοινή συντεταγμένη και
  αφαιρούνται τυχόν επαναλήψεις μέσα στον ίδιο δακτύλιο.
- FIX32: όταν η ίδια σχεδόν κορυφή εμφανίζεται σε μη διαδοχικές θέσεις ενός
  δακτυλίου, ο δακτύλιος διασπάται στο κοινό σημείο σε αυτοτελείς βρόχους.
  Οι εκφυλισμένοι βρόχοι απορρίπτονται, χωρίς να αλλάζει η διαδρομή του
  πραγματικού πολυγώνου. Έτσι αποφεύγεται η επικάλυψη που προκάλεσε η απλή
  διαγραφή μη διαδοχικής κορυφής στο FIX31.
- FIX33 TEST: καταργεί πλήρως την τεχνητή διαίρεση σε κατακόρυφες λωρίδες.
  Κάθε διεκδικούμενο τμήμα παραμένει αυτοτελές ΝΕΟ ΚΑΕΚ 1, 2, 3..., ενώ
  το υπόλοιπο του αρχικού ΚΑΕΚ παραμένει ένα τελικό ΚΑΕΚ με τον ίδιο αριθμό.
  Οι εσωτερικές οπές γράφονται ως κλειστοί δακτύλιοι αντίθετης φοράς από
  τον εξωτερικό δακτύλιο. Πρόκειται για ελεγχόμενη δοκιμή συμβατότητας του
  ηλεκτρονικού ελεγκτή με hole rings, χωρίς πλασματικά όρια.
  με τα case-specific GPKG layers και ενημερώνει την Υπεύθυνη Δήλωση με
  τη δυναμική λίστα ΚΑΕΚ και τον μεταβλητό ΚΑΗΥ.
- FIX44: ο τελικός αυτοέλεγχος μετά το snapping των κορυφών εφαρμόζει την
  κοινή ανοχή AREA_EPS (0,01 m²) στα καθαρά αριθμητικά κατάλοιπα. Μεγαλύτερη
  ασυμφωνία εξακολουθεί να διακόπτει την εξαγωγή DXF.
- FIX45: η ίδια κοινή ανοχή AREA_EPS εφαρμόζεται πλέον ενιαία σε όλους τους
  τοπολογικούς ελέγχους της ροής DXF, πριν και μετά το snapping. Αριθμητικό
  κενό έως 0,01 m² δεν μετατρέπεται σε αυτοτελές τελικό πολύγωνο, ενώ κάθε
  επικάλυψη ή συνολική ασυμφωνία μεγαλύτερη από 0,01 m² εξακολουθεί να
  διακόπτει αυστηρά την εξαγωγή. Έτσι αποφεύγονται νέες ειδικές διορθώσεις
  ανά υπόθεση χωρίς να χαλαρώνει ο έλεγχος πραγματικών γεωμετρικών σφαλμάτων.
- FIX46: το DGM_PROP_FINAL κανονικοποιείται και πάνω στις αυθεντικές πλευρές
  του PST_KAEK, όχι μόνο στις κορυφές του. Οι συντεταγμένες μόνο αυτού του
  DXF layer γράφονται με 12 δεκαδικά και προστίθεται αυστηρός γραμμικός
  έλεγχος της εξωτερικής περιμέτρου πριν ολοκληρωθεί το DXF.
- FIX47: αυστηρή τοπολογία για τον ηλεκτρονικό έλεγχο. Η ανοχή snapping του
  DGM_PROP_FINAL περιορίζεται στα 2 μικρόμετρα, κάθε αριθμητικό κενό
  ενσωματώνεται σε γειτονικό τελικό γεωτεμάχιο και η εξαγωγή διακόπτεται
  όταν απομένει μετρήσιμη επικάλυψη ή διαφορά κάλυψης.
- FIX48: ο προενδιάμεσος PRE-SNAP έλεγχος επιτρέπει αποκλειστικά αριθμητικό
  θόρυβο GEOS έως AREA_EPS. Ο τελικός POST-SNAP έλεγχος παραμένει αυστηρός.
- FIX49: μετά το snapping ανακατασκευάζει διαδοχικά τη διαμέριση, αφαιρώντας
  από κάθε επόμενο πολύγωνο ό,τι έχει ήδη καλυφθεί. Τυχόν υπόλοιπο PST_KAEK
  απορροφάται στο πλησιέστερο τελικό γεωτεμάχιο πριν από τον τελικό έλεγχο.
- FIX50: καθολικός σταθερός έλεγχος εμβαδού με τοπική αρχή συντεταγμένων,
  ώστε να μη θεωρούνται επικάλυψη τα αριθμητικά κατάλοιπα του GEOS σε ΕΓΣΑ87.
  Το DXF γράφεται πρώτα ως προσωρινό αρχείο και δημοσιεύεται στα παραδοτέα
  μόνο μετά την επιτυχή ολοκλήρωση όλων των ελέγχων.
- FIX51: αφαιρεί τον αναδρομικό έλεγχο Polygon/MultiPolygon της FIX50, ο οποίος
  μπορεί να καταρρίψει εγγενώς το GEOS του QGIS 3.26.2. Διατηρεί την ατομική
  εγγραφή DXF και θεωρεί αριθμητικό κατάλοιπο μόνο εμβαδόν έως 0.001 m² μετά
  την ήδη εκτελεσμένη αφαίρεση επικαλύψεων της FIX49.
- FIX52: χρησιμοποιεί και στον τελικό έλεγχο το ενιαίο AREA_EPS 0.01 m² για
  τα κβαντισμένα αριθμητικά κατάλοιπα του GEOS 3.26.2, αφού προηγηθεί η
  πραγματική αφαίρεση επικαλύψεων και η απορρόφηση κενών της FIX49.
- FIX53: αυξάνει αποκλειστικά το canonical snapping και τον γραμμικό έλεγχο
  περιμέτρου από 2 σε 10 μικρόμετρα, ώστε οι ακμές που μετακινεί αριθμητικά
  το GEOS 3.26.2 να επανέρχονται στις αυθεντικές ακμές του PST_KAEK.
- FIX54: διαχωρίζει το εσωτερικό vertex merge (10 μικρόμετρα) από την προβολή
  αποκλειστικά πάνω στην αυθεντική περίμετρο PST_KAEK (1 mm). Δεν συγχωνεύει
  μεταξύ τους εσωτερικές κορυφές που απέχουν έως 1 mm.
- FIX55: οι δακτύλιοι που γράφονται στο DXF είναι πλέον ακριβώς οι έγκυρες
  γεωμετρίες που ελέγχονται. Επισκευάζει αυτοτομές, απορρίπτει εκφυλισμένα
  πολύγωνα και επαναλαμβάνει de-overlap και όλους τους τελικούς ελέγχους.
- FIX56: εφαρμόζει υποχρεωτικό GEOS buffer(0) στους σειριοποιημένους δακτυλίους
  και ανεξάρτητο έλεγχο απλότητας της εξωτερικής γραμμής, ώστε να μην περνούν
  αυτοεπαφές/αναδιπλώσεις που το isGeosValid του QGIS 3.26.2 δεν απορρίπτει.
- FIX57: αφαιρεί ανεξάρτητα τις συνευθειακές κορυφές που βρίσκονται έξω από
  το ευθύγραμμο τμήμα των δύο γειτονικών τους κορυφών (backtracking spikes).
  Πρόκειται για την ακριβή γεωμετρική αστοχία που εντοπίστηκε στο v013.
- RC9: επαναφέρει στη χρησιμοποιούμενη ροή DXF τις ήδη υλοποιημένες FIX49
  και FIX55. Μετά την προβολή κορυφών του FIX46 ανακατασκευάζει πρώτα τη
  μη επικαλυπτόμενη διαμέριση, επισκευάζει μόνο τους σειριοποιημένους
  δακτυλίους και επαναλαμβάνει το de-overlap πριν από τον RC2 έλεγχο
  απλότητας. Έτσι ένα υπόλοιπο που αποσυνδέεται πραγματικά πάνω στο όριο
  PST_KAEK γράφεται σε αυτοτελείς έγκυρους δακτυλίους, χωρίς μεταβολή των
  source/table geometries και χωρίς τεχνητή γραμμή σύνδεσης.
- FIX61 / RC13 PROJECT STYLES: τα παραγόμενα case layers διατηρούνται όλα στο QGIS όπως πριν, αλλά παίρνουν αυτόματα το αποθηκευμένο style του χάρτη από τα πρότυπα Α1/Α2 (renderer, labels, opacity) όταν αυτό είναι διαθέσιμο. Προτεραιότητα έχει το Α1 και το Α2 συμπληρώνει μόνο όσα styles λείπουν. Τα ανεπιθύμητα labels/callouts των FOREST_DD_IN_KAEK και DGM_PROP_FINAL_SRC παραμένουν κλειστά. Δεν αλλάζει δεδομένα, DXF, ονόματα ή πλήθος layers.
- FIX60 / RC12 LAYOUT CLEAN TABLES: στα Α1/Α2 απενεργοποιεί μόνο τα labels/callouts των FOREST_DD_IN_KAEK και DGM_PROP_FINAL_SRC (άρα δεν εμφανίζονται A1..An, μπλε "ΝΕΟ ΚΑΕΚ" και βέλη), χωρίς αλλαγή δεδομένων/DXF. Στο Α2 κρατά ως πίνακες συντεταγμένων μόνο ΑΡΧΙΚΑ ΚΑΕΚ και ΔΙΕΚΔΙΚΟΥΜΕΝΑ, με στήλες TXT, X, Ψ. Οι κορυφές των διεκδικούμενων παραμένουν Δ1, Δ2, Δ3...
- FIX59 / RC11 LAYOUT AUTO: τα case layouts παίρνουν την τρέχουσα έκταση και τα ορατά layers του Map Canvas, ενημερώνουν αυτόματα κωδική ονομασία/ΚΑΕΚ/Αγωγή/ημερομηνία/ΚΑΗΥ, και καθαρίζουν ασφαλώς αναγνωρίσιμα παλιά γραφικά του template. Το "ΥΠ" δεν ζητείται και δεν προστίθεται από το script· αν χρειάζεται, προστίθεται χειροκίνητα στο τελικό όνομα.
- FIX62 / RC14: διατηρεί ανέπαφα τα σταθερά στοιχεία Υπηρεσίας στα επάνω labels Α1/Α2 και αντικαθιστά μόνο τις δυναμικές γραμμές Αγωγής/κωδικής ονομασίας/ΚΑΗΥ.
- FIX63 / RC15: προστατεύει ρητά την Υπεύθυνη Δήλωση και τα υπηρεσιακά labels από τον καθαρισμό template. Στο Α1 ενημερώνει στοχευμένα τις γραμμές ΚΑΕΚ / Σχετ.Αγωγή / ΚΑΗΥ μέσα στο ίδιο υπηρεσιακό πλαίσιο, χωρίς να πειράζει τις σταθερές γραμμές της Υπηρεσίας.

- RC20 REFERENCE SYMBOLOGY LOCK: εφαρμόζει αποκλειστικά στα οπτικά output layers
  την εγκεκριμένη εμφάνιση του υπομνήματος αναφοράς: μικροί κυκλικοί δείκτες
  κορυφών, πράσινη/κόκκινη διαγράμμιση στα DGM/FOREST και μπλε συμβολισμό
  στα WORK layers. Η ίδια renderer συμβολογία χρησιμοποιείται στο Project και
  στα case Layouts. Δεν αλλάζει δεδομένα, γεωμετρίες, DXF, πίνακες, extent,
  labels ή κείμενα. Το DASIKOS_XARTIS_2026 παραμένει απολύτως ανέπαφο.
- FIX58 / RC10: καθαρίζει αποκλειστικά διαδοχικές σχεδόν ταυτόσημες κορυφές
  (και το ζεύγος τελευταίας-πρώτης) με ανοχή 1 mm πριν από την εγγραφή των
  ίδιων πολυγώνων στα DBOUND_FOR, BOUND_UNIMPL και AREA_A/AREA_D. Διορθώνει
  την απόρριψη της πλατφόρμας όταν το source layer περιέχει κλείσιμο δακτυλίου
  με δύο κορυφές σε απόσταση λίγων μικρομέτρων, χωρίς μεταβολή των source
  layers, των πινάκων ή των ουσιαστικών ορίων.

Λογική:
1. Επιλεγμένα 1 έως 20 ΚΑΕΚ από WORK_KAEK_...
2. BBOX scan στον DASIKOS_XARTIS_2026.
3. Κρατά μόνο μορφές ΔΔ, ΔΑ, ΧΧ, ΠΔ.
4. Κάνει QgsGeometry.intersection() μόνο στα λίγα πραγματικά features.
5. Απορρίπτει μηδενικά/slivers.
6. Γράφει DXF χειροκίνητα ως ASCII DXF με LWPOLYLINE και TEXT.

Διεκδικούμενες μορφές:
ΔΔ, ΔΑ, ΧΧ, ΠΔ

Δεν μπαίνουν:
ΑΑ, ΑΔ, ΠΧ
"""

from pathlib import Path
from datetime import datetime
import re
import csv
import math
import traceback
import logging

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsFeature,
    QgsField,
    QgsGeometry,
    QgsPointXY,
    QgsRectangle,
    QgsFeatureRequest,
    QgsVectorFileWriter,
    QgsCoordinateTransformContext,
    QgsWkbTypes,
    Qgis,
    QgsPrintLayout,
    QgsReadWriteContext,
    QgsMapLayerStyle,
    QgsMarkerSymbol,
    QgsFillSymbol,
    QgsSingleSymbolRenderer
)
from qgis.PyQt.QtCore import QMetaType
from qgis.PyQt.QtWidgets import QInputDialog, QLineEdit
from qgis.PyQt.QtXml import QDomDocument
from qgis.utils import iface

_RC20_SECURITY_LOG = logging.getLogger("DGMDY.RC20")


# ============================================================
# 0. ΡΥΘΜΙΣΕΙΣ ΣΤΑΘΕΡΟΤΗΤΑΣ
# ============================================================

# Δεν εξάγει PDF. Τα Υποδείγματα τα εξάγεις χειροκίνητα από Layout Manager.
# Το script γράφει σημείωση με το ακριβές όνομα PDF που πρέπει να δοθεί.
EXPORT_PDF = False

# Το DXF είναι απαραίτητο και γράφεται χειροκίνητα, χωρίς native:dxfexport.
EXPORT_DXF = True

EXPORT_GPKG = True
EXPORT_CSV = True
EXPORT_KML = False  # Δεν είναι επίσημο παραδοτέο ΔΓΜΔΥ· ενεργοποίησέ το μόνο για έλεγχο.

# Βοηθητικά shapefiles για έλεγχο/συμβατότητα.
# Το κύριο σταθερό αρχείο εργασίας παραμένει το GPKG.
EXPORT_SHP = True

# Φορτώνει στο QGIS τα τελικά layers από το μόνιμο TABLES.gpkg, όχι από memory.
PUBLISH_GPKG_LAYERS_TO_PROJECT = True

# Προσπαθεί να επανασυνδέσει Attribute Tables των layouts στα νέα GPKG-backed layers.
RECONNECT_LAYOUT_TABLES_TO_GPKG = True

# Για QGIS 3.26 το κρατάμε False ώστε να μην γεμίζει το project με memory layers.
# Το παλιό in-place publish παραμένει ως fallback.
# Η βασική ροή FIX15 φορτώνει GPKG-backed layers για σταθερότητα.
ADD_OUTPUT_LAYERS_TO_PROJECT = True

# Το νέο ΚΑΕΚ συγκροτείται από αποκοπτόμενα τμήματα.
# Αν υπηρεσιακά το θέλεις ως AREA_D, άλλαξε το σε "AREA_D".
DXF_AREA_LAYER_NAME = "AREA_A"

# FIX20 DXF SAFE
# ------------------------------------------------------------
# Η πλατφόρμα ΔΓΜΔΥ απέρριψε DXF όταν υπήρχε TEXT στα AREA_A και
# DGM_PROP_FINAL. Παρότι ο Πίνακας Α αναφέρει text για AREA_A/AREA_D,
# για το επίσημο DXF κρατάμε ασφαλή εξαγωγή:
# - AREA_A / AREA_D: μόνο Closed LWPOLYLINE
# - DGM_PROP_FINAL: μόνο Closed LWPOLYLINE
# Τα labels A1/Δ1 και "ΝΕΟ ΚΑΕΚ" μένουν στο PDF/layout και στους πίνακες,
# όχι στα συγκεκριμένα DXF layers.
DXF_WRITE_AREA_TEXT = False
DXF_WRITE_DGM_PROP_FINAL_TEXT = False
DXF_FORBID_TEXT_LAYERS = ("AREA_A", "AREA_D", "DGM_PROP_FINAL")

# Στο DBOUND_FOR η οδηγία δείχνει χαρακτηρισμό τύπου ΧΧ_0.
# Δεν βάζουμε DKAMK στο κείμενο του DBOUND_FOR.
DXF_DBOUND_FOR_LABEL_SUFFIX = "0"

# Για τα νέα ΚΑΕΚ:
# - "BY_PART": κάθε αποκοπτόμενο/διεκδικούμενο τμήμα γίνεται ξεχωριστό νέο ΚΑΕΚ.
# - "UNION": όλα τα τμήματα ενώνονται σε ένα νέο ΚΑΕΚ / MultiPolygon.
# RC2: ένα νέο γεωτεμάχιο ανά συνεχόμενο διεκδικούμενο τμήμα, πάντοτε
# χωριστά ανά αρχικό ΚΑΕΚ. Δεν ενώνονται ποτέ διαφορετικά αρχικά ΚΑΕΚ.
NEW_KAEK_MODE = "CONNECTED_PER_KAEK"

# Μέγιστος αριθμός επιλεγμένων ΚΑΕΚ για ένα ενιαίο ΔΓΜΔΥ.
MAX_SELECTED_KAEK = 20


PORTABLE_DIRNAME = "DGMDY_PORTABLE"

WORK_LAYER_HINTS = ["work_kaek", "work_kaek_"]
DASIKOS_LAYER_HINTS = ["dasikos_xartis_2026", "dasikos_xartis"]
DASIKOS_CAT_FIELD = "KATHGORDX"

CLAIMED_FORMS = ("ΔΔ", "ΔΑ", "ΧΧ", "ΠΔ")

# Μόνο αριθμητικό μηδέν. Η ουσιαστική απόρριψη μικρού διεκδικούμενου
# τμήματος γίνεται αποκλειστικά από τον κανόνα FIX35:
# area < 1,00 m² ΚΑΙ καμία επαφή με άλλο διεκδικούμενο.
# Ίδιο όριο με την αποδεκτή FIX32. Οι μικροσκοπικές επιφάνειες που
# προκύπτουν από αριθμητική τομή κοινών κτηματολογικών ορίων (π.χ.
# 0.000244141 m²) δεν είναι αυτοτελή διεκδικούμενα τμήματα.
AREA_EPS = 0.01

# Ανοχή μόνο για τις παραγόμενες πολυγραμμές DGM_PROP_FINAL του DXF.
# Δεν εφαρμόζεται ποτέ στα αρχικά κτηματολογικά όρια PST_KAEK.
DGM_DXF_VERTEX_MERGE_TOLERANCE = 0.000010  # FIX53: 10 μικρόμετρα
# RC8: αποκλειστικά στο τελικό ring που γράφεται στο DXF. Η πλατφόρμα
# απορρίπτει σχεδόν διπλές διαδοχικές κορυφές ακόμη και στα 0.017 mm.
# Δεν αλλάζει το canonical snapping ούτε τα source/table geometries.
DGM_DXF_SERIALIZED_CONSECUTIVE_TOLERANCE = 0.000100  # 0.1 mm
# FIX58: ο επίσημος έλεγχος απορρίπτει σχεδόν μηδενικές πλευρές ακόμη και
# στα source-derived BOUND_UNIMPL / AREA layers. Η ανοχή εφαρμόζεται μόνο
# σε διαδοχικές κορυφές κατά την εγγραφή DXF, όχι στις source γεωμετρίες.
DGM_DXF_SOURCE_EXPORT_CONSECUTIVE_TOLERANCE = 0.001000  # 1 mm
DGM_DXF_PST_SNAP_TOLERANCE = 0.001  # FIX54: μόνο προς αυθεντική ακμή PST, 1 mm

# Ανεξάρτητη αυστηρή ανοχή για τους τελικούς ελέγχους DXF. Δεν αλλάζει τον
# κανόνα AREA_EPS που χρησιμοποιείται στην αναγνώριση των δασικών τμημάτων.
# FIX52/QGIS 3.26.2: ενιαία ανοχή με το AREA_EPS, μόνο μετά το de-overlap.
DGM_DXF_TOPOLOGY_AREA_TOLERANCE = AREA_EPS

# FIX46: γραμμικός αυτοέλεγχος περιμέτρου μετά το edge snapping.
DGM_DXF_PERIMETER_CHECK_TOLERANCE = 0.001  # FIX54: 1 mm
DGM_DXF_UNCOVERED_LENGTH_TOLERANCE = 0.001  # 1 mm συνολικό αριθμητικό υπόλοιπο

# FIX35 - κανόνας απομονωμένων αριθμητικών καταλοίπων.
ISOLATED_CLAIM_SLIVER_MAX_AREA_M2 = 1.0
ISOLATED_CLAIM_TOUCH_TOLERANCE_M = 0.001

# RC4: Μόνο για το παράγωγο DGM_PROP_FINAL. Αν ένα διεκδικούμενο πολύγωνο
# απέχει έως 1 mm από το αυθεντικό όριο του ίδιου ΚΑΕΚ, το υποχιλιοστομετρικό
# αριθμητικό κενό κλείνει πάνω στο όριο πριν από τη διαμέριση. Τα source layers
# και οι πίνακες παραμένουν απολύτως ανέπαφα.
RC4_PARENT_CONTACT_TOLERANCE_M = 0.001
RC4_PARENT_CONTACT_OVERSHOOT_M = 0.0002
REMOVED_ISOLATED_CLAIM_SLIVERS = []
MERGED_TOUCHING_CLAIM_SLIVERS = []

DKA_FIELD_CANDIDATES = ["dkamk", "dka", "kodikos", "code", "kcode", "polycode", "κωδικος", "DKAMK", "DKA"]

OUT_GPKG_NAME = "FOREST_DD_IN_KAEK.gpkg"
OUT_GPKG_LAYERNAME = "FOREST_DD_IN_KAEK"

OUT_VERTICES_LAYERNAME = "DGMDY_VERTICES_DD"
OUT_VERTICES_CSV = "DGMDY_VERTICES_DD.csv"
OUT_KAEK_VERTICES_CSV_PREFIX = "KORYFES_KAEK_"
OUT_PARTS_TABLE_CSV = "DGMDY_PARTS_TABLE.csv"
OUT_INITIAL_KAEK_VERTICES_CSV = "KORYFES_ARXIKOU_KAEK.csv"
OUT_CLAIMED_VERTICES_CSV = "KORYFES_DIEKDIKOUMENON_TMHMATON.csv"
OUT_FINAL_KAEK_VERTICES_CSV = "KORYFES_TELIKOU_KAEK_META_DIORTHOSI.csv"
OUT_NEW_KAEK_VERTICES_CSV = "KORYFES_NEON_KAEK.csv"
OUT_AREA_BALANCE_CSV = "DGMDY_AREA_BALANCE.csv"

TABLES_GPKG_SUFFIX = "_TABLES.gpkg"

# Η έκδοση δεν είναι πλέον σταθερή. Υπολογίζεται αυτόματα ανά υπόθεση
# από τα ήδη υπάρχοντα αρχεία (v001, v002, v003, ...).
VERSION_TAG = "v001"
WRAP_VERTS_PER_LINE = 8

# FIX17:
# - Τα διεκδικούμενα τμήματα εμφανίζονται με πρόθεμα Δ αντί για A.
# - Οι κορυφές των διεκδικούμενων αριθμούνται συνεχόμενα σε όλο το σύνολο
#   των διεκδικούμενων τμημάτων και εμφανίζονται ως Δ1, Δ2, Δ3 ...
# - Δεν πειράζονται τα τεχνικά DXF layer names όπως το AREA_A.
PART_LABEL_PREFIX = "A"
CLAIMED_VERTEX_PREFIX = "Δ"

def _part_label(pid):
    return f"{PART_LABEL_PREFIX}{pid}"

def _claimed_vertex_label(vno):
    return f"{CLAIMED_VERTEX_PREFIX}{vno}"

def _part_vertex_label(pid, vno):
    # Διατηρείται για συμβατότητα, αλλά πλέον οι κορυφές διεκδικούμενων
    # γράφονται κυρίως με _claimed_vertex_label(vno), δηλ. Δ1, Δ2...
    return _claimed_vertex_label(vno)

# FIX18 – ΑΣΦΑΛΕΙΑ LAYOUTS ΑΝΑ ΥΠΟΘΕΣΗ
# ------------------------------------------------------------
# Όταν είναι True, τα layers που φορτώνονται στο project παίρνουν μοναδικό
# όνομα με βάση το base_name της υπόθεσης, π.χ.
# KORYFES_DIEKDIKOUMENON_d801029_n03v001.
# Έτσι τα παλιά layouts δεν δείχνουν στα ίδια layers με τα νέα runs.
CASE_SPECIFIC_PROJECT_LAYER_NAMES = True

# Όταν είναι True, το script δημιουργεί/ενημερώνει editable layouts
# ανά υπόθεση από έτοιμα πρότυπα layout. Τα πρότυπα ΔΕΝ πειράζονται
# και ΔΕΝ γίνεται αυτόματη εξαγωγή PDF.
CREATE_CASE_LAYOUTS = False

# Ονόματα πρότυπων layouts. Αν δεν υπάρχουν ακριβώς αυτά, το script ψάχνει
# και παραλλαγές με TEMPLATE ή χωρίς _TEMPLATE.
# Κράτα στο project δύο καθαρά layouts με αυτά τα ονόματα, αν γίνεται:
#   YPODEIGMA_1_A1_TEMPLATE
#   YPODEIGMA_2_A1_TEMPLATE
LAYOUT_TEMPLATE_CANDIDATE_GROUPS = [
    ["YPODEIGMA_1_A1_TEMPLATE", "YPODEIGMA_1_A1"],
    ["YPODEIGMA_2_A1_TEMPLATE", "YPODEIGMA_2_A1"],
]

# Αν το layout χάρτη έχει ήδη κλειδωμένο layer set, αντικαθιστούμε τα παλιά
# output layers με τα μοναδικά layers της τρέχουσας υπόθεσης. Αν δεν είναι
# κλειδωμένο, το script προσπαθεί να το κλειδώσει στα output layers της υπόθεσης.
LOCK_CASE_LAYOUT_MAP_LAYERS = True

# FIX61 / RC13 - PROJECT STYLES ΑΠΟ ΤΑ ΠΡΟΤΥΠΑ Α1/Α2
# Όλα τα layers παραμένουν στο project. Αλλάζει μόνο η εμφάνισή τους.
APPLY_TEMPLATE_MAP_STYLES_TO_PROJECT = True

# FIX59 / RC11 - LAYOUT AUTO
# Τα παραγόμενα Α1/Α2 παίρνουν τον χάρτη που είναι ορατός στο Map Canvas
# τη στιγμή που ξεκινά το script, αντί για την παλιά έκταση/layer set του QPT.
LAYOUT_USE_CURRENT_CANVAS_EXTENT = True
LAYOUT_USE_CURRENT_CANVAS_LAYERS = True
LAYOUT_ADD_CASE_GEOMETRY_LAYERS = True
LAYOUT_COPY_CANVAS_ROTATION = True

# Ασφαλής καθαρισμός παλιών annotations του template.
# Διαγράφονται αυτόματα μόνο ellipse/circle shapes και αντικείμενα που έχουν
# σαφές id/name τύπου DELETE_/REMOVE_/OLD_/ARROW/CIRCLE. Δεν διαγράφονται
# γενικά rectangles/pictures, ώστε να προστατεύονται πλαίσια, λογότυπα και βορράς.
LAYOUT_REMOVE_TEMPLATE_ELLIPSES = True
LAYOUT_REMOVE_TEMPLATE_NAMED_ANNOTATIONS = True
LAYOUT_REMOVE_ITEM_IDS = ()

# FIX60 / RC12 - ΚΑΘΑΡΟΣ ΧΑΡΤΗΣ LAYOUT
# Μόνο η οπτική εμφάνιση labels/callouts απενεργοποιείται.
# Τα πεδία, οι γεωμετρίες, οι πίνακες και το DXF παραμένουν απολύτως ανέπαφα.
LAYOUT_DISABLE_LABELS_BASE_NAMES = (
    "FOREST_DD_IN_KAEK",   # A1, A2, ... πάνω στον χάρτη
    "DGM_PROP_FINAL_SRC",  # μπλε ΝΕΟ ΚΑΕΚ + callout/βέλη
)

# Στο Α2 θέλουμε δύο πίνακες συντεταγμένων: Αρχικά ΚΑΕΚ και Διεκδικούμενα.
# Κάθε ένας εμφανίζει αποκλειστικά TXT, X, Ψ (το πραγματικό πεδίο είναι Y).
A2_COORD_TABLE_BASES = (
    "KORYFES_ARXIKOU_KAEK",
    "KORYFES_DIEKDIKOUMENON",
)
A2_COORD_TABLE_HIDDEN_BASES = (
    "KORYFES_NEON_KAEK",
    "KORYFES_TELIKOU_KAEK",
    "KORYFES_YPOD2",
)

# FIX23: Αν ξανατρέξεις την ίδια υπόθεση, το ήδη παραγόμενο case layout
# αναδημιουργείται από το καθαρό TEMPLATE. Αυτό διορθώνει και layouts στα οποία
# παλιότερη έκδοση είχε εκτελέσει resetColumns() και είχε απλώσει τους πίνακες.
# Τα δύο πρότυπα layouts δεν διαγράφονται ούτε τροποποιούνται.
REBUILD_EXISTING_CASE_LAYOUTS = True
REUSE_EXISTING_CASE_LAYOUTS = False

PROJECT = QgsProject.instance()

# Snapshot του χάρτη όπως τον δουλεύει ο χρήστης πριν το script φορτώσει
# τα νέα case-specific output layers.
CANVAS_EXTENT_SNAPSHOT = None
CANVAS_LAYER_IDS_SNAPSHOT = []
CANVAS_ROTATION_SNAPSHOT = 0.0


# ============================================================
# 1. LOGGING
# ============================================================

def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("—", "-").replace("–", "-")).strip().lower()


def _guess_start_dir() -> Path:
    p = (PROJECT.fileName() or "").strip()
    if p:
        return Path(p).resolve().parent
    try:
        return Path(__file__).resolve().parent
    except NameError:
        return Path.cwd().resolve()


def find_portable_root(start: Path) -> Path:
    start = start.resolve()
    for p in [start] + list(start.parents):
        if p.name.lower() == PORTABLE_DIRNAME.lower():
            return p
    raise RuntimeError("❌ Δεν βρέθηκε φάκελος DGMDY_PORTABLE ανεβαίνοντας προς τα πάνω από: " + str(start))


ROOT_DIR = find_portable_root(_guess_start_dir())
EXPORTS_BASE = ROOT_DIR / "05_exports"
WORK_BASE = EXPORTS_BASE / "WORK"
DELIV_BASE = EXPORTS_BASE / "PARADOTEA"
RUNS_BASE = ROOT_DIR / "01_project" / "_out"

for p in [EXPORTS_BASE, WORK_BASE, DELIV_BASE, RUNS_BASE]:
    p.mkdir(parents=True, exist_ok=True)

LOG_FILE = RUNS_BASE / "DGM_SCRIPT_QGIS326_FINAL_COMPLIANT_FIX15_PERSISTENT_GPKG_SHP.log"


def log(msg):
    line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {msg}"
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as fp:
        fp.write(line + "\n")
        fp.flush()


def reset_log():
    with LOG_FILE.open("w", encoding="utf-8") as fp:
        fp.write("=== DGM SCRIPT QGIS 3.26 NO PROCESSING CORE | FIX20 DXF SAFE ===\n")


# ============================================================
# 2. ΓΕΝΙΚΑ HELPERS
# ============================================================

def _fmt_num(v, nd=2):
    try:
        return round(float(v), nd)
    except Exception:
        return None


def _clean_kaek(v) -> str:
    s = str(v).strip()
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"\D", "", s)
    return s if s else "UNKNOWN_KAEK"


def _build_submission_name_prefix(kaek_list) -> str:
    """
    Επιστρέφει το σταθερό τμήμα του ονόματος χωρίς αριθμό έκδοσης.

    Ένα ΚΑΕΚ:       d801024_
    Πολλά ΚΑΕΚ:     d801010_n03
    """
    clean = _unique_keep_order([_clean_kaek(k) for k in kaek_list])
    if not clean:
        raise Exception("❌ Δεν υπάρχουν ΚΑΕΚ για δημιουργία ονόματος αρχείου.")
    suffix = re.sub(r"\D", "", str(clean[0]))[-6:] or "000000"
    if len(clean) == 1:
        return f"d{suffix}_".lower()
    return f"d{suffix}_n{len(clean):02d}".lower()


def _build_submission_base_name(kaek_clean: str, version_number=1) -> str:
    """
    Σύντομο όνομα αρχείου σύμφωνα με τις τεχνικές οδηγίες:
    - λατινικά/αριθμοί/underscore
    - lowercase
    - <= 15 χαρακτήρες πριν από την κατάληξη
    - περιέχει version number.

    Η ονομασία προκύπτει από τον ενεργό ΚΑΕΚ.
    """
    prefix = _build_submission_name_prefix([kaek_clean])
    name = f"{prefix}v{int(version_number):03d}".lower()
    _validate_submission_base_name(name)
    return name


def _get_feature_kaek(feat) -> str:
    names = feat.fields().names()
    for fld in ["KAEK", "kaek", "ΚΑΕΚ"]:
        if fld in names and feat[fld] not in (None, ""):
            return _clean_kaek(feat[fld])
    return _clean_kaek(feat.id())


def _unique_keep_order(values):
    seen = set()
    out = []
    for v in values:
        if v not in seen:
            out.append(v)
            seen.add(v)
    return out


def _build_submission_base_name_for_kaeks(kaek_list, version_number=1) -> str:
    """
    Για ένα ΚΑΕΚ κρατά το παλιό όνομα: d801029_v001.
    Για πολλά ΚΑΕΚ δίνει μικρό νόμιμο όνομα <=15 χαρακτήρων:
    d801029_n03v001.
    """
    prefix = _build_submission_name_prefix(kaek_list)
    name = f"{prefix}v{int(version_number):03d}".lower()
    _validate_submission_base_name(name)
    return name


def _next_submission_base_name(kaek_list, *case_dirs) -> str:
    """
    Βρίσκει τη μεγαλύτερη υπάρχουσα έκδοση της ίδιας υπόθεσης και επιστρέφει
    την αμέσως επόμενη. Ελέγχει αναδρομικά τους φακέλους WORK/PARADOTEA,
    ώστε να μην αντικαθίσταται παλιό DXF, GPKG ή άλλο παραγόμενο αρχείο.
    """
    prefix = _build_submission_name_prefix(kaek_list)
    version_re = re.compile(
        r"^" + re.escape(prefix) + r"v(\d{3})(?:[_.].*)?$",
        re.IGNORECASE
    )
    found_versions = []

    for case_dir in case_dirs:
        folder = Path(case_dir)
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if not path.is_file():
                continue
            match = version_re.match(path.name)
            if match:
                found_versions.append(int(match.group(1)))

    next_version = (max(found_versions) + 1) if found_versions else 1
    if next_version > 999:
        raise Exception("❌ Εξαντλήθηκαν οι διαθέσιμες εκδόσεις v001-v999.")

    name = _build_submission_base_name_for_kaeks(
        kaek_list, version_number=next_version
    )
    log(
        f"AUTO VERSION: existing_max="
        f"{max(found_versions) if found_versions else 0:03d} "
        f"next=v{next_version:03d}"
    )
    return name


def _build_kaek_group_name(kaek_list) -> str:
    clean = _unique_keep_order([_clean_kaek(k) for k in kaek_list])
    if len(clean) == 1:
        return clean[0]
    return f"MULTI_{clean[0]}_N{len(clean):02d}"



def _validate_submission_base_name(name: str):
    if len(name) > 15:
        raise Exception(f"❌ Το όνομα αρχείου '{name}' έχει {len(name)} χαρακτήρες. Μέγιστο: 15.")
    if not re.match(r"^[a-z0-9_]+$", name):
        raise Exception(f"❌ Μη αποδεκτό όνομα αρχείου '{name}'. Χρήση μόνο πεζών λατινικών, αριθμών και underscore.")
    if "." in name or " " in name:
        raise Exception(f"❌ Μη αποδεκτό όνομα αρχείου '{name}'. Δεν επιτρέπονται τελείες ή κενά.")


def require_epsg2100(layer, label):
    """
    Αυστηρός έλεγχος ΕΓΣΑ '87 / EPSG:2100 πριν παραχθούν παραδοτέα.
    """
    try:
        authid = layer.crs().authid()
    except Exception:
        authid = ""
    if authid != "EPSG:2100":
        raise Exception(f"❌ Το layer {label} δεν είναι EPSG:2100 / ΕΓΣΑ '87. Είναι: {authid or 'UNKNOWN'}")
    log(f"CRS OK {label}: {authid}")



def _field_names(layer):
    return [f.name() for f in layer.fields()]


def _pick_existing_field(layer, candidates):
    names = _field_names(layer)
    low = {n.lower(): n for n in names}
    for c in candidates:
        if c in names:
            return c
        if c.lower() in low:
            return low[c.lower()]
    return None


def _value(feat, field_name, default=""):
    try:
        if field_name and field_name in feat.fields().names():
            v = feat[field_name]
            if v not in (None, ""):
                return str(v).strip()
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Attribute read unavailable; default used')
    return default


def find_layer(hints):
    hn = [_norm(h) for h in hints]
    for lyr in PROJECT.mapLayers().values():
        nm = _norm(lyr.name())
        if any(nm == h or nm.startswith(h) or h in nm for h in hn):
            return lyr
    raise Exception(
        "❌ Δεν βρήκα layer: " + str(hints) +
        "\nΥπάρχουν:\n- " + "\n- ".join([l.name() for l in PROJECT.mapLayers().values()])
    )


def get_work_features(work_layer):
    """
    Επιστρέφει 1 έως MAX_SELECTED_KAEK επιλεγμένα ΚΑΕΚ.
    Αν το layer έχει μόνο ένα feature και δεν υπάρχει επιλογή, το παίρνει αυτόματα.
    """
    sel = list(work_layer.selectedFeatures())

    if len(sel) == 0:
        feats = list(work_layer.getFeatures())
        if len(feats) == 1:
            sel = feats
        elif len(feats) == 0:
            raise Exception(f"❌ Το layer '{work_layer.name()}' δεν έχει features.")
        else:
            raise Exception(
                f"❌ Το layer '{work_layer.name()}' έχει {len(feats)} features. "
                f"Επίλεξε από 1 έως {MAX_SELECTED_KAEK} ΚΑΕΚ."
            )

    if len(sel) > MAX_SELECTED_KAEK:
        raise Exception(
            f"❌ Έχεις επιλέξει {len(sel)} ΚΑΕΚ. "
            f"Το όριο αυτού του script είναι {MAX_SELECTED_KAEK}."
        )

    sel = sorted(sel, key=lambda f: _get_feature_kaek(f))
    return sel


def get_work_feature(work_layer):
    feats = get_work_features(work_layer)
    if len(feats) != 1:
        raise Exception(f"❌ Αυτή η βοηθητική λειτουργία θέλει 1 ΚΑΕΚ, βρέθηκαν {len(feats)}.")
    return feats[0]



def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)
    return p


def _unload_layers_pointing_to_path(path: Path):
    pnorm = str(path).replace("\\", "/").lower()
    for lyr in list(PROJECT.mapLayers().values()):
        try:
            src = (lyr.source() or "").replace("\\", "/").lower()
            if pnorm in src:
                PROJECT.removeMapLayer(lyr.id())
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layer detach failed; file writer must still validate its result')


# ============================================================
# 3. GEOMETRY HELPERS
# ============================================================

def _polygon_geometries_from_geometry(geom):
    """
    Επιστρέφει λίστα QgsGeometry που είναι Polygon/MultiPolygon.
    Χρήσιμο γιατί οι τομές στο QGIS μπορεί να επιστρέψουν GeometryCollection,
    παρότι έχουν πολυγωνικό εμβαδόν.
    """
    if geom is None or geom.isEmpty():
        return []

    try:
        flat = QgsWkbTypes.flatType(geom.wkbType())
        if flat in (
            QgsWkbTypes.Polygon,
            QgsWkbTypes.MultiPolygon,
            QgsWkbTypes.CurvePolygon,
            QgsWkbTypes.MultiSurface,
        ):
            return [geom]
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Geometry type probe failed; trying collection conversion')

    try:
        g2 = QgsGeometry(geom)
        ok = g2.convertGeometryCollectionToSubclass(QgsWkbTypes.PolygonGeometry)
        if ok and (not g2.isEmpty()):
            return [g2]
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Geometry collection conversion failed; trying component extraction')

    out = []
    try:
        for sub in geom.asGeometryCollection():
            out.extend(_polygon_geometries_from_geometry(sub))
    except Exception:
        raise RuntimeError('RC20: Polygon component extraction failed; partial geometry rejected') from None

    return out


def _outer_rings_from_geometry(geom):
    """
    Επιστρέφει outer rings ως λίστες QgsPointXY, χωρίς επανάληψη πρώτης κορυφής.
    Υποστηρίζει Polygon/MultiPolygon και GeometryCollection με πολυγωνικά μέρη.
    """
    if geom is None or geom.isEmpty():
        return []

    rings = []
    for pg in _polygon_geometries_from_geometry(geom):
        try:
            if pg.isMultipart():
                mp = pg.asMultiPolygon()
                for poly in mp:
                    if poly and poly[0]:
                        pts = [QgsPointXY(pt) for pt in poly[0]]
                        if len(pts) >= 2:
                            if abs(pts[0].x() - pts[-1].x()) < 1e-12 and abs(pts[0].y() - pts[-1].y()) < 1e-12:
                                pts = pts[:-1]
                        if len(pts) >= 3:
                            rings.append(pts)
            else:
                p = pg.asPolygon()
                if p and p[0]:
                    pts = [QgsPointXY(pt) for pt in p[0]]
                    if len(pts) >= 2:
                        if abs(pts[0].x() - pts[-1].x()) < 1e-12 and abs(pts[0].y() - pts[-1].y()) < 1e-12:
                            pts = pts[:-1]
                    if len(pts) >= 3:
                        rings.append(pts)
        except Exception:
            raise RuntimeError('RC20: Polygon boundary extraction failed; partial rings rejected') from None

    return rings
def _ring_points_from_geometry(geom):
    rings = _outer_rings_from_geometry(geom)
    return rings[0] if rings else []


def _label_point_from_geometry(geom):
    try:
        p = geom.pointOnSurface()
        if p and not p.isEmpty():
            return QgsPointXY(p.asPoint())
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Interior label point unavailable; trying centroid')

    try:
        c = geom.centroid()
        if c and not c.isEmpty():
            return QgsPointXY(c.asPoint())
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Centroid label point unavailable; trying boundary vertex')

    pts = _ring_points_from_geometry(geom)
    return pts[0] if pts else None


def _safe_intersection(g1, g2, fid=None):
    """
    Ασφαλής feature-by-feature τομή.
    Δεν χρησιμοποιεί processing.
    """
    if g1 is None or g1.isEmpty() or g2 is None or g2.isEmpty():
        return None

    try:
        if not g1.intersects(g2):
            return None
    except Exception as e:
        log(f"⚠️ intersects failed fid={fid}: {e}")
        return None

    try:
        inter = g1.intersection(g2)
        if inter is None or inter.isEmpty():
            return None
        return inter
    except Exception as e:
        log(f"⚠️ intersection failed fid={fid}: {e}")
        return None


# ============================================================
# 4. MEMORY LAYERS
# ============================================================

def make_polygon_layer_like(src_layer, name, extra_fields=None):
    vl = QgsVectorLayer(f"MultiPolygon?crs={src_layer.crs().authid()}", name, "memory")
    pr = vl.dataProvider()

    fields = []
    # Κρατάμε βασικά πεδία από τον δασικό χάρτη, όχι όλα αν είναι πολλά.
    src_names = _field_names(src_layer)
    for wanted in [DASIKOS_CAT_FIELD, "KAEK", "kaek", "DKA", "DΚΑ", "DKAMK", "dkamk", "dka", "kodikos", "code", "kcode", "polycode"]:
        if wanted in src_names:
            fld = src_layer.fields().field(wanted)
            if fld.name() not in [f.name() for f in fields]:
                fields.append(QgsField(fld.name(), fld.type(), fld.typeName(), fld.length(), fld.precision()))

    # Ελάχιστα σταθερά πεδία
    names = [f.name() for f in fields]
    if "PART_ID" not in names:
        fields.append(QgsField("PART_ID", QMetaType.Type.Int))
    if "AREA_M2" not in names:
        fields.append(QgsField("AREA_M2", QMetaType.Type.Double, "double", 20, 2))
    if "SRC_FID" not in names:
        fields.append(QgsField("SRC_FID", QMetaType.Type.QString, "string", 40))

    if extra_fields:
        for fld in extra_fields:
            if fld.name() not in [f.name() for f in fields]:
                fields.append(fld)

    pr.addAttributes(fields)
    vl.updateFields()
    return vl


def _require_supported_pst_geometry(geom, kaek):
    """No silent loss of holes or multiple polygon parts in PST_KAEK."""
    if geom is None or geom.isNull() or geom.isEmpty() or not geom.isGeosValid():
        raise ValueError(f"ΚΑΕΚ {kaek}: μη έγκυρη γεωμετρία.")
    if QgsWkbTypes.flatType(geom.wkbType()) not in (QgsWkbTypes.Polygon,QgsWkbTypes.MultiPolygon):
        raise ValueError(f"ΚΑΕΚ {kaek}: απαιτείται πολυγωνική γεωμετρία.")
    parts = geom.asMultiPolygon() if geom.isMultipart() else [geom.asPolygon()]
    if len(parts) != 1:
        raise ValueError(f"ΚΑΕΚ {kaek}: πολυμερές γεωτεμάχιο δεν υποστηρίζεται ακόμη στο DXF.")
    if len(parts[0]) != 1:
        raise ValueError(f"ΚΑΕΚ {kaek}: εσωτερικές οπές δεν υποστηρίζονται ακόμη στο DXF.")


def make_work_selected_layer(work_layer, work_feats, name="WORK_SELECTED"):
    geom_str = QgsWkbTypes.displayString(work_layer.wkbType())
    vl = QgsVectorLayer(f"{geom_str}?crs={work_layer.crs().authid()}", name, "memory")
    pr = vl.dataProvider()
    original_fields = work_layer.fields()
    identity = next((name for name in ("KAEK", "kaek", "ΚΑΕΚ") if name in original_fields.names()), None)
    if identity is None:
        raise ValueError("Απαιτείται πεδίο KAEK, kaek ή ΚΑΕΚ.")
    fields = [QgsField(fld) for fld in original_fields]
    # Normalize only the temporary RC20 copy, never the source layer/provider.
    fields[original_fields.indexFromName(identity)].setName("KAEK")
    if not pr.addAttributes(fields):
        raise ValueError("Αποτυχία δημιουργίας αντιγράφου πεδίων WORK_SELECTED.")
    vl.updateFields()

    out_feats = []
    for work_feat in work_feats:
        _require_supported_pst_geometry(work_feat.geometry(), work_feat[identity])
        nf = QgsFeature(vl.fields())
        nf.setGeometry(work_feat.geometry())
        nf.setAttributes([work_feat[fld.name()] for fld in original_fields])
        out_feats.append(nf)

    pr.addFeatures(out_feats)
    vl.updateExtents()
    return vl


def make_work_one_layer(work_layer, work_feat, name="WORK_ONE"):
    return make_work_selected_layer(work_layer, [work_feat], name)


def _claimed_candidates_contact(a, b):
    """Επαφή μόνο μεταξύ διεκδικούμενων του ίδιου αρχικού ΚΑΕΚ."""
    if a["kaek"] != b["kaek"]:
        return False
    ga, gb = a["geometry"], b["geometry"]
    try:
        if ga.intersects(gb):
            return True
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Claim contact probe failed; trying distance check')
    try:
        return (
            float(ga.distance(gb))
            <= ISOLATED_CLAIM_TOUCH_TOLERANCE_M
        )
    except Exception:
        raise RuntimeError("RC20: claim contact and distance checks could not complete") from None


def _claimed_shared_boundary_length(a, b):
    try:
        shared = a["geometry"].boundary().intersection(
            b["geometry"].boundary()
        )
        return (
            float(shared.length())
            if shared and not shared.isEmpty() else 0.0
        )
    except Exception:
        return 0.0


def _filter_isolated_claim_slivers(candidates):
    """
    FIX39:
    - <1 m² και επαφή με πραγματικό (>=1 m²) διεκδικούμενο του ίδιου ΚΑΕΚ:
      συγχώνευση στο πραγματικό τμήμα, χωρίς νέο PART_ID.
    - <1 m² και καμία επαφή με άλλο διεκδικούμενο του ίδιου ΚΑΕΚ:
      αφαίρεση και επιστροφή στο υπόλοιπο αρχικό ΚΑΕΚ.
    """
    global REMOVED_ISOLATED_CLAIM_SLIVERS
    global MERGED_TOUCHING_CLAIM_SLIVERS
    REMOVED_ISOLATED_CLAIM_SLIVERS = []
    MERGED_TOUCHING_CLAIM_SLIVERS = []

    majors = [
        dict(c) for c in candidates
        if float(c["area"]) >= ISOLATED_CLAIM_SLIVER_MAX_AREA_M2
    ]
    smalls = sorted(
        [
            dict(c) for c in candidates
            if float(c["area"]) < ISOLATED_CLAIM_SLIVER_MAX_AREA_M2
        ],
        key=lambda c: float(c["area"]),
        reverse=True,
    )
    retained_touching_smalls = []

    for candidate in smalls:
        touching_major_indices = [
            i for i, major in enumerate(majors)
            if _claimed_candidates_contact(candidate, major)
        ]

        if touching_major_indices:
            target_index = max(
                touching_major_indices,
                key=lambda i: (
                    _claimed_shared_boundary_length(candidate, majors[i]),
                    float(majors[i]["area"]),
                ),
            )
            target = majors[target_index]
            try:
                merged_geometry = QgsGeometry.unaryUnion([
                    QgsGeometry(target["geometry"]),
                    QgsGeometry(candidate["geometry"]),
                ])
            except Exception:
                merged_geometry = None
            if merged_geometry and not merged_geometry.isEmpty():
                old_area = float(target["area"])
                target["geometry"] = merged_geometry
                target["area"] = float(merged_geometry.area())
                record = {
                    "kaek": candidate["kaek"],
                    "src_fid": str(candidate["source_feature"].id()),
                    "category": candidate["category"],
                    "area_m2": float(candidate["area"]),
                    "target_src_fid": str(target["source_feature"].id()),
                    "target_area_before": old_area,
                    "target_area_after": float(target["area"]),
                    "reason": "AREA_LT_1M2_AND_TOUCHING_MERGED",
                }
                MERGED_TOUCHING_CLAIM_SLIVERS.append(record)
                log(
                    "    FIX39 merge touching claim sliver "
                    f"KAEK={record['kaek']} fid={record['src_fid']} "
                    f"area={record['area_m2']:.9f} -> "
                    f"target_fid={record['target_src_fid']}"
                )
                continue

        touches_small = any(
            _claimed_candidates_contact(candidate, other)
            for other in smalls + retained_touching_smalls
            if other is not candidate
        )
        if touches_small:
            retained_touching_smalls.append(candidate)
        else:
            record = {
                "kaek": candidate["kaek"],
                "src_fid": str(candidate["source_feature"].id()),
                "category": candidate["category"],
                "area_m2": float(candidate["area"]),
                "reason": "AREA_LT_1M2_AND_ISOLATED",
            }
            REMOVED_ISOLATED_CLAIM_SLIVERS.append(record)
            log(
                "    FIX39 remove isolated claim sliver "
                f"KAEK={record['kaek']} fid={record['src_fid']} "
                f"cat={record['category']} area={record['area_m2']:.9f}"
            )

    kept = majors + retained_touching_smalls

    log(
        "FIX39 <1m² RULE: "
        f"candidates={len(candidates)} "
        f"removed={len(REMOVED_ISOLATED_CLAIM_SLIVERS)} "
        f"merged={len(MERGED_TOUCHING_CLAIM_SLIVERS)} "
        f"kept={len(kept)}"
    )
    return kept


def _write_isolated_sliver_report(checks_dir):
    report_path = Path(checks_dir) / "REMOVED_ISOLATED_CLAIM_SLIVERS.txt"
    lines = [
        "FIX39 - ΕΛΕΓΧΟΣ ΤΜΗΜΑΤΩΝ ΚΑΤΩ ΑΠΟ 1 m²",
        "",
        "Κανόνας: εμβαδόν < 1,00 m² και καμία επαφή με άλλο "
        "διεκδικούμενο τμήμα.",
        "Τα αφαιρεθέντα τμήματα παραμένουν στο αντίστοιχο υπόλοιπο "
        "αρχικού ΚΑΕΚ.",
        "Τα εφαπτόμενα τμήματα συγχωνεύονται στο αντίστοιχο πραγματικό "
        "διεκδικούμενο και δεν παίρνουν νέο PART_ID.",
        "",
    ]
    if REMOVED_ISOLATED_CLAIM_SLIVERS:
        for i, record in enumerate(REMOVED_ISOLATED_CLAIM_SLIVERS, 1):
            lines.append(
                f"{i}. KAEK={record['kaek']} | SRC_FID={record['src_fid']} | "
                f"CAT={record['category']} | AREA_M2={record['area_m2']:.9f} | "
                f"REASON={record['reason']}"
            )
    else:
        lines.append("Δεν αφαιρέθηκε κανένα τμήμα.")
    lines.extend(["", "ΣΥΓΧΩΝΕΥΜΕΝΑ ΕΦΑΠΤΟΜΕΝΑ ΤΜΗΜΑΤΑ:"])
    if MERGED_TOUCHING_CLAIM_SLIVERS:
        for i, record in enumerate(MERGED_TOUCHING_CLAIM_SLIVERS, 1):
            lines.append(
                f"{i}. KAEK={record['kaek']} | SRC_FID={record['src_fid']} | "
                f"AREA_M2={record['area_m2']:.9f} | "
                f"TARGET_SRC_FID={record['target_src_fid']} | "
                f"REASON={record['reason']}"
            )
    else:
        lines.append("Δεν συγχωνεύθηκε κανένα τμήμα.")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log("FIX39 sliver report: " + str(report_path))
    return report_path



def build_claimed_parts_for_work_layer(dasikos, work_selected_layer):
    """
    Κάνει scan στα features του δασικού χάρτη που πέφτουν στο bbox κάθε επιλεγμένου ΚΑΕΚ.
    Κρατά ΔΔ/ΔΑ/ΧΧ/ΠΔ και κάνει QgsGeometry.intersection() ανά ΚΑΕΚ.
    Τα αποκοπτόμενα τμήματα παίρνουν:
    - PART_ID συνολικό για όλο το ΔΓΜΔΥ
    - APO_KAEK = ΚΑΕΚ προέλευσης
    - WORK_FID = fid του ΚΑΕΚ προέλευσης
    """
    out = make_polygon_layer_like(dasikos, "CLAIMED_SINGLEPARTS", extra_fields=[
        QgsField("APO_KAEK", QMetaType.Type.QString, "string", 40),
        QgsField("WORK_FID", QMetaType.Type.QString, "string", 40),
        QgsField("NEW_KAEK_ID", QMetaType.Type.QString, "string", 40),
    ])
    pr = out.dataProvider()

    dasikos_fields = _field_names(dasikos)

    feats = []
    raw_candidates = []
    total_bbox = 0
    claimed_seen = 0

    work_feats = list(work_selected_layer.getFeatures())
    log("STEP: BBOX feature-by-feature intersection start")
    log(f"SELECTED KAEK COUNT: {len(work_feats)}")

    for wf in work_feats:
        kaek_clean = _get_feature_kaek(wf)
        work_geom = wf.geometry()
        if work_geom is None or work_geom.isEmpty():
            log(f"  skip empty KAEK geometry: {kaek_clean}")
            continue

        bbox = work_geom.boundingBox()
        req = QgsFeatureRequest().setFilterRect(bbox)

        log(f"  KAEK {kaek_clean}: scan bbox")

        for f in dasikos.getFeatures(req):
            total_bbox += 1

            try:
                cat = str(f[DASIKOS_CAT_FIELD]).strip()
            except Exception:
                cat = ""

            if cat not in CLAIMED_FORMS:
                continue

            claimed_seen += 1
            geom = f.geometry()
            inter = _safe_intersection(geom, work_geom, fid=f.id())
            if inter is None or inter.isEmpty():
                continue

            # FIX24: μία τομή μπορεί να είναι MultiPolygon με δύο ή περισσότερα
            # ασύνδετα τμήματα. Κάθε εξωτερικό πολύγωνο πρέπει να πάρει δικό του
            # PART_ID/Αi, διαφορετικά προκύπτουν δύο AREA_A με το ίδιο TEXT.
            try:
                pieces = inter.asGeometryCollection() if QgsWkbTypes.isMultiType(inter.wkbType()) else [inter]
            except Exception:
                pieces = [inter]

            polygon_pieces = []
            for piece in pieces:
                if piece is None or piece.isEmpty():
                    continue
                try:
                    if QgsWkbTypes.geometryType(piece.wkbType()) != QgsWkbTypes.PolygonGeometry:
                        continue
                    piece_area = float(piece.area())
                except Exception:
                    piece_area = 0.0
                if piece_area <= AREA_EPS:
                    log(f"    skip sliver KAEK={kaek_clean} fid={f.id()} cat={cat} area={piece_area}")
                    continue
                polygon_pieces.append((piece, piece_area))

            for piece, area in polygon_pieces:
                raw_candidates.append({
                    "geometry": QgsGeometry(piece),
                    "area": float(area),
                    "kaek": kaek_clean,
                    "work_fid": str(wf.id()),
                    "source_feature": QgsFeature(f),
                    "category": cat,
                })

    filtered_candidates = _filter_isolated_claim_slivers(raw_candidates)

    for part_id, candidate in enumerate(filtered_candidates, 1):
        piece = candidate["geometry"]
        area = candidate["area"]
        kaek_clean = candidate["kaek"]
        f = candidate["source_feature"]
        cat = candidate["category"]

        nf = QgsFeature(out.fields())
        nf.setGeometry(piece)

        for fld in out.fields():
            name = fld.name()
            if name == "PART_ID":
                nf[name] = part_id
            elif name == "AREA_M2":
                nf[name] = round(area, 2)
            elif name == "SRC_FID":
                nf[name] = str(f.id())
            elif name == "APO_KAEK":
                nf[name] = kaek_clean
            elif name == "WORK_FID":
                nf[name] = candidate["work_fid"]
            elif name == "NEW_KAEK_ID":
                nf[name] = f"NEO_{part_id}"
            elif name in ("KAEK", "kaek"):
                nf[name] = kaek_clean
            elif name in dasikos_fields:
                try:
                    nf[name] = f[name]
                except Exception:
                    raise RuntimeError('RC20: Required source attribute copy failed; incomplete feature rejected') from None

        if DASIKOS_CAT_FIELD in out.fields().names():
            nf[DASIKOS_CAT_FIELD] = cat

        feats.append(nf)
        log(
            f"    keep PART_ID={part_id} KAEK={kaek_clean} "
            f"fid={f.id()} cat={cat} area={area:.3f}"
        )

    pr.addFeatures(feats)
    out.updateExtents()

    kept = len(feats)
    log(
        f"STEP finished: total_bbox={total_bbox}, claimed_seen={claimed_seen}, "
        f"removed_isolated_lt1={len(REMOVED_ISOLATED_CLAIM_SLIVERS)}, "
        f"merged_touching_lt1={len(MERGED_TOUCHING_CLAIM_SLIVERS)}, "
        f"kept={kept}"
    )

    if kept == 0:
        raise Exception("❌ Δεν έμεινε κανένα διεκδικούμενο τμήμα μετά την τομή και το AREA_EPS.")

    return out


def build_claimed_parts_by_bbox(dasikos, work_geom, kaek_clean):
    tmp = QgsVectorLayer("MultiPolygon?crs=" + dasikos.crs().authid(), "WORK_TMP", "memory")
    pr = tmp.dataProvider()
    pr.addAttributes([QgsField("KAEK", QMetaType.Type.QString, "string", 40)])
    tmp.updateFields()
    nf = QgsFeature(tmp.fields())
    nf.setGeometry(work_geom)
    nf["KAEK"] = kaek_clean
    pr.addFeatures([nf])
    tmp.updateExtents()
    return build_claimed_parts_for_work_layer(dasikos, tmp)



def build_forest_final_layer(parts_layer, kaek_clean):
    """
    FOREST_FINAL / TOPO_PROP:
    Ενιαία διεκδικούμενη έκταση από τα κρατημένα τμήματα.
    Δεν χρησιμοποιεί processing/dissolve.
    """
    out = QgsVectorLayer(f"MultiPolygon?crs={parts_layer.crs().authid()}", "FOREST_FINAL_SRC", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("FINAL_ID", QMetaType.Type.Int),
        QgsField("ROLE", QMetaType.Type.QString, "string", 40),
        QgsField("KAEK_REF", QMetaType.Type.QString, "string", 40),
        QgsField("AREA_M2", QMetaType.Type.Double, "double", 20, 2),
        QgsField("NOTE", QMetaType.Type.QString, "string", 120),
    ])
    out.updateFields()

    geoms = []
    for f in parts_layer.getFeatures():
        g = f.geometry()
        if g and not g.isEmpty() and float(g.area()) > AREA_EPS:
            geoms.append(QgsGeometry(g))

    if not geoms:
        raise Exception("❌ Δεν υπάρχουν γεωμετρίες για FOREST_FINAL.")

    try:
        union_geom = QgsGeometry.unaryUnion(geoms)
    except Exception as e:
        log("⚠️ unaryUnion για FOREST_FINAL απέτυχε, κρατώ τα τμήματα ξεχωριστά: " + str(e))
        union_geom = None

    feats = []
    if union_geom and not union_geom.isEmpty() and float(union_geom.area()) > AREA_EPS:
        nf = QgsFeature(out.fields())
        nf.setGeometry(union_geom)
        nf["FINAL_ID"] = 1
        nf["ROLE"] = "FOREST_FINAL"
        nf["KAEK_REF"] = kaek_clean
        nf["AREA_M2"] = round(float(union_geom.area()), 2)
        nf["NOTE"] = "CLAIMED_UNION"
        feats.append(nf)
    else:
        i = 1
        for f in parts_layer.getFeatures():
            g = f.geometry()
            if g and not g.isEmpty() and float(g.area()) > AREA_EPS:
                nf = QgsFeature(out.fields())
                nf.setGeometry(QgsGeometry(g))
                nf["FINAL_ID"] = i
                nf["ROLE"] = "FOREST_FINAL_PART"
                nf["KAEK_REF"] = kaek_clean
                nf["AREA_M2"] = round(float(g.area()), 2)
                nf["NOTE"] = "CLAIMED_SEPARATE"
                feats.append(nf)
                i += 1

    pr.addFeatures(feats)
    out.updateExtents()
    return out


def _rc4_attach_near_parent_boundary(claim_geom, parent_geom, kaek_ref, part_id):
    """Close only a sub-millimetric derived gap between a claim and its parent KAEK.

    The input/source feature is never edited.  A private geometry copy used only
    by DGM_PROP_FINAL is moved through the authentic parent boundary by 0.2 mm
    and clipped back to that boundary.  This creates exact edge contact instead
    of an invalid interior hole caused by floating-point intersection noise.
    """
    if (
        claim_geom is None or claim_geom.isEmpty()
        or parent_geom is None or parent_geom.isEmpty()
    ):
        return QgsGeometry(claim_geom)

    source = QgsGeometry(claim_geom)
    try:
        polygons = source.asMultiPolygon() if source.isMultipart() else [source.asPolygon()]
    except Exception:
        return source
    if not polygons:
        return source

    # RC6/QGIS 3.26: κατασκευάζουμε ρητά τη γραμμική περίμετρο από τις
    # αυθεντικές κορυφές. Έτσι δεν εξαρτόμαστε από boundary() του GEOS.
    try:
        boundary_lines = []
        for parent_ring in _outer_rings_from_geometry(parent_geom):
            if len(parent_ring) >= 3:
                boundary_lines.append(
                    [QgsPointXY(p) for p in parent_ring]
                    + [QgsPointXY(parent_ring[0])]
                )
        parent_boundary = (
            QgsGeometry.fromMultiPolylineXY(boundary_lines)
            if boundary_lines else None
        )
    except Exception as e:
        log(
            f"RC6 parent-boundary build failed: KAEK={kaek_ref} "
            f"PART_ID={part_id}: {e}"
        )
        parent_boundary = None
    if parent_boundary is None or parent_boundary.isEmpty():
        log(
            f"RC6 parent-boundary unavailable: KAEK={kaek_ref} "
            f"PART_ID={part_id}"
        )
        return source

    best = None
    for polygon_index, polygon in enumerate(polygons):
        if not polygon:
            continue
        outer = polygon[0]
        vertex_count = len(outer)
        if vertex_count > 1 and outer[0] == outer[-1]:
            vertex_count -= 1
        for vertex_index in range(vertex_count):
            point = QgsPointXY(outer[vertex_index])
            try:
                result = parent_boundary.closestSegmentWithContext(point)
                squared_distance = float(result[0])
                boundary_point = QgsPointXY(result[1])
            except Exception:
                raise RuntimeError('RC20: Boundary distance computation failed; partial nearest point rejected') from None
            if squared_distance < 0.0:
                continue
            distance = math.sqrt(squared_distance)
            if best is None or distance < best[0]:
                best = (
                    distance, polygon_index, vertex_index,
                    point, boundary_point,
                )

    if best is None:
        log(
            f"RC6 boundary distance unavailable: KAEK={kaek_ref} "
            f"PART_ID={part_id}"
        )
        return source
    distance, polygon_index, vertex_index, point, boundary_point = best

    # RC7: ξεχωρίζουμε την πραγματική κοινή ακμή από την επαφή ενός μόνο
    # σημείου. Μόνο η δεύτερη μπορεί να αφήσει εσωτερική οπή στο GEOS.
    try:
        claim_boundary_lines = []
        for claim_ring in _outer_rings_from_geometry(source):
            if len(claim_ring) >= 3:
                claim_boundary_lines.append(
                    [QgsPointXY(p) for p in claim_ring]
                    + [QgsPointXY(claim_ring[0])]
                )
        claim_boundary = (
            QgsGeometry.fromMultiPolylineXY(claim_boundary_lines)
            if claim_boundary_lines else None
        )
        boundary_contact = (
            claim_boundary.intersection(parent_boundary)
            if claim_boundary is not None else None
        )
        contact_length = (
            float(boundary_contact.length())
            if boundary_contact is not None and not boundary_contact.isEmpty()
            else 0.0
        )
    except Exception:
        contact_length = 0.0
    log(
        f"RC6 boundary distance: KAEK={kaek_ref} PART_ID={part_id} "
        f"distance={distance:.9f}m contact_length={contact_length:.9f}m"
    )
    if distance > RC4_PARENT_CONTACT_TOLERANCE_M:
        return source
    if contact_length > 0.000001:
        return source

    dx = float(boundary_point.x()) - float(point.x())
    dy = float(boundary_point.y()) - float(point.y())
    norm = math.hypot(dx, dy)
    if norm <= 0.0:
        try:
            centroid_point = source.centroid().asPoint()
            dx = float(boundary_point.x()) - float(centroid_point.x())
            dy = float(boundary_point.y()) - float(centroid_point.y())
            norm = math.hypot(dx, dy)
        except Exception:
            norm = 0.0
    if norm <= 0.0:
        return source
    adjusted_point = QgsPointXY(
        float(boundary_point.x())
        + (dx / norm) * RC4_PARENT_CONTACT_OVERSHOOT_M,
        float(boundary_point.y())
        + (dy / norm) * RC4_PARENT_CONTACT_OVERSHOOT_M,
    )

    rebuilt_polygons = []
    for pi, polygon in enumerate(polygons):
        rebuilt_rings = []
        for ri, ring in enumerate(polygon):
            rebuilt_ring = [QgsPointXY(p) for p in ring]
            if pi == polygon_index and ri == 0:
                rebuilt_ring[vertex_index] = adjusted_point
                if len(rebuilt_ring) > 1 and rebuilt_ring[0] == rebuilt_ring[-1]:
                    if vertex_index == 0:
                        rebuilt_ring[-1] = QgsPointXY(adjusted_point)
                    elif vertex_index == len(rebuilt_ring) - 1:
                        rebuilt_ring[0] = QgsPointXY(adjusted_point)
            rebuilt_rings.append(rebuilt_ring)
        rebuilt_polygons.append(rebuilt_rings)

    try:
        rebuilt = (
            QgsGeometry.fromMultiPolygonXY(rebuilt_polygons)
            if len(rebuilt_polygons) > 1
            else QgsGeometry.fromPolygonXY(rebuilt_polygons[0])
        )
        adjusted = rebuilt.intersection(QgsGeometry(parent_geom))
        adjusted = _dxf_make_valid_polygon(adjusted)
        if adjusted is None or adjusted.isEmpty():
            return source
        area_delta = abs(float(adjusted.area()) - float(source.area()))
        if area_delta > AREA_EPS:
            log(
                f"RC4 near-boundary snap rejected: KAEK={kaek_ref} "
                f"PART_ID={part_id} distance={distance:.9f}m "
                f"area_delta={area_delta:.9f}m2"
            )
            return source
        log(
            f"RC4 near-boundary snap: KAEK={kaek_ref} PART_ID={part_id} "
            f"distance={distance:.9f}m area_delta={area_delta:.9f}m2"
        )
        return QgsGeometry(adjusted)
    except Exception as e:
        log(
            f"RC4 near-boundary snap failed safely: KAEK={kaek_ref} "
            f"PART_ID={part_id}: {e}"
        )
        return source


def build_dgm_prop_final_layer(work_selected_layer, parts_layer, forest_final_layer, kaek_group):
    """
    DGM_PROP_FINAL:
    τελικά πολύγωνα ΟΛΩΝ των γεωτεμαχίων που εμπλέκονται στη διόρθωση.

    Για 1 έως 20 αρχικά ΚΑΕΚ:
    1) ΝΕΟ ΚΑΕΚ / ΝΕΑ ΚΑΕΚ από τα αποκοπτόμενα τμήματα
    2) ΥΠΟΛΟΙΠΟ κάθε αρχικού ΚΑΕΚ = αρχικό ΚΑΕΚ - διεκδικούμενα τμήματα που προέρχονται από αυτό
    """
    out = QgsVectorLayer(f"MultiPolygon?crs={work_selected_layer.crs().authid()}", "DGM_PROP_FINAL_SRC", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("FINAL_ID", QMetaType.Type.Int),
        QgsField("ROLE", QMetaType.Type.QString, "string", 40),
        QgsField("LABEL", QMetaType.Type.QString, "string", 80),
        QgsField("KAEK_REF", QMetaType.Type.QString, "string", 40),
        QgsField("PART_REF", QMetaType.Type.QString, "string", 40),
        QgsField("AREA_M2", QMetaType.Type.Double, "double", 20, 2),
        QgsField("NOTE", QMetaType.Type.QString, "string", 200),
    ])
    out.updateFields()

    work_feats = list(work_selected_layer.getFeatures())
    if not work_feats:
        raise Exception("❌ Δεν υπάρχουν επιλεγμένα αρχικά ΚΑΕΚ για DGM_PROP_FINAL.")

    part_geoms = []
    part_names = _field_names(parts_layer)
    for p in parts_layer.getFeatures():
        g = p.geometry()
        if g and not g.isEmpty() and float(g.area()) > AREA_EPS:
            try:
                pid = int(p["PART_ID"])
            except Exception:
                pid = len(part_geoms) + 1
            apo = str(p["APO_KAEK"]).strip() if "APO_KAEK" in part_names and p["APO_KAEK"] not in (None, "") else ""
            if not apo:
                apo = str(p["KAEK"]).strip() if "KAEK" in part_names and p["KAEK"] not in (None, "") else ""
            part_geoms.append((pid, _clean_kaek(apo), QgsGeometry(g), p))

    if not part_geoms:
        raise Exception("❌ Δεν υπάρχουν αποκοπτόμενα τμήματα για DGM_PROP_FINAL.")

    # RC4 operates on private copies used only for DGM_PROP_FINAL.  The
    # FOREST_DD_IN_KAEK layer, AREA_A, vertices and every table retain the
    # original geometries and values.
    parent_by_kaek = {}
    for wf in work_feats:
        parent_by_kaek[_get_feature_kaek(wf)] = QgsGeometry(wf.geometry())
    adjusted_part_geoms = []
    for pid, apo_kaek, geometry, source_feature in part_geoms:
        parent = parent_by_kaek.get(apo_kaek)
        adjusted = _rc4_attach_near_parent_boundary(
            geometry, parent, apo_kaek, pid
        ) if parent is not None else QgsGeometry(geometry)
        adjusted_part_geoms.append((pid, apo_kaek, adjusted, source_feature))
    part_geoms = adjusted_part_geoms

    feats = []
    fid = 1
    mode = str(NEW_KAEK_MODE or "BY_PART").upper().strip()

    parts_by_kaek = {}
    for pid, apo_kaek, g, _p in part_geoms:
        parts_by_kaek.setdefault(apo_kaek, []).append((pid, QgsGeometry(g)))

    if mode == "CONNECTED_PER_KAEK":
        # RC2: ένωση μόνο μέσα στο ίδιο αρχικό ΚΑΕΚ και διάσπαση μόνο σε
        # πραγματικά ασύνδετες πολυγωνικές συνιστώσες. Δεν δημιουργείται
        # κανένα νέο ευθύγραμμο όριο.
        for apo_kaek in sorted(parts_by_kaek):
            entries = parts_by_kaek[apo_kaek]
            try:
                claimed_union = QgsGeometry.unaryUnion(
                    [QgsGeometry(g) for _pid, g in entries]
                )
            except Exception as e:
                raise Exception(
                    f"RC2: απέτυχε η ένωση διεκδικούμενων τμημάτων "
                    f"του ΚΑΕΚ {apo_kaek}: {e}"
                )
            claimed_union = _dxf_make_valid_polygon(claimed_union)
            components = _dxf_polygon_parts(claimed_union)
            if not components:
                raise Exception(
                    f"RC2: δεν δημιουργήθηκε διεκδικούμενη γεωμετρία "
                    f"για το ΚΑΕΚ {apo_kaek}."
                )
            for component_index, component in enumerate(components, 1):
                if float(component.area()) <= AREA_EPS:
                    continue
                nf = QgsFeature(out.fields())
                nf.setGeometry(component)
                nf["FINAL_ID"] = fid
                nf["ROLE"] = "NEO_KAEK"
                nf["LABEL"] = f"ΝΕΟ ΚΑΕΚ {fid}"
                nf["KAEK_REF"] = apo_kaek
                nf["PART_REF"] = "CONNECTED"
                nf["AREA_M2"] = round(float(component.area()), 2)
                nf["NOTE"] = (
                    f"Ενιαίο συνεχόμενο διεκδικούμενο τμήμα "
                    f"του ΚΑΕΚ {apo_kaek}"
                )
                feats.append(nf)
                log(
                    f"RC2 claimed component: KAEK={apo_kaek} "
                    f"component={component_index}/{len(components)} "
                    f"area={float(component.area()):.6f}"
                )
                fid += 1
    elif mode == "UNION":
        try:
            claimed_union = QgsGeometry.unaryUnion([QgsGeometry(g) for _, _, g, _ in part_geoms])
        except Exception as e:
            log("⚠️ unaryUnion για συνολική διεκδικούμενη έκταση απέτυχε: " + str(e))
            claimed_union = part_geoms[0][2]

        if claimed_union and not claimed_union.isEmpty() and float(claimed_union.area()) > AREA_EPS:
            nf = QgsFeature(out.fields())
            nf.setGeometry(claimed_union)
            nf["FINAL_ID"] = fid
            nf["ROLE"] = "NEO_KAEK"
            nf["LABEL"] = "ΝΕΟ ΚΑΕΚ"
            nf["KAEK_REF"] = "ΝΕΟ"
            nf["PART_REF"] = "ALL"
            nf["AREA_M2"] = round(float(claimed_union.area()), 2)
            nf["NOTE"] = "Τελικό νέο γεωτεμάχιο από ένωση αποκοπτόμενων τμημάτων"
            feats.append(nf)
            fid += 1
    else:
        for pid, apo_kaek, g, _p in sorted(part_geoms, key=lambda t: t[0]):
            if g and not g.isEmpty() and float(g.area()) > AREA_EPS:
                nf = QgsFeature(out.fields())
                nf.setGeometry(QgsGeometry(g))
                nf["FINAL_ID"] = fid
                nf["ROLE"] = "NEO_KAEK"
                nf["LABEL"] = f"ΝΕΟ ΚΑΕΚ {pid}"
                nf["KAEK_REF"] = f"ΝΕΟ_{pid}"
                nf["PART_REF"] = _part_label(pid)
                nf["AREA_M2"] = round(float(g.area()), 2)
                nf["NOTE"] = f"Νέο γεωτεμάχιο από τμήμα {_part_label(pid)} του ΚΑΕΚ {apo_kaek}"
                feats.append(nf)
                fid += 1

    for wf in work_feats:
        kaek = _get_feature_kaek(wf)
        work_geom = wf.geometry()
        if work_geom is None or work_geom.isEmpty():
            continue

        geoms_for_kaek = [g for _pid, g in parts_by_kaek.get(kaek, [])]
        if geoms_for_kaek:
            try:
                claimed_for_kaek = QgsGeometry.unaryUnion(geoms_for_kaek)
            except Exception as e:
                log(f"⚠️ unaryUnion για ΚΑΕΚ {kaek} απέτυχε: {e}")
                claimed_for_kaek = geoms_for_kaek[0]

            try:
                remainder = QgsGeometry(work_geom).difference(claimed_for_kaek)
            except Exception as e:
                log(f"⚠️ difference για υπόλοιπο ΚΑΕΚ {kaek} απέτυχε: {e}")
                remainder = None
        else:
            remainder = QgsGeometry(work_geom)

        if remainder and not remainder.isEmpty():
            try:
                rem_area = float(remainder.area())
            except Exception:
                rem_area = 0.0

            if rem_area > AREA_EPS:
                nf = QgsFeature(out.fields())
                nf.setGeometry(remainder)
                nf["FINAL_ID"] = fid
                nf["ROLE"] = "YPOL_ARXIKO_KAEK"
                nf["LABEL"] = "ΥΠΟΛΟΙΠΟ ΑΡΧΙΚΟΥ"
                nf["KAEK_REF"] = kaek
                nf["PART_REF"] = "REMAINDER"
                nf["AREA_M2"] = round(rem_area, 2)
                nf["NOTE"] = "Αρχικό ΚΑΕΚ μετά την αφαίρεση των διεκδικούμενων τμημάτων του"
                feats.append(nf)
                fid += 1

    if not feats:
        raise Exception("❌ Δεν δημιουργήθηκε κανένα τελικό πολύγωνο DGM_PROP_FINAL.")

    pr.addFeatures(feats)
    out.updateExtents()
    log(f"DGM_PROP_FINAL features: {len(feats)}")
    return out



def build_vertices_layer(parts_layer, out_name, nd=3):
    out = QgsVectorLayer(f"Point?crs={parts_layer.crs().authid()}", out_name, "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("PART_ID", QMetaType.Type.Int),
        QgsField("TMHMA", QMetaType.Type.QString, "string", 20),
        QgsField("MORFH", QMetaType.Type.QString, "string", 20),
        QgsField("VNO_L", QMetaType.Type.Int),
        QgsField("TXT", QMetaType.Type.QString, "string", 40),
        QgsField("X", QMetaType.Type.Double, "double", 20, nd),
        QgsField("Y", QMetaType.Type.Double, "double", 20, nd),
        QgsField("EMVADON_TM", QMetaType.Type.Double, "double", 20, 2),
        QgsField("ORD", QMetaType.Type.Int),
    ])
    out.updateFields()

    names = _field_names(parts_layer)
    feats = []
    global_no = 1
    for p in parts_layer.getFeatures():
        pid = int(p["PART_ID"]) if "PART_ID" in names and p["PART_ID"] is not None else 1
        morfh = str(p[DASIKOS_CAT_FIELD]).strip() if DASIKOS_CAT_FIELD in names and p[DASIKOS_CAT_FIELD] is not None else ""
        try:
            part_area = round(float(p.geometry().area()), 2)
        except Exception:
            part_area = None

        pts = ([pt for ring in _outer_rings_from_geometry(p.geometry()) for pt in ring]
               if globals().get("DGMDY_VERTEX_REGISTRY_HOOK") else _ring_points_from_geometry(p.geometry()))
        local_no = 1

        for pt in pts:
            # Συνεχής αρίθμηση κορυφών όλων των διεκδικούμενων τμημάτων: Δ1, Δ2, Δ3...
            # Το τμήμα παραμένει στο TMHMA, π.χ. Δ1, Δ2, ενώ η κορυφή γράφεται στο TXT.
            lbl = _claimed_vertex_label(global_no)
            nf = QgsFeature(out.fields())
            nf.setGeometry(QgsGeometry.fromPointXY(pt))
            nf["PART_ID"] = pid
            nf["TMHMA"] = _part_label(pid)
            nf["MORFH"] = morfh
            nf["VNO_L"] = global_no
            nf["TXT"] = lbl
            nf["X"] = round(float(pt.x()), nd)
            nf["Y"] = round(float(pt.y()), nd)
            nf["EMVADON_TM"] = part_area
            nf["ORD"] = global_no
            feats.append(nf)
            local_no += 1
            global_no += 1

    pr.addFeatures(feats)
    out.updateExtents()
    return out


def build_kaek_vertices_layer(work_selected_layer, kaek_group, nd=3):
    out = QgsVectorLayer(f"Point?crs={work_selected_layer.crs().authid()}", f"KORYFES_KAEK_{kaek_group}", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("KAEK", QMetaType.Type.QString, "string", 40),
        QgsField("RING_ID", QMetaType.Type.Int),
        QgsField("VNO", QMetaType.Type.Int),
        QgsField("TXT", QMetaType.Type.QString, "string", 40),
        QgsField("X", QMetaType.Type.Double, "double", 20, nd),
        QgsField("Y", QMetaType.Type.Double, "double", 20, nd),
        QgsField("ORD", QMetaType.Type.Int),
    ])
    out.updateFields()

    feats = []
    global_no = 1
    for wf in work_selected_layer.getFeatures():
        kaek = _get_feature_kaek(wf)
        rings = _outer_rings_from_geometry(wf.geometry())
        local_no = 1
        for ring_idx, ring in enumerate(rings, start=1):
            for pt in ring:
                nf = QgsFeature(out.fields())
                nf.setGeometry(QgsGeometry.fromPointXY(pt))
                nf["KAEK"] = kaek
                nf["RING_ID"] = ring_idx
                nf["VNO"] = global_no
                nf["TXT"] = str(global_no)
                nf["X"] = round(float(pt.x()), nd)
                nf["Y"] = round(float(pt.y()), nd)
                nf["ORD"] = global_no
                feats.append(nf)
                local_no += 1
                global_no += 1

    pr.addFeatures(feats)
    out.updateExtents()
    return out



def build_parts_table_layer(parts_layer, vertices_layer, kaek_group):
    out = QgsVectorLayer("None", "DGMDY_PARTS_CORRECTION", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("TMHMA", QMetaType.Type.QString, "string", 20),
        QgsField("MORFH", QMetaType.Type.QString, "string", 20),
        QgsField("PERIGRAFH", QMetaType.Type.QString, "string", 4000),
        QgsField("EMVADON_TM", QMetaType.Type.Double, "double", 20, 2),
        QgsField("APO_KAEK", QMetaType.Type.QString, "string", 40),
        QgsField("DKA_DKAMK", QMetaType.Type.QString, "string", 80),
        QgsField("SE_KAEK_DKAMK", QMetaType.Type.QString, "string", 80),
    ])
    out.updateFields()

    labels_by_part = {}
    for v in vertices_layer.getFeatures():
        pid = int(v["PART_ID"])
        labels_by_part.setdefault(pid, []).append(str(v["TXT"]))

    names = _field_names(parts_layer)
    dka_field = _pick_existing_field(parts_layer, DKA_FIELD_CANDIDATES)

    feats = []
    for p in parts_layer.getFeatures():
        pid = int(p["PART_ID"])
        kath = str(p[DASIKOS_CAT_FIELD]).strip() if DASIKOS_CAT_FIELD in names and p[DASIKOS_CAT_FIELD] is not None else ""
        apo_kaek = str(p["APO_KAEK"]).strip() if "APO_KAEK" in names and p["APO_KAEK"] not in (None, "") else kaek_group
        dka_val = str(p[dka_field]).strip() if dka_field and dka_field in names and p[dka_field] not in (None, "") else ""
        area = round(float(p.geometry().area()), 2)

        vlist = labels_by_part.get(pid, [])
        chunks = []
        for i in range(0, len(vlist), WRAP_VERTS_PER_LINE):
            chunks.append(", ".join(vlist[i:i + WRAP_VERTS_PER_LINE]))

        if not chunks:
            vtxt = "()"
        elif len(chunks) == 1:
            vtxt = "(" + chunks[0] + ")"
        else:
            chunks[0] = "(" + chunks[0]
            chunks[-1] = chunks[-1] + ")"
            vtxt = "\n".join(chunks)

        desc_parts = []
        if kath:
            desc_parts.append(f"Μορφή {kath}")
        if dka_val:
            desc_parts.append(f"ΔΚΑ/ΔΚΑΜΚ {dka_val}")

        perigrafh = " - ".join(desc_parts) + ": " + vtxt if desc_parts else vtxt

        nf = QgsFeature(out.fields())
        nf["TMHMA"] = _part_label(pid)
        nf["MORFH"] = kath
        nf["PERIGRAFH"] = perigrafh
        nf["EMVADON_TM"] = area
        nf["APO_KAEK"] = apo_kaek
        nf["DKA_DKAMK"] = dka_val
        nf["SE_KAEK_DKAMK"] = f"ΔΗΜΙΟΥΡΓΙΑ\nΝΕΟΥ\nΚΑΕΚ {pid}"
        feats.append(nf)

    pr.addFeatures(feats)
    out.updateExtents()
    return out



def build_koryfes_ypod2(kaek_vertices, part_vertices):
    out = QgsVectorLayer("None", "KORYFES_YPOD2", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("PART_ID", QMetaType.Type.Int),
        QgsField("VNO", QMetaType.Type.QString, "string", 40),
        QgsField("X", QMetaType.Type.Double, "double", 20, 6 if "REG_ID" in part_vertices.fields().names() else 3),
        QgsField("Y", QMetaType.Type.Double, "double", 20, 6 if "REG_ID" in part_vertices.fields().names() else 3),
        QgsField("ORD", QMetaType.Type.Int),
    ])
    out.updateFields()

    def keyxy(x, y):
        nd = 6 if "REG_ID" in part_vertices.fields().names() else 3
        return (round(float(x), nd), round(float(y), nd))

    def digits(txt):
        nums = re.findall(r"(\d+)", str(txt or ""))
        return int(nums[-1]) if nums else 0

    def ord_value(feat):
        try:
            if "ORD" in feat.fields().names() and feat["ORD"] not in (None, ""):
                return int(feat["ORD"])
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Vertex order unavailable; trying explicit vertex label')
        try:
            return digits(feat["TXT"])
        except Exception:
            return 0

    rows = {}

    for f in kaek_vertices.getFeatures():
        k = keyxy(f["X"], f["Y"])
        rows[k] = {
            "PART_ID": 0,
            "VNO": str(f["TXT"]),
            "X": f["X"],
            "Y": f["Y"],
            "ORD": ord_value(f),
        }

    for f in part_vertices.getFeatures():
        k = keyxy(f["X"], f["Y"])
        rows[k] = {
            "PART_ID": int(f["PART_ID"]),
            "VNO": str(f["TXT"]),
            "X": f["X"],
            "Y": f["Y"],
            "ORD": ord_value(f),
        }

    feats = []
    for _, r in sorted(rows.items(), key=lambda kv: (kv[1]["PART_ID"], kv[1]["ORD"], kv[1]["X"], kv[1]["Y"])):
        nf = QgsFeature(out.fields())
        nf["PART_ID"] = r["PART_ID"]
        nf["VNO"] = r["VNO"]
        nf["X"] = r["X"]
        nf["Y"] = r["Y"]
        nf["ORD"] = r["ORD"]
        feats.append(nf)

    pr.addFeatures(feats)
    out.updateExtents()
    return out




# ============================================================
# 4A2. ΠΙΝΑΚΕΣ ΥΠΟΔΕΙΓΜΑΤΟΣ 2 – ΠΛΗΡΗΣ ΓΕΩΜΕΤΡΙΚΗ ΜΕΤΑΒΟΛΗ
# ============================================================

def build_polygon_vertices_table(poly_layer, out_name, title_func, geom_id_func=None, role_filter=None, nd=3, txt_label_func=None):
    """
    Γενικός πίνακας κορυφών για αρχικό ΚΑΕΚ, διεκδικούμενα τμήματα,
    τελικό υπόλοιπο ΚΑΕΚ και νέα ΚΑΕΚ.
    Γράφει όλες τις outer rings. Αν προκύψει MultiPolygon, το RING_ID
    ξεχωρίζει τα επιμέρους δαχτυλίδια/πολύγωνα.
    """
    out = QgsVectorLayer(f"Point?crs={poly_layer.crs().authid()}", out_name, "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("PINAKAS", QMetaType.Type.QString, "string", 160),
        QgsField("GEOM_ID", QMetaType.Type.QString, "string", 40),
        QgsField("GEOM_LABEL", QMetaType.Type.QString, "string", 80),
        QgsField("ROLE", QMetaType.Type.QString, "string", 40),
        QgsField("RING_ID", QMetaType.Type.Int),
        QgsField("VNO", QMetaType.Type.Int),
        QgsField("TXT", QMetaType.Type.QString, "string", 40),
        QgsField("X", QMetaType.Type.Double, "double", 20, nd),
        QgsField("Y", QMetaType.Type.Double, "double", 20, nd),
        QgsField("EMVADON_TM", QMetaType.Type.Double, "double", 20, 2),
        QgsField("ORD", QMetaType.Type.Int),
    ])
    out.updateFields()

    names = _field_names(poly_layer)
    feats = []
    seq = 1
    global_no = 1

    for f in poly_layer.getFeatures():
        role = str(f["ROLE"]).strip() if "ROLE" in names and f["ROLE"] not in (None, "") else ""

        if role_filter:
            allowed = [str(x).strip() for x in role_filter]
            if role not in allowed:
                continue

        g = f.geometry()
        if g is None or g.isEmpty():
            continue

        try:
            area = round(float(g.area()), 2)
        except Exception:
            area = None

        try:
            title = title_func(f, seq)
        except TypeError:
            title = title_func(f)

        if geom_id_func:
            try:
                geom_id = str(geom_id_func(f, seq))
            except TypeError:
                geom_id = str(geom_id_func(f))
        else:
            geom_id = str(seq)

        geom_label = ""
        for cand in ["LABEL", "PART_REF", "KAEK_REF", "TMHMA"]:
            if cand in names and f[cand] not in (None, ""):
                geom_label = str(f[cand])
                break
        if not geom_label:
            geom_label = geom_id

        rings = _outer_rings_from_geometry(g)
        local_no = 1
        for ring_idx, ring in enumerate(rings, start=1):
            for pt in ring:
                nf = QgsFeature(out.fields())
                nf.setGeometry(QgsGeometry.fromPointXY(pt))
                nf["PINAKAS"] = title
                nf["GEOM_ID"] = geom_id
                nf["GEOM_LABEL"] = geom_label
                nf["ROLE"] = role
                nf["RING_ID"] = ring_idx
                nf["VNO"] = global_no
                if txt_label_func:
                    try:
                        nf["TXT"] = str(txt_label_func(f, seq, global_no, local_no))
                    except TypeError:
                        nf["TXT"] = str(txt_label_func(global_no))
                else:
                    nf["TXT"] = str(global_no)
                nf["X"] = round(float(pt.x()), nd)
                nf["Y"] = round(float(pt.y()), nd)
                nf["EMVADON_TM"] = area
                nf["ORD"] = global_no
                feats.append(nf)
                local_no += 1
                global_no += 1

        seq += 1

    pr.addFeatures(feats)
    out.updateExtents()
    return out


def build_claimed_vertices_table(parts_layer, kaek_group, nd=3):
    names = _field_names(parts_layer)

    def title_func(f, seq):
        pid = int(f["PART_ID"]) if "PART_ID" in names and f["PART_ID"] not in (None, "") else seq
        apo = str(f["APO_KAEK"]).strip() if "APO_KAEK" in names and f["APO_KAEK"] not in (None, "") else kaek_group
        return f"ΠΙΝΑΚΑΣ ΣΥΝΤΕΤΑΓΜΕΝΩΝ ΚΟΡΥΦΩΝ ΔΙΕΚΔΙΚΟΥΜΕΝΟΥ ΤΜΗΜΑΤΟΣ {_part_label(pid)} ΑΠΟ ΚΑΕΚ {apo}"

    def id_func(f, seq):
        pid = int(f["PART_ID"]) if "PART_ID" in names and f["PART_ID"] not in (None, "") else seq
        return _part_label(pid)

    return build_polygon_vertices_table(
        parts_layer,
        "KORYFES_DIEKDIKOUMENON",
        title_func,
        id_func,
        role_filter=None,
        nd=nd,
        txt_label_func=_claimed_vertex_label
    )



def build_initial_vertices_table(work_selected_layer, kaek_group, nd=3):
    return build_polygon_vertices_table(
        work_selected_layer,
        "KORYFES_ARXIKOU_KAEK",
        lambda f, seq: f"ΠΙΝΑΚΑΣ ΣΥΝΤΕΤΑΓΜΕΝΩΝ ΚΟΡΥΦΩΝ ΑΡΧΙΚΟΥ ΓΕΩΤΕΜΑΧΙΟΥ ΚΑΕΚ {_get_feature_kaek(f)}",
        lambda f, seq: _get_feature_kaek(f),
        role_filter=None,
        nd=nd
    )



def build_final_kaek_vertices_table(dgm_final_layer, kaek_group, nd=3):
    names = _field_names(dgm_final_layer)

    def title_func(f, seq):
        kref = str(f["KAEK_REF"]).strip() if "KAEK_REF" in names and f["KAEK_REF"] not in (None, "") else kaek_group
        return f"ΠΙΝΑΚΑΣ ΣΥΝΤΕΤΑΓΜΕΝΩΝ ΚΟΡΥΦΩΝ ΤΕΛΙΚΟΥ ΓΕΩΤΕΜΑΧΙΟΥ ΚΑΕΚ {kref} ΜΕΤΑ ΤΗ ΔΙΟΡΘΩΣΗ"

    def id_func(f, seq):
        return str(f["KAEK_REF"]).strip() if "KAEK_REF" in names and f["KAEK_REF"] not in (None, "") else str(seq)

    return build_polygon_vertices_table(
        dgm_final_layer,
        "KORYFES_TELIKOU_KAEK",
        title_func,
        id_func,
        role_filter=("YPOL_ARXIKO_KAEK",),
        nd=nd
    )



def build_new_kaek_vertices_table(dgm_final_layer, nd=3):
    def title_func(f, seq):
        label = str(f["LABEL"]).strip() if "LABEL" in _field_names(dgm_final_layer) and f["LABEL"] not in (None, "") else f"ΝΕΟ ΚΑΕΚ {seq}"
        return f"ΠΙΝΑΚΑΣ ΣΥΝΤΕΤΑΓΜΕΝΩΝ ΚΟΡΥΦΩΝ {label}"

    def id_func(f, seq):
        if "PART_REF" in _field_names(dgm_final_layer) and f["PART_REF"] not in (None, ""):
            return str(f["PART_REF"])
        return f"NEO_{seq}"

    return build_polygon_vertices_table(
        dgm_final_layer,
        "KORYFES_NEON_KAEK",
        title_func,
        id_func,
        role_filter=("NEO_KAEK",),
        nd=nd
    )


def build_area_balance_layer(work_selected_layer, parts_layer, dgm_final_layer, kaek_group):
    out = QgsVectorLayer("None", "DGMDY_AREA_BALANCE", "memory")
    pr = out.dataProvider()
    pr.addAttributes([
        QgsField("AA", QMetaType.Type.Int),
        QgsField("PERIGRAFH", QMetaType.Type.QString, "string", 160),
        QgsField("KAEK_REF", QMetaType.Type.QString, "string", 40),
        QgsField("EMVADON_PRIN", QMetaType.Type.Double, "double", 20, 8),
        QgsField("METAVOLI", QMetaType.Type.Double, "double", 20, 8),
        QgsField("EMVADON_META", QMetaType.Type.Double, "double", 20, 8),
        QgsField("PARATHRHSH", QMetaType.Type.QString, "string", 200),
    ])
    out.updateFields()

    initial_by_kaek = {}
    for wf in work_selected_layer.getFeatures():
        k = _get_feature_kaek(wf)
        g = wf.geometry()
        initial_by_kaek[k] = float(g.area()) if g and not g.isEmpty() else 0.0

    claimed_by_kaek = {k: 0.0 for k in initial_by_kaek.keys()}
    pnames = _field_names(parts_layer)
    for p in parts_layer.getFeatures():
        g = p.geometry()
        if not (g and not g.isEmpty()):
            continue
        apo = str(p["APO_KAEK"]).strip() if "APO_KAEK" in pnames and p["APO_KAEK"] not in (None, "") else ""
        apo = _clean_kaek(apo)
        claimed_by_kaek.setdefault(apo, 0.0)
        claimed_by_kaek[apo] += float(g.area())

    remainder_by_kaek = {}
    new_rows = []
    dnames = _field_names(dgm_final_layer)
    for f in dgm_final_layer.getFeatures():
        role = str(f["ROLE"]).strip() if "ROLE" in dnames and f["ROLE"] not in (None, "") else ""
        area = float(f.geometry().area()) if f.geometry() and not f.geometry().isEmpty() else 0.0
        if role == "YPOL_ARXIKO_KAEK":
            kref = str(f["KAEK_REF"]).strip() if "KAEK_REF" in dnames and f["KAEK_REF"] not in (None, "") else ""
            remainder_by_kaek[_clean_kaek(kref)] = remainder_by_kaek.get(_clean_kaek(kref), 0.0) + area
        elif role == "NEO_KAEK":
            label = str(f["LABEL"]).strip() if "LABEL" in dnames and f["LABEL"] not in (None, "") else "ΝΕΟ ΚΑΕΚ"
            kref = str(f["KAEK_REF"]).strip() if "KAEK_REF" in dnames and f["KAEK_REF"] not in (None, "") else "ΝΕΟ"
            new_rows.append((label, kref, area))

    feats = []
    aa = 1
    total_claimed = 0.0

    for kaek in sorted(initial_by_kaek.keys()):
        initial_area = initial_by_kaek.get(kaek, 0.0)
        claimed = claimed_by_kaek.get(kaek, 0.0)
        total_claimed += claimed
        # Πλήρης ακρίβεια γεωμετρίας. Στρογγυλοποίηση μόνο στην παρουσίαση.
        remainder_area = remainder_by_kaek.get(kaek, 0.0)
        if abs(initial_area - claimed - remainder_area) > AREA_EPS:
            raise ValueError("Ασυμφωνία γεωμετρικού ισοζυγίου: " + kaek)

        nf = QgsFeature(out.fields())
        nf["AA"] = aa
        nf["PERIGRAFH"] = "Αρχικό γεωτεμάχιο μετά τη διόρθωση"
        nf["KAEK_REF"] = kaek
        nf["EMVADON_PRIN"] = initial_area
        nf["METAVOLI"] = -claimed
        nf["EMVADON_META"] = remainder_area
        nf["PARATHRHSH"] = "Αρχικό ΚΑΕΚ μείον τα διεκδικούμενα τμήματα που προέρχονται από αυτό"
        feats.append(nf)
        aa += 1

    for label, kref, area in new_rows:
        nf = QgsFeature(out.fields())
        nf["AA"] = aa
        nf["PERIGRAFH"] = label
        nf["KAEK_REF"] = kref
        nf["EMVADON_PRIN"] = 0.0
        nf["METAVOLI"] = area
        nf["EMVADON_META"] = area
        nf["PARATHRHSH"] = "Νέο γεωτεμάχιο από αποκοπτόμενο/διεκδικούμενο τμήμα"
        feats.append(nf)
        aa += 1

    nf = QgsFeature(out.fields())
    nf["AA"] = aa
    nf["PERIGRAFH"] = "Σύνολο διεκδικούμενης έκτασης"
    nf["KAEK_REF"] = ""
    nf["EMVADON_PRIN"] = None
    nf["METAVOLI"] = total_claimed
    nf["EMVADON_META"] = total_claimed
    nf["PARATHRHSH"] = "Άθροισμα όλων των αποκοπτόμενων/διεκδικούμενων τμημάτων"
    feats.append(nf)

    pr.addFeatures(feats)
    out.updateExtents()
    log(f"AREA BALANCE: selected_kaek={len(initial_by_kaek)}, claimed_total={total_claimed}")
    return out



def clean_tables_dir_for_current_run(tables_dir: Path):
    """
    Καθαρίζει παλιά CSV του προηγούμενου run ώστε η σύνοψη να μη δείχνει
    παρωχημένα αρχεία, π.χ. παλιά KORYFES_TMHMA_*.csv.
    """
    patterns = [
        "DGMDY_*.csv",
        "KORYFES_*.csv",
    ]
    for pat in patterns:
        for p in tables_dir.glob(pat):
            try:
                p.unlink()
            except Exception:
                raise RuntimeError('RC20: Stale coordinate table could not be removed; export stopped') from None


def _log_layer_count(layer, name):
    try:
        log(f"COUNT {name}: {layer.featureCount()}")
    except Exception:
        log(f"COUNT {name}: ?")


def write_generic_csv(layer, csv_path: Path, fields=None):
    names = _field_names(layer)
    if fields is None:
        fields = names

    with csv_path.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, delimiter=";")
        w.writerow(fields)
        for f in layer.getFeatures():
            row = []
            for name in fields:
                if name in names:
                    val = f[name]
                    row.append(val if val is not None else "")
                else:
                    row.append("")
            w.writerow(row)


def write_grouped_vertices_csv(vertices_layer, out_dir: Path, filename_prefix: str):
    """
    Γράφει ένα CSV ανά GEOM_ID, χρήσιμο για να αντιγραφεί κάθε πίνακας χωριστά στο Υπόδειγμα.
    """
    names = _field_names(vertices_layer)
    if "GEOM_ID" not in names:
        return

    groups = {}
    for f in vertices_layer.getFeatures():
        gid = str(f["GEOM_ID"] or "GEOM")
        groups.setdefault(gid, []).append(f)

    for gid, feats in groups.items():
        safe_gid = re.sub(r"[^A-Za-z0-9_]+", "_", gid).strip("_") or "GEOM"
        csv_path = out_dir / f"{filename_prefix}_{safe_gid}.csv"
        fields = ["PINAKAS", "GEOM_ID", "GEOM_LABEL", "RING_ID", "VNO", "TXT", "X", "Y", "EMVADON_TM", "ORD"]
        fields += [n for n in ("SRC_TXT", "REG_ID") if n in names]
        with csv_path.open("w", encoding="utf-8-sig", newline="") as fp:
            w = csv.writer(fp, delimiter=";")
            w.writerow(fields)
            for f in sorted(feats, key=lambda ff: (int(ff["RING_ID"] or 0), int(ff["ORD"] or 0))):
                w.writerow([f[name] if name in names and f[name] is not None else "" for name in fields])



# ============================================================
# 4B. ΔΗΜΟΣΙΕΥΣΗ LAYERS ΣΤΟ PROJECT ΧΩΡΙΣ ΝΑ ΠΕΙΡΑΖΟΥΜΕ LAYOUTS
# ============================================================

def _project_layer_by_exact_name(name):
    """
    Βρίσκει layer στο project με ακριβές όνομα.
    Χρήσιμο για να ενημερώνουμε το ΥΠΑΡΧΟΝ layer και να μη χαλάει
    η σύνδεση των attribute tables στα layouts.
    """
    for lyr in PROJECT.mapLayers().values():
        try:
            if lyr.name() == name:
                return lyr
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layer lookup failed; remaining layer search continues')
    return None


def _copy_fields_to_layer_if_needed(target, source):
    """
    Προσπαθεί να φέρει τα πεδία του target ίδια με του source.
    Σε memory layers είναι ασφαλές. Αν αποτύχει, αφήνει τα υπάρχοντα.
    """
    try:
        target_names = [f.name() for f in target.fields()]
        source_names = [f.name() for f in source.fields()]
        if target_names == source_names:
            return True

        pr = target.dataProvider()

        # Διαγραφή παλιών πεδίων
        if len(target.fields()) > 0:
            pr.deleteAttributes(list(range(len(target.fields()))))
            target.updateFields()

        # Προσθήκη νέων πεδίων
        pr.addAttributes(source.fields().toList())
        target.updateFields()
        return True
    except Exception as e:
        log(f"⚠️ Δεν μπόρεσα να συγχρονίσω πεδία στο layer {target.name()}: {e}")
        return False


def _clear_layer_features(target):
    """
    Σβήνει όλα τα features από υπάρχον layer.
    Δεν αφαιρεί το layer από το project, άρα κρατάει ίδιο layer id.
    Αυτό είναι το κρίσιμο για να μη χαλάνε οι πίνακες των υποδειγμάτων.
    """
    try:
        ids = [f.id() for f in target.getFeatures()]
        if not ids:
            return True

        # Προσπάθεια με dataProvider
        try:
            ok = target.dataProvider().deleteFeatures(ids)
            target.updateExtents()
            target.triggerRepaint()
            if ok:
                return True
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Provider clear failed; trying editing session')

        # Fallback με editing session
        try:
            if not target.isEditable():
                target.startEditing()
            target.deleteFeatures(ids)
            target.commitChanges()
            target.updateExtents()
            target.triggerRepaint()
            return True
        except Exception as e:
            log(f"⚠️ Δεν μπόρεσα να καθαρίσω features στο layer {target.name()}: {e}")
            try:
                target.rollBack()
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Layer clear rollback failed; caller receives failure')
            return False

    except Exception as e:
        log(f"⚠️ clear layer failed για {target.name()}: {e}")
        return False


def _append_source_features_to_target(target, source):
    """
    Προσθέτει στο target αντίγραφα των features του source,
    με αντιστοίχιση πεδίων με βάση το όνομα.
    """
    try:
        target_fields = target.fields()
        target_names = [f.name() for f in target_fields]
        source_names = [f.name() for f in source.fields()]

        new_features = []
        for sf in source.getFeatures():
            nf = QgsFeature(target_fields)

            try:
                g = sf.geometry()
                if g and not g.isEmpty():
                    nf.setGeometry(QgsGeometry(g))
            except Exception:
                raise RuntimeError('RC20: Source geometry copy failed; incomplete feature rejected') from None

            attrs = []
            for name in target_names:
                if name in source_names:
                    try:
                        attrs.append(sf[name])
                    except Exception:
                        attrs.append(None)
                else:
                    attrs.append(None)
            nf.setAttributes(attrs)
            new_features.append(nf)

        if not new_features:
            target.updateExtents()
            target.triggerRepaint()
            return True

        try:
            ok, _ = target.dataProvider().addFeatures(new_features)
        except Exception:
            ok = False

        if not ok:
            try:
                if not target.isEditable():
                    target.startEditing()
                ok2 = target.addFeatures(new_features)
                target.commitChanges()
                ok = bool(ok2)
            except Exception as e:
                log(f"⚠️ Δεν μπόρεσα να προσθέσω features στο layer {target.name()}: {e}")
                try:
                    target.rollBack()
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Feature append rollback failed; caller receives failure')
                ok = False

        target.updateExtents()
        target.triggerRepaint()
        return bool(ok)

    except Exception as e:
        log(f"⚠️ append features failed για {target.name()}: {e}")
        return False


def publish_layer_keep_layout_links(source_layer, target_name):
    """
    Δημοσιεύει layer στο QGIS με σταθερό όνομα.

    Αν υπάρχει ήδη layer με αυτό το όνομα:
    - ΔΕΝ το αφαιρεί από το project.
    - Αδειάζει τα features του.
    - Βάζει μέσα τα νέα features.
    - Έτσι διατηρείται το ίδιο layer id και τα layout tables
      που ήταν δεμένα σε αυτό το layer συνεχίζουν να δουλεύουν.

    Αν δεν υπάρχει:
    - Προσθέτει το νέο source_layer στο project.
    - Τότε μπορεί να χρειαστεί μία μόνο αρχική σύνδεση στο layout,
      αλλά στις επόμενες εκτελέσεις θα ενημερώνεται αυτόματα.
    """
    source_layer.setName(target_name)

    target = _project_layer_by_exact_name(target_name)
    if target is None:
        PROJECT.addMapLayer(source_layer, True)
        log(f"PROJECT ADD layer: {target_name}")
        return source_layer

    # Αν το υπάρχον layer δεν μπορεί να δεχτεί features, αφήνουμε fallback.
    if not target.isValid():
        PROJECT.addMapLayer(source_layer, True)
        log(f"PROJECT ADD fallback invalid old layer: {target_name}")
        return source_layer

    # Προσπάθεια ενημέρωσης υπάρχοντος layer in-place.
    _copy_fields_to_layer_if_needed(target, source_layer)
    ok_clear = _clear_layer_features(target)
    ok_add = _append_source_features_to_target(target, source_layer) if ok_clear else False

    if ok_clear and ok_add:
        log(f"PROJECT UPDATE existing layer in-place: {target_name}")
        return target

    # Αν αποτύχει η in-place ενημέρωση, προσθέτουμε το source με προσωρινό όνομα.
    # Δεν πειράζουμε layouts για να μη ρίξουμε το QGIS.
    safe_name = target_name + "_NEW"
    source_layer.setName(safe_name)
    PROJECT.addMapLayer(source_layer, True)
    log(f"⚠️ PROJECT ADD as {safe_name} επειδή απέτυχε in-place update του {target_name}")
    return source_layer



# ============================================================
# 4C. ΜΟΝΙΜΑ GPKG-BACKED LAYERS ΓΙΑ PROJECT / LAYOUTS
# ============================================================

def _provider_name(layer):
    try:
        return str(layer.providerType() or "")
    except Exception:
        return ""


def _is_memory_layer(layer):
    return _provider_name(layer).lower() == "memory" or str(layer.source() or "").lower().startswith("memory")


def _target_layers_in_project(target_names):
    target_set = set(target_names)
    out = []
    for lyr in list(PROJECT.mapLayers().values()):
        try:
            if lyr.name() in target_set:
                out.append(lyr)
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layer enumeration failed for a source')
    return out


def collect_layout_table_bindings(target_names):
    """
    Κρατά αναφορές σε Attribute Tables των layouts που είναι δεμένα στα παλιά layers,
    ώστε μετά την αντικατάσταση με GPKG-backed layers να επανασυνδεθούν αυτόματα.
    """
    bindings = []
    target_set = set(target_names)

    try:
        layouts = PROJECT.layoutManager().layouts()
    except Exception:
        layouts = []

    for layout in layouts:
        objects = []
        try:
            objects.extend(list(layout.items()))
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layout item enumeration failed')
        try:
            objects.extend(list(layout.multiFrames()))
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layout multiframe enumeration failed')

        for obj in objects:
            vl = None
            for meth in ["vectorLayer", "sourceLayer", "layer"]:
                try:
                    if hasattr(obj, meth):
                        cand = getattr(obj, meth)()
                        if cand is not None:
                            vl = cand
                            break
                except Exception:
                    _RC20_SECURITY_LOG.debug('RC20: Optional layout layer accessor failed; trying alternate accessor')
            if vl is None:
                continue
            try:
                nm = vl.name()
                if nm in target_set:
                    bindings.append((obj, nm, layout.name()))
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Layout table binding discovery failed for an item')

    if bindings:
        log(f"LAYOUT TABLE BINDINGS FOUND: {len(bindings)}")
    return bindings


def _set_layout_table_layer(obj, new_layer):
    for meth in ["setVectorLayer", "setSourceLayer", "setLayer"]:
        try:
            if hasattr(obj, meth):
                getattr(obj, meth)(new_layer)
                try:
                    obj.refresh()
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Table refresh failed after binding')
                return True
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Optional table refresh failed after successful binding')
    return False


def reconnect_layout_tables_to_gpkg(bindings, new_layers_by_name):
    if not bindings:
        return
    ok = 0
    for obj, old_name, layout_name in bindings:
        nl = new_layers_by_name.get(old_name)
        if nl is None:
            continue
        if _set_layout_table_layer(obj, nl):
            ok += 1
            log(f"LAYOUT TABLE RECONNECTED: {layout_name} -> {old_name}")
    try:
        for layout in PROJECT.layoutManager().layouts():
            layout.refresh()
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layout refresh failed after table reconnection')
    log(f"LAYOUT TABLE RECONNECT OK: {ok}/{len(bindings)}")


def load_gpkg_layer(gpkg_path: Path, layer_name: str, project_name: str = None):
    nm = project_name or layer_name
    uri = f"{str(gpkg_path)}|layername={layer_name}"
    lyr = QgsVectorLayer(uri, nm, "ogr")
    if not lyr.isValid():
        raise Exception(f"❌ Δεν φορτώνεται από GPKG το layer {layer_name}: {gpkg_path}")
    lyr.setName(nm)
    return lyr


def _case_layer_name(base_name: str, suffix: str) -> str:
    """
    Όνομα layer στο project για συγκεκριμένη υπόθεση.
    Δεν αφορά το επίσημο filename του DXF/PDF· αφορά μόνο το QGIS project.
    """
    if not CASE_SPECIFIC_PROJECT_LAYER_NAMES:
        return base_name
    safe_suffix = re.sub(r"[^A-Za-z0-9_]+", "_", str(suffix or "")).strip("_")
    return f"{base_name}_{safe_suffix}" if safe_suffix else base_name


def _base_layer_name_from_project_name(project_name: str, base_names):
    """
    Επιστρέφει το σταθερό/base όνομα ενός output layer, ακόμη και αν το
    project layer έχει suffix υπόθεσης.
    """
    nm = str(project_name or "")
    # Μεγαλύτερα πρώτα ώστε KORYFES_KAEK_... να μην κοπεί πρόωρα.
    for base in sorted([str(x) for x in base_names], key=len, reverse=True):
        if nm == base or nm.startswith(base + "_"):
            return base
    return None


def _find_style_source_for_base(base_name: str, skip_project_name: str = None):
    """
    Βρίσκει υπάρχον layer με ίδιο base όνομα για να αντιγράψει συμβολισμό/labels.
    Προτιμά το ακριβές παλιό όνομα και μετά παλιότερα case-specific layers.
    """
    exact = _project_layer_by_exact_name(base_name)
    if exact is not None and exact.name() != skip_project_name:
        return exact

    for lyr in PROJECT.mapLayers().values():
        try:
            nm = lyr.name()
            if nm == skip_project_name:
                continue
            if nm.startswith(base_name + "_"):
                return lyr
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Style source lookup failed for a layer; trying remaining layers')
    return None


def _copy_style_and_labels(src_layer, dst_layer):
    """Αντιγράφει ό,τι μπορεί από renderer/labels/opacity χωρίς να αποτυγχάνει το script."""
    if src_layer is None or dst_layer is None:
        return
    try:
        if hasattr(src_layer, "renderer") and src_layer.renderer() is not None:
            dst_layer.setRenderer(src_layer.renderer().clone())
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Renderer copy failed')
    try:
        if hasattr(src_layer, "labeling") and src_layer.labeling() is not None:
            dst_layer.setLabeling(src_layer.labeling().clone())
            dst_layer.setLabelsEnabled(src_layer.labelsEnabled())
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Label styling copy failed')
    try:
        dst_layer.setOpacity(src_layer.opacity())
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layer opacity copy failed')
    try:
        dst_layer.triggerRepaint()
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layer repaint failed after styling')


# ============================================================
# RC20 - ΣΤΑΘΕΡΗ ΣΥΜΒΟΛΟΓΙΑ ΑΝΑΦΟΡΑΣ PROJECT + LAYOUT
# ============================================================

def _rc20_set_renderer(layer, symbol, label):
    """Αλλάζει ΜΟΝΟ τον renderer ενός οπτικού layer. Δεν αγγίζει δεδομένα/labels."""
    if layer is None or symbol is None:
        return 0
    try:
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))
        layer.triggerRepaint()
        log(f"RC20 REFERENCE STYLE: {label} -> {layer.name()}")
        return 1
    except Exception as e:
        log(f"⚠️ RC20 reference style failed {label}: {e}")
        return 0


def _rc20_marker(fill_rgba, outline_rgba, size_mm=1.8, outline_mm=0.28):
    return QgsMarkerSymbol.createSimple({
        "name": "circle",
        "color": fill_rgba,
        "outline_color": outline_rgba,
        "outline_width": str(outline_mm),
        "size": str(size_mm),
    })


def _rc20_fill(fill_rgba, brush_style, outline_rgba, outline_mm=0.45):
    return QgsFillSymbol.createSimple({
        "color": fill_rgba,
        "style": brush_style,
        "outline_color": outline_rgba,
        "outline_style": "solid",
        "outline_width": str(outline_mm),
    })


def _rc20_outline_no_fill(outline_rgba, outline_mm=1.16, outline_style="dash"):
    """Περίγραμμα χωρίς γέμισμα, όπως στα χειροκίνητα styles FOREST_FINAL / WORK_SELECTED."""
    return QgsFillSymbol.createSimple({
        "color": "255,255,255,0",
        "style": "no",
        "outline_color": outline_rgba,
        "outline_style": outline_style,
        "outline_width": f"{float(outline_mm):.6f}",
        "joinstyle": "miter",
        "capstyle": "square",
    })


def _apply_rc20_reference_symbology(new_layers_by_base):
    """
    Εφαρμόζει μόνο τη χειροκίνητη συμβολογία που έδωσε ο χρήστης με screenshots
    από τα πραγματικά Symbol settings. Δεν αγγίζει το DASIKOS_XARTIS_2026.
    """
    if not new_layers_by_base:
        return 0

    changed = 0

    # --- κορυφές: χρώματα όπως στο επιθυμητό υπόμνημα ---
    point_specs = {
        "KORYFES_ARXIKOU_KAEK":      ("255,255,255,0", "52,107,253,255"),
        "KORYFES_DIEKDIKOUMENON":    ("255,255,255,0", "253,47,33,255"),
        "KORYFES_NEON_KAEK":         ("211,162,171,255", "154,116,124,255"),
        "KORYFES_TELIKOU_KAEK":      ("190,170,57,255", "138,122,39,255"),
        "DGMDY_VERTICES_DD":         ("136,96,173,255", "96,67,121,255"),
    }
    for base, (fill, outline) in point_specs.items():
        lyr = new_layers_by_base.get(base)
        changed += _rc20_set_renderer(
            lyr,
            _rc20_marker(fill, outline, size_mm=1.8, outline_mm=0.28),
            base,
        )

    # Το KORYFES_KAEK έχει δυναμικό base name, π.χ. KORYFES_KAEK_<ΚΑΕΚ>.
    for base, lyr in new_layers_by_base.items():
        if str(base).startswith("KORYFES_KAEK_"):
            changed += _rc20_set_renderer(
                lyr,
                _rc20_marker("180,101,172,255", "128,73,123,255", size_mm=1.8, outline_mm=0.28),
                base,
            )

    # --- πολύγωνα βάσει screenshots συμβόλων ---
    # DGM_PROP_FINAL_SRC: πράσινη λοξή διαγράμμιση / με λεπτό πράσινο περίγραμμα.
    changed += _rc20_set_renderer(
        new_layers_by_base.get("DGM_PROP_FINAL_SRC"),
        _rc20_fill("87,184,78,255", "b_diagonal", "87,184,78,255", 0.15),
        "DGM_PROP_FINAL_SRC",
    )

    # FOREST_FINAL_SRC: χωρίς γέμισμα, κόκκινο διακεκομμένο περίγραμμα, 1.16 mm.
    changed += _rc20_set_renderer(
        new_layers_by_base.get("FOREST_FINAL_SRC"),
        _rc20_outline_no_fill("255,23,12,255", outline_mm=1.16, outline_style="dash"),
        "FOREST_FINAL_SRC",
    )

    # FOREST_DD_IN_KAEK: κόκκινη λοξή διαγράμμιση \ με λεπτό κόκκινο περίγραμμα.
    changed += _rc20_set_renderer(
        new_layers_by_base.get("FOREST_DD_IN_KAEK"),
        _rc20_fill("255,80,80,255", "f_diagonal", "255,80,80,255", 0.15),
        "FOREST_DD_IN_KAEK",
    )

    # WORK_SELECTED: χωρίς γέμισμα, μπλε διακεκομμένο περίγραμμα, 1.16 mm.
    changed += _rc20_set_renderer(
        new_layers_by_base.get("WORK_SELECTED"),
        _rc20_outline_no_fill("31,99,248,255", outline_mm=1.16, outline_style="dash"),
        "WORK_SELECTED",
    )

    # WORK_KAEK: μόνο μπλε περίγραμμα χωρίς γέμισμα.
    try:
        work_layer = find_layer(WORK_LAYER_HINTS)
    except Exception:
        work_layer = None
    changed += _rc20_set_renderer(
        work_layer,
        _rc20_fill("255,255,255,0", "no", "4,0,248,255", 0.45),
        "WORK_KAEK",
    )

    return changed


def _freeze_case_layout_legends_rc20(layout):
    """
    Κλείνει την Αυτόματη ενημέρωση ΜΟΝΟ αφού έχουν εφαρμοστεί οι RC20 renderers.
    Έτσι το legend μένει χειροκίνητα επεξεργάσιμο χωρίς να αλλάζει σύμβολα.
    Οι διαστάσεις patch αντιστοιχούν περίπου στο υπόμνημα αναφοράς (5 x 3 mm).
    """
    changed = 0
    try:
        items = list(layout.items())
    except Exception:
        items = []

    for legend in items:
        if type(legend).__name__ != "QgsLayoutItemLegend":
            continue
        try:
            if hasattr(legend, "refresh"):
                legend.refresh()
            if hasattr(legend, "setSymbolWidth"):
                legend.setSymbolWidth(5.0)
            if hasattr(legend, "setSymbolHeight"):
                legend.setSymbolHeight(3.0)
            if hasattr(legend, "setAutoUpdateModel"):
                legend.setAutoUpdateModel(False)
            if hasattr(legend, "refresh"):
                legend.refresh()
            changed += 1
            log(f"RC20 LEGEND LOCKED TO REFERENCE SYMBOLS: {layout.name()}")
        except Exception as e:
            log(f"⚠️ RC20 legend lock failed {layout.name()}: {e}")
    return changed


def _apply_template_map_styles_to_case_layers(template_layout, new_layers_by_base, base_names, already_styled=None):
    """
    FIX61 / RC13:
    Μεταφέρει στο πραγματικό project layer το style που είναι αποθηκευμένο
    στο map item του προτύπου Α1/Α2. Έτσι τα case layers εμφανίζονται στο
    QGIS όπως στον χάρτη του προτύπου, χωρίς χειροκίνητο styling.

    - Δεν αφαιρεί/κρύβει κανένα layer.
    - Δεν αλλάζει δεδομένα, πεδία, γεωμετρίες ή DXF.
    - Προτιμά layerStyleOverrides του layout όταν υπάρχουν.
    - Αν δεν υπάρχει override, αντιγράφει renderer/labeling/opacity από το
      αντίστοιχο παλιό layer του template.
    - Το already_styled επιτρέπει στο Α1 να έχει προτεραιότητα και στο Α2
      να συμπληρώνει μόνο όσα base layers δεν βρέθηκαν στο Α1.
    """
    if not APPLY_TEMPLATE_MAP_STYLES_TO_PROJECT or template_layout is None:
        return 0

    if already_styled is None:
        already_styled = set()

    applied = 0
    for m in _iter_layout_map_items(template_layout):
        try:
            old_layers = list(m.layers()) if hasattr(m, "layers") else []
        except Exception:
            old_layers = []

        try:
            overrides = dict(m.layerStyleOverrides()) if hasattr(m, "layerStyleOverrides") else {}
        except Exception:
            overrides = {}

        for src in old_layers:
            try:
                base = _base_layer_name_from_project_name(src.name(), base_names)
            except Exception:
                base = None
            if not base or base in already_styled:
                continue

            dst = new_layers_by_base.get(base)
            if dst is None:
                continue

            success = False
            style_xml = None
            try:
                style_xml = overrides.get(src.id())
            except Exception:
                style_xml = None

            if style_xml:
                try:
                    QgsMapLayerStyle(style_xml).writeToLayer(dst)
                    success = True
                    log(f"FIX61 PROJECT STYLE FROM TEMPLATE OVERRIDE: {template_layout.name()} | {base}")
                except Exception as e:
                    log(f"⚠️ FIX61 style override failed {base}: {e}")

            if not success:
                try:
                    _copy_style_and_labels(src, dst)
                    success = True
                    log(f"FIX61 PROJECT STYLE FROM TEMPLATE LAYER: {template_layout.name()} | {base}")
                except Exception as e:
                    log(f"⚠️ FIX61 style clone failed {base}: {e}")

            if success:
                already_styled.add(base)
                applied += 1
                try:
                    dst.triggerRepaint()
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Template styled layer repaint failed')

    return applied



def replace_project_layers_with_gpkg(gpkg_path: Path, layer_names, layout_bindings=None, project_names_by_layer=None, remove_existing_layers=True):
    """
    Φορτώνει GPKG-backed layers στο project.

    FIX18:
    - Το GPKG μπορεί να κρατά τα σταθερά layer names.
    - Το project layer name μπορεί να είναι μοναδικό ανά υπόθεση.
    - Αφαιρούνται μόνο τα layers της ίδιας υπόθεσης/ίδιου project name,
      όχι τα παλιά layers άλλων υποθέσεων.
    """
    layer_names = list(layer_names)
    project_names_by_layer = project_names_by_layer or {name: name for name in layer_names}
    project_target_names = [project_names_by_layer.get(name, name) for name in layer_names]

    if remove_existing_layers:
        old_layers = _target_layers_in_project(project_target_names)
        for lyr in old_layers:
            try:
                PROJECT.removeMapLayer(lyr.id())
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Old project layer removal failed')

    new_by_base = {}
    new_by_project_name = {}
    for name in layer_names:
        project_name = project_names_by_layer.get(name, name)
        lyr = load_gpkg_layer(gpkg_path, name, project_name)

        # Αν υπάρχει παλιό layer με ίδιο base όνομα, αντιγράφουμε συμβολισμό/labels
        # για να μη χρειάζεται να ξαναστήνονται τα styles από την αρχή.
        src_style = _find_style_source_for_base(name, skip_project_name=project_name)
        _copy_style_and_labels(src_style, lyr)

        PROJECT.addMapLayer(lyr, True)
        new_by_base[name] = lyr
        new_by_project_name[project_name] = lyr
        try:
            log(f"PROJECT LOAD GPKG layer: {project_name} | source layer={name} | features={lyr.featureCount()}")
        except Exception:
            log(f"PROJECT LOAD GPKG layer: {project_name} | source layer={name}")

    if RECONNECT_LAYOUT_TABLES_TO_GPKG and layout_bindings:
        reconnect_layout_tables_to_gpkg(layout_bindings, new_by_base)

    return new_by_base


# ============================================================
# 4D. CASE-SPECIFIC LAYOUTS ΓΙΑ ΝΑ ΜΗΝ ΑΛΛΑΖΟΥΝ ΤΑ ΠΑΛΙΑ
# ============================================================

def _layout_by_name(name: str):
    try:
        lm = PROJECT.layoutManager()
        if hasattr(lm, "layoutByName"):
            return lm.layoutByName(name)
        for l in lm.layouts():
            if l.name() == name:
                return l
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layout lookup failed')
    return None


def _load_qpt_as_template_layout(qpt_path: Path, layout_name: str):
    """Φορτώνει ένα BASE.qpt στο τρέχον έργο ως καθαρό πρότυπο layout."""
    if _layout_by_name(layout_name) is not None:
        return _layout_by_name(layout_name)
    if not qpt_path.exists():
        log(f"⚠️ Δεν βρέθηκε αρχείο προτύπου: {qpt_path}")
        return None

    try:
        doc = QDomDocument()
        ok = doc.setContent(qpt_path.read_text(encoding="utf-8", errors="replace"))
        # Σε διαφορετικές εκδόσεις Qt το setContent επιστρέφει bool ή tuple.
        if isinstance(ok, tuple):
            ok = ok[0]
        if ok is False:
            raise Exception("μη έγκυρο XML/QPT")

        layout = QgsPrintLayout(PROJECT)
        layout.initializeDefaults()
        loaded = layout.loadFromTemplate(doc, QgsReadWriteContext())
        if loaded is False:
            raise Exception("το QGIS δεν φόρτωσε το QPT")
        layout.setName(layout_name)
        if not PROJECT.layoutManager().addLayout(layout):
            raise Exception("το Layout Manager δεν πρόσθεσε το πρότυπο")
        log(f"FIX24 QPT TEMPLATE LOADED: {qpt_path.name} -> {layout_name}")
        return layout
    except Exception as e:
        log(f"⚠️ Αποτυχία φόρτωσης QPT {qpt_path}: {e}")
        return None


def _ensure_template_layouts_loaded():
    layouts_dir = ROOT_DIR / "04_layouts"
    specs = [
        ("YPODEIGMA_1_A1", layouts_dir / "YPODEIGMA_1_A1_BASE.qpt"),
        ("YPODEIGMA_2_A1", layouts_dir / "YPODEIGMA_2_A1_BASE.qpt"),
    ]
    for layout_name, qpt_path in specs:
        if _layout_by_name(layout_name) is None:
            _load_qpt_as_template_layout(qpt_path, layout_name)


def _first_existing_layout_name(candidates):
    for name in candidates:
        if _layout_by_name(name) is not None:
            return name
    return None


def _clean_template_base_name(template_name: str) -> str:
    name = str(template_name or "LAYOUT")
    name = re.sub(r"_?TEMPLATE$", "", name, flags=re.IGNORECASE)
    return name


def _duplicate_layout_safe(template_layout, new_name: str):
    """
    Δημιουργεί duplicate layout με αμυντικό τρόπο για QGIS 3.26.
    Αν υπάρχει ήδη και REUSE_EXISTING_CASE_LAYOUTS=True, επιστρέφει το υπάρχον.
    """
    lm = PROJECT.layoutManager()
    existing = _layout_by_name(new_name)
    if existing is not None and REBUILD_EXISTING_CASE_LAYOUTS:
        try:
            lm.removeLayout(existing)
            log(f"FIX23 LAYOUT REBUILT FROM TEMPLATE: {new_name}")
            existing = None
        except Exception as e:
            log(f"⚠️ Δεν μπόρεσε να αφαιρεθεί το παλιό case layout {new_name}: {e}")

    if existing is not None and REUSE_EXISTING_CASE_LAYOUTS:
        log(f"LAYOUT REUSE: {new_name}")
        return existing

    if existing is not None and not REUSE_EXISTING_CASE_LAYOUTS:
        i = 2
        base = new_name
        while _layout_by_name(f"{base}_{i:02d}") is not None:
            i += 1
        new_name = f"{base}_{i:02d}"

    try:
        if hasattr(lm, "duplicateLayout"):
            dup = lm.duplicateLayout(template_layout, new_name)
            if dup is None:
                dup = _layout_by_name(new_name)
            if dup is not None:
                log(f"LAYOUT DUPLICATED: {template_layout.name()} -> {new_name}")
                return dup
    except Exception as e:
        log(f"⚠️ duplicateLayout failed για {template_layout.name()} -> {new_name}: {e}")

    log(f"⚠️ Δεν δημιουργήθηκε layout {new_name}. Θα χρειαστεί χειροκίνητο duplicate από {template_layout.name()}.")
    return None


def _set_table_layer_if_possible(obj, new_layer):
    """Συνδέει Attribute Table/MultiFrame σε νέο vector layer, αν το API το επιτρέπει."""
    for meth in ["setVectorLayer", "setSourceLayer", "setLayer"]:
        try:
            if hasattr(obj, meth):
                getattr(obj, meth)(new_layer)
                # FIX23: ΔΕΝ καλούμε resetColumns(). Η κλήση αυτή αντικαθιστά
                # τις επιλεγμένες στήλες/πλάτη του QPT με όλα τα πεδία του
                # layer και προκαλεί την οριζόντια επικάλυψη των πινάκων.
                try:
                    obj.refresh()
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Table refresh failed after layer assignment')
                return True
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Optional table refresh failed after layer assignment')
    return False


def _get_table_layer_if_possible(obj):
    for meth in ["vectorLayer", "sourceLayer", "layer"]:
        try:
            if hasattr(obj, meth):
                cand = getattr(obj, meth)()
                if cand is not None:
                    return cand
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Optional table layer accessor failed; trying alternate accessor')
    return None


def _iter_layout_table_objects(layout):
    objects = []
    try:
        objects.extend(list(layout.multiFrames()))
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layout multiframe listing failed')
    try:
        objects.extend(list(layout.items()))
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Layout item listing failed')
    return objects


def _iter_layout_map_items(layout):
    try:
        for item in layout.items():
            # Αποφεύγουμε import QgsLayoutItemMap για μεγαλύτερη συμβατότητα.
            if hasattr(item, "setLayers") and hasattr(item, "layers"):
                yield item
    except Exception:
        return


def _table_frame_y(obj):
    """Ελάχιστη κατακόρυφη θέση frame ενός Attribute Table."""
    ys = []
    try:
        for fr in obj.frames():
            try:
                ys.append(float(fr.pagePositionWithUnits().y()))
            except Exception:
                try:
                    ys.append(float(fr.pos().y()))
                except Exception:
                    _RC20_SECURITY_LOG.debug('RC20: Frame position accessor failed; using available positions')
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Table frame position enumeration failed')
    return min(ys) if ys else 1.0e12


def _table_frame_count(obj):
    try:
        return len(list(obj.frames()))
    except Exception:
        return 0


def _set_table_frames_visible(obj, visible=True):
    """Εμφάνιση/απόκρυψη όλων των frames ενός layout table, χωρίς διαγραφή."""
    changed = 0
    try:
        frames = list(obj.frames())
    except Exception:
        frames = []
    for fr in frames:
        done = False
        for meth in ("setVisibility", "setVisible"):
            try:
                if hasattr(fr, meth):
                    getattr(fr, meth)(bool(visible))
                    done = True
                    break
            except Exception:
                _RC20_SECURITY_LOG.debug('RC20: Frame visibility accessor failed; trying alternate accessor')
        if done:
            changed += 1
    return changed


def _table_base_name(obj, base_names):
    lyr = _get_table_layer_if_possible(obj)
    if lyr is None:
        return None
    try:
        return _base_layer_name_from_project_name(lyr.name(), base_names)
    except Exception:
        return None


def _configure_coord_table_columns(obj):
    """
    FIX60: Κρατά αποκλειστικά TXT, X, Y σε Attribute Table.
    Το Y εμφανίζεται με επικεφαλίδα Ψ. Δεν καλεί resetColumns().
    """
    if obj is None or not hasattr(obj, "columns") or not hasattr(obj, "setColumns"):
        return False
    try:
        cols = list(obj.columns())
    except Exception:
        return False

    wanted = {"TXT": "TXT", "X": "X", "Y": "Ψ"}
    kept = []
    seen = set()
    for col in cols:
        attr = ""
        heading = ""
        try:
            if hasattr(col, "attribute"):
                attr = str(col.attribute() or "").strip().strip('\"').strip("'")
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Optional table column attribute accessor failed')
        try:
            if hasattr(col, "heading"):
                heading = str(col.heading() or "").strip()
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Optional table column heading accessor failed')
        key = attr.upper() if attr else heading.upper()
        # Μερικά QPT μπορεί να έχουν expression τύπου "Y".
        key = key.strip().strip('\"').strip("'")
        if key not in wanted or key in seen:
            continue
        try:
            if hasattr(col, "setHeading"):
                col.setHeading(wanted[key])
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Coordinate table heading update failed')
        kept.append(col)
        seen.add(key)

    # Δεν ρισκάρουμε resetColumns ή κατασκευή νέων στηλών αν το QPT δεν έχει
    # ήδη τις τρεις επιθυμητές στήλες.
    if seen != {"TXT", "X", "Y"}:
        log(f"⚠️ FIX60 TABLE COLUMNS: βρέθηκαν {sorted(seen)} αντί TXT/X/Y - ο πίνακας έμεινε ανέπαφος")
        return False

    try:
        obj.setColumns(kept)
        if hasattr(obj, "refresh"):
            obj.refresh()
        return True
    except Exception as e:
        log(f"⚠️ FIX60 setColumns failed: {e}")
        return False


def _disable_unwanted_case_map_labels(new_layers_by_base):
    """
    FIX60: κλείνει labels/callouts μόνο στα παραγόμενα case layers που
    δεν θέλουμε να γράφουν πάνω στον χάρτη. Δεν πειράζει δεδομένα ή DXF.
    """
    disabled = 0
    for base in LAYOUT_DISABLE_LABELS_BASE_NAMES:
        lyr = new_layers_by_base.get(base)
        if lyr is None:
            continue
        try:
            lyr.setLabelsEnabled(False)
            lyr.triggerRepaint()
            disabled += 1
            log(f"FIX60 MAP LABELS OFF: {lyr.name()} ({base})")
        except Exception as e:
            log(f"⚠️ FIX60 labels off failed {base}: {e}")
    return disabled


def _configure_a2_coordinate_tables(layout, new_layers_by_base, base_names):
    """
    FIX60 / πραγματικό MASTER4:
    - πίνακας πολλών frames #1 -> ΑΡΧΙΚΑ ΚΑΕΚ
    - πίνακας πολλών frames #2/τελευταίος -> ΔΙΕΚΔΙΚΟΥΜΕΝΑ
    - και στους δύο μόνο TXT, X, Ψ
    - ο παλιός μονός πίνακας ΔΙΕΚΔΙΚΟΥΜΕΝΩΝ κρύβεται ώστε να μη διπλασιάζεται
    - οι βοηθητικοί πίνακες ΔΙΟΡΘΩΣΗΣ/ΙΣΟΖΥΓΙΟΥ παραμένουν στις θέσεις τους.
    """
    if "YPODEIGMA_2_A1" not in str(layout.name()).upper():
        return 0

    try:
        tables = [o for o in layout.multiFrames() if hasattr(o, "frames")]
    except Exception:
        tables = []
    if not tables:
        return 0

    multi = sorted(
        [o for o in tables if _table_frame_count(o) > 1],
        key=lambda o: (_table_frame_count(o), _table_frame_y(o))
    )
    singles = sorted(
        [o for o in tables if _table_frame_count(o) <= 1],
        key=_table_frame_y
    )

    selected = []
    configured = 0

    # 1. Αρχικά ΚΑΕΚ
    if multi:
        obj = multi[0]
        lyr = new_layers_by_base.get("KORYFES_ARXIKOU_KAEK")
        if lyr is not None and _set_table_layer_if_possible(obj, lyr):
            _set_table_frames_visible(obj, True)
            _configure_coord_table_columns(obj)
            selected.append(obj)
            configured += 1
            log(f"FIX60 A2 TABLE: {layout.name()} -> ΑΡΧΙΚΑ ΚΑΕΚ | frames={_table_frame_count(obj)}")

    # 2. Διεκδικούμενα: προτιμάμε τον δεύτερο/μεγαλύτερο multi-frame χώρο
    claimed_obj = None
    if len(multi) >= 2:
        claimed_obj = multi[-1]
    elif singles:
        claimed_obj = singles[0]
    if claimed_obj is not None:
        lyr = new_layers_by_base.get("KORYFES_DIEKDIKOUMENON")
        if lyr is not None and _set_table_layer_if_possible(claimed_obj, lyr):
            _set_table_frames_visible(claimed_obj, True)
            _configure_coord_table_columns(claimed_obj)
            selected.append(claimed_obj)
            configured += 1
            log(f"FIX60 A2 TABLE: {layout.name()} -> ΔΙΕΚΔΙΚΟΥΜΕΝΑ | frames={_table_frame_count(claimed_obj)}")

    # Στο MASTER4 ο πρώτος μονός πίνακας ήταν τα ΔΙΕΚΔΙΚΟΥΜΕΝΑ.
    # Αφού τα μεταφέραμε στον μεγάλο multi-frame χώρο, τον κρύβουμε για να μην διπλασιάζεται.
    remaining_singles = list(singles)
    if len(multi) >= 2 and remaining_singles:
        _set_table_frames_visible(remaining_singles[0], False)
        log(f"FIX60 A2 TABLE HIDDEN: old single claimed table | y={_table_frame_y(remaining_singles[0]):.3f}")
        remaining_singles = remaining_singles[1:]

    # Οι δύο επόμενοι μονό-frame πίνακες παραμένουν: διόρθωση και ισοζύγιο.
    for obj, base in zip(remaining_singles, ("DGMDY_PARTS_CORRECTION", "DGMDY_AREA_BALANCE")):
        lyr = new_layers_by_base.get(base)
        if lyr is not None and _set_table_layer_if_possible(obj, lyr):
            _set_table_frames_visible(obj, True)
            log(f"FIX60 A2 AUX TABLE: {layout.name()} -> {base}")

    # Οποιοσδήποτε άλλος coordinate table του template (ΝΕΑ/ΤΕΛΙΚΑ κ.λπ.)
    # που δεν είναι ένας από τους δύο επιλεγμένους κρύβεται.
    selected_ids = {id(o) for o in selected}
    for obj in tables:
        if id(obj) in selected_ids:
            continue
        base = _table_base_name(obj, base_names)
        if base in A2_COORD_TABLE_HIDDEN_BASES:
            _set_table_frames_visible(obj, False)
            log(f"FIX60 A2 COORD TABLE HIDDEN: {layout.name()} -> {base}")

    return configured


def _bind_unconnected_ypod2_tables(layout, new_layers_by_base):
    """
    FIX21 fallback για το πραγματικό MASTER4:
    Το YPODEIGMA_2_A1 έχει 5 Attribute Tables χωρίς vectorLayerSource.
    Τα αναγνωρίζει από τον αριθμό frames και, για τα μονά frames, από την
    κατακόρυφη θέση τους.
    """
    if "YPODEIGMA_2_A1" not in str(layout.name()).upper():
        return 0, 0

    unbound = []
    try:
        candidates = list(layout.multiFrames())
    except Exception:
        candidates = []

    for obj in candidates:
        if _get_table_layer_if_possible(obj) is None and hasattr(obj, "frames"):
            unbound.append(obj)

    if not unbound:
        return 0, 0

    assigned = []
    multi = sorted([o for o in unbound if _table_frame_count(o) > 1],
                   key=lambda o: (_table_frame_count(o), _table_frame_y(o)))
    singles = sorted([o for o in unbound if _table_frame_count(o) <= 1],
                     key=_table_frame_y)

    # FIX60: στο MASTER4 οι δύο μεγάλοι multi-frame χώροι χρησιμοποιούνται πλέον
    # για ΑΡΧΙΚΑ ΚΑΕΚ και ΔΙΕΚΔΙΚΟΥΜΕΝΑ (όχι ΝΕΑ ΚΑΕΚ).
    if multi:
        assigned.append((multi[0], "KORYFES_ARXIKOU_KAEK"))
    if len(multi) >= 2:
        assigned.append((multi[-1], "KORYFES_DIEKDIKOUMENON"))

    # Η οριστική διάταξη/απόκρυψη του παλιού single claimed table γίνεται από
    # _configure_a2_coordinate_tables() μετά την κανονική επανασύνδεση.
    single_targets = [
        "KORYFES_DIEKDIKOUMENON",
        "DGMDY_PARTS_CORRECTION",
        "DGMDY_AREA_BALANCE",
    ]
    for obj, base in zip(singles, single_targets):
        assigned.append((obj, base))

    ok = 0
    for obj, base in assigned:
        layer = new_layers_by_base.get(base)
        if layer is not None and _set_table_layer_if_possible(obj, layer):
            ok += 1
            log(f"FIX21 TABLE BOUND: {layout.name()} -> {base} | frames={_table_frame_count(obj)}")

    return ok, len(assigned)


def _layout_table_reconnect(layout, new_layers_by_base, base_names):
    """Επανασυνδέει μόνο το συγκεκριμένο case layout, όχι όλα τα layouts του project."""
    ok = 0
    checked = 0
    for obj in _iter_layout_table_objects(layout):
        vl = _get_table_layer_if_possible(obj)
        if vl is None:
            continue
        checked += 1
        try:
            base = _base_layer_name_from_project_name(vl.name(), base_names)
        except Exception:
            base = None
        if base and base in new_layers_by_base:
            if _set_table_layer_if_possible(obj, new_layers_by_base[base]):
                ok += 1
                log(f"LAYOUT TABLE RECONNECTED: {layout.name()} | {vl.name()} -> {new_layers_by_base[base].name()}")
    fallback_ok, fallback_checked = _bind_unconnected_ypod2_tables(layout, new_layers_by_base)
    return ok + fallback_ok, checked + fallback_checked


def _format_kaek_list_for_text(kaek_list):
    vals = _unique_keep_order([str(k).strip() for k in kaek_list if str(k).strip()])
    if not vals:
        return "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"
    if len(vals) == 1:
        return vals[0]
    if len(vals) == 2:
        return vals[0] + " και " + vals[1]
    return ", ".join(vals[:-1]) + " και " + vals[-1]


def _prompt_text(title, label, default="", allow_blank=True):
    """Απλό ασφαλές text prompt χωρίς καμία ερώτηση για το 'ΥΠ'."""
    try:
        value, ok = QInputDialog.getText(
            None,
            title,
            label,
            QLineEdit.Normal,
            str(default or "")
        )
        if not ok:
            return str(default or "").strip()
        value = str(value or "").strip()
        if (not allow_blank) and (not value):
            raise Exception(f"❌ Το πεδίο '{title}' δεν μπορεί να είναι κενό.")
        return value
    except Exception as e:
        log(f"⚠️ Δεν εμφανίστηκε διάλογος {title}: {e}")
        return str(default or "").strip()


def _prompt_kahy():
    value = _prompt_text(
        "Κωδικός ΑΗΥ",
        "Πληκτρολόγησε τον Κωδικό Αποδεικτικού Ηλεκτρονικής Υποβολής (ΚΑΗΥ).\n"
        "Αν δεν έχει εκδοθεί ακόμη, άφησέ το κενό:",
        "",
        allow_blank=True,
    )
    if value and not re.match(r"^[A-Za-z0-9/_-]+$", value):
        raise Exception("❌ Ο ΚΑΗΥ περιέχει μη αποδεκτούς χαρακτήρες.")
    return value


def _prompt_layout_case_metadata():
    """
    FIX59: Ζητά μόνο τα πραγματικά στοιχεία υπόθεσης που δεν μπορούν να εξαχθούν
    από ΚΑΕΚ/base_name. ΔΕΝ ρωτά ποτέ για 'ΥΠ'.
    """
    agogi = _prompt_text(
        "Σχετική Αγωγή",
        "Αριθμός/ημερομηνία Αγωγής (π.χ. 71230/23-11-2018 ή 4012/2019):",
        "",
        allow_blank=True,
    )
    nea_agogi = _prompt_text(
        "Νέα Αγωγή",
        "Νέα Αγωγή, αν υπάρχει (αλλιώς άφησέ το κενό):",
        "",
        allow_blank=True,
    )
    default_date = datetime.now().strftime("%d/%m/%Y")
    diagram_date = _prompt_text(
        "Ημερομηνία διαγράμματος",
        "Ημερομηνία διαγράμματος (ΗΗ/ΜΜ/ΕΕΕΕ):",
        default_date,
        allow_blank=False,
    )
    return {
        "agogi": agogi,
        "nea_agogi": nea_agogi,
        "diagram_date": diagram_date,
    }


def _parse_case_date(value):
    s = str(value or "").strip().replace(".", "/").replace("-", "/")
    s = re.sub(r"/+", "/", s)
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt)
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Case date format did not match; trying next format')
    return None


def _format_case_date_numeric(value):
    dt = _parse_case_date(value)
    return dt.strftime("%d/%m/%Y") if dt else str(value or "").strip()


def _format_case_date_a1(value):
    dt = _parse_case_date(value)
    if dt is None:
        return str(value or "").strip()
    months = {
        1: "ΙΑΝΟΥΑΡΙΟΥ", 2: "ΦΕΒΡΟΥΑΡΙΟΥ", 3: "ΜΑΡΤΙΟΥ", 4: "ΑΠΡΙΛΙΟΥ",
        5: "ΜΑΪΟΥ", 6: "ΙΟΥΝΙΟΥ", 7: "ΙΟΥΛΙΟΥ", 8: "ΑΥΓΟΥΣΤΟΥ",
        9: "ΣΕΠΤΕΜΒΡΙΟΥ", 10: "ΟΚΤΩΒΡΙΟΥ", 11: "ΝΟΕΜΒΡΙΟΥ", 12: "ΔΕΚΕΜΒΡΙΟΥ",
    }
    return f"{dt.day:02d}/{months[dt.month]}/{dt.year:04d}"


def _capture_canvas_state():
    """Snapshot έκτασης/layers/rotation πριν προστεθούν τα νέα output layers."""
    global CANVAS_EXTENT_SNAPSHOT, CANVAS_LAYER_IDS_SNAPSHOT, CANVAS_ROTATION_SNAPSHOT
    try:
        canvas = iface.mapCanvas()
        CANVAS_EXTENT_SNAPSHOT = QgsRectangle(canvas.extent())
        CANVAS_LAYER_IDS_SNAPSHOT = [lyr.id() for lyr in list(canvas.layers()) if lyr is not None]
        try:
            CANVAS_ROTATION_SNAPSHOT = float(canvas.rotation())
        except Exception:
            CANVAS_ROTATION_SNAPSHOT = 0.0
        log(
            "FIX59 CANVAS SNAPSHOT: "
            f"layers={len(CANVAS_LAYER_IDS_SNAPSHOT)} "
            f"extent={CANVAS_EXTENT_SNAPSHOT.toString()} "
            f"rotation={CANVAS_ROTATION_SNAPSHOT:.6f}"
        )
        return True
    except Exception as e:
        CANVAS_EXTENT_SNAPSHOT = None
        CANVAS_LAYER_IDS_SNAPSHOT = []
        CANVAS_ROTATION_SNAPSHOT = 0.0
        log("⚠️ FIX59: Δεν λήφθηκε snapshot του Map Canvas: " + str(e))
        return False


def _canvas_snapshot_layers():
    out = []
    seen = set()
    for lid in CANVAS_LAYER_IDS_SNAPSHOT:
        try:
            lyr = PROJECT.mapLayer(lid)
        except Exception:
            lyr = None
        if lyr is not None and lyr.id() not in seen:
            out.append(lyr)
            seen.add(lyr.id())
    return out


def _item_text(item):
    for getter in ("text", "displayText"):
        try:
            if hasattr(item, getter):
                v = getattr(item, getter)()
                if v is not None:
                    return str(v)
        except Exception:
            _RC20_SECURITY_LOG.debug('RC20: Optional item text accessor failed; trying alternate accessor')
    return ""


def _set_item_text(item, text):
    for setter in ("setText", "setLabelText"):
        try:
            if hasattr(item, setter):
                getattr(item, setter)(str(text))
                try:
                    item.refresh()
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Item refresh failed after text change')
                return True
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Optional item refresh failed after text change')
    return False


def _replace_mitilini_date(text, date_text):
    if not date_text:
        return text
    # Αν η ημερομηνία είναι σε ξεχωριστή γραμμή ΜΥΤΙΛΗΝΗ ..., αλλάζουμε μόνο αυτή.
    pat = re.compile(r"(?im)^(\s*ΜΥΤΙΛΗΝΗ\s+).*$")
    return pat.sub(lambda m: m.group(1) + date_text, text)


def _kaek_csv(kaek_list, quoted=False):
    vals = _unique_keep_order([str(k).strip() for k in kaek_list if str(k).strip()])
    if quoted:
        return ",".join([f"'{v}'" for v in vals])
    return ", ".join(vals)


def _a1_title_text(base_name, kaek_list, agogi, nea_agogi):
    txt = (
        f'ΔΙΑΓΡΑΜΜΑ ΔΑΣΙΚΟΥ ΧΑΡΤΗ κωδική ονομασία "{base_name}" '
        f'(ΣΧΕΤΙΖΟΜΕΝΑ ΚΑΕΚ {_kaek_csv(kaek_list)})'
    )
    if agogi:
        txt += f" για Αγωγή {agogi}"
    if nea_agogi:
        txt += f" (νέα αγωγή {nea_agogi})"
    return txt


def _a2_title_text(base_name, kaek_list):
    return (
        "ΔΙΑΓΡΑΜΜΑ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ ΔΑΣΙΚΩΝ ΥΠΗΡΕΣΙΩΝ "
        f'κωδική ονομασία "{base_name}"\n'
        f"ΚΑΕΚ {_kaek_csv(kaek_list, quoted=True)}"
    )


def _update_case_layout_texts(layout, base_name, kaek_list, kahy, case_meta):
    """
    FIX59: Ενημερώνει μόνο κείμενα που αναγνωρίζονται από σαφείς φράσεις.
    Δεν αλλάζει θέσεις/μεγέθη αντικειμένων του QPT.
    """
    lname = str(layout.name()).upper()
    is_a1 = "YPODEIGMA_1_A1" in lname
    is_a2 = "YPODEIGMA_2_A1" in lname
    if not (is_a1 or is_a2):
        return 0

    agogi = str((case_meta or {}).get("agogi", "") or "").strip()
    nea_agogi = str((case_meta or {}).get("nea_agogi", "") or "").strip()
    raw_date = str((case_meta or {}).get("diagram_date", "") or "").strip()
    date_a1 = _format_case_date_a1(raw_date)
    date_num = _format_case_date_numeric(raw_date)
    kahy_text = str(kahy or "").strip() or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"

    changed = 0
    for item in list(layout.items()):
        old = _item_text(item)
        if not old:
            continue
        new = old

        if is_a1:
            upper_old = old.upper()

            # RC15: Το επάνω υπηρεσιακό πλαίσιο Α1 μπορεί να περιέχει στο ίδιο label
            # τις σταθερές γραμμές της Υπηρεσίας και τις δυναμικές ΚΑΕΚ / Σχετ.Αγωγή / ΚΑΗΥ.
            # Ενημερώνουμε ΜΟΝΟ αυτές τις δυναμικές γραμμές, αφήνοντας το υπόλοιπο label ανέπαφο.
            is_service_block = any(k in upper_old for k in (
                "ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ",
                "ΕΠΙΘΕΩΡΗΣΗ ΔΑΣΙΚΗΣ ΠΟΛΙΤΙΚΗΣ",
                "ΔΙΕΥΘΥΝΣΗ ΔΑΣΩΝ",
                "ΤΜΗΜΑ ΔΑΣΙΚΩΝ ΧΑΡΤΟΓΡΑΦΗΣΕΩΝ",
            ))
            if is_service_block and (
                re.search(r"(?mi)^\s*ΚΑΕΚ\b.*$", old)
                or re.search(r"Σχετ\.?\s*Αγωγή", old, flags=re.IGNORECASE)
                or re.search(r"(?mi)^\s*ΚΑΗΥ\b.*$", old)
            ):
                new = old
                if re.search(r"(?mi)^\s*ΚΑΕΚ\b.*$", new):
                    new = re.sub(
                        r"(?mi)^\s*ΚΑΕΚ\b.*$",
                        "ΚΑΕΚ: " + _kaek_csv(kaek_list),
                        new,
                        count=1,
                    )
                if re.search(r"Σχετ\.?\s*Αγωγή", new, flags=re.IGNORECASE):
                    line = "Σχετ.Αγωγή:"
                    if agogi:
                        line += " " + agogi
                    if nea_agogi:
                        line += " και νέα " + nea_agogi
                    new = re.sub(
                        r"(?mi)^.*Σχετ\.?\s*Αγωγή.*$",
                        line,
                        new,
                        count=1,
                    )
                if re.search(r"(?mi)^\s*ΚΑΗΥ\b.*$", new):
                    new = re.sub(
                        r"(?mi)^\s*ΚΑΗΥ\b.*$",
                        "ΚΑΗΥ: " + kahy_text,
                        new,
                        count=1,
                    )

            # Fallback όταν η Σχετ.Αγωγή βρίσκεται σε ξεχωριστό label.
            elif re.search(r"Σχετ\.?\s*Αγωγή", old, flags=re.IGNORECASE):
                line = "Σχετ.Αγωγή:"
                if agogi:
                    line += " " + agogi
                if nea_agogi:
                    line += " και νέα " + nea_agogi
                new = re.sub(
                    r"(?mi)^.*Σχετ\.?\s*Αγωγή.*$",
                    line,
                    old,
                    count=1,
                )

            # Κεντρικός τίτλος Α1.
            elif "ΔΙΑΓΡΑΜΜΑ ΔΑΣΙΚΟΥ ΧΑΡΤΗ" in upper_old and "ΚΩΔΙΚ" in upper_old:
                new = _a1_title_text(base_name, kaek_list, agogi, nea_agogi)

            # Ημερομηνία στο υπηρεσιακό πλαίσιο.
            elif "ΜΥΤΙΛΗΝΗ" in upper_old:
                new = _replace_mitilini_date(old, date_a1)

        if is_a2:
            upper_old = old.upper()
            stripped_upper = upper_old.strip()

            # RC14: Το επάνω πλαίσιο Α2 μπορεί να περιέχει ΚΑΙ τα σταθερά στοιχεία
            # της Υπηρεσίας. Ενημερώνουμε μόνο τις τρεις δυναμικές γραμμές και
            # διατηρούμε ανέπαφα όλα τα υπόλοιπα κείμενα του label.
            if ("ΑΓΩΓΗ" in upper_old and "ΚΩΔΙΚ" in upper_old) or ("ΚΑΗΥ" in upper_old and "ΚΩΔΙΚ" in upper_old):
                new = old
                if re.search(r"(?mi)^\s*ΑΓΩΓΗ\b.*$", new):
                    new = re.sub(
                        r"(?mi)^\s*ΑΓΩΓΗ\b.*$",
                        "ΑΓΩΓΗ " + (agogi or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"),
                        new,
                        count=1,
                    )
                if re.search(r"(?mi)^\s*ΚΩΔΙΚΗ\s+ΟΝΟΜΑΣΙΑ\b.*$", new):
                    new = re.sub(
                        r"(?mi)^\s*ΚΩΔΙΚΗ\s+ΟΝΟΜΑΣΙΑ\b.*$",
                        f'ΚΩΔΙΚΗ ΟΝΟΜΑΣΙΑ "{base_name}"',
                        new,
                        count=1,
                    )
                if re.search(r"(?mi)^\s*ΚΑΗΥ\b.*$", new):
                    new = re.sub(
                        r"(?mi)^\s*ΚΑΗΥ\b.*$",
                        "ΚΑΗΥ " + kahy_text,
                        new,
                        count=1,
                    )
            elif stripped_upper.startswith("ΑΓΩΓΗ") and "ΑΓΩΓΗΣ" not in stripped_upper:
                new = "ΑΓΩΓΗ " + (agogi or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]")
            elif "ΚΩΔΙΚΗ ΟΝΟΜΑΣΙΑ" in upper_old:
                # Αν είναι ξεχωριστό label, αλλάζουμε μόνο αυτό το label.
                new = f'ΚΩΔΙΚΗ ΟΝΟΜΑΣΙΑ "{base_name}"'
            elif stripped_upper.startswith("ΚΑΗΥ"):
                new = "ΚΑΗΥ " + kahy_text

            # Κεντρικός τίτλος Α2.
            elif "ΔΙΑΓΡΑΜΜΑ ΓΕΩΜΕΤΡΙΚΩΝ ΜΕΤΑΒΟΛΩΝ" in upper_old:
                new = _a2_title_text(base_name, kaek_list)
            elif stripped_upper.startswith("ΚΑΕΚ") and len(old) < 500:
                # Αν τα ΚΑΕΚ είναι σε ξεχωριστό label από τον τίτλο.
                new = "ΚΑΕΚ " + _kaek_csv(kaek_list, quoted=True)

            # Κάτω υπηρεσιακό κείμενο: ίδια Αγωγή παντού + ημερομηνία.
            else:
                if agogi and re.search(r"Αγωγ[ήης].{0,20}αριθ", old, flags=re.IGNORECASE | re.DOTALL):
                    new = re.sub(
                        r"(Αγωγ[ήης][^\n]{0,40}?αριθ\.?\s*)[^\n,;]+",
                        lambda m: m.group(1) + agogi,
                        new,
                        flags=re.IGNORECASE,
                    )
                if "ΜΥΤΙΛΗΝΗ" in new.upper():
                    new = _replace_mitilini_date(new, date_num)

        if new != old and _set_item_text(item, new):
            changed += 1
            log(f"FIX59 LAYOUT TEXT UPDATED: {layout.name()} | item={getattr(item, 'id', lambda: '')()}")

    return changed


def _engineer_declaration_text(kaek_list, kahy, diagram_date=""):
    kaeks = _format_kaek_list_for_text(kaek_list)
    kahy_text = str(kahy or "").strip() or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"
    date_text = _format_case_date_numeric(diagram_date) or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"
    if len(_unique_keep_order(kaek_list)) == 1:
        parcel_phrase = "επί του γεωτεμαχίου με ΚΑΕΚ " + kaeks
    else:
        parcel_phrase = "επί των γεωτεμαχίων με ΚΑΕΚ " + kaeks
    return (
        "ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ / ΕΞΟΥΣΙΟΔΟΤΗΜΕΝΟΥ ΧΡΗΣΤΗ ΔΑΣΙΚΗΣ ΥΠΗΡΕΣΙΑΣ\n\n"
        "Δηλώνεται ότι το παρόν Διάγραμμα Γεωμετρικών Μεταβολών Δασικών Υπηρεσιών (ΔΓΜΔΥ) "
        "συντάχθηκε σύμφωνα με την υπ’ αριθ. ΥΠΕΝ/ΔΔΕΥ/113980/3763/06-11-2023 κοινή υπουργική "
        "απόφαση, ΦΕΚ Β΄ 6493/15-11-2023, καθώς και τις ισχύουσες τεχνικές προδιαγραφές και "
        "οδηγίες ηλεκτρονικής υποβολής ΔΓΜΔΥ του Φορέα «Ελληνικό Κτηματολόγιο».\n\n"
        "Το παρόν ΔΓΜΔΥ αφορά την αποτύπωση της αιτούμενης γεωμετρικής μεταβολής " + parcel_phrase +
        " και έχει συνταχθεί στο Ελληνικό Γεωδαιτικό Σύστημα Αναφοράς ΕΓΣΑ ’87. Οι συντεταγμένες "
        "των κορυφών των ορίων και των επιμέρους γεωμετρικών στοιχείων του διαγράμματος είναι "
        "εξαρτημένες από το ανωτέρω κρατικό σύστημα συντεταγμένων.\n\n"
        "Το υποβαλλόμενο διανυσματικό αρχείο DXF και το ψηφιακά υπογεγραμμένο αρχείο PDF-εικόνα "
        "είναι ταυτόσημα ως προς το περιεχόμενο του διαγράμματος.\n\n"
        "Το ΔΓΜΔΥ υποβλήθηκε ηλεκτρονικά στη βάση δεδομένων του Φορέα «Ελληνικό Κτηματολόγιο» "
        "και έλαβε Κωδικό Αποδεικτικού Ηλεκτρονικής Υποβολής (ΚΑΗΥ): " + kahy_text +
        ", σύμφωνα με το εκδοθέν Αποδεικτικό Ηλεκτρονικής Υποβολής (ΑΗΥ).\n\n"
        "Η γεωμετρική μεταβολή που απεικονίζεται στο παρόν ΔΓΜΔΥ ελέγχθηκε μέσω της διαδικασίας "
        "ηλεκτρονικής υποβολής, του ελέγχου του διανυσματικού αρχείου και της αντίστοιχης Αναφοράς "
        "Εφαρμογής του συστήματος ηλεκτρονικών ελέγχων του Φορέα «Ελληνικό Κτηματολόγιο» και "
        "είναι τεχνικά εφαρμόσιμη και δεκτική εισαγωγής στην τηρούμενη κτηματολογική βάση.\n\n"
        "Η παρούσα δήλωση αφορά την τεχνική και γεωμετρική δυνατότητα εφαρμογής της απεικονιζόμενης "
        "μεταβολής στη χωρική κτηματολογική βάση και δεν υποκαθιστά τον έλεγχο ή την κρίση ως προς "
        "την κυριότητα, τη βασιμότητα του επικαλούμενου δικαιώματος ή λοιπά ζητήματα ουσιαστικού δικαίου.\n\n"
        "Ο/Η Συντάκτης / Εξουσιοδοτημένος Χρήστης\n"
        "Ονοματεπώνυμο: ……………\n"
        "Ιδιότητα: ……………\n"
        "Υπηρεσία: ΔΙΕΥΘΥΝΣΗ ΔΑΣΩΝ ……………\n"
        "Ημερομηνία: " + date_text + "\n"
        "Ψηφιακή υπογραφή"
    )


def _update_engineer_declaration(layout, kaek_list, kahy, diagram_date=""):
    """
    RC15: Η Υπεύθυνη Δήλωση στο Α2 είναι προστατευμένο στοιχείο.
    Δεν δημιουργείται/διαγράφεται από το script· όταν υπάρχει στο template,
    ενημερώνεται μόνο το κείμενό της με ΚΑΕΚ, ΚΑΗΥ και ημερομηνία.
    """
    if "YPODEIGMA_2_A1" not in str(layout.name()).upper():
        return False
    new_text = _engineer_declaration_text(kaek_list, kahy, diagram_date)
    for item in layout.items():
        old = _item_text(item)
        upper_old = old.upper() if old else ""
        if "ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ" in upper_old or "ΔΗΛΩΣΗ ΜΗΧΑΝΙΚΟΥ" in upper_old:
            if _set_item_text(item, new_text):
                log("FIX63 DECLARATION PRESERVED/UPDATED: " + layout.name())
                return True
    log("⚠️ FIX63: Δεν βρέθηκε η Υπεύθυνη Δήλωση στο template Α2. Το script δεν αφαιρεί ούτε δημιουργεί το πλαίσιο αυτόματα.")
    return False


def _remove_template_annotations(layout):
    """
    Ασφαλής καθαρισμός: δεν σβήνει γενικά shapes/pictures.
    Σβήνει μόνο σαφώς αναγνωρίσιμα παλιά annotations και ellipse/circle shapes.
    """
    removed = 0
    explicit_ids = {str(x).strip() for x in LAYOUT_REMOVE_ITEM_IDS if str(x).strip()}
    keywords = ("delete", "remove", "old_", "old-", "arrow", "circle", "βελος", "βέλος", "κυκλ", "κύκλ")

    for item in list(layout.items()):
        # RC15: ρητή προστασία κρίσιμων υπηρεσιακών labels. Ακόμη και αν κάποιο
        # item αποκτήσει κατά λάθος id/name που μοιάζει με OLD/ARROW/CIRCLE,
        # η Υπεύθυνη Δήλωση και τα υπηρεσιακά κείμενα δεν διαγράφονται ποτέ.
        protected_text = _item_text(item)
        protected_upper = protected_text.upper() if protected_text else ""
        if any(k in protected_upper for k in (
            "ΔΗΛΩΣΗ ΣΥΝΤΑΚΤΗ",
            "ΔΗΛΩΣΗ ΜΗΧΑΝΙΚΟΥ",
            "ΥΠΟΥΡΓΕΙΟ ΠΕΡΙΒΑΛΛΟΝΤΟΣ",
            "ΕΠΙΘΕΩΡΗΣΗ ΔΑΣΙΚΗΣ ΠΟΛΙΤΙΚΗΣ",
            "ΔΙΕΥΘΥΝΣΗ ΔΑΣΩΝ",
            "ΤΜΗΜΑ ΔΑΣΙΚΩΝ ΧΑΡΤΟΓΡΑΦΗΣΕΩΝ",
            "ΠΡΟΣΑΡΤΑΤΑΙ ΣΤΟ",
        )):
            continue

        try:
            item_id = str(item.id() or "") if hasattr(item, "id") else ""
        except Exception:
            item_id = ""
        try:
            disp = str(item.displayName() or "") if hasattr(item, "displayName") else ""
        except Exception:
            disp = ""
        cls_name = type(item).__name__
        probe = (item_id + " " + disp).lower()
        should_remove = item_id in explicit_ids

        if LAYOUT_REMOVE_TEMPLATE_NAMED_ANNOTATIONS and any(k in probe for k in keywords):
            # Ποτέ δεν αφαιρούμε map/legend/label/table/picture μόνο από keyword.
            if cls_name not in ("QgsLayoutItemMap", "QgsLayoutItemLegend", "QgsLayoutItemLabel", "QgsLayoutItemPicture", "QgsLayoutFrame"):
                should_remove = True

        if LAYOUT_REMOVE_TEMPLATE_ELLIPSES and cls_name == "QgsLayoutItemShape":
            try:
                st = item.shapeType()
                ellipse_enum = getattr(type(item), "Ellipse", None)
                if ellipse_enum is not None and st == ellipse_enum:
                    should_remove = True
                elif "ellipse" in str(st).lower():
                    should_remove = True
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Shape classification failed; uncertain annotation not removed by this probe')

        # QGIS 3.x: τα βέλη του Layout είναι συνήθως QgsLayoutItemPolyline
        # με Arrow symbol layer. Αφαιρούμε ΜΟΝΟ αν το symbol layer δηλώνει Arrow.
        if cls_name == "QgsLayoutItemPolyline":
            try:
                sym = item.symbol() if hasattr(item, "symbol") else None
                if sym is not None:
                    for si in range(int(sym.symbolLayerCount())):
                        sl = sym.symbolLayer(si)
                        layer_type = str(sl.layerType() or "") if sl is not None and hasattr(sl, "layerType") else ""
                        if "arrow" in layer_type.lower():
                            should_remove = True
                            break
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Arrow classification failed; uncertain annotation not removed by this probe')

        if should_remove:
            try:
                layout.removeLayoutItem(item)
                removed += 1
                log(f"FIX59 TEMPLATE ANNOTATION REMOVED: {layout.name()} | class={cls_name} | id={item_id} | name={disp}")
            except Exception as e:
                log(f"⚠️ FIX59 δεν αφαιρέθηκε annotation {item_id or disp}: {e}")

    # Καταγράφουμε τυχόν polyline/arrow candidates που δεν διαγράφηκαν αυτόματα,
    # ώστε να μπορούν αργότερα να δοθούν explicit IDs χωρίς ρίσκο.
    try:
        for item in layout.items():
            cls_name = type(item).__name__
            if "Polyline" in cls_name or "Arrow" in cls_name:
                iid = str(item.id() or "") if hasattr(item, "id") else ""
                dnm = str(item.displayName() or "") if hasattr(item, "displayName") else ""
                log(f"FIX59 GRAPHIC CANDIDATE KEPT: {layout.name()} | class={cls_name} | id={iid} | name={dnm}")
    except Exception:
        _RC20_SECURITY_LOG.debug('RC20: Optional annotation identification diagnostic unavailable')

    return removed


def _layout_map_lock_layers(layout, new_layers_by_base, base_names):
    """
    FIX59: Το map item ξεκινά από το τρέχον Map Canvas, όχι από το κλειδωμένο
    layer set/extent του template. Στο τέλος ξανακλειδώνει στη σωστή υπόθεση.
    """
    if not LOCK_CASE_LAYOUT_MAP_LAYERS:
        return 0

    locked = 0

    # Μόνο γεωμετρικά case layers.
    case_layers = []
    for base, lyr in new_layers_by_base.items():
        if lyr is None:
            continue
        try:
            if QgsWkbTypes.geometryType(lyr.wkbType()) == QgsWkbTypes.NullGeometry:
                continue
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Layer geometry classification unavailable during layout setup')
        case_layers.append((base, lyr))

    # Βάση: τα layers που ήταν πραγματικά ορατά στο canvas πριν ξεκινήσει η παραγωγή.
    canvas_layers = _canvas_snapshot_layers() if LAYOUT_USE_CURRENT_CANVAS_LAYERS else []

    for m in _iter_layout_map_items(layout):
        # Πρώτα καταργούμε το παλιό κλείδωμα/styles του template.
        for meth, arg in [
            ("setFollowVisibilityPreset", False),
            ("setKeepLayerSet", False),
            ("setKeepLayerStyles", False),
        ]:
            try:
                if hasattr(m, meth):
                    getattr(m, meth)(arg)
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Map property update failed')
        try:
            if hasattr(m, "setLayerStyleOverrides"):
                m.setLayerStyleOverrides({})
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Map style override reset failed')

        old_layers = []
        try:
            old_layers = list(m.layers()) if hasattr(m, "layers") else []
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Previous map layer listing failed')

        source_layers = list(canvas_layers) if canvas_layers else old_layers
        new_layers = []
        seen_ids = set()

        # Ό,τι ήταν ορατό στο canvas διατηρείται. Αν ήταν output παλιάς υπόθεσης,
        # αντικαθίσταται με το αντίστοιχο νέο case layer.
        for lyr in source_layers:
            try:
                base = _base_layer_name_from_project_name(lyr.name(), base_names)
                if base and base in new_layers_by_base:
                    lyr = new_layers_by_base[base]
                if lyr is not None and lyr.id() not in seen_ids:
                    new_layers.append(lyr)
                    seen_ids.add(lyr.id())
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Template map layer lookup failed')

        # Προσθέτουμε τα παραγόμενα γεωμετρικά layers της νέας υπόθεσης.
        if LAYOUT_ADD_CASE_GEOMETRY_LAYERS:
            for _base, lyr in case_layers:
                try:
                    if lyr.id() not in seen_ids:
                        new_layers.append(lyr)
                        seen_ids.add(lyr.id())
                except Exception:
                    _RC20_SECURITY_LOG.warning('RC20: Case layer lookup failed')

        if not new_layers:
            continue

        try:
            m.setLayers(new_layers)
        except Exception as e:
            log(f"⚠️ FIX59 setLayers failed {layout.name()}: {e}")
            continue

        # Η έκταση και η περιστροφή αντιγράφονται από τον χάρτη που δουλεύει ο χρήστης.
        if LAYOUT_USE_CURRENT_CANVAS_EXTENT and CANVAS_EXTENT_SNAPSHOT is not None:
            try:
                if hasattr(m, "zoomToExtent"):
                    m.zoomToExtent(QgsRectangle(CANVAS_EXTENT_SNAPSHOT))
                elif hasattr(m, "setExtent"):
                    m.setExtent(QgsRectangle(CANVAS_EXTENT_SNAPSHOT))
            except Exception as e:
                log(f"⚠️ FIX59 extent copy failed {layout.name()}: {e}")

        if LAYOUT_COPY_CANVAS_ROTATION:
            try:
                if hasattr(m, "setMapRotation"):
                    m.setMapRotation(float(CANVAS_ROTATION_SNAPSHOT))
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Map rotation restoration failed')

        # Μετά τη σωστή ενημέρωση, κλειδώνουμε το layout στην υπόθεση.
        try:
            if hasattr(m, "setKeepLayerSet"):
                m.setKeepLayerSet(True)
            if hasattr(m, "storeCurrentLayerSet"):
                m.storeCurrentLayerSet()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Map layer-set lock failed')
        try:
            if hasattr(m, "setKeepLayerStyles"):
                m.setKeepLayerStyles(True)
            if hasattr(m, "storeCurrentLayerStyles"):
                m.storeCurrentLayerStyles()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Map style lock failed')
        try:
            m.refresh()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Map refresh failed')

        locked += 1
        log(
            f"FIX59 LAYOUT MAP FROM CANVAS: {layout.name()} | "
            f"layers={len(new_layers)} | extent_from_canvas={CANVAS_EXTENT_SNAPSHOT is not None}"
        )

    return locked


def create_or_update_case_layouts(base_name: str, new_layers_by_base, base_names,
                                  kaek_list=None, kahy="", case_meta=None):
    """
    Δημιουργεί/ενημερώνει μοναδικά layouts για την τρέχουσα υπόθεση.
    Τα template layouts δεν πειράζονται.
    FIX59: map από canvas + δυναμικά κείμενα + ασφαλής καθαρισμός annotations.
    """
    if not CREATE_CASE_LAYOUTS:
        return []

    _ensure_template_layouts_loaded()

    created_or_updated = []
    # FIX61: το Α1 έχει προτεραιότητα στα project styles. Το Α2 συμπληρώνει
    # μόνο όσα base layers δεν υπήρχαν/δεν ήταν δεμένα στο Α1.
    project_styled_bases = set()
    for candidates in LAYOUT_TEMPLATE_CANDIDATE_GROUPS:
        template_name = _first_existing_layout_name(candidates)
        if not template_name:
            log("⚠️ Δεν βρέθηκε πρότυπο layout από υποψηφιότητες: " + ", ".join(candidates))
            continue

        template_layout = _layout_by_name(template_name)
        if template_layout is None:
            continue

        # FIX61: πριν δημιουργηθεί το case layout, περνάμε στο ίδιο το QGIS
        # τα styles που είναι αποθηκευμένα στο πρότυπο. Δεν πειράζουμε το template.
        project_styles_applied = _apply_template_map_styles_to_case_layers(
            template_layout, new_layers_by_base, base_names, project_styled_bases
        )
        # RC19: η εγκεκριμένη συμβολογία αναφοράς υπερισχύει ΜΟΝΟ στα οπτικά
        # output layers. Το DASIKOS_XARTIS_2026 και όλα τα υπόλοιπα μένουν ανέπαφα.
        reference_styles_applied = _apply_rc20_reference_symbology(new_layers_by_base)
        # Οι δύο συγκεκριμένες κατηγορίες δεν πρέπει να εμφανίζουν A1..An /
        # ΝΕΟ ΚΑΕΚ / callouts ούτε στο project ούτε στα layouts.
        _disable_unwanted_case_map_labels(new_layers_by_base)

        clean_base = _clean_template_base_name(template_name)
        case_layout_name = f"{clean_base}_{base_name}"
        case_layout = _duplicate_layout_safe(template_layout, case_layout_name)
        if case_layout is None:
            continue

        removed_annotations = _remove_template_annotations(case_layout)
        table_ok, table_checked = _layout_table_reconnect(case_layout, new_layers_by_base, base_names)
        a2_coord_tables = _configure_a2_coordinate_tables(case_layout, new_layers_by_base, base_names)
        labels_disabled = _disable_unwanted_case_map_labels(new_layers_by_base)
        maps_locked = _layout_map_lock_layers(case_layout, new_layers_by_base, base_names)
        legends_locked = _freeze_case_layout_legends_rc20(case_layout)
        text_updates = _update_case_layout_texts(
            case_layout, base_name, kaek_list or [], kahy, case_meta or {}
        )
        declaration_ok = _update_engineer_declaration(
            case_layout,
            kaek_list or [],
            kahy,
            (case_meta or {}).get("diagram_date", ""),
        )
        try:
            case_layout.refresh()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Case layout refresh failed')
        log(
            f"LAYOUT CASE READY: {case_layout.name()} | tables {table_ok}/{table_checked} | "
            f"a2_coord_tables={a2_coord_tables} | labels_disabled={labels_disabled} | "
            f"project_styles_applied={project_styles_applied} | reference_styles_applied={reference_styles_applied} | "
            f"maps_locked={maps_locked} | legends_locked={legends_locked} | text_updates={text_updates} | "
            f"annotations_removed={removed_annotations} | declaration={declaration_ok}"
        )
        created_or_updated.append(case_layout)

    return created_or_updated


# ============================================================
# 5. FILE EXPORT HELPERS
# ============================================================

def write_layer_to_gpkg(layer, gpkg_path: Path, layer_name: str, overwrite_file=False):
    if overwrite_file and gpkg_path.exists():
        _unload_layers_pointing_to_path(gpkg_path)
        try:
            gpkg_path.unlink()
        except Exception as e:
            raise Exception(f"❌ Δεν μπορώ να αντικαταστήσω το GPKG {gpkg_path}: {e}")

    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = layer_name
    opts.fileEncoding = "UTF-8"

    if gpkg_path.exists():
        opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    else:
        opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile

    ret = QgsVectorFileWriter.writeAsVectorFormatV2(
        layer,
        str(gpkg_path),
        QgsCoordinateTransformContext(),
        opts
    )

    err = ret[0] if isinstance(ret, tuple) else ret
    msg = ret[1] if isinstance(ret, tuple) and len(ret) > 1 else ""

    if err != QgsVectorFileWriter.NoError:
        raise Exception(f"❌ Αποτυχία GPKG layer '{layer_name}': {msg}")

    return gpkg_path


def write_layer_to_kml(layer, kml_path: Path):
    if kml_path.exists():
        try:
            kml_path.unlink()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Existing KML removal failed; writer must still validate its result')

    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "KML"
    opts.fileEncoding = "UTF-8"
    opts.layerName = kml_path.stem
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile

    # Δεν κάνουμε reprojection εδώ για να αποφύγουμε processing.
    # Αν χρειαστεί KML σε EPSG:4326, θα το κάνουμε μετά με ξεχωριστό ασφαλές βήμα.
    ret = QgsVectorFileWriter.writeAsVectorFormatV2(
        layer,
        str(kml_path),
        QgsCoordinateTransformContext(),
        opts
    )

    err = ret[0] if isinstance(ret, tuple) else ret
    msg = ret[1] if isinstance(ret, tuple) and len(ret) > 1 else ""

    if err != QgsVectorFileWriter.NoError:
        raise Exception(f"❌ Αποτυχία KML: {msg}")

    return kml_path



def write_vertices_csv(vertices_layer, csv_path: Path, close_ring=False):
    fields = _field_names(vertices_layer)

    preferred = []
    for name in ["PART_ID", "TMHMA", "MORFH", "TXT", "VNO", "X", "Y", "EMVADON_TM", "ORD", "SRC_TXT", "REG_ID"]:
        if name in fields:
            preferred.append(name)

    rows = []
    for f in vertices_layer.getFeatures():
        rows.append([f[name] if f[name] is not None else "" for name in preferred])

    with csv_path.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, delimiter=";")
        w.writerow(preferred)

        for r in rows:
            w.writerow(r)

        if close_ring and rows:
            first = rows[0]
            w.writerow(first)


def write_parts_csv(parts_table, csv_path: Path):
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp, delimiter=";")
        w.writerow(["TMHMA", "MORFH", "PERIGRAFH", "EMVADON_TM", "APO_KAEK", "DKA_DKAMK", "SE_KAEK_DKAMK"])
        for f in parts_table.getFeatures():
            w.writerow([
                f["TMHMA"] or "",
                f["MORFH"] or "",
                f["PERIGRAFH"] or "",
                f["EMVADON_TM"] if f["EMVADON_TM"] is not None else "",
                f["APO_KAEK"] or "",
                f["DKA_DKAMK"] or "",
                f["SE_KAEK_DKAMK"] or "",
            ])



def _safe_file_stem(name):
    s = str(name or "layer")
    s = s.replace(" ", "_")
    s = re.sub(r"[^A-Za-z0-9_]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:60] or "layer"


def _remove_shapefile_sidecars(shp_path: Path):
    for ext in [".shp", ".shx", ".dbf", ".prj", ".cpg", ".qix", ".qpj"]:
        p = shp_path.with_suffix(ext)
        try:
            if p.exists():
                p.unlink()
        except Exception:
            _RC20_SECURITY_LOG.warning('RC20: Shapefile sidecar removal failed; writer must still validate its result')


def write_layer_to_shp(layer, shp_dir: Path, layer_name: str):
    """
    Γράφει βοηθητικό SHP μόνο για γεωμετρικά layers.
    Τα no-geometry tables μένουν σε GPKG/CSV.
    """
    try:
        if QgsWkbTypes.geometryType(layer.wkbType()) == QgsWkbTypes.NullGeometry:
            log(f"SHP SKIP no geometry: {layer_name}")
            return None
    except Exception:
        _RC20_SECURITY_LOG.warning('RC20: Auxiliary shapefile geometry type probe failed')

    shp_dir.mkdir(parents=True, exist_ok=True)
    shp_path = shp_dir / f"{_safe_file_stem(layer_name)}.shp"
    _remove_shapefile_sidecars(shp_path)

    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "ESRI Shapefile"
    opts.fileEncoding = "UTF-8"
    opts.layerName = _safe_file_stem(layer_name)
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile

    ret = QgsVectorFileWriter.writeAsVectorFormatV2(
        layer,
        str(shp_path),
        QgsCoordinateTransformContext(),
        opts
    )

    err = ret[0] if isinstance(ret, tuple) else ret
    msg = ret[1] if isinstance(ret, tuple) and len(ret) > 1 else ""

    if err != QgsVectorFileWriter.NoError:
        log(f"⚠️ SHP failed για {layer_name}: {msg}")
        return None

    log("SHP OK: " + str(shp_path))
    return shp_path


def clean_shp_dir(shp_dir: Path):
    if not shp_dir.exists():
        return
    for p in shp_dir.glob("*"):
        if p.is_file():
            try:
                p.unlink()
            except Exception:
                _RC20_SECURITY_LOG.warning('RC20: Old auxiliary shapefile removal failed')


# ============================================================
# 6. MANUAL DXF
# ============================================================


_DXF_HANDLE_COUNTER = 0x20
_DXF_MODEL_SPACE_RECORD_HANDLE = "1F"
_DXF_PAPER_SPACE_RECORD_HANDLE = "1E"


def _dxf_reset_handles():
    global _DXF_HANDLE_COUNTER
    _DXF_HANDLE_COUNTER = 0x30


def _dxf_handle():
    global _DXF_HANDLE_COUNTER
    h = format(_DXF_HANDLE_COUNTER, "X")
    _DXF_HANDLE_COUNTER += 1
    return h


def _dxf_num(v):
    try:
        return ("%.6f" % float(v)).rstrip("0").rstrip(".")
    except Exception:
        return "0"


def _dxf_num_dgm(v):
    """FIX46: πρόσθετη ακρίβεια αποκλειστικά για DGM_PROP_FINAL."""
    try:
        return ("%.12f" % float(v)).rstrip("0").rstrip(".")
    except Exception:
        return "0"


def _dxf_clean_text(v):
    s = "" if v is None else str(v)
    s = s.replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _dxf_w(fp, *items):
    for it in items:
        fp.write(str(it))
        fp.write("\n")


def _dxf_table_begin(fp, table_name, count):
    th = _dxf_handle()
    _dxf_w(
        fp,
        "0", "TABLE",
        "2", table_name,
        "5", th,
        "330", "0",
        "100", "AcDbSymbolTable",
        "70", str(count)
    )
    return th


def _dxf_empty_table(fp, table_name):
    """
    Γράφει άδειο SymbolTable. Το AutoCAD Map 2018 ζητά ρητά
    ορισμένους πίνακες ακόμη και όταν δεν έχουν εγγραφές.
    """
    _dxf_table_begin(fp, table_name, 0)
    _dxf_w(fp, "0", "ENDTAB")


def _dxf_dimstyle_table(fp):
    """
    Ειδικός άδειος DIMSTYLE table για AutoCAD R2000.
    Το DIMSTYLE δεν αρκείται στο γενικό AcDbSymbolTable· θέλει και
    subclass marker AcDbDimStyleTable.
    """
    th = _dxf_handle()
    _dxf_w(
        fp,
        "0", "TABLE",
        "2", "DIMSTYLE",
        "5", th,
        "330", "0",
        "100", "AcDbSymbolTable",
        "70", "0",
        "100", "AcDbDimStyleTable",
        "71", "0"
    )
    _dxf_w(fp, "0", "ENDTAB")


def _dxf_write_layer_table(fp, layer_names):
    """
    Πιο πλήρες TABLES section τύπου AutoCAD R2000/AC1015.
    Περιλαμβάνει VPORT, LTYPE, LAYER, STYLE, APPID και BLOCK_RECORD,
    με handles και subclass markers, ώστε να το διαβάζει αυστηρά το AutoCAD Map.
    """
    _dxf_w(fp, "0", "SECTION", "2", "TABLES")

    # VPORT
    th = _dxf_table_begin(fp, "VPORT", 1)
    _dxf_w(
        fp,
        "0", "VPORT",
        "5", _dxf_handle(),
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbViewportTableRecord",
        "2", "*ACTIVE",
        "70", "0",
        "10", "0.0", "20", "0.0",
        "11", "1.0", "21", "1.0",
        "12", "0.0", "22", "0.0",
        "13", "0.0", "23", "0.0",
        "14", "10.0", "24", "10.0",
        "15", "10.0", "25", "10.0",
        "16", "0.0", "26", "0.0", "36", "1.0",
        "17", "0.0", "27", "0.0", "37", "0.0",
        "40", "1000.0",
        "41", "1.0",
        "42", "50.0",
        "43", "0.0",
        "44", "0.0",
        "50", "0.0",
        "51", "0.0",
        "71", "0",
        "72", "100",
        "73", "1",
        "74", "3",
        "75", "0",
        "76", "1",
        "77", "0",
        "78", "0"
    )
    _dxf_w(fp, "0", "ENDTAB")

    # VIEW: απαιτείται από AutoCAD Map 2018. Ακόμη και άδειος.
    _dxf_empty_table(fp, "VIEW")

    # UCS: κενός πίνακας για πληρότητα DXF R2000.
    _dxf_empty_table(fp, "UCS")

    # LTYPE
    # Το AutoCAD Map απαιτεί τις default εγγραφές ByLayer και ByBlock.
    th = _dxf_table_begin(fp, "LTYPE", 3)

    for lname, desc in [
        ("ByLayer", ""),
        ("ByBlock", ""),
        ("CONTINUOUS", "Solid line"),
    ]:
        _dxf_w(
            fp,
            "0", "LTYPE",
            "5", _dxf_handle(),
            "330", th,
            "100", "AcDbSymbolTableRecord",
            "100", "AcDbLinetypeTableRecord",
            "2", lname,
            "70", "0",
            "3", desc,
            "72", "65",
            "73", "0",
            "40", "0.0"
        )

    _dxf_w(fp, "0", "ENDTAB")

    # LAYER
    # Το AutoCAD Map απαιτεί πάντα default layer "0".
    all_layer_names = ["0"] + [ln for ln in layer_names if ln != "0"]
    th = _dxf_table_begin(fp, "LAYER", len(all_layer_names))
    color_by_layer = {
        "0": 7,
        "DBOUND_FOR": 1,
        "BOUND_UNIMPL": 2,
        "PST_KAEK": 3,
        "FOREST_FINAL": 4,
        "TOPO_PROP": 5,
        "AREA_A": 6,
        "AREA_D": 6,
        "DGM_PROP_FINAL": 7,
        "KORYFES": 1,
    }

    for lname in all_layer_names:
        color = color_by_layer.get(lname, 7)
        _dxf_w(
            fp,
            "0", "LAYER",
            "5", _dxf_handle(),
            "330", th,
            "100", "AcDbSymbolTableRecord",
            "100", "AcDbLayerTableRecord",
            "2", lname,
            "70", "0",
            "62", str(color),
            "6", "CONTINUOUS",
            "370", "-3",
            "390", "F"
        )
    _dxf_w(fp, "0", "ENDTAB")

    # STYLE
    # STANDARD παραμένει για συμβατότητα.
    # GREEK_TTF χρησιμοποιεί TrueType Arial ώστε να φαίνονται σωστά τα ελληνικά.
    th = _dxf_table_begin(fp, "STYLE", 2)

    _dxf_w(
        fp,
        "0", "STYLE",
        "5", _dxf_handle(),
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbTextStyleTableRecord",
        "2", "STANDARD",
        "70", "0",
        "40", "0.0",
        "41", "1.0",
        "50", "0.0",
        "71", "0",
        "42", "2.5",
        "3", "txt",
        "4", ""
    )

    _dxf_w(
        fp,
        "0", "STYLE",
        "5", _dxf_handle(),
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbTextStyleTableRecord",
        "2", "GREEK_TTF",
        "70", "0",
        "40", "0.0",
        "41", "1.0",
        "50", "0.0",
        "71", "0",
        "42", "2.5",
        "3", "arial.ttf",
        "4", ""
    )

    _dxf_w(fp, "0", "ENDTAB")

    # DIMSTYLE: ειδικός κενός πίνακας για πληρότητα DXF R2000.
    _dxf_dimstyle_table(fp)

    # APPID
    th = _dxf_table_begin(fp, "APPID", 1)
    _dxf_w(
        fp,
        "0", "APPID",
        "5", _dxf_handle(),
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbRegAppTableRecord",
        "2", "ACAD",
        "70", "0"
    )
    _dxf_w(fp, "0", "ENDTAB")

    # BLOCK_RECORD
    th = _dxf_table_begin(fp, "BLOCK_RECORD", 2)
    _dxf_w(
        fp,
        "0", "BLOCK_RECORD",
        "5", _DXF_MODEL_SPACE_RECORD_HANDLE,
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbBlockTableRecord",
        "2", "*Model_Space",
        "70", "0"
    )
    _dxf_w(
        fp,
        "0", "BLOCK_RECORD",
        "5", _DXF_PAPER_SPACE_RECORD_HANDLE,
        "330", th,
        "100", "AcDbSymbolTableRecord",
        "100", "AcDbBlockTableRecord",
        "2", "*Paper_Space",
        "70", "0"
    )
    _dxf_w(fp, "0", "ENDTAB")

    _dxf_w(fp, "0", "ENDSEC")


def _dxf_write_blocks_section(fp):
    """
    Ελάχιστο BLOCKS section για Model/Paper space.
    """
    _dxf_w(fp, "0", "SECTION", "2", "BLOCKS")

    # Model space block
    _dxf_w(
        fp,
        "0", "BLOCK",
        "5", _dxf_handle(),
        "330", _DXF_MODEL_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", "0",
        "100", "AcDbBlockBegin",
        "2", "*Model_Space",
        "70", "0",
        "10", "0.0", "20", "0.0", "30", "0.0",
        "3", "*Model_Space",
        "1", ""
    )
    _dxf_w(
        fp,
        "0", "ENDBLK",
        "5", _dxf_handle(),
        "330", _DXF_MODEL_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", "0",
        "100", "AcDbBlockEnd"
    )

    # Paper space block
    _dxf_w(
        fp,
        "0", "BLOCK",
        "5", _dxf_handle(),
        "330", _DXF_PAPER_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", "0",
        "100", "AcDbBlockBegin",
        "2", "*Paper_Space",
        "70", "0",
        "10", "0.0", "20", "0.0", "30", "0.0",
        "3", "*Paper_Space",
        "1", ""
    )
    _dxf_w(
        fp,
        "0", "ENDBLK",
        "5", _dxf_handle(),
        "330", _DXF_PAPER_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", "0",
        "100", "AcDbBlockEnd"
    )

    _dxf_w(fp, "0", "ENDSEC")


def _dxf_write_objects_section(fp):
    """
    OBJECTS section με ACAD_PLOTSTYLENAME dictionary.
    Το AutoCAD Map 2018 ζητά PlotStyleName στους LAYER records
    και αντίστοιχο placeholder για το Normal plot style.
    """
    _dxf_w(fp, "0", "SECTION", "2", "OBJECTS")

    # Root dictionary
    _dxf_w(
        fp,
        "0", "DICTIONARY",
        "5", "C",
        "330", "0",
        "100", "AcDbDictionary",
        "281", "1",
        "3", "ACAD_PLOTSTYLENAME",
        "350", "E"
    )

    # Plot style dictionary
    _dxf_w(
        fp,
        "0", "DICTIONARY",
        "5", "E",
        "330", "C",
        "100", "AcDbDictionary",
        "281", "1",
        "3", "Normal",
        "350", "F"
    )

    # Normal plot style placeholder. Τα LAYER records δείχνουν εδώ με group 390 = F.
    _dxf_w(
        fp,
        "0", "ACDBPLACEHOLDER",
        "5", "F",
        "330", "E"
    )

    _dxf_w(fp, "0", "ENDSEC")




def _dxf_write_lwpolyline(fp, layer_name, pts, closed=True):
    if not pts or len(pts) < 2:
        return

    _dxf_w(
        fp,
        "0", "LWPOLYLINE",
        "5", _dxf_handle(),
        "330", _DXF_MODEL_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", layer_name,
        "100", "AcDbPolyline",
        "90", str(len(pts)),
        "70", "1" if closed else "0"
    )

    num = _dxf_num_dgm if layer_name == "DGM_PROP_FINAL" else _dxf_num
    for pt in pts:
        _dxf_w(fp, "10", num(pt.x()), "20", num(pt.y()))


def _dxf_write_text(fp, layer_name, x, y, text, height=2.5):
    """
    TEXT entity σε συμβατή μορφή AutoCAD R2000.
    Το AutoCAD Map 2018 ζητά δεύτερο subclass separator AcDbText,
    αλλά χωρίς alignment point 11/21/31 όταν δεν υπάρχει ειδική στοίχιση.
    """
    text = _dxf_clean_text(text)
    if not text:
        return

    _dxf_w(
        fp,
        "0", "TEXT",
        "5", _dxf_handle(),
        "330", _DXF_MODEL_SPACE_RECORD_HANDLE,
        "100", "AcDbEntity",
        "8", layer_name,
        "100", "AcDbText",
        "10", _dxf_num(x),
        "20", _dxf_num(y),
        "30", "0",
        "40", _dxf_num(height),
        "1", text,
        "50", "0",
        "41", "1.0",
        "51", "0",
        "7", "GREEK_TTF",
        "71", "0",
        "72", "0",
        "100", "AcDbText",
        "73", "0"
    )


def _dxf_ring_area(pts):
    """Σταθερός υπολογισμός εμβαδού δακτυλίου με μετατόπιση τοπικής αρχής."""
    if not pts or len(pts) < 3:
        return 0.0
    x0, y0 = float(pts[0].x()), float(pts[0].y())
    xy = [(float(p.x()) - x0, float(p.y()) - y0) for p in pts]
    total = 0.0
    for a, b in zip(xy, xy[1:] + xy[:1]):
        total += a[0] * b[1] - b[0] * a[1]
    return abs(total) / 2.0


def _dxf_stable_geometry_area(geom):
    """Only a successful empty geometry means zero; measurement errors stop export."""
    if geom is None or geom.isNull() or geom.lastError():
        raise ValueError("Αποτυχία γεωμετρικής πράξης DXF — δεν πιστοποιείται μηδενικό εμβαδόν.")
    if geom.isEmpty():
        return 0.0
    area = float(geom.area())
    if not math.isfinite(area) or area < 0 or geom.lastError():
        raise ValueError("Μη έγκυρο εμβαδόν γεωμετρικής πράξης DXF.")
    return area


def _dxf_clean_consecutive_vertices(pts, tolerance):
    """
    Αφαιρεί επαναλαμβανόμενες σχεδόν ταυτόσημες κορυφές από παραγόμενο
    δακτύλιο DGM_PROP_FINAL. Η συνάρτηση χρησιμοποιείται μόνο στην εξαγωγή
    του DGM_PROP_FINAL και ποτέ στο PST_KAEK.
    """
    if not pts or tolerance <= 0:
        return list(pts or [])
    tol2 = float(tolerance) * float(tolerance)
    out = []
    for p in pts:
        duplicate = False
        for previous in out:
            dx = float(p.x()) - float(previous.x())
            dy = float(p.y()) - float(previous.y())
            if dx * dx + dy * dy < tol2:
                duplicate = True
                break
        if duplicate:
            continue
        out.append(p)
    if len(out) > 2:
        dx = float(out[-1].x()) - float(out[0].x())
        dy = float(out[-1].y()) - float(out[0].y())
        if dx * dx + dy * dy < tol2:
            out.pop()
    return out


def _dxf_make_valid_polygon(geom):
    """Επιστρέφει έγκυρη πολυγωνική γεωμετρία, όσο επιτρέπει το QGIS/GEOS."""
    if geom is None or geom.isEmpty():
        return None
    out = QgsGeometry(geom)
    try:
        if not out.isGeosValid():
            out = out.makeValid()
    except Exception:
        try:
            out = out.makeValid()
        except Exception:
            raise RuntimeError('RC20: DXF polygon repair failed; unverified geometry rejected') from None
    return out if out and not out.isEmpty() else None


def _dxf_polygon_parts(geom):
    """Μετατρέπει Polygon/MultiPolygon σε αυτοτελείς QgsGeometry Polygon."""
    out = []
    for pg in _polygon_geometries_from_geometry(geom):
        try:
            polys = pg.asMultiPolygon() if pg.isMultipart() else [pg.asPolygon()]
        except Exception:
            polys = []
        for poly in polys:
            if poly and poly[0]:
                g = QgsGeometry.fromPolygonXY(poly)
                if g and not g.isEmpty() and float(g.area()) > 1e-10:
                    out.append(g)
    return out


def _dxf_merge_close_cuts(values, tolerance=0.001):
    """
    Συγχωνεύει σχεδόν ταυτόσημες θέσεις τομής, κρατώντας την πρώτη
    (μικρότερη) ακριβή συντεταγμένη. Δεν αλλάζει τη γεωμετρία: απλώς αποφεύγει
    τη δημιουργία ενδιάμεσης λωρίδας πλάτους μικρότερου του 1 mm.
    """
    ordered = sorted(set(round(float(v), 9) for v in values))
    if not ordered:
        return []
    merged = [ordered[0]]
    for value in ordered[1:]:
        if value - merged[-1] < float(tolerance):
            continue
        merged.append(value)
    return merged


def _dxf_split_polygon_holes_vertex_fallback(poly_geom):
    """
    Διασπά πολύγωνο με οπές σε απλά πολύγωνα με κατακόρυφες λωρίδες.

    Το DXF LWPOLYLINE δεν έχει μηχανισμό συσχέτισης outer/inner ring.
    Αν γραφτεί μόνο το εξωτερικό όριο, η πλατφόρμα θεωρεί ότι το πολύγωνο
    καλύπτει και την οπή και αναφέρει επικάλυψη. Οι λωρίδες δημιουργούν
    ισοδύναμη μη επικαλυπτόμενη διαμέριση χωρίς οπές.
    """
    result = []
    for pg in _dxf_polygon_parts(poly_geom):
        poly = pg.asPolygon()
        if len(poly) <= 1:
            result.append(pg)
            continue

        bbox = pg.boundingBox()
        cuts = [float(bbox.xMinimum()), float(bbox.xMaximum())]
        for hole in poly[1:]:
            cuts.extend(float(p.x()) for p in hole)
        cuts = _dxf_merge_close_cuts(cuts, DGM_DXF_VERTEX_MERGE_TOLERANCE)

        # Οι τομές γίνονται ακριβώς στα x των κορυφών των οπών. Επομένως
        # καμία οπή δεν μπορεί να παραμείνει κλειστή μέσα σε μία λωρίδα.
        pad = max(1.0, float(bbox.height()) + 1.0)
        for x1, x2 in zip(cuts, cuts[1:]):
            if x2 - x1 <= 1e-9:
                continue
            slab = QgsGeometry.fromRect(
                QgsRectangle(
                    x1,
                    float(bbox.yMinimum()) - pad,
                    x2,
                    float(bbox.yMaximum()) + pad,
                )
            )
            try:
                clipped = pg.intersection(slab)
            except Exception:
                clipped = None
            for piece in _dxf_polygon_parts(clipped):
                # Σπάνιο fallback για κατακόρυφη/εκφυλισμένη οπή:
                # τέμνουμε και οριζόντια στα y των κορυφών της.
                p = piece.asPolygon()
                if len(p) <= 1:
                    result.append(piece)
                    continue
                pb = piece.boundingBox()
                ycuts = [float(pb.yMinimum()), float(pb.yMaximum())]
                for hole in p[1:]:
                    ycuts.extend(float(q.y()) for q in hole)
                ycuts = _dxf_merge_close_cuts(
                    ycuts, DGM_DXF_VERTEX_MERGE_TOLERANCE
                )
                xpad = max(1.0, float(pb.width()) + 1.0)
                for y1, y2 in zip(ycuts, ycuts[1:]):
                    if y2 - y1 <= 1e-9:
                        continue
                    band = QgsGeometry.fromRect(
                        QgsRectangle(
                            float(pb.xMinimum()) - xpad,
                            y1,
                            float(pb.xMaximum()) + xpad,
                            y2,
                        )
                    )
                    try:
                        result.extend(_dxf_polygon_parts(piece.intersection(band)))
                    except Exception:
                        raise RuntimeError('RC20: DXF hole partition intersection failed; partial result rejected') from None
    return result


def _dxf_hole_surface_coordinate(ring, axis):
    try:
        hole = QgsGeometry.fromPolygonXY([
            [QgsPointXY(p) for p in ring]
        ])
        point = hole.pointOnSurface().asPoint()
        return float(point.x()) if axis == "x" else float(point.y())
    except Exception:
        values = [
            float(p.x()) if axis == "x" else float(p.y())
            for p in ring
        ]
        return (min(values) + max(values)) / 2.0


def _dxf_partition_polygon_by_axis(pg, axis):
    """
    Σταθερή διαμέριση με ορθογωνικές ζώνες. Χρησιμοποιεί μία μόνο θέση
    τομής στο εσωτερικό κάθε οπής, όχι όλες τις κορυφές της.
    """
    poly = pg.asPolygon()
    if len(poly) <= 1:
        return [pg], (0, 1, 0.0)

    bbox = pg.boundingBox()
    if axis == "x":
        cuts = [float(bbox.xMinimum()), float(bbox.xMaximum())]
    else:
        cuts = [float(bbox.yMinimum()), float(bbox.yMaximum())]
    for hole in poly[1:]:
        cuts.append(_dxf_hole_surface_coordinate(hole, axis))
    cuts = _dxf_merge_close_cuts(
        cuts, DGM_DXF_VERTEX_MERGE_TOLERANCE
    )

    pad = max(
        100.0,
        float(bbox.width()) + float(bbox.height()) + 10.0,
    )
    pieces = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a <= 1e-9:
            continue
        if axis == "x":
            slab_rect = QgsRectangle(
                a,
                float(bbox.yMinimum()) - pad,
                b,
                float(bbox.yMaximum()) + pad,
            )
        else:
            slab_rect = QgsRectangle(
                float(bbox.xMinimum()) - pad,
                a,
                float(bbox.xMaximum()) + pad,
                b,
            )
        try:
            clipped = pg.intersection(QgsGeometry.fromRect(slab_rect))
        except Exception:
            clipped = None
        pieces.extend(_dxf_polygon_parts(clipped))

    if not pieces:
        return [], None

    remaining_holes = 0
    for piece in pieces:
        try:
            remaining_holes += max(0, len(piece.asPolygon()) - 1)
        except Exception:
            remaining_holes += 1

    try:
        union = QgsGeometry.unaryUnion(pieces)
        mismatch = pg.symDifference(union)
        mismatch_area = (
            float(mismatch.area())
            if mismatch and not mismatch.isEmpty() else 0.0
        )
    except Exception:
        return [], None
    if mismatch_area > AREA_EPS:
        return [], None

    try:
        added_line = max(
            0.0,
            (
                sum(float(piece.length()) for piece in pieces)
                - float(pg.length())
            ) / 2.0,
        )
    except Exception:
        added_line = 0.0

    return pieces, (remaining_holes, len(pieces), added_line)


def _dxf_split_polygon_holes(poly_geom):
    """
    RC1: ελάχιστη διαμέριση πολυγώνου με οπές. Δοκιμάζει μία θέση τομής ανά
    οπή στον άξονα X και Y και κρατά τη λύση χωρίς οπές με τα λιγότερα μέρη
    και το μικρότερο συνολικό νέο μήκος. Η παλιά μέθοδος πολλών κατακόρυφων
    λωρίδων χρησιμοποιείται μόνο ως έσχατο fallback.
    """
    result = []
    for pg in _dxf_polygon_parts(poly_geom):
        try:
            poly = pg.asPolygon()
        except Exception:
            poly = []
        if not poly:
            continue
        if len(poly) <= 1:
            result.append(pg)
            continue
        candidates = []
        for axis in ("x", "y"):
            pieces, stats = _dxf_partition_polygon_by_axis(pg, axis)
            if pieces and stats is not None and int(stats[0]) == 0:
                candidates.append((stats, axis, pieces))
        if candidates:
            stats, axis, pieces = min(
                candidates,
                key=lambda item: (
                    int(item[0][1]), float(item[0][2]), item[1]
                ),
            )
            log(
                f"RC1 minimal hole split: axis={axis} "
                f"parts={len(pieces)} added_line={float(stats[2]):.6f} m"
            )
            result.extend(pieces)
        else:
            fallback = _dxf_split_polygon_holes_vertex_fallback(pg)
            log(f"RC1 hole split fallback: parts={len(fallback)}")
            result.extend(fallback)
    return result


def _dxf_check_pairwise_overlaps(geoms, stage):
    """
    Ενιαίος έλεγχος επικάλυψης για όλη τη ροή DXF.

    Τα GEOS/QGIS 3.26 μπορούν να επιστρέψουν κατάλοιπα λίγων δεκάκις
    χιλιοστών του m² ακόμη και μεταξύ γεωμετριών που προέκυψαν με difference().
    Η DGM_DXF_TOPOLOGY_AREA_TOLERANCE ισχύει ανά ζεύγος και συνολικά.
    Για πολλαπλές επικαλύψεις: άθροισμα εμβαδών μείον εμβαδόν ένωσης
    (πολλαπλή κάλυψη n φορές μετρά n-1), όπως στον ανεξάρτητο ελεγκτή.
    """
    max_overlap = 0.0
    total_overlap = 0.0
    numerical_pairs = 0

    for i in range(len(geoms)):
        for j in range(i + 1, len(geoms)):
            try:
                overlap = geoms[i].intersection(geoms[j])
            except Exception as e:
                raise Exception(
                    f"{stage}: αποτυχία ελέγχου επικάλυψης "
                    f"{i + 1}/{j + 1}: {e}"
                )
            overlap_area = _dxf_stable_geometry_area(overlap)
            if overlap_area > DGM_DXF_TOPOLOGY_AREA_TOLERANCE:
                raise Exception(
                    f"{stage}: πραγματική επικάλυψη DGM_PROP_FINAL μεταξύ "
                    f"τεμαχίων {i + 1}/{j + 1}: {overlap_area:.9f} m² "
                    f"(limit={DGM_DXF_TOPOLOGY_AREA_TOLERANCE:.12f} m²)"
                )
            if overlap_area > 0.0:
                numerical_pairs += 1
                total_overlap += overlap_area
                max_overlap = max(max_overlap, overlap_area)

    if numerical_pairs > 1:
        # Pairwise counts diagnose individual overlaps; the aggregate must not
        # count a triple-covered area three times. Same metric as DXF validator.
        union = QgsGeometry.unaryUnion(geoms)
        union_area = _dxf_stable_geometry_area(union)
        if union_area <= 0.0:
            raise ValueError(f"{stage}: αποτυχία υπολογισμού ένωσης για τον έλεγχο επικαλύψεων.")
        total_overlap = max(max_overlap, sum(_dxf_stable_geometry_area(g) for g in geoms) - union_area)
    if total_overlap > DGM_DXF_TOPOLOGY_AREA_TOLERANCE:
        raise Exception(
            f"{stage}: η συνολική εσωτερική επικάλυψη DGM_PROP_FINAL "
            f"είναι {total_overlap:.9f} m² "
            f"(limit={DGM_DXF_TOPOLOGY_AREA_TOLERANCE:.12f} m², pairs={numerical_pairs})"
        )
    if numerical_pairs:
        log(
            f"FIX45 accepted numerical overlap [{stage}]: "
            f"pairs={numerical_pairs} max={max_overlap:.9f} m² "
            f"total={total_overlap:.12f} m²"
        )
    return max_overlap, total_overlap, numerical_pairs


def _dxf_check_partition_coverage(target, geoms, stage):
    """
    Ενιαίος έλεγχος ότι η ένωση των τελικών πολυγώνων καλύπτει το PST_KAEK.
    Επιστρέφει το συνολικό εμβαδόν συμμετρικής διαφοράς.
    """
    if target is None or target.isEmpty():
        raise Exception(f"{stage}: δεν υπάρχει έγκυρη γεωμετρία PST_KAEK.")
    if not geoms:
        raise Exception(f"{stage}: δεν υπάρχουν τελικά πολύγωνα DGM_PROP_FINAL.")

    final_union = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(geoms))
    if final_union is None:
        raise Exception(f"{stage}: απέτυχε η ένωση των DGM_PROP_FINAL.")

    mismatch = target.symDifference(final_union)
    mismatch_area = _dxf_stable_geometry_area(mismatch)
    # FIX48: πριν από την κανονικοποίηση των συντεταγμένων, το GEOS 3.26
    # υπολογίζει μικροσκοπικές διαφορές εμβαδού λόγω των μεγάλων συντεταγμένων
    # ΕΓΣΑ87. Μόνο στο PRE-SNAP επιτρέπεται η παλιά αριθμητική ανοχή. Μετά το
    # snapping ισχύει ο αυστηρός τελικός έλεγχος.
    stage_limit = (
        AREA_EPS if str(stage).upper().startswith("PRE-SNAP")
        else DGM_DXF_TOPOLOGY_AREA_TOLERANCE
    )
    if mismatch_area > stage_limit:
        raise Exception(
            f"{stage}: η ένωση DGM_PROP_FINAL δεν ταυτίζεται με PST_KAEK: "
            f"διαφορά={mismatch_area:.9f} m² "
            f"(limit={stage_limit:.12f} m²)"
        )
    if mismatch_area > DGM_DXF_TOPOLOGY_AREA_TOLERANCE:
        log(
            f"FIX48 accepted PRE-SNAP numerical coverage mismatch [{stage}]: "
            f"{mismatch_area:.12f} m²; final POST-SNAP check remains strict"
        )
    return mismatch_area



def _dxf_build_nonoverlap_partition(dgm_layer, pst_layer):
    """
    Κατασκευάζει διαμέριση DGM_PROP_FINAL χωρίς αλληλεπικαλύψεις και με
    ακριβώς την ίδια συνολική κάλυψη με το PST_KAEK.
    """
    pst_geoms = [
        _dxf_make_valid_polygon(f.geometry())
        for f in pst_layer.getFeatures()
        if f.geometry() and not f.geometry().isEmpty()
    ]
    pst_geoms = [g for g in pst_geoms if g and float(g.area()) > 1e-10]
    if not pst_geoms:
        raise Exception("Δεν υπάρχουν έγκυρες γεωμετρίες PST_KAEK.")
    target = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(pst_geoms))
    if target is None:
        raise Exception("Απέτυχε η ένωση των γεωμετριών PST_KAEK.")

    names = _field_names(dgm_layer)
    features = list(dgm_layer.getFeatures())

    def priority(f):
        role = str(f["ROLE"]).strip() if "ROLE" in names and f["ROLE"] not in (None, "") else ""
        try:
            final_id = int(f["FINAL_ID"]) if "FINAL_ID" in names else int(f.id())
        except Exception:
            final_id = int(f.id())
        # Πρώτα τα νέα ΚΑΕΚ και κατόπιν τα υπόλοιπα των αρχικών.
        return (0 if role == "NEO_KAEK" else 1, final_id)

    accepted = []
    covered = None
    for f in sorted(features, key=priority):
        g = _dxf_make_valid_polygon(f.geometry())
        if g is None:
            continue
        try:
            g = _dxf_make_valid_polygon(g.intersection(target))
            if g is None:
                continue
            if covered is not None and not covered.isEmpty():
                g = _dxf_make_valid_polygon(g.difference(covered))
        except Exception as e:
            raise Exception(f"Αποτυχία αφαίρεσης επικάλυψης DGM_PROP_FINAL: {e}")
        if g is None or float(g.area()) <= 1e-10:
            continue
        accepted.append(g)
        covered = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(accepted))

    if covered is None:
        raise Exception("Δεν δημιουργήθηκε κάλυψη DGM_PROP_FINAL.")

    # FIX47: κάθε κενό συμπληρώνεται από την αυθεντική γεωμετρία PST και
    # ενσωματώνεται στο πλησιέστερο ήδη αποδεκτό γεωτεμάχιο. Δεν αφήνουμε
    # αριθμητικό κενό και δεν εκπέμπουμε αυτοτελή μικροσκοπικά δακτυλίδια.
    missing = _dxf_make_valid_polygon(target.difference(covered))
    if missing is not None and float(missing.area()) > 1e-10:
        missing_area = float(missing.area())
        for piece in _dxf_polygon_parts(missing):
            if not accepted:
                accepted.append(piece)
                continue
            best_index = min(
                range(len(accepted)),
                key=lambda i: float(piece.distance(accepted[i]))
            )
            merged = _dxf_make_valid_polygon(
                QgsGeometry.unaryUnion([accepted[best_index], piece])
            )
            if merged is None:
                raise Exception("FIX47: απέτυχε η ενσωμάτωση αριθμητικού κενού.")
            accepted[best_index] = merged
        covered = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(accepted))
        log(f"FIX47 DGM gap absorbed into neighbours: area={missing_area:.12f} m²")

    simple = []
    for g in accepted:
        simple.extend(_dxf_split_polygon_holes(g))
    simple = [g for g in simple if g and not g.isEmpty() and float(g.area()) > 1e-10]

    # Ενιαίος αυστηρός αυτοέλεγχος: μόνο πραγματικό σφάλμα > AREA_EPS
    # διακόπτει την εξαγωγή.
    max_overlap, total_overlap, _ = _dxf_check_pairwise_overlaps(
        simple, "PRE-SNAP"
    )
    mismatch_area = _dxf_check_partition_coverage(
        target, simple, "PRE-SNAP"
    )

    log(
        f"FIX45 PRE-SNAP topology OK: polygons={len(simple)} "
        f"overlap_max={max_overlap:.9f} "
        f"overlap_total={total_overlap:.9f} "
        f"mismatch={mismatch_area:.9f}"
    )
    return simple



def _dxf_remove_consecutive_only(pts, tolerance):
    """Αφαιρεί μόνο διαδοχικές σχεδόν ίδιες κορυφές."""
    if not pts:
        return []
    tol2 = float(tolerance) * float(tolerance)
    out = []
    for p in pts:
        if out:
            dx = float(p.x()) - float(out[-1].x())
            dy = float(p.y()) - float(out[-1].y())
            if dx * dx + dy * dy < tol2:
                continue
        out.append(p)
    if len(out) > 2:
        dx = float(out[-1].x()) - float(out[0].x())
        dy = float(out[-1].y()) - float(out[0].y())
        if dx * dx + dy * dy < tol2:
            out.pop()
    return out


def _dxf_split_ring_at_repeated_vertices(pts, tolerance, depth=0):
    """
    Διασπά δακτύλιο σε δύο βρόχους όταν έχει μη διαδοχική επανάληψη κορυφής.
    Η διάσπαση επαναλαμβάνεται μέχρι κάθε βρόχος να είναι απλός ως προς τις
    επαναλαμβανόμενες κορυφές.
    """
    ring = _dxf_remove_consecutive_only(pts, tolerance)
    if len(ring) < 3:
        return []
    if depth > 50:
        raise Exception("FIX32: υπερβολικά πολλές διασπάσεις δακτυλίου.")

    tol2 = float(tolerance) * float(tolerance)
    n = len(ring)
    for i in range(n):
        for j in range(i + 2, n):
            # Η πρώτη και η τελευταία θέση είναι γειτονικές λόγω κλεισίματος.
            if i == 0 and j == n - 1:
                continue
            dx = float(ring[i].x()) - float(ring[j].x())
            dy = float(ring[i].y()) - float(ring[j].y())
            if dx * dx + dy * dy < tol2:
                # Μετά το canonical snapping οι δύο θέσεις πρέπει να έχουν
                # ακριβώς την ίδια κοινή συντεταγμένη.
                common = QgsPointXY(ring[i])
                loop_a = [QgsPointXY(p) for p in ring[i:j]]
                loop_b = [QgsPointXY(p) for p in (ring[j:] + ring[:i])]
                if loop_a:
                    loop_a[0] = common
                if loop_b:
                    loop_b[0] = common
                return (
                    _dxf_split_ring_at_repeated_vertices(
                        loop_a, tolerance, depth + 1
                    )
                    + _dxf_split_ring_at_repeated_vertices(
                        loop_b, tolerance, depth + 1
                    )
                )

    return [ring] if _dxf_ring_area(ring) > 1e-10 else []


def _dxf_canonicalize_partition_rings(geoms, pst_layer, tolerance=0.001):
    """
    Επιστρέφει δακτυλίους με κοινές κανονικές συντεταγμένες.

    Προτεραιότητα έχουν πάντα οι αυθεντικές κορυφές και πλευρές PST_KAEK.
    Το FIX46 προβάλλει επίσης κάθε παραγόμενη κορυφή που βρίσκεται εντός
    ανοχής πάνω στην πλησιέστερη αυθεντική πλευρά PST.
    """
    tol2 = float(tolerance) * float(tolerance)
    pst_tol2 = (
        float(DGM_DXF_PST_SNAP_TOLERANCE)
        * float(DGM_DXF_PST_SNAP_TOLERANCE)
    )
    pst_xy = []
    pst_segments = []
    for f in pst_layer.getFeatures():
        for ring in _outer_rings_from_geometry(f.geometry()):
            # Το PST_KAEK γράφεται από τον υφιστάμενο writer με 6 δεκαδικά.
            # Χρησιμοποιούμε ακριβώς αυτές τις σειριοποιημένες συντεταγμένες
            # ως κανονική περίμετρο, χωρίς να αλλάζουμε το PST_KAEK.
            ring_xy = [
                (float(_dxf_num(p.x())), float(_dxf_num(p.y())))
                for p in ring
            ]
            if len(ring_xy) > 1 and ring_xy[0] != ring_xy[-1]:
                ring_xy.append(ring_xy[0])
            pst_xy.extend(ring_xy)
            for (ax, ay), (bx, by) in zip(ring_xy, ring_xy[1:]):
                dx, dy = bx - ax, by - ay
                length2 = dx * dx + dy * dy
                if length2 > 0.0:
                    pst_segments.append((ax, ay, dx, dy, length2))

    raw_rings = []
    for geom in geoms:
        raw_rings.extend(_outer_rings_from_geometry(geom))

    # Οι μη-PST κοινές κορυφές παίρνουν επίσης μία ενιαία συντεταγμένη.
    canonical_nonpst = []
    canonical_rings = []
    snapped_to_pst = 0
    projected_to_pst_edge = 0
    merged_other = 0

    for ring in raw_rings:
        out = []
        for p in ring:
            x, y = float(p.x()), float(p.y())

            best = None
            best_d2 = None
            for rx, ry in pst_xy:
                d2 = (x - rx) * (x - rx) + (y - ry) * (y - ry)
                if d2 < pst_tol2 and (best_d2 is None or d2 < best_d2):
                    best = (rx, ry)
                    best_d2 = d2

            if best is not None:
                cx, cy = best
                if best_d2 and best_d2 > 0:
                    snapped_to_pst += 1
            else:
                edge_best = None
                edge_best_d2 = None
                for ax, ay, dx, dy, length2 in pst_segments:
                    t = ((x - ax) * dx + (y - ay) * dy) / length2
                    if t < 0.0 or t > 1.0:
                        continue
                    px, py = ax + t * dx, ay + t * dy
                    d2 = (x - px) * (x - px) + (y - py) * (y - py)
                    if d2 < pst_tol2 and (edge_best_d2 is None or d2 < edge_best_d2):
                        edge_best = (px, py)
                        edge_best_d2 = d2

                if edge_best is not None:
                    cx, cy = edge_best
                    if edge_best_d2 and edge_best_d2 > 0.0:
                        projected_to_pst_edge += 1
                else:
                    cx, cy = x, y
                    for rx, ry in canonical_nonpst:
                        d2 = (x - rx) * (x - rx) + (y - ry) * (y - ry)
                        if d2 < tol2:
                            cx, cy = rx, ry
                            merged_other += 1
                            break
                    else:
                        canonical_nonpst.append((cx, cy))

            out.append(QgsPointXY(cx, cy))

        # FIX32: δεν διαγράφουμε μη διαδοχική κορυφή. Διασπούμε τον
        # αναδιπλωμένο δακτύλιο στο κοινό σημείο σε αυτοτελείς βρόχους.
        canonical_rings.extend(
            _dxf_split_ring_at_repeated_vertices(out, tolerance)
        )

    log(
        f"FIX31 DGM vertex snap: pst={snapped_to_pst} "
        f"FIX46 edge_projection={projected_to_pst_edge} "
        f"shared={merged_other} rings={len(canonical_rings)}"
    )
    return canonical_rings


def _dxf_check_exact_outer_perimeter(target, geoms, stage):
    """
    FIX46: κατευθυντικός έλεγχος κάλυψης της εξωτερικής περιμέτρου PST.

    Δεν χρησιμοποιείται συμμετρικό Hausdorff, επειδή οι αποδεκτές εσωτερικές
    αριθμητικές σχισμές της διαμέρισης εμφανίζονται ως πρόσθετες boundary
    γραμμές και δίνουν ψευδώς απόσταση πολλών μέτρων από το εξωτερικό όριο.
    """
    final_union = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(geoms))
    if final_union is None:
        raise Exception(f"{stage}: απέτυχε η ένωση για έλεγχο περιμέτρου.")
    try:
        # QGIS 3.26.2 δεν διαθέτει QgsGeometry.boundary(). Κατασκευάζουμε
        # ισοδύναμες MultiLineString γεωμετρίες από τους εξωτερικούς
        # δακτυλίους, χωρίς καμία μεταβολή των πολυγώνων.
        target_lines = []
        for ring in _outer_rings_from_geometry(target):
            line = [QgsPointXY(p) for p in ring]
            if line and line[0] != line[-1]:
                line.append(QgsPointXY(line[0]))
            if len(line) >= 2:
                target_lines.append(line)

        final_lines = []
        for ring in _outer_rings_from_geometry(final_union):
            line = [QgsPointXY(p) for p in ring]
            if line and line[0] != line[-1]:
                line.append(QgsPointXY(line[0]))
            if len(line) >= 2:
                final_lines.append(line)

        if not target_lines or not final_lines:
            raise Exception("δεν δημιουργήθηκαν εξωτερικές γραμμές ελέγχου")

        target_boundary = QgsGeometry.fromMultiPolylineXY(target_lines)
        final_boundary = QgsGeometry.fromMultiPolylineXY(final_lines)
        # Ελέγχουμε μόνο την απαιτούμενη κατεύθυνση:
        # κάθε σημείο της περιμέτρου PST πρέπει να καλύπτεται από περίμετρο
        # DGM_PROP_FINAL εντός της αυστηρής γραμμικής ανοχής.
        coverage_zone = final_boundary.buffer(
            DGM_DXF_PERIMETER_CHECK_TOLERANCE, 8
        )
        uncovered = target_boundary.difference(coverage_zone)
        uncovered_length = (
            float(uncovered.length())
            if uncovered and not uncovered.isEmpty() else 0.0
        )
    except Exception as e:
        raise Exception(f"{stage}: απέτυχε ο γραμμικός έλεγχος περιμέτρου: {e}")
    if uncovered_length > DGM_DXF_UNCOVERED_LENGTH_TOLERANCE:
        raise Exception(
            f"{stage}: τμήμα της περιμέτρου PST_KAEK δεν καλύπτεται από "
            f"DGM_PROP_FINAL: uncovered_length={uncovered_length:.12f} m "
            f"(distance_tolerance={DGM_DXF_PERIMETER_CHECK_TOLERANCE:.12f} m, "
            f"length_limit={DGM_DXF_UNCOVERED_LENGTH_TOLERANCE:.12f} m)"
        )
    log(
        f"FIX46 directed perimeter OK [{stage}]: "
        f"uncovered_length={uncovered_length:.12f} m"
    )
    return uncovered_length



def _dxf_build_hole_aware_final_geometries(dgm_layer, pst_layer):
    """
    Δημιουργεί τα εννέα εννοιολογικά τελικά features (ΝΕΑ ΚΑΕΚ πρώτα και
    υπόλοιπα αρχικών μετά), χωρίς να διασπά πολύγωνα με οπές σε λωρίδες.
    """
    pst_geoms = [
        _dxf_make_valid_polygon(f.geometry())
        for f in pst_layer.getFeatures()
        if f.geometry() and not f.geometry().isEmpty()
    ]
    pst_geoms = [g for g in pst_geoms if g and float(g.area()) > 1e-10]
    if not pst_geoms:
        raise Exception("FIX33: δεν υπάρχουν έγκυρες γεωμετρίες PST_KAEK.")
    target = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(pst_geoms))

    names = _field_names(dgm_layer)
    features = list(dgm_layer.getFeatures())

    def priority(f):
        role = str(f["ROLE"]).strip() if "ROLE" in names and f["ROLE"] not in (None, "") else ""
        try:
            final_id = int(f["FINAL_ID"]) if "FINAL_ID" in names else int(f.id())
        except Exception:
            final_id = int(f.id())
        return (0 if role == "NEO_KAEK" else 1, final_id)

    accepted = []
    covered = None
    for f in sorted(features, key=priority):
        g = _dxf_make_valid_polygon(f.geometry())
        if g is None:
            continue
        g = _dxf_make_valid_polygon(g.intersection(target))
        if g is None:
            continue
        if covered is not None and not covered.isEmpty():
            g = _dxf_make_valid_polygon(g.difference(covered))
        if g is None or float(g.area()) <= 1e-10:
            continue
        accepted.append(g)
        covered = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(accepted))

    if covered is None:
        raise Exception("FIX33: δεν δημιουργήθηκε κάλυψη DGM_PROP_FINAL.")
    missing = _dxf_make_valid_polygon(target.difference(covered))
    if missing is not None and float(missing.area()) > 1e-10:
        missing_area = float(missing.area())
        if missing_area <= AREA_EPS:
            log(
                "FIX45 accepted numerical FIX33 gap (not emitted as "
                f"polygon): area={missing_area:.9f} m²"
            )
        else:
            log(
                f"FIX33 DGM gap filled from PST_KAEK: "
                f"area={missing_area:.9f}"
            )
            accepted.append(missing)

    mismatch_area = _dxf_check_partition_coverage(
        target, accepted, "FIX33 CONCEPTUAL"
    )
    _dxf_check_pairwise_overlaps(accepted, "FIX33 CONCEPTUAL")

    return accepted, mismatch_area


def _dxf_signed_ring_area(pts):
    if not pts or len(pts) < 3:
        return 0.0
    x0, y0 = float(pts[0].x()), float(pts[0].y())
    local = [
        (float(p.x()) - x0, float(p.y()) - y0)
        for p in pts
    ]
    total = 0.0
    for a, b in zip(local, local[1:] + local[:1]):
        total += a[0] * b[1] - b[0] * a[1]
    return total / 2.0


def _dxf_orient_ring(pts, clockwise=False):
    out = [QgsPointXY(p) for p in pts]
    signed = _dxf_signed_ring_area(out)
    if (clockwise and signed > 0) or ((not clockwise) and signed < 0):
        out.reverse()
    return out


def _dxf_feature_polygon_rings(geom):
    """Επιστρέφει (outer, holes) ανά Polygon μέρος, χωρίς τεχνητές τομές."""
    result = []
    for pg in _dxf_polygon_parts(geom):
        poly = pg.asPolygon()
        if not poly or not poly[0]:
            continue
        rings = []
        for raw in poly:
            pts = [QgsPointXY(p) for p in raw]
            if len(pts) > 1 and pts[0] == pts[-1]:
                pts = pts[:-1]
            pts = _dxf_remove_consecutive_only(
                pts, DGM_DXF_VERTEX_MERGE_TOLERANCE
            )
            if len(pts) >= 3 and _dxf_ring_area(pts) > 1e-10:
                rings.append(pts)
        if rings:
            result.append((rings[0], rings[1:]))
    return result


def _dxf_postsnap_deoverlap(rings, pst_layer):
    """FIX49: τελική μη επικαλυπτόμενη διαμέριση στις DXF συντεταγμένες."""
    pst_parts = []
    for f in pst_layer.getFeatures():
        for raw in _outer_rings_from_geometry(f.geometry()):
            pts = [
                QgsPointXY(float(_dxf_num(p.x())), float(_dxf_num(p.y())))
                for p in raw
            ]
            if pts and pts[0] != pts[-1]:
                pts.append(QgsPointXY(pts[0]))
            g = _dxf_make_valid_polygon(QgsGeometry.fromPolygonXY([pts]))
            if g and float(g.area()) > 1e-10:
                pst_parts.append(g)
    if not pst_parts:
        raise Exception("FIX49: δεν δημιουργήθηκε σειριοποιημένο PST_KAEK.")
    target = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(pst_parts))

    source = []
    for pts in rings:
        closed = [QgsPointXY(p) for p in pts]
        if closed and closed[0] != closed[-1]:
            closed.append(QgsPointXY(closed[0]))
        g = _dxf_make_valid_polygon(QgsGeometry.fromPolygonXY([closed]))
        if g and float(g.area()) > 1e-10:
            source.append(g)

    accepted = []
    covered = None
    for g in source:
        g = _dxf_make_valid_polygon(g.intersection(target))
        if g is None:
            continue
        if covered is not None and not covered.isEmpty():
            g = _dxf_make_valid_polygon(g.difference(covered))
        if g is None or float(g.area()) <= 1e-10:
            continue
        accepted.append(g)
        covered = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(accepted))

    if not accepted or covered is None:
        raise Exception("FIX49: απέτυχε η POST-SNAP ανακατασκευή.")

    missing = _dxf_make_valid_polygon(target.difference(covered))
    if missing is not None and float(missing.area()) > 1e-10:
        missing_area = float(missing.area())
        for piece in _dxf_polygon_parts(missing):
            best_index = min(
                range(len(accepted)),
                key=lambda i: float(piece.distance(accepted[i]))
            )
            merged = _dxf_make_valid_polygon(
                QgsGeometry.unaryUnion([accepted[best_index], piece])
            )
            if merged is None:
                raise Exception("FIX49: απέτυχε η απορρόφηση POST-SNAP κενού.")
            accepted[best_index] = merged
        log(f"FIX49 POST-SNAP gap absorbed: area={missing_area:.12f} m²")

    simple = []
    for g in accepted:
        simple.extend(_dxf_split_polygon_holes(g))

    final_rings = []
    for g in simple:
        for ring in _outer_rings_from_geometry(g):
            pts = _dxf_remove_consecutive_only(
                [QgsPointXY(p) for p in ring],
                DGM_DXF_VERTEX_MERGE_TOLERANCE,
            )
            if len(pts) >= 3 and _dxf_ring_area(pts) > 1e-10:
                final_rings.append(pts)
    log(
        f"FIX49 POST-SNAP deoverlap: input_rings={len(rings)} "
        f"output_rings={len(final_rings)}"
    )
    return final_rings, target


def _dxf_repair_serialized_rings(rings):
    """FIX55: επισκευάζει τους πραγματικούς δακτυλίους που θα γραφτούν."""
    repaired = []
    for pts in rings:
        closed = [QgsPointXY(p) for p in pts]
        if closed and closed[0] != closed[-1]:
            closed.append(QgsPointXY(closed[0]))
        raw = QgsGeometry.fromPolygonXY([closed]) if len(closed) >= 4 else None
        try:
            normalized = raw.buffer(0.0, 8) if raw is not None else None
        except Exception:
            normalized = raw
        fixed = _dxf_make_valid_polygon(normalized)
        if fixed is None:
            continue
        for pg in _dxf_polygon_parts(fixed):
            for piece in _dxf_split_polygon_holes(pg):
                try:
                    normalized_piece = piece.buffer(0.0, 8)
                except Exception:
                    normalized_piece = piece
                valid_piece = _dxf_make_valid_polygon(normalized_piece)
                if valid_piece is None:
                    continue
                for final_pg in _dxf_polygon_parts(valid_piece):
                    try:
                        if not final_pg.isGeosValid():
                            continue
                    except Exception:
                        raise RuntimeError('RC20: DXF repaired geometry validation failed; partial result rejected') from None
                    for ring in _outer_rings_from_geometry(final_pg):
                        clean = _dxf_remove_consecutive_only(
                            [QgsPointXY(p) for p in ring],
                            DGM_DXF_VERTEX_MERGE_TOLERANCE,
                        )
                        # FIX57: αφαιρούμε μόνο σχεδόν απόλυτα συνευθειακή
                        # κορυφή που κάνει επιστροφή έξω από το τμήμα a-c.
                        changed = True
                        while changed and len(clean) >= 3:
                            changed = False
                            n_clean = len(clean)
                            for idx in range(n_clean):
                                a = clean[(idx - 1) % n_clean]
                                b = clean[idx]
                                c = clean[(idx + 1) % n_clean]
                                acx = float(c.x()) - float(a.x())
                                acy = float(c.y()) - float(a.y())
                                ac_len = (acx * acx + acy * acy) ** 0.5
                                if ac_len <= 1e-15:
                                    clean.pop(idx)
                                    changed = True
                                    break
                                cross = abs(
                                    acx * (float(b.y()) - float(a.y()))
                                    - acy * (float(b.x()) - float(a.x()))
                                ) / ac_len
                                outside = (
                                    (float(b.x()) - float(a.x()))
                                    * (float(b.x()) - float(c.x()))
                                    + (float(b.y()) - float(a.y()))
                                    * (float(b.y()) - float(c.y()))
                                ) > 0.0
                                if cross <= 0.000001 and outside:
                                    clean.pop(idx)
                                    changed = True
                                    break
                        line = QgsGeometry.fromPolylineXY(
                            clean + ([QgsPointXY(clean[0])] if clean else [])
                        )
                        try:
                            simple_line = bool(line.isSimple())
                        except Exception:
                            simple_line = False
                        if (
                            len(clean) >= 3
                            and _dxf_ring_area(clean) > 0.000001
                            and simple_line
                        ):
                            repaired.append(clean)
    log(
        f"FIX55 serialized-ring repair: input={len(rings)} "
        f"valid_output={len(repaired)}"
    )
    if not repaired:
        raise Exception("FIX55: δεν απέμεινε έγκυρος δακτύλιος DGM_PROP_FINAL.")
    return repaired


def _write_dgm_partition_to_dxf(fp, dgm_layer, pst_layer):
    # RC2: χρησιμοποιούμε απευθείας τις πραγματικές τελικές γεωμετρίες που
    # δημιούργησε το build_dgm_prop_final_layer. Δεν polygonize, δεν κόβουμε
    # οπές σε λωρίδες και δεν προσθέτουμε καμία νέα γραμμή.
    geoms = []
    for feature in dgm_layer.getFeatures():
        geom = feature.geometry()
        if geom is None or geom.isEmpty():
            continue
        for polygon in _dxf_polygon_parts(geom):
            try:
                polygon_rings = polygon.asPolygon()
            except Exception:
                polygon_rings = []
            if len(polygon_rings) > 1:
                kaek_ref = ""
                try:
                    kaek_ref = str(feature["KAEK_REF"])
                except Exception:
                    _RC20_SECURITY_LOG.debug('RC20: Reference identifier unavailable for hole rejection message')
                raise Exception(
                    "RC2: το τελικό γεωτεμάχιο περιέχει εσωτερική οπή "
                    f"(KAEK_REF={kaek_ref}). Απαιτείται πραγματικό όριο "
                    "διαίρεσης από τον μηχανικό· δεν δημιουργείται τεχνητή γραμμή."
                )
            if polygon and float(polygon.area()) > AREA_EPS:
                geoms.append(QgsGeometry(polygon))
    if not geoms:
        raise Exception("RC2: δεν υπάρχουν τελικά πολύγωνα για εξαγωγή DXF.")

    rings = _dxf_canonicalize_partition_rings(
        geoms, pst_layer, DGM_DXF_VERTEX_MERGE_TOLERANCE
    )

    # RC9: Το edge projection του FIX46 μπορεί να αποκαλύψει ότι ένα
    # αριθμητικά ενιαίο source υπόλοιπο αποτελεί στην πραγματικότητα δύο
    # ασύνδετα τελικά τμήματα όταν οι οριακές κορυφές τοποθετηθούν ακριβώς
    # πάνω στην αυθεντική πλευρά PST_KAEK. Ο RC8 έλεγχε πρόωρα τον προσωρινό
    # αναδιπλωμένο δακτύλιο και σταματούσε πριν χρησιμοποιηθούν οι ήδη
    # υλοποιημένες FIX49/FIX55. Ανακατασκευάζουμε τη διαμέριση μόνο στις
    # σειριοποιημένες DXF συντεταγμένες, επισκευάζουμε τους δακτυλίους και
    # επαναλαμβάνουμε το de-overlap. Τα source layers και οι πίνακες μένουν
    # απολύτως ανέπαφα.
    rings, _ = _dxf_postsnap_deoverlap(rings, pst_layer)
    rings = _dxf_repair_serialized_rings(rings)
    rings, _ = _dxf_postsnap_deoverlap(rings, pst_layer)
    log(f"RC9 POST-SNAP normalized rings ready: {len(rings)}")

    # Καθαρίζουμε μόνο αριθμητική αναδίπλωση πάνω στην ίδια ευθεία. Δεν
    # μεταβάλλουμε ή ανακατασκευάζουμε κανένα άλλο όριο.
    clean_rings = []
    for ring in rings:
        clean = _dxf_remove_consecutive_only(
            [QgsPointXY(point) for point in ring],
            DGM_DXF_SERIALIZED_CONSECUTIVE_TOLERANCE,
        )
        changed = True
        while changed and len(clean) >= 3:
            changed = False
            n_clean = len(clean)
            for idx in range(n_clean):
                a = clean[(idx - 1) % n_clean]
                b = clean[idx]
                c = clean[(idx + 1) % n_clean]
                acx = float(c.x()) - float(a.x())
                acy = float(c.y()) - float(a.y())
                ac_len = (acx * acx + acy * acy) ** 0.5
                if ac_len <= 1e-15:
                    clean.pop(idx)
                    changed = True
                    break
                distance = abs(
                    acx * (float(b.y()) - float(a.y()))
                    - acy * (float(b.x()) - float(a.x()))
                ) / ac_len
                outside = (
                    (float(b.x()) - float(a.x()))
                    * (float(b.x()) - float(c.x()))
                    + (float(b.y()) - float(a.y()))
                    * (float(b.y()) - float(c.y()))
                ) > 0.0
                if distance <= 0.000001 and outside:
                    clean.pop(idx)
                    changed = True
                    break
        clean_area = _dxf_ring_area(clean)
        if len(clean) < 3 or clean_area <= AREA_EPS:
            # RC3: μόνο αριθμητικό κατάλοιπο έως AREA_EPS παραλείπεται.
            # Ο αμέσως επόμενος καθολικός έλεγχος κάλυψης θα διακόψει την
            # εξαγωγή αν η παράλειψη δημιουργεί πραγματικό κενό.
            log(
                f"RC3 skipped numerical degenerate ring: "
                f"vertices={len(clean)} area={clean_area:.12f} m²"
            )
            continue
        line = QgsGeometry.fromPolylineXY(clean + [QgsPointXY(clean[0])])
        try:
            is_simple = bool(line.isSimple())
        except Exception:
            is_simple = False
        if not is_simple:
            raise Exception(
                "RC2: αυτοτομή/αναδίπλωση σε πραγματικό τελικό όριο. "
                "Η εξαγωγή σταμάτησε χωρίς DXF."
            )
        clean_rings.append(clean)
    rings = clean_rings

    # Ελέγχουμε ακριβώς τους ίδιους δακτυλίους που θα γραφτούν.
    check_geoms = []
    for pts in rings:
        closed = list(pts)
        if closed and closed[0] != closed[-1]:
            closed.append(closed[0])
        raw = QgsGeometry.fromPolygonXY([closed])
        try:
            valid = bool(raw.isGeosValid())
        except Exception:
            valid = False
        if not valid:
            raise Exception(
                "RC2: μη έγκυρο τελικό πολύγωνο πριν από την εγγραφή DXF."
            )
        check_geoms.append(raw)

    max_overlap, total_overlap, _ = _dxf_check_pairwise_overlaps(
        check_geoms, "POST-SNAP"
    )

    pst_geoms = [
        _dxf_make_valid_polygon(f.geometry())
        for f in pst_layer.getFeatures()
        if f.geometry() and not f.geometry().isEmpty()
    ]
    pst_geoms = [g for g in pst_geoms if g]
    pst_parts = []
    for feature in pst_layer.getFeatures():
        for ring in _outer_rings_from_geometry(feature.geometry()):
            points = [
                QgsPointXY(float(_dxf_num(p.x())), float(_dxf_num(p.y())))
                for p in ring
            ]
            if points and points[0] != points[-1]:
                points.append(QgsPointXY(points[0]))
            polygon = QgsGeometry.fromPolygonXY([points])
            if polygon and not polygon.isEmpty():
                pst_parts.append(polygon)
    target = _dxf_make_valid_polygon(QgsGeometry.unaryUnion(pst_parts))
    mismatch_area = _dxf_check_partition_coverage(
        target, check_geoms, "POST-SNAP"
    )
    perimeter_distance = _dxf_check_exact_outer_perimeter(
        target, check_geoms, "POST-SNAP"
    )

    log(
        f"FIX45 POST-SNAP topology OK: polygons={len(check_geoms)} "
        f"overlap_max={max_overlap:.9f} "
        f"overlap_total={total_overlap:.9f} "
        f"mismatch={mismatch_area:.9f} "
        f"perimeter={perimeter_distance:.12f}"
    )

    count = 0
    for pts in rings:
        _dxf_write_lwpolyline(fp, "DGM_PROP_FINAL", pts, closed=True)
        count += 1
    return count



def _write_polygon_layer_to_dxf(
        fp, layer, dxf_layer_name, label_func=None, text_height=2.5,
        min_ring_area=0.0, vertex_merge_tolerance=0.0, label_layer=None):
    if not layer or not layer.isValid():
        return 0

    if dxf_layer_name == "PST_KAEK":
        for feature in layer.getFeatures():
            _require_supported_pst_geometry(feature.geometry(), _get_feature_kaek(feature))
    count = 0
    for f in layer.getFeatures():
        geom = f.geometry()
        if geom is None or geom.isEmpty():
            continue

        rings = _outer_rings_from_geometry(geom)
        for pts in rings:
            # FIX58: εδώ αφαιρούνται μόνο διαδοχικές σχεδόν ίδιες κορυφές.
            # Η παλαιά helper έψαχνε ολόκληρο τον δακτύλιο και μπορούσε να
            # αφαιρέσει νόμιμη μη διαδοχική κοινή κορυφή.
            clean_pts = _dxf_remove_consecutive_only(
                [QgsPointXY(p) for p in pts], vertex_merge_tolerance
            )
            ring_area = _dxf_ring_area(clean_pts)
            if len(clean_pts) < 3 or ring_area <= float(min_ring_area):
                if dxf_layer_name == "DGM_PROP_FINAL":
                    log(
                        f"FIX26 DGM ring skipped: vertices={len(clean_pts)} "
                        f"area={ring_area:.9f}"
                    )
                continue
            _dxf_write_lwpolyline(fp, dxf_layer_name, clean_pts, closed=True)
            count += 1

            # Ένα TEXT για κάθε κλειστό εξωτερικό δακτύλιο, ακόμη και όταν
            # ένα feature είναι multipart. Έτσι το DXF δεν μένει ποτέ με
            # περισσότερα πολύγωνα από ετικέτες.
            if label_func:
                try:
                    txt = label_func(f)
                except Exception:
                    txt = ""
                if txt:
                    ring_pts = list(clean_pts)
                    if ring_pts and ring_pts[0] != ring_pts[-1]:
                        ring_pts.append(ring_pts[0])
                    ring_geom = QgsGeometry.fromPolygonXY([ring_pts]) if ring_pts else geom
                    p = _label_point_from_geometry(ring_geom)
                    if p:
                        _dxf_write_text(fp, label_layer or dxf_layer_name, p.x(), p.y(), txt, height=text_height)

    return count


def _write_vertices_to_dxf(fp, vertices_layer, dxf_layer_name="KORYFES", text_height=2.5):
    if not vertices_layer or not vertices_layer.isValid():
        return 0

    count = 0
    canonical = "REG_ID" in vertices_layer.fields().names()
    seen = {}
    names = {}
    for f in vertices_layer.getFeatures():
        try:
            txt = str(f["TXT"])
            pt = f.geometry().asPoint()
            if canonical:
                key = (_dxf_num(pt.x()), _dxf_num(pt.y()))
                if key in seen:
                    if seen[key] != txt: raise ValueError("Conflicting canonical vertex")
                    continue
                if txt in names and names[txt] != key: raise ValueError("Canonical vertex reused at different position")
                seen[key] = txt
                names[txt] = key
            _dxf_write_text(fp, dxf_layer_name, pt.x(), pt.y(), txt, height=text_height)
            count += 1
        except Exception:
            if canonical: raise
            pass

    return count



def _dxf_find_text_entities_in_layers(dxf_path: Path, layer_names):
    """
    Επιστρέφει λίστα (layer, text) για TEXT entities που βρίσκονται σε
    απαγορευμένα layers. Απλός parser ASCII DXF: ψάχνει entity 0/TEXT και
    διαβάζει group code 8 (layer) και 1 (κείμενο) μέχρι την επόμενη entity.
    """
    forbidden = set(layer_names or [])
    if not forbidden:
        return []

    try:
        lines = dxf_path.read_text(encoding="cp1253", errors="replace").splitlines()
    except Exception:
        lines = dxf_path.read_text(encoding="utf-8", errors="replace").splitlines()

    hits = []
    i = 0
    n = len(lines)
    while i < n - 1:
        if lines[i].strip() == "0" and lines[i + 1].strip().upper() == "TEXT":
            j = i + 2
            layer = ""
            txt = ""
            while j < n - 1:
                code = lines[j].strip()
                val = lines[j + 1] if j + 1 < n else ""
                if code == "0":
                    break
                if code == "8":
                    layer = val.strip()
                elif code == "1":
                    txt = val.strip()
                j += 2
            if layer in forbidden:
                hits.append((layer, txt))
            i = j
        else:
            i += 1
    return hits


def _dxf_assert_no_text_in_layers(dxf_path: Path, layer_names):
    hits = _dxf_find_text_entities_in_layers(dxf_path, layer_names)
    if hits:
        sample = ", ".join([f"{lyr}:{txt}" for lyr, txt in hits[:10]])
        raise Exception(
            "Απαγορευμένα TEXT entities στο DXF layer: " + sample +
            (" ..." if len(hits) > 10 else "")
        )


def _dxf_entity_summary(dxf_path: Path):
    """Μετρά LWPOLYLINE/TEXT ανά layer και συλλέγει τις τιμές των TEXT."""
    try:
        lines = dxf_path.read_text(encoding="cp1253", errors="replace").splitlines()
    except Exception:
        lines = dxf_path.read_text(encoding="utf-8", errors="replace").splitlines()

    summary = {}
    i = 0
    n = len(lines)
    while i < n - 1:
        if lines[i].strip() == "0" and lines[i + 1].strip().upper() in ("LWPOLYLINE", "TEXT"):
            entity = lines[i + 1].strip().upper()
            j = i + 2
            layer = ""
            txt = ""
            while j < n - 1:
                code = lines[j].strip()
                val = lines[j + 1] if j + 1 < n else ""
                if code == "0":
                    break
                if code == "8":
                    layer = val.strip()
                elif entity == "TEXT" and code == "1":
                    txt = val.strip()
                j += 2
            item = summary.setdefault(layer, {"LWPOLYLINE": 0, "TEXT": 0, "TEXT_VALUES": []})
            item[entity] += 1
            if entity == "TEXT":
                item["TEXT_VALUES"].append(txt)
            i = j
        else:
            i += 1
    return summary


def _dxf_assert_polygon_text_pairing(dxf_path: Path, area_layer_name):
    summary = _dxf_entity_summary(dxf_path)
    # Ο πραγματικός έλεγχος της πλατφόρμας απορρίπτει TEXT στο AREA_A/AREA_D.
    # Ένα TEXT ανά πολύγωνο απαιτείται εδώ μόνο για το DBOUND_FOR.
    for layer_name in ("DBOUND_FOR",):
        item = summary.get(layer_name, {})
        polygons = int(item.get("LWPOLYLINE", 0))
        texts = int(item.get("TEXT", 0))
        if polygons < 1 or texts != polygons:
            raise Exception(
                f"Το {layer_name} έχει {polygons} κλειστά πολύγωνα αλλά {texts} TEXT. "
                "Απαιτείται ένα TEXT μέσα σε κάθε πολύγωνο."
            )

    area_item = summary.get(area_layer_name, {})
    area_polygons = int(area_item.get("LWPOLYLINE", 0))
    if area_polygons < 1:
        raise Exception(f"Το {area_layer_name} δεν περιέχει κλειστά πολύγωνα.")



def export_dxf_manual(dxf_path, parts_layer, work_one_layer, forest_final_layer, dgm_final_layer, vertices_layer, area_layer_name):
    # FIX30: δεν δηλώνονται άσχετα κενά layers. Ο ηλεκτρονικός έλεγχος τα
    # αναφέρει ως «χωρίς πληροφορία», ενώ οι τεχνικές προδιαγραφές ΔΓΜΔΥ
    # απαιτούν για την παρούσα περίπτωση μόνο τα layers του παρακάτω πίνακα.
    layer_names = [
        "DBOUND_FOR",
        "BOUND_UNIMPL",
        "PST_KAEK",
        "FOREST_FINAL",
        "TOPO_PROP",
        area_layer_name,
        "DGM_PROP_FINAL",
        "KORYFES",
        "AUX_AREA_LABELS",
    ]

    for feature in work_one_layer.getFeatures():
        _require_supported_pst_geometry(feature.geometry(), _get_feature_kaek(feature))
    if dxf_path.exists():
        try:
            dxf_path.unlink()
        except Exception:
            raise RuntimeError('RC20: Existing DXF output could not be removed; export stopped') from None

    _dxf_reset_handles()

    def label_morfh(f):
        names = _field_names(parts_layer)
        morfh = str(f[DASIKOS_CAT_FIELD]).strip() if DASIKOS_CAT_FIELD in names and f[DASIKOS_CAT_FIELD] not in (None, "") else ""
        # FIX20: στο DBOUND_FOR γράφεται μόνο ο χαρακτηρισμός του δασικού
        # πολυγώνου, π.χ. ΔΔ_0 ή ΧΧ_0, όχι DKAMK/κωδικός πολυγώνου.
        return f"{morfh}_{DXF_DBOUND_FOR_LABEL_SUFFIX}" if morfh else ""

    def label_kaek(f):
        names = _field_names(work_one_layer)
        if "KAEK" in names and f["KAEK"] not in (None, ""):
            return str(f["KAEK"])
        if "kaek" in names and f["kaek"] not in (None, ""):
            return str(f["kaek"])
        if "ΚΑΕΚ" in names and f["ΚΑΕΚ"] not in (None, ""):
            return str(f["ΚΑΕΚ"])
        return ""

    def label_area(f):
        names = _field_names(parts_layer)
        pid = str(f["PART_ID"]) if "PART_ID" in names and f["PART_ID"] not in (None, "") else ""
        if not pid:
            return area_layer_name
        return (PART_LABEL_PREFIX if area_layer_name == "AREA_A" else "Δ") + pid

    def label_dgm_final(f):
        names = _field_names(dgm_final_layer)
        if "LABEL" in names and f["LABEL"] not in (None, ""):
            return str(f["LABEL"])
        if "ROLE" in names and f["ROLE"] not in (None, ""):
            return str(f["ROLE"])
        return "DGM_PROP_FINAL"

    with dxf_path.open("w", encoding="cp1253", errors="replace", newline="\n") as fp:
        _dxf_w(fp, "0", "SECTION", "2", "HEADER")
        _dxf_w(fp, "9", "$ACADVER", "1", "AC1015")
        _dxf_w(fp, "9", "$DWGCODEPAGE", "3", "ANSI_1253")
        _dxf_w(fp, "9", "$INSUNITS", "70", "6")
        _dxf_w(fp, "9", "$HANDSEED", "5", "FFFF")
        _dxf_w(fp, "0", "ENDSEC")

        _dxf_write_layer_table(fp, layer_names)
        _dxf_write_blocks_section(fp)

        _dxf_w(fp, "0", "SECTION", "2", "ENTITIES")

        _write_polygon_layer_to_dxf(
            fp, parts_layer, "DBOUND_FOR", label_func=label_morfh,
            text_height=3.0,
            vertex_merge_tolerance=DGM_DXF_SOURCE_EXPORT_CONSECUTIVE_TOLERANCE
        )
        _write_polygon_layer_to_dxf(
            fp, parts_layer, "BOUND_UNIMPL", label_func=None,
            text_height=3.0,
            vertex_merge_tolerance=DGM_DXF_SOURCE_EXPORT_CONSECUTIVE_TOLERANCE
        )
        _write_polygon_layer_to_dxf(fp, work_one_layer, "PST_KAEK", label_func=label_kaek, text_height=3.0)
        _write_polygon_layer_to_dxf(fp, forest_final_layer, "FOREST_FINAL", label_func=None, text_height=3.0)
        _write_polygon_layer_to_dxf(fp, forest_final_layer, "TOPO_PROP", label_func=None, text_height=3.0)
        # FIX25: ο πραγματικός έλεγχος της πλατφόρμας απορρίπτει TEXT στα
        # AREA_A/AREA_D. Οι ετικέτες A/Δ διατηρούνται σε βοηθητικό layer, layout και πίνακες.
        _write_polygon_layer_to_dxf(
            fp,
            parts_layer,
            area_layer_name,
            label_func=label_area,
            label_layer=area_layer_name if DXF_WRITE_AREA_TEXT else "AUX_AREA_LABELS",
            text_height=3.0,
            vertex_merge_tolerance=DGM_DXF_SOURCE_EXPORT_CONSECUTIVE_TOLERANCE
        )
        # FIX28: εξαγωγή πραγματικής μη επικαλυπτόμενης διαμέρισης.
        # Δεν καθαρίζουμε/μετακινούμε κορυφές, ώστε το εξωτερικό όριο να
        # παραμένει απολύτως ίδιο με το PST_KAEK.
        _write_dgm_partition_to_dxf(fp, dgm_final_layer, work_one_layer)
        _write_vertices_to_dxf(fp, vertices_layer, "KORYFES", text_height=2.5)

        _dxf_w(fp, "0", "ENDSEC")
        _dxf_write_objects_section(fp)
        _dxf_w(fp, "0", "EOF")

    if not dxf_path.exists() or dxf_path.stat().st_size < 500:
        raise Exception("❌ Το DXF δεν γράφτηκε σωστά ή είναι άδειο.")

    # Ελάχιστος αυτοέλεγχος layer names στο DXF.
    try:
        raw = dxf_path.read_text(encoding="cp1253", errors="replace")
        missing = [ln for ln in layer_names if (("\n2\n" + ln + "\n") not in raw and ("\n8\n" + ln + "\n") not in raw)]
        if missing:
            raise Exception("Λείπουν DXF layers: " + ", ".join(missing))

        stripped = raw.rstrip()
        if not stripped.endswith("0\nEOF"):
            raise Exception("Το DXF δεν ολοκληρώνεται με 0/EOF.")

        summary = _dxf_entity_summary(dxf_path)
        required_polygon_layers = (
            "PST_KAEK", "TOPO_PROP", area_layer_name, "DGM_PROP_FINAL"
        )
        empty_required = [
            name for name in required_polygon_layers
            if int(summary.get(name, {}).get("LWPOLYLINE", 0)) < 1
        ]
        if empty_required:
            raise Exception(
                "Δεν υπάρχουν κλειστές πολυγραμμές στα απαιτούμενα layers: "
                + ", ".join(empty_required)
            )

        # FIX22: αυστηρός αυτοέλεγχος πριν ανέβει στην πλατφόρμα.
        _dxf_assert_no_text_in_layers(dxf_path, DXF_FORBID_TEXT_LAYERS)
        _dxf_assert_polygon_text_pairing(dxf_path, area_layer_name)
    except Exception as e:
        raise Exception("❌ DXF self-check failed: " + str(e))

    # Wizard 0.11.26: apply the original official DXF to the already checked entities.
    # The standalone RC20 script can still run independently if no wizard hook is supplied.
    template_hook = globals().get("DGMDY_OFFICIAL_DXF_HOOK")
    if template_hook is not None:
        styled = dxf_path.with_name(dxf_path.name + ".template")
        try:
            report = template_hook(dxf_path, styled)
            styled.replace(dxf_path)
            log("OFFICIAL DXF TEMPLATE OK: " + str(report))
        finally:
            if styled.exists():
                styled.unlink()
    return dxf_path



# ============================================================
# 7. MAIN
# ============================================================

try:
    reset_log()

    log("START")
    log("QGIS VERSION: " + str(Qgis.QGIS_VERSION))
    log("PROJECT: " + str(PROJECT.fileName()))
    log("ROOT_DIR: " + str(ROOT_DIR))
    log("CLAIMED_FORMS: " + ", ".join(CLAIMED_FORMS))
    log("DXF_AREA_LAYER_NAME: " + DXF_AREA_LAYER_NAME)
    log("NEW_KAEK_MODE: " + str(NEW_KAEK_MODE))
    log("MAX_SELECTED_KAEK: " + str(MAX_SELECTED_KAEK))
    log(
        "NUMERICAL INTERSECTION ARTIFACT LIMIT: area <= "
        f"{AREA_EPS:.2f} m²"
    )
    log(
        "ISOLATED CLAIM SLIVER RULE: area < "
        f"{ISOLATED_CLAIM_SLIVER_MAX_AREA_M2:.2f} m² AND no contact within "
        f"{ISOLATED_CLAIM_TOUCH_TOLERANCE_M:.3f} m"
    )
    log("PART_LABEL_PREFIX: " + PART_LABEL_PREFIX)
    log("VERTEX NUMBERING: CONTINUOUS PER OUTPUT TABLE/LAYER")
    log("CLAIMED_VERTEX_PREFIX: " + CLAIMED_VERTEX_PREFIX)
    log("CASE_SPECIFIC_PROJECT_LAYER_NAMES: " + str(CASE_SPECIFIC_PROJECT_LAYER_NAMES))
    log("CREATE_CASE_LAYOUTS: " + str(CREATE_CASE_LAYOUTS))
    log("LOCK_CASE_LAYOUT_MAP_LAYERS: " + str(LOCK_CASE_LAYOUT_MAP_LAYERS))
    log("APPLY_TEMPLATE_MAP_STYLES_TO_PROJECT: " + str(APPLY_TEMPLATE_MAP_STYLES_TO_PROJECT))
    log("PUBLISH_GPKG_LAYERS_TO_PROJECT: " + str(PUBLISH_GPKG_LAYERS_TO_PROJECT))
    log("EXPORT_SHP: " + str(EXPORT_SHP))

    # FIX59: κρατάμε τον χάρτη όπως είναι ΠΡΙΝ φορτωθούν τα νέα layers.
    _capture_canvas_state()

    work = find_layer(WORK_LAYER_HINTS)
    dasikos = find_layer(DASIKOS_LAYER_HINTS)

    log("WORK layer: " + work.name())
    log("DASIKOS layer: " + dasikos.name())

    require_epsg2100(work, "WORK_KAEK")
    require_epsg2100(dasikos, "DASIKOS_XARTIS")

    if DASIKOS_CAT_FIELD not in _field_names(dasikos):
        raise Exception(f"❌ Δεν υπάρχει πεδίο {DASIKOS_CAT_FIELD} στον δασικό χάρτη.")

    work_feats = get_work_features(work)
    for feature in work_feats:
        _require_supported_pst_geometry(feature.geometry(), _get_feature_kaek(feature))
    kaek_list = [_get_feature_kaek(f) for f in work_feats]
    kaek_group = _build_kaek_group_name(kaek_list)
    case_meta = _prompt_layout_case_metadata()
    kahy_code = _prompt_kahy()

    log("SELECTED KAEK COUNT: " + str(len(work_feats)))
    log("KAEKS: " + ", ".join(kaek_list))
    log("KAEK_GROUP: " + kaek_group)
    log("KAHY: " + (kahy_code or "[ΝΑ ΣΥΜΠΛΗΡΩΘΕΙ]"))
    log("AGOGI: " + (case_meta.get("agogi") or "[ΚΕΝΟ]"))
    log("NEA_AGOGI: " + (case_meta.get("nea_agogi") or "[ΚΕΝΟ]"))
    log("DIAGRAM_DATE: " + (case_meta.get("diagram_date") or "[ΚΕΝΟ]"))
    log('YP NAME SUFFIX: NOT MANAGED BY SCRIPT (manual rename only if needed)')

    work_dir = ensure_dir(WORK_BASE / f"KAEK_{kaek_group}")
    deliv_dir = ensure_dir(DELIV_BASE / f"KAEK_{kaek_group}")
    base_name = _next_submission_base_name(kaek_list, WORK_BASE, DELIV_BASE)
    version_dir = deliv_dir / base_name
    version_dir.mkdir(exist_ok=False)
    # Reservation marker makes even incomplete runs consume their version.
    (version_dir / (base_name + "_RUN.txt")).write_text("DRAFT — NOT CERTIFIED", encoding="utf-8")
    final_dir = ensure_dir(version_dir / "01_FINAL_SUBMISSION")
    tables_dir = ensure_dir(version_dir / "02_TABLES")
    checks_dir = ensure_dir(version_dir / "03_CHECKS")
    shp_dir = ensure_dir(checks_dir / "SHP")

    log("WORK_DIR: " + str(work_dir))
    log("DELIV_DIR: " + str(deliv_dir))
    log("BASE_NAME: " + base_name)
    log("FINAL_DIR: " + str(final_dir))
    log("TABLES_DIR: " + str(tables_dir))
    log("CHECKS_DIR: " + str(checks_dir))
    log("SHP_DIR: " + str(shp_dir))

    # Υπολογισμοί σε memory, αλλά τα τελικά layers θα γραφτούν σε GPKG.
    work_selected = make_work_selected_layer(work, work_feats, "WORK_SELECTED")

    parts_layer = build_claimed_parts_for_work_layer(dasikos, work_selected)
    _write_isolated_sliver_report(checks_dir)
    forest_final_layer = build_forest_final_layer(parts_layer, kaek_group)
    dgm_final_layer = build_dgm_prop_final_layer(work_selected, parts_layer, forest_final_layer, kaek_group)
    registry_hook = globals().get("DGMDY_VERTEX_REGISTRY_HOOK")
    vertex_nd = 6 if registry_hook else 3
    part_vertices = build_vertices_layer(parts_layer, OUT_VERTICES_LAYERNAME, nd=vertex_nd)
    kaek_vertices = build_kaek_vertices_layer(work_selected, kaek_group, nd=vertex_nd)
    initial_vertices_tbl = build_initial_vertices_table(work_selected, kaek_group, nd=vertex_nd)
    claimed_vertices_tbl = build_claimed_vertices_table(parts_layer, kaek_group, nd=vertex_nd)
    final_kaek_vertices_tbl = build_final_kaek_vertices_table(dgm_final_layer, kaek_group, nd=vertex_nd)
    new_kaek_vertices_tbl = build_new_kaek_vertices_table(dgm_final_layer, nd=vertex_nd)
    registry_outputs = []
    if registry_hook:
        import json
        registry_layer, vertex_map, vertex_report = registry_hook([
            ("original", initial_vertices_tbl), ("claim", claimed_vertices_tbl),
            ("new", new_kaek_vertices_tbl), ("final", final_kaek_vertices_tbl),
            ("claim_points", part_vertices), ("original_points", kaek_vertices)
        ], work_selected.crs().authid())
        registry_outputs = [(registry_layer,"DGMDY_VERTEX_REGISTRY"),(vertex_map,"DGMDY_VERTEX_MAP")]
        (checks_dir / "VERTEX_REGISTRY.json").write_text(json.dumps(vertex_report,ensure_ascii=False,indent=2),encoding="utf-8")
        log("VERTEX REGISTRY: " + str(vertex_report["unique_positions"]) + " positions; claim positions: " + str(vertex_report["claim_positions"]))
    parts_table = build_parts_table_layer(parts_layer, part_vertices, kaek_group)
    koryfes_ypod2 = build_koryfes_ypod2(kaek_vertices, part_vertices)
    area_balance_tbl = build_area_balance_layer(work_selected, parts_layer, dgm_final_layer, kaek_group)

    _log_layer_count(parts_layer, "FOREST_DD_IN_KAEK / claimed parts")
    _log_layer_count(part_vertices, "DGMDY_VERTICES_DD")
    _log_layer_count(claimed_vertices_tbl, "KORYFES_DIEKDIKOUMENON")
    _log_layer_count(initial_vertices_tbl, "KORYFES_ARXIKOU_KAEK")
    _log_layer_count(final_kaek_vertices_tbl, "KORYFES_TELIKOU_KAEK")
    _log_layer_count(new_kaek_vertices_tbl, "KORYFES_NEON_KAEK")
    _log_layer_count(area_balance_tbl, "DGMDY_AREA_BALANCE")

    output_layers = [
        (work_selected, "WORK_SELECTED"),
        (parts_layer, "FOREST_DD_IN_KAEK"),
        (forest_final_layer, "FOREST_FINAL_SRC"),
        (dgm_final_layer, "DGM_PROP_FINAL_SRC"),
        (part_vertices, "DGMDY_VERTICES_DD"),
        (kaek_vertices, f"KORYFES_KAEK_{kaek_group}"),
        (parts_table, "DGMDY_PARTS_CORRECTION"),
        (koryfes_ypod2, "KORYFES_YPOD2"),
        (initial_vertices_tbl, "KORYFES_ARXIKOU_KAEK"),
        (claimed_vertices_tbl, "KORYFES_DIEKDIKOUMENON"),
        (final_kaek_vertices_tbl, "KORYFES_TELIKOU_KAEK"),
        (new_kaek_vertices_tbl, "KORYFES_NEON_KAEK"),
        (area_balance_tbl, "DGMDY_AREA_BALANCE"),
    ]
    output_layers += registry_outputs
    output_layer_names = [name for _lyr, name in output_layers]
    project_layer_names_by_layer = {name: _case_layer_name(name, base_name) for name in output_layer_names}

    # FIX18: όταν δουλεύουμε με case-specific project layer names, ΔΕΝ μαζεύουμε
    # bindings από όλα τα υπάρχοντα layouts, γιατί αυτό θα άλλαζε και παλιά layouts.
    # Επανασύνδεση γίνεται μόνο στα νέα/τρέχοντα case layouts παρακάτω.
    if CASE_SPECIFIC_PROJECT_LAYER_NAMES:
        layout_bindings = []
    else:
        layout_bindings = collect_layout_table_bindings(output_layer_names) if RECONNECT_LAYOUT_TABLES_TO_GPKG else []

    # 1. Μόνιμο GPKG εργασίας: κύρια βάση για Project/Layout.
    if EXPORT_GPKG:
        tables_gpkg = work_dir / f"{base_name}{TABLES_GPKG_SUFFIX}"
        first = True
        for lyr, lname in output_layers:
            write_layer_to_gpkg(lyr, tables_gpkg, lname, overwrite_file=first)
            first = False
        log("TABLES GPKG OK: " + str(tables_gpkg))

        # GPKG ελέγχου στο PARADOTEA/03_CHECKS μόνο για τη βασική τομή.
        gpkg_path = checks_dir / OUT_GPKG_NAME
        write_layer_to_gpkg(parts_layer, gpkg_path, OUT_GPKG_LAYERNAME, overwrite_file=True)
        log("CHECK GPKG OK: " + str(gpkg_path))

        if PUBLISH_GPKG_LAYERS_TO_PROJECT and ADD_OUTPUT_LAYERS_TO_PROJECT:
            new_project_layers_by_base = replace_project_layers_with_gpkg(
                tables_gpkg,
                output_layer_names,
                layout_bindings=layout_bindings,
                project_names_by_layer=project_layer_names_by_layer,
                remove_existing_layers=True
            )
            if registry_outputs:
                _copy_style_and_labels(vertex_map,new_project_layers_by_base["DGMDY_VERTEX_MAP"])
                for bname,lyr in new_project_layers_by_base.items():
                    if bname.startswith(("KORYFES_","DGMDY_VERTICES_DD","DGMDY_VERTEX_REGISTRY")):
                        node=PROJECT.layerTreeRoot().findLayer(lyr.id())
                        if node:node.setItemVisibilityChecked(False)
            if CASE_SPECIFIC_PROJECT_LAYER_NAMES and CREATE_CASE_LAYOUTS:
                case_layouts = create_or_update_case_layouts(
                    base_name, new_project_layers_by_base, output_layer_names,
                    kaek_list=kaek_list, kahy=kahy_code, case_meta=case_meta
                )
                if case_layouts:
                    log("CASE LAYOUTS READY: " + ", ".join([l.name() for l in case_layouts]))
            try:
                guide = checks_dir / "EDITABLE_LAYOUTS_CREATED.txt"
                guide.write_text(
                    "Τα layouts της υπόθεσης δημιουργήθηκαν/ενημερώθηκαν μέσα στο QGIS και παραμένουν επεξεργάσιμα.\n"
                    "Δεν έγινε αυτόματη εξαγωγή PDF.\n\n"
                    "Layers υπόθεσης:\n"
                    + "\n".join([project_layer_names_by_layer.get(n, n) for n in output_layer_names])
                    + "\n\nLayouts υπόθεσης:\n"
                    + ("\n".join([l.name() for l in case_layouts]) if 'case_layouts' in locals() and case_layouts else "(δεν δημιουργήθηκαν αυτόματα - έλεγξε τα ονόματα TEMPLATE)")
                    + "\n\nΟδηγία: άνοιξε τα layouts από τον Layout Manager και κάνε χειροκίνητα Export as PDF όταν είσαι έτοιμος. Αν απαιτείται ΥΠ, πρόσθεσέ το μόνο χειροκίνητα στο τελικό όνομα· το script δεν ρωτά και δεν το προσθέτει.\n",
                    encoding="utf-8"
                )
            except Exception as e:
                log("⚠️ Δεν γράφτηκε EDITABLE_LAYOUTS_CREATED.txt: " + str(e))
            log("PROJECT LAYERS LOADED FROM PERSISTENT GPKG OK")
    else:
        # Fallback: παλιά συμπεριφορά με memory layers.
        if ADD_OUTPUT_LAYERS_TO_PROJECT:
            published_by_base = {}
            for lyr, lname in output_layers:
                pname = project_layer_names_by_layer.get(lname, lname)
                published_by_base[lname] = publish_layer_keep_layout_links(lyr, pname)
            if CASE_SPECIFIC_PROJECT_LAYER_NAMES and CREATE_CASE_LAYOUTS:
                case_layouts = create_or_update_case_layouts(
                    base_name, published_by_base, output_layer_names,
                    kaek_list=kaek_list, kahy=kahy_code, case_meta=case_meta
                )
                if case_layouts:
                    log("CASE LAYOUTS READY: " + ", ".join([l.name() for l in case_layouts]))
            log("PROJECT LAYERS PUBLISHED AS MEMORY FALLBACK")

    # 2. Βοηθητικά SHP σε CHECKS/SHP.
    if EXPORT_SHP:
        clean_shp_dir(shp_dir)
        for lyr, lname in output_layers:
            write_layer_to_shp(lyr, shp_dir, lname)
        log("SHP EXPORT FINISHED")

    # 3. CSV πίνακες για layout/έλεγχο/αντιγραφή.
    if EXPORT_CSV:
        clean_tables_dir_for_current_run(tables_dir)
        write_vertices_csv(part_vertices, tables_dir / OUT_VERTICES_CSV, close_ring=False)
        write_vertices_csv(kaek_vertices, tables_dir / f"{OUT_KAEK_VERTICES_CSV_PREFIX}{kaek_group}.csv", close_ring=False)
        write_parts_csv(parts_table, tables_dir / OUT_PARTS_TABLE_CSV)

        write_generic_csv(initial_vertices_tbl, tables_dir / OUT_INITIAL_KAEK_VERTICES_CSV)
        write_generic_csv(claimed_vertices_tbl, tables_dir / OUT_CLAIMED_VERTICES_CSV)
        write_generic_csv(final_kaek_vertices_tbl, tables_dir / OUT_FINAL_KAEK_VERTICES_CSV)
        write_generic_csv(new_kaek_vertices_tbl, tables_dir / OUT_NEW_KAEK_VERTICES_CSV)
        write_generic_csv(area_balance_tbl, tables_dir / OUT_AREA_BALANCE_CSV)
        if registry_outputs:
            write_generic_csv(registry_layer, tables_dir / "DGMDY_VERTEX_REGISTRY.csv")

        write_grouped_vertices_csv(initial_vertices_tbl, tables_dir, "KORYFES_ARXIKO_KAEK")
        write_grouped_vertices_csv(claimed_vertices_tbl, tables_dir, "KORYFES_TMHMA")
        write_grouped_vertices_csv(final_kaek_vertices_tbl, tables_dir, "KORYFES_TELIKO_KAEK")
        write_grouped_vertices_csv(new_kaek_vertices_tbl, tables_dir, "KORYFES_NEO_KAEK")

        log("CSV OK")

    # 4. DXF επίσημο παραδοτέο.
    if EXPORT_DXF:
        dxf_path = final_dir / f"{base_name}.dxf"
        partial_dxf_path = final_dir / f"{base_name}.partial"
        for stale in (partial_dxf_path, dxf_path):
            if stale.exists():
                try:
                    stale.unlink()
                except Exception:
                    raise RuntimeError('RC20: Stale DXF output could not be removed; export stopped') from None
        try:
            export_dxf_manual(
                dxf_path=partial_dxf_path,
                parts_layer=parts_layer,
                work_one_layer=work_selected,
                forest_final_layer=forest_final_layer,
                dgm_final_layer=dgm_final_layer,
                vertices_layer=part_vertices,
                area_layer_name=DXF_AREA_LAYER_NAME
            )
            if registry_hook:
                check_hook = globals().get("DGMDY_VERTEX_EXPORT_CHECK")
                if check_hook is None:raise ValueError("Missing vertex export check")
                vertex_report["export_check"] = check_hook(partial_dxf_path,vertex_report)
                (checks_dir / "VERTEX_REGISTRY.json").write_text(json.dumps(vertex_report,ensure_ascii=False,indent=2),encoding="utf-8")
            partial_dxf_path.replace(dxf_path)
        except Exception:
            for failed in (partial_dxf_path, dxf_path):
                if failed.exists():
                    try:
                        failed.unlink()
                    except Exception:
                        _RC20_SECURITY_LOG.warning('RC20: Failed DXF cleanup incomplete; original failure is re-raised')
            raise
        log("DXF OK: " + str(dxf_path))

        note_path = checks_dir / "PDF_NAME_TO_CREATE.txt"
        note_path.write_text(
            "Το PDF των υποδειγμάτων που θα εξαχθεί χειροκίνητα πρέπει να ονομαστεί:\n"
            + f"{base_name}.pdf\n\n"
            + "και να τοποθετηθεί στον φάκελο:\n"
            + str(final_dir) + "\n",
            encoding="utf-8"
        )
        log("PDF naming note: " + str(note_path))

    # 5. KML, μόνο αν ενεργοποιηθεί.
    if EXPORT_KML:
        try:
            kml_path = checks_dir / f"{base_name}.kml"
            write_layer_to_kml(forest_final_layer, kml_path)
            log("KML OK: " + str(kml_path))
        except Exception as e:
            log("⚠️ KML failed: " + str(e))

    if EXPORT_PDF:
        log("PDF export is disabled in this stable core version.")

    log("ΣΥΝΟΨΗ ΠΑΡΑΓΩΓΩΝ")
    log("FINAL_SUBMISSION: " + str(final_dir))
    for f in sorted([p for p in final_dir.iterdir() if p.is_file()]):
        log("  • " + f.name)
    log("TABLES: " + str(tables_dir))
    for f in sorted([p for p in tables_dir.iterdir() if p.is_file()]):
        log("  • " + f.name)
    log("CHECKS: " + str(checks_dir))
    for f in sorted([p for p in checks_dir.iterdir() if p.is_file()]):
        log("  • " + f.name)
    log("SHP: " + str(shp_dir))
    for f in sorted([p for p in shp_dir.iterdir() if p.is_file()]):
        log("  • " + f.name)

    log("✅ ΤΕΛΟΣ")

except Exception as e:
    log("❌ PYTHON ERROR: " + str(e))
    log(traceback.format_exc())
    raise
