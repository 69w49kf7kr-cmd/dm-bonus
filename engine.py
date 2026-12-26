"""Set equations. Each n-bit lane represents one assignment."""
import operator
from statistics import median
from timeit import repeat

OPS = {'|': operator.or_, '^': operator.xor, '&': operator.and_,
       '-': lambda a, b: a & ~b}


def subsets(a):
    b = a
    while True:
        yield b
        if not b:
            break
        b = (b - 1) & a


def included(a, b):
    return a & ~b == 0


def size(a):
    return a.bit_count()


def parse(source):
    s = ''.join(source.split()).translate(str.maketrans('∪∩∖△¬', '|&-^~')) + '$'
    i = 0
    names = set()

    def fail(msg):
        raise ValueError(f'{msg} (position {i+1}, token {s[i]!r})')

    def expr(level=0):
        nonlocal i
        c = s[i]
        i += 1
        if c == '(':
            left = expr()
            if s[i] != ')':
                fail("expected ')'")
            i += 1
        elif c == '~':
            left = ('~', expr(4))
        elif 'A' <= c <= 'Z':
            names.add(c)
            left = c
        else:
            i -= 1
            fail("expected set, complement or '('")
        while s[i] in OPS:
            op = s[i]
            prec = {'|': 1, '^': 2, '&': 3, '-': 3}[op]
            if prec < level:
                break
            i += 1
            left = (op, left, expr(prec + 1))
        return left

    a = expr()
    if s[i] != '=':
        fail("expected '='")
    i += 1
    b = expr()
    if i != len(s)-1:
        fail("extra token after equation")
    return sorted(names), a, b


def value(tree, env, full):
    if isinstance(tree, str):
        return env[tree]
    a = value(tree[1], env, full)
    if tree[0] == '~':
        return full ^ a
    return OPS[tree[0]](a, value(tree[2], env, full))


def check(parsed, n, fast=False):
    names, a, b = parsed
    if n < 0:
        raise ValueError("negative universe size")
    if n == 0:
        return 1, None
    if fast:
        n = 1
    k = len(names)
    bits = n*k
    width = min(bits, 16)
    count = 1 << width
    full = (1 << (count*n))-1
    unit = (1 << n)-1
    # Bit j of the assignment number alternates in runs of 2**j.
    # Repeat its pattern in the required position of each lane.
    columns = []
    for u in range(k):
        col = 0
        for t in range(n):
            j = u*n+t
            if j >= width:
                break
            run = 1 << j
            pattern = ((1 << (run*n))-1)//unit << (run*n+t)
            length = 2*run
            while length < count:
                pattern |= pattern << (length*n)
                length *= 2
            col |= pattern
        columns.append(col)
    copies = full//unit
    for base in range(0, 1 << bits, count):
        env = {x: columns[u] | (((base >> (u*n)) & unit)*copies)
               for u, x in enumerate(names)}
        diff = value(a, env, full) ^ value(b, env, full)
        if diff:
            index = base + ((diff & -diff).bit_length()-1)//n
            return index+1, {x: (index >> (u*n)) & unit
                             for u, x in enumerate(names)}
    return 1 << bits, None


CASES = [('~(A|B)=~A&~B', True), ('~(A&B)=~A|~B', True),
         ('A&(B|C)=(A&B)|(A&C)', True), ('~~A=A', True),
         ('A-B=A', False), ('A^B=B^A', True),
         ('(A-B)-C=A-(B-C)', False)]

if __name__ == '__main__':
    for equation, expected in CASES:
        for fast in (False, True):
            result = check(parse(equation), 3, fast)
            print(equation, fast, result)
            assert (result[1] is None) == expected
    p = parse('(A|B)&(C|D)=(A&C)|(A&D)|(B&C)|(B&D)')
    for n in range(1, 9):
        times = []
        for fast in (False, True):
            runs = 10000 if fast else max(1, 100 >> max(0, 4*n-16))
            times.append(median(repeat(lambda: check(p, n, fast),
                                       number=runs, repeat=3))/runs)
        print(n, *times, times[0]/times[1], flush=True)
