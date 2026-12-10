"""Combate por turnos com ordem baseada em velocidade.

A fila de turnos fica em ``timeline.py``: cada combatente tem um relogio
proprio e age quando chega a sua vez. Assim, inimigos rapidos podem agir
duas vezes antes do proximo turno do jogador. O HUD mostra os proximos
cinco turnos.

Os inimigos decidem entre atacar, defender, se fortalecer (buff) e
enfraquecer o jogador (debuff). A decisao fica em ``enemy_ai.py``.
"""

from __future__ import annotations

import random

import config as C
import consumables
import enemy_ai
from status import StatusSet
from timeline import TurnOrder


class Combat:
    def __init__(self, player, monsters, floor_number, can_flee=True,
                 rng=None, on_log=None):
        self.player = player
        self.monsters = [monster for monster in monsters if monster.alive]
        self.floor_number = max(1, int(floor_number))
        self.can_flee = can_flee
        self.rng = rng or random.Random()
        self.on_log = on_log

        self.round = 1
        self.over = False
        self.outcome = None       # win / flee / dead
        self.defending = False
        self.target_index = 0
        self.log = []
        # Tentativas de fuga no combate atual (a chance cresce a cada uma).
        self.flee_attempts = 0

        self.player_statuses = StatusSet()

        for monster in self.monsters:
            monster.statuses.clear()
            monster.defending = False

        self.timeline = TurnOrder(
            player,
            self.monsters,
            player_speed=lambda: self.effective_vel,
            monster_speed=self._monster_speed,
        )

        names = ", ".join(monster.name for monster in self.monsters)
        verb = "bloqueiam" if len(self.monsters) > 1 else "bloqueia"
        self.add(f"{names} {verb} o caminho. Combate iniciado.")

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def add(self, text):
        self.log.append(text)
        if len(self.log) > 14:
            self.log.pop(0)
        if self.on_log is not None:
            self.on_log(text)

    @property
    def living_monsters(self):
        return [monster for monster in self.monsters if monster.alive]

    @property
    def selected_monster(self):
        living = self.living_monsters
        if not living:
            return None
        if self.target_index >= len(living):
            self.target_index = 0
        return living[self.target_index]

    def select_target(self, index):
        living = self.living_monsters
        if 0 <= index < len(living):
            self.target_index = index
            return True
        return False

    def select_target_by_object(self, monster):
        living = self.living_monsters
        for index, candidate in enumerate(living):
            if candidate is monster:
                self.target_index = index
                return True
        return False

    @property
    def player_turn_ready(self):
        return not self.over and self.timeline.player_turn_ready

    @property
    def can_flee_now(self):
        return bool(self.can_flee)

    def has_pursuer(self):
        return any(monster.is_pursuer() for monster in self.living_monsters)

    def _finish(self, outcome):
        self.over = True
        self.outcome = outcome

    # ------------------------------------------------------------------
    # Atributos efetivos (equipamento + status)
    # ------------------------------------------------------------------
    @property
    def effective_attack(self):
        value = self.player.attack * self._player_multiplier("attack")
        return max(1, int(round(value)))

    @property
    def effective_defense(self):
        value = self.player.defense * self._player_multiplier("defense")
        return max(0, int(round(value)))

    @property
    def effective_vel(self):
        value = self.player.combat_vel * self._player_multiplier("speed")
        return max(1.0, float(value))

    def _player_multiplier(self, kind):
        """Debuffs de varios inimigos nao se acumulam sem limite."""
        return max(0.60, self.player_statuses.multiplier(kind))

    def _monster_speed(self, monster):
        value = monster.speed * monster.statuses.multiplier("speed")
        return max(0.5, float(value))

    def _monster_defense(self, monster):
        value = monster.defense * monster.statuses.multiplier("defense")
        return max(0.0, float(value))

    def flee_chance(self):
        living = self.living_monsters
        if not living:
            return 0.0
        # Melhoria permanente "Fuga melhorada".
        bonus = C.FLEE_UPGRADE_BONUS * int(
            getattr(self.player, "upgrades", {}).get("flee", 0)
        )
        if self.has_pursuer():
            # Contra o Minotauro a chance começa baixa e sobe a cada
            # tentativa: 25%, 30%, 35%, 40%...
            chance = C.PURSUER_FLEE_BASE + C.PURSUER_FLEE_STEP * (
                self.flee_attempts
            ) + bonus
            return min(C.PURSUER_FLEE_MAX, chance)
        fastest = max(self._monster_speed(monster) for monster in living)
        chance = (
            C.FLEE_BASE_CHANCE
            + 0.05 * (self.effective_vel - fastest)
            + bonus
        )
        return max(0.10, min(0.95, chance))
    # ------------------------------------------------------------------
    # Dano
    # ------------------------------------------------------------------
    def _player_attack_damage(self, monster):
        raw = self.effective_attack + self.rng.randint(0, 2)
        defense = self._monster_defense(monster)
        blocked = False
        if monster.defending:
            block = defense * C.MONSTER_BLOCK_MULTIPLIER
            if block >= raw:
                return 0, False, True
            damage = max(1, int(round(raw - block)))
        else:
            # Mitigacao percentual: defesa alta reduz, mas nunca torna o
            # inimigo completamente imune a um ataque normal.
            mitigation = 100.0 / (100.0 + defense * C.DEFENSE_MITIGATION)
            damage = max(1, int(round(raw * mitigation)))

        critical = self.rng.random() < C.CRIT_CHANCE
        if critical:
            damage = int(round(damage * C.CRIT_MULTIPLIER))

        damage = max(1, int(round(
            damage * getattr(monster, "damage_taken_multiplier", 1.0)
        )))
        cap = getattr(monster, "max_damage_per_hit", 0)
        if cap:
            damage = min(damage, max(1, int(cap)))
        return max(1, damage), critical, blocked

    def _monster_attack_damage(self, monster):
        raw = (
            monster.attack * monster.statuses.multiplier("attack")
            + self.rng.randint(0, 2)
        )
        if self.defending:
            block = self.effective_defense * C.PLAYER_BLOCK_MULTIPLIER
            if block >= raw:
                return 0
            return max(1, int(round(raw - block)))
        mitigation = 100.0 / (100.0 + self.effective_defense * C.DEFENSE_MITIGATION)
        return max(1, int(round(raw * mitigation)))

    # ------------------------------------------------------------------
    # Acoes publicas do jogador
    # ------------------------------------------------------------------
    def player_attack(self):
        if not self.player_turn_ready:
            return False
        self._begin_player_turn()
        target = self.selected_monster
        if target is not None:
            damage, critical, blocked = self._player_attack_damage(target)
            if blocked:
                self.add(f"{target.name} bloqueia seu golpe com a guarda.")
            else:
                suffix = " (crítico!)" if critical else ""
                if damage > 0 and getattr(
                    target, "damage_taken_multiplier", 1.0
                ) < 1.0:
                    suffix += " — parte do dano é absorvida"
                self.add(
                    f"Você ataca {target.name}: {damage} de dano{suffix}."
                )
                dealt = self.damage_target(
                    target, damage, apply_multiplier=False
                )
                steal = getattr(self.player, "lifesteal", 0.0)
                if dealt and steal > 0:
                    healed = self.player.heal(
                        max(1, int(round(dealt * steal)))
                    )
                    if healed:
                        self.add(
                            f"Roubo de vida: você recupera {healed} de vida."
                        )
        self._end_player_turn()
        return True

    def player_defend(self):
        if not self.player_turn_ready:
            return False
        self._begin_player_turn()
        self.add(
            "Você assume postura defensiva. "
            "A armadura bloqueia golpes mais fracos que a guarda."
        )
        self._end_player_turn(used_defend=True)
        return True

    def player_use_item(self, item_id):
        if not self.player_turn_ready:
            return False
        usable, reason = self.can_use_item(item_id)
        if not usable:
            self.add(reason)
            return False

        self._begin_player_turn()
        if not self.player.inventory.remove(item_id, 1):
            self.add("Este item não está disponível.")
            return False
        for message in consumables.use_combat(self, item_id):
            self.add(message)
        self._end_player_turn()
        return True

    def player_flee(self):
        if not self.player_turn_ready:
            return False
        if not self.can_flee:
            self.add("Não há para onde fugir desta sala.")
            return False

        self._begin_player_turn()
        chance = self.flee_chance()
        self.flee_attempts += 1
        if self.rng.random() < chance:
            self.add(f"Fuga bem-sucedida ({chance * 100:.0f}%).")
            self._finish("flee")
            self.defending = False
            return True

        next_chance = self.flee_chance()
        suffix = ""
        if self.has_pursuer():
            suffix = f" Próxima tentativa: {next_chance * 100:.0f}%."
        self.add(f"Fuga falhou ({chance * 100:.0f}%).{suffix}")
        self._end_player_turn()
        return True

    # ------------------------------------------------------------------
    # Itens
    # ------------------------------------------------------------------
    def can_use_item(self, item_id):
        return consumables.can_use_combat(self, item_id)

    def damage_all(self, damage):
        for monster in list(self.living_monsters):
            self.damage_target(monster, damage)

    def damage_target(self, monster, damage, apply_multiplier=True):
        if not monster.alive:
            return 0
        amount = max(0, int(damage))
        if apply_multiplier:
            amount = int(round(
                amount * getattr(monster, "damage_taken_multiplier", 1.0)
            ))
        cap = getattr(monster, "max_damage_per_hit", 0)
        if cap:
            amount = min(amount, max(1, int(cap)))
        monster.hp = max(0, monster.hp - amount)
        if monster.hp <= 0:
            monster.alive = False
            self.add(f"{monster.name} foi derrotado!")
            self.timeline.remove(monster)
            if not self.living_monsters:
                self._finish("win")
        return amount

    # Compatibilidade com testes e com a UI anterior.
    def _damage_monster(self, monster, damage):
        self.damage_target(monster, damage)

    # ------------------------------------------------------------------
    # Fluxo dos turnos
    # ------------------------------------------------------------------
    def _begin_player_turn(self):
        # A defesa dura ate o proximo turno do jogador.
        self.defending = False

    def _end_player_turn(self, used_defend=False):
        self.defending = used_defend
        entry = self.timeline.player_entry
        if entry is not None:
            self.timeline.advance(entry)
        expired = self.player_statuses.tick()
        for label in expired:
            self.add(f"O efeito {label} terminou.")

        self.round += 1
        if not self.over:
            self.run_until_player()

    def run_until_player(self):
        """Deixa todos os monstros agirem ate o jogador poder agir."""
        guard = 0
        while not self.over and not self.timeline.player_turn_ready:
            entry = self.timeline.next_entry()
            if entry is None:
                self._finish("win")
                return
            if entry.side == "player":
                return
            self._monster_turn(entry.ref)
            if self.over:
                return
            self.timeline.advance(entry)
            guard += 1
            if guard > 200:
                self.add("O combate travou; encerrando por segurança.")
                self._finish("flee")
                return

    def _monster_turn(self, monster):
        if not monster.alive:
            return
        monster.defending = False
        action = enemy_ai.choose_action(self, monster)

        if action == "defend":
            monster.defending = True
            self.add(f"{monster.name} assume postura defensiva.")
        elif action == "buff":
            kind, mult, turns, label = enemy_ai.buff_data(monster.kind)
            monster.statuses.add(
                kind, mult, turns + 1, label,
                key=f"{monster.kind}:buff",
            )
            self.add(
                f"{monster.name} se fortalece: {label} "
                f"({turns} turnos)."
            )
        elif action == "debuff":
            kind, mult, turns, label = enemy_ai.debuff_data(monster.kind)
            self.player_statuses.add(
                kind, mult, turns, label,
                key=f"{monster.kind}:debuff",
            )
            stat = {"attack": "ATQ", "defense": "DEF", "speed": "VEL"}[kind]
            self.add(
                f"{monster.name} usa {label}: seu {stat} cai "
                f"({turns} turnos)."
            )
        else:
            self._monster_attack(monster)

        expired = monster.statuses.tick()
        for label in expired:
            self.add(f"O efeito {label} de {monster.name} terminou.")

    def _monster_attack(self, monster):
        damage = self._monster_attack_damage(monster)
        if damage == 0:
            self.add(
                f"{monster.name} ataca, mas sua armadura bloqueia "
                "todo o dano."
            )
            return
        self.add(f"{monster.name} ataca: {damage} de dano.")
        if self.player.take_damage(damage):
            self.add("Você caiu no chão da dungeon...")
            self._finish("dead")

    # ------------------------------------------------------------------
    # Previsao do HUD
    # ------------------------------------------------------------------
    def preview_turns(self, count=5):
        return self.timeline.preview(count)
