"""Painel lateral: status, equipamento, mochila, log e mapa."""

from __future__ import annotations

import pygame

import config as C
import consumables
import items
import sprites
from progression import CATEGORY_ORDER, UPGRADE_LIST


class Log:
    def __init__(self, max_entries=120):
        self.entries = []
        self.max_entries = max_entries

    def add(self, text, color=None):
        self.entries.append((text, color or C.COLOR_TEXT))
        if len(self.entries) > self.max_entries:
            self.entries.pop(0)


class PanelUI:
    def __init__(self, log):
        self.log = log

        self.font_title = pygame.font.SysFont("segoeui", 22, bold=True)
        self.font_huge = pygame.font.SysFont("segoeui", 52, bold=True)
        self.font_big = pygame.font.SysFont("segoeui", 18, bold=True)
        self.font = pygame.font.SysFont("segoeui", 15)
        self.font_small = pygame.font.SysFont("segoeui", 12)
        self.font_tiny = pygame.font.SysFont("segoeui", 11)

        self.X = C.PANEL_X + 14
        self.W = C.PANEL_W - 28

        # Retângulos clicáveis da tela normal.
        self.equipment_rect = pygame.Rect(0, 0, 0, 0)
        self.backpack_row_rects = []
        self.map_room_rects = {}
        self.zoom_in_rect = pygame.Rect(0, 0, 0, 0)
        self.zoom_out_rect = pygame.Rect(0, 0, 0, 0)
        self.menu_button_rect = pygame.Rect(0, 0, 0, 0)

        # Modais.
        self.modal_panel_rect = pygame.Rect(0, 0, 0, 0)
        self.modal_close_rect = pygame.Rect(0, 0, 0, 0)
        self.victory_restart_rect = pygame.Rect(0, 0, 0, 0)

        self.equip_slot_rects = {}
        self.equip_discard_rects = {}
        self.consumable_use_rects = {}
        self.consumable_discard_rects = {}
        self.discard_one_rect = pygame.Rect(0, 0, 0, 0)
        self.discard_all_rect = pygame.Rect(0, 0, 0, 0)
        self.discard_no_rect = pygame.Rect(0, 0, 0, 0)

        self.chest_target_rects = {}
        self.chest_confirm_rect = pygame.Rect(0, 0, 0, 0)
        self.chest_leave_rect = pygame.Rect(0, 0, 0, 0)

        self.catalog_rect = pygame.Rect(0, 0, 0, 0)
        self.catalog_close_rect = pygame.Rect(0, 0, 0, 0)
        self.catalog_tab_rects = {}
        self.catalog_quality_rects = {}

        # Combate (Parte 4).
        self.combat_action_rects = {}
        self.combat_target_rects = {}
        self.combat_item_rects = {}
        self.combat_back_rect = pygame.Rect(0, 0, 0, 0)
        self.death_restart_rect = pygame.Rect(0, 0, 0, 0)

        # Menu inicial e confirmação de saída.
        self.menu_door_rect = pygame.Rect(0, 0, 0, 0)
        self.menu_trap_rect = pygame.Rect(0, 0, 0, 0)
        self.menu_tab_rects = {}
        self.menu_upgrade_rects = {}
        self.quit_yes_rect = pygame.Rect(0, 0, 0, 0)
        self.quit_no_rect = pygame.Rect(0, 0, 0, 0)
        self.consumable_use_rows = []
        self.consumable_discard_rows = []
        self.combat_item_rows = []

    # ------------------------------------------------------------------
    # Desenho principal
    # ------------------------------------------------------------------
    def draw(self, surface, game, mouse_pos):
        self._draw_background(surface)
        self._draw_header(surface, game)
        self._draw_stats(surface, game)
        self._draw_equipment_button(surface, mouse_pos, game.in_combat)
        self._draw_backpack(surface, game, mouse_pos)
        self._draw_log(surface)
        self._draw_map(surface, game, mouse_pos)

        if game.modal == "equipment":
            self._draw_equipment_modal(surface, game, mouse_pos)
        elif game.modal == "catalog":
            self._draw_catalog_modal(surface, game, mouse_pos)
        elif game.modal == "chest":
            self._draw_chest_modal(surface, game, mouse_pos)
        elif game.modal == "victory":
            self._draw_victory_modal(surface, game, mouse_pos)
        elif game.modal == "dead":
            self._draw_death_modal(surface, game, mouse_pos)
        elif game.modal == "quit":
            self._draw_quit_modal(surface, mouse_pos)

    # ------------------------------------------------------------------
    # Menu inicial
    # ------------------------------------------------------------------
    def draw_menu(self, surface, game, mouse_pos):
        width, height = C.WINDOW_W, C.WINDOW_H
        surface.fill((8, 9, 14))

        # Brilho suave no fundo.
        glow = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (90, 32, 28, 40), (20, 180, 520, 520))
        pygame.draw.ellipse(glow, (30, 55, 85, 34), (760, 60, 560, 620))
        surface.blit(glow, (0, 0))

        self._text(surface, "A CAVERNA", self.font_huge, C.COLOR_GOLD,
                   58, 34)
        self._text(
            surface, "Masmorra por turnos • dois modos de descida",
            self.font, C.COLOR_MUTED, 62, 94,
        )

        # Porta clicável (lado esquerdo): modo normal.
        frame = pygame.Rect(66, 148, 334, 376)
        self.menu_door_rect = frame
        hover = frame.collidepoint(mouse_pos)
        pygame.draw.rect(surface, (45, 36, 30), frame, border_radius=12)
        pygame.draw.rect(
            surface, C.COLOR_GOLD if hover else (96, 78, 54), frame,
            width=2, border_radius=12,
        )
        door = frame.inflate(-38, -38)
        pygame.draw.rect(surface, (30, 22, 18), door, border_radius=6)
        plank = door.inflate(-18, -18)
        pygame.draw.rect(
            surface, (52, 38, 28) if hover else (42, 31, 24), plank,
            border_radius=4,
        )
        for index in range(1, 4):
            y = plank.y + plank.h * index // 4
            pygame.draw.line(
                surface, (28, 20, 16), (plank.x, y), (plank.right, y), 2,
            )
        pygame.draw.circle(
            surface, C.COLOR_GOLD,
            (plank.right - 24, plank.centery), 7,
        )
        pygame.draw.circle(surface, (70, 52, 24),
                           (plank.right - 24, plank.centery), 3)

        if hover:
            overlay = pygame.Surface(door.size, pygame.SRCALPHA)
            overlay.fill((120, 85, 30, 42))
            surface.blit(overlay, door.topleft)

        if game.run_active and game.mode == "normal":
            label = "CONTINUAR"
            hint = f"Modo normal • Andar {game.floor_number}/{C.MAX_FLOOR}"
        else:
            label = "JOGAR"
            hint = "Modo normal • 10 andares"
        self._text_center(surface, label, self.font_big, C.COLOR_TEXT,
                          (door.centerx, door.centery + 84))
        self._text_center(surface, hint, self.font_small, C.COLOR_MUTED,
                          (door.centerx, door.bottom + 14))

        # Alçapão clicável logo abaixo da porta: Dungeon Infinita.
        trap = pygame.Rect(frame.centerx - 130, 566, 260, 96)
        self.menu_trap_rect = trap
        unlocked = game.profile.infinite_unlocked
        active_infinite = game.run_active and game.mode == "infinite"
        trap_hover = unlocked and trap.collidepoint(mouse_pos)
        pygame.draw.rect(surface, (13, 13, 17), trap, border_radius=9)
        pygame.draw.rect(
            surface,
            C.COLOR_GOLD if trap_hover else
            (150, 120, 70) if unlocked else (78, 70, 62),
            trap, width=2, border_radius=9,
        )
        hatch = trap.inflate(-16, -16)
        pygame.draw.rect(
            surface,
            (50, 38, 25) if unlocked else (32, 29, 26),
            hatch, border_radius=5,
        )
        for index in range(1, 3):
            y = hatch.y + hatch.h * index // 3
            pygame.draw.line(
                surface, (22, 17, 13),
                (hatch.x, y), (hatch.right, y), 2,
            )
        pygame.draw.circle(
            surface, C.COLOR_GOLD if unlocked else (95, 86, 74),
            (hatch.centerx, hatch.centery + 2), 5,
        )
        title_color = (
            C.COLOR_GOLD if unlocked else (140, 128, 112)
        )
        self._text_center(
            surface,
            "CONTINUAR INFINITA" if active_infinite
            else "DUNGEON INFINITA",
            self.font_tiny, title_color, (trap.centerx, trap.y + 9),
        )
        if active_infinite:
            sub = f"Modo infinito • Andar {game.floor_number}"
        elif unlocked:
            sub = "Clique para descer"
        else:
            sub = "Vença os 10 andares no normal"
        self._text_center(
            surface, sub, self.font_tiny,
            C.COLOR_MUTED if unlocked else (120, 110, 100),
            (trap.centerx, trap.y + 29),
        )
        if not unlocked:
            self._text_center(
                surface, "BLOQUEADA", self.font_tiny,
                (170, 95, 85), (trap.centerx, trap.y + 47),
            )

        # Painel de melhorias (lado direito).
        panel = pygame.Rect(438, 38, 804, 644)
        pygame.draw.rect(surface, C.COLOR_PANEL, panel, border_radius=12)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, panel, width=1,
                         border_radius=12)

        self._text(surface, "MELHORIAS", self.font_title, C.COLOR_TEXT,
                   panel.x + 18, panel.y + 12)
        points_rect = pygame.Rect(panel.right - 208, panel.y + 12, 190, 30)
        pygame.draw.rect(surface, (34, 29, 20), points_rect,
                         border_radius=8)
        pygame.draw.rect(surface, C.COLOR_GOLD, points_rect, width=1,
                         border_radius=8)
        self._text_center(
            surface, f"PONTOS: {game.profile.points}",
            self.font_big, C.COLOR_GOLD, points_rect.center,
        )
        profile = game.profile
        self._text(
            surface,
            f"Melhorias: {profile.total_level} • Runs: {profile.runs} • "
            f"Melhor nível: {profile.best_level} • "
            f"Melhor andar: {profile.best_floor}",
            self.font_small, C.COLOR_MUTED,
            panel.x + 18, panel.y + 46,
        )
        self._text(
            surface,
            "Clique numa melhoria para comprar. O efeito vale para a "
            "próxima run.",
            self.font_small, C.COLOR_MUTED, panel.x + 18, panel.y + 66,
        )

        category_colors = {
            "Atributos": C.COLOR_ATTACK,
            "Progressão": C.COLOR_XP,
            "Utilidades": C.COLOR_SPECIAL,
            "Kit inicial": C.COLOR_GOOD,
            "Equipamento inicial": C.COLOR_GOLD,
        }
        tab_labels = {"Equipamento inicial": "Equipamento"}

        categories = list(CATEGORY_ORDER)
        if game.menu_category not in categories:
            game.menu_category = categories[0]

        # Abas de categorias.
        self.menu_tab_rects = {}
        tab_gap = 4
        tab_w = (
            panel.w - 32 - tab_gap * (len(categories) - 1)
        ) // len(categories)
        tab_y = panel.y + 88
        tab_h = 28
        for index, category in enumerate(categories):
            rect = pygame.Rect(
                panel.x + 16 + index * (tab_w + tab_gap),
                tab_y, tab_w, tab_h,
            )
            self.menu_tab_rects[category] = rect
            selected = game.menu_category == category
            accent = category_colors.get(category, C.COLOR_MUTED)
            hover = rect.collidepoint(mouse_pos)
            if selected:
                fill = (37, 42, 57)
            elif hover:
                fill = (30, 33, 45)
            else:
                fill = (20, 22, 30)
            pygame.draw.rect(surface, fill, rect, border_radius=7)
            pygame.draw.rect(
                surface,
                accent if selected else C.COLOR_PANEL_BORDER,
                rect, width=2 if selected else 1, border_radius=7,
            )
            self._text_center(
                surface, tab_labels.get(category, category),
                self.font_small,
                C.COLOR_TEXT if selected else C.COLOR_MUTED,
                rect.center,
            )

        # Cards da aba ativa.
        self.menu_upgrade_rects = {}
        entries = [
            entry for entry in UPGRADE_LIST
            if entry["category"] == game.menu_category
        ]
        accent = category_colors.get(game.menu_category, C.COLOR_MUTED)

        columns = 2
        gap = 12
        card_w = (panel.w - 32 - gap) // columns
        card_h = 76
        row_step = 84
        start_x = panel.x + 16
        y = panel.y + 132

        for index, entry in enumerate(entries):
            column = index % columns
            row = index // columns
            rect = pygame.Rect(
                start_x + column * (card_w + gap),
                y + row * row_step, card_w, card_h,
            )
            self.menu_upgrade_rects[entry["id"]] = rect
            level = profile.level(entry["id"])
            cost = profile.cost(entry["id"])
            maxed = cost is None
            affordable = profile.can_buy(entry["id"])
            hover = rect.collidepoint(mouse_pos)
            fill = (35, 39, 53) if hover else (24, 27, 37)
            pygame.draw.rect(surface, fill, rect, border_radius=8)
            border = (
                C.COLOR_GOLD if maxed else
                C.COLOR_GOOD if affordable else C.COLOR_PANEL_BORDER
            )
            pygame.draw.rect(surface, border, rect, width=1,
                             border_radius=8)
            pygame.draw.rect(
                surface, accent,
                pygame.Rect(rect.x, rect.y, 5, rect.h),
                border_radius=3,
            )
            self._text(
                surface, entry["name"], self.font, C.COLOR_TEXT,
                rect.x + 16, rect.y + 8,
            )
            self._text_right(
                surface, f"{level}/{entry['max']}", self.font_small,
                C.COLOR_MUTED, rect.right - 12, rect.y + 10,
            )
            self._text(
                surface, entry["desc"], self.font_small, C.COLOR_MUTED,
                rect.x + 16, rect.y + 34,
            )
            if maxed:
                cost_text, cost_color = "MÁXIMO", C.COLOR_GOLD
            elif affordable:
                cost_text, cost_color = f"Custo: {cost}", C.COLOR_GOOD
            else:
                cost_text = (
                    f"Custo: {cost} (faltam {cost - profile.points})"
                )
                cost_color = C.COLOR_BAD
            self._text(
                surface, cost_text, self.font_small, cost_color,
                rect.x + 16, rect.y + 55,
            )

        if game.menu_message:
            wrapped = self._wrap(
                game.menu_message, self.font_small, panel.w - 36
            )
            y = panel.bottom - 20 - 15 * min(len(wrapped), 2)
            for line in wrapped[:2]:
                self._text(
                    surface, line, self.font_small, C.COLOR_GOLD,
                    panel.x + 18, y,
                )
                y += 15

        if game.modal == "quit":
            self._draw_quit_modal(surface, mouse_pos)

    # ------------------------------------------------------------------
    # Dicas de orientação na HUD
    # ------------------------------------------------------------------
    def draw_objective_hints(self, surface, game):
        entries = []
        arrows = ("↑", "→", "↓", "←")
        for kind, label, color in (
            ("exit", "Saída", C.COLOR_MAP_STAIRS),
            ("button", "Botão", C.COLOR_MAP_BUTTON),
        ):
            info = game.objective_info(kind)
            if info is None:
                continue
            direction, distance = info
            if distance <= 0:
                text = f"{label}: aqui"
            else:
                index = C.DIR_NAMES.index(direction)
                text = (
                    f"{arrows[index]} {label}: {direction} • "
                    f"{distance} sala{'s' if distance > 1 else ''}"
                )
            entries.append((text, color))

        if not entries:
            return

        rect = pygame.Rect(16, 62, 292, 16 + 17 * len(entries))
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((10, 11, 16, 210))
        surface.blit(panel, rect.topleft)
        pygame.draw.rect(surface, (55, 62, 80), rect, width=1,
                         border_radius=6)
        y = rect.y + 6
        for text, color in entries:
            self._text(surface, text, self.font_small, color,
                       rect.x + 8, y)
            y += 17

    def _draw_quit_modal(self, surface, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(390, 230, 500, 250)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(surface, "Sair do jogo?", self.font_title,
                          C.COLOR_TEXT, (panel.centerx, panel.y + 42))
        self._text_center(
            surface, "Seu progresso permanente já está salvo.",
            self.font, C.COLOR_MUTED, (panel.centerx, panel.y + 82),
        )
        self._text_center(
            surface, "Tem certeza que deseja fechar?",
            self.font, C.COLOR_TEXT, (panel.centerx, panel.y + 110),
        )

        self.quit_yes_rect = pygame.Rect(
            panel.centerx - 200, panel.bottom - 76, 180, 44
        )
        self.quit_no_rect = pygame.Rect(
            panel.centerx + 20, panel.bottom - 76, 180, 44
        )
        self._button(surface, self.quit_yes_rect, "1  Sim, sair",
                     self.quit_yes_rect.collidepoint(mouse_pos))
        self._button(surface, self.quit_no_rect, "2  Não, voltar",
                     self.quit_no_rect.collidepoint(mouse_pos))

    def _draw_background(self, surface):
        pygame.draw.rect(
            surface, C.COLOR_PANEL,
            (C.PANEL_X, C.PANEL_Y, C.PANEL_W, C.PANEL_H),
        )
        pygame.draw.line(
            surface, C.COLOR_PANEL_BORDER,
            (C.PANEL_X, 0), (C.PANEL_X, C.PANEL_H), 2,
        )

    def _draw_header(self, surface, game):
        if game.mode == "infinite":
            floor_label = f"ANDAR {game.floor_number} / ∞"
        else:
            floor_label = f"ANDAR {game.floor_number} / {C.MAX_FLOOR}"
        self._text(surface, floor_label,
                   self.font_title, C.COLOR_TEXT, self.X, 10)
        self._text(
            surface,
            f"Nível {game.player.level} • XP {game.player.xp}/"
            f"{game.player.xp_next} • Turno {game.turn}",
            self.font_tiny, C.COLOR_MUTED, self.X, 37,
        )

        status = game.pursuer_status()
        if status is not None:
            text, color = status
            self._text_right(surface, text, self.font_tiny, color,
                             self.X + self.W, 53)
        else:
            self._text(surface, f"Semente {game.seed}", self.font_tiny,
                       C.COLOR_MUTED, self.X, 53)

        pygame.draw.line(
            surface, C.COLOR_PANEL_BORDER,
            (self.X, 70), (self.X + self.W, 70), 1,
        )

        self.menu_button_rect = pygame.Rect(
            self.X + self.W - 56, 8, 56, 20
        )
        self._small_button(surface, self.menu_button_rect, "MENU", False)

    def _draw_stats(self, surface, game):
        player = game.player

        # Vida.
        y = 78
        self._text(surface, "VIDA", self.font_tiny, C.COLOR_MUTED,
                   self.X, y + 2)
        bar = pygame.Rect(self.X + 48, y, self.W - 100, 18)
        self._bar(surface, bar, player.hp, player.max_hp, C.COLOR_HP)
        value = f"{player.hp}/{player.max_hp}"
        self._text_right(surface, value, self.font_tiny, C.COLOR_TEXT,
                         self.X + self.W, y + 1)

        # Ataque, defesa e velocidade.
        y = 106
        gap = 6
        box_w = (self.W - 2 * gap) // 3
        self._stat_box(surface, pygame.Rect(self.X, y, box_w, 34),
                       "ATQ", player.attack, C.COLOR_ATTACK)
        self._stat_box(surface, pygame.Rect(self.X + box_w + gap, y,
                                            box_w, 34),
                       "DEF", player.defense, C.COLOR_DEFENSE)
        self._stat_box(surface,
                       pygame.Rect(self.X + 2 * (box_w + gap), y,
                                   box_w, 34),
                       "VEL", player.combat_vel if game.in_combat
                       else player.vel, C.COLOR_VEL)

        # Experiência (a barra "especial" fica reservada para a Parte 5).
        self._text(surface, "XP", self.font_tiny, C.COLOR_MUTED,
                   self.X, 147)
        if player.speed_boost_active:
            self._text_right(
                surface,
                f"Poção: VEL x2 — {player.speed_boost_turns}t",
                self.font_tiny, C.COLOR_VEL, self.X + self.W, 147,
            )
        bar = pygame.Rect(self.X, 160, self.W, 16)
        self._bar(surface, bar, player.xp, player.xp_next, C.COLOR_XP)
        self._text_center(surface, f"{player.xp}/{player.xp_next}",
                          self.font_tiny, C.COLOR_TEXT, bar.center)

    def _draw_equipment_button(self, surface, mouse_pos, in_combat=False):
        self.equipment_rect = pygame.Rect(self.X, 182, self.W, 32)
        label = "Itens de combate (TAB)" if in_combat \
            else "Equipamento / Mochila (TAB)"
        self._button(surface, self.equipment_rect, label,
                     self.equipment_rect.collidepoint(mouse_pos))

    def _draw_backpack(self, surface, game, mouse_pos):
        inventory = game.player.inventory
        self._text(surface, "MOCHILA", self.font_tiny, C.COLOR_MUTED,
                   self.X, 222)
        self._text_right(
            surface,
            f"{inventory.total_items()}/{inventory.capacity} itens",
            self.font_tiny, C.COLOR_MUTED, self.X + self.W, 222,
        )

        self.backpack_row_rects = []
        units = inventory.unit_list()
        if not units:
            self._text(surface, "vazia — abra baús para achar itens.",
                       self.font_small, C.COLOR_MUTED, self.X, 242)
            return

        y = 240
        shown = units[:7]
        for item_id in shown:
            info = consumables.CONSUMABLES[item_id]
            rect = pygame.Rect(self.X, y, self.W, 17)
            hover = rect.collidepoint(mouse_pos)

            if hover:
                pygame.draw.rect(surface, (32, 35, 47), rect,
                                 border_radius=4)

            icon_rect = pygame.Rect(rect.x + 2, rect.y + 1, 15, 15)
            self._draw_consumable_icon(surface, icon_rect, item_id)

            self._text(
                surface,
                info["name"],
                self.font_small, C.COLOR_TEXT, rect.x + 23, rect.y + 1,
            )
            self.backpack_row_rects.append((item_id, rect))
            y += 18

        remaining = len(units) - len(shown)
        if remaining > 0:
            self._text(
                surface,
                f"e mais {remaining} item(ns) — TAB para ver",
                self.font_tiny, C.COLOR_MUTED,
                self.X + 23, y - 2,
            )

    def _draw_log(self, surface):
        self._text(surface, "LOG", self.font_tiny, C.COLOR_MUTED,
                   self.X, 374)
        log_rect = pygame.Rect(self.X, 392, self.W, 90)
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, log_rect,
                         border_radius=8)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, log_rect, width=1,
                         border_radius=8)

        lines = []
        for text, color in self.log.entries:
            for wrapped in self._wrap(text, self.font_small, log_rect.w - 16):
                lines.append((wrapped, color))

        max_lines = (log_rect.h - 10) // 14
        lines = lines[-max_lines:]

        y = log_rect.y + 6
        for text, color in lines:
            self._text(surface, text, self.font_small, color,
                       log_rect.x + 8, y)
            y += 14

    # ------------------------------------------------------------------
    # Mapa
    # ------------------------------------------------------------------
    def _draw_map(self, surface, game, mouse_pos):
        floor = game.floor
        self._text(surface, "MAPA", self.font_tiny, C.COLOR_MUTED,
                   self.X, 497)

        self.zoom_out_rect = pygame.Rect(self.X + self.W - 54, 494, 22, 22)
        self.zoom_in_rect = pygame.Rect(self.X + self.W - 26, 494, 22, 22)
        self._small_button(surface, self.zoom_out_rect, "−",
                           self.zoom_out_rect.collidepoint(mouse_pos))
        self._small_button(surface, self.zoom_in_rect, "+",
                           self.zoom_in_rect.collidepoint(mouse_pos))

        map_rect = pygame.Rect(self.X, 516, self.W, 192)
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, map_rect,
                         border_radius=8)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, map_rect, width=1,
                         border_radius=8)

        max_cell = min(
            (map_rect.w - 8) // floor.w,
            (map_rect.h - 8) // floor.h,
        )
        cell = max(8, min(max_cell, int(max_cell * game.map_zoom)))
        total_w = floor.w * cell
        total_h = floor.h * cell
        ox = map_rect.centerx - total_w // 2
        oy = map_rect.centery - total_h // 2

        self.map_room_rects = {}

        for y in range(floor.h):
            for x in range(floor.w):
                room = floor.room_at((x, y))
                rect = pygame.Rect(ox + x * cell, oy + y * cell, cell, cell)
                self.map_room_rects[(x, y)] = rect

                if not room.seen:
                    fill = C.COLOR_MAP_UNKNOWN
                elif room.content == "stairs":
                    fill = (C.COLOR_MAP_STAIRS_LOCKED if room.locked
                            else C.COLOR_MAP_STAIRS)
                elif room.visited:
                    fill = C.COLOR_MAP_VISITED
                else:
                    fill = C.COLOR_MAP_SEEN

                pygame.draw.rect(surface, fill, rect)
                pygame.draw.rect(surface, C.COLOR_MAP_GRID, rect, width=1)

                if room.seen and room.content == "button":
                    marker = max(5, cell // 3)
                    marker_rect = pygame.Rect(
                        rect.centerx - marker // 2,
                        rect.centery - marker // 2,
                        marker, marker,
                    )
                    color = (80, 120, 85) if room.pressed else C.COLOR_MAP_BUTTON
                    pygame.draw.rect(surface, color, marker_rect)

                if room.seen and room.content == "chest":
                    marker = max(5, cell // 3)
                    marker_rect = pygame.Rect(
                        rect.centerx - marker // 2,
                        rect.centery - marker // 2,
                        marker, marker,
                    )
                    has_item = room.loot is not None or not room.opened
                    color = C.COLOR_GOLD if has_item else (120, 95, 45)
                    pygame.draw.rect(surface, color, marker_rect,
                                     border_radius=2)
                    pygame.draw.line(
                        surface,
                        (70, 50, 20),
                        (marker_rect.left, marker_rect.centery),
                        (marker_rect.right, marker_rect.centery),
                        1,
                    )

                if room.seen and room.content == "stairs":
                    # Pequena escada: ícone da saída do andar.
                    step = max(2, cell // 8)
                    start_x = rect.centerx - step
                    start_y = rect.centery - step
                    icon_color = (18, 45, 28)
                    for index in range(3):
                        pygame.draw.rect(
                            surface, icon_color,
                            (start_x + index * step,
                             start_y + index * step,
                             step, step),
                        )

                here = [
                    monster for monster in floor.living_monsters
                    if monster.pos == room.pos
                ]
                # O Minotauro é sempre mostrado, mesmo em sala não vista.
                visible_monsters = room.seen or any(
                    monster.is_pursuer() for monster in here
                )
                if here and visible_monsters:
                    radius = max(3, cell // 7)
                    pursuer = any(monster.is_pursuer() for monster in here)
                    color = (C.COLOR_MAP_PURSUER if pursuer
                             else C.COLOR_MAP_MONSTER)
                    if len(here) == 1:
                        pygame.draw.circle(
                            surface, color, rect.center, radius,
                        )
                    else:
                        for index in range(min(3, len(here))):
                            offset = (index - 1) * radius
                            pygame.draw.circle(
                                surface, color,
                                (rect.centerx + offset, rect.centery),
                                max(2, radius - 1),
                            )

                if room.seen and room.pos == floor.entry:
                    pygame.draw.circle(surface, C.COLOR_GOOD,
                                       (rect.x + 5, rect.y + 5), 3)

                if room.pos == game.pos:
                    pygame.draw.rect(surface, C.COLOR_MAP_CURRENT, rect,
                                     width=2)
                    if cell >= 16:
                        self._facing_triangle(surface, rect, game.facing)

                self._draw_map_doors(surface, floor, room, rect, cell)

    def _draw_map_doors(self, surface, floor, room, rect, cell):
        # Salas vistas revelam as portas que possuem.
        if not room.seen:
            return

        inset = max(3, int(cell * 0.3))
        for direction in range(4):
            if not (room.doors & (1 << direction)):
                continue

            neighbor_pos = floor.neighbor_pos(room.pos, direction)
            if not floor.in_bounds(neighbor_pos):
                continue

            if direction == 0:
                y = rect.top
                pygame.draw.line(
                    surface, C.COLOR_MAP_DOOR,
                    (rect.x + inset, y), (rect.right - inset, y), 2,
                )
            elif direction == 2:
                y = rect.bottom
                pygame.draw.line(
                    surface, C.COLOR_MAP_DOOR,
                    (rect.x + inset, y), (rect.right - inset, y), 2,
                )
            elif direction == 1:
                x = rect.right
                pygame.draw.line(
                    surface, C.COLOR_MAP_DOOR,
                    (x, rect.y + inset), (x, rect.bottom - inset), 2,
                )
            else:
                x = rect.left
                pygame.draw.line(
                    surface, C.COLOR_MAP_DOOR,
                    (x, rect.y + inset), (x, rect.bottom - inset), 2,
                )

    def _facing_triangle(self, surface, rect, facing):
        cx, cy = rect.center
        size = max(3, rect.w // 7)
        if facing == 0:
            points = [(cx, cy - size), (cx - size, cy + size),
                      (cx + size, cy + size)]
        elif facing == 1:
            points = [(cx + size, cy), (cx - size, cy - size),
                      (cx - size, cy + size)]
        elif facing == 2:
            points = [(cx, cy + size), (cx - size, cy - size),
                      (cx + size, cy - size)]
        else:
            points = [(cx - size, cy), (cx + size, cy - size),
                      (cx + size, cy + size)]
        pygame.draw.polygon(surface, C.COLOR_MAP_CURRENT, points)

    # ------------------------------------------------------------------
    # Modal de equipamento e mochila
    # ------------------------------------------------------------------
    def _draw_equipment_modal(self, surface, game, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(140, 40, 1000, 640)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(surface, "Equipamento e Mochila", self.font_title,
                          C.COLOR_TEXT, (panel.centerx, panel.y + 28))
        self._text_center(
            surface,
            "TAB/I fecha • clique numa mão para guardar ou equipar • "
            "clique na reserva para equipar",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 52),
        )

        self.catalog_rect = pygame.Rect(
            panel.right - 170, panel.y + 16, 150, 30
        )
        self._small_button(
            surface, self.catalog_rect, "Catálogo de itens",
            self.catalog_rect.collidepoint(mouse_pos),
        )

        player = game.player
        totals = player.totals()

        # Resumo dos atributos.
        summary_w = 150
        summary_gap = 16
        summary_total = 4 * summary_w + 3 * summary_gap
        summary_x = panel.centerx - summary_total // 2
        summary_y = panel.y + 78
        values = (
            ("ATQ", totals["atk"], C.COLOR_ATTACK),
            ("DEF", totals["def"], C.COLOR_DEFENSE),
            ("VEL", totals["vel"], C.COLOR_VEL),
            ("HP MAX", totals["hp"], C.COLOR_HP),
        )
        for index, (label, value, color) in enumerate(values):
            self._stat_box(
                surface,
                pygame.Rect(summary_x + index * (summary_w + summary_gap),
                            summary_y, summary_w, 34),
                label, value, color,
            )

        left_x = panel.x + 30
        left_w = 470
        right_x = panel.x + 520
        right_w = panel.w - 550

        self._text(surface, "EQUIPAMENTO", self.font_tiny, C.COLOR_MUTED,
                   left_x, panel.y + 126)

        self.equip_slot_rects = {}
        self.equip_discard_rects = {}
        slot_rows = (
            ("head", "Cabeça"),
            ("body", "Corpo"),
            ("legs", "Calças"),
            ("right", "Mão direita"),
            ("left", "Mão esquerda"),
            ("stored", "Reserva (1 arma)"),
        )
        row_h = 54
        row_gap = 6
        row_y = panel.y + 144
        for slot, label in slot_rows:
            rect = pygame.Rect(left_x, row_y, left_w, row_h)
            hover = rect.collidepoint(mouse_pos)
            self._slot(surface, rect, hover)

            if slot == "stored":
                item = player.stored_weapon
            else:
                item = player.equipment.item_at(slot)

            icon_rect = pygame.Rect(rect.x + 8, rect.y + 9, 36, 36)
            self._draw_item_icon(surface, icon_rect, item)

            self._text(surface, label, self.font_tiny, C.COLOR_MUTED,
                       rect.x + 52, rect.y + 5)

            if item is None:
                self._text(surface, "vazio", self.font, C.COLOR_MUTED,
                           rect.x + 52, rect.y + 21)
            else:
                self._text(surface, item.name, self.font,
                           self._item_name_color(item),
                           rect.x + 52, rect.y + 19)
                meta = item.quality_name
                if item.material_name:
                    meta += f" • {item.material_name}"
                self._text(
                    surface,
                    f"{meta} • {self._item_stat_text(item)}",
                    self.font_tiny, C.COLOR_MUTED, rect.x + 52,
                    rect.y + 37,
                )
                if hover and slot in ("right", "left"):
                    action = (
                        "guardar" if item is not None else "equipar aqui"
                    )
                    self._text_right(
                        surface, action, self.font_tiny, C.COLOR_GOLD,
                        rect.right - 100, rect.y + 5,
                    )
                elif hover and slot == "stored":
                    self._text_right(
                        surface, "equipar", self.font_tiny, C.COLOR_GOLD,
                        rect.right - 100, rect.y + 5,
                    )

                discard_rect = pygame.Rect(
                    rect.right - 92, rect.y + 6, 84, 22
                )
                self._small_button(
                    surface, discard_rect, "Descartar",
                    discard_rect.collidepoint(mouse_pos),
                )
                self.equip_discard_rects[slot] = discard_rect

            self.equip_slot_rects[slot] = rect
            row_y += row_h + row_gap

        footer_y = row_y + 6
        notes = (
            "Armaduras só trocam em baús. Armas de duas mãos ocupam as duas mãos.",
            "Clique numa mão para guardar; mão vazia equipa a reserva nela.",
            "A reserva guarda 1 arma ou escudo e não conta nos atributos.",
            "A VEL define a ordem dos ataques no combate.",
            "Itens de combate são usados pelo menu durante a luta.",
        )
        for index, note in enumerate(notes):
            color = C.COLOR_COMBAT if index == 4 else C.COLOR_MUTED
            self._text(surface, note, self.font_small, color,
                       left_x, footer_y + index * 18)

        if player.speed_boost_active:
            self._text(
                surface,
                f"Poção ativa: VEL x2 em combate por "
                f"{player.speed_boost_turns} turnos.",
                self.font_small, C.COLOR_VEL, left_x, footer_y + 98,
            )

        self.modal_close_rect = pygame.Rect(
            panel.right - 150, panel.bottom - 50, 120, 34
        )
        self._button(surface, self.modal_close_rect, "Fechar",
                     self.modal_close_rect.collidepoint(mouse_pos))

        # ------------------------------------------------------------------
        # Mochila
        # ------------------------------------------------------------------
        self._text(surface, "MOCHILA", self.font_tiny, C.COLOR_MUTED,
                   right_x, panel.y + 126)
        inventory = player.inventory
        self._text_right(
            surface,
            f"{inventory.total_items()}/{inventory.capacity} itens",
            self.font_tiny, C.COLOR_MUTED, right_x + right_w,
            panel.y + 126,
        )

        self.consumable_use_rects = {}
        self.consumable_discard_rects = {}
        self.consumable_use_rows = []
        self.consumable_discard_rows = []

        list_y = panel.y + 146
        units = inventory.unit_list()
        free = inventory.free_slots()

        if len(units) <= 12:
            # Poucos itens: lista detalhada com os espaços vazios.
            row_step = 31
            rows = units + [None] * free
            max_rows = 12
            hidden = 0
            if len(rows) > max_rows:
                hidden = len(rows) - max_rows
                rows = rows[:max_rows]
            for index, entry in enumerate(rows):
                rect = pygame.Rect(right_x, list_y + index * row_step,
                                   right_w, 28)
                if entry is None:
                    pygame.draw.rect(surface, (22, 24, 32), rect,
                                     border_radius=4)
                    self._text(surface, "—", self.font_small,
                               (60, 64, 78), rect.x + 10, rect.y + 6)
                    continue

                item_id = entry
                info = consumables.CONSUMABLES[item_id]
                hover = rect.collidepoint(mouse_pos)
                self._slot(surface, rect, hover)

                icon_rect = pygame.Rect(rect.x + 5, rect.y + 4, 20, 20)
                self._draw_consumable_icon(surface, icon_rect, item_id)

                self._text(
                    surface,
                    f"{index + 1}  {info['name']}",
                    self.font_small, C.COLOR_TEXT, rect.x + 32, rect.y + 6,
                )

                use_rect = pygame.Rect(
                    rect.right - 132, rect.y + 3, 52, 22
                )
                discard_rect = pygame.Rect(
                    rect.right - 76, rect.y + 3, 72, 22
                )
                if info["scope"] == "combat":
                    usable = game.in_combat or game.debug_combat
                elif info["scope"] == "explore":
                    usable = not game.in_combat
                else:
                    usable = True
                self._small_button(
                    surface, use_rect, "Usar",
                    use_rect.collidepoint(mouse_pos), enabled=usable,
                )
                self._small_button(
                    surface, discard_rect, "Descartar",
                    discard_rect.collidepoint(mouse_pos),
                )

                self.consumable_use_rows.append((item_id, use_rect))
                self.consumable_discard_rows.append((item_id, discard_rect))
                self.consumable_use_rects.setdefault(item_id, use_rect)
                self.consumable_discard_rects.setdefault(
                    item_id, discard_rect
                )

            self._text(
                surface,
                "1-9 usar • Shift+1-9 descartar • os botões também "
                "funcionam.",
                self.font_small, C.COLOR_MUTED,
                right_x, list_y + max_rows * row_step + 18,
            )
            if hidden:
                self._text(
                    surface, f"+{hidden} espaços livres na mochila.",
                    self.font_small, C.COLOR_MUTED,
                    right_x, list_y + max_rows * row_step + 2,
                )
            if game.debug_combat:
                self._text(
                    surface, "MODO DEBUG DE COMBATE LIGADO",
                    self.font_small, C.COLOR_COMBAT,
                    right_x, list_y + max_rows * row_step + 36,
                )
        else:
            # Mochila cheia: grade compacta com todos os itens, sem
            # cortar a lista em 12 como antes.
            columns = 3
            gap_x = 8
            gap_y = 4
            cell_w = (right_w - gap_x * (columns - 1)) // columns
            cell_h = 50
            for index, item_id in enumerate(units):
                info = consumables.CONSUMABLES[item_id]
                column = index % columns
                row = index // columns
                rect = pygame.Rect(
                    right_x + column * (cell_w + gap_x),
                    list_y + row * (cell_h + gap_y),
                    cell_w, cell_h,
                )
                hover = rect.collidepoint(mouse_pos)
                self._slot(surface, rect, hover)

                icon_rect = pygame.Rect(rect.x + 5, rect.y + 4, 18, 18)
                self._draw_consumable_icon(surface, icon_rect, item_id)

                self._text(
                    surface, info["name"], self.font_tiny,
                    C.COLOR_TEXT, rect.x + 26, rect.y + 3,
                )
                self._text(
                    surface, consumables.scope_label(item_id),
                    self.font_tiny, C.COLOR_MUTED,
                    rect.x + 26, rect.y + 17,
                )

                use_rect = pygame.Rect(rect.x + 5, rect.y + 29, 58, 18)
                discard_rect = pygame.Rect(
                    rect.x + 67, rect.y + 29, cell_w - 72, 18
                )
                if info["scope"] == "combat":
                    usable = game.in_combat or game.debug_combat
                elif info["scope"] == "explore":
                    usable = not game.in_combat
                else:
                    usable = True
                self._small_button(
                    surface, use_rect, "Usar",
                    use_rect.collidepoint(mouse_pos), enabled=usable,
                )
                self._small_button(
                    surface, discard_rect, "Descartar",
                    discard_rect.collidepoint(mouse_pos),
                )

                self.consumable_use_rows.append((item_id, use_rect))
                self.consumable_discard_rows.append((item_id, discard_rect))
                self.consumable_use_rects.setdefault(item_id, use_rect)
                self.consumable_discard_rects.setdefault(
                    item_id, discard_rect
                )

            used_rows = (len(units) + columns - 1) // columns
            hint_y = list_y + used_rows * (cell_h + gap_y) + 4
            self._text(
                surface,
                "1-9 usar • Shift+1-9 descartar • os botões também "
                "funcionam.",
                self.font_small, C.COLOR_MUTED, right_x, hint_y,
            )
            if game.debug_combat:
                self._text(
                    surface, "MODO DEBUG DE COMBATE LIGADO",
                    self.font_small, C.COLOR_COMBAT,
                    right_x, hint_y + 18,
                )

        # Confirmação de descarte.
        if game.pending_discard is not None:
            self._draw_discard_confirmation(
                surface, panel, game.pending_discard,
                game.player.inventory.count(game.pending_discard),
                mouse_pos,
            )

        if game.pending_equip_discard is not None:
            slot = game.pending_equip_discard
            item = (
                player.stored_weapon if slot == "stored"
                else player.equipment.item_at(slot)
            )
            self._draw_equip_discard_confirmation(
                surface, panel, item, mouse_pos
            )

    def _draw_equip_discard_confirmation(
        self, surface, panel, item, mouse_pos
    ):
        shade = pygame.Surface(panel.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 130))
        surface.blit(shade, panel.topleft)

        name = item.name if item is not None else "item"
        confirm = pygame.Rect(panel.centerx - 270, panel.centery - 95,
                              540, 190)
        pygame.draw.rect(surface, C.COLOR_PANEL, confirm, border_radius=12)
        pygame.draw.rect(surface, C.COLOR_BAD, confirm, width=2,
                         border_radius=12)

        self._text_center(
            surface, f"Descartar {name}?", self.font_big,
            C.COLOR_TEXT, (confirm.centerx, confirm.y + 30),
        )
        self._text_center(
            surface,
            "O equipamento será perdido para sempre. Isso libera o slot.",
            self.font_small, C.COLOR_MUTED,
            (confirm.centerx, confirm.y + 58),
        )

        button_y = confirm.bottom - 54
        self.discard_one_rect = pygame.Rect(
            confirm.centerx - 170, button_y, 150, 34
        )
        self.discard_no_rect = pygame.Rect(
            confirm.centerx + 20, button_y, 150, 34
        )
        self._button(
            surface, self.discard_one_rect, "1  Descartar",
            self.discard_one_rect.collidepoint(mouse_pos),
        )
        self._button(
            surface, self.discard_no_rect, "2  Cancelar",
            self.discard_no_rect.collidepoint(mouse_pos),
        )

    # ------------------------------------------------------------------
    # Catálogo de equipamentos
    # ------------------------------------------------------------------
    def _draw_catalog_modal(self, surface, game, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(120, 16, 1040, 688)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(
            surface, "Catálogo de Equipamentos", self.font_title,
            C.COLOR_TEXT, (panel.centerx, panel.y + 30),
        )
        self._text_center(
            surface,
            "Todos os itens do jogo. A qualidade muda ATQ/DEF; "
            "a VEL é fixa.",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 54),
        )

        # Abas.
        self.catalog_tab_rects = {}
        tab_w, tab_h = 170, 30
        tabs = (("weapons", "Armas"), ("armor", "Armaduras"))
        total_w = len(tabs) * tab_w + (len(tabs) - 1) * 12
        start_x = panel.centerx - total_w // 2
        tab_y = panel.y + 78
        for index, (key, label) in enumerate(tabs):
            rect = pygame.Rect(
                start_x + index * (tab_w + 12), tab_y, tab_w, tab_h
            )
            selected = game.catalog_tab == key
            self._target_button(
                surface, rect, label, selected,
                rect.collidepoint(mouse_pos),
            )
            self.catalog_tab_rects[key] = rect

        # Filtro de qualidade.
        self.catalog_quality_rects = {}
        quality_w, quality_h, quality_gap = 160, 30, 8
        qualities = items.QUALITY_ORDER
        total_w = (
            len(qualities) * quality_w
            + (len(qualities) - 1) * quality_gap
        )
        start_x = panel.centerx - total_w // 2
        quality_y = panel.y + 118
        for index, key in enumerate(qualities):
            rect = pygame.Rect(
                start_x + index * (quality_w + quality_gap),
                quality_y, quality_w, quality_h,
            )
            selected = game.catalog_quality == key
            label = f"{items.QUALITIES[key][0]} {items.QUALITIES[key][2]:.2f}x"
            self._target_button(
                surface, rect, label, selected,
                rect.collidepoint(mouse_pos),
            )
            self.catalog_quality_rects[key] = rect

        # Lista.
        quality = game.catalog_quality
        if game.catalog_tab == "weapons":
            entries = [
                items.make_weapon(kind, quality)
                for kind in items.WEAPONS
            ]
        else:
            entries = [
                items.make_armor(slot, material, quality)
                for slot in ("head", "body", "legs")
                for material in items.MATERIALS
            ]

        col_w = (panel.w - 80) // 2
        row_h = 64
        row_gap = 6
        per_col = 6
        x0 = panel.x + 30
        y0 = panel.y + 168

        for index, item in enumerate(entries):
            col = index // per_col
            row = index % per_col
            rect = pygame.Rect(
                x0 + col * (col_w + 20),
                y0 + row * (row_h + row_gap),
                col_w, row_h,
            )
            self._slot(surface, rect, rect.collidepoint(mouse_pos))

            icon_rect = pygame.Rect(rect.x + 8, rect.y + 12, 40, 40)
            self._draw_item_icon(surface, icon_rect, item)

            self._text(
                surface, item.name, self.font,
                self._item_name_color(item), rect.x + 58, rect.y + 6,
            )

            if item.is_hand:
                meta = item.hand_label
            else:
                meta = (
                    f"{item.slot_label} • "
                    f"{item.material_name or '—'}"
                )
            meta += f" • Qualidade: {item.quality_name}"
            self._text(
                surface, meta, self.font_tiny, C.COLOR_MUTED,
                rect.x + 58, rect.y + 25,
            )
            self._text(
                surface, self._item_stat_text(item), self.font_small,
                C.COLOR_TEXT, rect.x + 58, rect.y + 41,
            )

        # Legenda e fechamento.
        multiplier = items.QUALITIES[quality][2]
        stat_name = "ATQ/DEF" if game.catalog_tab == "weapons" else "DEF"
        note = (
            f"Qualidade: {items.QUALITIES[quality][0]} — "
            f"{stat_name} x{multiplier:.2f}; VEL não muda."
        )
        self._text(
            surface, note, self.font_small, C.COLOR_MUTED,
            panel.x + 30, panel.bottom - 64,
        )

        self.catalog_close_rect = pygame.Rect(
            panel.right - 160, panel.bottom - 60, 130, 36
        )
        self._button(
            surface, self.catalog_close_rect, "Voltar",
            self.catalog_close_rect.collidepoint(mouse_pos),
        )

    def _draw_discard_confirmation(
        self, surface, panel, item_id, quantity, mouse_pos
    ):
        shade = pygame.Surface(panel.size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 130))
        surface.blit(shade, panel.topleft)

        info = consumables.CONSUMABLES.get(item_id)
        name = info["name"] if info else item_id
        quantity = max(1, int(quantity))

        confirm = pygame.Rect(panel.centerx - 270, panel.centery - 95,
                              540, 190)
        pygame.draw.rect(surface, C.COLOR_PANEL, confirm, border_radius=12)
        pygame.draw.rect(surface, C.COLOR_BAD, confirm, width=2,
                         border_radius=12)

        self._text_center(surface, f"Descartar {name}?", self.font_big,
                          C.COLOR_TEXT, (confirm.centerx, confirm.y + 30))
        self._text_center(
            surface,
            f"Você tem {quantity}. Escolha quantas unidades descartar.",
            self.font_small, C.COLOR_MUTED,
            (confirm.centerx, confirm.y + 58),
        )

        button_y = confirm.bottom - 54
        self.discard_one_rect = pygame.Rect(
            confirm.centerx - 237, button_y, 150, 34
        )
        self.discard_all_rect = pygame.Rect(
            confirm.centerx - 75, button_y, 150, 34
        )
        self.discard_no_rect = pygame.Rect(
            confirm.centerx + 87, button_y, 150, 34
        )
        self._button(surface, self.discard_one_rect, "1  Descartar 1",
                     self.discard_one_rect.collidepoint(mouse_pos))
        self._button(
            surface, self.discard_all_rect,
            f"2  Descartar todos ({quantity})",
            self.discard_all_rect.collidepoint(mouse_pos),
        )
        self._button(surface, self.discard_no_rect, "3  Cancelar",
                     self.discard_no_rect.collidepoint(mouse_pos))

    # ------------------------------------------------------------------
    # Modal de baú
    # ------------------------------------------------------------------
    def _draw_chest_modal(self, surface, game, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(260, 90, 760, 540)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(surface, "BAÚ", self.font_title, C.COLOR_GOLD,
                          (panel.centerx, panel.y + 28))
        self._text_center(
            surface,
            "Escolha o que fazer com o item. O que ficar continua no baú.",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 52),
        )

        item = game.room.loot
        if item is None:
            self.chest_confirm_rect = pygame.Rect(0, 0, 0, 0)
            self.chest_leave_rect = pygame.Rect(
                panel.centerx - 90, panel.bottom - 58, 180, 40
            )
            self._button(surface, self.chest_leave_rect, "Fechar",
                         self.chest_leave_rect.collidepoint(mouse_pos))
            self.chest_target_rects = {}
            return

        # Cartão do item.
        card = pygame.Rect(panel.x + 30, panel.y + 76,
                           panel.w - 60, 104)
        self._slot(surface, card, False)
        icon_rect = pygame.Rect(card.x + 16, card.y + 20, 64, 64)
        self._draw_item_icon(surface, icon_rect, item)

        self._text(surface, item.name, self.font_big,
                   self._item_name_color(item), card.x + 96, card.y + 14)

        meta = item.hand_label if item.is_hand else item.slot_label
        meta += f" • Qualidade: {item.quality_name}"
        if item.material_name:
            meta += f" • Material: {item.material_name}"
        self._text(surface, meta, self.font_small, C.COLOR_MUTED,
                   card.x + 96, card.y + 38)

        self._text(surface, self._item_stat_text(item), self.font,
                   C.COLOR_TEXT, card.x + 96, card.y + 60)

        # Destinos.
        if item.is_armor:
            targets = ((item.slot, items.ARMOR_INFO[item.slot]["label"]),)
        elif item.two_handed:
            targets = (("right", "As duas mãos"), ("stored", "Reserva"))
        else:
            targets = (
                ("right", "Mão direita"),
                ("left", "Mão esquerda"),
                ("stored", "Reserva"),
            )

        valid_targets = {target for target, _label in targets}
        if game.chest_target not in valid_targets:
            game.chest_target = targets[0][0]

        target_y = card.bottom + 16
        self._text(surface, "DESTINO", self.font_tiny, C.COLOR_MUTED,
                   panel.x + 30, target_y)

        self.chest_target_rects = {}
        button_w = 150
        button_gap = 10
        total_w = len(targets) * button_w + (len(targets) - 1) * button_gap
        start_x = panel.centerx - total_w // 2
        button_y = target_y + 18
        for index, (target, label) in enumerate(targets):
            rect = pygame.Rect(
                start_x + index * (button_w + button_gap),
                button_y, button_w, 34,
            )
            selected = game.chest_target == target
            self._target_button(surface, rect, label, selected,
                                rect.collidepoint(mouse_pos))
            self.chest_target_rects[target] = rect

        preview = game.player.preview_equip(item, game.chest_target)
        before = preview["before"]
        after = preview["after"]

        # Prévia.
        box = pygame.Rect(panel.x + 30, button_y + 50,
                          panel.w - 60, 170)
        self._slot(surface, box, False)
        self._text(surface, "PRÉVIA DOS ATRIBUTOS", self.font_tiny,
                   C.COLOR_MUTED, box.x + 12, box.y + 8)
        if game.player.speed_boost_active:
            self._text_right(
                surface,
                f"Poção: VEL x2 em combate por "
                f"{game.player.speed_boost_turns} turnos",
                self.font_tiny, C.COLOR_VEL, box.right - 12, box.y + 8,
            )

        columns = (
            (box.x + 16, "Atributo"),
            (box.x + 220, "Agora"),
            (box.x + 360, "Depois"),
            (box.x + 500, "Mudança"),
        )
        for x, label in columns:
            self._text(surface, label, self.font_tiny, C.COLOR_MUTED,
                       x, box.y + 30)

        rows = (
            ("ATQ", "atk", C.COLOR_ATTACK),
            ("DEF", "def", C.COLOR_DEFENSE),
            ("VEL", "vel", C.COLOR_VEL),
            ("HP MAX", "hp", C.COLOR_HP),
        )
        for index, (label, key, color) in enumerate(rows):
            y = box.y + 50 + index * 23
            self._text(surface, label, self.font_small, color,
                       box.x + 16, y)
            self._text(surface, str(before[key]), self.font_small,
                       C.COLOR_TEXT, box.x + 220, y)
            self._text(surface, str(after[key]), self.font_small,
                       C.COLOR_TEXT, box.x + 360, y)

            delta = after[key] - before[key]
            if delta > 0:
                delta_text = f"+{delta}"
                delta_color = C.COLOR_GOOD
            elif delta < 0:
                delta_text = str(delta)
                delta_color = C.COLOR_BAD
            else:
                delta_text = "0"
                delta_color = C.COLOR_MUTED
            self._text(surface, delta_text, self.font_small,
                       delta_color, box.x + 500, y)

        if game.chest_target == "stored":
            self._text(
                surface,
                "A reserva não conta nos atributos; a troca é só de item.",
                self.font_small, C.COLOR_MUTED, box.x + 16,
                box.bottom - 20,
            )
        elif not preview["valid"]:
            self._text(
                surface, preview["reason"], self.font_small,
                C.COLOR_BAD, box.x + 16, box.bottom - 20,
            )

        # Resultado da troca.
        outcome_y = box.bottom + 12
        if preview["valid"]:
            displaced = preview["displaced"]
            if game.chest_target == "stored":
                if displaced:
                    outcome = (
                        f"A reserva atual ({displaced[0].name}) vai para o baú."
                    )
                else:
                    outcome = "A reserva está vazia. O baú ficará vazio."
            elif displaced:
                outcome = f"O item atual ({displaced[0].name}) vai para o baú."
            else:
                outcome = "O baú ficará vazio."
            color = C.COLOR_MUTED
        else:
            outcome = preview["reason"]
            color = C.COLOR_BAD

        self._text(surface, outcome, self.font_small, color,
                   panel.x + 30, outcome_y)

        # Botões.
        if game.chest_target == "stored":
            confirm_label = "Guardar na reserva"
        elif preview["displaced"]:
            confirm_label = "Trocar"
        else:
            confirm_label = "Equipar"

        self.chest_confirm_rect = pygame.Rect(
            panel.centerx - 210, panel.bottom - 58, 230, 40
        )
        self.chest_leave_rect = pygame.Rect(
            panel.centerx + 30, panel.bottom - 58, 180, 40
        )
        self._button(surface, self.chest_confirm_rect,
                     f"1  {confirm_label}",
                     self.chest_confirm_rect.collidepoint(mouse_pos),
                     enabled=preview["valid"])
        self._button(surface, self.chest_leave_rect, "2  Deixar no baú",
                     self.chest_leave_rect.collidepoint(mouse_pos))

    def _draw_death_modal(self, surface, game, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(360, 170, 560, 380)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(surface, "Você morreu", self.font_title,
                          C.COLOR_BAD, (panel.centerx, panel.y + 44))
        self._text_center(
            surface, "A dungeon reclamou mais um aventureiro.",
            self.font, C.COLOR_TEXT, (panel.centerx, panel.y + 92),
        )
        self._text_center(
            surface,
            f"Andar {game.floor_number} • Nível {game.player.level} • "
            f"Turnos {game.turn}",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 124),
        )
        self._text_center(
            surface,
            f"Pontos ganhos: +{game.last_run_points} • "
            f"Total: {game.profile.points}",
            self.font, C.COLOR_GOLD, (panel.centerx, panel.y + 164),
        )
        self._text_center(
            surface,
            "Use os pontos no menu para comprar melhorias permanentes.",
            self.font_small, C.COLOR_MUTED,
            (panel.centerx, panel.y + 194),
        )

        self.death_restart_rect = pygame.Rect(
            panel.centerx - 130, panel.bottom - 82, 260, 44
        )
        self._button(surface, self.death_restart_rect, "Voltar ao menu",
                     self.death_restart_rect.collidepoint(mouse_pos))

    # ------------------------------------------------------------------
    # Tela de combate
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Aviso do Minotauro
    # ------------------------------------------------------------------
    def draw_pursuer_warning(self, surface, game, flash=False):
        room_rect = pygame.Rect(0, 0, C.ROOM_W, C.ROOM_H)
        ticks = pygame.time.get_ticks() / 1000.0
        pulse = 0.5 + 0.5 * abs((ticks * 2.2) % 2 - 1)
        red = (130 + int(90 * pulse), 18 + int(18 * pulse),
               22 + int(22 * pulse))

        floor = game.floor
        strip = pygame.Rect(300, 16, 560, 56)
        if floor.pursuer_spawned:
            title = "MINOTAURO À SOLTA"
            hint = "Ele está caçando você pelo andar."
        else:
            remaining = max(
                0, floor.turn_limit - (game.turn - floor.turn_start)
            )
            title = f"MINOTAURO CHEGARÁ EM {remaining} TURNOS"
            hint = "Ele é praticamente imbatível no início. Prepare-se."
        pygame.draw.rect(surface, (40, 8, 12), strip, border_radius=8)
        pygame.draw.rect(surface, C.COLOR_WARNING, strip, width=2,
                         border_radius=8)
        self._text_center(
            surface, title, self.font_big,
            (255, 220, 215), (strip.centerx, strip.y + 14),
        )
        self._text_center(
            surface, hint, self.font_small, C.COLOR_WARNING,
            (strip.centerx, strip.y + 38),
        )

        if not flash:
            return

        # Flash grande no centro da visão em primeira pessoa.
        glow = pygame.Surface((room_rect.w, room_rect.h), pygame.SRCALPHA)
        glow.fill((90, 0, 0, 70))
        surface.blit(glow, (0, 0))

        panel = pygame.Rect(120, 230, 640, 210)
        pygame.draw.rect(surface, (35, 6, 10), panel, border_radius=14)
        pygame.draw.rect(surface, C.COLOR_WARNING, panel, width=4,
                         border_radius=14)
        self._text_center(
            surface, "MINOTAURO", self.font_huge, (255, 215, 205),
            (panel.centerx, panel.y + 52),
        )
        self._text_center(
            surface, "ELE SABE ONDE VOCÊ ESTÁ", self.font_title,
            C.COLOR_WARNING, (panel.centerx, panel.y + 108),
        )
        self._text_center(
            surface,
            "Ele não cansa. Sobreviva o máximo que puder.",
            self.font, (255, 235, 230), (panel.centerx, panel.y + 148),
        )

    # ------------------------------------------------------------------
    # Tela de combate
    # ------------------------------------------------------------------
    def draw_combat_scene(self, surface, game, mouse_pos):
        combat = game.combat
        if combat is None:
            return

        width, height = C.WINDOW_W, C.WINDOW_H
        pygame.draw.rect(surface, (12, 10, 15), (0, 0, width, height))
        pygame.draw.ellipse(surface, (23, 18, 24), (220, 500, 840, 190))
        pygame.draw.ellipse(surface, (18, 14, 20), (360, 550, 560, 110))

        glow = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (160, 35, 35, 24), (300, 50, 680, 430))
        surface.blit(glow, (0, 0))

        # Cabecalho.
        self._text(surface, "COMBATE", self.font_title, C.COLOR_TEXT, 24, 14)
        self._text(
            surface, f"Rodada {combat.round} • ordem por velocidade",
            self.font_small, C.COLOR_MUTED, 26, 42,
        )

        # Linha do tempo (proximos 5 turnos) e ficha do jogador.
        timeline_rect = pygame.Rect(24, 64, 360, 176)
        self._draw_timeline(surface, combat, timeline_rect)
        player_rect = pygame.Rect(24, 252, 360, 228)
        self._draw_combat_player_card(surface, combat, player_rect)

        boss = combat.has_pursuer()
        if boss:
            self._draw_combat_boss_banner(surface, combat)

        living = combat.living_monsters
        count = max(1, len(living))
        gap = 14
        area = pygame.Rect(408, 118 if boss else 74, 848, 360)
        card_w = min(300, (area.w - gap * (count - 1)) // count)
        card_h = area.h
        total_w = count * card_w + (count - 1) * gap
        start_x = area.x + max(0, (area.w - total_w) // 2)
        card_y = area.y

        self.combat_target_rects = {}
        selected = combat.selected_monster
        for index, monster in enumerate(living):
            rect = pygame.Rect(
                start_x + index * (card_w + gap), card_y, card_w, card_h
            )
            is_target = monster is selected
            fill = (34, 22, 26) if is_target else (22, 22, 30)
            border = C.COLOR_GOLD if is_target else (
                C.COLOR_BAD if monster.is_pursuer()
                else C.COLOR_PANEL_BORDER
            )
            pygame.draw.rect(surface, fill, rect, border_radius=12)
            pygame.draw.rect(surface, border, rect,
                             width=3 if is_target else 1,
                             border_radius=12)

            sprite_rect = pygame.Rect(
                rect.x + 18, rect.y + 10,
                rect.w - 36, int(card_h * 0.55),
            )
            sprites.draw_monster(
                surface, monster.sprite_kind, monster.color,
                sprite_rect,
                pygame.time.get_ticks() / 1000.0,
                selected=is_target, dead=not monster.alive,
            )

            name_color = (
                C.COLOR_BAD if monster.is_pursuer()
                else C.COLOR_TEXT
            )
            self._text_center(
                surface, monster.name, self.font_big, name_color,
                (rect.centerx, rect.y + int(card_h * 0.62)),
            )
            hp_bar = pygame.Rect(
                rect.x + 20, rect.y + int(card_h * 0.68),
                rect.w - 40, 16,
            )
            self._bar(surface, hp_bar, monster.hp, monster.max_hp,
                      C.COLOR_HP)
            self._text_center(
                surface, f"{monster.hp}/{monster.max_hp}",
                self.font_tiny, C.COLOR_TEXT, hp_bar.center,
            )
            self._text_center(
                surface,
                f"ATQ {monster.attack:.0f} • DEF {monster.defense:.0f} "
                f"• VEL {monster.speed:.1f}",
                self.font_tiny, C.COLOR_MUTED,
                (rect.centerx, rect.y + int(card_h * 0.75)),
            )
            status = monster.statuses.summary()
            if monster.defending:
                status = (status + "  " if status else "") + "DEFENDENDO"
            if status:
                self._text_center(
                    surface, status, self.font_tiny, C.COLOR_GOLD,
                    (rect.centerx, rect.y + int(card_h * 0.81)),
                )
            if is_target:
                self._text_right(
                    surface, "ALVO", self.font_tiny, C.COLOR_GOLD,
                    rect.right - 12, rect.y + 8,
                )
            self.combat_target_rects[monster] = rect

        self._draw_combat_log(surface, combat)
        self._draw_combat_actions(surface, game, mouse_pos)
        if game.combat_menu == "items":
            self._draw_combat_items(surface, game, mouse_pos)

    def _draw_timeline(self, surface, combat, rect):
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, rect,
                         border_radius=10)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, rect,
                         width=1, border_radius=10)
        self._text(surface, "PRÓXIMOS 5 TURNOS", self.font_tiny,
                   C.COLOR_MUTED, rect.x + 10, rect.y + 7)

        preview = combat.preview_turns(5)
        y = rect.y + 28
        for index, turn in enumerate(preview):
            if index == 0:
                fill = (44, 58, 78)
                border = C.COLOR_TIMELINE_PLAYER \
                    if turn.side == "player" else C.COLOR_TIMELINE_ENEMY
            else:
                fill = (26, 29, 40)
                border = C.COLOR_PANEL_BORDER
            row = pygame.Rect(rect.x + 10, y, rect.w - 20, 22)
            pygame.draw.rect(surface, fill, row, border_radius=5)
            pygame.draw.rect(surface, border, row, width=1,
                             border_radius=5)
            if turn.side == "player":
                label = f"{index + 1}. {turn.label}"
                color = C.COLOR_TIMELINE_PLAYER
            else:
                label = f"{index + 1}. {turn.label}"
                is_boss = getattr(turn.ref, "is_pursuer", lambda: False)()
                color = C.COLOR_TIMELINE_BOSS if is_boss \
                    else C.COLOR_TIMELINE_ENEMY
            self._text(surface, label, self.font_small, color,
                       row.x + 8, row.y + 3)
            y += 24

    def _draw_combat_player_card(self, surface, combat, rect):
        """Ficha do jogador: vida, XP, atributos e efeitos ativos."""
        player = combat.player
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, rect,
                         border_radius=10)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, rect,
                         width=1, border_radius=10)

        self._text(surface, "VOCÊ", self.font_big, C.COLOR_TEXT,
                   rect.x + 12, rect.y + 8)
        self._text_right(
            surface, f"Nível {player.level}", self.font_tiny,
            C.COLOR_LEVEL, rect.right - 12, rect.y + 12,
        )

        hp_bar = pygame.Rect(rect.x + 12, rect.y + 34, rect.w - 24, 18)
        self._bar(surface, hp_bar, player.hp, player.max_hp, C.COLOR_HP)
        self._text_right(
            surface, f"{player.hp}/{player.max_hp}", self.font_tiny,
            C.COLOR_TEXT, hp_bar.right, hp_bar.y - 1,
        )

        xp_bar = pygame.Rect(rect.x + 12, rect.y + 66, rect.w - 24, 6)
        self._bar(surface, xp_bar, player.xp, max(1, player.xp_next),
                  C.COLOR_XP)
        self._text_right(
            surface, f"XP {player.xp}/{player.xp_next}", self.font_tiny,
            C.COLOR_XP, rect.right - 12, rect.y + 52,
        )

        stats = (
            ("ATQ", combat.effective_attack, C.COLOR_ATTACK),
            ("DEF", combat.effective_defense, C.COLOR_DEFENSE),
            ("VEL", f"{combat.effective_vel:.1f}", C.COLOR_VEL),
        )
        box_w = (rect.w - 32) // 3
        for index, (label, value, color) in enumerate(stats):
            box = pygame.Rect(
                rect.x + 12 + index * (box_w + 4), rect.y + 76,
                box_w, 42,
            )
            pygame.draw.rect(surface, C.COLOR_SLOT, box, border_radius=6)
            pygame.draw.rect(surface, C.COLOR_SLOT_BORDER, box, width=1,
                             border_radius=6)
            self._text_center(
                surface, label, self.font_tiny, C.COLOR_MUTED,
                (box.centerx, box.y + 11),
            )
            self._text_center(
                surface, str(value), self.font_big, color,
                (box.centerx, box.y + 29),
            )

        status = combat.player_statuses.summary()
        if player.speed_boost_turns > 0:
            boost = f"VEL x2 por {player.speed_boost_turns}t"
            status = (status + "  " if status else "") + boost
        if combat.defending:
            status = (status + "  " if status else "") + "DEFENDENDO"
        if status:
            self._text(
                surface, status, self.font_small, C.COLOR_GOLD,
                rect.x + 12, rect.y + 128,
            )

        if combat.player_turn_ready:
            self._text(
                surface, "SUA VEZ — escolha uma ação", self.font_small,
                C.COLOR_TIMELINE_PLAYER, rect.x + 12, rect.bottom - 26,
            )
        elif combat.player_statuses.active():
            self._text(
                surface, "Efeitos ativos neste combate", self.font_tiny,
                C.COLOR_MUTED, rect.x + 12, rect.bottom - 24,
            )

    def _draw_combat_boss_banner(self, surface, combat):
        rect = pygame.Rect(408, 70, 848, 40)
        ticks = pygame.time.get_ticks() / 1000.0
        pulse = 0.5 + 0.5 * abs((ticks * 2) % 2 - 1)
        color = (
            120 + int(90 * pulse),
            20 + int(20 * pulse),
            25 + int(25 * pulse),
        )
        pygame.draw.rect(surface, color, rect, border_radius=6)
        pygame.draw.rect(surface, C.COLOR_WARNING, rect, width=2,
                         border_radius=6)
        self._text_center(
            surface,
            "O MINOTAURO ESTÁ AQUI",
            self.font_big, (255, 225, 220), rect.center,
        )

    def _draw_combat_log(self, surface, combat):
        log_rect = pygame.Rect(24, 496, 610, 200)
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, log_rect,
                         border_radius=10)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, log_rect,
                         width=1, border_radius=10)
        self._text(surface, "LOG DE COMBATE", self.font_tiny,
                   C.COLOR_MUTED, log_rect.x + 10, log_rect.y + 7)

        lines = []
        for text in combat.log:
            for wrapped in self._wrap(text, self.font_small,
                                      log_rect.w - 24):
                lines.append(wrapped)
        max_lines = (log_rect.h - 26) // 14
        lines = lines[-max_lines:]

        y = log_rect.y + 24
        for text in lines:
            color = C.COLOR_TEXT
            if "Você ataca" in text or "derrotado" in text \
                    or "vida" in text or "Nível" in text \
                    or "bem-sucedida" in text or "bloqueia" in text:
                color = C.COLOR_GOOD
            elif "ataca" in text or "caiu" in text or "falhou" in text \
                    or "fortalece" in text or "cai" in text:
                color = C.COLOR_BAD
            self._text(surface, text, self.font_small, color,
                       log_rect.x + 10, y)
            y += 14

    def _draw_combat_actions(self, surface, game, mouse_pos):
        combat = game.combat
        self.combat_action_rects = {}

        panel = pygame.Rect(650, 496, 606, 200)
        pygame.draw.rect(surface, C.COLOR_PANEL_DARK, panel,
                         border_radius=10)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, panel,
                         width=1, border_radius=10)
        self._text(surface, "AÇÕES", self.font_tiny, C.COLOR_MUTED,
                   panel.x + 12, panel.y + 8)

        buttons = (
            ("attack", "1  Atacar", True),
            ("defend", "2  Defender", True),
            ("items", "3  Itens", True),
            ("flee", "4  Fugir", combat.can_flee_now),
        )
        positions = (
            pygame.Rect(panel.x + 10, panel.y + 28, 288, 48),
            pygame.Rect(panel.x + 308, panel.y + 28, 288, 48),
            pygame.Rect(panel.x + 10, panel.y + 82, 288, 48),
            pygame.Rect(panel.x + 308, panel.y + 82, 288, 48),
        )
        for (key, label, enabled), rect in zip(buttons, positions):
            self._button(surface, rect, label,
                         rect.collidepoint(mouse_pos), enabled=enabled)
            self.combat_action_rects[key] = rect

        self._text(
            surface, "Clique no inimigo para mirar • 1-4 para agir",
            self.font_tiny, C.COLOR_MUTED,
            panel.x + 12, panel.y + 152,
        )

    def _draw_combat_items(self, surface, game, mouse_pos):
        combat = game.combat
        shade = pygame.Surface((C.WINDOW_W, C.WINDOW_H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))

        panel = pygame.Rect(210, 60, 860, 600)
        self._modal_panel(surface, panel)
        self._text_center(surface, "Itens de combate", self.font_title,
                          C.COLOR_TEXT, (panel.centerx, panel.y + 26))
        self._text_center(
            surface,
            "Usar um item gasta o seu turno. Itens de exploração não "
            "funcionam aqui.",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 50),
        )

        self.combat_item_rects = {}
        self.combat_item_rows = []
        inventory = game.player.inventory
        units = inventory.unit_list()
        list_y = panel.y + 78
        row_h = 50

        if not units:
            self._text_center(
                surface, "A mochila está vazia.", self.font,
                C.COLOR_MUTED, (panel.centerx, list_y + 40),
            )
        elif len(units) <= 9:
            # Poucos itens: lista detalhada com atalhos 1-9.
            for index, item_id in enumerate(units):
                info = consumables.CONSUMABLES[item_id]
                rect = pygame.Rect(
                    panel.x + 24, list_y + index * row_h,
                    panel.w - 48, row_h - 6,
                )
                self._slot(surface, rect, rect.collidepoint(mouse_pos))

                icon_rect = pygame.Rect(rect.x + 8, rect.y + 7, 28, 28)
                self._draw_consumable_icon(surface, icon_rect, item_id)

                self._text(
                    surface,
                    f"{index + 1}  {info['name']}",
                    self.font, C.COLOR_TEXT, rect.x + 46, rect.y + 4,
                )
                self._text(
                    surface,
                    f"{consumables.scope_label(item_id)} — "
                    f"{info.get('description', '')}",
                    self.font_tiny, C.COLOR_MUTED, rect.x + 46, rect.y + 24,
                )

                usable, _reason = combat.can_use_item(item_id)
                use_rect = pygame.Rect(
                    rect.right - 116, rect.y + 8, 104, 28
                )
                self._small_button(
                    surface, use_rect, "Usar",
                    use_rect.collidepoint(mouse_pos), enabled=usable,
                )
                self.combat_item_rows.append((item_id, use_rect))
                self.combat_item_rects.setdefault(item_id, use_rect)
        else:
            # Mochila cheia: grade com todos os itens, sem cortar em 9.
            columns = 3
            gap_x = 10
            gap_y = 6
            cell_w = (
                panel.w - 48 - gap_x * (columns - 1)
            ) // columns
            cell_h = 50
            for index, item_id in enumerate(units):
                info = consumables.CONSUMABLES[item_id]
                column = index % columns
                row = index // columns
                rect = pygame.Rect(
                    panel.x + 24 + column * (cell_w + gap_x),
                    list_y + row * (cell_h + gap_y),
                    cell_w, cell_h,
                )
                self._slot(surface, rect, rect.collidepoint(mouse_pos))

                icon_rect = pygame.Rect(rect.x + 7, rect.y + 12, 26, 26)
                self._draw_consumable_icon(surface, icon_rect, item_id)

                self._text(
                    surface, info["name"], self.font_small,
                    C.COLOR_TEXT, rect.x + 38, rect.y + 5,
                )
                self._text(
                    surface, consumables.scope_label(item_id),
                    self.font_tiny, C.COLOR_MUTED,
                    rect.x + 38, rect.y + 22,
                )

                usable, _reason = combat.can_use_item(item_id)
                use_rect = pygame.Rect(
                    rect.right - 74, rect.y + 13, 64, 24
                )
                self._small_button(
                    surface, use_rect, "Usar",
                    use_rect.collidepoint(mouse_pos), enabled=usable,
                )
                self.combat_item_rows.append((item_id, use_rect))
                self.combat_item_rects.setdefault(item_id, use_rect)

        self.combat_back_rect = pygame.Rect(
            panel.centerx - 100, panel.bottom - 54, 200, 38
        )
        self._button(surface, self.combat_back_rect, "Voltar (ESC/TAB)",
                     self.combat_back_rect.collidepoint(mouse_pos))

    def _draw_victory_modal(self, surface, game, mouse_pos):
        self._overlay(surface)
        panel = pygame.Rect(360, 190, 560, 340)
        self.modal_panel_rect = panel
        self._modal_panel(surface, panel)

        self._text_center(surface, "Você venceu!", self.font_title,
                          C.COLOR_GOLD, (panel.centerx, panel.y + 42))
        self._text_center(
            surface, "Você chegou ao fim da caverna.",
            self.font, C.COLOR_TEXT, (panel.centerx, panel.y + 92),
        )
        self._text_center(
            surface,
            f"Pontos ganhos: +{game.last_run_points} • "
            f"Total: {game.profile.points}",
            self.font, C.COLOR_GOLD, (panel.centerx, panel.y + 132),
        )
        self._text_center(
            surface,
            "Volte ao menu para investir seus pontos.",
            self.font_small, C.COLOR_MUTED, (panel.centerx, panel.y + 162),
        )
        if game.profile.infinite_unlocked:
            self._text_center(
                surface,
                "A Dungeon Infinita foi desbloqueada no menu!",
                self.font_small, C.COLOR_GOLD, (panel.centerx, panel.y + 192),
            )

        self.victory_restart_rect = pygame.Rect(
            panel.centerx - 130, panel.bottom - 76, 260, 40
        )
        self._button(surface, self.victory_restart_rect, "Voltar ao menu",
                     self.victory_restart_rect.collidepoint(mouse_pos))

    # ------------------------------------------------------------------
    # Itens / ícones
    # ------------------------------------------------------------------
    def _item_name_color(self, item):
        if item.is_armor:
            return item.material_color
        return item.quality_color

    def _item_stat_text(self, item):
        parts = []
        if item.attack:
            parts.append(f"ATQ {item.attack:+d}")
        if item.defense:
            parts.append(f"DEF {item.defense:+d}")
        if item.vel:
            parts.append(f"VEL {item.vel:+d}")
        if item.hp:
            parts.append(f"HP {item.hp:+d}")
        return "   ".join(parts) if parts else "sem bônus"

    def _draw_item_icon(self, surface, rect, item):
        pygame.draw.rect(surface, (26, 29, 39), rect, border_radius=6)
        pygame.draw.rect(surface, (56, 61, 78), rect, width=1,
                         border_radius=6)

        if item is None:
            self._text_center(surface, "—", self.font_small,
                              (80, 84, 100), rect.center)
            return

        color = item.material_color if item.is_armor else item.quality_color
        self._draw_equipment_shape(surface, rect, item.icon, color)

    def _draw_equipment_shape(self, surface, rect, icon, color):
        w, h = rect.w, rect.h
        cx, cy = rect.center
        unit = max(1, int(min(w, h) * 0.08))

        if icon == "shield":
            points = [
                (cx, rect.y + int(h * 0.14)),
                (rect.right - int(w * 0.18), rect.y + int(h * 0.28)),
                (rect.right - int(w * 0.25), rect.bottom - int(h * 0.24)),
                (cx, rect.bottom - int(h * 0.10)),
                (rect.x + int(w * 0.25), rect.bottom - int(h * 0.24)),
                (rect.x + int(w * 0.18), rect.y + int(h * 0.28)),
            ]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, (35, 40, 52), points, width=unit)
            pygame.draw.line(
                surface, (35, 40, 52),
                (cx, rect.y + int(h * 0.20)),
                (cx, rect.bottom - int(h * 0.18)),
                max(1, unit // 2),
            )
            return

        if icon in ("sword", "sword2", "dagger"):
            # Lâminas retas, sempre no eixo vertical do ícone.
            if icon == "dagger":
                top_y = rect.y + int(h * 0.30)
                guard_y = rect.y + int(h * 0.63)
                grip_bottom = rect.y + int(h * 0.86)
                guard_half = int(w * 0.18)
            elif icon == "sword2":
                top_y = rect.y + int(h * 0.07)
                guard_y = rect.y + int(h * 0.60)
                grip_bottom = rect.y + int(h * 0.92)
                guard_half = int(w * 0.30)
            else:
                top_y = rect.y + int(h * 0.12)
                guard_y = rect.y + int(h * 0.66)
                grip_bottom = rect.y + int(h * 0.90)
                guard_half = int(w * 0.22)

            if icon == "sword2":
                half = max(3, int(w * 0.08))
            else:
                half = max(2, int(w * 0.06))
            blade = [
                (cx, top_y),
                (cx + half, top_y + max(2, int(h * 0.05))),
                (cx + half, guard_y),
                (cx - half, guard_y),
                (cx - half, top_y + max(2, int(h * 0.05))),
            ]
            pygame.draw.polygon(surface, color, blade)
            pygame.draw.polygon(surface, (35, 40, 52), blade, width=1)
            # Friso central da lâmina.
            pygame.draw.line(
                surface, (35, 40, 52),
                (cx, top_y + max(3, int(h * 0.08))),
                (cx, guard_y - 2),
                1,
            )

            gold = (190, 160, 95)
            if icon == "sword2":
                # Guarda larga com argolas laterais (zweihänder).
                ring_r = max(2, unit)
                for side in (-1, 1):
                    ring_x = cx + side * guard_half
                    pygame.draw.circle(surface, gold, (ring_x, guard_y),
                                       ring_r)
                    pygame.draw.circle(surface, (35, 40, 52),
                                       (ring_x, guard_y),
                                       max(1, ring_r - 1), width=1)
                hook_y = guard_y - max(3, int(h * 0.08))
                pygame.draw.line(
                    surface, gold,
                    (cx - half, hook_y), (cx - half - max(2, unit),
                                          guard_y - 1),
                    max(1, unit // 2),
                )
                pygame.draw.line(
                    surface, gold,
                    (cx + half, hook_y), (cx + half + max(2, unit),
                                          guard_y - 1),
                    max(1, unit // 2),
                )

            pygame.draw.line(
                surface, gold,
                (cx - guard_half, guard_y),
                (cx + guard_half, guard_y),
                max(2, unit),
            )
            pygame.draw.line(
                surface, (115, 80, 50),
                (cx, guard_y + 1),
                (cx, grip_bottom),
                max(2, unit),
            )
            if icon == "sword2":
                # Enrolamento do cabo comprido.
                wrap_step = max(2, (grip_bottom - guard_y) // 4)
                for offset in range(wrap_step, grip_bottom - guard_y,
                                    wrap_step):
                    wrap_y = guard_y + offset
                    pygame.draw.line(
                        surface, (70, 48, 32),
                        (cx - max(1, unit // 2), wrap_y),
                        (cx + max(1, unit // 2), wrap_y - 1),
                        1,
                    )
            pygame.draw.circle(
                surface, gold, (cx, grip_bottom + 1),
                max(1, unit - 1),
            )
            return

        if icon in ("hammer",):
            handle_x = cx - int(w * 0.04)
            pygame.draw.line(
                surface, (135, 95, 60),
                (handle_x, rect.y + int(h * 0.30)),
                (handle_x, rect.bottom - int(h * 0.12)),
                max(2, unit),
            )
            head = pygame.Rect(
                cx - int(w * 0.28), rect.y + int(h * 0.16),
                int(w * 0.56), int(h * 0.24),
            )
            pygame.draw.rect(surface, color, head, border_radius=3)
            pygame.draw.rect(surface, (35, 40, 52), head, width=1,
                             border_radius=3)
            return

        if icon == "axe2":
            # Machado de batalha de lâmina dupla (labrys).
            top = rect.y + int(h * 0.18)
            bottom = rect.y + int(h * 0.62)
            mid = (top + bottom) // 2
            inner = max(3, int(w * 0.10))
            outer = int(w * 0.46)

            for side in (-1, 1):
                points = [
                    (cx, mid - int(h * 0.05)),
                    (cx + side * inner, top),
                    (cx + side * outer, top + 2),
                    (cx + side * int(outer * 0.74), mid),
                    (cx + side * outer, bottom - 2),
                    (cx + side * inner, bottom),
                    (cx, mid + int(h * 0.05)),
                ]
                pygame.draw.polygon(surface, color, points)
                pygame.draw.polygon(surface, (35, 40, 52), points, width=1)

            pygame.draw.line(
                surface, (135, 95, 60),
                (cx, rect.y + int(h * 0.08)),
                (cx, rect.bottom - int(h * 0.10)),
                max(2, unit),
            )
            socket = pygame.Rect(
                cx - max(2, unit), mid - max(2, unit),
                max(4, unit * 2), max(4, unit * 2),
            )
            pygame.draw.rect(surface, (35, 40, 52), socket, border_radius=2)
            return

        if icon == "axe":
            handle_x = cx - int(w * 0.02)
            pygame.draw.line(
                surface, (135, 95, 60),
                (handle_x, rect.y + int(h * 0.18)),
                (handle_x, rect.bottom - int(h * 0.12)),
                max(2, unit),
            )
            blade_w = int(w * 0.40)
            blade_h = int(h * 0.34)
            points = [
                (handle_x, rect.y + int(h * 0.24)),
                (handle_x + blade_w, rect.y + int(h * 0.14)),
                (handle_x + blade_w, rect.y + int(h * 0.14) + blade_h),
                (handle_x, rect.y + int(h * 0.24) + blade_h),
            ]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, (35, 40, 52), points, width=unit)
            return

        if icon == "spear":
            pygame.draw.line(
                surface, (135, 95, 60),
                (cx, rect.y + int(h * 0.30)),
                (cx, rect.bottom - int(h * 0.10)),
                max(2, unit),
            )
            tip = [
                (cx, rect.y + int(h * 0.08)),
                (cx - int(w * 0.14), rect.y + int(h * 0.34)),
                (cx + int(w * 0.14), rect.y + int(h * 0.34)),
            ]
            pygame.draw.polygon(surface, color, tip)
            return

        if icon == "head":
            head = pygame.Rect(
                cx - int(w * 0.28), rect.y + int(h * 0.20),
                int(w * 0.56), int(h * 0.52),
            )
            pygame.draw.ellipse(surface, color, head)
            pygame.draw.ellipse(surface, (35, 40, 52), head, width=1)
            pygame.draw.rect(
                surface, (26, 29, 39),
                (head.x + int(head.w * 0.16), head.y + int(head.h * 0.42),
                 int(head.w * 0.68), int(head.h * 0.22)),
            )
            return

        if icon == "body":
            points = [
                (cx - int(w * 0.30), rect.y + int(h * 0.18)),
                (cx - int(w * 0.14), rect.y + int(h * 0.12)),
                (cx + int(w * 0.14), rect.y + int(h * 0.12)),
                (cx + int(w * 0.30), rect.y + int(h * 0.18)),
                (cx + int(w * 0.22), rect.bottom - int(h * 0.14)),
                (cx - int(w * 0.22), rect.bottom - int(h * 0.14)),
            ]
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, (35, 40, 52), points, width=unit)
            return

        if icon == "legs":
            left = pygame.Rect(
                cx - int(w * 0.25), rect.y + int(h * 0.14),
                int(w * 0.20), int(h * 0.66),
            )
            right = pygame.Rect(
                cx + int(w * 0.05), rect.y + int(h * 0.14),
                int(w * 0.20), int(h * 0.66),
            )
            pygame.draw.rect(surface, color, left, border_radius=3)
            pygame.draw.rect(surface, color, right, border_radius=3)
            pygame.draw.rect(surface, (35, 40, 52), left, width=1,
                             border_radius=3)
            pygame.draw.rect(surface, (35, 40, 52), right, width=1,
                             border_radius=3)
            return

        # Fallback.
        pygame.draw.circle(surface, color, (cx, cy), max(3, min(w, h) // 4))

    def _draw_consumable_icon(self, surface, rect, item_id):
        info = consumables.CONSUMABLES[item_id]
        color = info["color"]
        icon = info["icon"]

        pygame.draw.rect(surface, (26, 29, 39), rect, border_radius=4)
        pygame.draw.rect(surface, (56, 61, 78), rect, width=1,
                         border_radius=4)

        w, h = rect.w, rect.h
        cx, cy = rect.center

        if icon in ("potion", "elixir", "speed"):
            body = pygame.Rect(
                cx - int(w * 0.20), cy - int(h * 0.10),
                int(w * 0.40), int(h * 0.50),
            )
            pygame.draw.rect(surface, color, body, border_radius=3)
            pygame.draw.rect(surface, (230, 235, 245),
                             (cx - int(w * 0.07), cy - int(h * 0.34),
                              int(w * 0.14), int(h * 0.20)),
                             border_radius=2)
            pygame.draw.rect(surface, (50, 45, 60),
                             (cx - int(w * 0.10), cy - int(h * 0.40),
                              int(w * 0.20), int(h * 0.07)))
            return

        if icon == "bomb":
            pygame.draw.circle(surface, color, (cx, cy + 2),
                               max(3, min(w, h) // 3))
            pygame.draw.line(
                surface, (160, 130, 80),
                (cx + int(w * 0.16), cy - int(h * 0.18)),
                (cx + int(w * 0.30), cy - int(h * 0.38)),
                max(1, w // 12),
            )
            pygame.draw.circle(
                surface, C.COLOR_GOLD,
                (cx + int(w * 0.32), cy - int(h * 0.40)),
                max(1, w // 10),
            )
            return

        if icon == "sonar":
            for radius in (int(w * 0.32), int(w * 0.22), int(w * 0.12)):
                pygame.draw.circle(surface, color, (cx, cy), max(1, radius),
                                   width=max(1, w // 14))
            return

        if icon == "knife":
            pygame.draw.line(
                surface, color,
                (cx - int(w * 0.24), cy + int(h * 0.24)),
                (cx + int(w * 0.24), cy - int(h * 0.24)),
                max(2, w // 7),
            )
            pygame.draw.line(
                surface, (135, 95, 60),
                (cx - int(w * 0.30), cy + int(h * 0.30)),
                (cx - int(w * 0.12), cy + int(h * 0.12)),
                max(2, w // 8),
            )
            return

        pygame.draw.circle(surface, color, (cx, cy), max(2, w // 4))

    # ------------------------------------------------------------------
    # Widgets
    # ------------------------------------------------------------------
    def _bar(self, surface, rect, value, max_value, color):
        pygame.draw.rect(surface, (28, 30, 40), rect, border_radius=6)
        ratio = 0.0
        if max_value:
            ratio = max(0.0, min(1.0, value / max_value))
        if ratio > 0:
            fill = rect.copy()
            fill.w = max(2, int(rect.w * ratio))
            pygame.draw.rect(surface, color, fill, border_radius=6)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, rect, width=1,
                         border_radius=6)

    def _stat_box(self, surface, rect, label, value, color):
        pygame.draw.rect(surface, C.COLOR_SLOT, rect, border_radius=8)
        pygame.draw.rect(surface, C.COLOR_SLOT_BORDER, rect, width=1,
                         border_radius=8)
        self._text(surface, label, self.font_tiny, C.COLOR_MUTED,
                   rect.x + 8, rect.y + 5)
        self._text_right(surface, str(value), self.font_big, color,
                         rect.right - 10, rect.y + 6)

    def _button(self, surface, rect, text, hover, enabled=True):
        if enabled:
            fill = C.COLOR_BUTTON_HOVER if hover else C.COLOR_BUTTON
            border = C.COLOR_BUTTON_BORDER
            color = C.COLOR_BUTTON_TEXT
        else:
            fill = (28, 30, 38)
            border = (48, 52, 64)
            color = C.COLOR_MUTED

        pygame.draw.rect(surface, fill, rect, border_radius=8)
        pygame.draw.rect(surface, border, rect, width=1, border_radius=8)
        self._text_center(surface, text, self.font, color, rect.center)

    def _small_button(self, surface, rect, text, hover, enabled=True):
        if enabled:
            fill = C.COLOR_BUTTON_HOVER if hover else C.COLOR_BUTTON
            border = C.COLOR_BUTTON_BORDER
            color = C.COLOR_BUTTON_TEXT
        else:
            fill = (28, 30, 38)
            border = (48, 52, 64)
            color = C.COLOR_MUTED

        pygame.draw.rect(surface, fill, rect, border_radius=5)
        pygame.draw.rect(surface, border, rect, width=1, border_radius=5)
        self._text_center(surface, text, self.font_small, color, rect.center)

    def _target_button(self, surface, rect, text, selected, hover):
        if selected:
            fill = (66, 58, 38)
            border = C.COLOR_GOLD
            width = 2
        else:
            fill = C.COLOR_BUTTON_HOVER if hover else C.COLOR_BUTTON
            border = C.COLOR_BUTTON_BORDER
            width = 1

        pygame.draw.rect(surface, fill, rect, border_radius=8)
        pygame.draw.rect(surface, border, rect, width=width, border_radius=8)
        self._text_center(surface, text, self.font, C.COLOR_BUTTON_TEXT,
                          rect.center)

    def _slot(self, surface, rect, hover):
        fill = (38, 42, 56) if hover else C.COLOR_SLOT
        pygame.draw.rect(surface, fill, rect, border_radius=6)
        pygame.draw.rect(surface, C.COLOR_SLOT_BORDER, rect, width=1,
                         border_radius=6)

    def _overlay(self, surface):
        overlay = pygame.Surface((C.WINDOW_W, C.WINDOW_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        surface.blit(overlay, (0, 0))

    def _modal_panel(self, surface, panel):
        pygame.draw.rect(surface, C.COLOR_PANEL, panel, border_radius=14)
        pygame.draw.rect(surface, C.COLOR_PANEL_BORDER, panel, width=2,
                         border_radius=14)

    # ------------------------------------------------------------------
    # Texto
    # ------------------------------------------------------------------
    def _text(self, surface, text, font, color, x, y):
        surface.blit(font.render(text, True, color), (x, y))

    def _text_right(self, surface, text, font, color, right, y):
        rendered = font.render(text, True, color)
        surface.blit(rendered, (right - rendered.get_width(), y))

    def _text_center(self, surface, text, font, color, center):
        rendered = font.render(text, True, color)
        rect = rendered.get_rect(center=center)
        surface.blit(rendered, rect)

    def _wrap(self, text, font, max_width):
        words = text.split(" ")
        lines = []
        current = ""

        for word in words:
            test = word if not current else current + " " + word
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word

        if current:
            lines.append(current)

        return lines or [""]
