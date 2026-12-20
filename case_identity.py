"""Strict case codes: no lossy normalization or Windows aliases."""
from pathlib import Path
import re

CODE_ERROR = 'Δώστε κωδικό υπόθεσης 1–80 χαρακτήρων: λατινικά, αριθμοί, _ ή -, χωρίς κενά ή δεσμευμένα ονόματα.'

def validate_case_code(raw, root=None):
    if (not isinstance(raw, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', raw)
            or re.fullmatch(r'CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]', raw, re.I)
            or raw.lower().endswith(('_letter', '_letter_v2'))):
        raise ValueError(CODE_ERROR)
    if root is not None:
        root = Path(root)
        for directory, suffix in ((root/'10_app_logs'/'cases', ''), (root/'01_project'/'case_variables', '.json')):
            if not directory.is_dir():
                continue
            name = raw + suffix
            for entry in directory.iterdir():
                if entry.name.casefold() == name.casefold() and entry.name != name:
                    raise ValueError('Υπάρχει ήδη κωδικός με διαφορετικά πεζά/κεφαλαία: ' + entry.name)
    return raw
