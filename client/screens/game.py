import pygame

from client import network
from client.error_messages import error_text
from client.config import TEXT_COLOR, ERROR_COLOR, BODY_FONT_PATH
from client.player_view_state import PlayerViewState, MAX_GUESSES, WORD_LENGTH
from client.opponent_view_state import OpponentViewState
from client.models import MatchResult
from client.screens.base import Screen
from client.screens.results import ResultsScreen

TILE_COLORS = {
    "correct": (108, 169, 101),
    "present": (200, 182, 83),
    "incorrect": (58, 58, 60),
}
BASE_KEY_COLOR = (129, 131, 132)
EMPTY_OUTLINE = (55, 55, 55)
TYPED_OUTLINE = (90, 90, 90)

KEY_ROWS = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
ENTER, DELETE = "ENTER", "DEL"

POPUP_MS = 1500 # how long the popup stays up
PAUSE_MS = 1000 # how long a finished puzzle stays visible


class GameScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        width, height = self.screen.get_size()
        self.width = width
        self.height = height
        self.center_x = width // 2

        self.state = PlayerViewState()
        self.opponent = OpponentViewState()
        self.popup = ""
        self.popup_until = 0
        self.clear_at: int | None = None
        self.opponent_clear_at: int | None = None
        self.seconds_left: int | None = None 
        self.waiting_for_opponent = False

        self.tile = int(height * 0.078)
        self.gap = self.tile // 10
        board_width = WORD_LENGTH * self.tile + (WORD_LENGTH - 1) * self.gap
        self.board_left = self.center_x - board_width // 2
        self.board_top = int(height * 0.15)

        self.mini_tile = int(self.tile * 0.4)
        self.mini_gap = max(1, self.mini_tile // 8)

        self.keys: list[tuple[str, pygame.Rect]] = []
        self._build_keys()


    def _build_keys(self) -> None:
        key_h = int(self.height * 0.08)
        key_w = int(key_h * 0.75)
        gap = max(2, key_w // 8)
        wide_key = int(key_w * 1.5) # for enter and delete buttons
        top = int(self.height * 0.70)
        for row, letters in enumerate(KEY_ROWS):
            labels = list(letters)
            if row == 2:
                labels = [ENTER, *labels, DELETE]
            widths = [wide_key if label in (ENTER, DELETE) else key_w for label in labels]
            x = self.center_x - (sum(widths) + gap * (len(labels) - 1)) // 2 # maybe ask about this i only half understand, also ask maybe why its needed, is it just for rect clickability?
            y = top + row * (key_h + gap)
            for label, w in zip(labels, widths):
                self.keys.append((label, pygame.Rect(x, y, w, key_h))) # why do we need y if we already had top earlier? Rect(left, top, width, height) -> Rect
                x += w + gap


    def handle_input(self, event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.submit()
            elif event.key == pygame.K_BACKSPACE:
                self.state.backspace()
            elif event.unicode:
                self.state.type_letter(event.unicode)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for label, rect in self.keys:
                if rect.collidepoint(event.pos):
                    self.press(label)
                    break


    def press(self, label: str) -> None:
        if label == ENTER:
            self.submit()
        elif label == DELETE:
            self.state.backspace()
        else:
            self.state.type_letter(label)


    def submit(self) -> None:
        if self.state.finished:
            return
        if not self.state.can_submit():
            self.show_popup("Not enough letters")
            return
        guess = self.state.current
        player = self.app.player

        try:
            data = network.submit_guess(player.match_id, player.player_id, guess)
        except network.NetworkError as e:
            self.show_popup(error_text(e.error_name))
            return
        self.state.apply_result(guess, data["colors"], data["puzzle_ended"], data["solved"])
        if data.get("all_puzzles_done"):
            self.waiting_for_opponent = True
        elif data["puzzle_ended"]:
            self.clear_at = pygame.time.get_ticks() + PAUSE_MS

    def show_popup(self, text: str) -> None:
        self.popup = text
        self.popup_until = pygame.time.get_ticks() + POPUP_MS

    def handle_message(self, message: dict) -> None:
        if message["type"] == "tick" and message["phase"] == "active":
            self.seconds_left = message["seconds_left"]
        elif message["type"] == "opponent_update":
            self.opponent.apply_update(
                message["colors"],
                message["puzzle_number"],
                message["puzzle_ended"],
                message["solved_count"],
            )
            if message["puzzle_ended"]:
                self.opponent_clear_at = pygame.time.get_ticks() + PAUSE_MS
            else:
                self.opponent_clear_at = None
        elif message["type"] == "match_end":
            self.app.match_result = MatchResult(message["result"], self.state.solved_count, self.state.total_guesses)
            self.app.switch_screen(ResultsScreen)



    # Per frame functions

    def update(self) -> None:
        now = pygame.time.get_ticks()
        if self.popup and now >= self.popup_until:
            self.popup = ""
        if self.clear_at is not None and now >= self.clear_at:
            self.state.clear_board()
            self.clear_at = None
        if self.opponent_clear_at is not None and now >= self.opponent_clear_at:
            self.opponent.clear_board()
            self.opponent_clear_at = None

    
    def draw(self) -> None:
        self._draw_top_bar()
        self._draw_player_progress()
        self._draw_opponent_panel()
        self._draw_board()
        self._draw_keyboard()


    def _draw_top_bar(self) -> None:
        font = self.fonts.body
        y = int(self.height * 0.06)

        if self.seconds_left is None:
            clock = "--:--"
        else:
            clock = f"{self.seconds_left // 60}:{self.seconds_left % 60:02d}"
        text = font.render(clock, True, TEXT_COLOR)
        self.screen.blit(text, text.get_rect(center=(self.center_x, y)))

        if self.popup:
            popup = font.render(self.popup, True, ERROR_COLOR)
            self.screen.blit(popup, popup.get_rect(center=(self.center_x, int(self.height * 0.115))))
        elif self.waiting_for_opponent:
            waiting = self.fonts.keyboard_letters.render("Waiting for opponent to finish...", True, TEXT_COLOR)
            self.screen.blit(waiting, waiting.get_rect(center=(self.center_x, int(self.height * 0.115))))

    def _draw_player_progress(self) -> None:
        font = self.fonts.keyboard_letters
        line_h = font.get_linesize() * 1.2
        right = self.width - int(self.width * 0.01)
        y = int(self.height * 0.04)

        heading = font.render("Your progress:", True, TEXT_COLOR)
        self.screen.blit(heading, heading.get_rect(topright=(right - int(self.width * 0.03), y)))

        # NOTE: add total puzzle count after semester is over
        solved = font.render(f"Solved: {self.state.solved_count}", True, TEXT_COLOR)
        self.screen.blit(solved, solved.get_rect(topright=(right - int(self.width * 0.03), y + line_h)))

        # NOTE: Figure this out after this semester is over
        # guesses = font.render(f"Total Guesses: ", True, TEXT_COLOR)
        # self.screen.blit(guesses, guesses.get_rect(topright=(right - int(self.width * 0.03), y + (line_h * 2))))

        puzzle = font.render(f"Puzzle {self.state.puzzle_number}", True, TEXT_COLOR)
        self.screen.blit(puzzle, puzzle.get_rect(topright=(right - int(self.width * 0.03), y + (line_h * 2))))


    def _draw_board(self) -> None:
        rows = self.state.rows
        for row in range(MAX_GUESSES):
            for col in range(WORD_LENGTH):
                rect = pygame.Rect(
                    self.board_left + col * (self.tile + self.gap),
                    self.board_top + row * (self.tile + self.gap),
                    self.tile,
                    self.tile,
                )
                letter, color = "", None
                if row < len(rows):
                    word, colors = rows[row]
                    letter, color = word[col], TILE_COLORS[colors[col]]
                elif row == len(rows) and not self.state.finished and col < len(self.state.current):
                    letter = self.state.current[col]

                if color:
                    pygame.draw.rect(self.screen, color, rect, border_radius=4)
                else:
                    outline = TYPED_OUTLINE if letter else EMPTY_OUTLINE
                    pygame.draw.rect(self.screen, outline, rect, width=2, border_radius=4)
                if letter:
                    char = self.fonts.guess_tiles.render(letter, True, TEXT_COLOR)
                    self.screen.blit(char, char.get_rect(center=rect.center))

    def _draw_opponent_panel(self) -> None:
        font = self.fonts.keyboard_letters
        line_h = font.get_linesize() * 1.2
        x = int(self.width * 0.03)
        y = int(self.height * 0.04)
        grid_offset = int(self.width * 0.03)

        title = font.render("Opponent progress:", True, TEXT_COLOR)
        self.screen.blit(title, (x, y))

        solved = font.render(f"Solved: {self.opponent.solved_count}", True, TEXT_COLOR)
        self.screen.blit(solved, (x, y + line_h))

        # guesses = font.render(f"Total Guesses: ", True, TEXT_COLOR)
        # self.screen.blit(guesses, (x, y + (line_h * 2)))

        puzzle = font.render(f"Puzzle {self.opponent.puzzle_number}", True, TEXT_COLOR)
        self.screen.blit(puzzle, (x, y + (line_h * 2)))

        grid_top = y + (line_h * 3.25)
        step = self.mini_tile + self.mini_gap
        for row in range(MAX_GUESSES):
            for col in range(WORD_LENGTH):
                rect = pygame.Rect(x + grid_offset + col * step, grid_top + row * step, self.mini_tile, self.mini_tile)
                if row < len(self.opponent.rows):
                    color = TILE_COLORS[self.opponent.rows[row][col]]
                    pygame.draw.rect(self.screen, color, rect, border_radius=2)
                else:
                    pygame.draw.rect(self.screen, EMPTY_OUTLINE, rect, width=1, border_radius=2)

    def _draw_keyboard(self) -> None:
        for label, rect in self.keys:
            status = self.state.key_colors.get(label)
            color = TILE_COLORS[status] if status else BASE_KEY_COLOR
            pygame.draw.rect(self.screen, color, rect, border_radius=2)
            font = self.fonts.keyboard_others if label in (ENTER, DELETE) else self.fonts.keyboard_letters
            char = font.render(label, True, TEXT_COLOR)
            self.screen.blit(char, char.get_rect(center=rect.center))