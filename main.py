import arcade
import enum
from arcade.camera import Camera2D
from pyglet.graphics import Batch

SCREEN_W = 1280
SCREEN_H = 720
MAX_SCREEN_W = 2000
MAX_SCREEN_H = 1000
TITLE = "Прыгскокология"

# Физика и движение
GRAVITY = 7            # Пикс/с^2
MOVE_SPEED = 6          # Пикс/с
JUMP_SPEED = 40          # Начальный импульс прыжка, пикс/с
LADDER_SPEED = 3        # Скорость по лестнице

# Качество жизни прыжка
COYOTE_TIME = 0.08        # Сколько после схода с платформы можно ещё прыгнуть
JUMP_BUFFER = 0.12        # Если нажали прыжок чуть раньше приземления, мы его «запомним» (тоже лайфхак для улучшения качества жизни игрока)
MAX_JUMPS = 1             # С двойным прыжком всё лучше, но не сегодня

# Камера
CAMERA_LERP = 0.12        # Плавность следования камеры
WORLD_COLOR = arcade.color.SKY_BLUE

# Меню
class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.BLUE_GRAY  # Фон для меню

        self.batch = Batch()
        self.main_text = arcade.Text("Главное Меню", self.window.width / 2, self.window.height / 2 + 50,
                                     arcade.color.WHITE, font_size=40, anchor_x="center", batch=self.batch)
        self.space_text = arcade.Text("Нажми SPACE, чтобы начать!", self.window.width / 2, self.window.height / 2 - 50,
                                      arcade.color.WHITE, font_size=20, anchor_x="center", batch=self.batch)

    def on_draw(self):
        self.clear()
        self.batch.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            game_view = GameView()  # Создаём игровой вид
            game_view.setup()
            self.window.show_view(game_view)  # Переключаем

# Меню
class GameOverView(arcade.View):
    def __init__(self, is_win, score):
        super().__init__()
        self.background_color = arcade.color.BLUE_GRAY  # Фон для меню

        self.batch = Batch()
        self.main_text = arcade.Text(("Вы победили" if is_win else "Вы проиграли"), self.window.width / 2, self.window.height / 2 + 50,
                                     arcade.color.WHITE, font_size=40, anchor_x="center", batch=self.batch)
        self.score_text = arcade.Text(f"Ваш счет {score}", self.window.width / 2,
                                      self.window.height / 2,
                                      arcade.color.WHITE, font_size=25, anchor_x="center", batch=self.batch)
        self.space_text = arcade.Text("Нажми SPACE, чтобы начать снова!", self.window.width / 2, self.window.height / 2 - 50,
                                      arcade.color.WHITE, font_size=15, anchor_x="center", batch=self.batch)

    def on_draw(self):
        self.clear()
        self.batch.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            game_view = GameView()  # Создаём игровой вид
            game_view.setup()
            self.window.show_view(game_view)  # Переключаем

class FaceDirection(enum.Enum):
    LEFT = 0
    RIGHT = 1

# Спрайт героя
class Player(arcade.Sprite):

    def __init__(self, spawn_x, spawn_y):
        super().__init__()
        self.idle_texture = arcade.load_texture(
            ":resources:/images/animated_characters/male_person/malePerson_idle.png")
        self.texture = self.idle_texture

        self.walk_textures = []
        for i in range(0, 8):
            texture = arcade.load_texture(f":resources:/images/animated_characters/male_person/malePerson_walk{i}.png")
            self.walk_textures.append(texture)

        self.current_texture = 0
        self.texture_change_time = 0
        self.texture_change_delay = 0.1  # секунд на кадр

        self.is_walking = False  # Никуда не идём
        self.face_direction = FaceDirection.RIGHT  # и смотрим вправо
        self.center_x = spawn_x
        self.center_y = spawn_y

        self.jumps_left = MAX_JUMPS

    # def reset(self, spawn_point):
    #     self.center_x, self.center_y = spawn_point
    #     self.change_x = 0
    #     self.change_y = 0
    #     self.jumps_left = MAX_JUMPS

    def move(self, left, right):
        dx, dy = 0, 0
        self.is_walking = True
        if left:
            self.face_direction = FaceDirection.LEFT
            self.change_x = -MOVE_SPEED

        elif right:
            self.face_direction = FaceDirection.RIGHT
            self.change_x = MOVE_SPEED

        else:
            self.is_walking = False
            self.change_x = 0

        self.center_x = max(self.width / 2, min(MAX_SCREEN_W - self.width / 2, self.center_x))
        self.center_y = max(self.height / 2, min(MAX_SCREEN_H - self.height / 2, self.center_y))

    # Обновление анимации
    def update_animation(self, delta_time: float = 1 / 60):
        if self.is_walking:
            self.texture_change_time += delta_time
            if self.texture_change_time >= self.texture_change_delay:
                self.texture_change_time = 0
                self.current_texture += 1
                if self.current_texture >= len(self.walk_textures):
                    self.current_texture = 0
                # Поворачиваем текстуру в зависимости от направления взгляда
                if self.face_direction == FaceDirection.RIGHT:
                    self.texture = self.walk_textures[self.current_texture]
                else:
                    self.texture = self.walk_textures[self.current_texture].flip_horizontally()

        else:
            # Если не идём, то просто показываем текстуру покоя
            # и поворачиваем её в зависимости от направления взгляда
            if self.face_direction == FaceDirection.RIGHT:
                self.texture = self.idle_texture
            else:
                self.texture = self.idle_texture.flip_horizontally()

class GameView(arcade.View):
    def __init__(self):
        super().__init__()
        arcade.set_background_color(WORLD_COLOR)

        # Камеры
        self.world_camera = Camera2D()
        self.gui_camera = Camera2D()

        # Списки спрайтов
        self.player_list = arcade.SpriteList()
        self.walls = arcade.SpriteList(use_spatial_hash=True)
        self.coins = arcade.SpriteList()
        self.hazards = arcade.SpriteList()
        self.exit = arcade.SpriteList()

        # Звуки
        self.coin_sound = arcade.load_sound(":resources:sounds/coin1.wav")
        self.jump_sound = arcade.load_sound(":resources:sounds/jump1.wav")
        self.hurt_sound = arcade.load_sound(":resources:sounds/hurt5.wav")

        # Игрок
        self.player = None
        self.spawn_point = (100, 256)  # Куда респавнить после лавы

        # Физика
        self.engine = None

        # Ввод
        self.left = self.right = self.up = self.down = self.jump_pressed = False
        self.jump_buffer_timer = 0.0
        self.time_since_ground = 999.0
        self.jumps_left = MAX_JUMPS

        # Счёт
        self.score = 0
        self.batch = Batch()
        self.text_info = arcade.Text("WASD/стрелки — ходьба/лестницы • SPACE — прыжок",
                                     46, 16, arcade.color.GRAY, 14, batch=self.batch)

    def setup(self):
        # Игрок
        self.player_list.clear()
        self.player = Player(*self.spawn_point)
        self.player_list.append(self.player)

        # Мир: сделаем крошечную арену руками
        # Платфоры
        y = 43
        for x in range(100, 2000, 200):
            tile = arcade.Sprite(":resources:images/tiles/grassHalf_left.png", scale=0.85)
            tile.center_x = x
            tile.center_y = y
            y += 70
            self.walls.append(tile)

        # Монетки
        y = 200
        for x in range(300, 1800, 200):
            c = arcade.Sprite(":resources:images/items/coinGold.png", 0.7)
            c.center_x = x
            c.center_y = y
            y += 70
            self.coins.append(c)

        # Лава
        for x in range(180, 2000, 64):
            h = arcade.Sprite(":resources:images/tiles/lavaTop_high.png", 0.5)
            h.center_x = x
            h.center_y = 64
            self.hazards.append(h)

        self.exit_door = arcade.Sprite(":resources:images/tiles/doorClosed_mid.png", scale=0.8)
        self.exit_door.center_x = 1900
        self.exit_door.center_y = 780
        self.exit.append(self.exit_door)

        # Физический движок платформера
        self.engine = arcade.PhysicsEnginePlatformer(
            player_sprite=self.player,
            gravity_constant=GRAVITY,
            walls=self.walls
        )

        # Сбросим вспомогательные таймеры
        self.jump_buffer_timer = 0
        self.time_since_ground = 999.0
        self.jumps_left = MAX_JUMPS

    def on_draw(self):
        self.clear()

        # Мир
        self.world_camera.use()
        self.walls.draw()
        self.hazards.draw()
        self.coins.draw()
        self.player_list.draw()
        self.exit.draw()

        # GUI
        self.gui_camera.use()
        self.batch.draw()

    # Обработчики нажатий
    def on_key_press(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.A):
            self.left = True
        elif key in (arcade.key.RIGHT, arcade.key.D):
            self.right = True
        elif key in (arcade.key.UP, arcade.key.W):
            self.up = True
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.down = True
        elif key == arcade.key.SPACE:
            self.jump_pressed = True
            self.jump_buffer_timer = JUMP_BUFFER

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.A):
            self.left = False
        elif key in (arcade.key.RIGHT, arcade.key.D):
            self.right = False
        elif key in (arcade.key.UP, arcade.key.W):
            self.up = False
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.down = False
        elif key == arcade.key.SPACE:
            self.jump_pressed = False
            # Вариативная высота прыжка: отпустили рано — подрежем скорость вверх
            if self.player.change_y > 0:
                self.player.change_y *= 0.45


    def on_update(self, dt: float):
        self.player.move(self.left, self.right)
        self.player.update_animation()

        # Прыжок: can_jump() + койот + буфер
        grounded = self.engine.can_jump(y_distance=6)  # Есть пол под ногами?
        if grounded:
            self.time_since_ground = 0
            self.jumps_left = MAX_JUMPS
        else:
            self.time_since_ground += dt

        # Учтём «запомненный» пробел
        if self.jump_buffer_timer > 0:
            self.jump_buffer_timer -= dt

        want_jump = self.jump_pressed or (self.jump_buffer_timer > 0)

        # Можно прыгать, если стоим на земле или в пределах койот-времени
        if want_jump:
            can_coyote = (self.time_since_ground <= COYOTE_TIME)
            if grounded or can_coyote:
                # Просим движок прыгнуть: он корректно задаст начальную вертикальную скорость
                self.engine.jump(JUMP_SPEED)
                self.jump_buffer_timer = 0
                arcade.play_sound(self.jump_sound, volume=0.3)

        # Обновляем физику — движок сам двинет игрока и платформы
        self.engine.update()

        # Собираем монетки и проверяем опасности
        for coin in arcade.check_for_collision_with_list(self.player, self.coins):
            coin.remove_from_sprite_lists()
            self.score += 1
            arcade.play_sound(self.coin_sound, volume=0.4)

        if arcade.check_for_collision_with_list(self.player, self.hazards):
            arcade.play_sound(self.hurt_sound)
            self.window.show_view(GameOverView(False, self.score))
            self.time_since_ground = 999
        elif arcade.check_for_collision(self.player, self.exit_door):
            self.window.show_view(GameOverView(True, self.score))

        # Камера — плавно к игроку и в рамках мира
        target = (self.player.center_x, self.player.center_y)
        cx, cy = self.world_camera.position
        smooth = (cx + (target[0] - cx) * CAMERA_LERP,
                  cy + (target[1] - cy) * CAMERA_LERP)

        half_w = self.world_camera.viewport_width / 2
        half_h = self.world_camera.viewport_height / 2
        # Ограничим, чтобы за края уровня не выглядывало небо
        cam_x = max(half_w, min(MAX_SCREEN_W - half_w, smooth[0]))
        cam_y = max(half_h, min(MAX_SCREEN_H - half_h, smooth[1]))

        self.world_camera.position = (cam_x, cam_y)
        self.gui_camera.position = (SCREEN_W / 2, SCREEN_H / 2)

        # Обновим счёт
        self.text_score = arcade.Text(f"Счёт: {self.score}",
                                      46, SCREEN_H - 36, arcade.color.DARK_SLATE_GRAY,
                                      20, batch=self.batch)


def main():
    window = arcade.Window(1200, 720, "Учимся ставить на паузу")
    menu_view = MenuView()
    window.show_view(menu_view)
    arcade.run()

if __name__ == "__main__":
    main()