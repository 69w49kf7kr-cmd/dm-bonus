"""Finite package resolver. One book entry is a conjunction of clauses."""
from itertools import combinations, product
import json
import sys


def assemblies(book, required, rules=None, limit=None):
    versions = book['versions']
    ids = list(versions)
    if rules is None:
        rules = list(book['rules'])
    literals = [c for r in rules for c in book['rules'][r]] + [[x] for x in required]
    domain = [x for group in versions.values() for x in group]
    if len(set(domain)) != len(domain):
        raise ValueError("Version identifiers must be unique")
    for clause in literals:
        for x in clause:
            if x.removeprefix('!') not in domain:
                raise ValueError(f"Unknown revision: {x}")
    for size in range(len(ids)+1):
        if limit is not None and size > limit:
            break
        for names in combinations(ids, size):
            for values in product(*(versions[x] for x in names)):
                a = set(values)
                if all(any((x[1:] not in a if x.startswith('!') else x in a)
                           for x in clause) for clause in literals):
                    yield sorted(a)


def resolve(book, required, limit=None):
    best = []
    for a in assemblies(book, required, limit=limit):
        if best and len(a) > len(best[0]):
            break
        best.append(a)
    if best:
        return {'builds': best}
    conflicts = []
    for k in range(len(book['rules'])+1):
        for sub in combinations(book['rules'], k):
            if any(set(c).issubset(sub) for c in conflicts):
                continue
            if next(assemblies(book, required, sub, limit), None) is None:
                conflicts.append(list(sub))
    return {'conflicts': conflicts}


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as f:
        book = json.load(f)
    print(json.dumps(resolve(book, sys.argv[2:]), indent=2))
