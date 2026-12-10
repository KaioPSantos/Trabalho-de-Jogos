"""Monstros do andar e o perseguidor Minotauro.

Inimigos comuns vivem em salas, podem ver o jogador e persegui-lo por
alguns turnos. O Minotauro nasce depois de um relogio de turnos, sempre
usa A* no grafo de salas e e propositalmente quase invencivel: a fuga
unica e a resposta esperada nos primeiros andares.
"""

from __future__ import annotations

import random

import config as C
from status import StatusSet


# ---------------------------------------------------------------------------
# Tipos de inimigo comum
# ---------------------------------------------------------------------------
# hp/attack/defense/speed sao multiplicadores aplicados aos valores base
# do andar. Assim o mesmo tipo continua reconhecivel, mas acompanha a
# descida e mantem uma identidade tatica.
MONSTER_TYPES = {
    "rat": {
        "name": "Rato Gigante",
        "color": (155, 125, 95),
        "hp": 0.80, "attack": 0.85, "defense": 0.75, "speed": 1.20,
    },
    "bat": {
        "name": "Morcego",
        "color": (135, 85, 165),
        "hp": 0.55, "attack": 0.75, "defense": 0.60, "speed": 1.50,
    },
    "goblin": {
        "name": "Goblin",
        "color": (95, 175, 85),
        "hp": 0.90, "attack": 1.00, "defense": 0.85, "speed": 1.00,
    },
    "skeleton": {
        "name": "Esqueleto",
        "color": (220, 218, 205),
        "hp": 1.00, "attack": 1.10, "defense": 1.20, "speed": 0.85,
    },
    "spider": {
        "name": "Aranha",
        "color": (95, 70, 110),
        "hp": 0.80, "attack": 1.00, "defense": 0.80, "speed": 1.25,
    },
    "zombie": {
        "name": "Zumbi",
        "color": (105, 145, 85),
        "hp": 1.30, "attack": 1.00, "defense": 1.00, "speed": 0.65,
    },
    "golem": {
        "name": "Golem",
        "color": (135, 135, 145),
        "hp": 1.70, "attack": 1.20, "defense": 1.50, "speed": 0.50,
    },
}

# Cada faixa de andar tem um pool proprio, do mais fraco ao mais forte.
FLOOR_POOLS = (
    (2, ("rat", "bat", "goblin")),
    (4, ("rat", "bat", "goblin", "skeleton", "spider")),
    (6, ("goblin", "skeleton", "spider", "zombie")),
    (8, ("skeleton", "spider", "zombie", "golem")),
    (99, ("zombie", "golem", "skeleton", "spider")),
)


def monster_pool(floor_number):
    for limit, pool in FLOOR_POOLS:
        if floor_number <= limit:
            return pool
    return FLOOR_POOLS[-1][1]


def _scaled(value, multiplier):
    return max(1, int(round(value * multiplier)))


class Monster:
    """Um inimigo no grafo de salas.

    ``x``/``y`` espelham ``pos`` para deixar o codigo de render e de
    pathfinding mais direto.
    """

    def __init__(self, kind, floor_number, pos, rng=None, pursuer=False,
                 scale=False):
        self.rng = rng or random
        self.floor_number = max(1, int(floor_number))
        self.kind = kind
        self.pos = tuple(pos)
        self.x, self.y = self.pos
        self.alive = True

        self.state = "wander"
        self.steps_remaining = 0
        self.alert_cooldown = 0
        self.rest_turns = 0

        self.statuses = StatusSet()
        self.defending = False
        self.damage_taken_multiplier = 1.0
        self.max_damage_per_hit = 0

        if pursuer:
            self.kind = "minotaur"
            self.name = "O Minotauro"
            self.color = (205, 55, 55)
            self.sprite_kind = "minotaur"
            # No modo normal os atributos sao fixos. Na Dungeon Infinita,
            # ``scale`` faz o Minotauro crescer junto com o andar.
            steps = max(0, self.floor_number - 1)
            self.max_hp = C.PURSUER_HP
            self.attack = C.PURSUER_ATTACK
            self.defense = C.PURSUER_DEFENSE
            self.speed = C.PURSUER_SPEED
            self.xp_reward = C.PURSUER_XP
            if scale:
                self.max_hp = max(1, int(round(
                    self.max_hp * (1 + C.PURSUER_SCALE_HP * steps)
                )))
                self.attack = self.attack * (
                    1 + C.PURSUER_SCALE_ATTACK * steps
                )
                self.defense = self.defense * (
                    1 + C.PURSUER_SCALE_DEFENSE * steps
                )
                self.speed = self.speed * (
                    1 + C.PURSUER_SCALE_SPEED * steps
                )
                self.xp_reward = max(1, int(round(
                    self.xp_reward * (1 + C.PURSUER_SCALE_XP * steps)
                )))
            self.state = "hunt"
            self.steps_remaining = 9999
        else:
            info = MONSTER_TYPES[kind]
            base_hp = 24 + 12 * (self.floor_number - 1)
            base_attack = 6.0 + 2.2 * (self.floor_number - 1)
            base_defense = 1.5 + 0.9 * (self.floor_number - 1)
            base_speed = 6.0 + 2.0 * (self.floor_number - 1)

            self.name = info["name"]
            self.color = info["color"]
            self.sprite_kind = kind
            self.max_hp = max(
                1,
                _scaled(base_hp, info["hp"]) + self.rng.randint(0, 6),
            )
            self.attack = max(
                1.0, base_attack * info["attack"] + self.rng.uniform(0, 1.0)
            )
            self.defense = max(
                0.0,
                base_defense * info["defense"] + self.rng.uniform(0, 0.5),
            )
            self.speed = base_speed * info["speed"]
            self.xp_reward = int(
                (10 + 3 * self.floor_number + max(0, self.max_hp // 6))
                * 1.25
            )

        self.hp = self.max_hp

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def is_pursuer(self):
        return self.kind == "minotaur"

    @property
    def hp_ratio(self):
        if self.max_hp <= 0:
            return 0.0
        return max(0.0, min(1.0, self.hp / self.max_hp))

    def move_to(self, pos):
        self.pos = tuple(pos)
        self.x, self.y = self.pos

    def __repr__(self):
        state = "morto" if not self.alive else f"hp {self.hp}/{self.max_hp}"
        return f"<Monster {self.name} {self.pos} {state}>"


# ---------------------------------------------------------------------------
# Criacao
# ---------------------------------------------------------------------------
def random_monster(floor_number, rng, pos):
    kind = rng.choice(monster_pool(floor_number))
    return Monster(kind, floor_number, pos, rng=rng)


def make_pursuer(floor_number, pos, rng=None, scale=False):
    return Monster(
        "minotaur", floor_number, pos, rng=rng, pursuer=True, scale=scale
    )


# ---------------------------------------------------------------------------
# Relogio do perseguidor
# ---------------------------------------------------------------------------
def pursuer_turn_limit(floor, player_level):
    """Turnos ate o Minotauro entrar no andar.

    Quanto mais fundo o andar, mais tempo o jogador tem para explorar
    antes de o perseguidor aparecer.
    """
    del player_level
    return C.PURSUER_TURN_BASE + C.PURSUER_TURN_PER_FLOOR * max(
        0, floor.floor - C.PURSUER_MIN_FLOOR
    )
