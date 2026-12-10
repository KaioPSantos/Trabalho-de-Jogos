"""Estatisticas e validacao da geracao da grade de salas."""

from __future__ import annotations

import statistics

from dungeon import generate_floor, floor_summary
import config as C


def validate(floor):
    problems = []
    rooms = floor.rooms_list

    if not floor.reachable:
        problems.append("grafo nao alcancavel")

    if floor.room_at(floor.stairs).content != "stairs":
        problems.append("sala do alcapa sem alcapa")

    if floor.button is not None:
        button_room = floor.room_at(floor.button)
        if button_room.content != "button":
            problems.append("sala do botao sem botao")
        if button_room.degree != 1:
            problems.append("sala do botao nao e beco sem saida")
        if button_room.button_wall < 0:
            problems.append("botao sem parede")
        elif button_room.doors & (1 << button_room.button_wall):
            problems.append("botao em parede com porta")
        door_dirs = [
            d for d in range(4) if button_room.doors & (1 << d)
        ]
        if len(door_dirs) == 1 and (
            button_room.button_wall != C.OPPOSITE[door_dirs[0]]
        ):
            problems.append("botao nao esta na parede oposta a entrada")
        if not floor.stairs_room.locked:
            problems.append("alcapa deveria comecar trancado")
    else:
        if floor.stairs_room.locked:
            problems.append("alcapa trancado sem botao")

    if floor.room_at(floor.entry).content != "empty":
        problems.append("entrada com conteudo")

    for room in rooms:
        if room.content in ("enemy", "chest") and room.pos in (
            floor.entry,
            floor.stairs,
            floor.button,
        ):
            problems.append(f"conteudo {room.content} em sala reservada")

    if sum(1 for room in rooms if room.content == "stairs") != 1:
        problems.append("quantidade de alcapas diferente de 1")

    return problems


def main():
    seeds = range(1, 21)
    print(
        f"{'Andar':>5} {'Grade':>6} {'Salas':>5} {'Portas':>6} "
        f"{'A*':>4} {'Botao':>6} {'Rota':>5} {'Inim':>4} {'Baus':>4} "
        f"{'Ok':>5}"
    )

    for floor_number in range(1, 11):
        sizes = []
        rooms = []
        doors = []
        paths = []
        button_floors = 0
        button_paths = []
        enemies = []
        chests = []
        ok = 0
        total = 0

        for seed in seeds:
            total += 1
            floor = generate_floor(seed, floor_number)
            summary = floor_summary(floor)
            sizes.append(summary["size"])
            rooms.append(summary["rooms"])
            doors.append(summary["doors"])
            paths.append(summary["path"])
            enemies.append(summary["enemies"])
            chests.append(summary["chests"])

            if summary["button"]:
                button_floors += 1
                button_paths.append(summary["button_path"])

            if not validate(floor):
                ok += 1

        print(
            f"{floor_number:>5} {sizes[0]:>6} {statistics.mean(rooms):>5.0f} "
            f"{statistics.mean(doors):>6.1f} {statistics.mean(paths):>4.1f} "
            f"{button_floors:>2}/{total:<3} "
            f"{statistics.mean(button_paths) if button_paths else 0:>5.1f} "
            f"{statistics.mean(enemies):>4.1f} {statistics.mean(chests):>4.1f} "
            f"{ok:>3}/{total}"
        )

    # Determinismo.
    a = generate_floor(123, 4)
    b = generate_floor(123, 4)
    same = all(
        ra.doors == rb.doors
        and ra.content == rb.content
        and ra.wall_variant == rb.wall_variant
        and ra.floor_variant == rb.floor_variant
        for ra, rb in zip(a.rooms_list, b.rooms_list)
    )
    print("\nDeterminismo (seed 123, andar 4):", "ok" if same else "FALHOU")


if __name__ == "__main__":
    main()
