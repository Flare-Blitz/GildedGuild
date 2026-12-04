"""Tests for the Pygame interface logic."""

# Pygame's dynamic API is not fully recognized by Pylint.
# pylint: disable=no-member
# pylint: disable=protected-access

from types import SimpleNamespace

import pygame
import pytest

import machine_learning.pygame.pygame_game as pygame_game_module
from machine_learning.game_files.components import Action, ActionType, Card, Player
from machine_learning.pygame.pygame_game import (
    BotLobby,
    BotDemoStats,
    MoveSelection,
    PygameGame,
    create_lobby_players,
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


def test_game_over_message_remains_open_until_window_close(monkeypatch):
    """Keep the final result visible instead of exiting after one frame."""
    pygame_game = object.__new__(PygameGame)
    pygame_game.selection = MoveSelection(
        status_message="You win!", game_over=True
    )
    pygame_game.all_legal_actions = None
    pygame_game.clock = SimpleNamespace(tick=lambda _fps: None)
    displayed_messages = []
    pygame_game.display_board = lambda _demo_stats=None: displayed_messages.append(
        pygame_game.selection.status_message
    )
    event_batches = iter([
        [],
        [SimpleNamespace(type=pygame.QUIT)],
    ])
    monkeypatch.setattr(pygame.event, "get", lambda: next(event_batches))
    monkeypatch.setattr(pygame, "quit", lambda: None)

    pygame_game.run()

    assert displayed_messages == ["You win!", "You win!"]
    assert PygameGame._winner_message(Player("You", is_human=True)) == "You win!"
    assert PygameGame._winner_message(Player("Timmy", is_human=False)) == (
        "Timmy wins!"
    )


def test_bot_demo_updates_hud_and_waits_after_each_action(monkeypatch):
    """Keep playing new games and show cumulative wins between actions."""
    players = [Player(f"Bot {index}") for index in range(4)]
    restarted_scores = []

    class DemoGame:  # pylint: disable=too-few-public-methods
        """Minimal bot game for exercising the demo loop."""

        def __init__(self, game_players, target_score=15):
            self.board = SimpleNamespace(players=game_players)
            self.turn_count = 0
            restarted_scores.append(target_score)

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
    pygame_game.game = DemoGame(players, target_score=18)
    pygame_game.target_score = 18
    pygame_game.selection = MoveSelection()
    pygame_game.all_legal_actions = None
    displayed_states = []
    pygame_game.display_board = lambda stats=None: displayed_states.append(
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
    assert restarted_scores == [18, 18]
    assert delays == [25, 25, 25]


def test_bot_demo_stats_include_games_without_winners():
    """Count ties in the rate denominator without awarding a win."""
    stats = BotDemoStats()
    stats.record_result("Bot 1")
    stats.record_result(None)

    assert stats.games_played == 2
    assert stats.win_rate("Bot 1") == 50
    assert stats.win_rate("Bot 2") == 0


def test_lobby_builds_players_for_each_mode(monkeypatch):
    """Keep the selected bots and human/bot roles aligned with each mode."""
    monkeypatch.setattr(
        pygame_game_module.QNetworkPolicy,
        "from_file",
        lambda model_name: model_name,
    )

    play_players = create_lobby_players("play", ["Randy", "Timmy", "Timmy"])
    assert [player.name for player in play_players] == [
        "You", "Randy", "Timmy", "Timmy #2"
    ]
    assert [player.is_human for player in play_players] == [
        True, False, False, False
    ]
    assert play_players[1].policy is None
    assert play_players[2].policy == play_players[3].policy == "timmy_model"

    watch_players = create_lobby_players("watch", ["Johnny", "Steve"])
    assert [player.name for player in watch_players] == ["Johnny", "Steve"]
    assert all(not player.is_human for player in watch_players)
    assert [player.policy for player in watch_players] == [
        "johnny_model",
        "steve_model",
    ]


def test_lobby_rejects_invalid_counts_and_bot_names():
    """Reject selections outside the mode-specific ranges or bot list."""
    for mode, bots in (
        ("play", []),
        ("play", ["random", "Timmy", "Johnny", "Spike"]),
        ("watch", ["Randy"]),
        ("watch", ["Randy", "Timmy", "Johnny", "Spike", "Quentin"]),
    ):
        with pytest.raises(ValueError):
            create_lobby_players(mode, bots)

    with pytest.raises(ValueError):
        create_lobby_players("play", ["unknown"])

    repeated_bots = create_lobby_players("watch", ["Randy", "Randy"])
    assert [player.name for player in repeated_bots] == ["Randy", "Randy #2"]


def test_lobby_buttons_enforce_mode_specific_bot_counts(monkeypatch):
    """Enable lobby actions only for the corresponding bot-count range."""
    monkeypatch.setattr(pygame, "init", lambda: None)
    monkeypatch.setattr(pygame.display, "set_mode", lambda *_args: object())
    monkeypatch.setattr(pygame.display, "set_caption", lambda *_args: None)
    monkeypatch.setattr(pygame.font, "Font", lambda *_args: object())
    lobby = BotLobby()

    assert lobby.target_score == 15
    assert lobby._handle_click(BotLobby.PLAY_BUTTON.center) is None
    assert "Select 1-3 bots" in lobby.status_message
    lobby._handle_click(BotLobby.TARGET_SCORE_PLUS_BUTTON.center)
    assert lobby.target_score == 16
    lobby._handle_click(BotLobby.TARGET_SCORE_MINUS_BUTTON.center)
    assert lobby.target_score == 15
    lobby.target_score = 1
    lobby._handle_click(BotLobby.TARGET_SCORE_MINUS_BUTTON.center)
    assert lobby.target_score == 1

    row_center = BotLobby.ROW_RECTS[0].center
    lobby._handle_click(row_center)
    lobby._handle_click(BotLobby.ADD_RECTS[0].center)
    assert lobby.selected_bots == ["Randy", "Randy"]
    lobby._handle_click(BotLobby.REMOVE_RECTS[0].center)
    assert lobby.selected_bots == ["Randy"]

    assert lobby._handle_click(BotLobby.PLAY_BUTTON.center) == (
        "play",
        ["Randy"],
        1,
    )
    assert lobby._handle_click(BotLobby.WATCH_BUTTON.center) is None
    assert "Select 2-4 bots" in lobby.status_message

    lobby.selected_bots = ["Randy", "Timmy"]
    assert lobby._handle_click(BotLobby.WATCH_BUTTON.center) == (
        "watch",
        ["Randy", "Timmy"],
        1,
    )


def test_pygame_game_passes_target_score_to_game(monkeypatch):
    """Forward the lobby's selected winning score into the game engine."""
    received = {}

    class FakeGame:  # pylint: disable=too-few-public-methods
        """Capture game initialization without creating a real board."""

        def __init__(self, players, target_score=15):
            received["players"] = players
            received["target_score"] = target_score

    monkeypatch.setattr(pygame_game_module, "Game", FakeGame)
    monkeypatch.setattr(pygame, "init", lambda: None)
    monkeypatch.setattr(pygame.display, "set_mode", lambda *_args: object())
    monkeypatch.setattr(pygame.display, "set_caption", lambda *_args: None)
    monkeypatch.setattr(pygame.font, "Font", lambda *_args: object())

    players = [Player("You"), Player("Randy", is_human=False)]
    pygame_game = PygameGame(players, target_score=22)

    assert received == {"players": players, "target_score": 22}
    assert pygame_game.target_score == 22
