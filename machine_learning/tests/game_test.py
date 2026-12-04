"""Tests for the game.py logic."""

from unittest.mock import Mock

import pytest

from machine_learning.game_files.components import Action, ActionType, Player
from machine_learning.game_files.game import Game

# pylint: disable=missing-function-docstring
# pylint: disable=protected-access

# Random Action Generation

def test_all_actions_return_all_45_actions(game):
    # Arrange: Handled by conftest, initialize game

    # Act: Get all_actions
    all_actions = game.all_actions

    # Assert: all 45 actions are returned.
    assert len(all_actions) == 45


@pytest.mark.parametrize(
    ("player_count", "gems_per_color"),
    [(2, 4), (3, 5), (4, 7)],
)
@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_game_initializes_board_for_supported_player_counts(
    player_count,
    gems_per_color,
):
    players = [Player(name=f"Player {i + 1}") for i in range(player_count)]

    game = Game(players)

    assert game.board.players == players
    assert game.board.player_count == player_count
    assert game.board.starting_player == 0
    assert game.board.turn_player == 0
    assert len(game.board.tiles.tiles) == player_count + 1
    assert game.board.gem_pile.gems == {
        "W": gems_per_color,
        "U": gems_per_color,
        "B": gems_per_color,
        "R": gems_per_color,
        "G": gems_per_color,
        "Au": 5,
    }
    assert len(game.board.decks) == 3
    assert all(len(deck.field) == 4 for deck in game.board.decks)
    assert len(game.all_actions) == 45


@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_game_uses_custom_target_score_for_victory():
    players = [Player("Player 1"), Player("Player 2")]
    game = Game(players, target_score=7)
    players[0].points = 7

    assert game.board.target_score == 7
    assert game.board.check_victory() is players[0]


# Game Loop

def test_play_returns_winner_without_taking_another_turn(game, monkeypatch):
    winner = game.board.players[0]
    take_turn = Mock(return_value=(winner, True))
    monkeypatch.setattr(game, "take_turn", take_turn)

    result = game.play()

    assert result is winner
    take_turn.assert_called_once_with()


def test_play_returns_none_when_all_players_skip_and_game_ends_in_draw(
    game,
    monkeypatch,
):
    take_action = Mock(return_value=False)
    monkeypatch.setattr(game, "take_action", take_action)
    monkeypatch.setattr(game.board, "check_nobles", Mock())
    monkeypatch.setattr(game.board, "check_victory", Mock(return_value=None))

    result = game.play()

    assert result is None
    assert take_action.call_count == len(game.board.players)
    assert game.board.turn_player == game.board.starting_player


def test_play_resets_skipped_turn_count_after_a_successful_turn(
    game,
    monkeypatch,
):
    take_turn = Mock(
        side_effect=[
            (None, False),
            (None, False),
            (None, True),
            (None, False),
            (None, False),
            (None, False),
            (None, False),
        ]
    )
    monkeypatch.setattr(game, "take_turn", take_turn)

    result = game.play()

    assert result is None
    assert take_turn.call_count == 7


# Training Game Flow

def test_training_game_resets_existing_players_and_returns_winner(
    game,
    monkeypatch,
    card,
    tile,
):
    players = [Player(name=f"Player {i + 1}", is_human=False) for i in range(2)]
    for player in players:
        player.hand.append(card)
        player.points = 8
        player.tiles.append(tile)
        player.gems["W"] = 4
        player.cards["U"] = 3
        player.points_this_turn = 2
    winner = players[0]
    play_training_round = Mock(return_value=(winner, False))
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    result = game.training_game(players)

    assert result is winner
    assert game.board.players == players
    assert game.board.player_count == 2
    play_training_round.assert_called_once_with()
    for player in players:
        assert player.hand == []
        assert player.points == 0
        assert player.tiles == []
        assert player.gems == {
            "W": 0,
            "U": 0,
            "B": 0,
            "R": 0,
            "G": 0,
            "Au": 0,
        }
        assert player.cards == {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0}
        assert player.points_this_turn == 0
        assert player.is_human is False


def test_play_training_round_returns_none_when_agent_is_already_up(
    game,
    monkeypatch,
):
    take_turn = Mock()
    monkeypatch.setattr(game, "take_turn", take_turn)

    result = game.play_training_round()

    assert result == (None, True)
    take_turn.assert_not_called()


@pytest.mark.parametrize(
    ("valid_moves", "all_turns_skipped"),
    [
        ((False, False, False), True),
        ((False, True, False), False),
    ],
)
def test_play_training_round_returns_none_after_opponents_finish(
    game,
    monkeypatch,
    valid_moves,
    all_turns_skipped,
):
    game.board.turn_player = 1
    moves = iter(valid_moves)

    def take_turn():
        valid_move = next(moves)
        game.board.advance_turn_player()
        return None, valid_move

    take_turn_mock = Mock(side_effect=take_turn)
    monkeypatch.setattr(game, "take_turn", take_turn_mock)

    result = game.play_training_round()

    assert result == (None, all_turns_skipped)
    assert take_turn_mock.call_count == len(game.board.players) - 1
    assert game.board.turn_player == 0


@pytest.mark.parametrize(
    ("first_move_valid", "all_turns_skipped"),
    [(False, True), (True, False)],
)
def test_play_training_round_returns_winner_and_skip_status(
    game,
    monkeypatch,
    first_move_valid,
    all_turns_skipped,
):
    game.board.turn_player = 1
    winner = game.board.players[2]
    turn_results = iter([(None, first_move_valid), (winner, False)])

    def take_turn():
        result = next(turn_results)
        if result[0] is None:
            game.board.advance_turn_player()
        return result

    take_turn_mock = Mock(side_effect=take_turn)
    monkeypatch.setattr(game, "take_turn", take_turn_mock)

    result = game.play_training_round()

    assert result == (winner, all_turns_skipped)
    assert take_turn_mock.call_count == 2


# Action Selection

def test_take_action_uses_human_handler(game, monkeypatch):
    game.board.players[game.board.turn_player].is_human = True
    take_human_action = Mock(return_value=True)
    monkeypatch.setattr(game, "take_human_action", take_human_action)

    result = game.take_action()

    assert result is True
    take_human_action.assert_called_once_with()


def test_take_action_uses_policy_handler_and_passes_policy(game, monkeypatch):
    player = game.board.players[game.board.turn_player]
    player.is_human = False
    player.policy = object()
    take_policy_action = Mock(return_value=False)
    monkeypatch.setattr(game, "take_policy_action", take_policy_action)

    result = game.take_action()

    assert result is False
    take_policy_action.assert_called_once_with(player.policy)


def test_take_action_uses_random_handler_for_unconfigured_bot(game, monkeypatch):
    player = game.board.players[game.board.turn_player]
    player.is_human = False
    player.policy = None
    take_random_action = Mock(return_value=True)
    monkeypatch.setattr(game, "take_random_action", take_random_action)

    result = game.take_action()

    assert result is True
    take_random_action.assert_called_once_with()


def test_take_policy_action_tries_ranked_actions_until_one_is_valid(
    game,
    monkeypatch,
):
    policy = Mock()
    policy.rank_actions.return_value = [0, 1]
    process_action = Mock(side_effect=[(False, "Invalid"), (True, "")])
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_policy_action(policy)

    assert result is True
    policy.rank_actions.assert_called_once_with(game.board)
    assert [call.args[0] for call in process_action.call_args_list] == [
        game.all_actions[0],
        game.all_actions[1],
    ]


def test_take_policy_action_returns_false_when_all_ranked_actions_are_invalid(
    game,
    monkeypatch,
):
    policy = Mock()
    policy.rank_actions.return_value = [0, 1]
    process_action = Mock(return_value=(False, "Invalid"))
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_policy_action(policy)

    assert result is False
    assert process_action.call_count == 2


def test_take_human_action_displays_board_and_accepts_valid_action(
    game,
    monkeypatch,
    take_gems_action,
    capsys,
):
    display = Mock()
    process_action = Mock(return_value=(True, ""))
    monkeypatch.setattr(game.board, "display", display)
    monkeypatch.setattr(game, "get_human_input", Mock(return_value=take_gems_action))
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_human_action()

    assert result is True
    display.assert_called_once_with()
    process_action.assert_called_once_with(take_gems_action)
    assert "ERROR:" not in capsys.readouterr().out


def test_take_human_action_displays_error_and_retries_after_invalid_action(
    game,
    monkeypatch,
    take_gems_action,
    capsys,
):
    invalid_action = Action(action_type=ActionType.TAKE_GEMS, colors=("W", "U"))
    get_human_input = Mock(side_effect=[invalid_action, take_gems_action])
    display = Mock()
    process_action = Mock(side_effect=[(False, "Invalid action"), (True, "")])
    monkeypatch.setattr(game.board, "display", display)
    monkeypatch.setattr(game, "get_human_input", get_human_input)
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_human_action()

    assert result is True
    assert display.call_count == 2
    assert get_human_input.call_count == 2
    assert [call.args[0] for call in process_action.call_args_list] == [
        invalid_action,
        take_gems_action,
    ]
    assert "ERROR: Invalid action" in capsys.readouterr().out


def test_take_random_action_tries_random_actions_until_one_is_valid(
    game,
    monkeypatch,
):
    actions = [game.all_actions[0], game.all_actions[1]]
    sample = Mock(return_value=actions)
    process_action = Mock(side_effect=[(False, "Invalid"), (True, "")])
    monkeypatch.setattr("machine_learning.game_files.game.random.sample", sample)
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_random_action()

    assert result is True
    sample.assert_called_once_with(game.all_actions, len(game.all_actions))
    assert [call.args[0] for call in process_action.call_args_list] == [
        actions[0],
        actions[1],
    ]


def test_take_random_action_returns_false_when_all_actions_are_invalid(
    game,
    monkeypatch,
):
    sample = Mock(return_value=game.all_actions)
    process_action = Mock(return_value=(False, "Invalid"))
    monkeypatch.setattr("machine_learning.game_files.game.random.sample", sample)
    monkeypatch.setattr(game, "process_action", process_action)

    result = game.take_random_action()

    assert result is False
    assert process_action.call_count == len(game.all_actions)


def test_take_agent_action_uses_indexed_move_and_returns_opponent_winner(
    game,
    monkeypatch,
):
    move_index = 7
    winner = game.board.players[1]
    take_turn = Mock(return_value=(None, True))
    play_training_round = Mock(return_value=(winner, False))
    monkeypatch.setattr(game, "take_turn", take_turn)
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    result = game.take_agent_action(move_index)

    assert result == (winner, True)
    take_turn.assert_called_once_with(game.all_actions[move_index])
    play_training_round.assert_called_once_with()


def test_take_agent_action_returns_immediately_for_invalid_indexed_move(
    game,
    monkeypatch,
):
    take_turn = Mock(return_value=(None, False))
    play_training_round = Mock()
    monkeypatch.setattr(game, "take_turn", take_turn)
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    result = game.take_agent_action(0)

    assert result == (None, False)
    take_turn.assert_called_once_with(game.all_actions[0])
    play_training_round.assert_not_called()


def test_take_agent_action_returns_nobody_when_no_move_and_all_skip(
    game,
    monkeypatch,
):
    take_turn = Mock(return_value=(None, True))
    play_training_round = Mock(return_value=(None, True))
    monkeypatch.setattr(game, "take_turn", take_turn)
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    winner, valid_move = game.take_agent_action(None)

    assert winner.name == "Nobody"
    assert valid_move is True
    take_turn.assert_called_once_with()
    play_training_round.assert_called_once_with()


def test_take_agent_action_returns_opponent_winner_when_no_move_is_selected(
    game,
    monkeypatch,
):
    winner = game.board.players[1]
    take_turn = Mock(return_value=(None, False))
    play_training_round = Mock(return_value=(winner, False))
    monkeypatch.setattr(game, "take_turn", take_turn)
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    result = game.take_agent_action(None)

    assert result == (winner, False)
    take_turn.assert_called_once_with()
    play_training_round.assert_called_once_with()


def test_take_agent_action_does_not_play_opponents_after_agent_wins(
    game,
    monkeypatch,
):
    winner = game.board.players[game.board.turn_player]
    take_turn = Mock(return_value=(winner, True))
    play_training_round = Mock()
    monkeypatch.setattr(game, "take_turn", take_turn)
    monkeypatch.setattr(game, "play_training_round", play_training_round)

    result = game.take_agent_action(None)

    assert result == (winner, True)
    take_turn.assert_called_once_with()
    play_training_round.assert_not_called()


def test_get_human_input_parses_all_45_generated_actions(game, monkeypatch):
    choices = []
    for action in game.all_actions:
        if action.action_type is ActionType.TAKE_GEMS:
            choices.append(" ".join(action.colors))
        elif action.action_type is ActionType.BUY_BOARD_CARD:
            choices.append(f"P L{action.level} {action.row}")
        elif action.action_type is ActionType.BUY_HAND_CARD:
            choices.append(f"P H {action.row}")
        elif action.action_type is ActionType.RESERVE_CARD:
            choices.append(f"E L{action.level} {action.row}")
        else:
            pytest.fail(f"Unexpected action type: {action.action_type}")

    responses = iter(choices)
    monkeypatch.setattr("builtins.input", lambda _prompt: next(responses))

    parsed_actions = [game.get_human_input() for _ in game.all_actions]

    assert len(choices) == 45
    assert parsed_actions == list(game.all_actions)


# Action Processing

@pytest.mark.parametrize(
    ("colors", "board_method", "expected_args"),
    [
        (("R", "R"), "take_2_gems", ("R",)),
        (("W", "U", "G"), "take_3_gems", ("W", "U", "G")),
    ],
)
def test_process_take_gems_delegates_valid_selection(
    game,
    monkeypatch,
    colors,
    board_method,
    expected_args,
):
    take_gems = Mock(return_value=(True, ""))
    monkeypatch.setattr(game.board, board_method, take_gems)
    action = Action(action_type=ActionType.TAKE_GEMS, colors=colors)

    result = game._process_take_gems(action)

    assert result == (True, "")
    take_gems.assert_called_once_with(*expected_args)


@pytest.mark.parametrize(
    ("colors", "expected_message"),
    [
        (("W", "U"), "Taking 2 gems must be the same color"),
        (("W", "W", "G"), "When taking 3 gems, they must all be different"),
        (("W", "X", "G"), "When taking 3 gems, they must all be different"),
        ((), "Can only take 2 or 3 gems"),
        (("W",), "Can only take 2 or 3 gems"),
        (("W", "U", "B", "R"), "Can only take 2 or 3 gems"),
    ],
)
def test_process_take_gems_rejects_invalid_selection(
    game,
    monkeypatch,
    colors,
    expected_message,
):
    take_2_gems = Mock()
    take_3_gems = Mock()
    monkeypatch.setattr(game.board, "take_2_gems", take_2_gems)
    monkeypatch.setattr(game.board, "take_3_gems", take_3_gems)
    action = Action(action_type=ActionType.TAKE_GEMS, colors=colors)

    result = game._process_take_gems(action)

    assert result == (False, expected_message)
    take_2_gems.assert_not_called()
    take_3_gems.assert_not_called()


@pytest.mark.parametrize(
    ("colors", "board_method", "expected_args"),
    [
        (("R", "R"), "take_2_gems", ("R",)),
        (("W", "U", "G"), "take_3_gems", ("W", "U", "G")),
    ],
)
def test_process_take_gems_returns_board_rejection(
    game,
    monkeypatch,
    colors,
    board_method,
    expected_args,
):
    take_gems = Mock(return_value=(False, "Gems are unavailable"))
    monkeypatch.setattr(game.board, board_method, take_gems)

    result = game._process_take_gems(
        Action(action_type=ActionType.TAKE_GEMS, colors=colors)
    )

    assert result == (False, "Gems are unavailable")
    take_gems.assert_called_once_with(*expected_args)


@pytest.mark.parametrize(
    ("level", "row"),
    [(None, 1), (1, None), (None, None)],
)
def test_process_buy_board_card_rejects_missing_parameters(
    game,
    monkeypatch,
    level,
    row,
):
    buy_board_card = Mock()
    monkeypatch.setattr(game.board, "buy_board_card", buy_board_card)
    action = Action(
        action_type=ActionType.BUY_BOARD_CARD,
        level=level,
        row=row,
    )

    result = game._process_buy_board_card(action)

    assert result == (
        False,
        "Level and row must be specified for buying a board card",
    )
    buy_board_card.assert_not_called()


@pytest.mark.parametrize(
    "board_result",
    [(True, ""), (False, "Cannot afford card")],
)
def test_process_buy_board_card_delegates_and_returns_board_result(
    game,
    monkeypatch,
    board_result,
):
    buy_board_card = Mock(return_value=board_result)
    monkeypatch.setattr(game.board, "buy_board_card", buy_board_card)
    action = Action(action_type=ActionType.BUY_BOARD_CARD, level=2, row=3)

    result = game._process_buy_board_card(action)

    assert result == board_result
    buy_board_card.assert_called_once_with(2, 3)


def test_process_buy_hand_card_rejects_missing_row(game, monkeypatch):
    buy_hand_card = Mock()
    monkeypatch.setattr(game.board, "buy_hand_card", buy_hand_card)

    result = game._process_buy_hand_card(
        Action(action_type=ActionType.BUY_HAND_CARD)
    )

    assert result == (False, "Row must be specified for buying a hand card")
    buy_hand_card.assert_not_called()


@pytest.mark.parametrize(
    "board_result",
    [(True, ""), (False, "Cannot afford card")],
)
def test_process_buy_hand_card_delegates_and_returns_board_result(
    game,
    monkeypatch,
    board_result,
):
    buy_hand_card = Mock(return_value=board_result)
    monkeypatch.setattr(game.board, "buy_hand_card", buy_hand_card)
    action = Action(action_type=ActionType.BUY_HAND_CARD, row=2)

    result = game._process_buy_hand_card(action)

    assert result == board_result
    buy_hand_card.assert_called_once_with(2)


@pytest.mark.parametrize(
    ("level", "row"),
    [(None, 1), (1, None), (None, None)],
)
def test_process_reserve_card_rejects_missing_parameters(
    game,
    monkeypatch,
    level,
    row,
):
    reserve_card = Mock()
    monkeypatch.setattr(game.board, "reserve_card", reserve_card)
    action = Action(
        action_type=ActionType.RESERVE_CARD,
        level=level,
        row=row,
    )

    result = game._process_reserve_card(action)

    assert result == (
        False,
        "Level and row must be specified for reserving a card",
    )
    reserve_card.assert_not_called()


@pytest.mark.parametrize(
    "board_result",
    [(True, ""), (False, "No card there")],
)
def test_process_reserve_card_delegates_and_returns_board_result(
    game,
    monkeypatch,
    board_result,
):
    reserve_card = Mock(return_value=board_result)
    monkeypatch.setattr(game.board, "reserve_card", reserve_card)
    action = Action(action_type=ActionType.RESERVE_CARD, level=3, row=0)

    result = game._process_reserve_card(action)

    assert result == board_result
    reserve_card.assert_called_once_with(3, 0)


@pytest.mark.parametrize(
    ("action", "handler_name"),
    [
        (
            Action(action_type=ActionType.TAKE_GEMS, colors=("W", "U", "G")),
            "_process_take_gems",
        ),
        (
            Action(action_type=ActionType.BUY_BOARD_CARD, level=2, row=3),
            "_process_buy_board_card",
        ),
        (
            Action(action_type=ActionType.BUY_HAND_CARD, row=2),
            "_process_buy_hand_card",
        ),
        (
            Action(action_type=ActionType.RESERVE_CARD, level=3, row=0),
            "_process_reserve_card",
        ),
    ],
)
def test_process_action_dispatches_each_supported_type(
    game,
    monkeypatch,
    action,
    handler_name,
):
    handler = Mock(return_value=(True, ""))
    monkeypatch.setattr(game, handler_name, handler)

    result = game.process_action(action)

    assert result == (True, "")
    handler.assert_called_once_with(action)


def test_process_action_rejects_empty_action(game):
    assert game.process_action(None) == (False, "Action cannot be empty")


def test_process_action_rejects_unknown_action_type(game):
    action = Mock(action_type="unknown")

    assert game.process_action(action) == (False, "Unknown action type")


def test_process_action_stores_last_successful_action(game):
    player = game.board.players[game.board.turn_player]
    action = Action(ActionType.TAKE_GEMS, colors=("W", "U", "B"))
    invalid_action = Action(ActionType.TAKE_GEMS, colors=("W", "W", "B"))

    assert game.process_action(action) == (True, "")
    assert player.last_action == action
    assert game.process_action(invalid_action)[0] is False
    assert player.last_action == action


# Single Turn

def test_take_turn_resets_points_processes_action_and_advances(
    game,
    monkeypatch,
    take_gems_action,
):
    player = game.board.players[game.board.turn_player]
    player.points_this_turn = 3
    process_action = Mock(return_value=(True, ""))
    check_nobles = Mock()
    check_victory = Mock(return_value=None)
    monkeypatch.setattr(game, "process_action", process_action)
    monkeypatch.setattr(game.board, "check_nobles", check_nobles)
    monkeypatch.setattr(game.board, "check_victory", check_victory)

    result = game.take_turn(take_gems_action)

    assert result == (None, True)
    assert player.points_this_turn == 0
    process_action.assert_called_once_with(take_gems_action)
    check_nobles.assert_called_once_with()
    check_victory.assert_called_once_with()
    assert game.board.turn_player == 1


def test_take_turn_returns_early_for_invalid_action(game, monkeypatch):
    action = Action(action_type=ActionType.TAKE_GEMS, colors=("W", "U"))
    process_action = Mock(return_value=(False, "Invalid action"))
    check_nobles = Mock()
    check_victory = Mock()
    monkeypatch.setattr(game, "process_action", process_action)
    monkeypatch.setattr(game.board, "check_nobles", check_nobles)
    monkeypatch.setattr(game.board, "check_victory", check_victory)

    result = game.take_turn(action)

    assert result == (None, False)
    assert game.board.turn_player == 0
    check_nobles.assert_not_called()
    check_victory.assert_not_called()


def test_take_turn_uses_automatic_action_when_no_action_is_provided(
    game,
    monkeypatch,
):
    take_action = Mock(return_value=True)
    check_nobles = Mock()
    check_victory = Mock(return_value=None)
    monkeypatch.setattr(game, "take_action", take_action)
    monkeypatch.setattr(game.board, "check_nobles", check_nobles)
    monkeypatch.setattr(game.board, "check_victory", check_victory)

    result = game.take_turn()

    assert result == (None, True)
    take_action.assert_called_once_with()
    check_nobles.assert_called_once_with()
    check_victory.assert_called_once_with()
    assert game.board.turn_player == 1


def test_take_turn_checks_game_end_and_advances_after_skipped_action(
    game,
    monkeypatch,
):
    take_action = Mock(return_value=False)
    check_nobles = Mock()
    check_victory = Mock(return_value=None)
    monkeypatch.setattr(game, "take_action", take_action)
    monkeypatch.setattr(game.board, "check_nobles", check_nobles)
    monkeypatch.setattr(game.board, "check_victory", check_victory)

    result = game.take_turn()

    assert result == (None, False)
    take_action.assert_called_once_with()
    check_nobles.assert_called_once_with()
    check_victory.assert_called_once_with()
    assert game.board.turn_player == 1


def test_take_turn_returns_winner_without_advancing(game, monkeypatch):
    winner = game.board.players[game.board.turn_player]
    monkeypatch.setattr(game, "process_action", Mock(return_value=(True, "")))
    monkeypatch.setattr(game.board, "check_nobles", Mock())
    monkeypatch.setattr(game.board, "check_victory", Mock(return_value=winner))

    result = game.take_turn(Action(action_type=ActionType.TAKE_GEMS, colors=("W", "W")))

    assert result == (winner, True)
    assert game.board.turn_player == 0
