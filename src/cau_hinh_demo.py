"""Read the explicitly embedded short-term demo key; never print it."""
from pathlib import Path
import os

def doc_khoa_tomtom(root):
    p=Path(root)/'.env'
    if p.is_file():
        for line in p.read_text(encoding='utf-8-sig').splitlines():
            name,sep,value=line.partition('=')
            if sep and name.strip()=='TOMTOM_API_KEY':
                key=value.strip().strip('\"\'')
                if key and key not in ('YOUR_API_KEY','API_KEY_CUA_BAN'):return key
    return ''

def nap_khoa_demo(path):
    if os.environ.get('TOMTOM_API_KEY','').strip():return
    p=Path(path)
    if p.is_file():
        key=p.read_text(encoding='utf-8').strip()
        if key:os.environ['TOMTOM_API_KEY']=key
