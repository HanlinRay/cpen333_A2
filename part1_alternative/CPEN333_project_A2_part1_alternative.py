# Group#: A2
# Student Names: Hanlin Yu, Jiayi Chen

# Alternative approach: this version replaces the Tkinter GUI with Pygame
# while keeping the original multithreaded and queue-based structure.

"""
    This program implements a variety of the snake
    game (https://en.wikipedia.org/wiki/Snake_(video_game_genre))
    using Pygame instead of Tkinter.
"""

import threading
import queue        # the thread-safe queue from Python standard library
import random
import time
import pygame # for the GUI instead of Tkinter


class Gui():
    """
        This class takes care of the game's graphic user interface (gui)
        creation and termination.
    """
    def __init__(self) -> None:
        """
            The initializer creates the Pygame window and stores the
            current game state that will be drawn on the screen.
        """
        pygame.init()
        pygame.font.init()

        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Snake Game - Pygame Alternative")

        self.clock = pygame.time.Clock()
        self.scoreFont = pygame.font.SysFont("Helvetica", 22, bold=True)
        self.gameOverFont = pygame.font.SysFont("Helvetica", 32, bold=True)

        # Current GUI state
        self.snakeCoordinates: list[tuple[int, int]] = []
        self.preyCoordinates: tuple[int, int, int, int] = (0, 0, 0, 0)
        self.score: int = 0
        self.gameOverFlag: bool = False

    def draw(self) -> None:
        """
            Draw the snake, prey, score, and game-over message.
        """
        self.screen.fill(BACKGROUND_COLOUR)

        # Draw prey
        x1, y1, x2, y2 = self.preyCoordinates
        preyRect = pygame.Rect(x1, y1, x2 - x1, y2 - y1)
        pygame.draw.rect(self.screen, ICON_COLOUR, preyRect)

        # Draw snake
        if len(self.snakeCoordinates) >= 2:
            pygame.draw.lines(
                self.screen,
                ICON_COLOUR,
                False,
                self.snakeCoordinates,
                SNAKE_ICON_WIDTH
            )
        elif len(self.snakeCoordinates) == 1:
            pygame.draw.circle(
                self.screen,
                ICON_COLOUR,
                self.snakeCoordinates[0],
                SNAKE_ICON_WIDTH // 2
            )

        # Draw score
        scoreSurface = self.scoreFont.render(
            f"Your Score: {self.score}", True, TEXT_COLOUR
        )
        self.screen.blit(scoreSurface, (15, 10))

        # Draw game over text
        if self.gameOverFlag:
            gameOverSurface = self.gameOverFont.render(
                "Game Over!", True, TEXT_COLOUR
            )
            hintSurface = self.scoreFont.render(
                "Close the window to exit.", True, TEXT_COLOUR
            )

            gameOverRect = gameOverSurface.get_rect(
                center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 20)
            )
            hintRect = hintSurface.get_rect(
                center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20)
            )

            self.screen.blit(gameOverSurface, gameOverRect)
            self.screen.blit(hintSurface, hintRect)

        pygame.display.flip()

    def gameOver(self) -> None:
        """
            This method is used at the end to display a
            game over message.
        """
        self.gameOverFlag = True


class QueueHandler():
    """
        This class implements the queue handler for the game.
    """
    def __init__(self) -> None:
        self.queue: queue.Queue = gameQueue
        self.gui: Gui = gui

    def queueHandler(self) -> None:
        '''
            This method handles the queue by constantly retrieving
            tasks from it and accordingly taking the corresponding
            action.
            A task could be: game_over, move, prey, score.
            Each item in the queue is a dictionary whose key is
            the task type (for example, "move") and its value is
            the corresponding task value.
        '''
        try:
            while True:
                task = self.queue.get_nowait()

                if "game_over" in task:
                    self.gui.gameOver()
                elif "move" in task:
                    self.gui.snakeCoordinates = task["move"]
                elif "prey" in task:
                    self.gui.preyCoordinates = task["prey"]
                elif "score" in task:
                    self.gui.score = task["score"]

                self.queue.task_done()
        except queue.Empty:
            return


class Game():
    '''
        This class implements most of the game functionalities.
    '''
    def __init__(self) -> None:
        """
           This initializer sets the initial snake coordinate list, movement
           direction, and arranges for the first prey to be created.
        """
        self.queue: queue.Queue = gameQueue
        self.score: int = 0
        # starting length and location of the snake
        # note that it is a list of tuples, each being an
        # (x, y) tuple. Initially its size is 5 tuples.
        self.snakeCoordinates: list[tuple[int, int]] = [
            (495, 55), (485, 55), (475, 55), (465, 55), (455, 55)
        ]
        # initial direction of the snake
        self.direction: str = "Left"
        self.gameNotOver: bool = True
        self.preyCoordinates: tuple[int, int, int, int] = (0, 0, 0, 0)

        self.createNewPrey()
        self.queue.put({"move": list(self.snakeCoordinates)})
        self.queue.put({"score": self.score})

    def superloop(self) -> None:
        """
            This method implements a main loop
            of the game. It constantly generates "move"
            tasks to cause the constant movement of the snake.
            Use the SPEED constant to set how often the move tasks
            are generated.
        """
        SPEED = 0.15     # speed of snake updates (sec)
        while self.gameNotOver:
            self.move()
            time.sleep(SPEED)

    def whenAnArrowKeyIsPressed(self, direction: str) -> None:
        """
            This method is called when one of the arrow directions
            is pressed in the Pygame event loop.
            It sets the movement direction based on the key.
        """
        currentDirection = self.direction
        # ignore invalid reverse direction
        if (currentDirection == "Left" and direction == "Right" or
            currentDirection == "Right" and direction == "Left" or
            currentDirection == "Up" and direction == "Down" or
            currentDirection == "Down" and direction == "Up"):
            return
        self.direction = direction

    def move(self) -> None:
        """
            This method implements what is needed to be done
            for the movement of the snake.
            It generates a new snake coordinate.
            If based on this new movement, the prey has been
            captured, it adds a task to the queue for the updated
            score and also creates a new prey.
            It also calls a corresponding method to check if
            the game should be over.
            The snake coordinates list (representing its length
            and position) should be correctly updated.
        """
        NewSnakeCoordinates = self.calculateNewCoordinates()

        headX, headY = NewSnakeCoordinates
        preyX = (self.preyCoordinates[0] + self.preyCoordinates[2]) / 2
        preyY = (self.preyCoordinates[1] + self.preyCoordinates[3]) / 2

        preyCaptured = (
            abs(headX - preyX) < (SNAKE_ICON_WIDTH + PREY_ICON_WIDTH) / 2 and
            abs(headY - preyY) < (SNAKE_ICON_WIDTH + PREY_ICON_WIDTH) / 2
        )

        # If the snake does not eat the prey, remove the tail first.
        if not preyCaptured:
            self.snakeCoordinates.pop(0)

        self.isGameOver(NewSnakeCoordinates)
        if not self.gameNotOver:
            return

        self.snakeCoordinates.append(NewSnakeCoordinates)

        if preyCaptured:
            self.score += 1
            self.queue.put({"score": self.score})
            self.createNewPrey()

        self.queue.put({"move": list(self.snakeCoordinates)})

    def calculateNewCoordinates(self) -> tuple[int, int]:
        """
            This method calculates and returns the new
            coordinates to be added to the snake
            coordinates list based on the movement
            direction and the current coordinate of
            head of the snake.
            It is used by the move() method.
        """
        lastX, lastY = self.snakeCoordinates[-1]

        if self.direction == "Left":
            return (lastX - SNAKE_ICON_WIDTH, lastY)
        elif self.direction == "Right":
            return (lastX + SNAKE_ICON_WIDTH, lastY)
        elif self.direction == "Up":
            return (lastX, lastY - SNAKE_ICON_WIDTH)
        else:
            return (lastX, lastY + SNAKE_ICON_WIDTH)

    def isGameOver(self, snakeCoordinates: tuple[int, int]) -> None:
        """
            This method checks if the game is over by
            checking if now the snake has passed any wall
            or if it has bit itself.
            If that is the case, it updates the gameNotOver
            field and also adds a "game_over" task to the queue.
        """
        x, y = snakeCoordinates

        hitWall = (x < 0 or x >= WINDOW_WIDTH or
                   y < 0 or y >= WINDOW_HEIGHT)

        bitSelf = snakeCoordinates in self.snakeCoordinates

        if hitWall or bitSelf:
            self.gameNotOver = False
            self.queue.put({"game_over": True})

    def createNewPrey(self) -> None:
        """
            This methods picks an x and a y randomly as the coordinate
            of the new prey and uses that to calculate the
            coordinates based on PREY_ICON_WIDTH.
            It then adds a "prey" task to the queue with the calculated
            rectangle coordinates as its value.
            To make playing the game easier, set the x and y to be THRESHOLD
            away from the walls.
            Also add a check to make sure the new prey does not overlap with any snake segment that already exists.
        """
        THRESHOLD = 15
        halfPrey = PREY_ICON_WIDTH // 2
        halfSnake = SNAKE_ICON_WIDTH / 2

        while True:
            x = random.randint(THRESHOLD, WINDOW_WIDTH - THRESHOLD)
            y = random.randint(THRESHOLD, WINDOW_HEIGHT - THRESHOLD)

            # check whether this prey overlaps with any snake segment
            overlapWithSnake = False
            for snakeX, snakeY in self.snakeCoordinates:
                if (abs(snakeX - x) <= (halfSnake + halfPrey) and
                    abs(snakeY - y) <= (halfSnake + halfPrey)):
                    overlapWithSnake = True
                    break
            # if it does not overlap with any snake segment, we can place the prey here
            if not overlapWithSnake:
                preyCoords = (
                    x - halfPrey,
                    y - halfPrey,
                    x + halfPrey,
                    y + halfPrey
                )
                self.preyCoordinates = preyCoords
                self.queue.put({"prey": preyCoords})
                break


if __name__ == "__main__":
    # some constants for our GUI
    WINDOW_WIDTH = 500
    WINDOW_HEIGHT = 300
    SNAKE_ICON_WIDTH = 15
    PREY_ICON_WIDTH = 10

    # Pygame uses RGB colour tuples instead of Tkinter colour names
    BACKGROUND_COLOUR = (0, 128, 0)   # green
    ICON_COLOUR = (255, 255, 0)       # yellow
    TEXT_COLOUR = (255, 255, 255)     # white

    gameQueue = queue.Queue()     # instantiate a queue object

    game = Game()        # instantiate the game object
    gui = Gui()          # instantiate the game user interface
    queueHandler = QueueHandler()

    # start a thread with the main loop of the game
    threading.Thread(target=game.superloop, daemon=True).start()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and game.gameNotOver:
                if event.key == pygame.K_LEFT:
                    game.whenAnArrowKeyIsPressed("Left")
                elif event.key == pygame.K_RIGHT:
                    game.whenAnArrowKeyIsPressed("Right")
                elif event.key == pygame.K_UP:
                    game.whenAnArrowKeyIsPressed("Up")
                elif event.key == pygame.K_DOWN:
                    game.whenAnArrowKeyIsPressed("Down")

        queueHandler.queueHandler()
        gui.draw()
        gui.clock.tick(60)

    pygame.quit()