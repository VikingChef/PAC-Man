
"""Tests for reachable, density-based pacgum placement."""

import pytest

from pacman.game.pacgum import PacgumType
from pacman.game.pacgum_factory import (
    PACGUM_DENSITY,
    pacgum_factory,
)
from pacman.maze.maze import Maze
from pacman.maze.wall import Wall


def make_open_maze(
    width: int,
    height: int,
    reserved_positions: frozenset[tuple[int, int]] = frozenset(),
) -> Maze:
    """Create an open maze with optional reserved positions."""
    return Maze(
        maze_grid=[
            [Wall.NONE for _ in range(width)]
            for _ in range(height)
        ],
        reserved_positions=reserved_positions,
    )


def all_positions(maze: Maze) -> set[tuple[int, int]]:
    """Return every cell in the test maze."""
    return {
        (x, y)
        for y in range(maze.height)
        for x in range(maze.width)
    }


def count_pacgums(
    pacgums: dict,
    pacgum_type: PacgumType,
) -> int:
    """Count collectibles of the requested type."""
    return sum(
        kind == pacgum_type
        for kind, _ in pacgums.values()
    )


def test_pacgum_factory_calculates_density() -> None:
    """Calculate normal pacgums from available reachable cells."""
    maze = make_open_maze(5, 5)

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(maze),
        ghost_positions=set(),
    )

    # 25 cells, minus one player and four super-pacgums.
    available_cells = 25 - 1 - 4
    expected_normal = round(available_cells * PACGUM_DENSITY)

    assert count_pacgums(
        pacgums, PacgumType.PACGUM
    ) == expected_normal

    assert count_pacgums(
        pacgums, PacgumType.SUPER_PACGUM
    ) == 4

    assert len(pacgums) == expected_normal + 4


def test_pacgum_factory_respects_configured_ceiling() -> None:
    """Never place more normal pacgums than the configured limit."""
    maze = make_open_maze(15, 15)

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=10,
        spawn_position=(7, 7),
        reachable_positions=all_positions(maze),
        ghost_positions=set(),
    )

    # Density alone would produce 46 normal pacgums.
    # The configured ceiling must reduce that count to 10.
    assert round(220 * PACGUM_DENSITY) == 46

    assert count_pacgums(
        pacgums, PacgumType.PACGUM
    ) == 10

    # The ceiling applies only to normal pacgums.
    assert count_pacgums(
        pacgums, PacgumType.SUPER_PACGUM
    ) == 4


def test_pacgum_factory_uses_exact_corners_when_reachable() -> None:
    """Use the four literal corners when they are available."""
    maze = make_open_maze(5, 5)

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(maze),
        ghost_positions=set(),
    )

    expected_corners = {
        (0, 0),
        (4, 0),
        (0, 4),
        (4, 4),
    }

    for corner in expected_corners:
        assert pacgums[corner][0] == PacgumType.SUPER_PACGUM


def test_pacgum_factory_excludes_spawn_position() -> None:
    """Never place collectibles on the player's spawn."""
    maze = make_open_maze(5, 5)

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(maze),
        ghost_positions=set(),
    )

    assert (2, 2) not in pacgums


def test_pacgum_factory_excludes_reserved_position() -> None:
    """Never place collectibles on reserved maze cells."""
    maze = make_open_maze(
        5,
        5,
        reserved_positions=frozenset({(1, 1)}),
    )

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(maze),
        ghost_positions=set(),
    )

    assert (1, 1) not in pacgums


def test_pacgum_factory_excludes_ghost_positions() -> None:
    """Never place collectibles on ghost starting positions."""
    maze = make_open_maze(5, 5)

    ghost_positions = {
        (1, 1),
        (3, 1),
        (1, 3),
        (3, 3),
    }

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(maze),
        ghost_positions=ghost_positions,
    )

    assert not set(pacgums).intersection(ghost_positions)

    # 25 cells - player - ghosts - four super-pacgums.
    available_cells = 25 - 1 - 4 - 4
    expected_normal = round(available_cells * PACGUM_DENSITY)

    assert count_pacgums(
        pacgums, PacgumType.PACGUM
    ) == expected_normal


def test_pacgum_factory_is_deterministic_for_same_seed() -> None:
    """Produce identical collectible positions for the same seed."""
    maze = make_open_maze(
        5,
        5,
        reserved_positions=frozenset({(1, 1)}),
    )

    reachable_positions = all_positions(maze)

    pacgums_a = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=reachable_positions,
        ghost_positions=set(),
    )

    pacgums_b = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=reachable_positions,
        ghost_positions=set(),
    )

    # Separate calls create separate Pygame surfaces.
    # We compare positions and types, not surface identities.
    placements_a = {
        position: pacgum_type
        for position, (pacgum_type, _) in pacgums_a.items()
    }

    placements_b = {
        position: pacgum_type
        for position, (pacgum_type, _) in pacgums_b.items()
    }

    assert placements_a == placements_b


def test_super_pacgums_fall_back_to_reachable_corners() -> None:
    """Place four distinct super-pacgums near blocked corners."""
    maze = make_open_maze(7, 7)

    reachable_positions = {
        (2, 2),
        (3, 2),
        (4, 2),
        (2, 3),
        (3, 3),
        (4, 3),
        (2, 4),
        (3, 4),
        (4, 4),
    }

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(3, 3),
        reachable_positions=reachable_positions,
        ghost_positions=set(),
    )

    super_positions = {
        position
        for position, (pacgum_type, _) in pacgums.items()
        if pacgum_type == PacgumType.SUPER_PACGUM
    }

    assert super_positions == {
        (2, 2),
        (4, 2),
        (2, 4),
        (4, 4),
    }

    # Nine reachable cells, minus the player and four supers.
    assert count_pacgums(
        pacgums, PacgumType.PACGUM
    ) == round(4 * PACGUM_DENSITY)

    assert set(pacgums).issubset(reachable_positions)
    assert (3, 3) not in pacgums


def test_normal_pacgums_stay_in_reachable_region() -> None:
    """Never place normal pacgums outside the reachable region."""
    maze = make_open_maze(7, 7)

    reachable_positions = {
        (x, y)
        for y in range(2, 5)
        for x in range(2, 5)
    }

    pacgums = pacgum_factory(
        maze=maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(3, 3),
        reachable_positions=reachable_positions,
        ghost_positions=set(),
    )

    assert set(pacgums).issubset(reachable_positions)

    assert count_pacgums(
        pacgums, PacgumType.PACGUM
    ) == round(4 * PACGUM_DENSITY)

    assert count_pacgums(
        pacgums, PacgumType.SUPER_PACGUM
    ) == 4


def test_pacgum_factory_rejects_insufficient_space() -> None:
    """Reject regions without room for four super-pacgums."""
    maze = make_open_maze(5, 5)

    # Only three positions remain after excluding the player.
    reachable_positions = {
        (1, 1),
        (2, 1),
        (1, 2),
        (2, 2),
    }

    with pytest.raises(
        ValueError,
        match="Not enough reachable cells",
    ):
        pacgum_factory(
            maze=maze,
            seed=42,
            pacgum_limit=100,
            spawn_position=(2, 2),
            reachable_positions=reachable_positions,
            ghost_positions=set(),
        )


def test_pacgum_density_scales_with_maze_size() -> None:
    """Place proportionally more pacgums in larger open mazes."""
    small_maze = make_open_maze(5, 5)
    large_maze = make_open_maze(15, 15)

    small_pacgums = pacgum_factory(
        maze=small_maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(2, 2),
        reachable_positions=all_positions(small_maze),
        ghost_positions=set(),
    )

    large_pacgums = pacgum_factory(
        maze=large_maze,
        seed=42,
        pacgum_limit=100,
        spawn_position=(7, 7),
        reachable_positions=all_positions(large_maze),
        ghost_positions=set(),
    )

    small_normal = count_pacgums(
        small_pacgums, PacgumType.PACGUM
    )
    large_normal = count_pacgums(
        large_pacgums, PacgumType.PACGUM
    )

    assert small_normal == round(20 * PACGUM_DENSITY)
    assert large_normal == round(220 * PACGUM_DENSITY)
    assert large_normal > small_normal
