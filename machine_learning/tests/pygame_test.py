"""Tests for the Pygame interface logic."""

# Pygame's dynamic API is not fully recognized by Pylint.
# pylint: disable=no-member
# pylint: disable=protected-access

from types import SimpleNamespace

import pygame

import machine_learning.pygame.pygame_game as pygame_game_module
from machine_learning.game_files.components import Action, ActionType, Card, Player
from machine_learning.pygame.pygame_game import (
    BotDemoStats,
    MoveSelection,
    PygameGame,
)


def test_selected_gems_follow_wubrg_order(game):
    """Keep arbitrary click order compatible with the engine's action order."""
    pygame_game = object.__new__(PygameGame)
    pygame_game.game = game
    pygame_game.all_legal_actions = game.get_all_legal_actions()
    pygame_game.selection = MoveSelection(mode="take_gems")

    for color in ("R", "W", "B"):
        pygame_game._add_selected_gem(color)

    assert pygame_game.selection.gems == ["W", "B", "R"]
    assert pygame_game._selected_action() == Action(
        ActionType.TAKE_GEMS, colors=("W", "B", "R")
    )


def test_hand_card_selection_can_buy_but_not_reserve(game):
    """Allow purchasing a reserved hand card while excluding reservation."""
    player = game.board.players[game.board.turn_player]
    player.hand.append(Card(level=1, color="W"))

    pygame_game = object.__new__(PygameGame)
    pygame_game.game = game
    pygame_game.all_legal_actions = game.get_all_legal_actions()
    pygame_game.selection = MoveSelection(mode="buy_card", hand_card=1)

    assert pygame_game._selected_action() == Action(
        ActionType.BUY_HAND_CARD, row=1
    )

    pygame_game.selection.mode = "reserve_card"
    assert pygame_game._selected_action() is None


def test_bot_demo_updates_hud_and_waits_after_each_action(monkeypatch):
    """Keep playing new games and show cumulative wins between actions."""
    players = [Player(f"Bot {index}") for index in range(4)]

    class DemoGame:  # pylint: disable=too-few-public-methods
        """Minimal bot game for exercising the demo loop."""

        def __init__(self, game_players):
            self.board = SimpleNamespace(players=game_players)
            self.turn_count = 0

        def take_turn(self):
            """Record a bot action and end each game after two turns."""
            assert all(not player.is_human for player in self.board.players)
            player = self.board.players[self.turn_count]
            player.last_action = Action(
                ActionType.TAKE_GEMS, colors=("W", "U", "B")
            )
            self.turn_count += 1
            return (player if self.turn_count == 2 else None), True

    monkeypatch.setattr(pygame_game_module, "Game", DemoGame)
    pygame_game = object.__new__(PygameGame)
    pygame_game.game = DemoGame(players)
    pygame_game.selection = MoveSelection()
    pygame_game.all_legal_actions = None
    displayed_states = []
    pygame_game.display_board = lambda stats: displayed_states.append(
        (
            pygame_game.game.turn_count,
            stats.games_played,
            stats.win_rate("Bot 1"),
        )
    )
    delays = []
    event_batches = iter([
        [], [], [], [SimpleNamespace(type=pygame.QUIT)],
    ])
    monkeypatch.setattr(pygame.event, "get", lambda: next(event_batches))
    monkeypatch.setattr(pygame.time, "delay", delays.append)
    monkeypatch.setattr(pygame, "quit", lambda: None)

    pygame_game.run_bot_demo()

    assert displayed_states == [
        (1, 0, 0.0),
        (2, 1, 100.0),
        (1, 1, 100.0),
    ]
    assert delays == [100, 100, 100]


def test_bot_demo_stats_include_games_without_winners():
    """Count ties in the rate denominator without awarding a win."""
    stats = BotDemoStats()
    stats.record_result("Bot 1")
    stats.record_result(None)

    assert stats.games_played == 2
    assert stats.win_rate("Bot 1") == 50
    assert stats.win_rate("Bot 2") == 0
