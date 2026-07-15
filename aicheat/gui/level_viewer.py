import customtkinter as ctk
import tkinter as tk
from core.level_parser import LevelData
from core.physics import PhysicsSimulator, PlayerState
from core.objects import ObjectType, get_object_info
import math
from gui.theme import BG_DARK, ACCENT_CYAN, ACCENT_MAGENTA, ACCENT_GREEN, ACCENT_YELLOW, TEXT_DIM

class LevelViewer(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.canvas = tk.Canvas(
            self,
            bg=BG_DARK,
            highlightthickness=0,
            borderwidth=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Viewport settings
        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = -300.0 # start looking at ground
        
        self.level_data = None
        self.click_sequence = None
        self.physics_sim = None
        self.path_points = []
        self.click_points = []
        
        # Bindings for navigation
        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_move)
        self.canvas.bind("<MouseWheel>", self._on_zoom)
        self.bind("<Configure>", self._on_resize)
        
        self._pan_start_x = 0
        self._pan_start_y = 0

    def load_level(self, level_data: LevelData):
        self.level_data = level_data
        self.click_sequence = None
        self.physics_sim = None
        self.path_points = []
        self.click_points = []
        
        # Reset view
        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = -300.0
        
        self.redraw()

    def set_solution(self, click_sequence, physics_sim: PhysicsSimulator):
        self.click_sequence = click_sequence
        self.physics_sim = physics_sim
        self._calculate_path()
        self.redraw()
        
    def clear(self):
        self.level_data = None
        self.click_sequence = None
        self.physics_sim = None
        self.path_points = []
        self.click_points = []
        self.canvas.delete("all")

    def _world_to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        sx = (wx - self.offset_x) * self.scale
        # Invert Y axis
        sy = self.winfo_height() - ((wy - self.offset_y) * self.scale)
        return sx, sy

    def _screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        wx = (sx / self.scale) + self.offset_x
        wy = ((self.winfo_height() - sy) / self.scale) + self.offset_y
        return wx, wy

    def _calculate_path(self):
        if not self.click_sequence or not self.physics_sim:
            return
            
        self.path_points = []
        self.click_points = []
        
        state = self.physics_sim.reset()
        for i, click in enumerate(self.click_sequence):
            state = self.physics_sim.step(state, click)
            self.path_points.append((state.x, state.y + 15.0)) # center roughly
            
            if click:
                self.click_points.append((state.x, state.y + 15.0))
                
            if state.is_dead:
                break

    def redraw(self):
        self.canvas.delete("all")
        
        if not self.level_data:
            return
            
        width = self.winfo_width()
        height = self.winfo_height()
        
        # Draw ground
        g_sx1, g_sy1 = self._world_to_screen(self.offset_x - 1000, 0)
        g_sx2, g_sy2 = self._world_to_screen(self.offset_x + (width/self.scale) + 1000, 0)
        self.canvas.create_line(g_sx1, g_sy1, g_sx2, g_sy1, fill="#333344", width=2)
        
        # Draw objects
        view_min_x = self.offset_x
        view_max_x = self.offset_x + width / self.scale
        
        for obj in self.level_data.objects:
            # Simple culling
            if obj.x < view_min_x - 100 or obj.x > view_max_x + 100:
                continue
                
            info = get_object_info(obj.id)
            if not info:
                continue
                
            w = info.hitbox_width * self.scale
            h = info.hitbox_height * self.scale
            
            sx, sy = self._world_to_screen(obj.x, obj.y)
            
            x1, y1 = sx - w/2, sy - h/2
            x2, y2 = sx + w/2, sy + h/2
            
            if info.type == ObjectType.SOLID:
                self.canvas.create_rectangle(x1, y1, x2, y2, outline=TEXT_DIM, fill="#dddddd")
            elif info.type == ObjectType.HAZARD:
                # Draw triangle for spikes
                self.canvas.create_polygon(sx, sy - h/2, sx - w/2, sy + h/2, sx + w/2, sy + h/2, outline=ACCENT_MAGENTA, fill="")
            elif info.type == ObjectType.ORB:
                colors = {36: ACCENT_YELLOW, 84: ACCENT_CYAN, 141: "#ffb6c1", 1022: ACCENT_GREEN, 1333: ACCENT_MAGENTA, 1594: "#800080", 1704: "#00ff00"}
                color = colors.get(obj.id, "#ffffff")
                self.canvas.create_oval(x1, y1, x2, y2, outline=color, width=2)
            elif info.type == ObjectType.PAD:
                colors = {35: ACCENT_YELLOW, 67: "#800080", 1332: ACCENT_MAGENTA, 1333: ACCENT_CYAN}
                color = colors.get(obj.id, "#ffffff")
                self.canvas.create_rectangle(x1, y1, x2, y2, outline=color, fill=color)
            elif info.type in (ObjectType.PORTAL_GAMEMODE, ObjectType.PORTAL_SPEED, ObjectType.PORTAL_GRAVITY, ObjectType.PORTAL_SIZE):
                self.canvas.create_rectangle(x1, y1, x2, y2, outline="#aaaaaa", dash=(2, 2))
                self.canvas.create_text(sx, sy, text=str(obj.id), fill="#aaaaaa", font=("Consolas", int(8*self.scale)))
                
        # Draw path
        if self.path_points:
            screen_pts = []
            for wx, wy in self.path_points:
                if wx >= view_min_x - 100 and wx <= view_max_x + 100:
                    screen_pts.extend(self._world_to_screen(wx, wy))
            
            if len(screen_pts) >= 4:
                self.canvas.create_line(*screen_pts, fill=ACCENT_CYAN, width=2)
                
        # Draw clicks
        for wx, wy in self.click_points:
            if wx >= view_min_x - 100 and wx <= view_max_x + 100:
                sx, sy = self._world_to_screen(wx, wy)
                r = 3
                self.canvas.create_oval(sx-r, sy-r, sx+r, sy+r, fill=ACCENT_GREEN, outline="")

    def _on_pan_start(self, event):
        self._pan_start_x = event.x
        self._pan_start_y = event.y

    def _on_pan_move(self, event):
        dx = (event.x - self._pan_start_x) / self.scale
        dy = (event.y - self._pan_start_y) / self.scale
        
        self.offset_x -= dx
        self.offset_y += dy # Y is inverted on screen
        
        self._pan_start_x = event.x
        self._pan_start_y = event.y
        
        self.redraw()

    def _on_zoom(self, event):
        # Mouse coords
        x = event.x
        y = event.y
        
        # World coords before zoom
        wx, wy = self._screen_to_world(x, y)
        
        if event.delta > 0:
            self.scale *= 1.1
        else:
            self.scale /= 1.1
            
        self.scale = max(0.1, min(self.scale, 5.0))
        
        # World coords after zoom (to keep mouse pos fixed)
        nwx, nwy = self._screen_to_world(x, y)
        
        self.offset_x += (wx - nwx)
        self.offset_y += (wy - nwy)
        
        self.redraw()

    def _on_resize(self, event):
        self.redraw()
