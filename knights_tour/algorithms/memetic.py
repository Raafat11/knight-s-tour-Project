import random

from algorithms.genetic import (create_random_path, fitness, crossover,
                                mutate, get_valid_moves)



def local_search(path, n, tries=5):
    best = path
    for _ in range(tries):
        if len(set(best)) == n*n:          
            break
        if len(best) < 3:
            break
        cut = random.randint(len(best)*2//3, len(best)-1)  
        new_path = best[:cut]
        visited = set(new_path)
        x, y = new_path[-1]
        while True:
            moves = get_valid_moves(x, y, n, visited)
            if not moves:
                break
            x, y = random.choice(moves[:2]) if len(moves) > 1 else moves[0]
            new_path.append((x, y))
            visited.add((x, y))
        if fitness(new_path, n) >= fitness(best, n):
            best = new_path
    return best

def memetic_solve(n, pop_size=60, generations=400, history=None):
    population = [local_search(create_random_path(n), n) for _ in range(pop_size)]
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
            child = local_search(child, n)    
            new_pop.append(child)
        population = new_pop
    return best
