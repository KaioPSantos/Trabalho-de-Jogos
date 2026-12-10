"""Desenho da sala em primeira pessoa com tiles e sprites."""

from __future__ import annotations

import math
import os
import random

import pygame

import config as C
import sprites


# ---------------------------------------------------------------------------
# Geometria da sala
# ---------------------------------------------------------------------------
BACK = pygame.Rect(240, 170, 400, 360)
FLOOR_POINTS = [(0, C.ROOM_H), (C.ROOM_W, C.ROOM_H),
                (BACK.right, BACK.bottom), (BACK.left, BACK.bottom)]
CEILING_POINTS = [(0, 0), (C.ROOM_W, 0),
                  (BACK.right, BACK.top), (BACK.left, BACK.top)]
LEFT_WALL_POINTS = [(0, 0), (BACK.left, BACK.top),
                    (BACK.left, BACK.bottom), (0, C.ROOM_H)]
RIGHT_WALL_POINTS = [(C.ROOM_W, 0), (BACK.right, BACK.top),
                     (BACK.right, BACK.bottom), (C.ROOM_W, C.ROOM_H)]

FRONT_DOOR_RECT = pygame.Rect(C.ROOM_W // 2 - 85, 295, 170, 245)
LEFT_DOOR_RECT = pygame.Rect(45, 260, 130, 420)
RIGHT_DOOR_RECT = pygame.Rect(C.ROOM_W - 175, 260, 130, 420)


class RoomRenderer:
    def __init__(self):
        self.wall_tiles = [
            self._sharpen_tile(self._load_tile(name, (64, 64)))
            for name in C.WALL_TILES
        ]
        self.floor_tiles = [
            self._sharpen_tile(self._load_tile(name, (64, 64)))
            for name in C.FLOOR_TILES
        ]
        self.trapdoor_tile = self._load_tile(C.TRAPDOOR_TILE)
        self.button_tile = self._load_tile(C.BUTTON_TILE)

        self.font_prompt = pygame.font.SysFont("segoeui", 20, bold=True)
        self.font_small = pygame.font.SysFont("segoeui", 15)

        self.room_key = None
        self.room_cache = {}
        self.door_rects = {}
        # Áreas clicáveis dos objetos desenhados (baú, botão, alçapão).
        self.object_rects = {}
        self.trapdoor_cache = {}
        self.vignette = self._build_vignette()

    # ------------------------------------------------------------------
    # Carregamento
    # ------------------------------------------------------------------
    @staticmethod
    def _load_tile(name, size=None):
        path = os.path.join(C.TILE_DIR, name)
        image = pygame.image.load(path).convert_alpha()
        if size is not None:
            image = pygame.transform.smoothscale(image, size)
        return image

    @staticmethod
    def _sharpen_tile(texture, size=512, amount=2):
        """Amplia o tile e realça as bordas para disfarçar a baixa resolução.

        O asset original tem 64x64. Ampliar direto para a parede deixa tudo
        borrado; aqui ele é ampliado para 512x512 e recebe uma máscara de
        nitidez (unsharp mask) feita só com blends do pygame.
        """
        big = pygame.transform.smoothscale(texture, (size, size))
        small = pygame.transform.smoothscale(
            big, (max(1, size // 4), max(1, size // 4))
        )
        blur = pygame.transform.smoothscale(small, (size, size))
        detail = big.copy()
        detail.blit(blur, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        for _ in range(amount):
            big.blit(detail, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return big

    @staticmethod
    def _build_vignette():
        vignette = pygame.Surface((C.ROOM_W, C.ROOM_H), pygame.SRCALPHA)
        for i in range(14):
            alpha = 8 + i * 4
            pygame.draw.rect(
                vignette,
                (0, 0, 0, alpha),
                (i * 10, i * 10, C.ROOM_W - i * 20, C.ROOM_H - i * 20),
                width=10,
            )
        return vignette

    # ------------------------------------------------------------------
    # Cache por sala
    # ------------------------------------------------------------------
    def enter_room(self, room):
        key = (
            room.x,
            room.y,
            room.doors,
            room.wall_variant,
            room.floor_variant,
            room.decor_seed,
        )
        if key != self.room_key:
            self.room_key = key
            self.room_cache.clear()
            self.door_rects.clear()
            self.object_rects = {}

    def background(self, room, facing):
        if facing not in self.room_cache:
            self.room_cache[facing] = self._build_background(room, facing)
        return self.room_cache[facing]

    def get_door_rects(self, facing):
        return self.door_rects.get(facing, {})

    # ------------------------------------------------------------------
    # Texturas
    # ------------------------------------------------------------------
    @staticmethod
    def _scaled_texture(width, height, texture):
        """Uma única imagem esticada para cobrir toda a superfície."""
        return pygame.transform.smoothscale(
            texture, (max(1, int(width)), max(1, int(height)))
        )

    @classmethod
    def _textured_rect(cls, target, texture, rect, shade=1.0):
        if rect.w <= 0 or rect.h <= 0:
            return
        surface = cls._scaled_texture(rect.w, rect.h, texture)
        if shade != 1.0:
            dark = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            dark.fill((0, 0, 0, int(255 * (1.0 - shade))))
            surface.blit(dark, (0, 0))
        target.blit(surface, rect.topleft)

    @classmethod
    def _textured_polygon(cls, target, texture, points, shade=1.0):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        min_x, max_x = int(min(xs)), int(max(xs))
        min_y, max_y = int(min(ys)), int(max(ys))
        width = max(1, max_x - min_x)
        height = max(1, max_y - min_y)

        mask = pygame.Surface((width, height), pygame.SRCALPHA)
        shifted = [(x - min_x, y - min_y) for x, y in points]
        pygame.draw.polygon(mask, (255, 255, 255, 255), shifted)

        surface = cls._scaled_texture(width, height, texture)
        if shade != 1.0:
            dark = pygame.Surface((width, height), pygame.SRCALPHA)
            dark.fill((0, 0, 0, int(255 * (1.0 - shade))))
            surface.blit(dark, (0, 0))

        surface.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        target.blit(surface, (min_x, min_y))

    @staticmethod
    def _perspective_surface(texture, top_w, bottom_w, height):
        """Achata a textura num trapezio, como se estivesse no chao."""
        top_w = max(1, int(top_w))
        bottom_w = max(1, int(bottom_w))
        height = max(1, int(height))
        width = max(top_w, bottom_w)

        source = pygame.transform.smoothscale(texture, (width, height))
        surface = pygame.Surface((width, height), pygame.SRCALPHA)

        for y in range(height):
            t = y / max(1, height - 1)
            row_w = max(1, int(top_w + (bottom_w - top_w) * t))
            row = source.subsurface((0, y, width, 1))
            scaled = pygame.transform.smoothscale(row, (row_w, 1))
            surface.blit(scaled, ((width - row_w) // 2, y))

        return surface

    # ------------------------------------------------------------------
    # Fundo
    # ------------------------------------------------------------------
    def _build_background(self, room, facing):
        wall = self.wall_tiles[room.wall_variant % len(self.wall_tiles)]
        floor = self.floor_tiles[room.floor_variant % len(self.floor_tiles)]

        background = pygame.Surface((C.ROOM_W, C.ROOM_H)).convert()
        background.fill(C.COLOR_ROOM_BG)

        self._textured_polygon(background, wall, CEILING_POINTS, shade=0.32)
        self._textured_polygon(background, floor, FLOOR_POINTS, shade=0.92)
        self._textured_polygon(background, wall, LEFT_WALL_POINTS, shade=0.58)
        self._textured_polygon(background, wall, RIGHT_WALL_POINTS, shade=0.68)
        self._textured_rect(background, wall, BACK, shade=0.82)

        # Linhas de contorno para dar profundidade.
        pygame.draw.line(background, (18, 19, 24),
                         (BACK.left, BACK.top), (BACK.right, BACK.top), 3)
        pygame.draw.line(background, (18, 19, 24),
                         (BACK.left, BACK.bottom), (BACK.right, BACK.bottom), 3)
        pygame.draw.line(background, (18, 19, 24),
                         (BACK.left, BACK.top), (BACK.left, BACK.bottom), 3)
        pygame.draw.line(background, (18, 19, 24),
                         (BACK.right, BACK.top), (BACK.right, BACK.bottom), 3)

        door_rects = {}
        front_dir = facing
        left_dir = (facing - 1) % 4
        right_dir = (facing + 1) % 4

        # Decoração primeiro: portas são desenhadas por cima para que
        # rachaduras e tochas nunca apareçam dentro de uma passagem.
        self._draw_decor(background, room, facing)

        if room.doors & (1 << front_dir):
            self._draw_front_door(background)
            door_rects[front_dir] = FRONT_DOOR_RECT.copy()
        if room.doors & (1 << left_dir):
            self._draw_side_door(background, left=True)
            door_rects[left_dir] = LEFT_DOOR_RECT.copy()
        if room.doors & (1 << right_dir):
            self._draw_side_door(background, left=False)
            door_rects[right_dir] = RIGHT_DOOR_RECT.copy()

        background.blit(self.vignette, (0, 0))

        self.door_rects[facing] = door_rects
        return background

    def _draw_front_door(self, background):
        frame = pygame.Rect(FRONT_DOOR_RECT.x + 12, FRONT_DOOR_RECT.y + 12,
                            FRONT_DOOR_RECT.w - 24, FRONT_DOOR_RECT.h - 12)
        pygame.draw.rect(background, C.COLOR_DOOR_FRAME, frame, border_radius=8)
        opening = frame.inflate(-18, -18)
        pygame.draw.rect(background, C.COLOR_DOOR_OPEN, opening,
                         border_top_left_radius=18, border_top_right_radius=18)
        # Degraus no fundo da passagem.
        for i in range(3):
            y = opening.bottom - 10 - i * 14
            pygame.draw.line(background, (30, 28, 30),
                             (opening.left + 10, y), (opening.right - 10, y), 3)
        pygame.draw.rect(background, (70, 62, 55), frame, width=3,
                         border_radius=8)

    def _draw_side_door(self, background, left):
        if left:
            frame = [(45, 270), (175, 330), (175, 556), (45, 670)]
            opening = [(68, 300), (155, 352), (155, 532), (68, 640)]
        else:
            frame = [(C.ROOM_W - 45, 270), (C.ROOM_W - 175, 330),
                     (C.ROOM_W - 175, 556), (C.ROOM_W - 45, 670)]
            opening = [(C.ROOM_W - 68, 300), (C.ROOM_W - 155, 352),
                       (C.ROOM_W - 155, 532), (C.ROOM_W - 68, 640)]

        pygame.draw.polygon(background, C.COLOR_DOOR_FRAME, frame)
        pygame.draw.polygon(background, C.COLOR_DOOR_OPEN, opening)
        pygame.draw.polygon(background, (70, 62, 55), frame, width=3)

        # Degraus em perspectiva.
        for i in range(1, 4):
            if left:
                y_near = 640 - i * 20
                y_far = 532 - i * 16
                pygame.draw.line(background, (30, 28, 30),
                                 (68, y_near), (155, y_far), 3)
            else:
                y_near = 640 - i * 20
                y_far = 532 - i * 16
                pygame.draw.line(background, (30, 28, 30),
                                 (C.ROOM_W - 68, y_near),
                                 (C.ROOM_W - 155, y_far), 3)

    def _draw_decor(self, background, room, facing):
        """Decora cada parede visível com detalhes próprios.

        A decoração é gerada por direção de parede (norte, leste, sul,
        oeste), então girar a câmera mostra os detalhes da parede certa,
        em vez de repetir o mesmo desenho na tela.
        """
        # Entulho no chão.
        floor_rng = random.Random(room.decor_seed * 17 + 5)
        for _ in range(floor_rng.randint(0, 4)):
            x = floor_rng.randint(180, C.ROOM_W - 180)
            y = floor_rng.randint(560, 650)
            radius = floor_rng.randint(4, 10)
            pygame.draw.circle(background, (30, 29, 30), (x, y), radius)

        for offset in (0, -1, 1):
            direction = (facing + offset) % 4
            cracks, torches, flame = self._wall_decor(room, direction)
            for points in cracks:
                screen_points = [
                    self._wall_point(facing, offset, u, v)[:2]
                    for u, v in points
                ]
                scale = self._wall_scale(facing, offset, 0.5)
                pygame.draw.lines(
                    background, (22, 23, 28), False, screen_points,
                    max(1, int(round(2 * scale))),
                )
            for u, v in torches:
                x, y, scale = self._wall_point(facing, offset, u, v)
                self._draw_torch(background, x, y, scale, flame)

    @staticmethod
    def _wall_decor(room, direction):
        """Rachaduras e tochas determinísticas de uma parede."""
        rng = random.Random(
            (room.decor_seed * 73856093) ^ (direction * 19349663)
        )
        cracks = []
        for _ in range(rng.randint(0, 2)):
            u = rng.uniform(0.12, 0.88)
            v = rng.uniform(0.12, 0.55)
            points = [(u, v)]
            for _step in range(rng.randint(2, 4)):
                u = min(0.94, max(0.06, u + rng.uniform(-0.05, 0.05)))
                v = min(0.90, max(0.05, v + rng.uniform(0.04, 0.09)))
                points.append((u, v))
            cracks.append(points)

        torches = []
        # Tochas só em paredes sem porta, para o brilho não ficar
        # cortado pela moldura da passagem.
        if not (room.doors & (1 << direction)) and rng.random() < 0.65:
            torches = [(0.22, 0.24), (0.78, 0.24)]

        flame = (255, 190, 80) if rng.random() < 0.7 else (255, 150, 70)
        return cracks, torches, flame

    @staticmethod
    def _wall_point(facing, offset, u, v):
        """Converte (u, v) da parede para a tela, com escala de perspectiva."""
        if offset == 0:
            x = BACK.left + u * BACK.w
            y = BACK.top + v * BACK.h
            scale = 0.85
        elif offset == -1:
            x = u * BACK.left
            top = u * BACK.top
            bottom = C.ROOM_H + u * (BACK.bottom - C.ROOM_H)
            y = top + v * (bottom - top)
            scale = 1.0 - 0.5 * u
        else:
            x = C.ROOM_W - u * (C.ROOM_W - BACK.right)
            top = u * BACK.top
            bottom = C.ROOM_H + u * (BACK.bottom - C.ROOM_H)
            y = top + v * (bottom - top)
            scale = 1.0 - 0.5 * u
        return x, y, scale

    @classmethod
    def _wall_scale(cls, facing, offset, u):
        return cls._wall_point(facing, offset, u, 0.5)[2]

    def _draw_torch(self, background, x, y, scale, flame_color):
        s = max(0.2, scale)
        radius = 70 * s
        size = max(2, int(radius * 2) + 1)
        glow = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        for step in range(8):
            ring = int(radius * (1 - step / 8))
            if ring <= 0:
                continue
            pygame.draw.circle(
                glow, (255, 170, 70, 8 + step * 6), center, ring
            )
        background.blit(
            glow, (int(x - center[0]), int(y - 5 * s - center[1]))
        )

        # Suporte.
        pygame.draw.rect(
            background, (70, 52, 35),
            (int(x - 5 * s), int(y), max(1, int(10 * s)),
             max(1, int(40 * s))),
        )
        pygame.draw.rect(
            background, (45, 34, 24),
            (int(x - 12 * s), int(y + 35 * s),
             max(1, int(24 * s)), max(1, int(8 * s))),
        )

        # Chama.
        pygame.draw.ellipse(
            background, flame_color,
            (int(x - 10 * s), int(y - 26 * s),
             max(1, int(20 * s)), max(1, int(34 * s))),
        )
        pygame.draw.ellipse(
            background, (255, 240, 170),
            (int(x - 5 * s), int(y - 18 * s),
             max(1, int(10 * s)), max(1, int(20 * s))),
        )

    # ------------------------------------------------------------------
    # Conteúdo
    # ------------------------------------------------------------------
    def draw(self, surface, room, facing, time_seconds, monsters=None):
        background = self.background(room, facing)
        surface.blit(background, (C.ROOM_X, C.ROOM_Y))

        self.object_rects = {}

        seen_monsters = [
            monster for monster in (monsters or [])
            if getattr(monster, "alive", False)
        ]
        if seen_monsters:
            self._draw_room_monsters(surface, seen_monsters, time_seconds)
        elif room.content == "chest":
            self._draw_chest(
                surface, C.ROOM_W // 2, 575, room.opened,
                room.loot is not None,
            )
            # Baú vazio não é mais clicável.
            if room.interactable:
                self.object_rects["chest"] = pygame.Rect(
                    C.ROOM_W // 2 - 105, 470, 210, 200,
                ).move(C.ROOM_X, C.ROOM_Y)
        elif room.content == "stairs":
            self._draw_trapdoor(surface, C.ROOM_W // 2, 635, room.locked)
            self.object_rects["stairs"] = pygame.Rect(
                C.ROOM_W // 2 - 125, 530, 250, 110,
            ).move(C.ROOM_X, C.ROOM_Y)
        elif room.content == "button":
            if room.button_wall in (-1, facing):
                self._draw_button(surface, C.ROOM_W // 2, 330, room.pressed)
                self.object_rects["button"] = pygame.Rect(
                    C.ROOM_W // 2 - 58, 272, 116, 116,
                ).move(C.ROOM_X, C.ROOM_Y)

        self._draw_prompt(surface, room, facing)

        rects = self.get_door_rects(facing)
        return {
            direction: rect.move(C.ROOM_X, C.ROOM_Y)
            for direction, rect in rects.items()
        }

    def _draw_room_monsters(self, surface, monsters, time_seconds):
        count = min(3, len(monsters))
        spacing = 250
        start_x = C.ROOM_W // 2 - ((count - 1) * spacing) // 2
        for index, monster in enumerate(monsters[:count]):
            size = 260 if count == 1 else 205
            rect = pygame.Rect(
                start_x + index * spacing - size // 2,
                560 - size,
                size, size,
            )
            sprites.draw_monster(
                surface, monster.sprite_kind, monster.color,
                rect, time_seconds, dead=not monster.alive,
            )
            self._draw_monster_name(surface, monster, rect)
            self.object_rects[f"monster:{index}"] = rect.copy()

    def _draw_monster_name(self, surface, monster, rect):
        name = monster.name
        color = C.COLOR_COMBAT if not monster.is_pursuer() else C.COLOR_BAD
        rendered = self.font_small.render(name, True, color)
        surface.blit(
            rendered,
            (rect.centerx - rendered.get_width() // 2,
             rect.top - rendered.get_height() - 6),
        )

    def _draw_prompt(self, surface, room, facing):
        text = None
        color = C.COLOR_TEXT

        if room.content == "chest":
            if not room.opened:
                text = "Clique ou aperte ESPAÇO para abrir o baú"
            elif room.loot is not None:
                text = "Clique ou aperte ESPAÇO para ver o baú"
        elif (
            room.content == "button"
            and not room.pressed
            and room.button_wall in (-1, facing)
        ):
            text = "Clique ou aperte ESPAÇO para apertar o botão"
        elif room.content == "stairs":
            if room.locked:
                text = "Alçapão trancado — clique ou aperte ESPAÇO"
                color = C.COLOR_MAP_STAIRS_LOCKED
            else:
                text = "Clique ou aperte ESPAÇO para descer"
                color = C.COLOR_MAP_STAIRS

        if text is None:
            return

        rendered = self.font_prompt.render(text, True, color)
        pad = 16
        box = pygame.Surface(
            (rendered.get_width() + pad * 2, rendered.get_height() + pad * 2),
            pygame.SRCALPHA,
        )
        pygame.draw.rect(box, C.COLOR_PROMPT_BG, box.get_rect(), border_radius=12)
        pygame.draw.rect(box, (70, 76, 96), box.get_rect(), width=1,
                         border_radius=12)
        box.blit(rendered, (pad, pad))
        surface.blit(
            box,
            (C.ROOM_W // 2 - box.get_width() // 2, 648),
        )

    def _draw_ghost(self, surface, cx, cy, time_seconds):
        offset = math.sin(time_seconds * 2.2) * 5
        cy += offset
        width, height = 170, 210

        glow = pygame.Surface((width + 100, height + 100), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (180, 210, 255, 35),
                            (0, 0, width + 100, height + 100))
        surface.blit(glow, (cx - (width + 100) // 2, cy - height - 50))

        body_rect = pygame.Rect(cx - width // 2, cy - height, width, height)
        body_color = (215, 225, 245)
        pygame.draw.ellipse(surface, body_color, body_rect)

        wave = pygame.Surface((width, 70), pygame.SRCALPHA)
        for i in range(4):
            wx = 22 + i * 42
            pygame.draw.circle(wave, body_color, (wx, 30), 24)
        surface.blit(wave, (body_rect.x, body_rect.bottom - 40))

        eye_y = body_rect.top + 80
        pygame.draw.circle(surface, (20, 25, 40), (cx - 36, eye_y), 18)
        pygame.draw.circle(surface, (20, 25, 40), (cx + 36, eye_y), 18)
        pygame.draw.circle(surface, (240, 245, 255), (cx - 31, eye_y - 5), 6)
        pygame.draw.circle(surface, (240, 245, 255), (cx + 41, eye_y - 5), 6)

    def _draw_chest(self, surface, cx, cy, opened, has_loot=False):
        width, height = 170, 100
        shadow = pygame.Rect(cx - 100, cy + 30, 200, 45)
        pygame.draw.ellipse(surface, (18, 14, 12), shadow)

        body = pygame.Rect(cx - width // 2, cy - height // 2, width, height)

        if opened:
            # Tampa levantada atrás do corpo.
            lid = [(body.x - 6, body.y + 8),
                   (body.x + 20, body.y - 48),
                   (body.right - 20, body.y - 48),
                   (body.right + 6, body.y + 8)]
            pygame.draw.polygon(surface, (82, 54, 32), lid)
            pygame.draw.polygon(surface, (60, 39, 23), lid, width=4)
            pygame.draw.line(
                surface, (150, 100, 60),
                (body.x + 20, body.y - 46),
                (body.right - 20, body.y - 46), 3,
            )

            # Corpo do baú.
            pygame.draw.rect(surface, (110, 70, 40), body, border_radius=8)
            pygame.draw.rect(surface, (70, 45, 25), body, width=4,
                             border_radius=8)

            # Abertura escura no topo, com um leve brilho dourado.
            interior = pygame.Rect(body.x + 12, body.y + 8,
                                   body.w - 24, 32)
            pygame.draw.rect(surface, (24, 17, 13), interior,
                             border_radius=4)
            pygame.draw.rect(surface, (60, 42, 28), interior, width=2,
                             border_radius=4)
            glow = pygame.Surface(interior.size, pygame.SRCALPHA)
            glow.fill((235, 195, 95, 28))
            surface.blit(glow, interior.topleft)

            if has_loot:
                # Brilho do item que ainda está dentro do baú.
                pygame.draw.circle(
                    surface, (255, 228, 145),
                    (interior.centerx, interior.centery), 7,
                )
                pygame.draw.circle(
                    surface, (255, 250, 215),
                    (interior.centerx, interior.centery), 3,
                )

            # Faixas e fecho na parte da frente, abaixo da abertura.
            for x in (body.x + 28, body.right - 28):
                pygame.draw.rect(surface, (190, 150, 70),
                                 (x, body.y + 44, 10, body.h - 44))
            pygame.draw.rect(surface, (230, 190, 80),
                             (cx - 13, body.y + 54, 26, 30),
                             border_radius=5)
            pygame.draw.circle(surface, (40, 30, 20),
                               (cx, body.y + 69), 6)
            return

        # Baú fechado.
        pygame.draw.rect(surface, (110, 70, 40), body, border_radius=8)
        pygame.draw.rect(surface, (70, 45, 25), body, width=4, border_radius=8)

        lid = pygame.Rect(body.x - 6, body.y - 40, body.w + 12, 50)
        pygame.draw.rect(surface, (135, 88, 50), lid, border_radius=10)
        pygame.draw.rect(surface, (70, 45, 25), lid, width=4,
                         border_radius=10)

        for x in (body.x + 28, body.right - 28):
            pygame.draw.rect(surface, (190, 150, 70), (x, body.y, 10, body.h))
        pygame.draw.rect(surface, (230, 190, 80),
                         (cx - 13, body.y + 24, 26, 32), border_radius=5)
        pygame.draw.circle(surface, (40, 30, 20), (cx, body.y + 40), 6)

    def _draw_trapdoor(self, surface, cx, cy, locked):
        glow_color = C.COLOR_MAP_STAIRS_LOCKED if locked else C.COLOR_MAP_STAIRS
        glow = pygame.Surface((320, 170), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (*glow_color, 55), (0, 0, 320, 170))
        surface.blit(glow, (cx - 160, cy - 135))

        top_w, bottom_w, height = 150, 240, 100
        if locked not in self.trapdoor_cache:
            self.trapdoor_cache[locked] = self._perspective_surface(
                self.trapdoor_tile, top_w, bottom_w, height
            )
        image = self.trapdoor_cache[locked]
        surface.blit(image, (cx - bottom_w // 2, cy - height))

        corners = [
            (cx - top_w // 2, cy - height),
            (cx + top_w // 2, cy - height),
            (cx + bottom_w // 2, cy),
            (cx - bottom_w // 2, cy),
        ]
        pygame.draw.lines(surface, glow_color, True, corners, 3)

        if locked:
            pygame.draw.rect(surface, (40, 32, 26),
                             (cx - 20, cy - 58, 40, 36), border_radius=6)
            pygame.draw.arc(surface, (230, 190, 90),
                            (cx - 13, cy - 72, 26, 28), 0, math.pi, 4)
            pygame.draw.circle(surface, (230, 190, 90), (cx, cy - 40), 5)

    def _draw_button(self, surface, cx, cy, pressed):
        color = (90, 130, 95) if pressed else (150, 240, 160)
        border = (45, 80, 50)
        size = 116
        rect = pygame.Rect(cx - size // 2, cy - size // 2, size, size)

        glow = pygame.Surface((190, 190), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*color, 30 if pressed else 50), (95, 95), 90)
        surface.blit(glow, (cx - 95, cy - 95))

        image = pygame.transform.smoothscale(self.button_tile, (size, size))
        if pressed:
            image = image.copy()
            dark = pygame.Surface((size, size), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 90))
            image.blit(dark, (0, 0))
        surface.blit(image, rect.topleft)

        pygame.draw.rect(surface, border, rect, width=4, border_radius=10)
        pygame.draw.circle(surface, color, (cx, cy), 24, 4)
        pygame.draw.circle(surface, color, (cx, cy), 8)
