import arcade
import os
from PIL import Image
"""
SANDBOX

sample : 
total_money = 0
for pos, data in self.world_map.items():
    if data["type"] == "usine":
        total_money += 100 * data["boost"]
"""
# --- Constants / Constantes ---
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 800
SCREEN_TITLE = "Trophée NSI"

MIN_ZOOM = 1
MAX_ZOOM = 4.0
ZOOM_SPEED = 0.1
GRID_SIZE = 16
class Batiment():
    def __init__(self, type, texture, boost_amount, base_prod, sprite_list, world_data):
        self.type = type
        self.texture = texture
        self.boost_amount = boost_amount
        self.base_prod = base_prod
        self.sprite_list = sprite_list
        self.world_data = world_data

    def add(self, grid_pos):
        if grid_pos not in self.world_data:
            new_bat = arcade.Sprite(self.texture, center_x=grid_pos[0]*GRID_SIZE + (0.5*GRID_SIZE), center_y=grid_pos[1]*GRID_SIZE + (0.5*GRID_SIZE))
            self.sprite_list.append(new_bat)

            neighbors = self._get_neighbors(grid_pos)
            self.world_data[(grid_pos[0], grid_pos[1])] = {
            "type":    self.type,  
            "sprite":  new_bat,
            "texture": self.texture,
            "boost": self.boost_amount,
            "base_prod" : self.base_prod,
            "neigboors": neighbors
            }   

            print(f"Batiment {self.type} a {grid_pos}. Trouvé {len(neighbors)} voisins.")
            for n in neighbors:
                print(f" Voisin de : {n['type']}")
    def _get_neighbors(self, grid_pos):
        neighbors_found = []
        cx, cy = grid_pos

        for dx in range(-1, 2):
            for dy in range(-1, 2):

                if dx == 0 and dy == 0:
                    continue
                neighbor_pos = (cx + dx, cy + dy)

                if neighbor_pos in self.world_data:
                    neighbors_found.append(self.world_data[neighbor_pos])
        
        return neighbors_found
class Game(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, resizable=True, vsync=True, center_window=True)
        arcade.set_background_color(arcade.color.BLACK)

        # Camera Setup (Monde vs Interface)
        self.camera_monde = arcade.camera.Camera2D(zoom=1.0)
        self.camera_ui = arcade.camera.Camera2D(zoom=1.0)

        # État du jeu
        self.is_dragging_cam = False
        self.mouse_x = 0
        self.mouse_y = 0
        
        # Map & Assets
        self.tile_map = None
        self.scene = None
        self.texture_catalog = {
            "maison": self.create_custom_texture("maison", "blue", size=GRID_SIZE),
            "usine": self.create_custom_texture("usine", "red", size=GRID_SIZE),
            "parc": self.create_custom_texture("parc", "green", size=GRID_SIZE),
            "route": self.create_custom_texture("route", "grey", size=GRID_SIZE)
        }
        self.sprite_list = arcade.SpriteList(use_spatial_hash=True)
        #Building storage
        self.world_data = {}

        arcade.enable_timings()

    def create_custom_texture(self, texture_name, color, size=16):

        image = Image.new('RGBA', (size, size), color)
        texture = arcade.Texture(image, name=f"tex_{texture_name}_{color}")
        return texture

    def setup(self):
        """ Configuration initiale du projet """
        # On définit le chemin vers la map
        map_path = os.path.join("D:" ,"maps", "map.tmj")
        nom_calque = "Calque de Tuiles 1"

        try:
            self.tile_map = arcade.load_tilemap(map_path, scaling=1, use_spatial_hash=True)
            self.scene = arcade.Scene.from_tilemap(self.tile_map)
            
            # Positionnement du layer de base
            map_layer = self.scene.get_sprite_list(nom_calque)
            map_layer.left = 0
            map_layer.bottom = 0
        except Exception as e:
            print(f"Erreur lors du chargement de la map: {e}")

        # Centrage initial de la vue
        self.camera_monde.position = (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)

    def on_draw(self):
        """ On render l'écran ici """
        self.clear()
        
        
        self.camera_monde.use()
        
        if self.scene:
            self.scene.draw()
        self.sprite_list.draw()    

        # Dessin de la grille
        for i in range(0, 2048, GRID_SIZE):
            arcade.draw_line(i, 0, i, 2048, arcade.color.WHITE)
            arcade.draw_line(0, i, 2048, i, arcade.color.WHITE)

        # Calcul des coordonnées de la souris dans le monde
        mouse_world_coords = self.camera_monde.unproject((self.mouse_x, self.mouse_y))
        world_x, world_y = mouse_world_coords[0], mouse_world_coords[1]
        
        grid_x = int(world_x // GRID_SIZE)
        grid_y = int(world_y // GRID_SIZE)

        self.camera_ui.use()
        
        infos_debug = (
            f"World Pos: ({world_x:.1f}, {world_y:.1f})\n"
            f"Grid Coord: ({grid_x}, {grid_y})\n"
            f"FPS: {arcade.get_fps():.0f}"
        )
        
        arcade.draw_text(infos_debug, 10, SCREEN_HEIGHT - 40, arcade.color.WHITE, 14, multiline=True, width=500)

    # --- INPUT HANDLING ---

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.is_dragging_cam = True

    def on_mouse_release(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.is_dragging_cam = False

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_x = x
        self.mouse_y = y

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.is_dragging_cam:
            # On déplace la caméra proportionnellement au zoom
            self.camera_monde.position = (
                self.camera_monde.position[0] - dx / self.camera_monde.zoom,
                self.camera_monde.position[1] - dy / self.camera_monde.zoom
            )

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        new_zoom = self.camera_monde.zoom + scroll_y * ZOOM_SPEED
        self.camera_monde.zoom = max(MIN_ZOOM, min(new_zoom, MAX_ZOOM))
    
    def on_key_press(self, key, modifiers):
        # On calcule la position grille actuelle pour les actions
        mouse_world_coords = self.camera_monde.unproject((self.mouse_x, self.mouse_y))
        grid_pos = (int(mouse_world_coords[0] // GRID_SIZE), int(mouse_world_coords[1] // GRID_SIZE))

        maison = Batiment("maison", self.texture_catalog["maison"], 0.01, 100, self.sprite_list, self.world_data)
        usine = Batiment("usine", self.texture_catalog["usine"], 0.05, 200, self.sprite_list, self.world_data)
        parc = Batiment("parc", self.texture_catalog["parc"], 0.1, 50, self.sprite_list, self.world_data)
        route = Batiment("route", self.texture_catalog["route"], 0.1, 50, self.sprite_list, self.world_data)
        
        if key == arcade.key.H:
            maison.add(grid_pos)
        elif key == arcade.key.U:
            usine.add(grid_pos)
        elif key == arcade.key.P:
            parc.add(grid_pos)
        elif key == arcade.key.R:
            route.add(grid_pos)
        elif key == arcade.key.D:
            if grid_pos in self.world_data:
                self.world_data[grid_pos]["sprite"].remove_from_sprite_lists()
                del self.world_data[grid_pos]
def main():
    game = Game()
    game.setup()
    arcade.run()

if __name__ == "__main__":
    main()
