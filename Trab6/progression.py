"""Progresso permanente: pontos, melhorias e salvamento em JSON.

A tela inicial usa este módulo para mostrar os pontos e permitir comprar
melhorias. O progresso é salvo automaticamente quando uma melhoria é
comprada e quando uma run termina (morte ou saída confirmada).
"""

from __future__ import annotations

import json
import os

import config as C


# ---------------------------------------------------------------------------
# Definições das melhorias
# ---------------------------------------------------------------------------
# ``base`` é o custo do primeiro nível e ``step`` o aumento por nível.
UPGRADE_LIST = [
    {
        "id": "vitality", "name": "Vitalidade", "category": "Atributos",
        "desc": "+15 de HP máximo inicial.", "max": 10,
        "base": 30, "step": 20,
    },
    {
        "id": "blade", "name": "Ataque base", "category": "Atributos",
        "desc": "+2 de ataque base.", "max": 10,
        "base": 35, "step": 25,
    },
    {
        "id": "armor", "name": "Defesa base", "category": "Atributos",
        "desc": "+1 de defesa base.", "max": 10,
        "base": 35, "step": 25,
    },
    {
        "id": "speed", "name": "Velocidade base", "category": "Atributos",
        "desc": "+1 de VEL base.", "max": 10,
        "base": 30, "step": 20,
    },
    {
        "id": "lifesteal", "name": "Roubo de vida",
        "category": "Atributos",
        "desc": "+4% do dano causado vira cura.", "max": 5,
        "base": 60, "step": 50,
    },
    {
        "id": "backpack", "name": "Mochila maior", "category": "Atributos",
        "desc": "+1 espaço na mochila.", "max": 12,
        "base": 20, "step": 15,
    },
    {
        "id": "xp_gain", "name": "Aprendizado", "category": "Progressão",
        "desc": "+10% de XP ganho.", "max": 5,
        "base": 40, "step": 30,
    },
    {
        "id": "loot", "name": "Baú melhorado", "category": "Progressão",
        "desc": "Baús com itens melhores.", "max": 5,
        "base": 45, "step": 35,
    },
    {
        "id": "time", "name": "Mais tempo", "category": "Progressão",
        "desc": "+5 turnos antes do Minotauro.", "max": 5,
        "base": 30, "step": 25,
    },
    {
        "id": "flee", "name": "Fuga melhorada", "category": "Progressão",
        "desc": "+6% de chance de fuga.", "max": 5,
        "base": 30, "step": 25,
    },
    {
        "id": "points", "name": "Multiplicador de pontos",
        "category": "Progressão", "desc": "+10% de pontos ao fim da run.",
        "max": 5, "base": 60, "step": 50,
    },
    {
        "id": "vision", "name": "Visão melhor", "category": "Utilidades",
        "desc": "Revela salas 1 casa mais longe.", "max": 2,
        "base": 80, "step": 120,
    },
    {
        "id": "exit_sense", "name": "Sentido da saída",
        "category": "Utilidades", "desc": "Mostra a direção da saída.",
        "max": 1, "base": 70, "step": 0,
    },
    {
        "id": "button_sense", "name": "Localizar o botão",
        "category": "Utilidades", "desc": "Mostra a direção do botão.",
        "max": 1, "base": 60, "step": 0,
    },
    {
        "id": "kit_potion", "name": "Kit: Poção de Cura",
        "category": "Kit inicial", "desc": "Começa com +1 Poção de Cura.",
        "max": 1, "base": 25, "step": 0,
    },
    {
        "id": "kit_bomb", "name": "Kit: Bomba", "category": "Kit inicial",
        "desc": "Começa com +1 Bomba.", "max": 1,
        "base": 30, "step": 0,
    },
    {
        "id": "kit_elixir", "name": "Kit: Elixir", "category": "Kit inicial",
        "desc": "Começa com +1 Elixir.", "max": 1,
        "base": 40, "step": 0,
    },
    {
        "id": "kit_speed", "name": "Kit: Velocidade",
        "category": "Kit inicial", "desc": "Começa com +1 Poção de Velocidade.",
        "max": 1, "base": 35, "step": 0,
    },
    {
        "id": "kit_sonar", "name": "Kit: Sonar", "category": "Kit inicial",
        "desc": "Começa com +1 Sonar.", "max": 1,
        "base": 45, "step": 0,
    },
    {
        "id": "kit_knife", "name": "Kit: Faca de Arremesso",
        "category": "Kit inicial", "desc": "Começa com +1 Faca de Arremesso.",
        "max": 1, "base": 30, "step": 0,
    },
    {
        "id": "start_sword", "name": "Equip.: Espada",
        "category": "Equipamento inicial",
        "desc": "Nível 1 enferrujada • 2 gasta • 3 normal.",
        "max": 3, "base": 60, "step": 45,
    },
    {
        "id": "start_shield", "name": "Equip.: Escudo",
        "category": "Equipamento inicial",
        "desc": "Nível 1 enferrujado • 2 gasto • 3 normal.",
        "max": 3, "base": 50, "step": 40,
    },
    {
        "id": "start_head", "name": "Equip.: Capuz",
        "category": "Equipamento inicial",
        "desc": "Nível 1 enferrujado • 2 gasto • 3 normal.",
        "max": 3, "base": 40, "step": 30,
    },
    {
        "id": "start_body", "name": "Equip.: Peitoral",
        "category": "Equipamento inicial",
        "desc": "Nível 1 enferrujado • 2 gasto • 3 normal.",
        "max": 3, "base": 70, "step": 50,
    },
    {
        "id": "start_legs", "name": "Equip.: Calças",
        "category": "Equipamento inicial",
        "desc": "Nível 1 enferrujada • 2 gasta • 3 normal.",
        "max": 3, "base": 50, "step": 40,
    },
]

UPGRADES = {entry["id"]: entry for entry in UPGRADE_LIST}

# Ordem das abas no menu inicial.
CATEGORY_ORDER = [
    "Atributos",
    "Progressão",
    "Utilidades",
    "Kit inicial",
    "Equipamento inicial",
]

DEFAULT_SAVE = os.path.join(C.BASE_DIR, "progress.json")


def save_path():
    return os.environ.get("TRAB6_PROGRESS", DEFAULT_SAVE)


def upgrade_cost(upgrade_id, level):
    entry = UPGRADES[upgrade_id]
    return int(entry["base"] + entry["step"] * int(level))


# ---------------------------------------------------------------------------
# Perfil
# ---------------------------------------------------------------------------
class Profile:
    def __init__(self, data=None, path=None):
        if not isinstance(data, dict):
            data = {}
        self.path = path
        self.points = max(0, int(data.get("points", 0)))
        self.earned = max(0, int(data.get("earned", 0)))
        self.runs = max(0, int(data.get("runs", 0)))
        self.wins = max(0, int(data.get("wins", 0)))
        self.best_floor = max(0, int(data.get("best_floor", 0)))
        self.best_level = max(1, int(data.get("best_level", 1)))
        # A Dungeon Infinita só abre depois de vencer o modo normal.
        self.infinite_unlocked = (
            bool(data.get("infinite_unlocked", False)) or self.wins > 0
        )
        self.upgrades = {}
        stored_upgrades = data.get("upgrades")
        if not isinstance(stored_upgrades, dict):
            stored_upgrades = {}
        for key, value in stored_upgrades.items():
            entry = UPGRADES.get(key)
            if entry is None:
                continue
            self.upgrades[key] = max(0, min(int(entry["max"]), int(value)))

    # ------------------------------------------------------------------
    # Carregamento / salvamento
    # ------------------------------------------------------------------
    @classmethod
    def load(cls, path=None):
        path = path or save_path()
        data = None
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            data = None
        return cls(data, path=path)

    def save(self):
        if self.path is None:
            return False
        directory = os.path.dirname(self.path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        payload = {
            "points": self.points,
            "earned": self.earned,
            "runs": self.runs,
            "wins": self.wins,
            "best_floor": self.best_floor,
            "best_level": self.best_level,
            "infinite_unlocked": self.infinite_unlocked,
            "upgrades": dict(self.upgrades),
        }
        temporary = self.path + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
            return True
        except OSError:
            return False

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def level(self, upgrade_id):
        return int(self.upgrades.get(upgrade_id, 0))

    @property
    def total_level(self):
        return sum(self.upgrades.values())

    def upgrades_dict(self):
        """Formato esperado pelo ``Player`` (só níveis acima de zero)."""
        return {
            key: value for key, value in self.upgrades.items() if value > 0
        }

    def cost(self, upgrade_id):
        entry = UPGRADES.get(upgrade_id)
        if entry is None:
            return None
        level = self.level(upgrade_id)
        if level >= entry["max"]:
            return None
        return upgrade_cost(upgrade_id, level)

    def can_buy(self, upgrade_id):
        cost = self.cost(upgrade_id)
        return cost is not None and self.points >= cost

    # ------------------------------------------------------------------
    # Alterações
    # ------------------------------------------------------------------
    def add_points(self, amount):
        amount = max(0, int(amount))
        self.points += amount
        self.earned += amount
        self.save()
        return amount

    def buy(self, upgrade_id):
        entry = UPGRADES.get(upgrade_id)
        if entry is None:
            return False, "Melhoria desconhecida."
        level = self.level(upgrade_id)
        if level >= entry["max"]:
            return False, f"{entry['name']} já está no máximo."
        cost = upgrade_cost(upgrade_id, level)
        if self.points < cost:
            return (
                False,
                f"Faltam {cost - self.points} pontos para {entry['name']}.",
            )
        self.points -= cost
        self.upgrades[upgrade_id] = level + 1
        self.save()
        return (
            True,
            f"{entry['name']} agora está no nível {level + 1}.",
        )

    def record_run(self, floor_number, level, victory, mode="normal"):
        self.runs += 1
        self.best_floor = max(self.best_floor, int(floor_number))
        self.best_level = max(self.best_level, int(level))
        if victory:
            self.wins += 1
            if mode == "normal":
                self.infinite_unlocked = True
        self.save()
