import pygame

from client.config import TEXT_COLOR, HOVER_COLOR
from client.screens.base import Screen
from client.widgets.button import Button

class ResultsScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        width, height = self.screen.get_size()
        self.center_x = width // 2
        padding = (height // 30, height // 60)
        self.home_button = Button(
            (self.center_x, int(height * 0.7)),
            "Home", self.fonts.body, TEXT_COLOR, HOVER_COLOR, padding, 3,
        )

    def heading(self) -> str:
        winner = self.app.match_result.winner # CREATE THIS
        if winner is None:
            return "It's a draw"
        # NOTE: maybe have this also say you win or lose?
        return f"{winner} wins!"

    def handle_input(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.go_home()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.home_button.check_for_input(event.pos):
                self.go_home()

    def go_home(self) -> None:
        from client.screens.home import HomeScreen
        self.app.ws.close_ws()
        self.app.switch_screen(HomeScreen)


    def draw(self) -> None:
        height = self.screen.get_height()

        title = self.fonts.heading.render("Match Over", True, TEXT_COLOR)
        self.screen.blit(title, title.get_rect(center=(self.center_x, int(height * 0.15))))

        heading = self.fonts.heading.render(self.heading(), True, TEXT_COLOR)
        self.screen.blit(heading, heading.get_rect(center=(self.center_x, int(height * 0.4))))

        solved = self.fonts.body.render(
            f"puzzles solved: {self.app.match_result.solved_count}", True, TEXT_COLOR
        )
        self.screen.blit(solved, solved.get_rect(center=(self.center_x, int(height * 0.55))))

        self.home_button.change_color(pygame.mouse.get_pos())
        self.home_button.draw(self.screen)