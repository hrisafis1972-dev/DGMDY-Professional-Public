## 0.11.65 - 2026-12-20

- Central bounded XML parsing and validated streams; targeted line-level justifications only.
- Replace silent exception handlers with explicit diagnostics or fail-closed errors; no tolerance changes.
- Local Bandit and Detect Secrets checks completed; five targeted XML exceptions remain. Windows QGIS 3.44.15 functional test completed and test DXF accepted by the Hellenic Cadastre. Official QGIS repository security review pending.

## 0.11.64 - 2026-12-20

- Use fixed SQL queries for supported KAEK fields.
- Validate staged QPT XML before parsing; existing archive stream validation retained.
- No geometry or layout changes.

## 0.11.63 — 2026-12-20

- Correct cumulative overlap; use multiplicity minus union as in independent validator, retain tolerances.
- Reject holes and actual multi-part source parcels before DXF generation; single-part MultiPolygon storage supported.
- Canonical KAEK field in temporary working copy only.
- Bind internal DXF report to file SHA-256 and prevent completion on FAIL or stale/missing check.
- Preserve all layouts, declaration, ODT and previous files.

## 0.11.62 — 2026-12-20

- Full KAEK-group identity for new central archives; verify existing manifests before reusing a historic group.
- Reject ambiguous/invalid case codes without normalization; atomic wizard state and no false completion on save failure.
- Require manifest identities, mandatory deliverables, roles and hashes; validate active version and complete KAEK group on completion.
- Fail closed on null/error/non-finite DXF geometry measurements; existing tolerances unchanged. Allocate official versions across the whole local export tree.
- Do not redistribute original Table A DXF; import verified original locally. Clear two path metadata values only in generated DXFs and derivatives.
- Retain 0.11.61 templates, declaration, ODT, maps and original records; updated manual.

# 0.11.61 — 19/12/2026
- Διόρθωση Βήματος 07: επιλεγμένες χαρτοσυνθέσεις και τα σχετικά ΕΞ της ενεργής υπόθεσης. Άσχετα βοηθητικά ΕΞ δεν αντιγράφονται· ξένα ΕΞ που χρησιμοποιούνται από επιλεγμένο χάρτη ή υπόμνημα συνεχίζουν να εμποδίζουν την αρχειοθέτηση.
- Το αρχειοθετημένο αντίγραφο QGZ διατηρεί τις επιλεγμένες χαρτοσυνθέσεις, χωρίς άσχετα ΕΞ. Το έργο εργασίας, παλαιές χαρτοσυνθέσεις και πηγαία αρχεία παραμένουν ανέπαφα. Οι λοιπές εξωτερικές εξαρτήσεις συνεχίζουν να αναφέρονται στο manifest.
- Συνθετική δοκιμή με δύο υποθέσεις, πραγματικά GeoPackage / QGIS Layouts, απόρριψη ξένων εξαρτήσεων χάρτη και υπομνήματος και επανάνοιγμα QGZ: PASS. Εκκρεμεί επανέλεγχος Βήματος 07 σε Windows/QGIS 3.44.
- Ιστορικές δοκιμές regression_b06_b07 και regression_task07cd: ίδια αστοχία προσδοκιών κειμένου προσχεδίου και απόστασης διαγράμμισης αντίστοιχα τόσο στην 0.11.60 όσο και στην 0.11.61· δεν τροποποιήθηκαν.
- Αμετάβλητα: RC20, DXF, γεωμετρίες, υπολογισμοί, πρότυπα, δήλωση συντάκτη και διαβιβαστικό. Ενημέρωση εγχειριδίου 0.11.61.

# 0.11.60 — 19/12/2026
Πακέτο εγκατάστασης και υποψήφια προς δημοσίευση έκδοση της ροής TASK08, όχι πιστοποίηση ή ήδη δημοσιευμένη έκδοση.
- Ροή προετοιμασίας ολοκληρωμένων Υποδειγμάτων 1 και 2, DXF και ODT με ΚΑΗΥ, χωρίς απαίτηση ΑΗΥ ή τελικής υποβολής.
- Αυθεντική διατύπωση δήλωσης συντάκτη και υπηρεσιακού διαβιβαστικού· δυναμική ενημέρωση των στοιχείων υπόθεσης.
- Απλοποιημένο Βήμα 06, προαιρετικές τεχνικές ενέργειες και ρυθμίσεις, κοινός συμβολισμός 12 κατηγοριών, χάρτες εντοπισμού, δυναμικοί πίνακες και συγκεντρωτική αρχειοθέτηση.
- Βάση: DGMDY_TASK08_ORIGINAL_TEXTS_TEST.zip. Μόνη αλλαγή στον Python κώδικα: αριθμός έκδοσης. Πυρήνας RC20, έλεγχοι DXF, δεδομένα, γεωμετρίες, υπολογισμοί και πρότυπα διατηρούνται.
- Έλεγχοι αυθεντικού κειμένου ODT: PASS. Απαιτείται έλεγχος του παραγόμενου εγγράφου στον Writer πριν από χρήση. Η σήμανση experimental διατηρείται.

- Νέο εικονογραφημένο ελληνικό εγχειρίδιο 0.11.60 (18 σελίδες) με στιγμιότυπα των επτά βημάτων από τον πραγματικό κώδικα σε απομονωμένη συνεδρία, επικαιροποιημένο README και γρήγορη εκκίνηση.
- Δοκιμές σε QGIS 3.40.6: PASS για την προετοιμασία Α1/Α2 με ΚΑΗΥ, εξαγωγή PDF/αρχειοθέτηση, ανανέωση υπομνήματος, αμετάβλητο ODT και επτά βήματα/45 ενέργειες. Δεν αποτελεί επαλήθευση παραγωγής RC20 σε QGIS 3.44.

## Ιστορικό προηγούμενων εκδόσεων

# 0.11.41 TEST — 09/12/2026
Τοπική υποψήφια έκδοση, όχι εγκεκριμένη ούτε πιστοποιημένη για υποβολή.
Βάση: τοπικό πακέτο 0.11.40, SHA256 9a46a7e51de990bd013480a9d4e9080d1cf461f245d559f530f105a103d813c1. Τα τρία σχετικά αρχεία συμφωνούν με το δημόσιο αποθετήριο 0.11.40 και ο οδηγός διέφερε μόνο στον τίτλο έκδοσης.
- Πλήρες κείμενο δήλωσης σε προσχέδιο με ρητές εκκρεμότητες, στοιχεία υπόθεσης και υπογραφής. Ο υφιστάμενος μηχανισμός τελικής δήλωσης διατηρείται.
- ODT: διάκριση προσχεδίου/επιβεβαιωμένης υποβολής, διόρθωση διαστήματος και κενής πρότασης αγωγής. Το αρχικό ODT διατηρείται.
- Διακριτά μηνύματα ελλείψεων αρχείων, αποθήκευση/κλείσιμο προσχεδίου, σύνοψη μητρώου.
- Απόκρυψη μηδενικών μη επιβεβαιώσιμων εγγραφών μόνο στην προβολή. Τα μικρά θετικά εμβαδά δεν αποκλείονται χωρίς τεκμηριωμένο κριτήριο.
- RC20, DXF, γεωμετρίες, πίνακες, αυθεντικά QPT και πρότυπο ODT ανέπαφα.
Έλεγχοι: Python compileall PASS. QPT XML με τρία ΚΑΕΚ PASS (QGIS 3.40.6). Παραγωγή ODT προσχεδίου και υποβληθείσας υπόθεσης με δοκιμαστικές τιμές PASS (XML).
Εκκρεμούν: οπτικός έλεγχος PDF/QPT για πλήρη δήλωση και ODT έναντι του υπηρεσιακού PDF, επαλήθευση σε Windows/QGIS 3.44.15, έλεγχος ασφαλείας πριν από δημοσίευση, διερεύνηση AREA_A/TEXT χωρίς αλλαγή ελεγκτή ή DXF, αξιολόγηση μικρών θετικών εμβαδών και γραμματικής πτώσης μέσω καταχώρισης. Το ενσωματωμένο εγχειρίδιο 0.11.41 και ο συνοπτικός οδηγός έχουν επικαιροποιηθεί· τα παλαιότερα στιγμιότυπα παραμένουν ιστορικά. Δεν έγινε δημοσίευση.


# Changelog

DGMDY Professional — General Edition

This changelog records changes documented in the supplied release notes. Dates refer to the documented test build, not a public release. The entries do not constitute certification or independent source-code verification.

## [0.11.40] — Experimental publication candidate

- Added reviewed Detect Secrets baseline for four verified non-secret identifiers/checksums (QGIS issue #512).
- Functional Python code and templates unchanged from 0.11.39. Bandit findings remain subject to the official upload review; no rule disabled in this package.
- Illustrated manual updated to 0.11.40; historical acceptance evidence preserved.

## [0.11.39] — Local experimental test candidate

- Load the bundled RC20 through Python's module loader only after verifying the exact source bytes against the release SHA-256. Keep a fresh module and the three existing wizard hooks on each run.
- Preserve the DXF payload comparison in optimized Python and use fixed read-only SQLite queries.
- Prevalidate variable SVG, QPT and QGS XML before the existing readers process it.

## [0.11.38] — Distribution candidate

- Include the final 33-page manual and bilingual README. Functional files are identical to the accepted FINAL_TEST_COMPLETE build.

- Bundle the approved T28 ODT, the public-domain emblem SVG and the unchanged official Table A DXF. Provision missing resources through the existing workspace setup and retain existing copies.

- Decouple standard layout generation, KYROSH production and case archiving from the recorded submission status. Keep version identity checks and all existing technical findings.
- Generate the approved T28 ODT from actual case values without requesting submission evidence. Archive the available same-version deliverables, and record workflow completion after the user's manual review.

- Consolidate workspace provisioning and local service resources. Keep separate case records and reusable service defaults.
- Include confirmed KYROSH in the first RC20 export through the existing template hook. Create a new numbered DXF for a confirmed change and refresh the active validation report.
- Diagnose numerical instability in candidate exclusion polygons while preserving geometries for review.
- Wrap Template 1 identifiers in rows of ten. Preserve RC20 geometry, registry records and the seven-column correction table.
- Generate an editable T28 transmittal with blank fields when information is missing. No KAHY, submission date or supporting evidence is required.
- Include the independently associated check PDF and RC20 table provenance in the archive. Reconnect archived QPT files by exact project layer identifiers after opening their QGZ.
- Handle long Windows archive filenames without abbreviating the recorded names. Recognize equivalent Windows path spellings when loading the saved exclusion analysis.
- Try both the original and a wider table placement search for short overflowing plans, retaining the best valid result with the original summary positions and table order.
- Update the illustrated Greek manual and track verification against T01–T37.

## [0.11.37] — Experimental

- Track the active DXF by version, path and SHA-256, with separate KYROSH production and diagnostics.
- Preserve the approved tables and vertex registry. Improve headings, table wrapping and confirmed exclusion labels.
- Improve case-local ODT defaults. Embed the emblem in new archived QGZ projects and verify final archives against their manifests.

## [0.11.35–0.11.36] — Private test builds

- Validate the cadastral source structure on load and the selected identifiers during case validation.
- Add separate KYROSH diagnostics, horizontal forest-form tables and separate diagnostics.
- Archive confirmed exclusions with their supporting files.

## [0.11.33] — 2026-11-27 (Experimental / test build)

Target: QGIS 3.44.x (3.44.15).

### Changed

- Templates 1 and 2: preserve the position and dimensions of the QPT map item and adapt its initial extent to the actual rectangular map frame.
- Template 2: display X/Y coordinates to three decimal places and areas to two decimal places. Preserve the numerical precision of source data, CSV files, the registry and DXF files.
- Preserve the order of coordinate tables and their continuations without redesigning the overall template layout.
- Parcel correction table: reduce the Description column width from 180 to 160 mm, with text wrapping and fallback to the original width if a row cannot fit within the sheet height. Preserve all seven columns, headings and contents.
- Geometry modification / area balance table: use the agreed structure per original cadastral parcel identifier (KAEK), including sections, proposed new parcels and remaining areas. Calculate totals from primary values without arbitrary rounding adjustments.
- Add the label “Compiler / Authorized user” below the A2 declaration (Greek interface: “Ο Συντάξας/ Εξουσιοδοτημένος χρήστης”).
- Step 2: replace the fixed count of 163,986 with the actual WORK_KAEK feature count and clarify the message concerning the internal DASIKOS_XARTIS_2026 layer.
- Step 4: check DKA or DKAMK and the 15-digit format for intersecting forest polygons, in line with the existing ODT requirement. Explicitly distinguish bounding-box (BBOX) results from actual intersections.
- Resume from existing RC20 results: if WORK_SELECTED is not recognized, explicitly select the appropriate `*_TABLES.gpkg` in `05_exports`. Check KAEK identifiers, version code and duplicate sources before recovery. Do not rerun RC20 or modify the GeoPackage.
- Attempt to save new layouts automatically only to the matching wizard-generated project in `01_project/wizard_projects`. Require manual saving for other projects. Visual inspection remains mandatory.

### Preserved functionality

According to the release notes, RC20, computational modules, DXF, vertices, CSV files, original QPT files, logo, economic symbology, the ODT template/code/workflow, `case_archive.py` and the PARADOTEA deliverable collection workflow remain unchanged. No change to the transmittal document, recipient or electronic-submission wording is documented.

### Installation and data requirements

- Retain the `DGMDY_Geniki` plugin identifier/folder and existing settings. ZIP installation upgrades the general edition 0.11.32, not the separate 0.11.31 reference plugin.
- Back up the existing plugin and QGIS project before upgrading. Install from ZIP using the QGIS Plugin Manager; extraction is not required for installation.
- Existing DGMDY_PORTABLE data are not replaced by the upgrade.
- Required inputs: `02_data/WORK_KAEK*.gpkg` (text KAEK field, EPSG:2100) and `02_data/DASIKOS_XARTIS.gpkg` with internal layer `DASIKOS_XARTIS_2026`, `KATHGORDX` and genuine DKA or DKAMK values.
- Synthetic identifiers are for testing only, never for actual submissions. A 15-digit format alone does not establish authenticity.

### Validation status

- Release notes report Python, source, layout and archiving tests.
- QGIS 3.44.15 was unavailable in the development environment for a full RC20 run, PDF generation and GUI-based recovery verification.
- This is an experimental test candidate, not a certified or publicly release-ready package. Actual inspection of all deliverables and resolution of outstanding DXF issues are required before operational use or submission.

### Publication preparation (2026-11-28)

- English `description` and `about` fields prepared in the publication copy of `metadata.txt`; the original test package is to remain intact.
- Contact and GitHub homepage, repository and issue tracker metadata added during publication preparation.
- This changelog is documentation only. No plugin functionality is changed by its creation.
- Public distribution remains pending rights clearance, licensing, security review and final validation.

## [0.11.32] — Experimental / general edition (date not specified in release notes)

Target: QGIS 3.44.x. The underlying baseline was tested on QGIS 3.44.15; the general edition still required functional testing before public distribution.

### General-edition changes and documented behavior

- Separate plugin identifier and settings from 0.11.31; a separate DGMDY_PORTABLE folder is recommended for each general-edition installation.
- Step 1: install supporting files without overwriting existing files.
- Step 2: use local cadastral and forest datasets in the Greek Grid (EPSG:2100), including `WORK_KAEK*.gpkg` (text KAEK field, one polygon layer) and `DASIKOS_XARTIS.gpkg`. The release notes state that previous case datasets are not included.
- Step 6: configurable inspection authority, directorate, department, office location, compiler, signatories and case details. Obtain KAEK identifiers from the active case. Configure additional ODT fields, including recipient, contact details, municipality and place name. Preserve official roles; entering a name does not constitute a digital signature.
- Step 7: generate the consolidated deliverable inside the selected `DGMDY_PORTABLE/05_exports/PARADOTEA`, rather than a fixed E: drive path.
- Remove hard-coded personal details from the previously disabled compiler-declaration code. Preserve geospatial algorithms and computational modules for DXF, checks, vertices, cartographic symbology and tables.

### Validation status

- Release notes report Python syntax checks, A1/A2 and ODT XML variable checks using two hypothetical authorities and cases with 1, 3 or 20 KAEK identifiers, with and without supervisors, and conversion of one test ODT to PDF using LibreOffice.
- No new RC20 run or full QGIS execution of 0.11.32 was performed according to its release notes.
- Technical, geometric and visual inspection of all deliverables and adherence to official electronic-submission instructions remained required.

## [0.11.31] — Reference baseline

The supplied 0.11.33 release notes identify 0.11.31 as the unchanged reference baseline and a separate plugin installation. Detailed release history and release date are not available in the supplied documents.

## Συμπληρωματική συμφωνημένη παρέμβαση
- Μία κεντρική ένδειξη προσχεδίου στον Α2· οι υπόλοιπες ενδείξεις αντικαταστάθηκαν από πληροφορία εκκρεμούς υπογραφής/επιβεβαίωσης.
- Κατάλογος επιπέδων χωρίς διαγνωστικές επισημάνσεις. Οι αναφορές DXF παραμένουν ανέπαφες.
- Έλεγχοι QPT XML και υπομνήματος PASS στο QGIS 3.40.6. Εκκρεμεί οπτική δοκιμή 3.44.15.

- Αναθεώρηση της δοκιμής 0.11.41: τρεις εκκρεμότητες ODT σε έντονο κόκκινο, μόνο στο προσχέδιο. Αυθεντικό πρότυπο και μορφοποίηση μεταβλητών ανέπαφα. Έλεγχος XML προσχεδίου/επιβεβαιωμένης υποβολής PASS· οπτικός έλεγχος Writer εκκρεμεί.

- Ανάκτηση: διακριτή ταυτότητα πηγής RC20 και ενεργού DXF, επαλήθευση μέσω υπάρχοντος μηχανισμού ACTIVE_DXF και ΚΑΕΚ. Δοκιμές αποδοχής/απόρριψης με συνθετικά αρχεία καταγραφής PASS. Εκκρεμεί επανέλεγχος πραγματικής ανάκτησης σε Windows.
