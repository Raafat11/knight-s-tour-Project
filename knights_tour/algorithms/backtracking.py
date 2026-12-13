import sys
MOVES = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]

def is_valid(x, y, n, board):
    return 0 <= x < n and 0 <= y < n and board[x][y] == -1

def get_degree(x, y, n, board):
    count = 0
    for dx, dy in MOVES:
        nx, ny = x + dx, y + dy
        if is_valid(nx, ny, n, board):
            count += 1
    return count

def solve_knight(n):
    sys.setrecursionlimit(n*n + 100)   
    board = [[-1]*n for _ in range(n)]
    board[0][0] = 0
    path = [(0,0)]

    def solve(x, y, step):
        if step == n*n:
            return True

        moves = []
        for dx, dy in MOVES:
            nx, ny = x+dx, y+dy
            if is_valid(nx, ny, n, board):
                moves.append((get_degree(nx, ny, n, board), nx, ny))

        moves.sort()

        for _, nx, ny in moves:
            board[nx][ny] = step
            path.append((nx, ny))
            if solve(nx, ny, step+1):
                return True
            board[nx][ny] = -1
            path.pop()

        return False

    solve(0,0,1)
    return path