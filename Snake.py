# Simple Snake game with pygame
# Menu: click an option | Move: arrow keys or WASD | Restart: R | Pause: P
import random
import math
import struct
from pathlib import Path
import pygame

pygame.init()
CELL, COLS, ROWS = 25, 24, 18                  # cell size, grid width, grid height
screen = pygame.display.set_mode((COLS * CELL, ROWS * CELL))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 36)
title_font = pygame.font.Font(None, 64)
button_font = pygame.font.Font(None, 34)
info_font = pygame.font.Font(None, 30)
high_score_file = Path(__file__).with_name("snake_high_score.txt")

if high_score_file.exists():
    high_score = int(high_score_file.read_text(encoding="utf-8").strip() or "0")
else:
    high_score = 0


def make_tone(frequency, duration=0.12):
    """Create a short tone without requiring external sound files."""
    sample_rate = 22050
    samples = bytearray()
    for index in range(int(sample_rate * duration)):
        envelope = 1 - index / (sample_rate * duration)
        value = int(9000 * envelope * math.sin(2 * math.pi * frequency * index / sample_rate))
        samples.extend(struct.pack("<h", value))
    return pygame.mixer.Sound(buffer=bytes(samples))


eat_sound = pause_sound = game_over_sound = None
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    eat_sound = make_tone(880)
    pause_sound = make_tone(440, 0.08)
    game_over_sound = make_tone(180, 0.35)
    sound_enabled = True
except pygame.error:
    sound_enabled = False


def play_sound(sound):
    if sound_enabled and sound is not None:
        sound.play()

# Key -> (dx, dy) direction
KEYS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}


def random_food(snake):
    """Pick a random cell that the snake is not on."""
    while True:
        food = (random.randrange(COLS), random.randrange(ROWS))
        if food not in snake:
            return food


def draw_cell(color, pos):
    x, y = pos
    pygame.draw.rect(screen, color, (x * CELL, y * CELL, CELL - 1, CELL - 1))


def draw_food(pos):
    x, y = pos
    center = (x * CELL + CELL // 2, y * CELL + CELL // 2)
    pygame.draw.circle(screen, (22, 101, 48), center, CELL // 2 - 2)
    pygame.draw.circle(screen, (34, 197, 94), center, CELL // 2 - 4)
    leaf = pygame.Rect(center[0] + 1, center[1] - 11, 8, 5)
    pygame.draw.ellipse(screen, (134, 239, 172), leaf)
    pygame.draw.line(screen, (21, 128, 61), (center[0], center[1] - 7),
                     (center[0] + 2, center[1] - 11), 2)


def draw_snake(snake, direction):
    centers = [(x * CELL + CELL // 2, y * CELL + CELL // 2) for x, y in snake]
    for head, tail in zip(centers, centers[1:]):
        pygame.draw.line(screen, (75, 29, 115), head, tail, CELL - 2)
        pygame.draw.line(screen, (139, 92, 246), head, tail, CELL - 8)

    for index, center in enumerate(centers[1:]):
        pygame.draw.circle(screen, (75, 29, 115), center, CELL // 2 - 1)
        color = (167, 139, 250) if index % 2 == 0 else (139, 92, 246)
        pygame.draw.circle(screen, color, center, CELL // 2 - 3)
        pygame.draw.circle(screen, (221, 214, 254), center, 2)

    head = centers[0]
    pygame.draw.circle(screen, (75, 29, 115), head, CELL // 2)
    pygame.draw.circle(screen, (196, 146, 255), head, CELL // 2 - 2)
    dx, dy = direction
    perpendicular = (-dy, dx)
    for side in (-1, 1):
        eye = (head[0] + dx * 3 + perpendicular[0] * side * 5,
               head[1] + dy * 3 + perpendicular[1] * side * 5)
        pygame.draw.circle(screen, (255, 255, 255), eye, 3)
        pupil = (eye[0] + dx, eye[1] + dy)
        pygame.draw.circle(screen, (0, 0, 0), pupil, 1)

    tongue_start = (head[0] + dx * 8, head[1] + dy * 8)
    tongue_tip = (head[0] + dx * 14, head[1] + dy * 14)
    pygame.draw.line(screen, (239, 68, 68), tongue_start, tongue_tip, 2)
    for side in (-1, 1):
        fork_tip = (tongue_tip[0] + dx * 3 + perpendicular[0] * side * 3,
                    tongue_tip[1] + dy * 3 + perpendicular[1] * side * 3)
        pygame.draw.line(screen, (239, 68, 68), tongue_tip, fork_tip, 2)


def draw_button(text, rect, mouse_pos):
    color = (52, 211, 153) if rect.collidepoint(mouse_pos) else (55, 75, 96)
    pygame.draw.rect(screen, color, rect, border_radius=8)
    label = button_font.render(text, True, (255, 255, 255))
    screen.blit(label, label.get_rect(center=rect.center))


def new_game():
    snake = [(12, 9), (11, 9), (11, 10), (10, 10), (10, 9), (9, 9)]
    return snake, (1, 0), (1, 0), random_food(snake), 0, False


snake, direction, next_direction, food, score, game_over = new_game()
paused = False
screen_state = "menu"
menu_buttons = [
    ("Play Game", pygame.Rect(150, 145, 300, 50), "play"),
    ("Restart Game", pygame.Rect(150, 205, 300, 50), "restart"),
    ("High Score", pygame.Rect(150, 265, 300, 50), "high_score"),
    ("Help", pygame.Rect(150, 325, 300, 50), "help"),
]
back_button = pygame.Rect(200, 365, 200, 48)
result_buttons = [
    ("Play Again", pygame.Rect(150, 285, 300, 50), "play"),
    ("Main Menu", pygame.Rect(150, 345, 300, 50), "menu"),
]

running = True
while running:
    mouse_pos = pygame.mouse.get_pos()
    # 1. Handle input
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if screen_state == "menu":
                for _, rect, action in menu_buttons:
                    if rect.collidepoint(event.pos):
                        if action in ("play", "restart"):
                            snake, direction, next_direction, food, score, game_over = new_game()
                            paused = False
                            screen_state = "game"
                        else:
                            screen_state = action
                        break
            elif screen_state in ("high_score", "help") and back_button.collidepoint(event.pos):
                screen_state = "menu"
            elif screen_state == "results":
                for _, rect, action in result_buttons:
                    if rect.collidepoint(event.pos):
                        if action == "play":
                            snake, direction, next_direction, food, score, game_over = new_game()
                            paused = False
                            screen_state = "game"
                        else:
                            screen_state = "menu"
                        break
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                screen_state = "menu"
                paused = False
            elif event.key == pygame.K_RETURN and screen_state == "menu":
                snake, direction, next_direction, food, score, game_over = new_game()
                paused = False
                screen_state = "game"
            elif event.key == pygame.K_RETURN and screen_state == "results":
                screen_state = "menu"
            elif event.key == pygame.K_r and screen_state in ("game", "results"):
                snake, direction, next_direction, food, score, game_over = new_game()
                paused = False
                screen_state = "game"
            elif event.key == pygame.K_p and screen_state == "game" and not game_over:
                paused = not paused
                play_sound(pause_sound)
            elif event.key == pygame.K_m and screen_state == "game":
                if eat_sound is not None:
                    sound_enabled = not sound_enabled
            elif event.key in KEYS and screen_state == "game":
                dx, dy = KEYS[event.key]
                # Ignore turning straight back into ourselves
                if (dx, dy) != (-direction[0], -direction[1]):
                    next_direction = (dx, dy)

    # 2. Move the snake
    if screen_state == "game" and not game_over and not paused:
        direction = next_direction
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
        hit_wall = not (0 <= head[0] < COLS and 0 <= head[1] < ROWS)
        hit_self = head in snake[:-1]           # the tail moves away, so skip it
        if hit_wall or hit_self:
            game_over = True
            play_sound(game_over_sound)
        else:
            snake.insert(0, head)               # add a new head
            if head == food:                    # ate food: keep the tail (grow)
                score += 1
                play_sound(eat_sound)
                if score > high_score:
                    high_score = score
                    high_score_file.write_text(str(high_score), encoding="utf-8")
                if len(snake) == COLS * ROWS:   # board is full, nowhere for food
                    game_over = True
                else:
                    food = random_food(snake)
            else:
                snake.pop()                     # no food: remove the tail

    if game_over and screen_state == "game":
        screen_state = "results"
        paused = False

    # 3. Draw everything
    screen.fill((0, 0, 0))
    if screen_state == "menu":
        title = title_font.render("SNAKE", True, (52, 211, 153))
        screen.blit(title, title.get_rect(center=(COLS * CELL // 2, 85)))
        for label, rect, _ in menu_buttons:
            draw_button(label, rect, mouse_pos)
    elif screen_state == "results":
        title = title_font.render("GAME OVER", True, (248, 113, 113))
        score_message = font.render(f"Your score: {score}", True, (255, 255, 255))
        best_message = info_font.render(f"High score: {high_score}", True, (203, 213, 225))
        screen.blit(title, title.get_rect(center=(COLS * CELL // 2, 100)))
        screen.blit(score_message, score_message.get_rect(center=(COLS * CELL // 2, 175)))
        screen.blit(best_message, best_message.get_rect(center=(COLS * CELL // 2, 225)))
        for label, rect, _ in result_buttons:
            draw_button(label, rect, mouse_pos)
    elif screen_state == "high_score":
        title = title_font.render("HIGH SCORE", True, (52, 211, 153))
        value = title_font.render(str(high_score), True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(COLS * CELL // 2, 145)))
        screen.blit(value, value.get_rect(center=(COLS * CELL // 2, 235)))
        draw_button("Back", back_button, mouse_pos)
    elif screen_state == "help":
        title = title_font.render("HOW TO PLAY", True, (52, 211, 153))
        screen.blit(title, title.get_rect(center=(COLS * CELL // 2, 105)))
        instructions = [
            "Move: Arrow keys or W A S D",
            "Pause: P    Restart: R",
            "Menu: Esc    Toggle sound: M",
            "Eat the green fruit to score.",
        ]
        for index, instruction in enumerate(instructions):
            line = info_font.render(instruction, True, (255, 255, 255))
            screen.blit(line, line.get_rect(center=(COLS * CELL // 2, 180 + index * 42)))
        draw_button("Back", back_button, mouse_pos)
    else:
        draw_snake(snake, direction)
        draw_food(food)
        message = f"Score: {score}"
        if game_over:
            message += "   Game over! Press R"
        screen.blit(font.render(message, True, (255, 255, 255)), (10, 10))
        if paused:
            paused_message = font.render("PAUSED - Press P to resume", True, (255, 255, 255))
            paused_rect = paused_message.get_rect(center=(COLS * CELL // 2, ROWS * CELL // 2))
            screen.blit(paused_message, paused_rect)
        sound_message = "Sound: On (M)" if sound_enabled else "Sound: Off (M)"
        screen.blit(font.render(sound_message, True, (203, 213, 225)), (10, 44))
    pygame.display.flip()

    clock.tick(8 + score // 5 if screen_state == "game" else 30)

pygame.quit()


                                        
                                    
                                    
                            
                                



