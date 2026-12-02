"""Tests for the game.py logic."""



# Random Action Generation

def test_all_actions_return_all_45_actions(game):
    # Arrange: Handled by conftest, initialize game

    # Act: Get all_actions
    all_actions = game.all_actions

    # Assert: all 45 actions are returned.
    assert len(all_actions) == 45
