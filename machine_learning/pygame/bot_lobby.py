"""This module provies a lobby for the player
The player is able to select the number of players
the bots they play against, the target score, and whether 
they want to play or watch a bot evaluation."""

# Pygame's dynamic API is not fully recognized by Pylint.
# pylint: disable=no-member

import pygame


BOT_COUNT_RANGES = {"play": (1, 3), "watch": (2, 4)}
DEFAULT_TARGET_SCORE = 15
MIN_TARGET_SCORE = 1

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


class BotLobby:  # pylint: disable=too-few-public-methods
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
