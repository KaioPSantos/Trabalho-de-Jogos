"""Desenho vetorial dos monstros, usado na sala e na tela de combate."""

from __future__ import annotations

import math

import pygame


def _eyes(surface, cx, cy, radius, pupil=(20, 18, 20),
          white=(245, 240, 225)):
    for offset in (-radius * 2, radius * 2):
        ex = int(cx + offset)
        pygame.draw.circle(surface, white, (ex, int(cy)), radius)
        pygame.draw.circle(
            surface, pupil, (ex, int(cy)), max(1, radius // 2)
        )


def draw_monster(surface, kind, color, rect, time_seconds=0.0,
                 selected=False, dead=False):
    """Desenha um monstro dentro de ``rect``.

    O desenho e todo vetorial para combinar com os icones de item e nao
    depender de assets externos.
    """
    rect = pygame.Rect(rect)
    if rect.w <= 0 or rect.h <= 0:
        return

    # Sombra no chao.
    shadow = pygame.Rect(
        rect.centerx - int(rect.w * 0.34),
        rect.bottom - max(4, int(rect.h * 0.06)),
        int(rect.w * 0.68),
        max(6, int(rect.h * 0.12)),
    )
    pygame.draw.ellipse(surface, (8, 7, 10), shadow)

    bob = math.sin(time_seconds * 2.1) * max(1, int(rect.h * 0.012))
    if kind == "minotaur":
        bob = math.sin(time_seconds * 2.8) * max(1, int(rect.h * 0.016))

    art = pygame.Rect(rect.x, rect.y + bob, rect.w, rect.h)
    w, h = art.w, art.h
    cx = art.centerx

    if dead:
        color = tuple(int(c * 0.45) for c in color)

    if kind == "minotaur":
        _draw_minotaur(surface, art, color, selected)
        return
    if kind == "rat":
        _draw_rat(surface, art, color)
    elif kind == "skeleton":
        _draw_skeleton(surface, art, color)
    elif kind == "goblin":
        _draw_goblin(surface, art, color)
    elif kind == "spider":
        _draw_spider(surface, art, color)
    elif kind == "bat":
        _draw_bat(surface, art, color)
    elif kind == "zombie":
        _draw_zombie(surface, art, color)
    elif kind == "golem":
        _draw_golem(surface, art, color)
    else:
        pygame.draw.ellipse(
            surface, color,
            (art.x + w * 0.26, art.y + h * 0.42, w * 0.48, h * 0.42),
        )
        pygame.draw.circle(
            surface, color, (cx, int(art.y + h * 0.34)),
            int(w * 0.19),
        )
        _eyes(surface, cx, art.y + h * 0.33, max(1, w // 24))


def _draw_rat(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.ellipse(
        surface, color, (r.x + w * 0.14, r.y + h * 0.42,
                         w * 0.72, h * 0.36),
    )
    pygame.draw.circle(
        surface, color, (int(r.x + w * 0.70), int(r.y + h * 0.46)),
        int(w * 0.15),
    )
    pygame.draw.circle(
        surface, color, (int(r.x + w * 0.62), int(r.y + h * 0.30)),
        int(w * 0.08),
    )
    pygame.draw.circle(
        surface, color, (int(r.x + w * 0.78), int(r.y + h * 0.30)),
        int(w * 0.08),
    )
    pygame.draw.circle(
        surface, (230, 160, 170),
        (int(r.x + w * 0.86), int(r.y + h * 0.48)), int(w * 0.03),
    )
    _eyes(surface, r.x + w * 0.70, r.y + h * 0.44, max(1, w // 22))
    pygame.draw.line(
        surface, (150, 120, 100),
        (r.x + w * 0.18, r.y + h * 0.66),
        (r.x + w * 0.06, r.y + h * 0.58), 2,
    )


def _draw_skeleton(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.rect(
        surface, color,
        (r.x + w * 0.34, r.y + h * 0.48, w * 0.32, h * 0.38),
        border_radius=4,
    )
    pygame.draw.circle(
        surface, color, (r.centerx, int(r.y + h * 0.34)),
        int(w * 0.20),
    )
    pygame.draw.circle(
        surface, (30, 30, 35),
        (int(r.x + w * 0.43), int(r.y + h * 0.32)), int(w * 0.05),
    )
    pygame.draw.circle(
        surface, (30, 30, 35),
        (int(r.x + w * 0.57), int(r.y + h * 0.32)), int(w * 0.05),
    )
    pygame.draw.rect(
        surface, (30, 30, 35),
        (r.x + w * 0.47, r.y + h * 0.42, w * 0.06, h * 0.04),
    )
    for i in range(3):
        y = r.y + h * (0.55 + i * 0.08)
        pygame.draw.line(
            surface, (110, 110, 110),
            (r.x + w * 0.35, y), (r.x + w * 0.65, y), 2,
        )
    pygame.draw.line(
        surface, color, (r.x + w * 0.32, r.y + h * 0.56),
        (r.x + w * 0.16, r.y + h * 0.72), 4,
    )
    pygame.draw.line(
        surface, color, (r.x + w * 0.68, r.y + h * 0.56),
        (r.x + w * 0.84, r.y + h * 0.72), 4,
    )


def _draw_goblin(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.ellipse(
        surface, color,
        (r.x + w * 0.28, r.y + h * 0.46, w * 0.44, h * 0.40),
    )
    pygame.draw.circle(
        surface, color, (r.centerx, int(r.y + h * 0.34)),
        int(w * 0.20),
    )
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.32, r.y + h * 0.28),
        (r.x + w * 0.14, r.y + h * 0.16),
        (r.x + w * 0.28, r.y + h * 0.38),
    ])
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.68, r.y + h * 0.28),
        (r.x + w * 0.86, r.y + h * 0.16),
        (r.x + w * 0.72, r.y + h * 0.38),
    ])
    _eyes(surface, r.centerx, r.y + h * 0.33, max(1, w // 24),
          pupil=(40, 20, 20))
    pygame.draw.line(
        surface, (60, 40, 30),
        (r.x + w * 0.46, r.y + h * 0.43),
        (r.x + w * 0.54, r.y + h * 0.43), 2,
    )


def _draw_spider(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.ellipse(
        surface, color,
        (r.x + w * 0.30, r.y + h * 0.42, w * 0.40, h * 0.38),
    )
    pygame.draw.circle(
        surface, color, (r.centerx, int(r.y + h * 0.36)),
        int(w * 0.16),
    )
    for i in range(4):
        y = r.y + h * (0.50 + i * 0.06)
        pygame.draw.line(
            surface, (60, 40, 70),
            (r.x + w * 0.34, y), (r.x + w * 0.08, y - h * 0.12), 2,
        )
        pygame.draw.line(
            surface, (60, 40, 70),
            (r.x + w * 0.66, y), (r.x + w * 0.92, y - h * 0.12), 2,
        )
    _eyes(surface, r.centerx, r.y + h * 0.34, max(1, w // 26),
          pupil=(230, 60, 60))


def _draw_bat(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.30, r.y + h * 0.46),
        (r.x + w * 0.04, r.y + h * 0.30),
        (r.x + w * 0.10, r.y + h * 0.56),
        (r.x + w * 0.32, r.y + h * 0.60),
    ])
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.70, r.y + h * 0.46),
        (r.x + w * 0.96, r.y + h * 0.30),
        (r.x + w * 0.90, r.y + h * 0.56),
        (r.x + w * 0.68, r.y + h * 0.60),
    ])
    pygame.draw.circle(
        surface, color, (r.centerx, int(r.y + h * 0.44)),
        int(w * 0.20),
    )
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.40, r.y + h * 0.30),
        (r.x + w * 0.44, r.y + h * 0.12),
        (r.x + w * 0.50, r.y + h * 0.30),
    ])
    pygame.draw.polygon(surface, color, [
        (r.x + w * 0.60, r.y + h * 0.30),
        (r.x + w * 0.56, r.y + h * 0.12),
        (r.x + w * 0.50, r.y + h * 0.30),
    ])
    _eyes(surface, r.centerx, r.y + h * 0.42, max(1, w // 24),
          pupil=(220, 60, 60))


def _draw_zombie(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.rect(
        surface, color,
        (r.x + w * 0.32, r.y + h * 0.46, w * 0.36, h * 0.42),
        border_radius=6,
    )
    pygame.draw.circle(
        surface, color, (r.centerx, int(r.y + h * 0.34)),
        int(w * 0.19),
    )
    _eyes(surface, r.centerx, r.y + h * 0.33, max(1, w // 24),
          pupil=(30, 30, 20))
    pygame.draw.line(
        surface, (70, 100, 60),
        (r.x + w * 0.34, r.y + h * 0.54),
        (r.x + w * 0.12, r.y + h * 0.70), 5,
    )
    pygame.draw.line(
        surface, (70, 100, 60),
        (r.x + w * 0.66, r.y + h * 0.54),
        (r.x + w * 0.88, r.y + h * 0.66), 5,
    )


def _draw_golem(surface, r, color):
    w, h = r.w, r.h
    pygame.draw.rect(
        surface, color,
        (r.x + w * 0.24, r.y + h * 0.42, w * 0.52, h * 0.46),
        border_radius=5,
    )
    pygame.draw.rect(
        surface, color,
        (r.x + w * 0.34, r.y + h * 0.22, w * 0.32, h * 0.22),
        border_radius=4,
    )
    pygame.draw.rect(
        surface, (60, 60, 70),
        (r.x + w * 0.40, r.y + h * 0.30, w * 0.06, h * 0.05),
    )
    pygame.draw.rect(
        surface, (60, 60, 70),
        (r.x + w * 0.54, r.y + h * 0.30, w * 0.06, h * 0.05),
    )
    pygame.draw.line(
        surface, (75, 75, 85),
        (r.x + w * 0.30, r.y + h * 0.56),
        (r.x + w * 0.42, r.y + h * 0.62), 2,
    )
    pygame.draw.line(
        surface, (75, 75, 85),
        (r.x + w * 0.58, r.y + h * 0.52),
        (r.x + w * 0.68, r.y + h * 0.58), 2,
    )


def _draw_minotaur(surface, r, color, selected=False):
    w, h = r.w, r.h
    cx = r.centerx
    if selected:
        glow = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 80, 60, 36), (0, 0, r.w, r.h))
        surface.blit(glow, r.topleft)

    dark = tuple(int(c * 0.70) for c in color)
    light = tuple(min(255, int(c * 1.16)) for c in color)
    ivory = (238, 226, 198)
    horn_shadow = (205, 190, 160)

    # Calças.
    pygame.draw.rect(
        surface, dark,
        (r.x + w * 0.29, r.y + h * 0.69, w * 0.17, h * 0.29),
        border_radius=max(2, int(w * 0.045)),
    )
    pygame.draw.rect(
        surface, dark,
        (r.x + w * 0.54, r.y + h * 0.69, w * 0.17, h * 0.29),
        border_radius=max(2, int(w * 0.045)),
    )

    # Braços.
    arm = max(3, int(w * 0.085))
    pygame.draw.line(
        surface, dark,
        (r.x + w * 0.28, r.y + h * 0.48),
        (r.x + w * 0.10, r.y + h * 0.64), arm,
    )
    pygame.draw.line(
        surface, dark,
        (r.x + w * 0.72, r.y + h * 0.48),
        (r.x + w * 0.86, r.y + h * 0.62), arm,
    )

    # Torso e peito.
    pygame.draw.ellipse(
        surface, color,
        (r.x + w * 0.21, r.y + h * 0.36, w * 0.58, h * 0.44),
    )
    pygame.draw.ellipse(
        surface, light,
        (r.x + w * 0.32, r.y + h * 0.42, w * 0.36, h * 0.24),
    )

    # Cabeça e orelhas.
    pygame.draw.ellipse(
        surface, color,
        (cx - w * 0.17, r.y + h * 0.15, w * 0.34, h * 0.27),
    )
    pygame.draw.polygon(surface, color, [
        (cx - w * 0.15, r.y + h * 0.20),
        (cx - w * 0.28, r.y + h * 0.13),
        (cx - w * 0.15, r.y + h * 0.30),
    ])
    pygame.draw.polygon(surface, color, [
        (cx + w * 0.15, r.y + h * 0.20),
        (cx + w * 0.28, r.y + h * 0.13),
        (cx + w * 0.15, r.y + h * 0.30),
    ])

    # Chifres curvos.
    pygame.draw.polygon(surface, horn_shadow, [
        (cx - w * 0.11, r.y + h * 0.21),
        (cx - w * 0.27, r.y + h * 0.15),
        (cx - w * 0.40, r.y + h * 0.03),
        (cx - w * 0.35, r.y + h * 0.20),
        (cx - w * 0.13, r.y + h * 0.27),
    ])
    pygame.draw.polygon(surface, ivory, [
        (cx - w * 0.10, r.y + h * 0.21),
        (cx - w * 0.25, r.y + h * 0.16),
        (cx - w * 0.37, r.y + h * 0.05),
        (cx - w * 0.33, r.y + h * 0.18),
        (cx - w * 0.12, r.y + h * 0.25),
    ])
    pygame.draw.polygon(surface, horn_shadow, [
        (cx + w * 0.11, r.y + h * 0.21),
        (cx + w * 0.27, r.y + h * 0.15),
        (cx + w * 0.40, r.y + h * 0.03),
        (cx + w * 0.35, r.y + h * 0.20),
        (cx + w * 0.13, r.y + h * 0.27),
    ])
    pygame.draw.polygon(surface, ivory, [
        (cx + w * 0.10, r.y + h * 0.21),
        (cx + w * 0.25, r.y + h * 0.16),
        (cx + w * 0.37, r.y + h * 0.05),
        (cx + w * 0.33, r.y + h * 0.18),
        (cx + w * 0.12, r.y + h * 0.25),
    ])

    # Focinho, narinas e argola.
    pygame.draw.ellipse(
        surface, light,
        (cx - w * 0.11, r.y + h * 0.30, w * 0.22, h * 0.14),
    )
    pygame.draw.circle(
        surface, (60, 12, 18),
        (int(cx - w * 0.045), int(r.y + h * 0.36)),
        max(1, int(w * 0.018)), width=1,
    )
    pygame.draw.circle(
        surface, (60, 12, 18),
        (int(cx + w * 0.045), int(r.y + h * 0.36)),
        max(1, int(w * 0.018)), width=1,
    )
    pygame.draw.circle(
        surface, (225, 180, 70),
        (int(cx), int(r.y + h * 0.405)),
        max(1, int(w * 0.026)), width=1,
    )

    # Olhos vermelhos.
    eye_r = max(1, int(w * 0.032))
    eye_y = int(r.y + h * 0.225)
    pygame.draw.circle(
        surface, (255, 60, 45), (int(cx - w * 0.075), eye_y), eye_r,
    )
    pygame.draw.circle(
        surface, (255, 60, 45), (int(cx + w * 0.075), eye_y), eye_r,
    )
    pygame.draw.circle(
        surface, (120, 10, 18),
        (int(cx - w * 0.075), eye_y), max(1, eye_r // 2),
    )
    pygame.draw.circle(
        surface, (120, 10, 18),
        (int(cx + w * 0.075), eye_y), max(1, eye_r // 2),
    )

    # Machado de duas lâminas (labrys) na mão direita.
    axe_x = r.x + w * 0.88
    top = r.y + h * 0.20
    bottom = r.y + h * 0.78
    pygame.draw.line(
        surface, (120, 82, 48),
        (axe_x, top + h * 0.04), (axe_x, bottom), max(3, int(w * 0.022)),
    )
    blade_y = r.y + h * 0.30
    blade_h = h * 0.20
    for direction in (-1, 1):
        pygame.draw.polygon(surface, (188, 194, 205), [
            (axe_x, blade_y),
            (axe_x + direction * w * 0.13, blade_y - blade_h * 0.34),
            (axe_x + direction * w * 0.17, blade_y + blade_h * 0.50),
            (axe_x + direction * w * 0.06, blade_y + blade_h * 0.34),
        ])
        pygame.draw.line(
            surface, (225, 230, 240),
            (axe_x, blade_y),
            (axe_x + direction * w * 0.13, blade_y - blade_h * 0.34),
            max(1, int(w * 0.008)),
        )
    pygame.draw.polygon(surface, (210, 215, 225), [
        (axe_x, top - h * 0.06),
        (axe_x - w * 0.028, top + h * 0.04),
        (axe_x + w * 0.028, top + h * 0.04),
    ])
