"""Stable display names, with backwards compatibility for archived drafts."""
import re

def canonical(no, code):
    return f'ΥΠΟΔΕΙΓΜΑ_{no}_{code}'

def unique_name(no, code, names):
    base=canonical(no,code)
    names=set(names)
    if base not in names:return base
    n=2
    while f'{base}_{n:02d}' in names:n+=1
    return f'{base}_{n:02d}'

def matches(name,no,code):
    if re.fullmatch(re.escape(canonical(no,code))+r'(?:_\d{2,})?',name):return True
    return name.startswith('DOKIMASTIKO_YPOD_1_'+code[-4:]+'_') if no==1 else name.startswith('DGMDY_YPOD_2_'+code+'_')
