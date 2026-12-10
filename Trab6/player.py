"""Dados do jogador: atributos, equipamento, reserva e mochila."""

from __future__ import annotations

import config as C
import items
from items import (
    Equipment,
    EquipmentItem,
    Inventory,
    make_armor,
    make_weapon,
)


# Nível da melhoria de equipamento -> qualidade da peça inicial.
STARTING_EQUIPMENT_QUALITIES = ("rusty", "worn", "normal")


class Player:
    def __init__(self, upgrades=None):
        upgrades = upgrades or {}
        self.upgrades = dict(upgrades)

        # Nível e atributos base. A VEL cresce com o nível e o XP sobe
        # ao derrotar inimigos. O equipamento é encontrado nos baús: o
        # jogador começa sem arma para que cada peça de loot importe.
        self.level = 1 + int(upgrades.get("level", 0))
        self.base_max_hp = 100 + 15 * int(upgrades.get("vitality", 0))
        self.hp = self.base_max_hp
        self.base_attack = 10 + 2 * int(upgrades.get("blade", 0))
        self.base_defense = 5 + int(upgrades.get("armor", 0))
        self.base_vel = 8 + 2 * self.level + int(upgrades.get("speed", 0))

        self.xp = 0
        self.xp_next = C.PLAYER_XP_BASE

        self.equipment = Equipment()
        self.stored_weapon: EquipmentItem | None = None
        self.give_starting_equipment(upgrades)
        self.hp = self.max_hp
        # A Poção de Velocidade dura turnos e só altera a VEL de combate.
        self.speed_boost_turns = 0

        capacity = C.BACKPACK_SLOTS + int(upgrades.get("backpack", 0))
        self.inventory = Inventory(capacity)
        self.give_starting_kit(upgrades)

    # ------------------------------------------------------------------
    # Kit inicial
    # ------------------------------------------------------------------
    def give_starting_kit(self, upgrades=None):
        upgrades = upgrades or {}
        # Kit base (normalmente vazio) + uma unidade por melhoria de kit.
        for item_id, quantity in C.STARTING_KIT.items():
            if quantity > 0:
                self.inventory.add(item_id, quantity)
        for key, level in upgrades.items():
            if not key.startswith("kit_") or level <= 0:
                continue
            self.inventory.add(key[4:], int(level))

    @staticmethod
    def _starting_quality(upgrades, upgrade_id):
        level = int(upgrades.get(upgrade_id, 0))
        if level <= 0:
            return None
        index = min(level, len(STARTING_EQUIPMENT_QUALITIES)) - 1
        return STARTING_EQUIPMENT_QUALITIES[index]

    def give_starting_equipment(self, upgrades=None):
        """Equipamento inicial liberado pelas melhorias permanentes.

        O nível da melhoria define a qualidade: 1 enferrujado, 2 gasto
        e 3 normal.
        """
        upgrades = upgrades or {}

        quality = self._starting_quality(upgrades, "start_sword")
        if quality:
            self.equipment.place(make_weapon("sword", quality), "right")

        quality = self._starting_quality(upgrades, "start_shield")
        if quality:
            target = "left" if self.equipment.slots["left"] is None \
                else "right"
            self.equipment.place(make_weapon("shield", quality), target)

        for slot, upgrade_id in (
            ("head", "start_head"),
            ("body", "start_body"),
            ("legs", "start_legs"),
        ):
            quality = self._starting_quality(upgrades, upgrade_id)
            if quality:
                self.equipment.place(
                    make_armor(slot, "leather", quality), slot
                )

    # ------------------------------------------------------------------
    # Atributos calculados
    # ------------------------------------------------------------------
    @property
    def max_hp(self):
        return self.base_max_hp + self.equipment.total_hp

    @property
    def attack(self):
        return self.base_attack + self.equipment.total_attack

    @property
    def lifesteal(self):
        """Fração do dano causado convertida em cura."""
        return C.LIFESTEAL_PER_LEVEL * int(
            self.upgrades.get("lifesteal", 0)
        )

    @property
    def defense(self):
        return self.base_defense + self.equipment.total_defense

    @property
    def base_vel_total(self):
        return max(1, self.base_vel + self.equipment.total_vel)

    @property
    def vel(self):
        """VEL de exploração: não é afetada pela poção."""
        return self.base_vel_total

    @property
    def combat_vel(self):
        """VEL usada em combate; a poção dobra este valor."""
        value = self.base_vel_total
        if self.speed_boost_turns > 0:
            value *= 2
        return value

    @property
    def speed_boost_active(self):
        return self.speed_boost_turns > 0

    def advance_turns(self, turns=1):
        """Consome turnos da poção. Devolve True se o efeito acabou."""
        if turns <= 0 or self.speed_boost_turns <= 0:
            return False
        self.speed_boost_turns = max(0, self.speed_boost_turns - turns)
        return self.speed_boost_turns <= 0

    def totals(self):
        return {
            "atk": self.attack,
            "def": self.defense,
            "vel": self.base_vel_total,
            "hp": self.max_hp,
        }

    def _totals_for(self, equipment):
        return {
            "atk": self.base_attack + equipment.total_attack,
            "def": self.base_defense + equipment.total_defense,
            "vel": max(1, self.base_vel + equipment.total_vel),
            "hp": self.base_max_hp + equipment.total_hp,
        }

    # ------------------------------------------------------------------
    # Progressão
    # ------------------------------------------------------------------
    def gain_xp(self, amount):
        """Ganha XP e sobe de nível enquanto houver XP suficiente.

        Devolve uma lista de mensagens de level-up (vazia se não subiu).
        """
        amount = max(0, int(amount))
        self.xp += amount
        messages = []

        while self.xp >= self.xp_next:
            self.xp -= self.xp_next
            self.level += 1
            self.base_max_hp += 12
            self.base_attack += 2
            self.base_defense += 1
            self.base_vel += 2
            self.xp_next = int(self.xp_next * 1.5 + 15)
            healed = self.heal(max(20, int(self.max_hp * 0.30)))
            messages.append(
                f"Nível {self.level}! +12 HP máx., +2 ATQ, +1 DEF, "
                f"+2 VEL (+{healed} de vida)."
            )

        return messages

    # ------------------------------------------------------------------
    # Vida
    # ------------------------------------------------------------------
    def heal(self, amount):
        before = self.hp
        self.hp = min(self.max_hp, self.hp + max(0, amount))
        return self.hp - before

    def take_damage(self, amount):
        self.hp = max(0, self.hp - max(0, amount))
        return self.hp <= 0

    # ------------------------------------------------------------------
    # Equipamento
    # ------------------------------------------------------------------
    def can_equip(self, item, target):
        """Valida um destino de equipamento sem alterar o jogador."""
        if target == "stored":
            if item.is_hand:
                return True, ""
            return False, "Só armas e escudos podem ir para a reserva."

        if item.is_armor:
            if target != item.slot:
                return False, "Esta armadura vai em outro slot."
            return True, ""

        if not item.is_hand:
            return False, "Este item não pode ser equipado."

        if target not in ("right", "left"):
            return False, "Escolha a mão direita ou a esquerda."

        if item.two_handed:
            if self.equipment.slots["right"] is not None \
                    and self.equipment.slots["left"] is not None:
                return (
                    False,
                    "Libere uma das mãos (TAB > Descartar) para equipar "
                    "esta arma de duas mãos.",
                )

        return True, ""

    def preview_equip(self, item, target):
        """Prévia da troca: atributos antes/depois e item deslocado."""
        before = self.totals()
        valid, reason = self.can_equip(item, target)

        if not valid:
            return {
                "before": before,
                "after": before,
                "displaced": [],
                "valid": False,
                "reason": reason,
            }

        if target == "stored":
            after = dict(before)
            displaced = (
                [self.stored_weapon] if self.stored_weapon is not None else []
            )
        else:
            equipment = self.equipment.copy()
            displaced = equipment.place(item, target)
            after = self._totals_for(equipment)

        return {
            "before": before,
            "after": after,
            "displaced": displaced,
            "valid": True,
            "reason": "",
        }

    def apply_equip(self, item, target):
        """Equipa de verdade. Devolve (itens_deslocados, erro)."""
        valid, reason = self.can_equip(item, target)
        if not valid:
            return [], reason

        if target == "stored":
            old = self.stored_weapon
            self.stored_weapon = item
            displaced = [old] if old is not None else []
        else:
            displaced = self.equipment.place(item, target)

        self.hp = min(self.hp, self.max_hp)
        return displaced, ""

    def move_hand_to_storage(self, hand):
        """Interage com uma mão.

        Mão ocupada: guarda o item na reserva (ou troca com a reserva).
        Mão vazia: equipa o item da reserva naquela mão.
        """
        if hand not in ("right", "left"):
            return False, "Escolha a mão direita ou a esquerda."

        item = self.equipment.item_at(hand)
        if item is None:
            if self.stored_weapon is None:
                return False, "Essa mão está vazia."
            return self.equip_from_storage(hand)

        stored = self.stored_weapon
        equipment = self.equipment.copy()

        # Libera a mão escolhida. Armas de duas mãos ocupam as duas mãos.
        equipment.slots[hand] = None
        if item.two_handed:
            equipment.slots["right"] = None
            equipment.slots["left"] = None

        if stored is not None:
            if stored.two_handed:
                if equipment.slots["right"] is not None \
                        or equipment.slots["left"] is not None:
                    return (
                        False,
                        "Libere as duas mãos para equipar a arma guardada.",
                    )
                equipment.place(stored, "right")
            else:
                if equipment.slots[hand] is None:
                    target = hand
                elif equipment.slots["right"] is None:
                    target = "right"
                elif equipment.slots["left"] is None:
                    target = "left"
                else:
                    target = hand
                equipment.place(stored, target)

        self.equipment = equipment
        self.stored_weapon = item
        self.hp = min(self.hp, self.max_hp)

        if stored is not None:
            return True, f"{item.name} foi para a reserva. {stored.name} foi equipado."
        return True, f"{item.name} foi para a reserva."

    def equip_from_storage(self, hand=None):
        """Equipa a arma da reserva na mão escolhida.

        Com ``hand=None``, prefere uma mão vazia (direita, depois
        esquerda). Se as duas estiverem ocupadas, troca a direita.
        """
        item = self.stored_weapon
        if item is None:
            return False, "A reserva está vazia."
        if not item.is_hand:
            return False, "A reserva só guarda armas e escudos."
        if hand not in ("right", "left"):
            hand = None

        if item.two_handed:
            if (
                self.equipment.slots["right"] is not None
                and self.equipment.slots["left"] is not None
            ):
                return (
                    False,
                    "Libere uma das mãos para equipar a arma da reserva.",
                )
            equipment = self.equipment.copy()
            displaced = equipment.place(item, "right")
            hand_label = ""
        else:
            equipment = self.equipment.copy()
            if hand is None:
                if equipment.slots["right"] is None:
                    hand = "right"
                elif equipment.slots["left"] is None:
                    hand = "left"
                else:
                    hand = "right"
            displaced = equipment.place(item, hand)
            hand_label = " na mão direita" if hand == "right" \
                else " na mão esquerda"

        self.equipment = equipment
        self.stored_weapon = displaced[0] if displaced else None
        self.hp = min(self.hp, self.max_hp)

        if self.stored_weapon is not None:
            return (
                True,
                f"{item.name} foi equipado{hand_label}. "
                f"{self.stored_weapon.name} foi para a reserva.",
            )
        return True, f"{item.name} foi equipado{hand_label}."
