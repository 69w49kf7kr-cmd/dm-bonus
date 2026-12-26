"""Generate directed links and measure weak distances."""
from random import Random
from collections import Counter
import sys

N, M = 10000, 50000


def links(groups, span):
    size = N//groups
    for g in range(groups):
        h = g*size
        for j in range(1, span+1):
            yield h, ((g+j) % groups)*size
        for i in range(1, size):
            yield h, h+i
        left = M//groups-span-(size-1)
        for d in range(1, size-1):
            for i in range(size-1):
                if not left:
                    break
                yield h+1+i, h+1+(i+d) % (size-1)
                left -= 1
            if not left:
                break
        assert left == 0


def uniform():
    for z in Random(2026).sample(range(N*(N-1)), M):
        a, b = divmod(z, N-1)
        yield a, b + (b >= a)


def bfs(adj, start):
    dist = {start: 0}
    queue = [start]
    for x in queue:
        for y in adj[x]:
            if y not in dist:
                dist[y] = dist[x]+1
                queue.append(y)
    return dist


def measure(edges, drop=0, sources=None):
    degree = Counter(v for pair in edges for v in pair)
    removed = sorted(range(N), key=lambda v: (-degree[v], v))[:drop]
    adj = {i: set() for i in range(N) if i not in removed}
    for a, b in edges:
        if a in adj and b in adj:
            adj[a].add(b)
            adj[b].add(a)
    seen = set()
    sizes = []
    for v in adj:
        if v not in seen:
            comp = bfs(adj, v)
            seen.update(comp)
            sizes.append(len(comp))
    if sources is None:
        sources = Random(734).sample(list(adj), 256)
    best = (-1, 0, 0)
    close = 0
    for v in sources:
        d = bfs(adj, v)
        w = max(d, key=d.get)
        best = max(best, (d[w], v, w))
        close += sum(x <= 6 for x in d.values())-1
    print('removed', removed, 'components', sorted(sizes, reverse=True)[:10],
          'count', len(sizes), 'diameter lower bound', best,
          'within six', close, '/', len(sources)*(len(adj)-1))


if __name__ == '__main__':
    for g, s in [(100, 1), (100, 2), (100, 4), (50, 1), (50, 4)]:
        e = list(links(g, s))
        assert len(e) == len(set(e)) == M and all(a != b for a, b in e)
        print(g, s)
        measure(e, sources=[1])
        if (g, s) == (100, 1):
            measure(e, 5, [501])
            if '--csv' in sys.argv:
                with open('links.csv', 'w') as f:
                    print('from,to', file=f)
                    for a, b in e:
                        print(a, b, sep=',', file=f)
    e = list(uniform())
    print('random', sum(a//100 == b//100 for a, b in e))
    measure(e)
    measure(e, 5)
