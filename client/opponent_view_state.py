class OpponentViewState:
    def __init__(self):
        self.rows: list[list[str]] = []
        self.puzzle_index = 0
        self.solved_count = 0
        self.finished = False


    @property
    def puzzle_number(self) -> int:
        """1-based number for display"""
        return self.puzzle_index + 1

    def apply_update(self, colors: list[str], puzzle_index: int, puzzle_ended: bool, solved_count: int) -> None:
        if self.finished: # a new guess arrived before the pause ran out
            self.clear_board()
        self.rows.append(list(colors))
        self.puzzle_index = puzzle_index
        self.solved_count = solved_count
        self.finished = puzzle_ended

    def clear_board(self) -> None:
        if self.finished:
            self.puzzle_index += 1
        self.rows = []
        self.finished = False