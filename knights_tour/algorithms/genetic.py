import random

MOVES = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]


GUIDED = True

def get_valid_moves(x, y, n, visited):
    moves = []
    for dx, dy in MOVES:
        nx, ny = x + dx, y + dy
        if 0 <= nx < n and 0 <= ny < n and (nx, ny) not in visited:
            count = 0
            for dx2, dy2 in MOVES:
                tx, ty = nx + dx2, ny + dy2
                if 0 <= tx < n and 0 <= ty < n and (tx, ty) not in visited:
                    count += 1
            moves.append((count, nx, ny))
    if GUIDED:
        moves.sort()  
    else:
        random.shuffle(moves)
    return [(x,y) for _,x,y in moves]

def create_random_path(n):
    x, y = random.randint(0,n-1), random.randint(0,n-1)
    path = [(x,y)]
    visited = {(x,y)}
    while True:
        moves = get_valid_moves(x, y, n, visited)
        if not moves:
            break
        x, y = random.choice(moves[:2]) if len(moves) > 1 else moves[0]
        path.append((x,y))
        visited.add((x,y))
    return path

def fitness(path, n):
    unique = len(set(path))
    score = unique * 5
    if unique == n*n:
        score += 1000
    return score

def crossover(p1, p2, n):
    if len(p1) < 2:
        return p1
    cut = random.randint(1, len(p1)-1)
    child = p1[:cut]
    visited = set(child)
    x, y = child[-1]
    for px, py in p2:
        if (px,py) not in visited:
            dx, dy = px - x, py - y
            if (dx,dy) in MOVES:
                child.append((px,py))
                visited.add((px,py))
                x, y = px, py
    while True:
        moves = get_valid_moves(x, y, n, visited)
        if not moves:
            break
        x, y = moves[0]
        child.append((x,y))
        visited.add((x,y))
    return child

def mutate(path, n):
    if len(path) < 2:
        return path
    i = random.randint(1, len(path)-1)
    new_path = path[:i]
    visited = set(new_path)
    x, y = new_path[-1]
    while True:
        moves = get_valid_moves(x, y, n, visited)
        if not moves:
            break
        x, y = random.choice(moves[:2]) if len(moves) > 1 else moves[0]
        new_path.append((x,y))
        visited.add((x,y))
    return new_path

def genetic_solve(n, pop_size=120, generations=800, history=None):
    population = [create_random_path(n) for _ in range(pop_size)]
    best = None
    for gen in range(generations):
        population.sort(key=lambda p: fitness(p, n), reverse=True)
        best = population[0]
        if history is not None:  
            history.append((len(set(best)), sum(len(set(p)) for p in population)/len(population)))
        if len(set(best)) == n*n:
            break
        new_pop = population[:pop_size//5]
        while len(new_pop) < pop_size:
            p1 = random.choice(population[:30])
            p2 = random.choice(population[:30])
            child = crossover(p1, p2, n)
            if random.random() < 0.6:
                child = mutate(child, n)
            new_pop.append(child)
        population = new_pop
    return best