import pygame

from client.config import TEXT_COLOR, HOVER_COLOR
from client.screens.base import Screen
from client.widgets.button import Button

HEADINGS = {
    "win": "You win!",
    "lose": "You lose",
    "draw": "It's a draw",
}

class ResultsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        width, height = self.screen.get_size()
        self.center_x = width // 2
        padding = (height // 30, height // 60)
        self.home_button = Button(
            (self.center_x, int(height * 0.8)),
            "Home", self.fonts.body, TEXT_COLOR, HOVER_COLOR, padding, 3,
        )

    def heading(self) -> str:
        return HEADINGS.get(self.app.match_result.result, " - ")

    def handle_input(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_home()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.home_button.check_for_input(event.pos):
                self.go_home()

    def go_home(self) -> None:
        from client.screens.home import HomeScreen
        self.app.close_ws()
        self.app.switch_screen(HomeScreen)


    def draw(self) -> None:
        height = self.screen.get_height()

        title = self.fonts.heading.render("Match Over", True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(self.center_x, int(height * 0.15))))

        heading = self.fonts.heading.render(self.heading(), True, TEXT_COLOR)
        self.screen.blit(heading, heading.get_rect(center=(self.center_x, int(height * 0.4))))

        solved = self.fonts.body.render(
            f"Puzzles solved: {self.app.match_result.solved_count}", True, TEXT_COLOR
        )
        self.screen.blit(solved, solved.get_rect(center=(self.center_x, int(height * 0.55))))

        guesses = self.fonts.body.render(
            f"Total guesses: {self.app.match_result.total_guesses}", True, TEXT_COLOR
        )
        self.screen.blit(guesses, guesses.get_rect(center=(self.center_x, int(height * 0.65))))

        self.home_button.change_color(pygame.mouse.get_pos())
        self.home_button.draw(self.screen)