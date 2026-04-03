# Group#: A2
# Student Names: Jiayi Chen, Hanlin Yu

"""
    This program implements a variety of the snake
    game (https://en.wikipedia.org/wiki/Snake_(video_game_genre))
"""

import threading
import queue        # the thread-safe queue from Python standard library
from tkinter import Tk, Canvas, Button
import random
import time


class Gui():
    """
        This class takes care of the game's graphic user interface (gui)
        creation and termination.
    """
    def __init__(self):
        """
            The initializer instantiates the main window and
            creates the starting icons for the snake and the prey,
            and displays the initial gamer score.
        """
        # some GUI constants
        scoreTextXLocation = 60
        scoreTextYLocation = 15
        textColour = "white"

        # instantiate and create gui
        self.root = Tk()
        self.canvas = Canvas(
            self.root,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            bg=BACKGROUND_COLOUR
        )
        self.canvas.pack()

        # create starting game icons for snake and the prey
        self.snakeIcon = self.canvas.create_line(
            (0, 0), (0, 0), fill=ICON_COLOUR, width=SNAKE_ICON_WIDTH
        )
        self.preyIcon = self.canvas.create_rectangle(
            0, 0, 0, 0, fill=ICON_COLOUR, outline=ICON_COLOUR
        )

        # display starting score of 0
        self.score = self.canvas.create_text(
            scoreTextXLocation,
            scoreTextYLocation,
            fill=textColour,
            text='Your Score: 0',
            font=("Helvetica", "11", "bold")
        )

        # binding the arrow keys to be able to control the snake
        for key in ("Left", "Right", "Up", "Down"):
            self.root.bind(f"<Key-{key}>", game.whenAnArrowKeyIsPressed)

    def gameOver(self):
        """
            This method is used at the end to display a
            game over button.
        """
        gameOverButton = Button(
            self.canvas,
            text="Game Over!",
            height=3,
            width=10,
            font=("Helvetica", "14", "bold"),
            command=self.root.destroy
        )
        self.canvas.create_window(200, 100, anchor="nw", window=gameOverButton)


class QueueHandler():
    """
        This class implements the queue handler for the game.
    """
    def __init__(self):
        self.queue = gameQueue
        self.gui = gui
        self.queueHandler()

    def queueHandler(self):
        '''
            This method handles the queue by constantly retrieving
            tasks from it and accordingly taking the corresponding
            action.
            A task could be: game_over, move, prey, score.
            Each item in the queue is a dictionary whose key is
            the task type (for example, "move") and its value is
            the corresponding task value.
            If the queue.empty exception happens, it schedules
            to call itself after a short delay.
        '''
        try:
            while True:
                task = self.queue.get_nowait()
                if "game_over" in task:
                    gui.gameOver()
                elif "move" in task:
                    points = [x for point in task["move"] for x in point]
                    gui.canvas.coords(gui.snakeIcon, *points)
                elif "prey" in task:
                    gui.canvas.coords(gui.preyIcon, *task["prey"])
                elif "score" in task:
                    gui.canvas.itemconfigure(
                        gui.score, text=f"Your Score: {task['score']}"
                    )
                self.queue.task_done()
        except queue.Empty:
            gui.root.after(100, self.queueHandler)


class Game():
    '''
        This class implements most of the game functionalities.
    '''
    def __init__(self):
        """
           This initializer sets the initial snake coordinate list, movement
           direction, and arranges for the first prey to be created.
        """
        self.queue = gameQueue
        self.score = 0

        # starting length and location of the snake
        # note that it is a list of tuples, each being an
        # (x, y) tuple. Initially its size is 5 tuples.
        self.snakeCoordinates = [
            (495, 55), (485, 55), (475, 55), (465, 55), (455, 55)
        ]

        # initial direction of the snake
        self.direction = "Left"
        self.gameNotOver = True

        # store prey rectangle coordinates: (x1, y1, x2, y2)
        self.preyCoordinates = (0, 0, 0, 0)

        self.createNewPrey()

    def superloop(self) -> None:
        """
            This method implements a main loop
            of the game. It constantly generates "move"
            tasks to cause the constant movement of the snake.
            Use the SPEED constant to set how often the move tasks
            are generated.
        """
        SPEED = 0.15     # speed of snake updates (sec) -> change smaller to make the snake move faster
        while self.gameNotOver:     # main loop of the game
            self.move()
            time.sleep(SPEED)   # update the board every SPEED seconds

    def whenAnArrowKeyIsPressed(self, e) -> None:
        """
            This method is bound to the arrow keys
            and is called when one of those is clicked.
            It sets the movement direction based on
            the key that was pressed by the gamer.
            Use as is.
        """
        currentDirection = self.direction
        # ignore invalid keys
        if (currentDirection == "Left" and e.keysym == "Right" or
            currentDirection == "Right" and e.keysym == "Left" or
            currentDirection == "Up" and e.keysym == "Down" or
            currentDirection == "Down" and e.keysym == "Up"):
            return
        self.direction = e.keysym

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
        newSnakeCoordinate = self.calculateNewCoordinates() # calculate new head coordinates based on current direction and current head coordinates

        # add new head coordinates to the snake coordinates list
        self.snakeCoordinates.append(newSnakeCoordinate)

        headX, headY = newSnakeCoordinate # get head coordinates from newSnakeCoordinate
        preyX1, preyY1, preyX2, preyY2 = self.preyCoordinates # get prey rectangle coordinates from self.preyCoordinates

        # prey-capture rule:
        # prey is captured if the snake head center enters the prey rectangle, which is expanded by half snake width.
        halfSnakeWidth = SNAKE_ICON_WIDTH / 2
        captured = (
            preyX1 - halfSnakeWidth <= headX <= preyX2 + halfSnakeWidth and
            preyY1 - halfSnakeWidth <= headY <= preyY2 + halfSnakeWidth
        )

        # if captured, increase score, update score on GUI, and create new prey
        if captured:
            self.score += 1
            self.queue.put({"score": self.score})
            self.createNewPrey()
        else: # otherwise, if not captured, the snake moves without growing, so we remove the tail coordinates from the snake coordinates list
            # normal movement: remove tail
            self.snakeCoordinates.pop(0)

        self.isGameOver(newSnakeCoordinate)

        # update snake on GUI
        self.queue.put({"move": self.snakeCoordinates})

    def calculateNewCoordinates(self) -> tuple:
        """
            This method calculates and returns the new
            coordinates to be added to the snake
            coordinates list based on the movement
            direction and the current coordinate of
            head of the snake.
            It is used by the move() method.
        """
        lastX, lastY = self.snakeCoordinates[-1] # get current head coordinates from the last element of the snake coordinates list

        # calculate new head coordinates based on current direction and current head coordinates
        if self.direction == "Left":
            return (lastX - 10, lastY)
        elif self.direction == "Right":
            return (lastX + 10, lastY)
        elif self.direction == "Up":
            return (lastX, lastY - 10)
        elif self.direction == "Down":
            return (lastX, lastY + 10)

        return (lastX, lastY)

    def isGameOver(self, snakeCoordinates) -> None:
        """
            This method checks if the game is over by
            checking if now the snake has passed any wall
            or if it has bit itself.
            If that is the case, it updates the gameNotOver
            field and also adds a "game_over" task to the queue.
        """
        x, y = snakeCoordinates
        halfSnakeWidth = SNAKE_ICON_WIDTH / 2

        # gameover rule check 1: snake hits the wall if its head center goes beyond the walls, which is expanded by half snake width
        hitWall = (
            x < halfSnakeWidth or
            x > WINDOW_WIDTH - halfSnakeWidth or
            y < halfSnakeWidth or
            y > WINDOW_HEIGHT - halfSnakeWidth
        )

        # gameover rule check 2: snake hits itself if its head coordinates are the same as any of its body coordinates (excluding the head)
        hitSelf = snakeCoordinates in self.snakeCoordinates[:-1]
        
        # fail check 1 or 2, game over
        if hitWall or hitSelf:
            self.gameNotOver = False
            self.queue.put({"game_over": True})

    def createNewPrey(self) -> None:
        """
            This methods picks an x and a y randomly as the coordinate
            of the new prey and uses that to calculate the
            coordinates (x - 5, y - 5, x + 5, y + 5). [you need to replace 5 with a constant]
            It then adds a "prey" task to the queue with the calculated
            rectangle coordinates as its value. This is used by the
            queue handler to represent the new prey.
            To make playing the game easier, set the x and y to be THRESHOLD
            away from the walls.
        """
        THRESHOLD = 15   # sets how close prey can be to borders
        halfPreyWidth = PREY_ICON_WIDTH // 2

        # keep generating random coordinates for the prey until it does not overlap with the snake body, then set preyCoordinates and add prey task to queue
        while True:
            x = random.randint(THRESHOLD, WINDOW_WIDTH - THRESHOLD)
            y = random.randint(THRESHOLD, WINDOW_HEIGHT - THRESHOLD)
            
            # calculate prey rectangle coordinates based on the random x and y, and the prey icon width
            rectangleCoordinates = (
                x - halfPreyWidth,
                y - halfPreyWidth,
                x + halfPreyWidth,
                y + halfPreyWidth
            )

            # avoid spawning prey directly on top of the snake body
            overlapWithSnake = False
            for snakeX, snakeY in self.snakeCoordinates:
                if (abs(snakeX - x) <= (SNAKE_ICON_WIDTH / 2 + halfPreyWidth) and
                    abs(snakeY - y) <= (SNAKE_ICON_WIDTH / 2 + halfPreyWidth)):
                    overlapWithSnake = True
                    break
            # if not overlap with snake, set preyCoordinates and add prey task to queue, then break the loop; otherwise, repeat the loop to find another random coordinate for the prey
            if not overlapWithSnake:
                self.preyCoordinates = rectangleCoordinates
                self.queue.put({"prey": rectangleCoordinates})
                break


if __name__ == "__main__":
    # some constants for our GUI
    WINDOW_WIDTH = 500
    WINDOW_HEIGHT = 300
    SNAKE_ICON_WIDTH = 15
    PREY_ICON_WIDTH = 10

    BACKGROUND_COLOUR = "green"   # you may change this colour if you wish
    ICON_COLOUR = "yellow"        # you may change this colour if you wish

    # instantiate a queue object using python's queue class
    gameQueue = queue.Queue()

    game = Game()        # instantiate the game object
    gui = Gui()          # instantiate the game user interface
    QueueHandler()       # instantiate the queue handler

    # start a thread with the main loop of the game
    threading.Thread(target=game.superloop, daemon=True).start()

    # start the GUI's own event loop
    gui.root.mainloop()