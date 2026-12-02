
"""Create reachable pacgum placement for an active Pac-Man level."""

from random import Random

import pygame as pg

from pacman.app.actions import IMAGES, load_trans_image
from pacman.game.pacgum import PacgumType
from pacman.maze.maze import Maze


PACGUM_DENSITY = 0.21


def pacgum_factory(
    maze: Maze,
    seed: int,
    pacgum_limit: int,
    spawn_position: tuple[int, int],
    reachable_positions: set[tuple[int, int]],
    ghost_positions: set[tuple[int, int]],
) -> dict[tuple[int, int], tuple[PacgumType, pg.Surface]]:
    """Place reachable super-pacgums and density-based pacgums."""

    # Start with cells the player can actually reach.
    # Exclude positions reserved for the player, ghosts, or maze.
    available_positions = {
        position
        for position in reachable_positions
        if maze.within_bounds(position)
        and position not in maze.reserved_positions
        and position != spawn_position
        and position not in ghost_positions
    }

    # Four distinct cells are required for the super-pacgums.
    if len(available_positions) < 4:
        raise ValueError(
            "Not enough reachable cells for four super-pacgums"
        )

    corner_positions = [
        (0, 0),
        (maze.width - 1, 0),
        (0, maze.height - 1),
        (maze.width - 1, maze.height - 1),
    ]

    pacgums: dict[
        tuple[int, int],
        tuple[PacgumType, pg.Surface],
    ] = {}

    image_path = f"{IMAGES}/pacgums"

    pacgum_sprite = load_trans_image(
        f"{image_path}/pacgum.png"
    )

    super_pacgums: dict[str, pg.Surface] = {
        "wig": load_trans_image(f"{image_path}/wig.png"),
        "fan": load_trans_image(f"{image_path}/fan.png"),
        "dress": load_trans_image(f"{image_path}/dress.png"),
        "heels": load_trans_image(f"{image_path}/heels.png"),
    }

    # Assign distinct reachable positions near the four corners.
    for corner, sprite in zip(corner_positions, super_pacgums):
        position = min(
            available_positions,
            key=lambda candidate: (
                abs(candidate[0] - corner[0])
                + abs(candidate[1] - corner[1]),
                candidate[1],
                candidate[0],
            ),
        )

        pacgums[position] = (
            PacgumType.SUPER_PACGUM,
            super_pacgums[sprite],
        )

        # Super-pacgum cells cannot also hold normal pacgums.
        available_positions.remove(position)

    # Calculate normal pacgums from the available reachable cells.
    # Respect the configured maximum without forcing that count.
    pacgum_count = min(
        round(len(available_positions) * PACGUM_DENSITY),
        pacgum_limit,
    )

    # Sorting makes the seeded shuffle reproducible.
    eligible_positions = sorted(available_positions)

    rng = Random(seed)
    rng.shuffle(eligible_positions)

    for position in eligible_positions[:pacgum_count]:
        pacgums[position] = (
            PacgumType.PACGUM,
            pacgum_sprite,
        )

    return pacgums
