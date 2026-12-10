"""Constantes do jogo: janela, grade de salas, cores e assets."""

from __future__ import annotations

import os

# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TILE_DIR = os.path.join(BASE_DIR, "tiles")

# ---------------------------------------------------------------------------
# Janela
# ---------------------------------------------------------------------------
WINDOW_W = 1280
WINDOW_H = 720
FPS = 60
TITLE = "Trab6 - Caverna"

# Área da sala em primeira pessoa (esquerda).
ROOM_X = 0
ROOM_Y = 0
ROOM_W = 880
ROOM_H = 720

# Painel lateral (direita).
PANEL_X = 880
PANEL_Y = 0
PANEL_W = 400
PANEL_H = 720

# ---------------------------------------------------------------------------
# Mundo
# ---------------------------------------------------------------------------
# Andares do modo normal. A Dungeon Infinita ignora este limite.
MAX_FLOOR = 10

# Direções: 0 = Norte, 1 = Leste, 2 = Sul, 3 = Oeste.
DIRS = ((0, -1), (1, 0), (0, 1), (-1, 0))
OPPOSITE = (2, 3, 0, 1)
DIR_NAMES = ("norte", "leste", "sul", "oeste")
DIR_SHORT = ("N", "L", "S", "O")

# Paredes extras para criar ciclos entre salas.
LOOP_CHANCE = 0.10

# Botão: andares pares sempre têm; ímpares têm chance.
BUTTON_CHANCE = 0.50

# Conteúdo por andar.
ENEMY_BASE = 3
ENEMY_MAX = 7
CHEST_BASE = 1
CHEST_MAX = 3

# Grupos de inimigos: a partir do andar 3 algumas salas tem 2 monstros;
# ate o andar 6 existe uma chance de um terceiro. Dos andares 7 em diante
# o grupo fica em 2 para nao transformar cada sala em uma parede de dano.
ENEMY_GROUP_MIN_FLOOR = 6
ENEMY_GROUP_MAX = 3
ENEMY_GROUP_BONUS_CHANCE = 0.50

# Perseguidor Minotauro (Parte 4).
PURSUER_MIN_FLOOR = 3
PURSUER_CHANCE = 0.55
PURSUER_HUNT_STEPS = 3
MONSTER_SIGHT = 7
MONSTER_ALERT_COOLDOWN = 5
# Atributos base do Minotauro no modo normal. Na Dungeon Infinita eles
# escalam com o andar (ver constantes de escala abaixo).
PURSUER_HP = 620
PURSUER_ATTACK = 30
PURSUER_DEFENSE = 18
PURSUER_SPEED = 18.0
PURSUER_XP = 350
# Escalonamento por andar na Dungeon Infinita.
PURSUER_SCALE_HP = 0.18
PURSUER_SCALE_ATTACK = 0.10
PURSUER_SCALE_DEFENSE = 0.08
PURSUER_SCALE_SPEED = 0.02
PURSUER_SCALE_XP = 0.15
# Turnos parado depois de uma fuga bem-sucedida.
PURSUER_REST_TURNS = 4
# Fuga do Minotauro: cada tentativa no mesmo combate aumenta a chance.
PURSUER_FLEE_BASE = 0.25
PURSUER_FLEE_STEP = 0.05
PURSUER_FLEE_MAX = 0.95
PURSUER_WARNING_MS = 6500
# Turnos ate o Minotauro aparecer: cresce a cada andar.
PURSUER_TURN_BASE = 24
PURSUER_TURN_PER_FLOOR = 8

# Melhorias permanentes (menu inicial).
VISION_BASE_RADIUS = 1
EXTRA_TIME_PER_LEVEL = 5
FLEE_UPGRADE_BONUS = 0.06
XP_UPGRADE_BONUS = 0.10
LIFESTEAL_PER_LEVEL = 0.04
POINTS_PER_FLOOR = 10
POINTS_PER_LEVEL = 5
POINTS_VICTORY_BONUS = 200
POINTS_BASE_MULTIPLIER = 0.10

# Combate e progressão (Parte 4).
CRIT_CHANCE = 0.10
CRIT_MULTIPLIER = 1.5
PLAYER_XP_BASE = 90
FLEE_BASE_CHANCE = 0.50
MONSTER_DROP_CHANCE = 0.65
# Respiro depois de vencer: recupera uma fracao da vida maxima.
POST_COMBAT_HEAL_PCT = 0.12
MONSTER_ESCAPE_XP_BASE = 12
MONSTER_ESCAPE_XP_FLOOR = 3

# Mitigação: dano normal usa defesa percentual; defender compara a
# guarda com o ataque bruto e pode zerar o dano.
DEFENSE_MITIGATION = 3.0
PLAYER_BLOCK_MULTIPLIER = 2.0
MONSTER_BLOCK_MULTIPLIER = 1.6

# ---------------------------------------------------------------------------
# Inventário e consumíveis (Parte 3)
# Duração da animação de giro da câmera (segundos por quarto de volta).
TURN_ANIM_SECONDS = 0.18
# ---------------------------------------------------------------------------
BACKPACK_SLOTS = 12
# A run começa sem consumíveis: cada melhoria "Kit: ..." libera 1 unidade.
STARTING_KIT = {}

POTION_HEAL_PCT = 0.45
# A velocidade é medida em turnos e só vale em combate.
SPEED_POTION_TURNS = 10
BOMB_BASE_DAMAGE = 30
BOMB_FLOOR_DAMAGE = 5
KNIFE_BASE_DAMAGE = 12
KNIFE_FLOOR_DAMAGE = 3

# ---------------------------------------------------------------------------
# Cores gerais
# ---------------------------------------------------------------------------
COLOR_BG = (10, 11, 16)
COLOR_PANEL = (18, 20, 28)
COLOR_PANEL_DARK = (13, 14, 20)
COLOR_PANEL_BORDER = (64, 70, 90)
COLOR_TEXT = (230, 233, 242)
COLOR_MUTED = (145, 151, 170)
COLOR_GOOD = (90, 220, 130)
COLOR_BAD = (225, 75, 75)
COLOR_GOLD = (238, 190, 82)

COLOR_HP = (220, 70, 80)
COLOR_SPECIAL = (82, 200, 230)
COLOR_ATTACK = (230, 160, 80)
COLOR_DEFENSE = (100, 160, 230)
COLOR_VEL = (100, 220, 180)
COLOR_MITHRIL = (105, 235, 210)
COLOR_COMBAT = (235, 130, 90)
COLOR_EXPLORE = (110, 200, 140)

COLOR_BUTTON = (58, 67, 92)
COLOR_BUTTON_HOVER = (78, 92, 126)
COLOR_BUTTON_BORDER = (92, 104, 136)
COLOR_BUTTON_TEXT = (235, 238, 248)

COLOR_SLOT = (28, 31, 42)
COLOR_SLOT_BORDER = (60, 66, 84)

# ---------------------------------------------------------------------------
# Cores do mapa
# ---------------------------------------------------------------------------
COLOR_MAP_VISITED = (52, 120, 210)
COLOR_MAP_SEEN = (105, 110, 128)
COLOR_MAP_UNKNOWN = (18, 20, 27)
COLOR_MAP_STAIRS = (80, 210, 120)
COLOR_MAP_STAIRS_LOCKED = (230, 140, 50)
COLOR_MAP_BUTTON = (150, 240, 160)
COLOR_MAP_DOOR = (235, 235, 245)
COLOR_MAP_CURRENT = (255, 255, 255)
COLOR_MAP_GRID = (45, 50, 64)
COLOR_MAP_MONSTER = (225, 105, 95)
COLOR_MAP_PURSUER = (245, 45, 55)
COLOR_LEVEL = (240, 205, 100)
COLOR_XP = (150, 115, 235)
COLOR_WARNING = (255, 70, 60)
COLOR_TIMELINE_PLAYER = (120, 220, 255)
COLOR_TIMELINE_ENEMY = (235, 160, 110)
COLOR_TIMELINE_BOSS = (255, 70, 80)

# ---------------------------------------------------------------------------
# Cores da sala em primeira pessoa
# ---------------------------------------------------------------------------
COLOR_ROOM_BG = (6, 7, 10)
COLOR_CEILING = (20, 21, 27)
COLOR_WALL_DARK = (40, 43, 54)
COLOR_DOOR_OPEN = (4, 5, 8)
COLOR_DOOR_FRAME = (92, 82, 70)
COLOR_TORCH = (255, 180, 80)
COLOR_PROMPT_BG = (10, 11, 16, 220)

# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
WALL_TILES = (
    "catacombs_0.png",
    "catacombs_9.png",
    "catacombs_11.png",
    "catacombs_12.png",
    "catacombs_14.png",
    "stone_dark_0.png",
    "brick_dark_0.png",
    "lair_0.png",
    "limestone_0.png",
)

FLOOR_TILES = (
    "sandstone_floor_7.png",
    "limestone_0.png",
    "pebble_brown_1_old.png",
    "cobble_blood_1_old.png",
    "rect_gray_0_old.png",
)

DOOR_TILE = "closed_door.png"
TRAPDOOR_TILE = "trapdor.png"
BUTTON_TILE = "button.png"

# ---------------------------------------------------------------------------
# Mapa / zoom
# ---------------------------------------------------------------------------
MAP_ZOOM_MIN = 0.55
MAP_ZOOM_MAX = 1.0
MAP_ZOOM_DEFAULT = 0.90
MAP_ZOOM_STEP = 0.15


def grid_size(floor: int) -> int:
    """Tamanho da grade por andar: 4x4, 5x5, 6x6 e 7x7."""
    if floor <= 2:
        return 4
    if floor <= 5:
        return 5
    if floor <= 8:
        return 6
    return 7
