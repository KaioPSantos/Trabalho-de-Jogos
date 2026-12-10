import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame

pygame.init()
image = pygame.image.load("template do paint.png")
width, height = image.get_size()
panel_w = width // 6

for index in range(6):
    rect = pygame.Rect(index * panel_w, 0, panel_w, height)
    panel = image.subsurface(rect).copy()
    scaled = pygame.transform.scale(panel, (panel_w * 2, height * 2))
    pygame.image.save(scaled, f"template_panel_{index}.png")

print("ok", width, height, panel_w)
