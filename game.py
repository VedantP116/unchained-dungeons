import pygame
from functools import lru_cache
import math
import random
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / 'assets'

STARTING_AMMO = 20


class Game:
    def __init__(self):
        # Game boundaries (invisible walls pushed in from screen edges)
        self.play_area = {
            'left': 115,    
            'right': 1170,  
            'top': 60,     
            'bottom': 640   
        }

        # Player tracking
        self.current_player = 1
        self.player1_score = 0
        self.player2_score = 0
        self.show_comparison = False
        self.comparison_counter = 0
        self.game_state = "menu"  # States: "menu", "player1", "player2", "comparison", "game_over"
        self.game_ended = False  # New flag to track if game has ended
        self.game_started = False  # Flag to track if game has started

        # Character attributes
        self.character_health = 10
        self.max_health = 10
        self.character_bullets = STARTING_AMMO
        self.character_speed = 2
        self.character_damage = 1
        self.character_pos = [640, 360]
        self.character_radius = 20
        self.held_keys = set()
        self.wave_notice = 0
        self.damage_cooldown = 0

        # Enemy base attributes
        self.base_orc_speed = 1
        self.base_orc_damage = 1
        self.base_orc_health = 2
        self.base_orc_spawn_count = 5
        
        self.base_wizard_speed = 0.5
        self.base_wizard_health = 5
        self.wizard_health = self.base_wizard_health
        self.base_wizard_cooldown = 300
        self.base_wizard_spawn_count = 1
        
        # Current enemy attributes
        self.orc_speed = self.base_orc_speed
        self.orc_damage = self.base_orc_damage
        self.orc_health = self.base_orc_health
        
        self.wizard_speed = self.base_wizard_speed
        self.wizard_cooldown = self.base_wizard_cooldown
        
        # Enemy lists
        self.orcs = []
        self.wizards = []

        # Projectiles
        self.character_projectiles = []
        self.wizard_projectiles = []
        
        # Game state
        self.score = 0
        self.wave = 1
        self.game_over = False
        self.frame_counter = 0
        self.orc_frame_counter = 0
        self.show_player_name = True  # New flag for player name screen
        self.player_name_counter = 0  # Counter for player name display duration

        # Load assets
        self.instructions_image = pygame.image.load(str(ASSETS / "instructions.png"))
        self.menu_image = pygame.image.load(str(ASSETS / "menu_image.png"))
        self.background_image = pygame.image.load(str(ASSETS / "background_image.png"))
        self.character_sprite = pygame.image.load(str(ASSETS / "character_sprite.png"))
        self.orc_sprite = pygame.image.load(str(ASSETS / "orc_sprite.png"))
        self.health_sprite = pygame.image.load(str(ASSETS / "health_sprite.png"))
        self.character_projectile_sprite = pygame.image.load(str(ASSETS / "character_projectile_sprite.png"))
        self.wizard_projectile_sprite = pygame.image.load(str(ASSETS / "wizard_projectile_sprite.png"))
        self.bullet_sprite = pygame.image.load(str(ASSETS / "bullet_sprite.png"))
        self.wizard_sprite = pygame.image.load(str(ASSETS / "wizard_sprite.png"))
        
        self.wizard_scale_factor = 0.6

        # Add instructions state
        self.show_instructions = False

    def start_game(self):
        self.game_started = True
        self.game_state = "player1"
        self.show_player_name = True
        self.player_name_counter = 0
        self.reset_game_state()

    def start_wave(self):
        self.wave_notice = 135 if self.wave == 3 else 0
        # Scale difficulty with wave number
        wave_scale = 1 + (self.wave * 0.15)  # 15% harder each wave
        
        # Update enemy stats (using integer values for health)
        self.orc_speed = self.base_orc_speed * wave_scale
        self.orc_damage = self.base_orc_damage * wave_scale
        self.orc_health = int(self.base_orc_health * wave_scale)
        
        # Spawn enemies - only wizards from wave 3
        orc_count = int(self.base_orc_spawn_count * (1 + (self.wave-1) * 0.5))  # More orcs each wave
        wizard_count = int(self.base_wizard_spawn_count + (self.wave - 3)) if self.wave >= 3 else 0
        
        self.spawn_orcs(orc_count)
        if wizard_count > 0:
            self.wizard_speed = self.base_wizard_speed * wave_scale
            self.wizard_health = int(self.base_wizard_health * wave_scale)
            self.wizard_cooldown = max(50, self.base_wizard_cooldown / wave_scale)
            self.spawn_wizards(wizard_count)
        
        # Give player small reward between waves (integer values)
        if self.wave > 1:
            self.character_bullets += 5
        self.character_health = min(self.max_health, self.character_health + 1)

    def spawn_orcs(self, count):
        self.orcs = []
        for _ in range(count):
            while True:
                x = random.randint(self.play_area['left'], self.play_area['right'])
                y = random.randint(self.play_area['top'], self.play_area['bottom'])
                # Ensure orcs don't spawn too close to player
                if math.sqrt((x-self.character_pos[0])**2 + (y-self.character_pos[1])**2) > 150:
                    break
            self.orcs.append({
                'pos': [x, y], 
                'radius': 15, 
                'health': self.orc_health,
                'max_health': self.orc_health  # Store max health for ammo refund
            })

    def spawn_wizards(self, count):
        self.wizards = []
        for _ in range(count):
            while True:
                x = random.randint(self.play_area['left'], self.play_area['right'])
                y = random.randint(self.play_area['top'], self.play_area['bottom'])
                if math.sqrt((x-self.character_pos[0])**2 + (y-self.character_pos[1])**2) > 200:
                    break
            self.wizards.append({
                'pos': [x, y], 
                'radius': 25, 
                'health': self.wizard_health,
                'max_health': self.wizard_health,  # Store max health for ammo refund
                'cooldown': random.randint(0, int(self.wizard_cooldown))
            })

    def draw(self, canvas):
        if self.show_instructions:
            size = self.instructions_image.get_size()
            canvas.draw_image(self.instructions_image, (size[0] // 2, size[1] // 2),
                              size, (640, 360), (1280, 720))
            return

        # Draw menu screen if game hasn't started
        if self.game_state == "menu":
            canvas.draw_image(
                self.menu_image,
                (self.menu_image.get_width() // 2, self.menu_image.get_height() // 2),
                (self.menu_image.get_width(), self.menu_image.get_height()),
                (640, 360),
                (1280, 720)
            )
            canvas.draw_text("Unchained Dungeons", [340, 320], 72, 'White')
            canvas.draw_text("P  Start two-player game     I  Controls", [360, 425], 32, 'White')
            return

        # Draw background
        canvas.draw_image(
            self.background_image,
            (self.background_image.get_width() // 2, self.background_image.get_height() // 2),
            (self.background_image.get_width(), self.background_image.get_height()),
            (640, 360),
            (1280, 720)
        )

        # Show player name screen
        if self.show_player_name:
            if self.current_player == 1:
                canvas.draw_text("Player 1", [485, 345], 80, 'Yellow')
            else:
                canvas.draw_text("Player 2", [485, 345], 80, 'Yellow')
                canvas.draw_text(f"Score to beat: {self.player1_score}", [485, 410], 36, 'White')
            self.player_name_counter += 1
            if self.player_name_counter > 120:  # Show for 2 seconds
                self.show_player_name = False
                self.start_wave()  # Start the game after showing player name
            return

        # Show score comparison after both players finish
        if self.game_state == "comparison":
            canvas.draw_text("Final Scores", [540, 300], 60, 'White')
            canvas.draw_text(f"Player 1: {self.player1_score}", [540, 380], 50, 'Yellow')
            canvas.draw_text(f"Player 2: {self.player2_score}", [540, 460], 50, 'Yellow')
            
            # Determine winner
            if self.player1_score > self.player2_score:
                winner_text = "Player 1 Wins!"
                color = 'Yellow'
            elif self.player2_score > self.player1_score:
                winner_text = "Player 2 Wins!"
                color = 'Yellow'
            else:
                winner_text = "It's a Tie!"
                color = 'White'
            
            canvas.draw_text(winner_text, [540, 540], 60, color)
            
            self.comparison_counter += 1
            if self.comparison_counter > 180:  # Show for 3 seconds
                self.game_state = "game_over"  # Change to game over state instead of restarting
                self.game_ended = True
            return

        # Show game over screen
        if self.game_state == "game_over":
            canvas.draw_text("Game Over!", [540, 360], 80, 'Red')
            canvas.draw_text("Press R to restart", [440, 440], 40, 'White')
            return

        if self.game_over:
            # Store current player's score
            if self.current_player == 1:
                self.player1_score = self.score
                self.current_player = 2
                self.game_state = "player2"
                self.show_player_name = True
                self.player_name_counter = 0
                self.reset_game_state()
            else:
                self.player2_score = self.score
                self.game_state = "comparison"
                self.comparison_counter = 0
            return

        # Update wave state
        if len(self.orcs) == 0 and len(self.wizards) == 0:
            self.wave += 1
            self.start_wave()

        if self.wave_notice:
            canvas.draw_text("Wizards incoming — keep moving!", (360, 135), 36, "Yellow")
            self.wave_notice -= 1

        # Draw UI elements
        # Wave counter top-left
        canvas.draw_text(f"Wave: {self.wave}", [20, 40], 30, 'White')
        
        # Score below wave counter
        canvas.draw_text(f"Score: {self.score}", [20, 80], 30, 'White')
        
        # Bullet counter top-right (showing integer value)
        canvas.draw_image(
            self.bullet_sprite,
            (self.bullet_sprite.get_width() // 2, self.bullet_sprite.get_height() // 2),
            (self.bullet_sprite.get_width(), self.bullet_sprite.get_height()),
            (1188, 53),
            (40, 40)
        )
        canvas.draw_text(f"{int(self.character_bullets)}", [1214, 63], 30, 'Yellow')

        # Health hearts top-center
        for i in range(self.max_health):
            if i < self.character_health:
                canvas.draw_image(
                    self.health_sprite,
                    (self.health_sprite.get_width() // 2, self.health_sprite.get_height() // 2),
                    (self.health_sprite.get_width(), self.health_sprite.get_height()),
                    (600 + i * 50, 40),
                    (40, 40)
                )

        # Update character position with boundary checking
        dx, dy = self.movement()
        new_x = self.character_pos[0] + dx
        new_y = self.character_pos[1] + dy
        
        # Check boundaries (invisible walls)
        if (new_x - self.character_radius > self.play_area['left'] and 
            new_x + self.character_radius < self.play_area['right']):
            self.character_pos[0] = new_x
            
        if (new_y - self.character_radius > self.play_area['top'] and 
            new_y + self.character_radius < self.play_area['bottom']):
            self.character_pos[1] = new_y

        # Handle collisions and actions
        self.handle_orc_collisions()
        self.handle_wizard_actions()
        self.handle_wizard_collisions()
        self.handle_projectiles()

        # Draw character
        canvas.draw_image(
            self.character_sprite,
            (50, 50),
            (100, 100),
            self.character_pos,
            (40, 40)
        )

        # Draw orcs
        for orc in self.orcs:
            # Move orcs toward player
            dx = self.character_pos[0] - orc['pos'][0]
            dy = self.character_pos[1] - orc['pos'][1]
            distance = math.sqrt(dx**2 + dy**2)

            if distance > 0:
                orc['pos'][0] += dx / distance * self.orc_speed
                orc['pos'][1] += dy / distance * self.orc_speed

            # Keep orcs within bounds (invisible walls)
            orc['pos'][0] = max(self.play_area['left'] + orc['radius'], 
                               min(self.play_area['right'] - orc['radius'], orc['pos'][0]))
            orc['pos'][1] = max(self.play_area['top'] + orc['radius'], 
                               min(self.play_area['bottom'] - orc['radius'], orc['pos'][1]))

            # Draw orc
            canvas.draw_image(
                self.orc_sprite,
                (50, 50),
                (100, 100),
                orc['pos'],
                (30, 30)
            )

        # Draw wizards
        for wizard in self.wizards:
            if wizard['health'] > 0:
                # Keep wizards within bounds (invisible walls)
                wizard['pos'][0] = max(self.play_area['left'] + wizard['radius'], 
                                     min(self.play_area['right'] - wizard['radius'], wizard['pos'][0]))
                wizard['pos'][1] = max(self.play_area['top'] + wizard['radius'], 
                                     min(self.play_area['bottom'] - wizard['radius'], wizard['pos'][1]))

                canvas.draw_image(
                    self.wizard_sprite,
                    (231 // 2, 190 // 2),
                    (231, 190),
                    wizard['pos'],
                    (49, 47)
                )

        # Draw projectiles
        for projectile in self.character_projectiles:
            canvas.draw_image(
                self.character_projectile_sprite,
                (self.character_projectile_sprite.get_width() // 2, self.character_projectile_sprite.get_height() // 2),
                (self.character_projectile_sprite.get_width(), self.character_projectile_sprite.get_height()),
                projectile['pos'],
                (18, 18),
                projectile['angle']
            )

        for projectile in self.wizard_projectiles:
            canvas.draw_image(
                self.wizard_projectile_sprite,
                (self.wizard_projectile_sprite.get_width() // 2, self.wizard_projectile_sprite.get_height() // 2),
                (self.wizard_projectile_sprite.get_width(), self.wizard_projectile_sprite.get_height()),
                projectile['pos'],
                (30, 30),
                projectile['angle']
            )

    def active(self):
        return (self.game_state in ("player1", "player2") and not self.game_over
                and not self.show_player_name and not self.show_instructions)

    def movement(self):
        def held(*names):
            return any(pygame.key.key_code(name) in self.held_keys for name in names)

        dx = held('right', 'd') - held('left', 'a')
        dy = held('down', 's') - held('up', 'w')
        scale = self.character_speed / (math.hypot(dx, dy) or 1)
        return dx * scale, dy * scale

    def keydown(self, key):
        if key in self.held_keys:
            return
        self.held_keys.add(key)
        if key == pygame.K_i:
            self.show_instructions = not self.show_instructions
        elif key == pygame.K_p and self.game_state == "menu" and not self.show_instructions:
            self.start_game()

    def keyup(self, key):
        self.held_keys.discard(key)

    def mouseclick(self, pos):
        if not self.active() or self.character_bullets < 1:
            return
        dx = pos[0] - self.character_pos[0]
        dy = pos[1] - self.character_pos[1]
        distance = math.sqrt(dx**2 + dy**2)
        if distance > 0:
            self.character_bullets -= 1
            angle = math.atan2(dy, dx)
            velocity = [dx / distance * 15, dy / distance * 15]
            self.character_projectiles.append({
                'pos': list(self.character_pos),
                'vel': velocity,
                'radius': 5,
                'angle': angle
            })

    def handle_orc_collisions(self):
        for orc in list(self.orcs):
            dx = self.character_pos[0] - orc['pos'][0]
            dy = self.character_pos[1] - orc['pos'][1]
            distance = math.sqrt(dx**2 + dy**2)

            if distance <= self.character_radius + orc['radius']:
                if self.damage_cooldown == 0:
                    self.character_health -= self.orc_damage
                    self.damage_cooldown = 30
                    if self.character_health <= 0:
                        self.game_over = True
            else:
                self.damage_cooldown = max(0, self.damage_cooldown - 1)

    def handle_wizard_actions(self):
        for wizard in self.wizards:
            if wizard['health'] > 0:
                # Movement
                dx = self.character_pos[0] - wizard['pos'][0]
                dy = self.character_pos[1] - wizard['pos'][1]
                distance = math.sqrt(dx**2 + dy**2)
                
                if distance > 250:  # Move closer if too far
                    if distance > 0:
                        wizard['pos'][0] += dx / distance * self.wizard_speed
                        wizard['pos'][1] += dy / distance * self.wizard_speed
                elif distance < 150:  # Move away if too close
                    if distance > 0:
                        wizard['pos'][0] -= dx / distance * self.wizard_speed
                        wizard['pos'][1] -= dy / distance * self.wizard_speed
                
                # Shooting
                wizard['cooldown'] -= 1
                if wizard['cooldown'] <= 0:
                    if distance > 0:
                        angle = math.atan2(dy, dx)
                        velocity = [dx / distance * 7, dy / distance * 7]
                        self.wizard_projectiles.append({
                            'pos': list(wizard['pos']),
                            'vel': velocity,
                            'radius': 15,
                            'angle': angle,
                            'damage': 2
                        })
                    wizard['cooldown'] = int(self.wizard_cooldown * (0.8 + random.random() * 0.4))

    def handle_wizard_collisions(self):
        for projectile in list(self.wizard_projectiles):
            dx = projectile['pos'][0] - self.character_pos[0]
            dy = projectile['pos'][1] - self.character_pos[1]
            distance = math.sqrt(dx**2 + dy**2)

            if distance <= projectile['radius'] + self.character_radius:
                self.character_health -= projectile.get('damage', 1)
                self.wizard_projectiles.remove(projectile)
                if self.character_health <= 0:
                    self.game_over = True
                continue

            if (projectile['pos'][0] < self.play_area['left'] or 
                projectile['pos'][0] > self.play_area['right'] or
                projectile['pos'][1] < self.play_area['top'] or 
                projectile['pos'][1] > self.play_area['bottom']):
                self.wizard_projectiles.remove(projectile)

    def handle_projectiles(self):
        for projectile in list(self.character_projectiles):
            start = pygame.Vector2(projectile['pos'])
            step = pygame.Vector2(projectile['vel'])
            first = None
            earliest = float('inf')
            # Test the full path and consume the shot at its first contact.
            for group, points in ((self.orcs, 1), (self.wizards, 3)):
                for enemy in group:
                    offset = start - enemy['pos']
                    radius = enemy['radius'] + projectile['radius']
                    c = offset.length_squared() - radius * radius
                    if c <= 0:
                        t = 0
                    else:
                        speed_sq = step.length_squared()
                        projection = offset.dot(step)
                        discriminant = projection * projection - speed_sq * c
                        if speed_sq == 0 or discriminant < 0:
                            continue
                        t = (-projection - math.sqrt(discriminant)) / speed_sq
                    if 0 <= t <= 1 and t < earliest:
                        earliest = t
                        first = enemy, group, points
            if first is not None:
                enemy, group, points = first
                enemy['health'] -= self.character_damage
                if enemy['health'] <= 0:
                    group.remove(enemy)
                    self.score += points
                    self.character_bullets += enemy['max_health']
                self.character_projectiles.remove(projectile)
                continue
            projectile['pos'][0] += projectile['vel'][0]
            projectile['pos'][1] += projectile['vel'][1]

            if (projectile['pos'][0] < self.play_area['left'] or 
                projectile['pos'][0] > self.play_area['right'] or
                projectile['pos'][1] < self.play_area['top'] or 
                projectile['pos'][1] > self.play_area['bottom']):
                self.character_projectiles.remove(projectile)

        for projectile in list(self.wizard_projectiles):
            projectile['pos'][0] += projectile['vel'][0]
            projectile['pos'][1] += projectile['vel'][1]

            if (projectile['pos'][0] < self.play_area['left'] or 
                projectile['pos'][0] > self.play_area['right'] or
                projectile['pos'][1] < self.play_area['top'] or 
                projectile['pos'][1] > self.play_area['bottom']):
                self.wizard_projectiles.remove(projectile)

    def reset_game_state(self):
        # Reset game state without changing player scores
        self.character_health = 10
        self.character_bullets = STARTING_AMMO
        self.character_speed = 10
        self.character_damage = 1
        self.character_pos = [640, 360]
        self.character_radius = 20
        self.held_keys.clear()
        self.wave_notice = 0
        self.damage_cooldown = 0
        self.score = 0
        self.wave = 1
        self.game_over = False
        self.frame_counter = 0
        self.orc_frame_counter = 0

        # Reset enemy attributes to base values
        self.orc_speed = self.base_orc_speed
        self.orc_damage = self.base_orc_damage
        self.orc_health = self.base_orc_health
        self.wizard_speed = self.base_wizard_speed
        self.wizard_cooldown = self.base_wizard_cooldown
        self.wizard_health = self.base_wizard_health

        # Clear all enemies and projectiles
        self.orcs = []
        self.wizards = []
        self.character_projectiles = []
        self.wizard_projectiles = []

    def reset_game(self):
        self.show_instructions = False
        # Reset everything including player scores
        self.current_player = 1
        self.player1_score = 0
        self.player2_score = 0
        self.show_comparison = False
        self.comparison_counter = 0
        self.show_player_name = True
        self.player_name_counter = 0
        self.game_state = "menu"  # Reset to menu state
        self.game_ended = False  # Reset game ended flag
        self.game_started = False  # Reset game started flag
        self.reset_game_state()


class Canvas:
    def __init__(self):
        self.surface = pygame.Surface((1280, 720))

    @staticmethod
    @lru_cache(maxsize=12)
    def font(size):
        return pygame.font.Font(None, size)

    @staticmethod
    @lru_cache(maxsize=32)
    def sprite(image, center, source_size, dest_size):
        area = pygame.Rect((0, 0), source_size)
        area.center = center
        return pygame.transform.scale(image.subsurface(area), dest_size)

    def draw_image(self, image, center, source_size, position, size, rotation=0):
        sprite = self.sprite(image, tuple(center), tuple(source_size), tuple(map(round, size)))
        if rotation:
            sprite = pygame.transform.rotate(sprite, -math.degrees(rotation))
        self.surface.blit(sprite, sprite.get_rect(center=position))

    def draw_text(self, text, position, size, color):
        label = self.font(size).render(text, True, color)
        self.surface.blit(label, label.get_rect(bottomleft=position))


def viewport(size):
    return pygame.Rect(0, 0, 1280, 720).fit(pygame.Rect((0, 0), size))


def run():
    pygame.init()
    try:
        desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
        scale = min(0.75, desktop_width * 0.8 / 1280, desktop_height * 0.75 / 720)
        window = pygame.display.set_mode((int(1280 * scale), int(720 * scale)), pygame.RESIZABLE)
        pygame.display.set_caption("Unchained Dungeons")
        canvas = Canvas()
        game = Game()
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.WINDOWFOCUSLOST:
                    game.held_keys.clear()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        game.reset_game()
                    else:
                        game.keydown(event.key)
                elif event.type == pygame.KEYUP:
                    game.keyup(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    view = viewport(window.get_size())
                    if view.collidepoint(event.pos):
                        game.mouseclick(((event.pos[0] - view.x) * 1280 / view.width,
                                         (event.pos[1] - view.y) * 720 / view.height))
            canvas.surface.fill("#171927")
            game.draw(canvas)
            view = viewport(window.get_size())
            window.fill("#10121b")
            if view.width and view.height:
                window.blit(pygame.transform.scale(canvas.surface, view.size), view)
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()


if __name__ == "__main__":
    run()
