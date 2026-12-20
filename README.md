> Έκδοση 0.11.63 — δημόσια πειραματική έκδοση. Η αποδοχή συγκεκριμένου DXF δεν αποτελεί πιστοποίηση του προσθέτου.

# DGMDY Professional

## Λήψη έκδοσης 0.11.63

- [ZIP εγκατάστασης — έκδοση 0.11.63](DGMDY_Professional_0.11.63_PUBLIC.zip)
- [Τελικό εγχειρίδιο χρήσης (23 σελίδες, PDF)](docs/DGMDY_Manual_0.11.63_EL_User_Guide.pdf)

Χρησιμοποιήστε το συγκεκριμένο ZIP, χωρίς αποσυμπίεση, για εγκατάσταση μέσω QGIS. Ο πηγαίος κώδικας της έκδοσης 0.11.63 διατίθεται τόσο στο ZIP όσο και στα αρχεία του κλάδου main. Το ιστορικό των προηγούμενων εκδόσεων διατηρείται στο Git. Το ενημερωμένο εγχειρίδιο διατίθεται χωριστά και υπερισχύει του προγενέστερου PDF εντός του δοκιμασμένου ZIP. Δεν περιλαμβάνονται πρωτογενή υπηρεσιακά χωρικά δεδομένα ή φάκελοι πραγματικών υποθέσεων.

**SHA-256 ZIP:** `ce7e3e784bc5185745807bc2b4b67ca30f1a4a9d7c1d26a056f6f817704021e9`

Πειραματικό πρόσθετο QGIS για την προετοιμασία Διαγραμμάτων Γεωμετρικών Μεταβολών Δασικών Υπηρεσιών. Υποστηρίζει επιλογή ΚΑΕΚ, έλεγχο δασικής κατανομής, βασική και αριθμημένη παραγωγή DXF, δύο χαρτοσυνθέσεις, επεξεργάσιμο διαβιβαστικό ODT και αρχειοθέτηση υπόθεσης.

Στο QGIS 3.44 ανοίξτε **Πρόσθετα → Διαχείριση και εγκατάσταση προσθέτων**. Για διάθεση από το επίσημο αποθετήριο ενεργοποιήστε την εμφάνιση πειραματικών προσθέτων. Για τοπική εγκατάσταση χρησιμοποιήστε την επιλογή **Εγκατάσταση από ZIP** με το DGMDY_Professional_0.11.63_PUBLIC.zip. Η εφαρμογή προετοιμάζει PDF, DXF και ODT με ΚΑΗΥ προς υπηρεσιακή διεκπεραίωση, χωρίς σύνδεση με την τελική ηλεκτρονική υποβολή.

Χρησιμοποιήστε εγγράψιμο φάκελο και δεδομένα στα οποία έχετε εξουσιοδοτημένη πρόσβαση. Για ανάγνωση του διαβιβαστικού ODT χρειάζεται LibreOffice ή συμβατή εφαρμογή. Δείτε το [εικονογραφημένο εγχειρίδιο 0.11.63](docs/DGMDY_Manual_0.11.63_EL_User_Guide.pdf) και τον [συνοπτικό οδηγό](MANUAL_EL.md) και το [ιστορικό αλλαγών](CHANGELOG.md).

Το επίσημο DXF Πίνακα Α δεν διανέμεται. Πριν από την πρώτη εκτέλεση RC20, κατεβάστε το από το Ελληνικό Κτηματολόγιο και επιλέξτε το στο Βήμα 05. Το πρωτότυπο ελέγχεται με SHA-256 και διατηρείται αυτούσιο τοπικά.

Το προαιρετικό DGMDY_ADMIN_ELSTAT_2021.gpkg για χωρική αναγνώριση και χάρτη εντοπισμού δεν ενσωματώνεται. Δείτε τις προδιαγραφές πηγής στο εγχειρίδιο.

Το QGIS 3.44.15 είναι το συνιστώμενο περιβάλλον. Άλλες 3.44.x δεν έχουν επιβεβαιωθεί αυτοτελώς. Οι στοχευμένες δοκιμές σε 3.40.6 δεν τεκμηριώνουν πλήρη συμβατότητα.

Ο εσωτερικός προέλεγχος βοηθά στην τεχνική προετοιμασία. Η επαλήθευση των υποβληθέντων αρχείων και της ψηφιακής υπογραφής γίνεται από τις αρμόδιες υπηρεσίες.

## Δημιουργός και άδεια

© Νίκος Χρυσάφης, Πολιτικός Μηχανικός ΤΕ – Γεωγράφος, MSc GIS – Διεύθυνση Δασών Λέσβου. Ανεξάρτητη πρωτοβουλία του δημιουργού, χωρίς υπηρεσιακή εντολή ανάπτυξης. Δεν αποτελεί επίσημο λογισμικό του ΥΠΕΝ ή του Ελληνικού Κτηματολογίου.

`SPDX-License-Identifier: GPL-3.0-or-later` για τον πηγαίο κώδικα του οποίου τα δικαιώματα διάθεσης κατέχει ο δημιουργός, συμπεριλαμβανομένου του RC20. [Πλήρες κείμενο άδειας](LICENSE) · [Προέλευση και δικαιώματα ενσωματωμένων πόρων](THIRD_PARTY_NOTICES.md).

## Επικοινωνία και τεχνική υποστήριξη

DGMDY Professional · [dgmdyprofessional@gmail.com](mailto:dgmdyprofessional@gmail.com)

[Πηγαίος κώδικας και οδηγίες](https://github.com/hrisafis1972-dev/DGMDY-Professional-Public#readme) · [Αναφορές προβλημάτων](https://github.com/hrisafis1972-dev/DGMDY-Professional-Public/issues)

## English

DGMDY Professional is a free experimental QGIS plugin for preparing cadastral geometry modification diagrams for Greek Forest Services. It produces Templates 1 and 2, versioned DXF, an editable ODT and a case archive. Provide your forest map and cadastral parcels; the wizard provisions bundled original resources. Import the original Table A DXF locally in Step 05 before execution.

In QGIS 3.44 use **Plugins → Manage and Install Plugins → Install from ZIP** and select **DGMDY_Professional_0.11.63_PUBLIC.zip**. See the [illustrated Greek manual 0.11.63](docs/DGMDY_Manual_0.11.63_EL_User_Guide.pdf) and MANUAL_EL.md for the current workflow. The plugin prepares PDFs, DXF and ODT with a KAHY identifier for subsequent administrative handling, without requiring final portal submission or AHY. Use LibreOffice Writer to edit the ODT. Internal checks do not certify official acceptance. Signing and submission are separate user actions.

Developed independently by Nikos Chrysafis. Source code is under [GPL-3.0-or-later](LICENSE), original documentation under [CC BY 4.0](LICENSE-DOCS.md), subject to [third-party notices](THIRD_PARTY_NOTICES.md). [Support](mailto:dgmdyprofessional@gmail.com) · [Issue tracker](https://github.com/hrisafis1972-dev/DGMDY-Professional-Public/issues)


Η 0.11.61 διατήρησε την προετοιμασία της 0.11.60. Διορθώνεται μόνο η αρχειοθέτηση των βοηθητικών ΕΞ: οι επιλεγμένες χαρτοσυνθέσεις δεν μπορούν να χρησιμοποιούν ΕΞ ξένης υπόθεσης, ενώ τα άσχετα ΕΞ δεν αντιγράφονται στο νέο QGZ. Το έργο εργασίας και οι παλαιές χαρτοσυνθέσεις δεν τροποποιούνται.

**0.11.62 — σταθεροποίηση:** πλήρης ταυτότητα ΚΑΕΚ, αυστηροί κωδικοί υπόθεσης, ατομική αποθήκευση κατάστασης, έλεγχος πληρότητας manifest, ασφαλής αποτυχία μέτρησης και καθαρισμός δύο πεδίων διαδρομής στα νέα DXF. Η εγκεκριμένη δήλωση, τα πρότυπα και οι ανοχές παραμένουν ίδια.

**0.11.63:** Διορθώνεται η αθροιστική επικάλυψη. Γεωτεμάχια με οπές ή περισσότερα από ένα πολυγωνικά μέρη απορρίπτονται στον προέλεγχο, χωρίς αλλαγή της πηγής. Το πεδίο ΚΑΕΚ κανονικοποιείται μόνο στο αντίγραφο εργασίας. Για ολοκλήρωση απαιτείται εσωτερικός έλεγχος του ενεργού SHA-256 χωρίς FAIL.

