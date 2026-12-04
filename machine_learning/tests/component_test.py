"""Test components.py functions."""

# pylint: disable=missing-function-docstring

from unittest.mock import Mock

import pytest

from machine_learning.agents.ml_policy import QNetworkPolicy
from machine_learning.game_files.components import (
    Action,
    ActionType,
    Card,
    Cost,
    Deck,
    GemPile,
    Player,
    Tile,
    TileDeck,
)

# Test Cost
def test_cost_defaults_to_zero_for_every_color():
    cost = Cost()

    assert cost.white == 0
    assert cost.blue == 0
    assert cost.black == 0
    assert cost.red == 0
    assert cost.green == 0

def test_cost_stores_provided_values():
    cost = Cost(white=1, blue=2, black=3, red=4, green=5)

    assert (cost.white, cost.blue, cost.black, cost.red, cost.green) == (
        1, 2, 3, 4, 5
    )

# Test Card
def test_card_defaults_to_empty_values():
    card = Card()

    assert (card.level, card.color, card.points) == (0, "", 0)
    assert (card.white, card.blue, card.black, card.red, card.green) == (
        0, 0, 0, 0, 0
    )


def test_card_stores_provided_values():
    card = Card(
        level=3,
        color="R",
        points=5,
        white=1,
        blue=2,
        black=3,
        red=4,
        green=5,
    )

    assert (card.level, card.color, card.points) == (3, "R", 5)
    assert (card.white, card.blue, card.black, card.red, card.green) == (
        1, 2, 3, 4, 5
    )


def test_card_render_shows_all_values():
    rendered = Card(
        level=3,
        color="R",
        points=5,
        white=1,
        blue=2,
        black=3,
        red=4,
        green=5,
    ).render()

    assert len(rendered) == 6
    assert "L3" in rendered[1]
    assert "5" in rendered[1]
    assert "\033[91m■\033[0m" in rendered[1]
    assert "\033[97m1W\033[0m" in rendered[3]
    assert "\033[94m2U\033[0m" in rendered[3]
    assert "\033[95m3B\033[0m" in rendered[3]
    assert "\033[91m4R\033[0m" in rendered[4]
    assert "\033[92m5G\033[0m" in rendered[4]


def test_card_render_works_with_no_values():
    rendered = Card().render()

    assert len(rendered) == 6
    assert rendered[0] == "┌──────────┐"
    assert rendered[-1] == "└──────────┘"
    assert "■" not in "\n".join(rendered)
    assert "\033[" not in "\n".join(rendered)

# Test Deck object

@pytest.mark.parametrize(
    ("level", "expected_total_cards"),
    [(1, 40), (2, 30), (3, 20)],
)
@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_deck_initializes_with_cards_of_selected_level(
    level, expected_total_cards
):
    deck = Deck(level)

    assert len(deck.field) == 4
    assert all(card is not None for card in deck.field)
    assert len(deck.cards) == expected_total_cards - 4
    assert all(card.level == level for card in deck.field)
    assert all(card.level == level for card in deck.cards)


def test_deck_replace_card_draws_from_remaining_deck(level_one_deck):
    deck = level_one_deck
    previous_card = deck.field[0]
    next_card = deck.cards[-1]
    starting_deck_size = len(deck.cards)

    deck.replace_card(0)

    assert deck.field[0] is next_card
    assert deck.field[0] is not previous_card
    assert len(deck.cards) == starting_deck_size - 1
    assert sum(card is not None for card in deck.field) == 4


def test_deck_replace_card_leaves_three_field_cards_when_deck_is_empty(
    level_one_deck,
):
    deck = level_one_deck
    deck.cards.clear()

    deck.replace_card(0)

    assert len(deck.field) == 4
    assert deck.field[0] is None
    assert sum(card is not None for card in deck.field) == 3


# Test Tile
def test_tile_rejects_non_integer_or_negative_points():
    for points, exception in (
        (-1, ValueError),
        (1.5, TypeError),
        ("3", TypeError),
        (True, TypeError),
    ):
        with pytest.raises(exception):
            Tile(points=points, cost=Cost())


def test_tile_rejects_non_cost_values():
    with pytest.raises(TypeError, match="cost must be a Cost"):
        Tile(points=3, cost={"white": 1})


@pytest.mark.parametrize(
    ("color", "value", "exception"),
    [
        (color, -1, ValueError)
        for color in ("white", "blue", "black", "red", "green")
    ]
    + [
        (color, value, TypeError)
        for color in ("white", "blue", "black", "red", "green")
        for value in (1.5, "1", True)
    ],
)
def test_tile_rejects_invalid_cost_values(color, value, exception):
    with pytest.raises(exception):
        Tile(points=3, cost=Cost(**{color: value}))


def test_tile_render_shows_points_and_all_requirements():
    rendered = Tile(
        points=3,
        cost=Cost(white=1, blue=2, black=3, red=4, green=5),
    ).render()

    assert len(rendered) == 4
    assert rendered[0] == "╔═════════╗"
    assert "3" in rendered[1]
    assert "\033[97m1\033[0m" in rendered[2]
    assert "\033[94m2\033[0m" in rendered[2]
    assert "\033[95m3\033[0m" in rendered[2]
    assert "\033[91m4\033[0m" in rendered[2]
    assert "\033[92m5\033[0m" in rendered[2]
    assert rendered[-1] == "╚═════════╝"


def test_tile_render_works_without_requirements():
    rendered = Tile(points=0, cost=Cost()).render()

    assert len(rendered) == 4
    assert rendered[0] == "╔═════════╗"
    assert "0" in rendered[1]
    assert "\033[" not in rendered[2]
    assert rendered[-1] == "╚═════════╝"


# Test TileDeck
@pytest.mark.parametrize("tile_count", [3, 4, 5])
@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_tile_deck_initializes_requested_number_of_tiles(tile_count):
    tile_deck = TileDeck(tile_count)

    assert len(tile_deck.tiles) == tile_count


@pytest.mark.parametrize("tile_count", [3, 4, 5])
@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_tile_deck_render_has_requested_number_of_tiles(tile_count):
    rendered = TileDeck(tile_count).render_row()

    assert len(rendered.splitlines()) == 4
    assert rendered.splitlines()[0].count("╔═════════╗") == tile_count


@pytest.mark.usefixtures("game_files_cwd", "deterministic_random")
def test_empty_tile_deck_renders_no_tiles():
    tile_deck = TileDeck(0)

    assert not tile_deck.tiles
    assert tile_deck.render_row() == ""


# Test GemPile
@pytest.mark.parametrize(
    ("player_count", "expected_colored_gems"),
    [(2, 4), (3, 5), (4, 7)],
)
def test_gem_pile_initializes_for_player_count(player_count, expected_colored_gems):
    gem_pile = GemPile(player_count)

    assert gem_pile.gems == {
        "W": expected_colored_gems,
        "U": expected_colored_gems,
        "B": expected_colored_gems,
        "R": expected_colored_gems,
        "G": expected_colored_gems,
        "Au": 5,
    }


def test_gem_pile_string_returns_current_gem_counts():
    gem_pile = GemPile(player_count=2)
    gem_pile.gems.update({"W": 1, "U": 2, "B": 3, "R": 4, "G": 5, "Au": 6})

    assert str(gem_pile) == (
        "Bank: \033[97m(W):1\033[0m  \033[94m(U):2\033[0m  "
        "\033[95m(B):3\033[0m  \033[91m(R):4\033[0m  "
        "\033[92m(G):5\033[0m  \033[93m(Au):6\033[0m"
    )


# Test Board display
def test_board_display_renders_sections_players_and_hands(board, capsys):
    current_player = board.players[board.turn_player]
    current_player.hand.append(
        Card(level=3, color="W", points=5, white=7)
    )
    board.players[(board.turn_player + 1) % board.player_count].hand.append(
        Card(level=1, color="B")
    )

    result = board.display()
    output = capsys.readouterr().out

    assert result is None
    for section in (
        "NOBLES",
        "BOARD",
        "Level 3:",
        "Level 2:",
        "Level 1:",
        "BANK",
        "PLAYERS",
        "CURRENT TURN HAND",
    ):
        assert section in output
    assert "P1: 0pts" in output
    assert "Hand levels: [L1]" in output
    assert "\033[97m7W\033[0m" in output


# Test Player
def _assert_player_game_state_is_default(player):
    assert player.hand == []
    assert player.points == 0
    assert player.tiles == []
    assert player.last_action is None
    assert player.gems == {
        "W": 0,
        "U": 0,
        "B": 0,
        "R": 0,
        "G": 0,
        "Au": 0,
    }
    assert player.cards == {
        "W": 0,
        "U": 0,
        "B": 0,
        "R": 0,
        "G": 0,
    }
    assert player.points_this_turn == 0


@pytest.mark.parametrize(
    ("name", "is_human", "has_policy"),
    [
        ("Human", True, False),
        ("Random bot", False, False),
        ("ML model", False, True),
    ],
)
def test_player_initialization_sets_default_game_state(name, is_human, has_policy):
    policy = QNetworkPolicy(Mock()) if has_policy else None

    player = Player(name=name, is_human=is_human, policy=policy)

    assert player.name == name
    assert player.is_human is is_human
    assert player.policy is policy
    _assert_player_game_state_is_default(player)


def test_player_ml_initialization_raises_when_model_is_missing(tmp_path):
    model_name = f"missing_{tmp_path.name}"

    with pytest.raises(FileNotFoundError, match="Model weights not found"):
        Player(
            name="ML model",
            is_human=False,
            policy=QNetworkPolicy.from_file(model_name),
        )


@pytest.mark.parametrize(
    ("name", "is_human", "has_policy"),
    [
        ("Human", True, False),
        ("Random bot", False, False),
        ("ML model", False, True),
    ],
)
def test_player_reset_restores_default_game_state(name, is_human, has_policy):
    policy = QNetworkPolicy(Mock()) if has_policy else None
    player = Player(name=name, is_human=is_human, policy=policy)
    player.hand.append(Card(level=1))
    player.points = 7
    player.tiles.append(Tile(points=3, cost=Cost()))
    player.gems.update({"W": 1, "Au": 2})
    player.cards["B"] = 1
    player.last_action = Action(ActionType.TAKE_GEMS, colors=("W", "W"))
    player.points_this_turn = 3

    player.reset()

    assert player.name == name
    assert player.is_human is is_human
    assert player.policy is policy
    _assert_player_game_state_is_default(player)


@pytest.mark.parametrize("card_count", [0, 1, 2, 3])
@pytest.mark.parametrize("is_current_player", [False, True])
def test_player_render_hand_for_zero_to_three_cards(card_count, is_current_player):
    player = Player()
    player.hand.extend(
        Card(level=level, color="W", points=level)
        for level in range(1, card_count + 1)
    )

    rendered = player.render_hand(is_current_player=is_current_player)

    if card_count == 0:
        assert rendered == "(empty)"
    elif not is_current_player:
        assert rendered == "[" + ", ".join(
            f"L{card.level}" for card in player.hand
        ) + "]"
    else:
        lines = rendered.splitlines()
        assert len(lines) == 6
        assert lines[0].count("┌──────────┐") == card_count
        assert lines[-1].count("└──────────┘") == card_count
        for level in range(1, card_count + 1):
            assert f"L{level}" in lines[1]



# Taking Gems

def test_take_two_gems(board):
    # Arrange: start with the deterministic bank and an empty current player's reserve.
    current_player = board.players[board.turn_player]
    starting_bank = board.gem_pile.gems["W"]

    # Act: take two gems of the same color.
    result = board.take_2_gems("W")

    # Assert: two gems move from the bank to the current player.
    assert result == (True, "")
    assert board.gem_pile.gems["W"] == starting_bank - 2
    assert current_player.gems["W"] == 2


def test_take_three_gems(board, take_gems_action):
    # Arrange: use the three different colors supplied by the action fixture.
    current_player = board.players[board.turn_player]
    starting_bank = {
        color: board.gem_pile.gems[color] for color in take_gems_action.colors
    }

    # Act: take one gem from each selected pile.
    result = board.take_3_gems(*take_gems_action.colors)

    # Assert: each selected pile loses one gem and the player gains one.
    assert result == (True, "")
    for color in take_gems_action.colors:
        assert board.gem_pile.gems[color] == starting_bank[color] - 1
        assert current_player.gems[color] == 1


def test_take_two_gems_fails_when_pile_has_fewer_than_four(board):
    # Arrange: reduce the selected pile below the four-gem requirement.
    current_player = board.players[board.turn_player]
    board.gem_pile.gems["W"] = 3
    starting_player_gems = current_player.gems["W"]

    # Act: try to take two gems from the smaller pile.
    result = board.take_2_gems("W")

    # Assert: the action fails and neither side changes.
    assert result == (False, "Selected pile has fewer than 4 gems")
    assert board.gem_pile.gems["W"] == 3
    assert current_player.gems["W"] == starting_player_gems


def test_take_three_gems_fails_when_a_pile_is_empty(board):
    # Arrange: empty one of the three selected piles.
    current_player = board.players[board.turn_player]
    board.gem_pile.gems["U"] = 0
    starting_gems = current_player.gems.copy()
    starting_bank = board.gem_pile.gems.copy()

    # Act: try to take gems including the empty pile.
    result = board.take_3_gems("W", "U", "G")

    # Assert: the action fails without changing the bank or player.
    assert result == (False, "Each selected pile must have at least one gem")
    assert board.gem_pile.gems == starting_bank
    assert current_player.gems == starting_gems

# Buying Cards


def test_buy_card_using_discounts(board, player_with_resources, card):
    # Arrange: the player's card discounts cover the card's colored costs.
    starting_gems = player_with_resources.gems.copy()
    starting_card_count = player_with_resources.cards[card.color]

    # Act: buy the card directly with the prepared player.
    result = board.buy_card(player_with_resources, card)

    # Assert: no gems are needed and the card discount increases.
    assert result == (True, "")
    assert player_with_resources.gems == starting_gems
    assert player_with_resources.cards[card.color] == starting_card_count + 1


def test_buy_card_using_gold(board, player, card):
    # Arrange: give the player enough gold to cover the card's full cost.
    player.gems["Au"] = 2
    starting_gold_in_bank = board.gem_pile.gems["Au"]

    # Act: buy the card without colored gems or discounts.
    result = board.buy_card(player, card)

    # Assert: gold pays the cost and is returned to the bank.
    assert result == (True, "")
    assert player.gems["Au"] == 0
    assert board.gem_pile.gems["Au"] == starting_gold_in_bank + 2
    assert player.cards[card.color] == 1


def test_buy_card_fails_when_player_cannot_afford_it(board, player, expensive_card):
    # Arrange: keep the player unable to pay for the expensive card.
    starting_gems = player.gems.copy()
    starting_cards = player.cards.copy()
    starting_bank = board.gem_pile.gems.copy()

    # Act: attempt the unaffordable purchase.
    result = board.buy_card(player, expensive_card)

    # Assert: the failure leaves every resource and card count unchanged.
    assert result == (False, "Cannot afford card")
    assert player.gems == starting_gems
    assert player.cards == starting_cards
    assert board.gem_pile.gems == starting_bank


def test_buy_board_card_replaces_field_card(board, player_with_resources, card):
    # Arrange: place an affordable card in the first level-one field slot.
    board.players[board.turn_player] = player_with_resources
    board.decks[0].field[0] = card

    # Act: buy the first card on level one.
    result = board.buy_board_card(level=1, row=1)

    # Assert: the purchase succeeds, the discount is added, and the field changes.
    assert result == (True, "")
    assert player_with_resources.cards[card.color] == 2
    assert board.decks[0].field[0] is not card


def _snapshot_player_state(player):
    return (
        player.hand.copy(),
        player.gems.copy(),
        player.cards.copy(),
        player.points,
        player.points_this_turn,
    )


@pytest.mark.parametrize(
    ("level", "row", "error"),
    [
        (0, 1, "Level must be 1, 2, or 3"),
        (4, 1, "Level must be 1, 2, or 3"),
        (1, 0, "Row must be 1, 2, 3, or 4"),
        (1, 5, "Row must be 1, 2, 3, or 4"),
    ],
)
def test_buy_board_card_rejects_invalid_level_or_row(board, level, row, error):
    player = board.players[board.turn_player]
    player_state = _snapshot_player_state(player)
    field_cards = [deck.field.copy() for deck in board.decks]
    deck_cards = [deck.cards.copy() for deck in board.decks]

    result = board.buy_board_card(level=level, row=row)

    assert result == (False, error)
    assert _snapshot_player_state(player) == player_state
    assert [deck.field for deck in board.decks] == field_cards
    assert [deck.cards for deck in board.decks] == deck_cards


def test_buy_board_card_rejects_empty_slot_without_changing_state(board):
    player = board.players[board.turn_player]
    board.decks[0].field[0] = None
    player_state = _snapshot_player_state(player)
    deck_cards = board.decks[0].cards.copy()

    result = board.buy_board_card(level=1, row=1)

    assert result == (False, "There is no card there")
    assert _snapshot_player_state(player) == player_state
    assert board.decks[0].field[0] is None
    assert board.decks[0].cards == deck_cards


def test_buy_board_card_rejects_unaffordable_card_without_changing_state(
    board, expensive_card
):
    player = board.players[board.turn_player]
    board.decks[0].field[0] = expensive_card
    player_state = _snapshot_player_state(player)
    deck_cards = board.decks[0].cards.copy()

    result = board.buy_board_card(level=1, row=1)

    assert result == (False, "Cannot afford card")
    assert _snapshot_player_state(player) == player_state
    assert board.decks[0].field[0] is expensive_card
    assert board.decks[0].cards == deck_cards


def test_buy_hand_card_removes_purchased_card(board, player_with_resources, card):
    # Arrange: give the current player an affordable card in hand.
    board.players[board.turn_player] = player_with_resources
    player_with_resources.hand.append(card)

    # Act: buy the first card in the player's hand.
    result = board.buy_hand_card(row=1)

    # Assert: the purchase succeeds and the card leaves the hand.
    assert result == (True, "")
    assert player_with_resources.cards[card.color] == 2
    assert player_with_resources.hand == []


@pytest.mark.parametrize(
    ("hand_count", "row"),
    [(0, 1), (1, 0), (1, 2), (3, 4)],
)
def test_buy_hand_card_rejects_invalid_row_without_changing_state(
    board, card, hand_count, row
):
    player = board.players[board.turn_player]
    player.hand.extend([card] * hand_count)
    player_state = _snapshot_player_state(player)

    result = board.buy_hand_card(row=row)

    assert result == (False, "Row must be 1, 2, or 3")
    assert _snapshot_player_state(player) == player_state


def test_buy_hand_card_rejects_unaffordable_card_without_changing_state(
    board, expensive_card
):
    player = board.players[board.turn_player]
    player.hand.append(expensive_card)
    player_state = _snapshot_player_state(player)

    result = board.buy_hand_card(row=1)

    assert result == (False, "Cannot afford card")
    assert _snapshot_player_state(player) == player_state


# Reserving Cards


def test_reserve_board_card_awards_gold(board, card):
    # Arrange: put a known card in the first level-one field slot.
    current_player = board.players[board.turn_player]
    board.decks[0].field[0] = card
    starting_gold = board.gem_pile.gems["Au"]

    # Act: reserve the first card on level one.
    result = board.reserve_card(level=1, row=1)

    # Assert: the card enters the hand, the field is replaced, and gold transfers.
    assert result == (True, "")
    assert current_player.hand == [card]
    assert board.decks[0].field[0] is not card
    assert current_player.gems["Au"] == 1
    assert board.gem_pile.gems["Au"] == starting_gold - 1


def test_reserve_top_deck_card(board):
    # Arrange: record the card that will be popped from the level-one deck.
    current_player = board.players[board.turn_player]
    deck = board.decks[0]
    top_card = deck.cards[-1]
    starting_deck_size = len(deck.cards)

    # Act: reserve the top card by using row zero.
    result = board.reserve_card(level=1, row=0)

    # Assert: the top card moves to the hand and leaves the deck.
    assert result == (True, "")
    assert current_player.hand == [top_card]
    assert len(deck.cards) == starting_deck_size - 1


def test_reserve_card_fails_when_hand_is_full(board, card):
    # Arrange: fill the current player's hand to the three-card limit.
    current_player = board.players[board.turn_player]
    current_player.hand.extend([card, card, card])
    starting_gold = board.gem_pile.gems["Au"]

    # Act: attempt to reserve another board card.
    result = board.reserve_card(level=1, row=1)

    # Assert: the reservation fails before changing the hand or gold.
    assert result == (False, "You already have 3 cards in hand")
    assert len(current_player.hand) == 3
    assert board.gem_pile.gems["Au"] == starting_gold


def test_reserve_card_fails_for_empty_board_slot(board):
    # Arrange: remove the card from the requested field slot.
    current_player = board.players[board.turn_player]
    board.decks[0].field[0] = None

    # Act: attempt to reserve the empty slot.
    result = board.reserve_card(level=1, row=1)

    # Assert: the action reports the empty slot and leaves the hand empty.
    assert result == (False, "There is no card there")
    assert current_player.hand == []


@pytest.mark.parametrize(
    ("level", "row", "error"),
    [
        (0, 1, "Level must be 1, 2, or 3"),
        (4, 1, "Level must be 1, 2, or 3"),
        (1, -1, "Row must be 0, 1, 2, 3, or 4"),
        (1, 5, "Row must be 0, 1, 2, 3, or 4"),
    ],
)
def test_reserve_card_rejects_invalid_level_or_row(board, level, row, error):
    player = board.players[board.turn_player]
    player_state = _snapshot_player_state(player)
    field_cards = [deck.field.copy() for deck in board.decks]
    deck_cards = [deck.cards.copy() for deck in board.decks]
    starting_bank = board.gem_pile.gems.copy()

    result = board.reserve_card(level=level, row=row)

    assert result == (False, error)
    assert _snapshot_player_state(player) == player_state
    assert [deck.field for deck in board.decks] == field_cards
    assert [deck.cards for deck in board.decks] == deck_cards
    assert board.gem_pile.gems == starting_bank


def test_reserve_card_rejects_empty_deck_without_changing_state(board):
    player = board.players[board.turn_player]
    deck = board.decks[0]
    deck.cards.clear()
    player_state = _snapshot_player_state(player)
    field_cards = deck.field.copy()
    starting_bank = board.gem_pile.gems.copy()

    result = board.reserve_card(level=1, row=0)

    assert result == (False, "Deck is empty")
    assert _snapshot_player_state(player) == player_state
    assert deck.field == field_cards
    assert deck.cards == []
    assert board.gem_pile.gems == starting_bank
