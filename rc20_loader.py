"""Load only the verified RC20 source bundled with this release."""
from hashlib import sha256
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


_ENGINE = Path(__file__).resolve().parent / 'engine' / 'DGM_SCRIPT_NX_QGIS344_COMPAT_TEST.py'
_EXPECTED_SHA256 = '2306bd2af36f675f0dfaf0348ae11ceb72092a773453a7e04e58e503734e6c26'


class _VerifiedSourceLoader(SourceFileLoader):
    def get_code(self, fullname):
        # Compile exactly the bytes just verified, without reading or writing .pyc.
        with Path(self.path).open('rb') as stream:
            data = stream.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024 or sha256(data).hexdigest() != _EXPECTED_SHA256:
            raise ValueError('Το SHA-256 του ενσωματωμένου πυρήνα RC20 δεν συμφωνεί με την έκδοση.')
        return self.source_to_code(data, self.path)


def run_rc20(template_hook, registry_hook, export_check):
    """Run a fresh legacy module with the same three wizard hooks."""
    if _ENGINE.resolve(strict=True) != _ENGINE:
        raise ValueError('Ο πυρήνας RC20 πρέπει να βρίσκεται στον φάκελο του προσθέτου.')
    loader = _VerifiedSourceLoader('__main__', str(_ENGINE))
    spec = spec_from_file_location(loader.name, loader.path, loader=loader)
    if spec is None:
        raise ImportError('Δεν ήταν δυνατή η φόρτωση του ενσωματωμένου RC20.')
    module = module_from_spec(spec)
    module.DGMDY_OFFICIAL_DXF_HOOK = template_hook
    module.DGMDY_VERTEX_REGISTRY_HOOK = registry_hook
    module.DGMDY_VERTEX_EXPORT_CHECK = export_check
    loader.exec_module(module)
