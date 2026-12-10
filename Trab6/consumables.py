"""Consumiveis: dados, validacao e efeitos.

Este modulo concentra tudo que um consumivel faz, tanto na exploracao
quanto no combate. ``main.py`` e ``combat.py`` apenas delegam para ca,
evitando uma cadeia de ``if item_id == ...`` espalhada pelo projeto.
"""

from __future__ import annotations

import config as C

CONSUMABLES = {
    "potion": {
        "name": "Poção de Cura",
        "scope": "both",
        "color": (220, 80, 100),
        "icon": "potion",
        "description": f"Recupera {int(C.POTION_HEAL_PCT * 100)}% "
                       "da vida máxima.",
    },
    "bomb": {
        "name": "Bomba",
        "scope": "combat",
        "color": (235, 120, 50),
        "icon": "bomb",
        "description": "Dano em todos os inimigos da sala.",
    },
    "elixir": {
        "name": "Elixir",
        "scope": "both",
        "color": (190, 80, 220),
        "icon": "elixir",
        "description": "Restaura toda a vida.",
    },
    "speed": {
        "name": "Poção de Velocidade",
        "scope": "both",
        "color": (90, 215, 180),
        "icon": "speed",
        "description": "Dobra a VEL de combate por alguns turnos.",
    },
    "sonar": {
        "name": "Sonar",
        "scope": "explore",
        "color": (80, 180, 240),
        "icon": "sonar",
        "description": "Revela o mapa inteiro do andar.",
    },
    "knife": {
        "name": "Faca de Arremesso",
        "scope": "combat",
        "color": (210, 210, 220),
        "icon": "knife",
        "description": "Dano forte em um único inimigo.",
    },
}

STACK_MAX = 99

SCOPE_LABELS = {
    "combat": "combate",
    "explore": "exploração",
    "both": "combate e exploração",
}


def info(item_id):
    return CONSUMABLES.get(item_id)


def scope_label(item_id):
    entry = info(item_id)
    return SCOPE_LABELS.get(entry["scope"], "?") if entry else "?"


def heal_amount(player):
    return max(1, int(player.max_hp * C.POTION_HEAL_PCT))


def bomb_damage(floor_number):
    return C.BOMB_BASE_DAMAGE + C.BOMB_FLOOR_DAMAGE * max(1, floor_number)


def knife_damage(floor_number):
    return C.KNIFE_BASE_DAMAGE + C.KNIFE_FLOOR_DAMAGE * max(1, floor_number)


# ---------------------------------------------------------------------------
# Exploracao
# ---------------------------------------------------------------------------
def can_use_explore(player, item_id, debug=False):
    entry = info(item_id)
    if entry is None:
        return False, "Item desconhecido."
    if not player.inventory.has(item_id):
        return False, "Este item não está na mochila."
    if entry["scope"] == "combat" and not debug:
        return False, f"{entry['name']} só funciona em combate."
    if item_id in ("potion", "elixir") and player.hp >= player.max_hp:
        return False, "Sua vida já está cheia."
    return True, ""


def use_explore(game, item_id):
    """Aplica o item fora de combate.

    Devolve ``(usou, mensagens)``. O item so e removido quando o efeito
    realmente acontece.
    """
    entry = info(item_id)
    player = game.player

    if item_id == "potion":
        amount = heal_amount(player)
        healed = player.heal(amount)
        return True, [f"Poção de Cura: +{healed} de vida."]

    if item_id == "elixir":
        healed = player.heal(player.max_hp)
        return True, [f"Elixir: vida totalmente restaurada (+{healed})."]

    if item_id == "speed":
        player.speed_boost_turns = C.SPEED_POTION_TURNS
        return True, [
            "Poção de Velocidade: VEL x2 em combate por "
            f"{C.SPEED_POTION_TURNS} turnos."
        ]

    if item_id == "sonar":
        hidden = [
            room for room in game.floor.rooms_list if not room.seen
        ]
        if not hidden:
            return False, ["O mapa já está todo revelado."]
        for room in game.floor.rooms_list:
            room.seen = True
        return True, ["Sonar: o mapa inteiro foi revelado."]

    if item_id in ("bomb", "knife"):
        # Fora de combate isso so acontece no modo debug (F6).
        if item_id == "bomb":
            damage = bomb_damage(game.floor_number)
            return True, [
                f"Bomba: {damage} de dano em todos os inimigos (debug)."
            ]
        damage = knife_damage(game.floor_number)
        return True, [
            f"Faca de Arremesso: {damage} de dano em um inimigo (debug)."
        ]

    return False, [f"{entry['name']} não teve efeito."]


# ---------------------------------------------------------------------------
# Combate
# ---------------------------------------------------------------------------
def can_use_combat(combat, item_id):
    entry = info(item_id)
    if entry is None:
        return False, "Item desconhecido."
    if not combat.player.inventory.has(item_id):
        return False, "Este item não está na mochila."
    if entry["scope"] == "explore":
        return False, "Este item não pode ser usado em combate."
    if item_id in ("potion", "elixir") \
            and combat.player.hp >= combat.player.max_hp:
        return False, "Sua vida já está cheia; guarde o item."
    if item_id == "knife" and combat.selected_monster is None:
        return False, "Não há alvo para a faca."
    return True, ""


def use_combat(combat, item_id):
    """Aplica o item dentro de um combate. Devolve a lista de mensagens."""
    entry = info(item_id)
    player = combat.player
    messages = []

    if item_id == "potion":
        amount = heal_amount(player)
        healed = player.heal(amount)
        messages.append(f"{entry['name']}: +{healed} de vida.")
    elif item_id == "elixir":
        healed = player.heal(player.max_hp)
        messages.append(
            f"{entry['name']}: vida totalmente restaurada (+{healed})."
        )
    elif item_id == "speed":
        player.speed_boost_turns = C.SPEED_POTION_TURNS
        messages.append(
            f"{entry['name']}: VEL x2 por {C.SPEED_POTION_TURNS} turnos."
        )
    elif item_id == "bomb":
        damage = bomb_damage(combat.floor_number)
        messages.append(
            f"{entry['name']}: {damage} de dano em todos os inimigos."
        )
        combat.damage_all(damage)
    elif item_id == "knife":
        target = combat.selected_monster
        if target is None:
            return ["Não há alvo para a faca."]
        damage = knife_damage(combat.floor_number)
        messages.append(
            f"{entry['name']}: {damage} de dano em {target.name}."
        )
        combat.damage_target(target, damage)
    else:
        return [f"{entry['name']} não tem efeito em combate."]

    return messages
