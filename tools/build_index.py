#!/usr/bin/env python3
"""Checks every sheet of the repository with the calculator's engine and writes index.json.

    python tools/build_index.py            # writes index.json, exit 1 if a sheet fails
    python tools/build_index.py --check    # only checks (for pull requests)

Needs SCALAR MODUL Studio (modul_studio.py + scalar_host.py + engine library) in tools/studio/
or in the folder given by the SCALAR_STUDIO environment variable."""
import hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.environ.get('SCALAR_STUDIO', os.path.join(ROOT, 'tools', 'studio'))
sys.path.insert(0, STUDIO)
import modul_studio as M  # noqa: E402

LANGS = ('es', 'en')
_RENAMED = os.path.join(ROOT, 'tools', 'renamed_en.json')
RENAMED = json.load(open(_RENAMED, encoding='utf-8')) if os.path.exists(_RENAMED) else {}


def head(src, key):
    m = re.search(r'^#%s:\s*(.*?)\s*$' % key, src, re.M)
    return m.group(1) if m else ''


def main():
    only_check = '--check' in sys.argv
    entries, failed = [], 0
    for lang in LANGS:
        base = os.path.join(ROOT, 'modules', lang)
        for folder, _, files in os.walk(base):
            for name in sorted(files):
                if not name.endswith('.scalar'):
                    continue
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
                raw = open(path, 'rb').read()
                src = raw.decode('utf-8', 'replace')
                probs, _, _ = M.check_source(src, folder, lang == 'en')
                probs = [p for p in probs if p[1] not in M.T['cas']]
                if probs:
                    failed += 1
                    for line, msg in probs:
                        print('%s:%s %s' % (rel, line or '', msg))
                    continue
                images = []
                for img in M.Studio.pictures(None, src):
                    f = os.path.join(folder, img)
                    images.append({'path': os.path.relpath(f, ROOT).replace(os.sep, '/'), 'name': img,
                                   'size': os.path.getsize(f), 'sha256': hashlib.sha256(open(f, 'rb').read()).hexdigest()})
                entry = {'path': rel, 'name': name, 'lang': lang, 'title': head(src, 'MODULE'),
                         'category': head(src, 'CATEGORY'), 'author': head(src, 'AUTHOR'),
                         'version': head(src, 'VERSION') or '1', 'size': len(raw),
                         'sha256': hashlib.sha256(raw).hexdigest()}
                old = RENAMED.get(name) if lang == 'en' else None
                if old:  # the calculator removes an untouched copy with the old name
                    entry['replaces'] = old['old']
                    entry['replaces_sha256'] = old['sha256']
                entry['images'] = images
                entries.append(entry)
    print('%d sheets OK, %d with problems' % (len(entries), failed))
    if not only_check and not failed:
        entries.sort(key=lambda e: (e['lang'], e['category'], e['title']))
        with open(os.path.join(ROOT, 'index.json'), 'w', encoding='utf-8', newline='\n') as fh:
            json.dump({'format': 1, 'modules': entries}, fh, ensure_ascii=False, indent=1)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
