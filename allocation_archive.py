"""Resolve the auxiliary files needed by an archived QGIS project."""
import json
from pathlib import Path
import re

from .case_archive import digest


def rc20_table_sources(gpkg, base_dxf):
    """Find CSV output next to the geometry version, with the old fallback."""
    fallback = Path(gpkg).parent.parent
    version_dir = fallback
    origin = {'table_folder': str(fallback/'02_TABLES')}
    if base_dxf is not None:
        base_dxf = Path(base_dxf)
        candidate = base_dxf.parent.parent
        if (base_dxf.parent.name == '01_FINAL_SUBMISSION'
                and candidate.name.casefold() == base_dxf.stem.casefold()
                and (candidate/'02_TABLES').is_dir()):
            version_dir = candidate
            origin = {'base_version': base_dxf.stem, 'base_dxf_sha256': digest(base_dxf),
                      'table_folder': str(candidate/'02_TABLES')}
    sources = {p.name:p for p in sorted((version_dir/'02_TABLES').iterdir())
               if p.is_file() and p.suffix.lower()=='.csv'} if (version_dir/'02_TABLES').is_dir() else {}
    registry = version_dir/'03_CHECKS'/'VERTEX_REGISTRY.json'
    if registry.is_file():
        sources[registry.name] = registry
    return sources,origin


def allocation_archive_sources(root, case, code, project, selected_layouts=()):
    """Collect active allocation evidence; foreign layers are never copied.

    In a multi-case working project only the chosen layouts may establish
    dependencies. A foreign layer used by a chosen map or legend is still an error.
    If no layouts were selected, keep the original strict project-wide checks.
    """
    logs = (Path(root)/'10_app_logs'/'cases'/case).resolve()
    run_pattern = re.compile(r'(d[0-9]{6}(?:_n[0-9]{2}|_)v[0-9]{3})_allocation_[0-9a-f]{32}',re.I)
    latest = logs/(code+'_allocation.json')
    current = json.loads(latest.read_text(encoding='utf-8')) if latest.is_file() else None
    runs = set()
    if current is not None:
        if current['version'].lower() != code.lower():
            raise ValueError('Η τρέχουσα αναφορά ΕΞ δεν συμφωνεί με τον κωδικό αρχειοθέτησης.')
        runs.add(current['auxiliary'])
    scoped = bool(selected_layouts)
    relevant_ids = set()
    if scoped:
        from qgis.core import QgsLayoutItemMap, QgsLayoutItemLegend
        for layout in selected_layouts:
            for item in layout.items():
                if isinstance(item, QgsLayoutItemMap):
                    relevant_ids.update(layer.id() for layer in item.layers() if layer is not None)
                elif isinstance(item, QgsLayoutItemLegend):
                    relevant_ids.update(node.layerId() for node in item.model().rootGroup().findLayers())
    for layout in (selected_layouts if scoped else project.layoutManager().layouts()):
        if layout.customProperty('dgmdy_case','') == case:
            run = layout.customProperty('dgmdy_allocation','')
            if run:
                runs.add(str(run))
    layer_runs = set()
    for layer in project.mapLayers().values():
        path = Path(layer.source().split('|',1)[0])
        if path.name.lower() != 'dgmdy_exairetea.gpkg':
            continue
        if scoped and layer.id() not in relevant_ids:
            continue
        path = path.resolve()
        if path.parent.parent != logs:
            raise ValueError('Βρέθηκε βοηθητικό επίπεδο ΕΞ εκτός του φακέλου της ενεργής υπόθεσης.')
        if not layer.isValid() or (layer.isEditable() and layer.isModified()):
            raise ValueError('Ελέγξτε την εγκυρότητα και τις εκκρεμείς επεξεργασίες του επιπέδου ΕΞ.')
        layer_runs.add(path.parent.name)
    sources = {}
    for run in sorted(runs | layer_runs):
        match = run_pattern.fullmatch(run)
        folder = logs/run
        if not match or folder.resolve().parent != logs:
            raise ValueError('Μη αναγνωρίσιμος φάκελος βοηθητικών ΕΞ.')
        report_path = folder/'allocation.json'
        # The first implementation kept only the latest report at case level.
        if not report_path.is_file() and current is not None and current['auxiliary'] == run:
            report_path = latest
        if not report_path.is_file():
            raise ValueError('Λείπει η αναφορά κατανομής για την εκτέλεση ΕΞ '+run)
        report = json.loads(report_path.read_text(encoding='utf-8'))
        if report['auxiliary'] != run or report['version'].lower() != match[1].lower():
            raise ValueError('Η αναφορά ΕΞ διαφέρει από την έκδοση ή την εκτέλεση.')
        sources[run+'.json'] = report_path
        sources[run+'_KORYFES_EXAIRETEON_TMHMATON.csv'] = folder/'KORYFES_EXAIRETEON_TMHMATON.csv'
        confirmed = any(gap['confirmed'] for row in report['parcels'].values() for gap in row['gaps'].values())
        if confirmed or run in layer_runs:
            sources[run+'_DGMDY_EXAIRETEA.gpkg'] = folder/'DGMDY_EXAIRETEA.gpkg'
    return sources
