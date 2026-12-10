"""Tela principal: exploração em primeira pessoa, combate e progressão.

Controles:
    W/S ou setas cima/baixo  anda para frente/trás
    A/D ou setas esq./dir.   gira a câmera (animado, não gasta turno)
    clique nas portas     anda pela porta clicada
    clique no mapa        caminha automaticamente até uma sala conhecida
    botão "Voltar"        volta pela porta atrás da câmera
    ESPAÇO                interage (baú, botão, alçapão, inimigo)
    no baú                1 equipa/guarda, 2 deixa no baú
    na mochila            1-9 usa, Shift+1-9 descarta
    + / - (ou botões)     zoom do mapa
    TAB / I               abre equipamento/mochila (itens em combate)
    durante o combate     1 atacar, 2 defender, 3 itens, 4 fugir
    MENU (painel)         volta à tela inicial (pontos/melhorias)
    F5                    começa uma nova run
    F6                    liga/desliga o modo debug de combate
    ESC                   fecha menus ou pede confirmação para sair
"""

from __future__ import annotations

import random
import sys

import pygame

import config as C
import consumables
import items
from combat import Combat
from dungeon import generate_floor
from monsters import (
    make_pursuer,
    pursuer_turn_limit,
    random_monster,
)
from pathfinding import astar_graph
from player import Player
from progression import Profile
from render import RoomRenderer
from ui import Log, PanelUI

AUTO_STEP_DELAY = 0.09

BACK_BUTTON_RECT = pygame.Rect(16, 16, 136, 38)

# Movimento (frente/trás) e rotação da câmera (sem gastar turno).
MOVE_OFFSETS = {
    pygame.K_UP: 0,
    pygame.K_w: 0,
    pygame.K_DOWN: 2,
    pygame.K_s: 2,
}

ROTATE_OFFSETS = {
    pygame.K_LEFT: -1,
    pygame.K_a: -1,
    pygame.K_RIGHT: 1,
    pygame.K_d: 1,
}


def digit_index(key):
    """Converte teclas 1-9 (inclusive do teclado numérico) em índice 0-8."""
    if pygame.K_1 <= key <= pygame.K_9:
        return key - pygame.K_1
    if pygame.K_KP1 <= key <= pygame.K_KP9:
        return key - pygame.K_KP1
    return None


def direction_from_delta(dx, dy):
    for direction, (ddx, ddy) in enumerate(C.DIRS):
        if (dx, dy) == (ddx, ddy):
            return direction
    return 0


class Game:
    """Estado da run atual: andar, posicao, jogador e menus."""

    def __init__(self, spawn_monsters=True, profile=None):
        self.spawn_monsters = spawn_monsters
        # Sem perfil persistente por padrão para não contaminar testes e
        # ferramentas; o jogo de verdade passa um Profile carregado.
        self.profile = profile if profile is not None else Profile()
        self.menu_active = False
        self.run_active = False
        self.run_finished = False
        self.last_run_points = 0
        self.menu_message = ""
        self.menu_category = "Atributos"
        self.mode = "normal"
        self.quit_requested = False
        self.player = Player()
        self.log = Log()
        self.renderer = RoomRenderer()
        self.ui = PanelUI(self.log)
        self.map_zoom = C.MAP_ZOOM_DEFAULT
        self.modal = None
        self.pending_path = []
        self.step_timer = 0.0
        self.seed = random.randrange(1, 999_999)
        self.floor_number = 1
        self.combat = None
        self.combat_menu = "main"
        self.prev_pos = None
        self.turn_anim = None
        self.debug_combat = False
        self.pending_discard = None
        self.pending_equip_discard = None
        self.chest_target = None
        self.turn = 0
        self.catalog_tab = "weapons"
        self.catalog_quality = "normal"
        self.pursuer_warning_until = 0
        self.rng = random.Random(self.seed)
        self.new_run(self.seed)

    # ------------------------------------------------------------------
    # Run e andar
    # ------------------------------------------------------------------
    def new_run(self, seed=None, mode=None):
        if mode is not None:
            self.mode = mode
        self.seed = seed if seed is not None else random.randrange(1, 999_999)
        self.floor_number = 1
        self.player = Player(self.profile.upgrades_dict())
        self.menu_active = False
        self.run_active = True
        self.run_finished = False
        self.last_run_points = 0
        self.menu_message = ""
        self.modal = None
        self.combat = None
        self.combat_menu = "main"
        self.prev_pos = None
        self.turn_anim = None
        self.debug_combat = False
        self.pending_discard = None
        self.pending_equip_discard = None
        self.chest_target = None
        self.turn = 0
        self.catalog_tab = "weapons"
        self.catalog_quality = "normal"
        self.pursuer_warning_until = 0
        self.pending_path.clear()
        self.step_timer = 0.0
        self.rng = random.Random(self.seed)
        self.log.entries.clear()
        self.load_floor()
        if self.mode == "infinite":
            self.log.add(
                "Você entrou na Dungeon Infinita. Não existe último andar: "
                "desça até cair.",
                C.COLOR_GOLD,
            )
        else:
            self.log.add(
                "Você entrou na caverna. Explore e encontre o alçapão.",
                C.COLOR_TEXT,
            )
        self.log.add(
            "W/S andam, A/D giram a câmera (grátis). ESPAÇO ou clique "
            "interage, TAB equipa. Cada passo gasta 1 turno.",
            C.COLOR_MUTED,
        )
        self.log.add(
            "Em combate: 1 atacar, 2 defender, 3 itens, 4 fugir. "
            "A ordem dos turnos segue a VEL.",
            C.COLOR_MUTED,
        )
        self.log.add(
            "Baú: 1 equipa/guarda e 2 deixa no baú. Mochila: 1-9 usa, "
            "Shift+1-9 descarta.",
            C.COLOR_MUTED,
        )
        self.log.add(
            "Inimigos podem atacar, defender, se fortalecer ou "
            "enfraquecer você.",
            C.COLOR_MUTED,
        )
        self.announce_pursuer_clock()

    # ------------------------------------------------------------------
    # Menu e progresso permanente
    # ------------------------------------------------------------------
    def begin_run(self, mode=None):
        """Sai do menu: continua a run atual ou começa uma nova."""
        if self.run_active:
            if mode is None or mode == self.mode:
                self.menu_active = False
                self.modal = None
                return
            # Trocar de modo encerra a run atual, mas os pontos ficam.
            self.finish_run(False)
        # Sem run em andamento, o atalho de teclado abre o modo normal.
        self.new_run(mode=mode or "normal")

    def open_menu(self):
        self.menu_active = True
        self.modal = None
        self.menu_message = ""
        self.pending_path.clear()
        self.step_timer = 0.0
        self.profile.save()

    def confirm_quit(self):
        """Fecha o jogo; uma run em andamento converte o progresso."""
        if self.run_active:
            self.finish_run(False)
        self.quit_requested = True

    def finish_run(self, victory):
        """Fecha a run e converte o desempenho em pontos permanentes."""
        if not self.run_active:
            return 0
        self.run_active = False
        self.run_finished = True
        level = self.player.level
        points = (
            self.floor_number * C.POINTS_PER_FLOOR
            + level * C.POINTS_PER_LEVEL
            + (C.POINTS_VICTORY_BONUS if victory else 0)
        )
        multiplier = 1.0 + C.POINTS_BASE_MULTIPLIER * self.profile.level(
            "points"
        )
        earned = max(0, int(round(points * multiplier)))
        self.last_run_points = earned
        was_unlocked = self.profile.infinite_unlocked
        self.profile.record_run(
            self.floor_number, level, victory, mode=self.mode
        )
        self.profile.add_points(earned)
        if not was_unlocked and self.profile.infinite_unlocked:
            self.log.add(
                "Dungeon Infinita desbloqueada no menu inicial!",
                C.COLOR_GOLD,
            )
        return earned

    def vision_radius(self):
        return C.VISION_BASE_RADIUS + int(
            self.player.upgrades.get("vision", 0)
        )

    def objective_info(self, kind):
        """Direção e distância até a saída ou o botão (se desbloqueado)."""
        floor = self.floor
        if floor is None:
            return None
        if kind == "exit":
            if not self.player.upgrades.get("exit_sense"):
                return None
            target = floor.stairs
        elif kind == "button":
            if not self.player.upgrades.get("button_sense"):
                return None
            if floor.button is None:
                return None
            target = floor.button
        else:
            return None

        path = self._path_from(self.pos, target)
        if not path:
            return None
        if len(path) <= 1:
            return ("aqui", 0)
        dx = path[1][0] - self.pos[0]
        dy = path[1][1] - self.pos[1]
        direction = direction_from_delta(dx, dy)
        return (C.DIR_NAMES[direction], len(path) - 1)

    @property
    def in_combat(self):
        return self.combat is not None and not self.combat.over

    @property
    def room_monsters(self):
        if self.floor is None:
            return []
        return self.floor.monsters_at(self.pos)

    @property
    def pursuer_active(self):
        """True sempre que o andar tem Minotauro e ele ainda nao caiu.

        O aviso fica no topo desde o inicio do andar, mesmo antes de ele
        nascer no mapa.
        """
        floor = self.floor
        return bool(
            floor is not None
            and floor.has_pursuer
            and not floor.pursuer_defeated
        )

    def monsters_per_room(self, floor_number, rng):
        """Quantos inimigos nascem em cada sala marcada como ``enemy``.

        A partir do andar 6 os inimigos nascem em bandos de 2 ou 3 e se
        movem juntos pelo mapa.
        """
        count = 1
        if floor_number >= C.ENEMY_GROUP_MIN_FLOOR:
            count = 2
            if rng.random() < C.ENEMY_GROUP_BONUS_CHANCE:
                count += 1
        return min(C.ENEMY_GROUP_MAX, count)

    def load_floor(self):
        self.floor = generate_floor(self.seed, self.floor_number)
        self.floor.monsters.clear()
        self.spawn_floor_monsters()
        self.floor.turn_limit = (
            pursuer_turn_limit(self.floor, self.player.level)
            + C.EXTRA_TIME_PER_LEVEL * int(
                self.player.upgrades.get("time", 0)
            )
            if self.floor.has_pursuer else 0
        )
        self.floor.turn_start = self.turn
        self.pos = self.floor.entry
        self.facing = self.floor.entry_facing
        self.prev_pos = None
        self.turn_anim = None
        self.floor.mark_visited(self.pos, self.vision_radius())
        # Melhorias de orientação revelam o alvo já no início do andar.
        if self.player.upgrades.get("exit_sense"):
            self.floor.stairs_room.seen = True
        if self.player.upgrades.get("button_sense") \
                and self.floor.button_room is not None:
            self.floor.button_room.seen = True
        self.renderer.enter_room(self.room)
        self.pending_path.clear()
        self.step_timer = 0.0
        self.map_zoom = C.MAP_ZOOM_DEFAULT
        self.modal = None
        self.pending_discard = None
        self.pending_equip_discard = None
        self.chest_target = None
        self.combat = None
        self.combat_menu = "main"

    def spawn_floor_monsters(self):
        """Inimigos por sala, em grupos maiores nos andares fundos."""
        if not self.spawn_monsters:
            return
        rng = random.Random(
            (self.seed * 1_000_003)
            ^ (self.floor_number * 97_409)
            ^ 0x3A17C
        )
        for room in self.floor.rooms_list:
            if room.content != "enemy":
                continue
            count = self.monsters_per_room(self.floor_number, rng)
            for _ in range(count):
                self.floor.monsters.append(
                    random_monster(self.floor_number, rng, room.pos)
                )

    def announce_pursuer_clock(self):
        if not self.floor.has_pursuer or self.floor.pursuer_spawned:
            return
        self.log.add(
            "O relógio do Minotauro começou: ele chegará em "
            f"{self.floor.turn_limit} turnos.",
            C.COLOR_MAP_PURSUER,
        )

    def pursuer_status(self):
        floor = self.floor
        if floor is None or not floor.has_pursuer:
            return None
        if floor.pursuer_defeated:
            return ("Minotauro derrotado", C.COLOR_GOOD)
        if floor.pursuer_spawned:
            return ("MINOTAURO À SOLTA", C.COLOR_MAP_PURSUER)
        remaining = max(0, floor.turn_limit - (self.turn - floor.turn_start))
        return (f"Minotauro chegará em {remaining} turnos", C.COLOR_MAP_PURSUER)

    @property
    def room(self):
        return self.floor.room_at(self.pos)

    def descend(self):
        if self.mode == "normal" and self.floor_number >= C.MAX_FLOOR:
            earned = self.finish_run(True)
            self.modal = "victory"
            self.log.add(
                "Você chegou ao último andar da caverna!",
                C.COLOR_GOLD,
            )
            if earned:
                self.log.add(
                    f"Run concluída: +{earned} pontos permanentes.",
                    C.COLOR_GOLD,
                )
            return

        self.floor_number += 1
        self.load_floor()
        self.log.add(
            f"Andar {self.floor_number}. A caverna continua.",
            C.COLOR_TEXT,
        )
        self.announce_pursuer_clock()

    # ------------------------------------------------------------------
    # Movimento
    # ------------------------------------------------------------------
    def _enter_room(self, pos, facing):
        was_visited = self.floor.room_at(pos).visited
        previous = self.pos
        self.pos = pos
        self.facing = facing
        self.prev_pos = previous
        self.turn_anim = None
        self.floor.mark_visited(pos, self.vision_radius())
        self.renderer.enter_room(self.room)
        if not was_visited:
            self.describe_room()
        self.spend_turn()

        monsters = self.floor.monsters_at(pos)
        if monsters:
            self.start_combat(monsters, from_monster=False)
            return
        self.move_monsters()

    def spend_turn(self, amount=1):
        """Consome turnos do tempo de jogo (passos e interações)."""
        self.turn += amount
        if self.player.advance_turns(amount):
            self.log.add(
                "O efeito da Poção de Velocidade acabou.",
                C.COLOR_MUTED,
            )
        self.check_pursuer_spawn()

    def describe_room(self):
        room = self.room
        monsters = self.floor.monsters_at(room.pos)
        if monsters:
            if len(monsters) == 1:
                monster = monsters[0]
                color = C.COLOR_BAD if monster.is_pursuer() \
                    else C.COLOR_COMBAT
                self.log.add(f"{monster.name} bloqueia o caminho!", color)
            else:
                names = ", ".join(monster.name for monster in monsters)
                self.log.add(
                    f"{len(monsters)} inimigos bloqueiam o caminho: {names}!",
                    C.COLOR_BAD if any(
                        monster.is_pursuer() for monster in monsters
                    ) else C.COLOR_COMBAT,
                )
        elif room.content == "chest":
            if not room.opened:
                self.log.add(
                    "Há um baú nesta sala. Aperte ESPAÇO para abrir.",
                    C.COLOR_GOLD,
                )
            elif room.loot is not None:
                self.log.add(
                    "O baú aberto ainda guarda um item.",
                    C.COLOR_GOLD,
                )
            else:
                self.log.add("O baú está vazio.", C.COLOR_MUTED)
        elif room.content == "button" and not room.pressed:
            self.log.add(
                "Um botão na parede. Aperte ESPAÇO para pressionar.",
                C.COLOR_MAP_BUTTON,
            )
        elif room.content == "stairs":
            if room.locked:
                self.log.add(
                    "O alçapão está trancado. Encontre o botão do andar.",
                    C.COLOR_MAP_STAIRS_LOCKED,
                )
            else:
                self.log.add(
                    "O alçapão está aberto. Aperte ESPAÇO para descer.",
                    C.COLOR_MAP_STAIRS,
                )

    def try_move(self, direction):
        if self.modal is not None or self.in_combat:
            return False

        if not (self.room.doors & (1 << direction)):
            return False

        self.pending_path.clear()
        self.step_timer = 0.0
        target = self.floor.neighbor_pos(self.pos, direction)
        self._enter_room(target, direction)
        return True

    def try_move_relative(self, offset):
        """Move em relação à câmera: frente ou trás."""
        return self.try_move((self.facing + offset) % 4)

    def rotate(self, step):
        """Gira a câmera sem gastar turno, com animação suave."""
        if self.modal is not None or self.in_combat:
            return False
        step = int(step)
        if step == 0:
            return False
        self.pending_path.clear()
        self.step_timer = 0.0
        sign = 1 if step > 0 else -1
        quarters = abs(step)
        old_facing = self.facing
        self.facing = (self.facing + step) % 4
        self.renderer.enter_room(self.room)

        anim = self.turn_anim
        if anim is not None and anim["direction"] == sign:
            # Continua a mesma virada (ex.: duas setas seguidas).
            anim["to_facing"] = self.facing
            anim["steps"] += quarters
            anim["duration"] = min(
                0.40, C.TURN_ANIM_SECONDS * anim["steps"]
            )
        else:
            self.turn_anim = {
                "from_facing": old_facing,
                "to_facing": self.facing,
                "direction": sign,
                "steps": quarters,
                "elapsed": 0.0,
                "duration": C.TURN_ANIM_SECONDS * quarters,
            }
        return True

    def go_back(self):
        if self.modal is not None or self.in_combat:
            return

        direction = C.OPPOSITE[self.facing]
        if not (self.room.doors & (1 << direction)):
            self.log.add("Não há porta atrás de você.", C.COLOR_MUTED)
            return
        self.try_move(direction)

    def travel_to(self, target):
        if self.modal is not None or self.in_combat or target == self.pos:
            return

        if not self.floor.in_bounds(target):
            return

        if not self.floor.room_at(target).seen:
            self.log.add("Você ainda não conhece essa sala.", C.COLOR_MUTED)
            return

        full = self.floor.adjacency
        known = {}
        for pos, neighbors in full.items():
            if not self.floor.room_at(pos).seen:
                known[pos] = []
                continue
            known[pos] = [
                (neighbor, cost)
                for neighbor, cost in neighbors
                if self.floor.room_at(neighbor).seen
            ]

        positions = {room.pos: room.pos for room in self.floor.rooms_list}
        path, _cost = astar_graph(known, self.pos, target, positions)
        if not path or len(path) < 2:
            self.log.add(
                "Não há caminho conhecido até essa sala.",
                C.COLOR_MUTED,
            )
            return

        self.pending_path = path[1:]
        self.step_timer = self.auto_step_delay()

    def auto_step_delay(self):
        """Intervalo da viagem automática."""
        return AUTO_STEP_DELAY

    def update(self, dt):
        if self.turn_anim is not None:
            self.turn_anim["elapsed"] += dt
            if self.turn_anim["elapsed"] >= self.turn_anim["duration"]:
                self.turn_anim = None

        if self.modal is not None or self.in_combat or not self.pending_path:
            return

        self.step_timer -= dt
        while self.pending_path and self.step_timer <= 0.0:
            nxt = self.pending_path.pop(0)
            dx = nxt[0] - self.pos[0]
            dy = nxt[1] - self.pos[1]
            self._enter_room(nxt, direction_from_delta(dx, dy))
            if self.in_combat:
                self.pending_path.clear()
                return
            self.step_timer += self.auto_step_delay()

    # ------------------------------------------------------------------
    # Interacao
    # ------------------------------------------------------------------
    def interact(self):
        if self.modal is not None or self.in_combat:
            return

        self.pending_path.clear()
        self.step_timer = 0.0

        room = self.room
        if room.content == "chest":
            if not room.interactable:
                return
            self.spend_turn()
            if not room.opened:
                room.opened = True
                room.loot = items.random_loot(
                    self.floor_number,
                    self._chest_rng(room),
                    luck=self.player.upgrades.get("loot", 0),
                )
                self.chest_target = self._default_chest_target(room.loot)
                self.modal = "chest"
                self.log.add(
                    f"Você abriu o baú: {room.loot.name}.",
                    C.COLOR_GOLD,
                )
            else:
                self.chest_target = self._default_chest_target(room.loot)
                self.modal = "chest"
            self.advance_world_after_interaction()
        elif room.content == "button":
            if room.button_wall not in (-1, self.facing):
                self.log.add(
                    "O botão está na parede oposta.",
                    C.COLOR_MUTED,
                )
                return
            if room.pressed:
                self.log.add("O botão já foi apertado.", C.COLOR_MUTED)
                return

            self.spend_turn()
            room.pressed = True
            stairs = self.floor.stairs_room
            if stairs.locked:
                stairs.locked = False
                self.log.add(
                    "Clique! O alçapão deste andar foi destrancado.",
                    C.COLOR_MAP_STAIRS,
                )
            else:
                self.log.add("O botão afunda na parede.", C.COLOR_MUTED)
            self.advance_world_after_interaction()
        elif room.content == "stairs":
            if room.locked:
                self.log.add(
                    "Trancado. Aperte o botão deste andar primeiro.",
                    C.COLOR_MAP_STAIRS_LOCKED,
                )
            else:
                self.spend_turn()
                self.descend()
        elif room.content == "enemy":
            monsters = self.floor.monsters_at(self.pos)
            if monsters:
                self.start_combat(monsters)
            else:
                self.log.add(
                    "A sala está vazia; o dono dela não voltou.",
                    C.COLOR_MUTED,
                )
        else:
            self.log.add("Não há nada para interagir aqui.", C.COLOR_MUTED)

    def advance_world_after_interaction(self):
        """Move os monstros depois que a interação já foi resolvida."""
        if self.in_combat:
            return
        self.move_monsters()
        if self.in_combat:
            # Um monstro chegou durante a interação: fecha menus.
            self.modal = None
            self.pending_discard = None
            self.pending_equip_discard = None
            self.chest_target = None

    # ------------------------------------------------------------------
    # Monstros e perseguidor
    # ------------------------------------------------------------------
    def check_pursuer_spawn(self):
        floor = self.floor
        if floor is None or self.combat is not None:
            return
        if (
            floor is None
            or not floor.has_pursuer
            or floor.pursuer_spawned
            or floor.pursuer_defeated
        ):
            return
        if self.turn - floor.turn_start < floor.turn_limit:
            return

        occupied = {
            monster.pos for monster in floor.monsters if monster.alive
        }
        spawn = floor.spawn_pursuer_cell(self.pos, avoid=occupied)
        pursuer = make_pursuer(
            self.floor_number, spawn, self.rng,
            scale=self.mode == "infinite",
        )
        floor.monsters.append(pursuer)
        floor.pursuer_spawned = True
        self.pursuer_warning_until = pygame.time.get_ticks() + C.PURSUER_WARNING_MS
        self.log.add(
            "Um rugido ecoa. O Minotauro entrou no andar e sabe onde "
            "você está!",
            C.COLOR_MAP_PURSUER,
        )

    def line_of_sight(self, a, b):
        if a == b:
            return True

        ax, ay = a
        bx, by = b

        if ax == bx:
            step = 1 if by > ay else -1
            y = ay
            while y != by:
                direction = 2 if step > 0 else 0
                if not self.floor.has_door((ax, y), direction):
                    return False
                y += step
            return True

        if ay == by:
            step = 1 if bx > ax else -1
            x = ax
            while x != bx:
                direction = 1 if step > 0 else 3
                if not self.floor.has_door((x, ay), direction):
                    return False
                x += step
            return True

        return False

    def monster_sees_player(self, monster):
        distance = (
            abs(monster.x - self.pos[0])
            + abs(monster.y - self.pos[1])
        )
        if distance <= 1:
            return True
        if distance > C.MONSTER_SIGHT:
            return False
        return self.line_of_sight(monster.pos, self.pos)

    def _monster_path_to_player(self, monster):
        return self._path_from(monster.pos, self.pos)

    def _path_from(self, start, target):
        positions = {room.pos: room.pos for room in self.floor.rooms_list}
        path, _cost = astar_graph(
            self.floor.adjacency, start, target, positions
        )
        return path or []

    def move_monsters(self):
        """Um passo de cada bando depois de um turno de exploração.

        Inimigos que estão na mesma sala formam um bando: acordam juntos e
        se movem para a mesma sala, em vez de se espalharem pelo mapa.
        """
        if self.in_combat:
            return
        if not self.floor.monsters:
            return

        groups: dict[tuple, list] = {}
        for monster in self.floor.monsters:
            if monster.alive:
                groups.setdefault(monster.pos, []).append(monster)

        occupied = set(groups)

        for origin, pack in list(groups.items()):
            pack = [monster for monster in pack if monster.alive]
            if not pack:
                continue

            pursuer = any(monster.is_pursuer() for monster in pack)

            # Depois de uma fuga o Minotauro fica parado alguns turnos.
            if any(monster.rest_turns > 0 for monster in pack):
                for monster in pack:
                    if monster.rest_turns > 0:
                        monster.rest_turns -= 1
                continue

            # Janela de alerta: o bando inteiro reage junto.
            if not pursuer:
                for monster in pack:
                    if monster.alert_cooldown > 0:
                        monster.alert_cooldown -= 1
                leader = pack[0]
                if all(monster.state == "wander" for monster in pack) \
                        and self.monster_sees_player(leader):
                    for monster in pack:
                        monster.state = "hunt"
                        monster.steps_remaining = C.PURSUER_HUNT_STEPS
                    self.log.add(
                        f"{leader.name} e seu bando começaram a te "
                        "perseguir!",
                        C.COLOR_COMBAT,
                    )

            hunting = pursuer or any(
                monster.state == "hunt" for monster in pack
            )
            next_pos = None

            if hunting:
                path = self._path_from(origin, self.pos)
                if len(path) > 1:
                    next_pos = path[1]
                elif path and path[0] == self.pos:
                    next_pos = self.pos
            else:
                others = occupied - {origin}
                options = [
                    neighbor
                    for neighbor, _cost in self.floor.adjacency.get(
                        origin, ()
                    )
                    if neighbor not in others
                ]
                if options:
                    next_pos = self.rng.choice(options)

            if next_pos is None:
                continue
            if next_pos != self.pos and next_pos in occupied - {origin}:
                continue

            occupied.discard(origin)
            for monster in pack:
                monster.move_to(next_pos)
            occupied.add(next_pos)

            if not pursuer:
                for monster in pack:
                    if monster.state != "hunt":
                        continue
                    monster.steps_remaining -= 1
                    if (
                        monster.steps_remaining <= 0
                        and monster.pos != self.pos
                    ):
                        monster.state = "wander"
                        monster.alert_cooldown = C.MONSTER_ALERT_COOLDOWN
                        self.award_xp(
                            C.MONSTER_ESCAPE_XP_BASE
                            + C.MONSTER_ESCAPE_XP_FLOOR * self.floor_number,
                            f"{monster.name} desistiu da perseguição",
                        )

            if next_pos == self.pos:
                self.start_combat(pack, from_monster=True)
                return

    # ------------------------------------------------------------------
    # Combate
    # ------------------------------------------------------------------
    def combat_log(self, text):
        color = C.COLOR_TEXT
        if "Você ataca" in text or "derrotado" in text \
                or "vida" in text or "Nível" in text \
                or "bem-sucedida" in text:
            color = C.COLOR_GOOD
        elif "ataca" in text or "caiu" in text or "falhou" in text:
            color = C.COLOR_BAD
        self.log.add(text, color)

    def start_combat(self, monsters, from_monster=False):
        monsters = [
            monster for monster in monsters
            if monster is not None and monster.alive
        ]
        if self.in_combat or not monsters:
            return

        self.pending_path.clear()
        self.step_timer = 0.0
        self.modal = None
        self.pending_discard = None
        self.pending_equip_discard = None
        self.chest_target = None

        names = ", ".join(monster.name for monster in monsters)
        if from_monster:
            verb = "alcançam" if len(monsters) > 1 else "alcança"
            self.log.add(f"{names} {verb} você!", C.COLOR_BAD)
        else:
            self.log.add(f"Você encontra {names}.", C.COLOR_COMBAT)

        # Como a fuga não move mais o jogador para outra sala, ela está
        # sempre disponível (mesmo no beco sem saída ou na entrada).
        self.combat = Combat(
            self.player,
            monsters,
            self.floor_number,
            can_flee=True,
            rng=self.rng,
            on_log=self.combat_log,
        )
        self.combat_menu = "main"
        # A ordem e por velocidade: monstros mais rapidos podem agir
        # antes da primeira escolha do jogador.
        self.combat.run_until_player()
        if self.combat.over:
            self.finish_combat_if_over()

    def combat_action(self, action):
        combat = self.combat
        if combat is None or combat.over:
            return False
        if not combat.player_turn_ready:
            return False

        if action == "flee":
            if not combat.can_flee_now:
                self.log.add(
                    "Não há para onde fugir daqui.", C.COLOR_MUTED
                )
                return False

        if action == "attack":
            combat.player_attack()
        elif action == "defend":
            combat.player_defend()
        elif action == "flee":
            combat.player_flee()
        else:
            return False

        self.spend_turn()
        self.finish_combat_if_over()
        return True

    def combat_item(self, item_id):
        combat = self.combat
        if combat is None or combat.over:
            return False
        if not combat.player_turn_ready:
            return False

        usable, reason = combat.can_use_item(item_id)
        if not usable:
            self.log.add(reason, C.COLOR_MUTED)
            return False

        combat.player_use_item(item_id)
        self.spend_turn()
        self.finish_combat_if_over()
        return True

    def award_xp(self, amount, reason=None):
        bonus = 1.0 + C.XP_UPGRADE_BONUS * int(
            self.player.upgrades.get("xp_gain", 0)
        )
        amount = max(0, int(round(int(amount) * bonus)))
        if reason:
            self.log.add(f"{reason} (+{amount} XP).", C.COLOR_XP)
        for message in self.player.gain_xp(amount):
            self.log.add(message, C.COLOR_LEVEL)

    def finish_combat_if_over(self):
        combat = self.combat
        if combat is None or not combat.over:
            return

        outcome = combat.outcome
        if outcome == "win":
            defeated = [
                monster for monster in combat.monsters
                if not monster.alive
            ]
            for monster in defeated:
                monster.alive = False
                if monster.is_pursuer():
                    self.floor.pursuer_defeated = True
                    self.log.add(
                        "O Minotauro cai. O andar está em silêncio.",
                        C.COLOR_GOOD,
                    )

            xp = sum(monster.xp_reward for monster in defeated)
            self.award_xp(xp, "Inimigos derrotados")

            for _ in range(max(1, len(defeated))):
                if self.rng.random() >= C.MONSTER_DROP_CHANCE:
                    continue
                drop = items.random_consumable_drop(
                    self.floor_number, self.rng
                )
                if self.player.inventory.add(drop, 1):
                    self.log.add(
                        f"Drop: {consumables.CONSUMABLES[drop]['name']}.",
                        C.COLOR_GOLD,
                    )
                else:
                    self.log.add(
                        "A mochila está cheia; um drop ficou para trás.",
                        C.COLOR_MUTED,
                    )
                    break

            healed = self.player.heal(
                max(1, int(self.player.max_hp * C.POST_COMBAT_HEAL_PCT))
            )
            if healed > 0:
                self.log.add(
                    f"Você recupera o fôlego (+{healed} de vida).",
                    C.COLOR_GOOD,
                )

            self.floor.monsters = [
                monster for monster in self.floor.monsters
                if monster.alive
            ]
            self.combat = None
            self.combat_menu = "main"

            # Se ainda houver outro inimigo na mesma sala (grupos no
            # futuro), o combate continua sem sair da tela.
            remaining = self.floor.monsters_at(self.pos)
            if remaining:
                self.start_combat(remaining)
            return

        if outcome == "flee":
            had_pursuer = combat.has_pursuer()
            self.combat = None
            self.combat_menu = "main"
            # A fuga mantém o jogador na mesma sala: recuar para a sala
            # anterior podia prendê-lo num beco sem saída.
            self.log.add(
                "Você se desvencilha da luta e continua nesta sala.",
                C.COLOR_MUTED,
            )
            for monster in combat.living_monsters:
                if monster.is_pursuer():
                    # A fuga normal funciona, mas o Minotauro fica
                    # parado alguns turnos antes de voltar a cacar.
                    monster.state = "wander"
                    monster.steps_remaining = 0
                    monster.rest_turns = C.PURSUER_REST_TURNS
                else:
                    monster.state = "hunt"
                    monster.steps_remaining = C.PURSUER_HUNT_STEPS
                    # Um turno de folga para o jogador sair da sala.
                    monster.rest_turns = max(monster.rest_turns, 1)
            if had_pursuer:
                self.log.add(
                    "O Minotauro perde seu rastro por alguns turnos "
                    f"({C.PURSUER_REST_TURNS}).",
                    C.COLOR_MAP_PURSUER,
                )
            return

        if outcome == "dead":
            self.combat = None
            self.combat_menu = "main"
            self.pending_path.clear()
            earned = self.finish_run(False)
            self.modal = "dead"
            self.log.add("Sua run termina aqui.", C.COLOR_BAD)
            if earned:
                self.log.add(
                    f"Você ganhou {earned} pontos permanentes.",
                    C.COLOR_GOLD,
                )

    # ------------------------------------------------------------------
    # Baús e equipamento
    # ------------------------------------------------------------------
    def _chest_rng(self, room):
        """Loot determinístico por seed, andar e sala."""
        return random.Random(
            (self.seed * 1_000_003)
            ^ (self.floor_number * 97_409)
            ^ (room.x * 31 + room.y * 131)
            ^ 0xC4E5
        )

    def _default_chest_target(self, item):
        if item.is_armor:
            return item.slot
        if item.is_hand and not item.two_handed:
            if self.player.equipment.slots["right"] is not None \
                    and self.player.equipment.slots["left"] is None:
                return "left"
            return "right"
        if item.two_handed:
            right = self.player.equipment.slots["right"]
            left = self.player.equipment.slots["left"]
            if right is not None and left is not None:
                return "stored"
        return "right"

    def take_chest_item(self):
        room = self.room
        item = room.loot
        if self.modal != "chest" or item is None or self.chest_target is None:
            return False

        displaced, error = self.player.apply_equip(item, self.chest_target)
        if error:
            self.log.add(error, C.COLOR_BAD)
            return False

        room.loot = displaced[0] if displaced else None

        if self.chest_target == "stored":
            self.log.add(
                f"Você guardou {item.name} na reserva.",
                C.COLOR_GOLD,
            )
        elif displaced:
            self.log.add(
                f"Você equipou {item.name}. "
                f"{displaced[0].name} ficou no baú.",
                C.COLOR_GOLD,
            )
        else:
            self.log.add(
                f"Você equipou {item.name}. O baú ficou vazio.",
                C.COLOR_GOLD,
            )

        if displaced and self.chest_target == "stored":
            self.log.add(
                f"{displaced[0].name} ficou no baú.",
                C.COLOR_MUTED,
            )

        self.modal = None
        self.chest_target = None
        return True

    def discard_equipment(self, slot):
        """Descarta de vez um equipamento equipado ou da reserva."""
        item = (
            self.player.stored_weapon if slot == "stored"
            else self.player.equipment.item_at(slot)
        )
        if item is None:
            self.pending_equip_discard = None
            return False

        if slot == "stored":
            self.player.stored_weapon = None
        else:
            self.player.equipment.slots[slot] = None
            if item.two_handed:
                self.player.equipment.slots["right"] = None
                self.player.equipment.slots["left"] = None

        self.player.hp = min(self.player.hp, self.player.max_hp)
        self.log.add(
            f"Você descartou {item.name}.", C.COLOR_MUTED
        )
        self.pending_equip_discard = None
        return True

    def equipment_action(self, slot):
        if slot == "stored":
            ok, message = self.player.equip_from_storage()
        elif slot in ("right", "left"):
            ok, message = self.player.move_hand_to_storage(slot)
        else:
            self.log.add(
                "Armaduras só podem ser trocadas em um baú.",
                C.COLOR_MUTED,
            )
            return

        self.log.add(
            message,
            C.COLOR_GOOD if ok else C.COLOR_MUTED,
        )

    # ------------------------------------------------------------------
    # Consumíveis
    # ------------------------------------------------------------------
    def use_consumable(self, item_id):
        if self.in_combat:
            return self.combat_item(item_id)

        entry = consumables.info(item_id)
        if entry is None or not self.player.inventory.has(item_id):
            return False

        usable, reason = consumables.can_use_explore(
            self.player, item_id, self.debug_combat
        )
        if not usable:
            self.log.add(reason, C.COLOR_MUTED)
            return False

        used, messages = consumables.use_explore(self, item_id)
        if not used:
            for message in messages:
                self.log.add(message, C.COLOR_MUTED)
            return False

        self.player.inventory.remove(item_id, 1)
        for message in messages:
            color = C.COLOR_GOOD if item_id in ("potion", "elixir") \
                else C.COLOR_VEL if item_id == "speed" \
                else C.COLOR_SPECIAL if item_id == "sonar" \
                else C.COLOR_ATTACK
            self.log.add(message, color)
        return True

    def discard_consumable(self, item_id, quantity=1):
        entry = consumables.info(item_id)
        have = self.player.inventory.count(item_id)
        quantity = max(1, min(int(quantity), have)) if have else 0
        if entry is not None and quantity and self.player.inventory.remove(
            item_id, quantity
        ):
            self.log.add(
                f"Você descartou {quantity}x {entry['name']}.",
                C.COLOR_MUTED,
            )
        self.pending_discard = None
        self.pending_equip_discard = None

    def toggle_debug_combat(self):
        self.debug_combat = not self.debug_combat
        state = "ligado" if self.debug_combat else "desligado"
        self.log.add(
            f"Modo debug de combate {state}.",
            C.COLOR_MUTED,
        )

    # ------------------------------------------------------------------
    # Mapa
    # ------------------------------------------------------------------
    def zoom_map(self, steps):
        self.map_zoom = max(
            C.MAP_ZOOM_MIN,
            min(
                C.MAP_ZOOM_MAX,
                round(self.map_zoom + steps * C.MAP_ZOOM_STEP, 2),
            ),
        )


# ---------------------------------------------------------------------------
# Loop
# ---------------------------------------------------------------------------
def handle_events(game, door_rects):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            if game.run_active:
                game.finish_run(False)
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F5:
                game.new_run()
                continue
            if event.key == pygame.K_F6:
                game.toggle_debug_combat()
                continue

            if game.menu_active:
                if game.modal == "quit":
                    if event.key in (pygame.K_1, pygame.K_RETURN,
                                     pygame.K_KP_ENTER):
                        game.confirm_quit()
                        return False
                    if event.key in (pygame.K_2, pygame.K_ESCAPE,
                                     pygame.K_n):
                        game.modal = None
                elif event.key == pygame.K_ESCAPE:
                    game.modal = "quit"
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE,
                                   pygame.K_KP_ENTER):
                    game.begin_run()
                continue

            if game.in_combat:
                if game.combat_menu == "items":
                    if event.key in (pygame.K_ESCAPE, pygame.K_TAB,
                                     pygame.K_i):
                        game.combat_menu = "main"
                    else:
                        index = digit_index(event.key)
                        if index is not None:
                            units = game.player.inventory.unit_list()
                            if index < len(units):
                                if game.combat_item(units[index]):
                                    game.combat_menu = "main"
                else:
                    if event.key == pygame.K_ESCAPE:
                        pass
                    else:
                        index = digit_index(event.key)
                        if index is not None and index < 4:
                            action = (
                                "attack", "defend", "items", "flee"
                            )[index]
                            if action == "items":
                                game.combat_menu = "items"
                            else:
                                game.combat_action(action)
                        elif event.key in (pygame.K_TAB, pygame.K_i):
                            game.combat_menu = "items"
                continue

            if event.key == pygame.K_ESCAPE:
                if game.modal == "quit":
                    game.modal = None
                elif game.modal == "dead":
                    continue
                elif game.pending_equip_discard is not None:
                    game.pending_equip_discard = None
                elif game.pending_discard is not None:
                    game.pending_discard = None
                elif game.modal == "catalog":
                    game.modal = "equipment"
                elif game.modal is not None:
                    game.modal = None
                else:
                    game.modal = "quit"
            elif game.modal == "quit":
                if event.key in (pygame.K_1, pygame.K_RETURN,
                                 pygame.K_KP_ENTER):
                    game.confirm_quit()
                    return False
                if event.key in (pygame.K_2, pygame.K_n):
                    game.modal = None
            elif game.modal in ("dead", "victory"):
                if event.key in (pygame.K_RETURN, pygame.K_SPACE,
                                 pygame.K_KP_ENTER):
                    game.open_menu()
            elif event.key in (pygame.K_TAB, pygame.K_i):
                if game.modal is None:
                    game.pending_path.clear()
                    game.modal = "equipment"
                elif game.modal == "equipment":
                    game.modal = None
                    game.pending_discard = None
                    game.pending_equip_discard = None
                elif game.modal == "chest":
                    game.modal = "equipment"
                elif game.modal == "catalog":
                    game.modal = "equipment"
                elif game.modal in ("dead", "victory"):
                    continue
                else:
                    game.modal = None
            elif game.modal == "chest":
                # Teclado: 1 equipa/guarda, 2 deixa no baú.
                index = digit_index(event.key)
                if index == 0:
                    game.take_chest_item()
                elif index == 1:
                    game.modal = None
                    game.chest_target = None
            elif game.modal == "equipment":
                index = digit_index(event.key)
                if game.pending_equip_discard is not None:
                    if index == 0 or event.key in (pygame.K_RETURN,
                                                   pygame.K_KP_ENTER):
                        game.discard_equipment(
                            game.pending_equip_discard
                        )
                    elif index == 1 or event.key == pygame.K_n:
                        game.pending_equip_discard = None
                elif game.pending_discard is not None:
                    if index == 0:
                        game.discard_consumable(
                            game.pending_discard, 1
                        )
                    elif index == 1:
                        game.discard_consumable(
                            game.pending_discard,
                            game.player.inventory.count(
                                game.pending_discard
                            ),
                        )
                    elif index == 2:
                        game.pending_discard = None
                elif index is not None:
                    units = game.player.inventory.unit_list()
                    if index < len(units):
                        item_id = units[index]
                        if event.mod & pygame.KMOD_SHIFT:
                            game.pending_discard = item_id
                        else:
                            game.use_consumable(item_id)
            elif game.modal is None:
                if event.key in MOVE_OFFSETS:
                    game.try_move_relative(MOVE_OFFSETS[event.key])
                elif event.key in ROTATE_OFFSETS:
                    game.rotate(ROTATE_OFFSETS[event.key])
                elif event.key == pygame.K_SPACE:
                    game.interact()
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS,
                                   pygame.K_KP_PLUS):
                    game.zoom_map(1)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    game.zoom_map(-1)

        elif event.type == pygame.MOUSEWHEEL:
            if (
                game.modal is None
                and not game.in_combat
                and not game.menu_active
            ):
                game.zoom_map(1 if event.y > 0 else -1)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            handle_click(game, event.pos, door_rects)

    if game.quit_requested:
        return False
    return True


def handle_quit_click(game, mouse_pos):
    ui = game.ui
    if ui.quit_yes_rect.collidepoint(mouse_pos):
        game.confirm_quit()
    elif ui.quit_no_rect.collidepoint(mouse_pos):
        game.modal = None


def handle_menu_click(game, mouse_pos):
    ui = game.ui
    if game.modal == "quit":
        handle_quit_click(game, mouse_pos)
        return

    if ui.menu_door_rect.collidepoint(mouse_pos):
        game.begin_run("normal")
        return

    if ui.menu_trap_rect.collidepoint(mouse_pos):
        if game.profile.infinite_unlocked:
            game.begin_run("infinite")
        else:
            game.menu_message = (
                "Vença os 10 andares no modo normal para desbloquear "
                "a Dungeon Infinita."
            )
        return

    for category, rect in ui.menu_tab_rects.items():
        if rect.collidepoint(mouse_pos):
            game.menu_category = category
            game.menu_message = ""
            return

    for upgrade_id, rect in ui.menu_upgrade_rects.items():
        if rect.collidepoint(mouse_pos):
            ok, message = game.profile.buy(upgrade_id)
            game.menu_message = message
            return


def handle_click(game, mouse_pos, door_rects):
    ui = game.ui

    if game.menu_active:
        handle_menu_click(game, mouse_pos)
        return

    if game.modal == "quit":
        handle_quit_click(game, mouse_pos)
        return

    if game.in_combat:
        handle_combat_click(game, mouse_pos)
        return

    if game.modal == "catalog":
        if ui.catalog_close_rect.collidepoint(mouse_pos):
            game.modal = "equipment"
            return
        for tab, rect in ui.catalog_tab_rects.items():
            if rect.collidepoint(mouse_pos):
                game.catalog_tab = tab
                return
        for quality, rect in ui.catalog_quality_rects.items():
            if rect.collidepoint(mouse_pos):
                game.catalog_quality = quality
                return
        return

    if game.modal == "equipment":
        if game.pending_equip_discard is not None:
            if ui.discard_one_rect.collidepoint(mouse_pos):
                game.discard_equipment(game.pending_equip_discard)
            elif ui.discard_no_rect.collidepoint(mouse_pos):
                game.pending_equip_discard = None
            return

        if game.pending_discard is not None:
            if ui.discard_one_rect.collidepoint(mouse_pos):
                game.discard_consumable(game.pending_discard, 1)
            elif ui.discard_all_rect.collidepoint(mouse_pos):
                game.discard_consumable(
                    game.pending_discard,
                    game.player.inventory.count(game.pending_discard),
                )
            elif ui.discard_no_rect.collidepoint(mouse_pos):
                game.pending_discard = None
            return

        if ui.modal_close_rect.collidepoint(mouse_pos):
            game.modal = None
            game.pending_discard = None
            game.pending_equip_discard = None
            return

        if ui.catalog_rect.collidepoint(mouse_pos):
            game.catalog_tab = "weapons"
            game.catalog_quality = "normal"
            game.modal = "catalog"
            return

        for slot, rect in ui.equip_discard_rects.items():
            if rect.collidepoint(mouse_pos):
                game.pending_equip_discard = slot
                return

        for slot, rect in ui.equip_slot_rects.items():
            if rect.collidepoint(mouse_pos):
                game.equipment_action(slot)
                return

        for item_id, rect in ui.consumable_use_rows:
            if rect.collidepoint(mouse_pos):
                game.use_consumable(item_id)
                return

        for item_id, rect in ui.consumable_discard_rows:
            if rect.collidepoint(mouse_pos):
                game.pending_discard = item_id
                return
        return

    if game.modal == "chest":
        if ui.chest_leave_rect.collidepoint(mouse_pos):
            game.modal = None
            game.chest_target = None
            return

        for target, rect in ui.chest_target_rects.items():
            if rect.collidepoint(mouse_pos):
                game.chest_target = target
                return

        if ui.chest_confirm_rect.collidepoint(mouse_pos):
            game.take_chest_item()
            return
        return

    if game.modal == "victory":
        if ui.victory_restart_rect.collidepoint(mouse_pos):
            game.open_menu()
        return

    if game.modal == "dead":
        if ui.death_restart_rect.collidepoint(mouse_pos):
            game.open_menu()
        return

    if ui.menu_button_rect.collidepoint(mouse_pos):
        game.open_menu()
        return

    if ui.zoom_in_rect.collidepoint(mouse_pos):
        game.zoom_map(1)
        return
    if ui.zoom_out_rect.collidepoint(mouse_pos):
        game.zoom_map(-1)
        return
    if ui.equipment_rect.collidepoint(mouse_pos):
        game.pending_path.clear()
        game.modal = "equipment"
        return

    for _item_id, rect in ui.backpack_row_rects:
        if rect.collidepoint(mouse_pos):
            game.pending_path.clear()
            game.modal = "equipment"
            return

    if BACK_BUTTON_RECT.collidepoint(mouse_pos):
        game.go_back()
        return

    for _object, rect in game.renderer.object_rects.items():
        if rect.collidepoint(mouse_pos):
            game.interact()
            return

    for room_pos, rect in ui.map_room_rects.items():
        if rect.collidepoint(mouse_pos):
            game.travel_to(room_pos)
            return

    for direction, rect in door_rects.items():
        if rect.collidepoint(mouse_pos):
            game.try_move(direction)
            return


def handle_combat_click(game, mouse_pos):
    ui = game.ui
    combat = game.combat
    if combat is None:
        return

    if game.combat_menu == "items":
        if ui.combat_back_rect.collidepoint(mouse_pos):
            game.combat_menu = "main"
            return
        for item_id, rect in ui.combat_item_rows:
            if rect.collidepoint(mouse_pos):
                if game.combat_item(item_id):
                    game.combat_menu = "main"
                return
        return

    for monster, rect in ui.combat_target_rects.items():
        if rect.collidepoint(mouse_pos):
            combat.select_target_by_object(monster)
            return

    for action, rect in ui.combat_action_rects.items():
        if rect.collidepoint(mouse_pos):
            if action == "items":
                game.combat_menu = "items"
            else:
                game.combat_action(action)
            return


def draw_back_button(surface, game, mouse_pos):
    enabled = bool(
        game.room.doors & (1 << C.OPPOSITE[game.facing])
    )
    hover = enabled and BACK_BUTTON_RECT.collidepoint(mouse_pos)

    fill = C.COLOR_BUTTON_HOVER if hover else C.COLOR_BUTTON
    if not enabled:
        fill = (30, 33, 43)
    pygame.draw.rect(surface, fill, BACK_BUTTON_RECT, border_radius=8)
    pygame.draw.rect(
        surface,
        C.COLOR_BUTTON_BORDER if enabled else C.COLOR_PANEL_BORDER,
        BACK_BUTTON_RECT,
        width=1,
        border_radius=8,
    )

    color = C.COLOR_BUTTON_TEXT if enabled else C.COLOR_MUTED
    game.ui._text_center(
        surface, "← Voltar", game.ui.font, color, BACK_BUTTON_RECT.center
    )

    facing = C.DIR_NAMES[game.facing].capitalize()
    game.ui._text(
        surface,
        f"Olhando: {facing}",
        game.ui.font_small,
        C.COLOR_MUTED,
        BACK_BUTTON_RECT.right + 14,
        BACK_BUTTON_RECT.y + 10,
    )


def draw(screen, game, mouse_pos):
    screen.fill(C.COLOR_BG)

    if game.menu_active:
        game.ui.draw_menu(screen, game, mouse_pos)
        return {}

    if game.in_combat:
        # O combate ocupa a janela inteira; o painel lateral some.
        game.ui.draw_combat_scene(screen, game, mouse_pos)
        return {}

    now = pygame.time.get_ticks() / 1000.0
    anim = game.turn_anim
    if anim is not None:
        # Virada animada: a vista nova entra pela lateral com uma borda
        # suave (wipe), evitando o corte seco entre as duas paredes.
        progress = max(
            0.0, min(1.0, anim["elapsed"] / max(0.001, anim["duration"]))
        )
        eased = progress * progress * (3.0 - 2.0 * progress)
        old_surface = pygame.Surface(
            (C.WINDOW_W, C.WINDOW_H), pygame.SRCALPHA
        )
        new_surface = pygame.Surface(
            (C.WINDOW_W, C.WINDOW_H), pygame.SRCALPHA
        )
        game.renderer.draw(
            old_surface, game.room, anim["from_facing"],
            now, game.room_monsters,
        )
        door_rects = game.renderer.draw(
            new_surface, game.room, anim["to_facing"],
            now, game.room_monsters,
        )
        room_rect = pygame.Rect(C.ROOM_X, C.ROOM_Y, C.ROOM_W, C.ROOM_H)
        screen.set_clip(room_rect)
        screen.blit(old_surface, (0, 0))

        band = max(80, C.ROOM_W // 7)
        mask = pygame.Surface((C.ROOM_W, C.ROOM_H), pygame.SRCALPHA)
        if anim["direction"] > 0:
            edge = C.ROOM_W - eased * (C.ROOM_W + band)
        else:
            edge = -band + eased * (C.ROOM_W + band)
        for x in range(C.ROOM_W):
            if anim["direction"] > 0:
                alpha = (x - edge) / band
            else:
                alpha = (edge + band - x) / band
            alpha = max(0.0, min(1.0, alpha))
            if alpha > 0:
                pygame.draw.line(
                    mask, (255, 255, 255, int(255 * alpha)),
                    (x, 0), (x, C.ROOM_H),
                )

        new_crop = new_surface.subsurface(room_rect).copy()
        new_crop.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(new_crop, room_rect.topleft)

        shade = pygame.Surface(room_rect.size, pygame.SRCALPHA)
        shade.fill(
            (0, 0, 0, int(40 * (1.0 - abs(2.0 * progress - 1.0))))
        )
        screen.blit(shade, room_rect.topleft)
        screen.set_clip(None)
    else:
        door_rects = game.renderer.draw(
            screen,
            game.room,
            game.facing,
            now,
            game.room_monsters,
        )

    # Realce suave na porta sob o mouse.
    for rect in door_rects.values():
        if rect.collidepoint(mouse_pos):
            highlight = pygame.Surface(rect.size, pygame.SRCALPHA)
            highlight.fill((255, 255, 255, 28))
            screen.blit(highlight, rect.topleft)
            pygame.draw.rect(screen, (220, 225, 245), rect, width=2)

    draw_back_button(screen, game, mouse_pos)
    game.ui.draw_objective_hints(screen, game)

    if game.pursuer_active:
        flash = pygame.time.get_ticks() < game.pursuer_warning_until
        game.ui.draw_pursuer_warning(screen, game, flash=flash)

    game.ui.draw(screen, game, mouse_pos)
    return door_rects


def main():
    pygame.init()
    pygame.display.set_caption(C.TITLE)

    screen = pygame.display.set_mode((C.WINDOW_W, C.WINDOW_H))
    clock = pygame.time.Clock()
    profile = Profile.load()
    game = Game(profile=profile)
    game.menu_active = True
    game.run_active = False

    door_rects = {}
    running = True

    while running:
        dt = clock.tick(C.FPS) / 1000.0
        mouse_pos = pygame.mouse.get_pos()

        running = handle_events(game, door_rects)
        if not running:
            break

        game.update(dt)
        door_rects = draw(screen, game, mouse_pos)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
