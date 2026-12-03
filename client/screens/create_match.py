import pygame
from client.config import (
    TEXT_COLOR, 
    HOVER_COLOR,
    DEFAULT_DURATION,
    DURATION_CHOICES,
    DEFAULT_WORD_COUNT,
    MIN_WORD_COUNT,
    MAX_WORD_COUNT,
    NAME_MAX_LENGTH,
    ERROR_COLOR,
)
from client import network
from client.network import NetworkError
from client.error_messages import error_text
from client.models import Player
from client.screens.base import Screen
from client.screens.waiting_room import WaitingRoomScreen
from client.widgets.button import Button
from client.widgets.text_input import TextInput

HOLD_DELAY_MS = 400
REPEAT_MS = 100

class CreateMatchScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        width, height = self.screen.get_size()
        font = self.fonts.body
        padding = (height // 30, height // 60)
        self.center_x = width // 2
        self.duration = DEFAULT_DURATION
        self.word_count = DEFAULT_WORD_COUNT
        self.name_input = TextInput((self.center_x, int(height * 0.3)), int(width * 0.4), font, "Your name", NAME_MAX_LENGTH)

        last = len(DURATION_CHOICES) - 1
        self.duration_buttons = [
            (
                seconds, 
                Button((int(width * (0.2 + 0.6 * i / last)), int(height * 0.5)), f"{seconds // 60} min", font, TEXT_COLOR, HOVER_COLOR, padding, 3)
            )
            for i, seconds in enumerate(DURATION_CHOICES)
        ]
        stepper_y = int(height * 0.7)
        self.stepper_y = stepper_y
        self.minus_button = Button(
            (self.center_x - int(width * 0.15), stepper_y), "-", font, TEXT_COLOR, HOVER_COLOR, padding, 3
        )
        self.plus_button = Button(
            (self.center_x + int(width * 0.15), stepper_y), "+", font, TEXT_COLOR, HOVER_COLOR, padding, 3
        )
        self.create_button = Button(
            (self.center_x, int(height * 0.9)),
            "Create",
            font,
            TEXT_COLOR,
            HOVER_COLOR,
            padding,
            3
        )
        self.back_button = Button(
            (int(width * 0.1), int(height * 0.9)),
            "Back",
            font,
            TEXT_COLOR,
            HOVER_COLOR,
            padding,
            3
        )
        self.error = ""
        self.held_step = 0
        self.next_repeat_at = 0


    def step_word_count(self, delta: int) -> None:
        self.word_count = max(MIN_WORD_COUNT, min(MAX_WORD_COUNT, self.word_count + delta))

    def update(self) -> None:
        if self.held_step:
            now = pygame.time.get_ticks()
            if now >= self.next_repeat_at:
                self.step_word_count(self.held_step)
                self.next_repeat_at = now + REPEAT_MS


    def handle_input(self, event) -> None:
        self.name_input.handle_text_input(event)
        
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                self.submit()
            elif event.key == pygame.K_ESCAPE:
                self.back()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for seconds, button in self.duration_buttons:
                if button.check_for_input(event.pos):
                    self.duration = seconds
            step = 0
            if self.minus_button.check_for_input(event.pos):
                step = -1
            elif self.plus_button.check_for_input(event.pos):
                step = 1
            if step:
                self.step_word_count(step)
                self.held_step = step
                self.next_repeat_at = pygame.time.get_ticks() + HOLD_DELAY_MS
            if self.create_button.check_for_input(event.pos):
                self.submit()
            elif self.back_button.check_for_input(event.pos):
                self.back()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.held_step = 0


    def back(self) -> None:
        from client.screens.home import HomeScreen  # local import avoids a cycle
        self.app.switch_screen(HomeScreen)


    def submit(self) -> None:
        name = self.name_input.text.strip()
        if not name:
            self.error = "Enter a name"
            return 
        try:
            data = network.create_match(name, self.duration, self.word_count)
        except NetworkError as e:
            self.error = error_text(e.error_name)
            return
        self.error = ""
        self.app.player = Player(name, data["player_id"], data["match_id"])
        self.app.switch_screen(WaitingRoomScreen)
    

    def draw(self) -> None:
        heading = self.fonts.heading.render("Create Match", True, TEXT_COLOR)
        self.screen.blit(heading, heading.get_rect(center=(self.center_x, int(self.screen.get_height() * 0.15))))
        self.name_input.draw(self.screen)

        mouse = pygame.mouse.get_pos()
        for seconds, button in self.duration_buttons:
            button.change_color(mouse)
            button.draw(self.screen)
            if seconds == self.duration:
                pygame.draw.rect(self.screen, TEXT_COLOR, button.rect.inflate(10, 10), width=2, border_radius=12)

        label = self.fonts.body.render(f"Words: {self.word_count}", True, TEXT_COLOR)
        self.screen.blit(label, label.get_rect(center=(self.center_x, self.stepper_y)))

        for button in (self.create_button, self.back_button, self.minus_button, self.plus_button):
            button.change_color(mouse)
            button.draw(self.screen)

        if self.error:
            text = self.fonts.body.render(self.error, True, ERROR_COLOR)
            self.screen.blit(text, text.get_rect(center=(self.center_x, int(self.screen.get_height() * 0.8))))