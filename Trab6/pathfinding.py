"""A* e BFS no grafo de salas.

A grade de salas é um grafo: cada sala é um nó e cada porta é uma aresta
de custo 1. O A* serve para validar a rota até o alçapão, calcular o
caminho ótimo e, mais para frente, mover o perseguidor.
"""

from __future__ import annotations

from collections import deque
import heapq

INF = float("inf")


def astar_graph(adjacency, start, goal, positions):
    """Caminho mínimo entre duas salas.

    adjacency: dict pos -> lista de (pos_vizinha, custo)
    positions: dict pos -> (x, y), usado pela heurística Manhattan
    Retorna (caminho, custo) ou (None, inf).
    """
    if start == goal:
        return [start], 0

    gx, gy = positions[goal]

    def hcost(node):
        x, y = positions[node]
        return abs(x - gx) + abs(y - gy)

    g_score = {start: 0}
    came_from = {}
    counter = 0
    heap = [(hcost(start), counter, start)]
    closed = set()

    while heap:
        _, _, current = heapq.heappop(heap)
        if current in closed:
            continue
        closed.add(current)

        if current == goal:
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path, g_score[goal]

        base = g_score[current]
        for neighbor, cost in adjacency.get(current, ()):
            new_cost = base + cost
            if new_cost < g_score.get(neighbor, INF):
                g_score[neighbor] = new_cost
                came_from[neighbor] = current
                counter += 1
                heapq.heappush(
                    heap, (new_cost + hcost(neighbor), counter, neighbor)
                )

    return None, INF


def bfs_graph(adjacency, start):
    """Distâncias em número de portas a partir de start."""
    distances = {start: 0}
    queue = deque([start])

    while queue:
        current = queue.popleft()
        base = distances[current]
        for neighbor, _cost in adjacency.get(current, ()):
            if neighbor not in distances:
                distances[neighbor] = base + 1
                queue.append(neighbor)

    return distances


def reachable_nodes(adjacency, start):
    """Conjunto de salas alcançáveis a partir de start."""
    seen = {start}
    stack = [start]

    while stack:
        current = stack.pop()
        for neighbor, _cost in adjacency.get(current, ()):
            if neighbor not in seen:
                seen.add(neighbor)
                stack.append(neighbor)

    return seen
