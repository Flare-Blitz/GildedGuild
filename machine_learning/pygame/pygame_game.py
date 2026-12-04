"""Pygame front end for playing Gilded Guild through the existing game engine."""

# Pygame's dynamic API is not fully recognized by Pylint.
# pylint: disable=no-member

from collections import Counter
from dataclasses import dataclass, field
import math

import pygame

from machine_learning.agents.ml_policy import QNetworkPolicy
from machine_learning.game_files.components import Action, ActionType, Player
from machine_learning.game_files.game import Game


@dataclass
class MoveSelection:
    """Keep the pending move's selected controls and display status together."""

    mode: str | None = None
    gems: list[str] = field(default_factory=list)
    card: tuple[int, int] | None = None
    hand_card: int | None = None
    status_message: str = ""
    game_over: bool = False


@dataclass
class BotDemoStats:
    """Track cumulative results across games in the bot demonstration."""

    games_played: int = 0
    wins: Counter[str] = field(default_factory=Counter)

    def record_result(self, winner_name: str | None):
        """Record a completed game, including ties."""
        self.games_played += 1
        if winner_name is not None:
            self.wins[winner_name] += 1

    def win_rate(self, player_name: str) -> float:
        """Return a player's percentage of completed games won."""
        if not self.games_played:
            return 0.0
        return 100 * self.wins[player_name] / self.games_played

BOT_MODELS = {
    "Randy": None,
    "Timmy": "timmy_model",
    "Johnny": "johnny_model",
    "Spike": "spike_model",
    "Quentin": "quentin_model",
    "Steve": "steve_model",
}

BOT_DESCRIPTIONS = {
    "Randy": "A basic opponent that performs random moves each turn",
    "Timmy": "A simple opponent that tries to win, good for intermediate players.",
    "Johnny": ("An easy-to-beat opponent that tries to setup big plays, " +
        "often at the expense of winning."),
    "Spike": "A tough opponent that tries to win, good for advanced players.",
    "Quentin": "An aggressive opponent that takes risks to try to win quickly.",
    "Steve": "A scheming opponent that enjoys playing a slow game."
}

BOT_COUNT_RANGES = {"play": (1, 3), "watch": (2, 4)}
DEFAULT_TARGET_SCORE = 15
MIN_TARGET_SCORE = 1

def create_lobby_players(mode: str, selected_bots: list[str]) -> list[Player]:
    """Create the human/bot players for a validated lobby selection."""
    if mode not in BOT_COUNT_RANGES:
        raise ValueError(f"Unknown lobby mode: {mode}")

    minimum, maximum = BOT_COUNT_RANGES[mode]
    if not minimum <= len(selected_bots) <= maximum:
        raise ValueError(
            f"{mode} mode requires between {minimum} and {maximum} bots."
        )
    if any(name not in BOT_MODELS for name in selected_bots):
        raise ValueError("Selected bots must be names from the lobby.")

    players = []
    bot_occurrences = Counter()
    for name in selected_bots:
        bot_occurrences[name] += 1
        player_name = (
            name if bot_occurrences[name] == 1
            else f"{name} #{bot_occurrences[name]}"
        )
        model_name = BOT_MODELS[name]
        policy = (
            QNetworkPolicy.from_file(model_name)
            if model_name is not None
            else None
        )
        players.append(Player(player_name, is_human=False, policy=policy))

    if mode == "play":
        return [Player("You", is_human=True), *players]
    return players


class BotLobby:
    """Let the user choose bots and start a play or evaluation session."""

    WIDTH, HEIGHT = 1200, 675
    BOT_NAMES = tuple(BOT_MODELS)
    ROW_RECTS = [
        pygame.Rect(110, 178 + index * 52, 980, 44)
        for index in range(len(BOT_NAMES))
    ]
    REMOVE_RECTS = [
        pygame.Rect(950, rect.y + 7, 34, 30) for rect in ROW_RECTS
    ]
    ADD_RECTS = [
        pygame.Rect(1040, rect.y + 7, 34, 30) for rect in ROW_RECTS
    ]
    PLAY_BUTTON = pygame.Rect(190, 555, 380, 58)
    WATCH_BUTTON = pygame.Rect(630, 555, 380, 58)
    TARGET_SCORE_MINUS_BUTTON = pygame.Rect(880, 88, 34, 32)
    TARGET_SCORE_PLUS_BUTTON = pygame.Rect(970, 88, 34, 32)

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Gilded Guild - Lobby")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.Font(None, 42)
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 23)
        self.description_font = pygame.font.Font(None, 23)
        self.selected_bots: list[str] = []
        self.target_score = DEFAULT_TARGET_SCORE
        self.status_message = ""

    def _draw_text(self, text, font, position, color=(255, 255, 255)):
        self.screen.blit(font.render(text, True, color), position)

    def _draw_button(self, rect, label, enabled):
        fill = (55, 120, 90) if enabled else (85, 95, 90)
        pygame.draw.rect(self.screen, fill, rect, border_radius=8)
        pygame.draw.rect(self.screen, (235, 235, 225), rect, 2, border_radius=8)
        image = self.font.render(label, True, (255, 255, 255))
        self.screen.blit(image, image.get_rect(center=rect.center))

    def _draw(self):
        self.screen.fill((35, 85, 65))
        self._draw_text("Gilded Guild", self.title_font, (110, 35))
        self._draw_text(
            "Choose bots, then select how you want to play.",
            self.font,
            (110, 91),
        )
        self._draw_text("Points to win:", self.small_font, (740, 94))
        self._draw_button(
            self.TARGET_SCORE_MINUS_BUTTON,
            "-",
            enabled=self.target_score > MIN_TARGET_SCORE,
        )
        score_image = self.small_font.render(
            str(self.target_score), True, (255, 255, 255)
        )
        self.screen.blit(
            score_image,
            score_image.get_rect(center=(942, 104)),
        )
        self._draw_button(
            self.TARGET_SCORE_PLUS_BUTTON,
            "+",
            enabled=True,
        )

        self._draw_text("Bot", self.font, (130, 137))
        self._draw_text("Description", self.font, (250, 137))
        self._draw_text("Count", self.font, (984, 137))

        total_selected = len(self.selected_bots)
        for index, (name, rect) in enumerate(
            zip(self.BOT_NAMES, self.ROW_RECTS)
        ):
            count = self.selected_bots.count(name)
            fill = (70, 125, 90) if count else (48, 101, 72)
            pygame.draw.rect(self.screen, fill, rect, border_radius=6)
            pygame.draw.rect(self.screen, (220, 220, 220), rect, 1, border_radius=6)
            self._draw_text(name, self.font, (130, rect.y + 9))
            self._draw_text(
                BOT_DESCRIPTIONS[name],
                self.description_font,
                (250, rect.y + 13),
            )
            self._draw_button(
                self.REMOVE_RECTS[index], "-", enabled=count > 0
            )
            count_image = self.small_font.render(
                str(count), True, (255, 255, 255)
            )
            self.screen.blit(
                count_image,
                count_image.get_rect(center=(1012, rect.centery)),
            )
            self._draw_button(
                self.ADD_RECTS[index],
                "+",
                enabled=total_selected < 4,
            )

        self._draw_text(
            f"Selected: {len(self.selected_bots)} / 4",
            self.small_font,
            (110, 505),
        )
        if self.status_message:
            self._draw_text(
                self.status_message, self.small_font, (330, 505), (255, 225, 150)
            )

        count = len(self.selected_bots)
        play_min, play_max = BOT_COUNT_RANGES["play"]
        watch_min, watch_max = BOT_COUNT_RANGES["watch"]
        self._draw_button(
            self.PLAY_BUTTON,
            "Play against these bots",
            play_min <= count <= play_max,
        )
        self._draw_button(
            self.WATCH_BUTTON,
            "Watch Bot Evaluation",
            watch_min <= count <= watch_max,
        )
        pygame.display.flip()

    def _handle_click(self, position):
        if self.TARGET_SCORE_MINUS_BUTTON.collidepoint(position):
            self.target_score = max(
                MIN_TARGET_SCORE, self.target_score - 1
            )
            return None
        if self.TARGET_SCORE_PLUS_BUTTON.collidepoint(position):
            self.target_score += 1
            return None

        for index, (name, rect) in enumerate(
            zip(self.BOT_NAMES, self.ROW_RECTS)
        ):
            if self.REMOVE_RECTS[index].collidepoint(position):
                if name in self.selected_bots:
                    self.selected_bots.remove(name)
                    self.status_message = ""
                return None
            if (
                self.ADD_RECTS[index].collidepoint(position)
                or rect.collidepoint(position)
            ):
                if len(self.selected_bots) < 4:
                    self.selected_bots.append(name)
                    self.status_message = ""
                else:
                    self.status_message = "You can select up to 4 bots."
                return None

        if self.PLAY_BUTTON.collidepoint(position):
            mode = "play"
        elif self.WATCH_BUTTON.collidepoint(position):
            mode = "watch"
        else:
            return None

        minimum, maximum = BOT_COUNT_RANGES[mode]
        if minimum <= len(self.selected_bots) <= maximum:
            return mode, self.selected_bots.copy(), self.target_score
        self.status_message = (
            f"Select {minimum}-{maximum} bots to "
            f"{'play' if mode == 'play' else 'watch the evaluation'}."
        )
        return None

    def run(self) -> tuple[str, list[str], int] | None:
        """Return the mode, selected bots and target score, or None on close."""
        try:
            while True:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        return None
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        selection = self._handle_click(event.pos)
                        if selection is not None:
                            return selection

                self._draw()
                self.clock.tick(30)
        finally:
            pygame.quit()


class PygameGame:
    """Own the Pygame interface, selections, game state, and legal-action cache."""

    WIDTH, HEIGHT = 1200, 675
    BOARD_X = 300
    GEM_COLORS = ("W", "U", "B", "R", "G")
    COLORS = {
        "W": (235, 235, 235), "U": (70, 130, 220), "B": (45, 45, 55),
        "R": (210, 65, 65), "G": (65, 165, 90), "Au": (225, 180, 45),
    }
    COLOR_SHAPES = {
        "W": "star",
        "U": "diamond",
        "B": "circle",
        "R": "square",
        "G": "triangle",
        "Au": "hexagon",
    }
    TOKEN_TEXT_COLORS = {
        "W": (25, 25, 25), "U": (255, 255, 255), "B": (255, 255, 255),
        "R": (255, 255, 255), "G": (255, 255, 255), "Au": (25, 25, 25),
    }
    BUTTON_RECTS = {
        "take_gems": pygame.Rect(300, 630, 165, 45),
        "buy_card": pygame.Rect(480, 630, 165, 45),
        "reserve_card": pygame.Rect(660, 630, 165, 45),
        "clear": pygame.Rect(840, 630, 125, 45),
        "submit": pygame.Rect(980, 630, 190, 45),
    }

    def __init__(self, players: list[Player], target_score: int = 15):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Gilded Guild")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.stats_font = pygame.font.Font(None, 20)
        self.game_over_font = pygame.font.Font(None, 48)
        self.game_over_hint_font = pygame.font.Font(None, 24)

        self.target_score = target_score
        self.game = Game(players, target_score=target_score)
        self.all_legal_actions: list[int] | None = None
        self.selection = MoveSelection()
        self.card_rects = []
        self.hand_rects = []
        self.gem_rects = []

    def draw_card(self, card, rect, selected=False):
        """Draw a card using Pygame shapes and text, not terminal ANSI output."""
        pygame.draw.rect(self.screen, (245, 238, 215), rect, border_radius=8)
        border = (255, 215, 70) if selected else (70, 55, 40)
        pygame.draw.rect(
            self.screen, border, rect, 4 if selected else 2, border_radius=8
        )
        if card is None:
            return

        heading = self.stats_font.render(
            f"L{card.level} | {card.points} pts", True, (30, 30, 30)
        )
        self.screen.blit(heading, (rect.x + 7, rect.y + 5))
        bonus_label = self.stats_font.render("Bonus:", True, (30, 30, 30))
        self.screen.blit(bonus_label, (rect.x + 7, rect.y + 23))
        if card.color in self.COLOR_SHAPES:
            bonus_x = min(rect.x + 75, rect.right - 14)
            self._draw_color_token(
                card.color, (bonus_x, rect.y + 31), size=24
            )

        costs = [
            ("W", card.white),
            ("U", card.blue),
            ("B", card.black),
            ("R", card.red),
            ("G", card.green),
        ]
        costs = [(color, amount) for color, amount in costs if amount > 0]
        for index, (color, amount) in enumerate(costs):
            self._draw_color_token(
                color,
                (
                    rect.x + 16 + index * 28,
                    rect.y + round(rect.height * 0.78),
                ),
                size=24,
                count=amount,
            )

    @staticmethod
    def _token_polygon(shape, center, radius):
        x, y = center
        if shape == "star":
            return [
                (
                    round(x + math.cos(math.radians(index * 36 - 90))
                          * (radius if index % 2 == 0 else radius * 0.65)),
                    round(y + math.sin(math.radians(index * 36 - 90))
                          * (radius if index % 2 == 0 else radius * 0.65)),
                )
                for index in range(10)
            ]
        if shape == "diamond":
            return [
                (round(x), round(y - radius)),
                (round(x + radius), round(y)),
                (round(x), round(y + radius)),
                (round(x - radius), round(y)),
            ]
        if shape == "triangle":
            return [
                (round(x - radius), round(y - radius)),
                (round(x + radius), round(y - radius)),
                (round(x), round(y + radius)),
            ]
        return [ # hexagon
            (
                round(x + radius * math.cos(math.radians(index * 60 - 90))),
                round(y + radius * math.sin(math.radians(index * 60 - 90))),
            )
            for index in range(6)
        ]

    def _draw_color_token(
        self, color, center, size=20, count=None, count_font=None
    ):
        """Draw a color-coded, color-blind-distinguishable gem icon."""
        shape = self.COLOR_SHAPES[color]
        fill = self.COLORS[color]
        outline = (245, 245, 245) if color == "B" else (25, 25, 25)
        radius = size / 2

        if shape == "circle":
            pygame.draw.circle(self.screen, fill, center, round(radius))
            pygame.draw.circle(self.screen, outline, center, round(radius), width=2)
        elif shape == "square":
            rect = pygame.Rect(
                round(center[0] - radius), round(center[1] - radius), size, size
            )
            pygame.draw.rect(self.screen, fill, rect)
            pygame.draw.rect(self.screen, outline, rect, width=2)
        else:
            points = self._token_polygon(shape, center, radius)
            pygame.draw.polygon(self.screen, fill, points)
            pygame.draw.polygon(self.screen, outline, points, width=2)

        if count is not None:
            image = (count_font or self.stats_font).render(
                str(count), True, self.TOKEN_TEXT_COLORS[color]
            )
            self.screen.blit(
                image, image.get_rect(center=(center[0], center[1] + 1))
            )

    def _draw_color_count_row(self, label, counts, colors, position):
        x, y = position
        label_image = self.font.render(label, True, (255, 255, 255))
        self.screen.blit(label_image, (x, y))
        size = 26
        first_center_x = x + label_image.get_width() + 8 + size // 2
        center_y = y + size // 2
        for index, color in enumerate(colors):
            self._draw_color_token(
                color,
                (first_center_x + index * 27, center_y),
                size=size,
                count=counts[color],
                count_font=self.font,
            )

    def _draw_button(self, rect, label, enabled=True, active=False):
        fill = (225, 185, 65) if active else (55, 120, 90)
        if not enabled:
            fill = (100, 110, 105)
        pygame.draw.rect(self.screen, fill, rect, border_radius=8)
        pygame.draw.rect(self.screen, (235, 235, 225), rect, 2, border_radius=8)
        image = self.font.render(label, True, (255, 255, 255))
        self.screen.blit(image, image.get_rect(center=rect.center))

    def _selected_action(self):
        """Return the chosen move only when it is legal for the current turn."""
        action = None
        if self.selection.mode == "take_gems" and len(self.selection.gems) in (2, 3):
            action = Action(
                ActionType.TAKE_GEMS, colors=tuple(self.selection.gems)
            )
        elif (
            self.selection.mode == "buy_card"
            and self.selection.hand_card is not None
        ):
            action = Action(
                ActionType.BUY_HAND_CARD, row=self.selection.hand_card
            )
        elif self.selection.mode == "buy_card" and self.selection.card is not None:
            level, row = self.selection.card
            action = Action(ActionType.BUY_BOARD_CARD, level=level, row=row)
        elif (
            self.selection.mode == "reserve_card"
            and self.selection.card is not None
        ):
            level, row = self.selection.card
            action = Action(ActionType.RESERVE_CARD, level=level, row=row)

        if action is None or self.all_legal_actions is None:
            return None
        return (
            action
            if any(
                self.game.all_actions[index] == action
                for index in self.all_legal_actions
            )
            else None
        )

    def _draw_cards(self):
        self.card_rects = []
        for level in (3, 2, 1):
            y = 105 + (3 - level) * 100
            for row, card in enumerate(self.game.board.decks[level - 1].field, start=1):
                rect = pygame.Rect(
                    self.BOARD_X + (row - 1) * 155, y, 145, 90
                )
                self.draw_card(
                    card, rect, selected=self.selection.card == (level, row)
                )
                self.card_rects.append((rect, level, row))

    def _draw_nobles(self):
        title = self.stats_font.render("Nobles", True, (255, 255, 255))
        self.screen.blit(title, (self.BOARD_X, 5))

        for index, noble in enumerate(self.game.board.tiles.tiles):
            rect = pygame.Rect(
                self.BOARD_X + index * 132, 24, 125, 70
            )
            pygame.draw.rect(
                self.screen, (235, 225, 195), rect, border_radius=8
            )
            pygame.draw.rect(
                self.screen, (90, 75, 50), rect, 2, border_radius=8
            )

            points = self.stats_font.render(
                f"Noble: {noble.points} pts", True, (30, 30, 30)
            )
            self.screen.blit(points, (rect.x + 7, rect.y + 7))

            requirements = [
                (color, getattr(noble.cost, attribute))
                for color, attribute in (
                    ("W", "white"),
                    ("U", "blue"),
                    ("B", "black"),
                    ("R", "red"),
                    ("G", "green"),
                )
                if getattr(noble.cost, attribute) > 0
            ]
            if not requirements:
                no_cost = self.stats_font.render("No cost", True, (30, 30, 30))
                self.screen.blit(no_cost, (rect.x + 7, rect.y + 38))
            else:
                for token_index, (color, amount) in enumerate(requirements):
                    row, column = divmod(token_index, 3)
                    self._draw_color_token(
                        color,
                        (rect.x + 23 + column * 39, rect.y + 35 + row * 19),
                        size=22,
                        count=amount,
                    )

    def _draw_hand(self):
        self.hand_rects = []
        player = self.game.board.players[self.game.board.turn_player]
        title = self.stats_font.render("Your Hand", True, (255, 255, 255))
        self.screen.blit(title, (self.BOARD_X, 405))

        if not player.hand:
            empty_text = self.stats_font.render(
                "No reserved cards", True, (255, 255, 255)
            )
            self.screen.blit(empty_text, (self.BOARD_X + 95, 405))
            return

        for row, card in enumerate(player.hand, start=1):
            rect = pygame.Rect(
                self.BOARD_X + (row - 1) * 205, 425, 195, 95
            )
            self.draw_card(card, rect, selected=self.selection.hand_card == row)
            self.hand_rects.append((rect, row))

    def _format_last_action(self, action):
        if action is None:
            return "Last: none"
        if action.action_type == ActionType.TAKE_GEMS:
            return "Last: Take"
        if action.action_type == ActionType.BUY_BOARD_CARD:
            return f"Last: Buy L{action.level} #{action.row}"
        if action.action_type == ActionType.BUY_HAND_CARD:
            return f"Last: Buy hand #{action.row}"
        if action.action_type == ActionType.RESERVE_CARD:
            return f"Last: Reserve L{action.level} #{action.row}"
        return "Last: unknown"

    def _draw_last_action(self, action, position):
        label = self.font.render(
            self._format_last_action(action), True, (255, 255, 255)
        )
        self.screen.blit(label, position)
        if action is None or action.action_type != ActionType.TAKE_GEMS:
            return

        token_x = position[0] + label.get_width() + 10
        for token_index, (color, amount) in enumerate(Counter(action.colors).items()):
            self._draw_color_token(
                color,
                (token_x + token_index * 23, position[1] + 10),
                size=20,
                count=amount,
                count_font=self.font,
            )

    def _draw_player_stats_row(self, player, y):
        name = self.font.render(
            f"{player.name} | {player.points} pts",
            True,
            (255, 255, 255),
        )
        hand = "Hand: " + (
            " ".join(f"L{card.level}" for card in player.hand) or "none"
        )
        self.screen.blit(name, (34, y))
        self._draw_color_count_row(
            "Gems", player.gems, (*self.GEM_COLORS, "Au"), (34, y + 32)
        )
        self._draw_color_count_row(
            "Cards", player.cards, self.GEM_COLORS, (34, y + 60)
        )
        self.screen.blit(
            self.font.render(hand, True, (255, 255, 255)),
            (34, y + 88),
        )
        self._draw_last_action(player.last_action, (34, y + 118))

    def _draw_player_stats_panel(self):
        board = self.game.board
        panel = pygame.Rect(20, 5, 250, 625)
        pygame.draw.rect(self.screen, (30, 68, 51), panel, border_radius=10)
        pygame.draw.rect(
            self.screen, (220, 220, 220), panel, width=2, border_radius=10
        )
        title = self.font.render("Players", True, (255, 255, 255))
        self.screen.blit(title, (34, 14))

        for index, player in enumerate(board.players):
            y = 42 + index * 143
            self._draw_player_stats_row(player, y)
            if index < len(board.players) - 1:
                pygame.draw.line(
                    self.screen, (130, 155, 140),
                    (34, y + 136), (256, y + 136), 1,
                )

    def _draw_gems(self):
        self.gem_rects = []
        board = self.game.board
        title = self.stats_font.render("Gem bank", True, (255, 255, 255))
        self.screen.blit(title, (self.BOARD_X, 526))
        for index, color in enumerate((*self.GEM_COLORS, "Au")):
            rect = pygame.Rect(self.BOARD_X + index * 115, 548, 100, 55)
            pygame.draw.rect(self.screen, (48, 101, 72), rect, border_radius=10)
            pygame.draw.rect(
                self.screen, (220, 220, 220), rect, 2, border_radius=10
            )
            self._draw_color_token(
                color, (rect.x + 29, rect.centery), size=32,
                count=board.gem_pile.gems[color],
            )
            selected_count = self.selection.gems.count(color)
            if selected_count:
                image = self.stats_font.render(
                    f"Pick {selected_count}", True, (255, 255, 255)
                )
                self.screen.blit(image, (rect.x + 48, rect.y + 20))
            self.gem_rects.append((rect, color))

    def _draw_player_stats(self, demo_stats=None):
        player = self.game.board.players[self.game.board.turn_player]
        self.screen.blit(
            self.font.render(
                f"{player.name} | {player.points} pts",
                True,
                (255, 255, 255),
            ),
            (970, 5),
        )
        self._draw_color_count_row(
            "Gems", player.gems, (*self.GEM_COLORS, "Au"), (970, 35)
        )
        self._draw_color_count_row(
            "Cards", player.cards, self.GEM_COLORS, (970, 64)
        )
        if demo_stats is None:
            return

        title = self.stats_font.render(
            f"Win rates ({demo_stats.games_played} games)",
            True,
            (255, 255, 255),
        )
        self.screen.blit(title, (970, 94))
        for index, player in enumerate(self.game.board.players):
            rate = demo_stats.win_rate(player.name)
            line = self.stats_font.render(
                f"{player.name}: {rate:.1f}%", True, (255, 255, 255)
            )
            self.screen.blit(line, (970, 115 + index * 21))

    def _draw_controls(self):
        summary_x = self.BUTTON_RECTS["submit"].x
        summary_y = 550
        if self.selection.mode == "take_gems":
            heading = "Selected gems:"
            details = None
        elif self.selection.card is not None:
            heading = "Selected card:"
            details = f"Level {self.selection.card[0]}, row {self.selection.card[1]}"
        elif self.selection.hand_card is not None:
            heading = "Selected hand card:"
            details = f"Card #{self.selection.hand_card}"
        else:
            heading = "Selected move:"
            details = "None"

        self.screen.blit(
            self.font.render(heading, True, (255, 255, 255)),
            (summary_x, summary_y),
        )
        if self.selection.mode == "take_gems" and self.selection.gems:
            for index, (color, count) in enumerate(
                Counter(self.selection.gems).items()
            ):
                self._draw_color_token(
                    color,
                    (summary_x + 16 + index * 28, summary_y + 46),
                    size=20,
                    count=count,
                )
        else:
            self.screen.blit(
                self.font.render(
                    details or "None", True, (255, 255, 255)
                ),
                (summary_x, summary_y + 26),
            )

        if self.selection.status_message:
            self.screen.blit(
                self.font.render(
                    self.selection.status_message, True, (255, 225, 150)
                ),
                (self.BOARD_X + 500, 605),
            )

        action = self._selected_action()
        self._draw_button(
            self.BUTTON_RECTS["take_gems"], "Take Gems",
            active=self.selection.mode == "take_gems",
        )
        self._draw_button(
            self.BUTTON_RECTS["buy_card"], "Buy Card",
            active=self.selection.mode == "buy_card",
        )
        self._draw_button(
            self.BUTTON_RECTS["reserve_card"], "Reserve Card",
            active=self.selection.mode == "reserve_card",
        )
        self._draw_button(self.BUTTON_RECTS["clear"], "Clear")
        self._draw_button(
            self.BUTTON_RECTS["submit"], "Submit Move", enabled=action is not None
        )

    def _add_selected_gem(self, color):
        self.selection.gems.append(color)
        self.selection.gems.sort(key=self.GEM_COLORS.index)

    def display_board(self, demo_stats=None):
        """Draw the current board, selection state, and action controls."""
        self.screen.fill((35, 85, 65))
        self._draw_player_stats(demo_stats)
        self._draw_nobles()
        self._draw_player_stats_panel()
        self._draw_cards()
        self._draw_hand()
        self._draw_gems()
        self._draw_controls()
        if self.selection.game_over and demo_stats is None:
            self._draw_game_over_message()
        pygame.display.flip()

    def _draw_game_over_message(self):
        """Show the final result over the board until the window is closed."""
        shade = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        self.screen.blit(shade, (0, 0))

        panel = pygame.Rect(300, 235, 600, 205)
        pygame.draw.rect(self.screen, (30, 68, 51), panel, border_radius=14)
        pygame.draw.rect(
            self.screen, (235, 220, 160), panel, 3, border_radius=14
        )

        title = self.font.render("Game Over", True, (255, 255, 255))
        message = self.game_over_font.render(
            self.selection.status_message, True, (255, 225, 150)
        )
        hint = self.game_over_hint_font.render(
            "Press Esc or close the window to exit.",
            True,
            (230, 230, 230),
        )
        self.screen.blit(title, title.get_rect(center=(panel.centerx, 275)))
        self.screen.blit(
            message, message.get_rect(center=(panel.centerx, panel.centery))
        )
        self.screen.blit(hint, hint.get_rect(center=(panel.centerx, 405)))

    @staticmethod
    def _winner_message(winner):
        """Format the result for a human or bot victory."""
        return "You win!" if winner.is_human else f"{winner.name} wins!"

    def _submit_move(self):
        action = self._selected_action()
        if action is None:
            return

        winner, success = self.game.take_turn(action)
        self.selection.gems.clear()
        self.selection.card = None
        self.selection.hand_card = None
        self.selection.mode = None
        self.selection.status_message = (
            self._winner_message(winner) if winner else
            "Move submitted." if success else "Move is no longer legal."
        )
        if success:
            self.all_legal_actions = None
        self.selection.game_over = winner is not None

    def _handle_gem_click(self, position):
        for rect, color in self.gem_rects:
            if rect.collidepoint(position) and color in self.GEM_COLORS:
                if len(self.selection.gems) < 3:
                    self._add_selected_gem(color)
                return

    def _handle_card_click(self, position):
        if self.selection.mode == "buy_card":
            for rect, row in self.hand_rects:
                if rect.collidepoint(position):
                    self.selection.card = None
                    self.selection.hand_card = row
                    return

        for rect, level, row in self.card_rects:
            if rect.collidepoint(position):
                self.selection.card = (level, row)
                self.selection.hand_card = None
                return

    def _handle_click(self, position):
        for key, mode in (
            ("take_gems", "take_gems"),
            ("buy_card", "buy_card"),
            ("reserve_card", "reserve_card"),
        ):
            if self.BUTTON_RECTS[key].collidepoint(position):
                self.selection.mode = mode
                self.selection.gems.clear()
                self.selection.card = None
                self.selection.hand_card = None
                self.selection.status_message = ""
                return

        if self.BUTTON_RECTS["clear"].collidepoint(position):
            self.selection.gems.clear()
            self.selection.card = None
            self.selection.hand_card = None
            self.selection.status_message = ""
        elif self.BUTTON_RECTS["submit"].collidepoint(position):
            self._submit_move()
        elif self.selection.mode == "take_gems":
            self._handle_gem_click(position)
        elif self.selection.mode in ("buy_card", "reserve_card"):
            self._handle_card_click(position)

    def _play_opponent_turns(self):
        while not self.game.board.players[self.game.board.turn_player].is_human:
            winner, success = self.game.take_turn()
            if winner:
                self.selection.status_message = self._winner_message(winner)
                self.selection.game_over = True
                return
            if not success:
                self.selection.status_message = "Opponent has no legal move."
                self.selection.game_over = True
                return

    def run(self):
        """Run the interactive Pygame game loop."""
        running = True
        try:
            while running:
                if not self.selection.game_over:
                    self._play_opponent_turns()
                if (
                    not self.selection.game_over
                    and self.all_legal_actions is None
                ):
                    self.all_legal_actions = self.game.get_all_legal_actions()
                self.display_board()

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        running = False
                    elif (
                        not self.selection.game_over
                        and event.type == pygame.MOUSEBUTTONDOWN
                        and event.button == 1
                    ):
                        self._handle_click(event.pos)

                self.clock.tick(30)
        finally:
            pygame.quit()


    def run_bot_demo(self):
        """Run a visual game with every player controlled by a bot."""
        demo_stats = BotDemoStats()
        for player in self.game.board.players:
            player.is_human = False

        consecutive_skips = 0
        running = True
        try:
            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                if not running:
                    break

                if self.selection.game_over:
                    self._restart_bot_demo_game()
                    consecutive_skips = 0

                winner, success = self.game.take_turn()
                consecutive_skips = 0 if success else consecutive_skips + 1
                self.all_legal_actions = None

                if winner:
                    demo_stats.record_result(winner.name)
                    self.selection.status_message = f"{winner.name} wins!"
                    self.selection.game_over = True
                elif consecutive_skips >= len(self.game.board.players):
                    demo_stats.record_result(None)
                    self.selection.status_message = "No players have a legal move."
                    self.selection.game_over = True

                self.display_board(demo_stats)
                pygame.time.delay(25)
        finally:
            pygame.quit()

    def _restart_bot_demo_game(self):
        """Start a fresh game while preserving the bot policies."""
        players = self.game.board.players
        for player in players:
            player.reset()
        self.game = Game(players, target_score=self.target_score)
        self.selection = MoveSelection()
        self.all_legal_actions = None


def run_bot_demo():
    """Launch the alternate all-bot visual demonstration."""
    players = [
        Player("Spike", is_human=False, policy=QNetworkPolicy.from_file("spike_model")),
        Player("Timmy", is_human=False, policy=QNetworkPolicy.from_file("timmy_model")),
        Player("Steve", is_human=False, policy=QNetworkPolicy.from_file("steve_model")),
        Player("Quentin", is_human=False, policy=QNetworkPolicy.from_file("quentin_model")),
    ]
    PygameGame(players).run_bot_demo()


if __name__ == "__main__":
    lobby_selection = BotLobby().run()
    if lobby_selection is not None:
        mode, selected_bots, target_score = lobby_selection
        game = PygameGame(
            create_lobby_players(mode, selected_bots),
            target_score=target_score,
        )
        if mode == "watch":
            game.run_bot_demo()
        else:
            game.run()
