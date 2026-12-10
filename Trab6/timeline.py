"""Ordem de turnos baseada em velocidade (sistema de "action value").

Cada combatente acumula tempo ate poder agir. Quem tem a menor marca de
tempo age primeiro; depois de agir, recebe um novo intervalo
``TURN_COST / velocidade``. Assim um inimigo muito rapido pode agir mais
de uma vez entre dois turnos do jogador, e a velocidade deixa de ser
apenas um desempate.
"""

from __future__ import annotations

from dataclasses import dataclass

TURN_COST = 100.0
MIN_SPEED = 0.5


@dataclass
class TimelineEntry:
    side: str                 # "player" ou "monster"
    ref: object
    next_at: float


@dataclass
class PreviewTurn:
    label: str
    side: str
    ref: object
    at: float


class TurnOrder:
    """Fila de turnos compartilhada por jogador e monstros."""

    def __init__(self, player, monsters, player_speed, monster_speed):
        self.player = player
        self._player_speed = player_speed
        self._monster_speed = monster_speed
        self.entries: list[TimelineEntry] = []

        self._append("player", player)
        for monster in monsters:
            self._append("monster", monster)

        # Metade do primeiro intervalo: o mais rapido age antes, mas o
        # jogador ainda tem uma janela inicial justa.
        for entry in self.entries:
            entry.next_at = self._interval(entry) * 0.5

    # ------------------------------------------------------------------
    # Construcao / consulta
    # ------------------------------------------------------------------
    def _append(self, side, ref):
        entry = TimelineEntry(side=side, ref=ref, next_at=0.0)
        self.entries.append(entry)
        return entry

    def _speed(self, entry):
        if entry.side == "player":
            return max(MIN_SPEED, float(self._player_speed()))
        return max(MIN_SPEED, float(self._monster_speed(entry.ref)))

    def _interval(self, entry):
        return TURN_COST / self._speed(entry)

    def _sort_key(self, entry):
        # Em empate exato, o jogador age primeiro.
        return (
            entry.next_at,
            0 if entry.side == "player" else 1,
            -self._speed(entry),
        )

    def living_entries(self):
        return [
            entry for entry in self.entries
            if entry.side == "player" or getattr(entry.ref, "alive", True)
        ]

    @property
    def player_entry(self):
        for entry in self.entries:
            if entry.side == "player":
                return entry
        return None

    def next_entry(self):
        entries = self.living_entries()
        if not entries:
            return None
        return min(entries, key=self._sort_key)

    @property
    def player_turn_ready(self):
        entry = self.next_entry()
        return entry is not None and entry.side == "player"

    def remove(self, monster):
        self.entries = [
            entry for entry in self.entries
            if not (entry.side == "monster" and entry.ref is monster)
        ]

    def reset(self):
        for entry in self.entries:
            entry.next_at = self._interval(entry) * 0.5

    def advance(self, entry):
        """Marca que o combatente agiu; devolve o proximo horario."""
        entry.next_at += self._interval(entry)
        return entry.next_at

    # ------------------------------------------------------------------
    # Previsao para o HUD
    # ------------------------------------------------------------------
    def preview(self, count=5):
        """Simula os proximos ``count`` turnos sem alterar a fila real."""
        copies = [
            (entry.next_at, entry.side, entry.ref, self._speed(entry))
            for entry in self.living_entries()
        ]
        if not copies:
            return []

        result = []
        for _ in range(max(0, count)):
            copies.sort(key=lambda row: (
                row[0],
                0 if row[1] == "player" else 1,
                -row[3],
            ))
            at, side, ref, speed = copies[0]
            label = "Você" if side == "player" else getattr(ref, "name", "?")
            result.append(PreviewTurn(label, side, ref, at))
            copies[0] = (
                at + TURN_COST / max(MIN_SPEED, speed),
                side,
                ref,
                speed,
            )
        return result
