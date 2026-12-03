#!/usr/bin/env python3
"""Project paths from WORK/paths.json. Stdlib only.

Import from any script, however deep it sits under WORK/:
    import sys, pathlib; sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / 'fr_paths.py').exists())))
    import fr_paths
    P = fr_paths.at(root)        # root=None -> env FR_ROOT, else the parent of WORK/
    P.catalog, P.text, P.cold, P.file('fr_scripts'), P.module('ideas'), P.cat('assets.csv')

Run `python3 WORK/fr_paths.py` to print every resolved path.
"""
import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
_CFG = json.load(open(os.path.join(_HERE, 'paths.json'), encoding='utf-8'))


def default_root():
    return os.environ.get('FR_ROOT') or os.path.dirname(_HERE)


class Paths:
    def __init__(self, root=None):
        self.root = os.path.abspath(str(root or default_root())).rstrip('/')
        for k, v in _CFG['dirs'].items():
            setattr(self, k, self._abs(v))
        for k, v in _CFG['external'].items():
            setattr(self, k, self._abs(v))

    def _abs(self, p):
        p = os.path.expanduser(p)
        return p if os.path.isabs(p) else os.path.join(self.root, p)

    def file(self, key):
        return self._abs(_CFG['files'][key])

    def dir(self, key):
        return self._abs(_CFG['dirs'][key])

    def modules(self):
        return {n: dict(m, dirs=[self._abs(d) for d in m['dirs']]) for n, m in _CFG['modules'].items()}

    def module(self, name_or_no, i=0):
        """First (or i-th) folder of a module, by number ('2') or name ('ideas')."""
        for n, m in _CFG['modules'].items():
            if str(name_or_no) in (n, m['name']):
                return self._abs(m['dirs'][i])
        raise KeyError(name_or_no)

    def cat(self, *p):
        return os.path.join(self.catalog, *p)


def at(root=None):
    return Paths(root)


if __name__ == '__main__':
    import sys
    P = at()
    if '--get' in sys.argv:  # shell use: python3 fr_paths.py --get python  (root, a dirs/external key, or a files key)
        k = sys.argv[sys.argv.index('--get') + 1]
        print(P.root if k == 'root' else getattr(P, k, None) or P.file(k))
        raise SystemExit
    print('root', P.root)
    for sec in ('dirs', 'external'):
        for k in _CFG[sec]:
            print(f'{sec}.{k}', getattr(P, k))
    for k in _CFG['files']:
        print(f'files.{k}', P.file(k))
    for n, m in P.modules().items():
        print(f'module {n} {m["name"]}', ' '.join(m['dirs']) or '(not built)')
