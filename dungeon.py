import os
import random
import msvcrt

WIDTH = 50
HEIGHT = 22
PLAYER = '@'
ENEMY = 'E'
GOLD = '$'
POTION = '+'
WALL = '#'
FLOOR = '.'
STAIRS = '>'


class Game:
    def __init__(self):
        self.level = 1
        self.score = 0
        self.player_hp = 100
        self.player_max_hp = 100
        self.messages = []
        self.running = True
        self._init_level()

    def _generate_dungeon(self):
        grid = [[WALL] * WIDTH for _ in range(HEIGHT)]
        rooms = []

        for _ in range(12):
            w = random.randint(5, 12)
            h = random.randint(3, 7)
            x = random.randint(1, WIDTH - w - 1)
            y = random.randint(1, HEIGHT - h - 1)
            overlap = any(
                x < rx + rw + 1 and x + w + 1 > rx and y < ry + rh + 1 and y + h + 1 > ry
                for rx, ry, rw, rh in rooms
            )
            if not overlap:
                rooms.append((x, y, w, h))
                for dy in range(h):
                    for dx in range(w):
                        grid[y + dy][x + dx] = FLOOR

        for i in range(len(rooms) - 1):
            x1, y1, w1, h1 = rooms[i]
            x2, y2, w2, h2 = rooms[i + 1]
            cx1, cy1 = x1 + w1 // 2, y1 + h1 // 2
            cx2, cy2 = x2 + w2 // 2, y2 + h2 // 2
            for x in range(min(cx1, cx2), max(cx1, cx2) + 1):
                grid[cy1][x] = FLOOR
            for y in range(min(cy1, cy2), max(cy1, cy2) + 1):
                grid[y][cx2] = FLOOR

        return grid, rooms

    def _room_center(self, room):
        x, y, w, h = room
        return x + w // 2, y + h // 2

    def _random_floor_in_room(self, room, avoid=()):
        x, y, w, h = room
        for _ in range(100):
            px = x + random.randint(0, w - 1)
            py = y + random.randint(0, h - 1)
            if (px, py) not in avoid:
                return px, py
        return x, y

    def _init_level(self):
        self.grid, rooms = self._generate_dungeon()

        self.player_x, self.player_y = self._room_center(rooms[0])

        last_cx, last_cy = self._room_center(rooms[-1])
        self.grid[last_cy][last_cx] = STAIRS

        occupied = {(self.player_x, self.player_y), (last_cx, last_cy)}

        enemy_count = min(3 + self.level, 10)
        self.enemies = []
        for room in random.choices(rooms[1:] or rooms, k=enemy_count):
            pos = self._random_floor_in_room(room, avoid=occupied)
            occupied.add(pos)
            self.enemies.append({'x': pos[0], 'y': pos[1], 'hp': 2 + self.level})

        self.gold_tiles = set()
        for room in random.choices(rooms, k=6):
            pos = self._random_floor_in_room(room, avoid=occupied)
            self.gold_tiles.add(pos)
            occupied.add(pos)

        self.potion_tiles = set()
        for room in random.choices(rooms, k=3):
            pos = self._random_floor_in_room(room, avoid=occupied)
            self.potion_tiles.add(pos)
            occupied.add(pos)

        self._log(f"Level {self.level}! Reach the stairs (>) to descend.")

    def _log(self, msg):
        self.messages.append(msg)
        if len(self.messages) > 4:
            self.messages.pop(0)

    def render(self):
        os.system('cls')

        display = [row[:] for row in self.grid]
        for gx, gy in self.gold_tiles:
            display[gy][gx] = GOLD
        for px, py in self.potion_tiles:
            display[py][px] = POTION
        for e in self.enemies:
            display[e['y']][e['x']] = ENEMY
        display[self.player_y][self.player_x] = PLAYER

        filled = self.player_hp * 20 // self.player_max_hp
        bar = '|' * filled + '.' * (20 - filled)
        print(f"  HP:[{bar}] {self.player_hp:3}/{self.player_max_hp}  Score:{self.score:5}  Level:{self.level}")
        print()

        for row in display:
            print('  ' + ''.join(row))

        print()
        print("  WASD/Arrows=Move  Q=Quit   @=You  E=Enemy  $=Gold  +=Potion  >=Stairs")
        print()
        for msg in self.messages[-4:]:
            print(f"  > {msg}")

    def _is_walkable(self, x, y):
        return 0 <= x < WIDTH and 0 <= y < HEIGHT and self.grid[y][x] != WALL

    def move_player(self, dx, dy):
        nx, ny = self.player_x + dx, self.player_y + dy
        if not self._is_walkable(nx, ny):
            return

        for e in self.enemies:
            if e['x'] == nx and e['y'] == ny:
                e['hp'] -= 1
                if e['hp'] <= 0:
                    self.enemies.remove(e)
                    pts = 10 * self.level
                    self.score += pts
                    self._log(f"Enemy slain! +{pts} pts")
                else:
                    self._log(f"You strike the enemy! ({e['hp']} HP left)")
                return

        self.player_x, self.player_y = nx, ny
        pos = (self.player_x, self.player_y)

        if pos in self.gold_tiles:
            self.gold_tiles.remove(pos)
            pts = 5 * self.level
            self.score += pts
            self._log(f"Gold collected! +{pts} pts")

        if pos in self.potion_tiles:
            self.potion_tiles.remove(pos)
            heal = 25
            self.player_hp = min(self.player_max_hp, self.player_hp + heal)
            self._log(f"Potion used! +{heal} HP")

        if self.grid[self.player_y][self.player_x] == STAIRS:
            self.level += 1
            bonus = 100 * self.level
            self.score += bonus
            self._log(f"Descended! Level {self.level}. +{bonus} pts")
            self._init_level()

    def move_enemies(self):
        player_pos = (self.player_x, self.player_y)
        for e in self.enemies:
            dist = abs(e['x'] - self.player_x) + abs(e['y'] - self.player_y)
            if dist > 10:
                continue

            dx = 0 if e['x'] == self.player_x else (1 if e['x'] < self.player_x else -1)
            dy = 0 if e['y'] == self.player_y else (1 if e['y'] < self.player_y else -1)

            others = {(o['x'], o['y']) for o in self.enemies if o is not e}

            moved = False
            candidates = [(dx, 0), (0, dy)]
            random.shuffle(candidates)
            for mx, my in candidates:
                nx, ny = e['x'] + mx, e['y'] + my
                if not self._is_walkable(nx, ny) or (nx, ny) in others:
                    continue
                if (nx, ny) == player_pos:
                    dmg = 8 + self.level * 2
                    self.player_hp -= dmg
                    self._log(f"Enemy attacks! -{dmg} HP")
                    if self.player_hp <= 0:
                        self.player_hp = 0
                        self.running = False
                    moved = True
                    break
                e['x'], e['y'] = nx, ny
                moved = True
                break

            if not moved and (dx != 0 or dy != 0):
                nx, ny = e['x'] + dx, e['y'] + dy
                if self._is_walkable(nx, ny) and (nx, ny) not in others:
                    if (nx, ny) == player_pos:
                        dmg = 8 + self.level * 2
                        self.player_hp -= dmg
                        self._log(f"Enemy attacks! -{dmg} HP")
                        if self.player_hp <= 0:
                            self.player_hp = 0
                            self.running = False
                    else:
                        e['x'], e['y'] = nx, ny

    def run(self):
        while self.running:
            self.render()
            key = msvcrt.getch()

            if key == b'\xe0':
                key = msvcrt.getch()
                arrow = {b'H': (0, -1), b'P': (0, 1), b'K': (-1, 0), b'M': (1, 0)}
                if key in arrow:
                    self.move_player(*arrow[key])
                    if self.running:
                        self.move_enemies()
            else:
                key = key.lower()
                if key == b'q':
                    self.running = False
                    break
                wasd = {b'w': (0, -1), b's': (0, 1), b'a': (-1, 0), b'd': (1, 0)}
                if key in wasd:
                    self.move_player(*wasd[key])
                    if self.running:
                        self.move_enemies()

        os.system('cls')
        print()
        print("  ╔══════════════════════╗")
        print("  ║      GAME  OVER      ║")
        print("  ╚══════════════════════╝")
        print()
        print(f"  Final Score : {self.score}")
        print(f"  Level Reached: {self.level}")
        print()
        print("  Thanks for playing!")
        print()


if __name__ == '__main__':
    os.system('cls')
    print()
    print("  ╔══════════════════════════╗")
    print("  ║   DUNGEON CRAWLER v1.0   ║")
    print("  ╚══════════════════════════╝")
    print()
    print("  Controls : WASD or Arrow Keys to move")
    print()
    print("  Symbols:")
    print("    @  = You (the hero)")
    print("    E  = Enemy  (walk into to attack)")
    print("    $  = Gold   (score points)")
    print("    +  = Potion (restore HP)")
    print("    >  = Stairs (next level)")
    print("    #  = Wall")
    print()
    print("  Tip: Enemies wake up when you get close!")
    print()
    input("  Press Enter to start...")
    Game().run()
