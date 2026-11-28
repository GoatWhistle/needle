from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class ModelPick:
    id: int
    reason: str


@dataclass(frozen=True, slots=True)
class ModelSelection:
    picks: tuple[ModelPick, ...]
    abstain: bool = False


@dataclass(frozen=True, slots=True)
class DroppedPick:
    id: int
    reason: Literal["not_candidate", "duplicate"]


@dataclass(frozen=True, slots=True)
class GroundedSelection:
    ids: tuple[int, ...]
    dropped: tuple[DroppedPick, ...]


def ground_selection(selection: ModelSelection, candidates: Collection[int]) -> GroundedSelection:
    if selection.abstain:
        return GroundedSelection((), ())
    seen: set[int] = set()
    ids = []
    dropped = []
    for pick in selection.picks:
        if pick.id not in candidates:
            dropped.append(DroppedPick(pick.id, "not_candidate"))
        elif pick.id in seen:
            dropped.append(DroppedPick(pick.id, "duplicate"))
        else:
            ids.append(pick.id)
            seen.add(pick.id)
    return GroundedSelection(tuple(ids), tuple(dropped))


@dataclass(frozen=True, slots=True)
class CandidateCard:
    id: int
    name: str
    vendor: str
    category: str
    price_from_kopecks: int | None
    in_stock: bool
    description: str
