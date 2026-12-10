"""Geracao da grade de salas, portas, conteudo e validacao com A*.

Cada andar e uma grade de salas. Todas as salas existem; algumas paredes
viram portas. A entrada fica num canto, o alcapa fica na sala mais
distante e, em alguns andares, um botao tranca o alcapa ate ser apertado.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random

import config as C
from pathfinding import astar_graph, bfs_graph, reachable_nodes


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------
@dataclass
class Room:
    x: int
    y: int
    doors: int = 0
    visited: bool = False
    seen: bool = False
    content: str = "empty"  # empty, enemy, chest, stairs, button
    opened: bool = False
    loot: object | None = None  # item que ainda está no baú (Parte 3)
    pressed: bool = False
    locked: bool = False
    button_wall: int = -1
    wall_variant: int = 0
    floor_variant: int = 0
    decor_seed: int = 0

    @property
    def pos(self):
        return (self.x, self.y)

    @property
    def degree(self):
        return self.doors.bit_count()

    @property
    def interactable(self):
        if self.content == "chest":
            # Um baú fechado pode ser aberto; um baú aberto continua
            # interativo enquanto ainda guardar um item.
            return (not self.opened) or (self.loot is not None)
        if self.content == "button" and not self.pressed:
            return True
        if self.content == "stairs":
            return True
        return False


@dataclass
class Floor:
    seed: int
    floor: int
    w: int
    h: int
    rooms: list[list[Room]]
    entry: tuple[int, int]
    entry_facing: int
    stairs: tuple[int, int]
    button: tuple[int, int] | None
    target_rooms: int
    door_count: int = 0
    path_length: int = 0
    button_path: int = 0
    reachable: bool = True

    # Parte 4: inimigos e relógio do Minotauro.
    monsters: list = field(default_factory=list)
    has_pursuer: bool = False
    turn_limit: int = 0
    turn_start: int = 0
    pursuer_spawned: bool = False
    pursuer_defeated: bool = False

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    @property
    def rooms_list(self):
        return [room for row in self.rooms for room in row]

    @property
    def stairs_room(self):
        return self.room_at(self.stairs)

    @property
    def button_room(self):
        return self.room_at(self.button) if self.button else None

    def in_bounds(self, pos):
        x, y = pos
        return 0 <= x < self.w and 0 <= y < self.h

    def room_at(self, pos):
        x, y = pos
        return self.rooms[y][x]

    def neighbor_pos(self, pos, direction):
        x, y = pos
        dx, dy = C.DIRS[direction]
        return (x + dx, y + dy)

    def has_door(self, pos, direction):
        return bool(self.room_at(pos).doors & (1 << direction))

    @property
    def adjacency(self):
        return build_adjacency(self.rooms, self.w, self.h)

    # ------------------------------------------------------------------
    # Inimigos (Parte 4)
    # ------------------------------------------------------------------
    @property
    def living_monsters(self):
        return [monster for monster in self.monsters if monster.alive]

    @property
    def pursuer(self):
        for monster in self.monsters:
            if monster.alive and monster.is_pursuer():
                return monster
        return None

    def monsters_at(self, pos):
        return [
            monster for monster in self.monsters
            if monster.alive and monster.pos == pos
        ]

    def monster_at(self, pos):
        found = self.monsters_at(pos)
        return found[0] if found else None

    def spawn_pursuer_cell(self, player_pos, avoid=()):
        """Sala onde o andar começou (entrada).

        Se a entrada estiver ocupada por outro monstro, usa a sala livre
        mais próxima dela. O jogador não impede o nascimento: se estiver
        na entrada, o Minotauro aparece ali mesmo.
        """
        avoid = set(avoid)
        if self.entry not in avoid:
            return self.entry

        distances = bfs_graph(self.adjacency, self.entry)
        candidates = [
            pos for pos in distances
            if pos not in avoid
        ]
        if not candidates:
            return self.entry
        return min(candidates, key=lambda pos: distances[pos])

    # ------------------------------------------------------------------
    # Névoa
    # ------------------------------------------------------------------
    def mark_visited(self, pos, radius=1):
        room = self.room_at(pos)
        room.visited = True
        room.seen = True
        radius = max(1, int(radius))
        if radius <= 1:
            for direction in range(4):
                if room.doors & (1 << direction):
                    neighbor = self.neighbor_pos(pos, direction)
                    if self.in_bounds(neighbor):
                        self.room_at(neighbor).seen = True
            return

        # Visão melhorada: revela as salas até ``radius`` portas de
        # distância (ex.: 2 mostra a adjacente da adjacente).
        frontier = [(pos, 0)]
        visited = {pos}
        while frontier:
            current, distance = frontier.pop(0)
            if distance >= radius:
                continue
            current_room = self.room_at(current)
            for direction in range(4):
                if not (current_room.doors & (1 << direction)):
                    continue
                neighbor = self.neighbor_pos(current, direction)
                if not self.in_bounds(neighbor):
                    continue
                self.room_at(neighbor).seen = True
                if neighbor not in visited:
                    visited.add(neighbor)
                    frontier.append((neighbor, distance + 1))


# ---------------------------------------------------------------------------
# Portas
# ---------------------------------------------------------------------------
def _open_door(rooms, x, y, direction):
    dx, dy = C.DIRS[direction]
    nx, ny = x + dx, y + dy
    if not (0 <= nx < len(rooms[0]) and 0 <= ny < len(rooms)):
        return
    rooms[y][x].doors |= 1 << direction
    rooms[ny][nx].doors |= 1 << C.OPPOSITE[direction]


def _generate_tree_doors(rooms, w, h, rng):
    """Árvore geradora por DFS: todas as salas ficam conectadas."""
    visited = [[False] * w for _ in range(h)]
    start = (rng.randrange(w), rng.randrange(h))
    visited[start[1]][start[0]] = True
    stack = [start]

    while stack:
        x, y = stack[-1]
        options = []
        for direction, (dx, dy) in enumerate(C.DIRS):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx]:
                options.append((direction, nx, ny))

        if options:
            direction, nx, ny = rng.choice(options)
            _open_door(rooms, x, y, direction)
            visited[ny][nx] = True
            stack.append((nx, ny))
        else:
            stack.pop()


def _add_loop_doors(rooms, w, h, rng, blocked=None):
    """Abre algumas portas extras, exceto ao redor da sala reservada."""
    for y in range(h):
        for x in range(w):
            for direction in (1, 2):
                nx = x + C.DIRS[direction][0]
                ny = y + C.DIRS[direction][1]
                if not (0 <= nx < w and 0 <= ny < h):
                    continue
                if blocked is not None and (
                    (x, y) == blocked or (nx, ny) == blocked
                ):
                    continue
                if rooms[y][x].doors & (1 << direction):
                    continue
                if rng.random() < C.LOOP_CHANCE:
                    _open_door(rooms, x, y, direction)


def build_adjacency(rooms, w, h):
    adjacency = {}
    for y in range(h):
        for x in range(w):
            neighbors = []
            for direction in range(4):
                if rooms[y][x].doors & (1 << direction):
                    nx = x + C.DIRS[direction][0]
                    ny = y + C.DIRS[direction][1]
                    if 0 <= nx < w and 0 <= ny < h:
                        neighbors.append(((nx, ny), 1))
            adjacency[(x, y)] = neighbors
    return adjacency


# ---------------------------------------------------------------------------
# Entrada, alçapão e botão
# ---------------------------------------------------------------------------
def _pick_entry(w, h, rng):
    """Entrada num canto; começa olhando para dentro da grade."""
    corners = (
        ((0, h - 1), 0),          # canto inferior esquerdo, olhando norte
        ((0, 0), 2),              # superior esquerdo, olhando sul
        ((w - 1, h - 1), 0),      # inferior direito, olhando norte
        ((w - 1, 0), 2),          # superior direito, olhando sul
    )
    return rng.choice(corners)


def _pick_stairs(adjacency, entry, rng, exclude=None):
    distances = bfs_graph(adjacency, entry)
    candidates = [
        pos
        for pos in distances
        if pos != entry and pos != exclude
    ]
    if not candidates:
        return entry

    farthest = max(distances[pos] for pos in candidates)
    best = [pos for pos in candidates if distances[pos] == farthest]
    return rng.choice(best)


def _has_button(floor_number, rng):
    if floor_number < 2:
        return False
    if floor_number % 2 == 0:
        return True
    return rng.random() < C.BUTTON_CHANCE


def _pick_button_room(rooms, w, h, entry, adjacency, rng):
    """Escolhe um beco sem saída para o botão.

    O quarto do botão tem uma única entrada, então o botão fica sempre na
    parede oposta à porta e nunca sobrepõe uma passagem.
    """
    distances = bfs_graph(adjacency, entry)
    leaves = [
        room.pos
        for row in rooms
        for room in row
        if room.degree == 1 and room.pos != entry
    ]
    if not leaves:
        return None

    farthest = max(distances.get(pos, 0) for pos in leaves)
    best = [pos for pos in leaves if distances.get(pos, 0) == farthest]
    return rng.choice(best)


def _button_wall(room):
    """Parede sem porta onde o botão será montado."""
    door_dirs = [d for d in range(4) if room.doors & (1 << d)]
    if len(door_dirs) == 1:
        return C.OPPOSITE[door_dirs[0]]
    for direction in range(4):
        if not (room.doors & (1 << direction)):
            return direction
    return -1


# ---------------------------------------------------------------------------
# Conteúdo
# ---------------------------------------------------------------------------
def _assign_contents(rooms, w, h, floor_number, entry, stairs, button, rng):
    for row in rooms:
        for room in row:
            room.content = "empty"
            room.opened = False
            room.loot = None
            room.pressed = False
            room.locked = False

    stairs_room = rooms[stairs[1]][stairs[0]]
    stairs_room.content = "stairs"
    stairs_room.locked = button is not None

    if button is not None:
        button_room = rooms[button[1]][button[0]]
        button_room.content = "button"
        button_room.button_wall = _button_wall(button_room)

    reserved = {entry, stairs}
    if button is not None:
        reserved.add(button)

    available = [
        room
        for row in rooms
        for room in row
        if room.pos not in reserved
    ]

    dead_ends = [room for room in available if room.degree == 1]
    rng.shuffle(dead_ends)
    rng.shuffle(available)

    chest_count = min(C.CHEST_MAX, C.CHEST_BASE + floor_number // 4)
    enemy_count = min(C.ENEMY_MAX, C.ENEMY_BASE + floor_number // 2)

    # Baús preferem becos sem saída.
    for room in list(dead_ends):
        if chest_count <= 0:
            break
        room.content = "chest"
        chest_count -= 1
        available.remove(room)

    for room in list(available):
        if chest_count <= 0:
            break
        room.content = "chest"
        chest_count -= 1
        available.remove(room)

    # Inimigos preferem salas com mais de uma porta.
    junctions = [room for room in available if room.degree >= 2]
    rng.shuffle(junctions)
    others = [room for room in available if room.degree < 2]
    rng.shuffle(others)

    for room in junctions + others:
        if enemy_count <= 0:
            break
        room.content = "enemy"
        enemy_count -= 1
        available.remove(room)


def _assign_variants(rooms, w, h, rng):
    for y in range(h):
        for x in range(w):
            room = rooms[y][x]
            room.wall_variant = rng.randrange(len(C.WALL_TILES))
            room.floor_variant = rng.randrange(len(C.FLOOR_TILES))
            room.decor_seed = rng.randrange(1_000_000)


# ---------------------------------------------------------------------------
# Geração principal
# ---------------------------------------------------------------------------
def generate_floor(seed, floor_number):
    rng = random.Random(
        (seed * 1_000_003) ^ (floor_number * 97_409) ^ 0x5EED
    )

    size = C.grid_size(floor_number)
    rooms = [
        [Room(x, y) for x in range(size)]
        for y in range(size)
    ]

    _generate_tree_doors(rooms, size, size, rng)
    adjacency = build_adjacency(rooms, size, size)

    entry, entry_facing = _pick_entry(size, size, rng)

    button = None
    if _has_button(floor_number, rng):
        button = _pick_button_room(
            rooms, size, size, entry, adjacency, rng
        )

    # A sala do botão fica reservada como beco sem saída: nenhuma porta
    # extra é aberta nela.
    _add_loop_doors(rooms, size, size, rng, blocked=button)
    adjacency = build_adjacency(rooms, size, size)

    stairs = _pick_stairs(adjacency, entry, rng, exclude=button)

    _assign_contents(
        rooms, size, size, floor_number, entry, stairs, button, rng
    )
    _assign_variants(rooms, size, size, rng)

    floor = Floor(
        seed=seed,
        floor=floor_number,
        w=size,
        h=size,
        rooms=rooms,
        entry=entry,
        entry_facing=entry_facing,
        stairs=stairs,
        button=button,
        target_rooms=size * size,
    )
    floor.mark_visited(entry)

    # Estatísticas e validação.
    floor.door_count = sum(room.degree for room in floor.rooms_list) // 2
    positions = {room.pos: room.pos for room in floor.rooms_list}

    path, cost = astar_graph(adjacency, entry, stairs, positions)
    floor.path_length = int(cost) if path is not None else -1

    if button is not None:
        path_a, cost_a = astar_graph(adjacency, entry, button, positions)
        path_b, cost_b = astar_graph(adjacency, button, stairs, positions)
        if path_a is not None and path_b is not None:
            floor.button_path = int(cost_a + cost_b)
        else:
            floor.button_path = -1
    else:
        floor.button_path = 0

    reachable = reachable_nodes(adjacency, entry)
    floor.reachable = (
        len(reachable) == size * size
        and path is not None
        and (button is None or floor.button_path >= 0)
    )

    # O Minotauro só pode aparecer a partir do andar 3 e de forma
    # esporádica. O relógio em turnos é calculado pelo jogo, que conhece
    # o nível atual do jogador.
    floor.has_pursuer = (
        floor_number >= C.PURSUER_MIN_FLOOR
        and rng.random() < C.PURSUER_CHANCE
    )

    return floor


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def content_counts(floor):
    counts = {"empty": 0, "enemy": 0, "chest": 0, "stairs": 0, "button": 0}
    for room in floor.rooms_list:
        counts[room.content] = counts.get(room.content, 0) + 1
    return counts


def floor_summary(floor):
    counts = content_counts(floor)
    return {
        "floor": floor.floor,
        "seed": floor.seed,
        "size": f"{floor.w}x{floor.h}",
        "rooms": floor.w * floor.h,
        "doors": floor.door_count,
        "path": floor.path_length,
        "button": floor.button is not None,
        "button_path": floor.button_path,
        "reachable": floor.reachable,
        "enemies": counts["enemy"],
        "chests": counts["chest"],
        "locked": floor.stairs_room.locked,
    }
