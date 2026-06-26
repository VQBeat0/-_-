import random
import os

class Model:
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.matrix = [[0] * cols for _ in range(rows)]
        total = rows * cols
        ones = min(int(round(total * 0.1)), total - 1)
        row3 = random.randint(0, rows - 1)
        self.pos3 = (row3, 1)
        all_positions = [(r, c) for r in range(rows) for c in range(cols)]
        all_positions.remove(self.pos3)
        if ones > 0:
            for r, c in random.sample(all_positions, ones):
                self.matrix[r][c] = 1
        r, c = self.pos3
        self.matrix[r][c] = 3

    def get_matrix(self):
        return self.matrix

    def move(self, dr, dc):
        r, c = self.pos3
        nr, nc = r + dr, c + dc
        if 0 <= nr < self.rows and 0 <= nc < self.cols and self.matrix[nr][nc] != 1:
            self.matrix[r][c] = 0
            self.matrix[nr][nc] = 3
            self.pos3 = (nr, nc)
            return True
        if nr == 9:
            self.pos3 = (0, nc)
        return False


class View:
    @staticmethod
    def clear():
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def show(matrix):
        for row in matrix:
            print(' '.join(f'{x:2}' for x in row))
        print()

    @staticmethod
    def get_command():
        return input("W/A/S/D/Q: ").lower()


def main():
    rows = 10
    cols = 10

    model = Model(rows, cols)
    view = View()

    view.clear()
    print("WASD – движение, Q – выход")
    view.show(model.get_matrix())

    while True:
        cmd = view.get_command()
        if cmd == 'q':
            print("Выход.")
            break

        moved = False
        if cmd == 'w':
            moved = model.move(-1, 0)
        elif cmd == 'a':
            moved = model.move(0, -1)
        elif cmd == 's':
            moved = model.move(1, 0)
        elif cmd == 'd':
            moved = model.move(0, 1)
        else:
            continue

        if moved:
            view.clear()
            print("WASD – движение, Q – выход")
            view.show(model.get_matrix())


if __name__ == "__main__":
    main()