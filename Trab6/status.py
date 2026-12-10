"""Efeitos temporarios de combate (buffs e debuffs).

Os efeitos sao multiplicadores simples aplicados a um atributo. Cada
efeito tem uma duracao em turnos do proprio combatente e um rotulo curto
para aparecer na interface.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StatusEffect:
    key: str
    kind: str              # attack, defense, speed
    multiplier: float
    turns: int
    label: str

    @property
    def active(self):
        return self.turns > 0


class StatusSet:
    """Colecao de efeitos ativos de um combatente."""

    def __init__(self):
        self.effects: list[StatusEffect] = []

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def clear(self):
        self.effects.clear()

    def add(self, kind, multiplier, turns, label, key=None):
        """Adiciona ou renova um efeito do mesmo tipo/chave."""
        key = key or f"{kind}:{label}"
        for effect in self.effects:
            if effect.key == key:
                effect.multiplier = multiplier
                effect.turns = max(effect.turns, int(turns))
                effect.label = label
                return effect
        effect = StatusEffect(
            key=key,
            kind=kind,
            multiplier=float(multiplier),
            turns=max(1, int(turns)),
            label=label,
        )
        self.effects.append(effect)
        return effect

    def multiplier(self, kind):
        value = 1.0
        for effect in self.effects:
            if effect.kind == kind and effect.active:
                value *= effect.multiplier
        return value

    def active(self, kind=None):
        return [
            effect for effect in self.effects
            if effect.active and (kind is None or effect.kind == kind)
        ]

    def labels(self):
        return [effect.label for effect in self.active()]

    def summary(self):
        """Texto curto para o HUD, por exemplo ``Furia 2t``."""
        return "  ".join(
            f"{effect.label} {effect.turns}t"
            for effect in self.active()
        )

    # ------------------------------------------------------------------
    # Passagem de turno
    # ------------------------------------------------------------------
    def tick(self):
        """Reduz a duracao em 1 turno. Devolve os rotulos expirados."""
        expired = []
        for effect in list(self.effects):
            effect.turns -= 1
            if effect.turns <= 0:
                expired.append(effect.label)
                self.effects.remove(effect)
        return expired
