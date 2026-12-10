"""Itens de equipamento, consumíveis, mochila e geração de loot.

Parte 3: armas de uma e duas mãos, escudos, armaduras por material,
qualidades, mochila de consumíveis (cada unidade aparece separada) e um
slot de reserva para guardar uma arma. A Parte 4 usa esses valores no
combate por turnos.
"""

from __future__ import annotations

from dataclasses import dataclass
import random

from consumables import CONSUMABLES, STACK_MAX


# ---------------------------------------------------------------------------
# Qualidade
# ---------------------------------------------------------------------------
# (masculino, feminino, multiplicador, cor, masculino plural, feminino plural)
QUALITIES = {
    "rusty": ("Enferrujado", "Enferrujada", 0.70, (160, 128, 98),
              "Enferrujados", "Enferrujadas"),
    "worn": ("Gasto", "Gasta", 0.85, (178, 156, 125),
             "Gastos", "Gastas"),
    "normal": ("Normal", "Normal", 1.00, (225, 228, 238),
               "Normais", "Normais"),
    "good": ("Bom", "Boa", 1.15, (88, 216, 245),
             "Bons", "Boas"),
    "great": ("Ótimo", "Ótima", 1.30, (90, 230, 125),
              "Ótimos", "Ótimas"),
}

QUALITY_ORDER = ("rusty", "worn", "normal", "good", "great")


# ---------------------------------------------------------------------------
# Materiais de armadura
# ---------------------------------------------------------------------------
MATERIALS = {
    "leather": {
        "name": "Couro",
        "defense": 2,
        "vel": 0,
        "color": (150, 112, 78),
    },
    "chainmail": {
        "name": "Malha",
        "defense": 4,
        "vel": -1,
        "color": (152, 164, 180),
    },
    "metal": {
        "name": "Diamante",
        "defense": 7,
        "vel": -2,
        "color": (92, 205, 238),
    },
    "mithril": {
        "name": "Mithril",
        "defense": 10,
        "vel": 1,
        "color": (90, 230, 125),
    },
}

# O Mithril é lendário: 1% dos baús.
MATERIAL_WEIGHTS = (
    ("leather", 40),
    ("chainmail", 34),
    ("metal", 25),
    ("mithril", 1),
)


# ---------------------------------------------------------------------------
# Armas
# ---------------------------------------------------------------------------
WEAPONS = {
    "sword": {
        "name": "Espada", "gender": "f", "attack": 8, "defense": 2,
        "vel": 0, "hands": 1, "weight": 20, "icon": "sword",
    },
    "hammer": {
        "name": "Martelo", "gender": "m", "attack": 10, "defense": 0,
        "vel": -1, "hands": 1, "weight": 15, "icon": "hammer",
    },
    "axe": {
        "name": "Machado", "gender": "m", "attack": 9, "defense": 0,
        "vel": 0, "hands": 1, "weight": 15, "icon": "axe",
    },
    "dagger": {
        "name": "Adaga", "gender": "f", "attack": 6, "defense": 0,
        "vel": 2, "hands": 1, "weight": 16, "icon": "dagger",
    },
    "shield": {
        "name": "Escudo", "gender": "m", "attack": 3, "defense": 8,
        "vel": -1, "hands": 1, "weight": 10, "icon": "shield",
    },
    "greatsword": {
        "name": "Espada de Duas Mãos", "gender": "f", "attack": 15,
        "defense": 3, "vel": -2, "hands": 2, "weight": 9, "icon": "sword2",
    },
    "spear": {
        "name": "Lança", "gender": "f", "attack": 12, "defense": 1,
        "vel": -1, "hands": 2, "weight": 9, "icon": "spear",
    },
    "battleaxe": {
        "name": "Machado de Batalha", "gender": "m", "attack": 17,
        "defense": 0, "vel": -3, "hands": 2, "weight": 6, "icon": "axe2",
    },
}


# ---------------------------------------------------------------------------
# Armaduras
# ---------------------------------------------------------------------------
ARMOR_INFO = {
    "head": {
        "label": "Cabeça", "factor": 0.55, "weight": 34,
        "gender": "m", "plural": False,
    },
    "body": {
        "label": "Corpo", "factor": 1.00, "weight": 40,
        "gender": "m", "plural": False,
    },
    "legs": {
        "label": "Calças", "factor": 0.80, "weight": 26,
        "gender": "f", "plural": True,
    },
}


# ---------------------------------------------------------------------------
# Item de equipamento
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class EquipmentItem:
    kind: str
    name: str
    slot: str                 # head, body, legs ou hand
    attack: int = 0
    defense: int = 0
    vel: int = 0
    hp: int = 0
    hands: int = 1
    quality: str = "normal"
    material: str | None = None
    icon: str = "sword"
    gender: str = "m"
    plural: bool = False

    @property
    def two_handed(self):
        return self.is_hand and self.hands == 2

    @property
    def is_hand(self):
        return self.slot == "hand"

    @property
    def is_armor(self):
        return self.slot in ("head", "body", "legs")

    @property
    def quality_name(self):
        if self.plural:
            index = 4 if self.gender == "m" else 5
        else:
            index = 0 if self.gender == "m" else 1
        return QUALITIES[self.quality][index]

    @property
    def quality_color(self):
        return QUALITIES[self.quality][3]

    @property
    def material_name(self):
        if self.material is None:
            return None
        return MATERIALS[self.material]["name"]

    @property
    def material_color(self):
        if self.material is None:
            return (170, 175, 190)
        return MATERIALS[self.material]["color"]

    @property
    def hand_label(self):
        if not self.is_hand:
            return ""
        return "Duas mãos" if self.two_handed else "Uma mão"

    @property
    def slot_label(self):
        if self.is_armor:
            return ARMOR_INFO[self.slot]["label"]
        return "Mão"


# ---------------------------------------------------------------------------
# Criação de itens
# ---------------------------------------------------------------------------
def _scale(value, multiplier):
    """Multiplica e arredonda afastando do zero."""
    if value == 0:
        return 0
    scaled = value * multiplier
    if scaled >= 0:
        return int(scaled + 0.5)
    return int(scaled - 0.5)


def make_weapon(kind, quality):
    info = WEAPONS[kind]
    mult = QUALITIES[quality][2]
    attack = _scale(info["attack"], mult)
    defense = _scale(info["defense"], mult)
    name = info["name"]
    if quality != "normal":
        name = f"{name} {QUALITIES[quality][0 if info['gender'] == 'm' else 1]}"
    return EquipmentItem(
        kind=kind,
        name=name,
        slot="hand",
        attack=attack,
        defense=defense,
        vel=info["vel"],
        hands=info["hands"],
        quality=quality,
        icon=info["icon"],
        gender=info["gender"],
    )


def make_armor(slot, material, quality):
    info = ARMOR_INFO[slot]
    material_info = MATERIALS[material]
    mult = QUALITIES[quality][2]

    if slot == "head":
        piece = "Capuz" if material == "leather" else "Elmo"
    elif slot == "body":
        piece = "Peitoral"
    else:
        piece = "Calças"

    defense = _scale(material_info["defense"] * info["factor"], mult)
    vel = _scale(material_info["vel"], info["factor"])

    name = f"{piece} de {material_info['name']}"
    if quality != "normal":
        if info["plural"]:
            index = 4 if info["gender"] == "m" else 5
        else:
            index = 0 if info["gender"] == "m" else 1
        name = f"{name} {QUALITIES[quality][index]}"

    return EquipmentItem(
        kind=f"armor_{slot}",
        name=name,
        slot=slot,
        defense=defense,
        vel=vel,
        quality=quality,
        material=material,
        icon=slot,
        gender=info["gender"],
        plural=info["plural"],
    )


# ---------------------------------------------------------------------------
# Loot
# ---------------------------------------------------------------------------
def _weighted_choice(rng, weighted):
    total = sum(weight for _value, weight in weighted)
    roll = rng.uniform(0, total)
    acc = 0.0
    for value, weight in weighted:
        acc += weight
        if roll <= acc:
            return value
    return weighted[-1][0]


def _quality_weights(floor_number):
    if floor_number <= 3:
        return (
            ("rusty", 32),
            ("worn", 28),
            ("normal", 24),
            ("good", 10),
            ("great", 6),
        )
    if floor_number <= 6:
        return (
            ("rusty", 20),
            ("worn", 26),
            ("normal", 28),
            ("good", 16),
            ("great", 10),
        )
    return (
        ("rusty", 10),
        ("worn", 20),
        ("normal", 30),
        ("good", 22),
        ("great", 18),
    )


def random_loot(floor_number, rng=None, luck=0):
    """Gera uma arma ou armadura de baú.

    ``luck`` vem da melhoria "Baú melhorado" e desloca as chances para
    qualidades melhores sem remover as ruins do sorteio.
    """
    rng = rng or random
    weights = list(_quality_weights(floor_number))
    luck = max(0, int(luck))
    if luck:
        adjusted = []
        for quality, weight in weights:
            index = QUALITY_ORDER.index(quality)
            factor = 1.0 + 0.22 * luck * (index - 2)
            adjusted.append((quality, max(1.0, weight * factor)))
        weights = adjusted
    quality = _weighted_choice(rng, weights)

    if rng.random() < 0.50:
        weapon_kind = _weighted_choice(
            rng, [(kind, info["weight"]) for kind, info in WEAPONS.items()]
        )
        return make_weapon(weapon_kind, quality)

    slot = _weighted_choice(
        rng, [(slot, info["weight"]) for slot, info in ARMOR_INFO.items()]
    )
    material = _weighted_choice(rng, MATERIAL_WEIGHTS)
    return make_armor(slot, material, quality)


def random_consumable_drop(floor_number, rng=None):
    """Consumível deixado por um inimigo derrotado."""
    rng = rng or random
    weighted = [
        ("potion", 48),
        ("bomb", 18),
        ("knife", 12),
        ("speed", 8),
        ("elixir", 8 + min(6, floor_number)),
        ("sonar", 4),
    ]
    return _weighted_choice(rng, weighted)


# ---------------------------------------------------------------------------
# Consumíveis
# ---------------------------------------------------------------------------
# Os dados ficam em ``consumables.py``. Reexportamos os nomes para manter
# compatibilidade com o restante do projeto e com os testes antigos.


class Inventory:
    """Mochila de consumíveis.

    A capacidade conta a **quantidade** de itens, não os tipos: cada
    unidade ocupa um espaço, então 12 poções enchem a mochila. Stacks
    continuam agrupando o mesmo tipo na interface.
    """

    def __init__(self, capacity):
        self.capacity = max(0, int(capacity))
        self.stacks: dict[str, int] = {}

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def count(self, item_id):
        return self.stacks.get(item_id, 0)

    def has(self, item_id):
        return self.count(item_id) > 0

    def total_items(self):
        return sum(self.stacks.values())

    def stack_count(self):
        return len(self.stacks)

    def free_slots(self):
        return max(0, self.capacity - self.total_items())

    def list_items(self):
        return list(self.stacks.items())

    def unit_list(self):
        """Um item por unidade, na ordem em que entraram na mochila.

        A mochila não empilha visualmente: duas poções viram duas linhas.
        """
        return [
            item_id
            for item_id, quantity in self.stacks.items()
            for _ in range(quantity)
        ]

    # ------------------------------------------------------------------
    # Alterações
    # ------------------------------------------------------------------
    def add(self, item_id, qty=1):
        if item_id not in CONSUMABLES or qty <= 0:
            return False

        current = self.stacks.get(item_id, 0)
        if self.total_items() + qty > self.capacity:
            return False
        if current + qty > STACK_MAX:
            return False

        self.stacks[item_id] = current + qty
        return True

    def remove(self, item_id, qty=1):
        current = self.stacks.get(item_id, 0)
        if qty <= 0 or current < qty:
            return False

        current -= qty
        if current:
            self.stacks[item_id] = current
        else:
            del self.stacks[item_id]
        return True

    def clear(self):
        self.stacks.clear()


# ---------------------------------------------------------------------------
# Equipamento
# ---------------------------------------------------------------------------
class Equipment:
    """Cinco slots: cabeça, corpo, calças, mão direita e mão esquerda."""

    SLOTS = ("head", "body", "legs", "right", "left")

    def __init__(self):
        self.slots = {slot: None for slot in self.SLOTS}

    def copy(self):
        new = Equipment()
        new.slots = dict(self.slots)
        return new

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def item_at(self, slot):
        return self.slots.get(slot)

    def equipped_items(self):
        return [item for item in self.slots.values() if item is not None]

    def has_two_handed(self):
        return any(item.two_handed for item in self.equipped_items())

    @property
    def total_attack(self):
        return sum(item.attack for item in self.equipped_items())

    @property
    def total_defense(self):
        return sum(item.defense for item in self.equipped_items())

    @property
    def total_vel(self):
        return sum(item.vel for item in self.equipped_items())

    @property
    def total_hp(self):
        return sum(item.hp for item in self.equipped_items())

    # ------------------------------------------------------------------
    # Colocação
    # ------------------------------------------------------------------
    def place(self, item, target):
        """Coloca o item e devolve a lista de itens deslocados.

        Armas de duas mãos ocupam as duas mãos. Uma arma de uma mão
        colocada em uma mão livre de uma arma de duas mãos desloca a arma
        de duas mãos (que volta para o baú ou para a reserva).
        """
        if item.is_armor:
            old = self.slots.get(target)
            self.slots[target] = item
            return [old] if old is not None else []

        if not item.is_hand:
            return []

        if item.two_handed:
            displaced = [
                old for old in (self.slots["right"], self.slots["left"])
                if old is not None
            ]
            self.slots["right"] = item
            self.slots["left"] = None
            return displaced

        # Arma de uma mão.
        target = "left" if target == "left" else "right"
        displaced = []
        if target == "left" and self.slots["right"] is not None \
                and self.slots["right"].two_handed:
            displaced.append(self.slots["right"])
            self.slots["right"] = None

        old = self.slots[target]
        if old is not None:
            displaced.append(old)
        self.slots[target] = item
        return displaced
