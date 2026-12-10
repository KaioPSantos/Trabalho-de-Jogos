"""Decisoes dos inimigos durante o combate.

Cada tipo tem um perfil de comportamento. O inimigo pode atacar, assumir
defesa, se fortalecer (buff) ou enfraquecer o jogador (debuff). A escolha
e ponderada e evita repetir um efeito que ja esta ativo.
"""

from __future__ import annotations

# pesos: attack, defend, buff, debuff
PROFILES = {
    "rat": (0.80, 0.10, 0.05, 0.05),
    "bat": (0.75, 0.05, 0.05, 0.15),
    "goblin": (0.60, 0.10, 0.12, 0.18),
    "skeleton": (0.55, 0.20, 0.10, 0.15),
    "spider": (0.55, 0.15, 0.05, 0.25),
    "zombie": (0.80, 0.10, 0.08, 0.02),
    "golem": (0.60, 0.20, 0.18, 0.02),
    "minotaur": (0.70, 0.05, 0.10, 0.15),
}

# (atributo, multiplicador, turnos, rotulo)
BUFFS = {
    "rat": ("attack", 1.30, 3, "Fúria"),
    "bat": ("speed", 1.25, 3, "Eco"),
    "goblin": ("attack", 1.30, 3, "Fúria Goblin"),
    "skeleton": ("defense", 1.40, 3, "Ossos"),
    "spider": ("speed", 1.30, 3, "Instinto"),
    "zombie": ("attack", 1.35, 3, "Fome"),
    "golem": ("defense", 1.60, 4, "Pele de Pedra"),
    "minotaur": ("attack", 1.50, 4, "Fúria do Labirinto"),
}

DEBUFFS = {
    "rat": ("defense", 0.75, 3, "Roído"),
    "bat": ("speed", 0.70, 3, "Eco Atordoante"),
    "goblin": ("defense", 0.75, 3, "Armadilha"),
    "skeleton": ("attack", 0.75, 3, "Maldição"),
    "spider": ("speed", 0.65, 3, "Teia"),
    "zombie": ("attack", 0.80, 3, "Podridão"),
    "golem": ("defense", 0.80, 3, "Peso"),
    "minotaur": ("attack", 0.65, 3, "Medo"),
}


def _weighted(weights, rng):
    total = sum(max(0.0, weight) for weight in weights)
    if total <= 0:
        return "attack"
    roll = rng.random() * total
    cumulative = 0.0
    for action, weight in zip(("attack", "defend", "buff", "debuff"),
                              weights):
        cumulative += max(0.0, weight)
        if roll < cumulative:
            return action
    return "attack"


def choose_action(combat, monster):
    """Retorna ``attack``, ``defend``, ``buff`` ou ``debuff``."""
    rng = combat.rng
    profile = PROFILES.get(monster.kind, PROFILES["goblin"])
    weights = list(profile)

    # Nao repete buffs que ja estao ativos.
    if monster.statuses.active():
        weights[2] *= 0.25
    # Nao repete o mesmo debuff.
    debuff = DEBUFFS.get(monster.kind)
    if debuff is not None:
        kind = debuff[0]
        if combat.player_statuses.active(kind):
            weights[3] *= 0.20
    # Inimigo ferido tende a se proteger.
    if monster.hp_ratio <= 0.30:
        weights[1] += 0.35
    # O Minotauro e agressivo e nunca entra em panico.
    if monster.is_pursuer():
        weights[1] *= 0.50

    return _weighted(weights, rng)


def buff_data(kind):
    return BUFFS.get(kind, BUFFS["goblin"])


def debuff_data(kind):
    return DEBUFFS.get(kind, DEBUFFS["goblin"])
