import unittest
import json
from itertools import product
from pathlib import Path
import engine
import graph
import resolver


class Sets(unittest.TestCase):
    def test_masks(self):
        for a in range(16):
            A = {j for j in range(4) if a >> j & 1}
            self.assertEqual(engine.size(a), len(A))
            self.assertEqual(set(engine.subsets(a)),
                             {b for b in range(16) if b & a == b})
            for b in range(16):
                B = {j for j in range(4) if b >> j & 1}
                self.assertEqual(engine.included(a, b), A <= B)
                for op, result in zip('|&-^', [A | B, A & B, A - B, A ^ B]):
                    self.assertEqual(engine.OPS[op](a, b), sum(1 << j for j in result))

    def test_syntax(self):
        for source in ['A=B)', '(A=B', 'A=~', 'B+V=C', '=A', 'A=B=C']:
            with self.assertRaisesRegex(ValueError, 'position'):
                engine.parse(source)

    def test_equations(self):
        for expr, valid in engine.CASES:
            p = engine.parse(expr)
            for n, fast in product(range(1, 5), [False, True]):
                count, env = engine.check(p, n, fast)
                if valid:
                    self.assertIsNone(env)
                    self.assertEqual(count, 2**(len(p[0])*(1 if fast else n)))
                else:
                    self.assertNotEqual(engine.value(p[1], env, 2**n-1),
                                        engine.value(p[2], env, 2**n-1))
        self.assertEqual(engine.check(engine.parse('A=B'), 0), (1, None))

    def test_multiple_batches(self):
        p = engine.parse('A∩B∩C∩D=A&B&C&D&¬E')
        self.assertEqual(engine.check(p, 4), (0x11111+1, dict.fromkeys('ABCDE', 1)))
        p = engine.parse('(A|B)&(C|D)=(A&C)|(A&D)|(B&C)|(B&D)')
        self.assertEqual(engine.check(p, 5), (2**20, None))


class Graph(unittest.TestCase):
    def test_models(self):
        for g, s in [(100, 1), (100, 2), (100, 4), (50, 1), (50, 4)]:
            m = graph.N//g
            edges = set(graph.links(g, s))
            self.assertEqual(len(edges), graph.M)
            adj = {v: set() for v in range(graph.N)}
            for a, b in edges:
                self.assertNotEqual(a, b)
                adj[a].add(b)
                adj[b].add(a)
            for v, factor in [(0, 10), (1, 8)]:
                d = graph.bfs(adj, v)
                self.assertEqual(len(d), graph.N)
                self.assertEqual(max(d.values()), v+1+(g//2+s-1)//s)
                self.assertEqual(sum(0 < x <= 6 for x in d.values()),
                                 m-1+factor*s*m+2*s)

    def test_random_witness(self):
        adj = {v: set() for v in range(graph.N)}
        for a, b in graph.uniform():
            adj[a].add(b)
            adj[b].add(a)
        self.assertEqual(graph.bfs(adj, 8709)[6377], 7)


class Book(unittest.TestCase):
    def setUp(self):
        self.book = json.loads(Path(__file__).with_name('book.json').read_text())

    def test_minimum(self):
        builds = resolver.resolve(self.book, ['s'])['builds']
        self.assertEqual(builds, [['b1','i1','p2','s'], ['b2','i2','p1','s']])
        self.assertEqual(resolver.resolve(self.book, ['s','!i1'])['builds'], builds[1:])
        self.assertEqual(list(resolver.assemblies(self.book, ['s'], limit=3)), [])

    def test_core(self):
        self.assertEqual(resolver.resolve(self.book, ['s','t']), {'conflicts': [['3','5']]})
        for missing in ['3','5']:
            rules = set(self.book['rules'])-{missing}
            self.assertTrue(list(resolver.assemblies(self.book, ['s','t'], rules)))

    def test_other_book(self):
        b = {'versions': {'a':['a'], 'b':['b1','b2']},
             'rules': {'dep':[['!a','b1','b2']], 'ban':[['!b1']]}}
        self.assertEqual(resolver.resolve(b, ['a']), {'builds': [['a','b2']]})
        self.assertEqual(resolver.resolve(b, ['b1','b2']), {'conflicts':[[]]})


class Decoder(unittest.TestCase):
    def test_table(self):
        for op, expected in [(0x33,'10000')]*4 + [(0x13,'10010'), (3,'11010'),
                                                  (0x23,'00110'), (0x63,'00001')]:
            address = op >> 4
            signals = [mask >> address & 1 for mask in (0xbb, 0x11, 4, 0x37)]
            self.assertEqual(''.join(map(str, signals+[op >> 6])), expected)
        w = 0x00832283
        self.assertEqual((w >> 20, w >> 15 & 31, w >> 12 & 7, w >> 7 & 31, w & 127),
                         (8, 6, 2, 5, 3))


if __name__ == '__main__':
    unittest.main()
