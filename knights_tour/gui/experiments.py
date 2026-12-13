"""Experiment engine used by the GUI tabs (Plots / Compare / Design Choices).

It does NOT change the algorithms: genetic.py / memetic.py / backtracking.py are untouched.
The configurable loop below (`evolve`) is the same GA / MA loop with the operators made
selectable, so that the effect of each design choice can be measured from the interface.
With the default settings it behaves exactly like genetic_solve (GA) and memetic_solve (MA).
"""
import random
import time

from algorithms import genetic
from algorithms.genetic import (create_random_path, fitness, crossover, mutate,
                                get_valid_moves, MOVES)
from algorithms.memetic import local_search


# ------------------------------------------------------------------ checks
def verify_tour(path, n):
    """True if path visits all n*n squares exactly once and every step is a legal knight move."""
    if len(path) != n * n or len(set(path)) != n * n:
        return False
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        if (x2 - x1, y2 - y1) not in MOVES:
            return False
    return all(0 <= x < n and 0 <= y < n for x, y in path)


# --------------------------------------------------------- parent selection
def select_parent(population, fits, method):
    """population is sorted best -> worst, fits are the fitness values in the same order."""
    if method == "top30":                       # default: random among the best 30
        return random.choice(population[:30])
    if method == "tournament":                  # best of 3 random individuals
        best = random.randrange(len(population))
        for _ in range(2):
            c = random.randrange(len(population))
            if fits[c] > fits[best]:
                best = c
        return population[best]
    if method == "roulette":                    # probability proportional to fitness
        return random.choices(population, weights=fits, k=1)[0]
    if method == "rank":                        # probability proportional to rank
        size = len(population)
        return random.choices(population, weights=[size - i for i in range(size)], k=1)[0]
    if method == "random":                      # no selection pressure (baseline)
        return random.choice(population)
    raise ValueError(method)


# ---------------------------------------------------------------- crossover
def crossover_splice(p1, p2, n):
    """Prefix of p1; if its last square is in p2, continue with the squares that follow it in p2."""
    if len(p1) < 2:
        return p1[:]
    cut = random.randint(1, len(p1) - 1)
    child = p1[:cut]
    visited = set(child)
    pos = {sq: i for i, sq in enumerate(p2)}
    j = pos.get(child[-1])
    if j is not None:
        for sq in p2[j + 1:]:
            if sq in visited:
                break
            if (sq[0] - child[-1][0], sq[1] - child[-1][1]) not in MOVES:
                break
            child.append(sq)
            visited.add(sq)
    x, y = child[-1]
    while True:                                  # finish greedily
        moves = get_valid_moves(x, y, n, visited)
        if not moves:
            break
        x, y = moves[0]
        child.append((x, y))
        visited.add((x, y))
    return child


def do_crossover(p1, p2, n, method):
    if method == "follow":                       # default
        return crossover(p1, p2, n)
    if method == "splice":
        return crossover_splice(p1, p2, n)
    if method == "none":                         # child = copy of parent 1
        return p1[:]
    raise ValueError(method)


# ----------------------------------------------------------------- mutation
def _regrow(path, n, cut):
    new_path = path[:cut]
    visited = set(new_path)
    x, y = new_path[-1]
    while True:
        moves = get_valid_moves(x, y, n, visited)
        if not moves:
            break
        x, y = random.choice(moves[:2]) if len(moves) > 1 else moves[0]
        new_path.append((x, y))
        visited.add((x, y))
    return new_path


def mutate_tail(path, n):
    """Like mutate, but the cut is only in the last third of the path."""
    if len(path) < 3:
        return path
    return _regrow(path, n, random.randint(len(path) * 2 // 3, len(path) - 1))


def do_mutation(path, n, method):
    if method == "regrow":                       # default
        return mutate(path, n)
    if method == "tail":
        return mutate_tail(path, n)
    if method == "none":
        return path
    raise ValueError(method)


# ------------------------------------------------------------- local search
def local_search_any(path, n, tries):
    """Like local_search, but the cut can be anywhere in the path."""
    best = path
    for _ in range(tries):
        if len(set(best)) == n * n or len(best) < 3:
            break
        new_path = _regrow(best, n, random.randint(1, len(best) - 1))
        if fitness(new_path, n) >= fitness(best, n):
            best = new_path
    return best


def improve(path, n, tries, cut):
    if tries <= 0:
        return path
    if cut == "last_third":
        return local_search(path, n, tries)      # the function of memetic.py
    return local_search_any(path, n, tries)


# --------------------------------------------------------------- main engine
def evolve(n, pop_size=120, generations=800, selection="top30", crossover_type="follow",
           mutation_type="regrow", mutation_rate=0.6, elitism=0.2, survivors="elitism",
           ls_tries=0, ls_cut="last_third", history=None, time_limit=None, stop=None):
    """ls_tries = 0 -> Genetic Algorithm, ls_tries > 0 -> Memetic Algorithm."""
    start = time.time()
    population = [improve(create_random_path(n), n, ls_tries, ls_cut) for _ in range(pop_size)]
    best = None
    for gen in range(generations):
        fits = [fitness(p, n) for p in population]
        order = sorted(range(len(population)), key=lambda i: fits[i], reverse=True)
        population = [population[i] for i in order]
        fits = [fits[i] for i in order]
        best = population[0]
        if history is not None:
            history.append((len(set(best)), sum(len(set(p)) for p in population) / len(population)))
        if len(set(best)) == n * n:
            break
        if time_limit is not None and time.time() - start > time_limit:
            break
        if stop is not None and stop.is_set():
            break

        children = []
        n_children = pop_size if survivors == "plus" else pop_size - int(pop_size * elitism)
        while len(children) < n_children:
            p1 = select_parent(population, fits, selection)
            p2 = select_parent(population, fits, selection)
            child = do_crossover(p1, p2, n, crossover_type)
            if random.random() < mutation_rate:
                child = do_mutation(child, n, mutation_type)
            child = improve(child, n, ls_tries, ls_cut)
            children.append(child)

        if survivors == "plus":                  # (mu + lambda): best pop_size of parents + children
            pool = population + children
            pool.sort(key=lambda p: fitness(p, n), reverse=True)
            population = pool[:pop_size]
        else:                                    # elitism: the best x% pass unchanged
            population = population[:int(pop_size * elitism)] + children
    return best


# ------------------------------------------------- design choices to compare
# Baselines (same as genetic_solve / memetic_solve): GA = population 120, MA = population 60, 5 tries.
GA_BASE = dict(pop_size=120, ls_tries=0)
MA_BASE = dict(pop_size=60, ls_tries=5)

# each entry: (label, params for both, params only for GA, params only for MA)
FACTORS = {
    "Parent selection": [
        ("top30 (default)", {}, {}, {}),
        ("tournament (3)", dict(selection="tournament"), {}, {}),
        ("roulette", dict(selection="roulette"), {}, {}),
        ("rank", dict(selection="rank"), {}, {}),
        ("random (no pressure)", dict(selection="random"), {}, {}),
    ],
    "Crossover": [
        ("follow (default)", {}, {}, {}),
        ("splice", dict(crossover_type="splice"), {}, {}),
        ("none (copy parent 1)", dict(crossover_type="none"), {}, {}),
    ],
    "Mutation": [
        ("regrow 0.6 (default)", {}, {}, {}),
        ("tail 0.6", dict(mutation_type="tail"), {}, {}),
        ("no mutation", dict(mutation_type="none"), {}, {}),
        ("regrow 0.1", dict(mutation_rate=0.1), {}, {}),
        ("regrow 0.3", dict(mutation_rate=0.3), {}, {}),
        ("regrow 0.9", dict(mutation_rate=0.9), {}, {}),
    ],
    "Population size": [
        ("GA 20 / MA 10", {}, dict(pop_size=20), dict(pop_size=10)),
        ("GA 60 / MA 30", {}, dict(pop_size=60), dict(pop_size=30)),
        ("GA 120 / MA 60 (default)", {}, {}, {}),
        ("GA 240 / MA 120", {}, dict(pop_size=240), dict(pop_size=120)),
    ],
    "Elitism / survivors": [
        ("elitism 20% (default)", {}, {}, {}),
        ("elitism 0% (replace all)", dict(elitism=0.0), {}, {}),
        ("elitism 5%", dict(elitism=0.05), {}, {}),
        ("elitism 50%", dict(elitism=0.5), {}, {}),
        ("mu + lambda", dict(survivors="plus"), {}, {}),
    ],
    # local search: MA only; the GA column uses the same population (60) with 0 tries
    "Local search (tries / cut)": [
        ("0 tries (= GA, pop 60)", dict(pop_size=60), {}, dict(ls_tries=0)),
        ("1 try", dict(pop_size=60), {}, dict(ls_tries=1)),
        ("5 tries (default MA)", dict(pop_size=60), {}, dict(ls_tries=5)),
        ("10 tries", dict(pop_size=60), {}, dict(ls_tries=10)),
        ("20 tries", dict(pop_size=60), {}, dict(ls_tries=20)),
        ("5 tries, cut anywhere", dict(pop_size=60), {}, dict(ls_tries=5, ls_cut="anywhere")),
    ],
}


def build_params(algo, common, ga_only, ma_only):
    """algo is 'GA' or 'MA'."""
    p = dict(GA_BASE if algo == "GA" else MA_BASE)
    p.update(common)
    p.update(ga_only if algo == "GA" else ma_only)
    return p


# --------------------------------------------------------------- batch runs
def run_batch(n, params, runs, max_gens, time_limit, guided, stop=None, progress=None):
    """Run evolve() `runs` times with fixed seeds (reproducible). Returns a summary dict."""
    old = genetic.GUIDED
    genetic.GUIDED = guided
    out = []
    try:
        for i in range(runs):
            if stop is not None and stop.is_set():
                break
            random.seed(1000 + i)
            hist = []
            t0 = time.time()
            best = evolve(n, generations=max_gens, history=hist, time_limit=time_limit,
                          stop=stop, **params)
            out.append(dict(solved=verify_tour(best, n), time=time.time() - t0,
                            gens=len(hist), best=len(set(best))))
            if progress:
                progress(i + 1, runs)
    finally:
        genetic.GUIDED = old
    return summarize(out, n)


def summarize(results, n):
    k = len(results)
    solved = [r for r in results if r["solved"]]
    return dict(
        runs=k, solved=len(solved),
        rate=100.0 * len(solved) / k if k else 0.0,
        avg_gens=sum(r["gens"] for r in solved) / len(solved) if solved else None,
        avg_time=sum(r["time"] for r in results) / k if k else 0.0,
        avg_best=sum(r["best"] for r in results) / k if k else 0.0,
        n2=n * n)
