
"""Test level creation and automatic pacgum density."""

import pytest

from pacman.app.actions import CharSelectAction
from pacman.config.models import LevelConfig
from pacman.game.ghost_ai import calculate_distances
from pacman.game.level_factory import create_level, find_player_spawn
from pacman.game.pacgum import PacgumType
from pacman.game.pacgum_factory import PACGUM_DENSITY
from pacman.maze.maze import Maze
from pacman.maze.wall import Wall
from pacman.game.level import Level


def make_open_maze(
    width: int,
    height: int,
    reserved_positions: frozenset[tuple[int, int]] = frozenset(),
) -> Maze:
    """Create an open maze for player-spawn tests."""
    return Maze(
        maze_grid=[
            [Wall.NONE for _ in range(width)]
            for _ in range(height)
        ],
        reserved_positions=reserved_positions,
    )


def make_level_config() -> LevelConfig:
    """Create the standard configuration for level tests."""
    return LevelConfig(
        number=1,
        width=15,
        height=15,
    )


def create_test_level(seed: int = 42) -> Level:
    """Create a standard level with the selected player sprite."""
    return create_level(
        config=make_level_config(),
        seed=seed,
        time_limit=90,
        pacgum_count=42,
        player_sprite=CharSelectAction.MS_POWER_PELLET,
    )


def count_collectibles(
    pacgums: dict,
    collectible_type: PacgumType,
) -> int:
    """Count collectibles of a particular type."""
    return sum(
        kind == collectible_type
        for kind, _ in pacgums.values()
    )


def test_player_spawn_prefers_centre() -> None:
    """Choose the centre when it has enough reachable cells."""
    maze = make_open_maze(15, 15)

    spawn = find_player_spawn(
        maze,
        pacgum_count=42,
    )

    assert spawn == (7, 7)


def test_player_spawn_ignores_old_pacgum_count() -> None:
    """Allow smaller mazes regardless of the old requested count."""
    maze = make_open_maze(5, 5)

    spawn = find_player_spawn(
        maze,
        pacgum_count=1000,
    )

    assert spawn == (2, 2)


def test_player_spawn_avoids_reserved_cells() -> None:
    """Never place the player on a reserved position."""
    maze = make_open_maze(
        5,
        5,
        reserved_positions=frozenset({(2, 2)}),
    )

    spawn = find_player_spawn(
        maze,
        pacgum_count=42,
    )

    assert spawn != (2, 2)
    assert spawn not in maze.reserved_positions


def test_player_spawn_rejects_insufficient_space() -> None:
    """Reject regions without room for essential game objects."""
    maze = make_open_maze(
        3,
        3,
        reserved_positions=frozenset({
            (0, 0),
            (2, 0),
            (0, 2),
            (2, 2),
        }),
    )

    with pytest.raises(
        ValueError,
        match="Maze has no connected region large enough",
    ):
        find_player_spawn(
            maze,
            pacgum_count=42,
        )


def test_create_level_places_four_ghosts() -> None:
    """Create four ghosts with distinct reachable spawn positions."""
    level = create_test_level()

    ghost_positions = {
        ghost.spawn_position
        for ghost in level.ghosts
    }

    assert len(level.ghosts) == 4
    assert len(ghost_positions) == 4


def test_create_level_places_reachable_collectibles() -> None:
    """Keep all collectibles inside the player's reachable region."""
    level = create_test_level()

    spawn = level.player.spawn_position
    reachable = set(calculate_distances(level.maze, spawn))

    ghost_positions = {
        ghost.spawn_position
        for ghost in level.ghosts
    }

    assert set(level.pacgums).issubset(reachable)
    assert spawn not in level.pacgums
    assert not set(level.pacgums).intersection(ghost_positions)

    assert not (
        set(level.pacgums) & level.maze.reserved_positions
    )

    assert count_collectibles(
        level.pacgums,
        PacgumType.SUPER_PACGUM,
    ) == 4


def test_create_level_uses_automatic_density() -> None:
    """Calculate normal pacgums from available maze positions."""
    level = create_test_level()

    spawn = level.player.spawn_position
    reachable = set(calculate_distances(level.maze, spawn))

    ghost_positions = {
        ghost.spawn_position
        for ghost in level.ghosts
    }

    # Exclude reserved maze cells and starting positions.
    available_positions = (
        reachable
        - level.maze.reserved_positions
        - {spawn}
        - ghost_positions
    )

    # Four available positions become super-pacgum cells.
    normal_capacity = len(available_positions) - 4

    expected_normal = round(
        normal_capacity * PACGUM_DENSITY
    )

    actual_normal = count_collectibles(
        level.pacgums,
        PacgumType.PACGUM,
    )

    assert actual_normal == expected_normal
    assert len(level.pacgums) == actual_normal + 4


def test_create_level_respects_pacgum_ceiling() -> None:
    """Limit normal pacgums without changing super-pacgum placement."""
    config = make_level_config()

    small_request = create_level(
        config=config,
        seed=42,
        time_limit=90,
        pacgum_count=1,
        player_sprite=CharSelectAction.MS_POWER_PELLET,
    )

    large_request = create_level(
        config=config,
        seed=42,
        time_limit=90,
        pacgum_count=1000,
        player_sprite=CharSelectAction.MS_POWER_PELLET,
    )

    small_normal = {
        position
        for position, (kind, _) in small_request.pacgums.items()
        if kind == PacgumType.PACGUM
    }

    large_normal = {
        position
        for position, (kind, _) in large_request.pacgums.items()
        if kind == PacgumType.PACGUM
    }

    small_super = {
        position
        for position, (kind, _) in small_request.pacgums.items()
        if kind == PacgumType.SUPER_PACGUM
    }

    large_super = {
        position
        for position, (kind, _) in large_request.pacgums.items()
        if kind == PacgumType.SUPER_PACGUM
    }

    # The smaller ceiling limits the normal pacgums to one.
    assert len(small_normal) == 1

    # A generous ceiling allows density-based placement.
    assert len(large_normal) > len(small_normal)

    # The same maze seed keeps super-pacgum positions identical.
    assert small_super == large_super
    assert len(small_super) == 4


def test_create_level_is_deterministic() -> None:
    """Generate identical collectible positions with the same seed."""
    first = create_test_level(seed=42)
    second = create_test_level(seed=42)

    first_positions = {
        position: kind
        for position, (kind, _) in first.pacgums.items()
    }

    second_positions = {
        position: kind
        for position, (kind, _) in second.pacgums.items()
    }

    assert first_positions == second_positions
