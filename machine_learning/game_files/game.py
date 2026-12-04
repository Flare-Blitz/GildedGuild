"""
This module contains a gymnasium for simulating the game Gilded Guild.
It contains classes for every object used in the game, including cards, tiles, 
players, and the board itself.
"""
import random
from machine_learning.game_files.components import(
    ActionType,
    Action,
    Card,
    Player,
    Board
)


class Game:
    """Represents the overall game, managing the game state.
    It takes and processes user actions"""
    def __init__(self, players: list[Player], target_score: int = 15):
        self.board = Board(players, target_score)
        self.all_actions = self._generate_all_actions()

    def play(self):
        """
        This function runs the main game loop, alternating turns between players
        until a player wins. It handles action-taking and victory checking.
        """
        players_skipped = 0
        while True:
            winner, success = self.take_turn()
            if winner:
                return winner

            if not success:
                players_skipped += 1
            else:
                players_skipped = 0
            if players_skipped == len(self.board.players):
                return None

    def take_turn(self, action: Action = None):
        """
        This function goes through a single turn of the game.
        Contains an optional action input, in case the user has
        already provided an action, such as when a model is being trained.
        Returns the winner of the game, or None if no player has won.
        Additionally, it returns a boolean indicating whether the action was 
        successfully performed.
        """

        success = True

        # Person is strating their turn, reset points earned this turn to 0
        self.board.players[self.board.turn_player].points_this_turn = 0

        # First, turn player takes an action
        if action:
            # If action is provided, process it
            success, _ = self.process_action(action)
            if not success:
                # Action was not valid, take a random action instead and return false.
                return None, False
        else:
            # Otherwise, let the player take an action
            success = self.take_action()

        # Second, check to see if turn player earned any noble tiles
        self.board.check_nobles()

        # Third, check to see if the game has been won
        winner = self.board.check_victory()
        if winner:
            return winner, success

        # Fourth, advance the turn player
        self.board.advance_turn_player()
        return None, success


    def training_game(self, players: list[Player]):
        """Runs a training game with the specified players.
        This is used to train the ML model, and it is expected that the
        first player in the list is the ML model."""

        self.board = Board(players)
        for player in self.board.players:
            player.reset()
        winner, _ =  self.play_training_round()
        return winner

    def play_training_round(self):
        """Plays a single round of the training game, until it is the agent's turn.
        This is used to train the ML model, and it is expected that the
        first player in the list is the ML model.

        Returns: The player who won, or none if no player has won.
        Additionally, returns a boolean indicating if all of the bots skipped their turns."""

        all_turns_skipped = True

        while self.board.turn_player != 0:
            winner, valid_move = self.take_turn()
            if valid_move:
                all_turns_skipped = False
            if winner:
                return winner, all_turns_skipped

        return None, all_turns_skipped

    def _generate_all_actions(self):
        """Generates a list of all possible actions in the game."""
        actions = []
        colors = ("W", "U", "B", "R", "G")

        for color in colors:
            actions.append(Action(ActionType.TAKE_GEMS, colors=(color, color)))

        for i, color1 in enumerate(colors):
            for j, color2 in enumerate(colors[i + 1:], i + 1):
                for color3 in colors[j + 1:]:
                    actions.append(Action(ActionType.TAKE_GEMS, colors=(color1, color2, color3)))

        for level in range(1, 4):
            for row in range(1, 5):
                actions.append(Action(
                    ActionType.BUY_BOARD_CARD,
                    level=level,
                    row=row
                ))

        for row in range(1, 4):
            actions.append(Action(
                ActionType.BUY_HAND_CARD,
                row=row
            ))

        for level in range(1, 4):
            for row in range(0, 5):
                actions.append(Action(
                    ActionType.RESERVE_CARD,
                    level=level,
                    row=row
                ))

        return tuple(actions)


    def take_action(self):
        """
        This function takes an action from the current player.
        Human players take interactive turns, policy-backed players use their
        policy, and other non-human players take random actions.

        Returns true if the action was performed, returns false if the action was skipped.
        """
        player = self.board.players[self.board.turn_player]
        if player.is_human:
            return self.take_human_action()
        if player.policy is not None:
            return self.take_policy_action(player.policy)
        return self.take_random_action()

    def take_policy_action(self, policy):
        """Try the policy's ranked actions until one is valid."""
        for action_index in policy.rank_actions(self.board):
            action = self.all_actions[action_index]
            success, _ = self.process_action(action)
            if success:
                return True
        return False

    # Provides input for a human to take action
    def take_human_action(self):
        """
        This function handles the action-taking process for a human player.
        It displays the board, prompts for input, and processes the action.
        If the action is invalid, it displays an error message and prompts again."""
        message = None
        while True:
            #1. Display the board so the human can see the current state
            self.board.display()

            #2. Check to see if their are any existing error messages
            if message is not None:
                #Print error message
                print("ERROR: " + message)

            #2. Get their input at a string
            user_input = self.get_human_input()

            #3. Process their input within the game
            success, message = self.process_action(user_input)

            if success is True:
                # The move was valid, return
                return True

    def get_human_input(self) -> Action:
        """
        This function prompts the human player for input and returns an Action object.
        It handles different types of actions, including taking gems, 
        purchasing cards, and reserving cards.
        """
        print(f"{self.board.players[self.board.turn_player].name}'s Turn")
        print("Choose an action:")
        print("1. Take Gems (e.g., 'W U G' or 'RR')")
        print("2. Purchase Card on the board (e.g., 'P L1 2' for Level 1, Card 2)")
        print("3. Purchase Card in your hand (e.g., 'P H 2' for the 2nd card in your hand)")
        print("4. Reserve Card (e.g., 'E L2 1')")

        choice = input("> ").strip().upper().replace(" ", "")

        if (choice.startswith('W') or
            choice.startswith('U') or
            choice.startswith('B') or
            choice.startswith('R') or
            choice.startswith('G')):
            return Action(action_type=ActionType.TAKE_GEMS, colors=tuple(choice))
        if choice.startswith('P'):
            if len(choice) == 4 and choice[1] == 'L':
                try:
                    level = int(choice[2])
                    row = int(choice[3])
                    return Action(action_type=ActionType.BUY_BOARD_CARD, level=level, row=row)
                except ValueError:
                    print("Invalid input for board card purchase. Please use 'P L# #' format.")
            elif len(choice) == 3 and choice[1] == 'H':
                try:
                    row = int(choice[2])
                    return Action(action_type=ActionType.BUY_HAND_CARD, row=row)
                except ValueError:
                    print("Invalid input for hand card purchase. Please use 'P H #' format.")
        if choice.startswith('E'):
            if len(choice) == 4 and choice[1] == 'L':
                try:
                    level = int(choice[2])
                    row = int(choice[3])
                    return Action(action_type=ActionType.RESERVE_CARD, level=level, row=row)
                except ValueError:
                    print("Invalid input for reserving a card. Please use 'E L# #' format.")
        else:
            print("Invalid action. Please try again.")

        return None

    def take_random_action(self):
        """Randomize the order of actions, then take the first valid one."""
        moves = random.sample(self.all_actions, len(self.all_actions))

        for move in moves:
            success, _ = self.process_action(move)
            if success:
                return True

        # If there are NO valid actions, return without taking any action.
        return False

    def take_agent_action(self, move_index: int):
        """
        Take an action as the agent. This should only be called during a training game by the agent.
        move_index: int - The index of the action to take.
        Returns a tuple (winner: Player, valid_move: bool) 
        indicating the winner of the turn and whether the move was valid.
        """

        if move_index is not None:
            action = self.all_actions[move_index]

            winner, valid_move = self.take_turn(action)

            if not valid_move:
                return None, False
        else:
            winner, valid_move = self.take_turn()

        if not winner:
            # Take the opponents turns
            winner, all_turns_skipped = self.play_training_round()

            # nobody could find a valid move.
            if all_turns_skipped and move_index is None:
                # Nobody provided a valid move, so return default "Nobody" winner to end the game
                return Player("Nobody"), valid_move

        return winner, valid_move

    def process_action(self, move: Action):
        """
        move: Action
        This function processes the human player's action based on their input.
        It validates the action and executes it on the game board.
        Returns a tuple (success: bool, message: str) indicating whether the action was successful
        and any error message if applicable."""
        if not move:
            return False, "Action cannot be empty"

        handlers = {
            ActionType.TAKE_GEMS: self._process_take_gems,
            ActionType.BUY_BOARD_CARD: self._process_buy_board_card,
            ActionType.BUY_HAND_CARD: self._process_buy_hand_card,
            ActionType.RESERVE_CARD: self._process_reserve_card,
        }
        handler = handlers.get(move.action_type)
        if handler is None:
            return False, "Unknown action type"
        success, message = handler(move)
        if success:
            self.board.players[self.board.turn_player].last_action = move
        return success, message

    def _process_take_gems(self, move: Action):
        """Validate and execute a gem-taking action."""
        if len(move.colors) == 2:
            if move.colors[0] == move.colors[1]:
                return self.board.take_2_gems(move.colors[0])
            return False, "Taking 2 gems must be the same color"

        if len(move.colors) == 3:
            valid_colors = all(color in {'W', 'U', 'B', 'R', 'G'}
                for color in move.colors)
            if len(set(move.colors)) == 3 and valid_colors:
                return self.board.take_3_gems(*move.colors)
            return False, "When taking 3 gems, they must all be different"

        return False, "Can only take 2 or 3 gems"

    def _process_buy_board_card(self, move: Action):
        """Validate and execute a board-card purchase."""
        if move.level is None or move.row is None:
            return False, "Level and row must be specified for buying a board card"
        return self.board.buy_board_card(move.level, move.row)

    def _process_buy_hand_card(self, move: Action):
        """Validate and execute a hand-card purchase."""
        if move.row is None:
            return False, "Row must be specified for buying a hand card"
        return self.board.buy_hand_card(move.row)

    def _process_reserve_card(self, move: Action):
        """Validate and execute a card reservation."""
        if move.level is None or move.row is None:
            return False, "Level and row must be specified for reserving a card"
        return self.board.reserve_card(move.level, move.row)

    def _can_take_gems(self, colors: tuple[str]):
        """Check if the given gem-taking action is valid."""
        if len(colors) == 2:
            return (colors[0] == colors[1]
                and self.board.gem_pile.gems[colors[0]] >= 4)
        if len(colors) == 3:
            valid_colors = all(color in {'W', 'U', 'B', 'R', 'G'}
                            for color in colors)
            return (len(set(colors)) == 3
                and valid_colors
                and all(self.board.gem_pile.gems[color] >= 1 for color in colors))
        return False

    def _can_buy_card(self, turn_player: Player, card: Card):
        """Check if the given board-card purchase action is valid."""
        white_value = turn_player.cards["W"] + turn_player.gems["W"]
        blue_value = turn_player.cards["U"] + turn_player.gems["U"]
        black_value = turn_player.cards["B"] + turn_player.gems["B"]
        red_value = turn_player.cards["R"] + turn_player.gems["R"]
        green_value = turn_player.cards["G"] + turn_player.gems["G"]

        #Calculates how short the player is to affording the card, to see if they have enough gold
        cost_defecit = ( max(card.white - white_value, 0) +
            max(card.blue - blue_value, 0) +
            max(card.black - black_value, 0) +
            max(card.red - red_value, 0) +
            max(card.green - green_value, 0) )

        if cost_defecit > turn_player.gems["Au"]:
            return False

        return True



    def execute_action(self, action: Action):
        """
        action: Action
        This function executes the given action on the game board.
        It validates the action type and parameters, and calls the appropriate method on the board.
        Returns a tuple (success: bool, message: str) indicating whether the action was successful
        and any error message if applicable.
        """

        error = "Unknown action type"

        if action.action_type == ActionType.TAKE_GEMS:
            if len(action.colors) == 2 and action.colors[0] == action.colors[1]:
                return self.board.take_2_gems(action.colors[0])
            if len(action.colors) == 3 and len(set(action.colors)) == 3:
                return self.board.take_3_gems(*action.colors)
            error = "Invalid gem selection"
        elif action.action_type == ActionType.BUY_BOARD_CARD:
            if action.level is not None and action.row is not None:
                return self.board.buy_board_card(action.level, action.row)
            error = "Level and row must be specified for buying a board card"
        elif action.action_type == ActionType.BUY_HAND_CARD:
            if action.row is not None:
                return self.board.buy_hand_card(action.row)
            error = "Row must be specified for buying a hand card"
        elif action.action_type == ActionType.RESERVE_CARD:
            if action.level is not None and action.row is not None:
                return self.board.reserve_card(action.level, action.row)
            error = "Level and row must be specified for reserving a card"

        return False, error

    def get_all_legal_actions(self) -> list[int]:
        """
        Returns a list of all legal action indices that the turn player can perform.
        """
        legal_action_index = []
        turn_player = self.board.players[self.board.turn_player]
        for i, action in enumerate(self.all_actions):
            match action.action_type:
                case ActionType.TAKE_GEMS:
                    if self._can_take_gems(action.colors):
                        legal_action_index.append(i)
                case ActionType.BUY_BOARD_CARD:
                    card = self.board.decks[action.level-1].field[action.row-1]
                    if card is not None and self._can_buy_card(turn_player, card):
                        legal_action_index.append(i)
                case ActionType.BUY_HAND_CARD:
                    if len(turn_player.hand) < action.row:
                        continue
                    card = turn_player.hand[action.row-1]
                    if card is not None and self._can_buy_card(turn_player, card):
                        legal_action_index.append(i)
                case ActionType.RESERVE_CARD:
                    if (action.level is not None
                        and action.row is not None
                        and len(turn_player.hand) < 3):
                        legal_action_index.append(i)

        return legal_action_index
