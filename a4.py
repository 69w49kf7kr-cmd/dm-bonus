def get_anf(truth_table):
    """Вычисляет АНФ (полином Жегалкина) с помощью преобразования Мёбиуса."""
    n = len(truth_table).bit_length() - 1
    anf = list(truth_table)
    for i in range(n):
        for mask in range(1 << n):
            if mask & (1 << i):
                anf[mask] ^= anf[mask ^ (1 << i)]
    return anf

def anf_to_string(anf, n=4):
    """Преобразует список коэффициентов АНФ в читаемую строку."""
    terms = []
    vars_map = ['x0', 'x1', 'x2', 'x3']
    for mask in range(1 << n):
        if anf[mask]:
            if mask == 0:
                terms.append('1')
            else:
                term_vars = [vars_map[i] for i in range(n) if mask & (1 << i)]
                terms.append(''.join(term_vars))
    return ' ⊕ '.join(terms) if terms else '0'

def walsh_hadamard(f):
    """Быстрое преобразование Уолша-Адамара для вычисления нелинейности."""
    n = len(f).bit_length() - 1
    w = [1 - 2 * x for x in f]  # Переводим 0/1 в 1/-1
    h = 1
    while h < len(w):
        for i in range(0, len(w), h * 2):
            for j in range(i, i + h):
                x = w[j]
                y = w[j + h]
                w[j] = x + y
                w[j + h] = x - y
        h *= 2
    return w

def get_nonlinearity(f):
    """Вычисляет нелинейность булевой функции."""
    w = walsh_hadamard(f)
    max_w = max(abs(x) for x in w)
    n = len(f).bit_length() - 1
    return (1 << (n - 1)) - (max_w // 2)

def build_ddt(sbox):
    """Строит таблицу распределения разностей (DDT)."""
    ddt = [[0] * 16 for _ in range(16)]
    for a in range(16):
        for x in range(16):
            b = sbox[x] ^ sbox[x ^ a]
            ddt[a][b] += 1
    return ddt

# S-блок PRESENT
S = [0xC, 0x5, 0x6, 0xB, 0x9, 0x0, 0xA, 0xD, 0x3, 0xE, 0xF, 0x8, 0x4, 0x7, 0x1, 0x2]

# 1. Обратная таблица
inv_S = [0] * 16
for i, val in enumerate(S):
    inv_S[val] = i
print("Обратная таблица S^-1:", inv_S)

# 2. АНФ координатных функций
print("\n--- АНФ координатных функций ---")
for i in range(4):
    # Извлекаем i-й бит (i=0 - младший, i=3 - старший)
    truth_table = [(val >> i) & 1 for val in S]
    anf = get_anf(truth_table)
    degree = len(bin(max(idx for idx, val in enumerate(anf) if val == 1))) - 3 if any(anf) else 0
    # Более точный подсчет степени: макс. количество единиц в двоичной записи индекса
    degree = max(bin(idx).count('1') for idx, val in enumerate(anf) if val == 1) if any(anf) else 0
    num_monoms = sum(anf)
    nl = get_nonlinearity(truth_table)
    
    print(f"S_{i} (бит {i}): степень = {degree}, мономов = {num_monoms}, нелинейность = {nl}")
    if i == 0:
        print(f"  Полная АНФ для S_0: {anf_to_string(anf)}")

# 3. DDT
print("\n--- Анализ DDT ---")
ddt = build_ddt(S)
max_ddt = 0
max_pairs = []
for a in range(1, 16):
    for b in range(16):
        if ddt[a][b] > max_ddt:
            max_ddt = ddt[a][b]
            max_pairs = [(a, b)]
        elif ddt[a][b] == max_ddt:
            max_pairs.append((a, b))

print(f"Максимальное значение DDT при a != 0: {max_ddt}")
example_a, example_b = max_pairs[0]
pairs_x = [x for x in range(16) if S[x] ^ S[x ^ example_a] == example_b]
print(f"Пример: a = {example_a}, b = {example_b}")
print(f"Пары x, дающие эту разность: {[(x, x ^ example_a) for x in pairs_x]}")

# 4. Сравнение с аффинным S-блоком S'(x) = x ^ 1
print("\n--- Аффинный S-блок S'(x) = x ^ 1 ---")
S_prime = [x ^ 1 for x in range(16)]
ddt_prime = build_ddt(S_prime)
max_ddt_prime = max(ddt_prime[a][b] for a in range(1, 16) for b in range(16))
nl_prime = get_nonlinearity([(x ^ 1) & 1 for x in range(16)]) # Проверяем для младшего бита (все одинаковы по структуре)
print(f"Степень: 1 (аффинная)")
print(f"Максимальное значение DDT: {max_ddt_prime}")
print(f"Нелинейность: 0")
