import customtkinter as ctk
import threading
import time

from core.level_parser import list_official_levels, load_official_level, list_custom_levels, load_custom_level_by_index, LevelData
from core.physics import PhysicsSimulator
from core.solver import GeneticSolver, RobustSolver
from core.macro import clicks_to_macro
from game.memory import GDMemoryReader
from game.input_handler import GDInputHandler
from gui.theme import apply_theme, BG_DARK, BG_SECONDARY, styled_frame, styled_label, styled_button, ACCENT_CYAN
from gui.level_viewer import LevelViewer
from gui.solver_panel import SolverPanel

class AiCheatApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Setup Window
        self.title("AiCheat — GD AI AutoPlayer")
        self.geometry("1400x800")
        apply_theme()
        
        # Core State
        self.current_level: LevelData | None = None
        self.physics_sim: PhysicsSimulator | None = None
        self.solver: GeneticSolver | None = None
        self.solver_thread: threading.Thread | None = None
        self.memory_reader = GDMemoryReader()
        self.input_handler = GDInputHandler()
        self.best_solution = None
        
        self._build_ui()
        self._load_levels()
        self._start_gd_monitor()
        
    def _build_ui(self):
        # Top Header
        header = ctk.CTkFrame(self, fg_color=BG_DARK, height=50, corner_radius=0)
        header.pack(fill="x")
        
        styled_label(header, "AiCheat", font=("Segoe UI", 20, "bold"), variant="cyan").pack(side="left", padx=(20, 5), pady=10)
        styled_label(header, "GD AI AutoPlayer", variant="secondary").pack(side="left", pady=10)
        styled_label(header, "v1.0", variant="dim").pack(side="right", padx=20, pady=10)
        
        # Main Layout
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True)
        
        # Left Panel - Levels
        left_panel = styled_frame(main, fg_color=BG_SECONDARY, corner_radius=0)
        left_panel.pack(side="left", fill="y")
        
        styled_label(left_panel, "Levels", font="subheading").pack(padx=20, pady=(20, 10), anchor="w")
        
        btn_refresh = styled_button(left_panel, "Refresh Levels", self._load_levels, variant="secondary")
        btn_refresh.pack(padx=20, pady=(0, 10), fill="x")
        
        self.level_list_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent", width=200)
        self.level_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Center - Viewer
        center_panel = ctk.CTkFrame(main, fg_color="transparent")
        center_panel.pack(side="left", fill="both", expand=True)
        
        self.viewer = LevelViewer(center_panel)
        self.viewer.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Right Panel - Solver
        right_panel = styled_frame(main, fg_color="transparent", width=320)
        right_panel.pack(side="right", fill="y", padx=10, pady=15)
        
        self.solver_panel = SolverPanel(
            right_panel,
            on_analyze=self._on_analyze,
            on_solve=self._on_solve,
            on_autoplay=self._on_autoplay,
            on_stop=self._on_stop,
            width=300
        )
        self.solver_panel.pack(fill="both", expand=True)
        
    def _load_levels(self):
        for widget in self.level_list_frame.winfo_children():
            widget.destroy()
            
        styled_label(self.level_list_frame, "Official Levels", font="subheading", variant="cyan").pack(anchor="w", pady=(0, 5))
        levels = list_official_levels()
        for i, (lvl_id, lvl_name) in enumerate(levels):
            btn = ctk.CTkButton(
                self.level_list_frame,
                text=f"{lvl_id}. {lvl_name}",
                fg_color=BG_DARK,
                hover_color=BG_SECONDARY,
                anchor="w",
                command=lambda id=lvl_id: self._on_level_select(id)
            )
            btn.pack(fill="x", pady=2)
            
        styled_label(self.level_list_frame, "Custom Levels", font="subheading", variant="cyan").pack(anchor="w", pady=(15, 5))
        try:
            custom_levels = list_custom_levels()
            if not custom_levels:
                styled_label(self.level_list_frame, "No custom levels found", variant="dim", font="small").pack(anchor="w")
            else:
                for idx, name in custom_levels:
                    btn = ctk.CTkButton(
                        self.level_list_frame,
                        text=f"C{idx}. {name}",
                        fg_color=BG_DARK,
                        hover_color=BG_SECONDARY,
                        anchor="w",
                        command=lambda id=idx: self._on_custom_level_select(id)
                    )
                    btn.pack(fill="x", pady=2)
        except Exception as e:
            styled_label(self.level_list_frame, "Error loading custom levels", variant="danger", font="small").pack(anchor="w")
            
    def _on_custom_level_select(self, level_num: int):
        self.current_level = load_custom_level_by_index(level_num)
        if self.current_level:
            self.viewer.load_level(self.current_level)
            self.solver_panel.set_level_info(self.current_level)
            self.solver_panel.set_status("Custom Level Loaded")
            self.best_solution = None
            self.solver_panel.btn_autoplay.configure(state="disabled")
            self._maybe_auto_run()

    def _on_level_select(self, level_num: int):
        self.current_level = load_official_level(level_num)
        if self.current_level:
            self.viewer.load_level(self.current_level)
            self.solver_panel.set_level_info(self.current_level)
            self.solver_panel.set_status("Level Loaded")
            self.best_solution = None
            self.solver_panel.btn_autoplay.configure(state="disabled")
            self._maybe_auto_run()

    def _maybe_auto_run(self):
        if not self.current_level:
            return
        if not self.solver_panel.is_auto_run_enabled():
            return
        if self.solver_panel.is_solving:
            return
        self.after(250, self._on_solve)
            
    def _on_analyze(self):
        if not self.current_level:
            return
        self.solver_panel.set_status("Analyzed", "success")
        
    def _on_solve(self):
        if not self.current_level:
            return
            
        settings = self.solver_panel.get_solver_settings()
        self.physics_sim = PhysicsSimulator(self.current_level)
        
        if settings["mode"] == "Classic GA":
            self.solver = GeneticSolver(
                self.physics_sim,
                population_size=settings["population_size"],
                mutation_rate=settings["mutation_rate"],
                progress_callback=self._on_solver_progress
            )
        else:
            self.solver = RobustSolver(
                self.physics_sim,
                population_size=settings["population_size"],
                mutation_rate=settings["mutation_rate"],
                progress_callback=self._on_solver_progress
            )
        
        self.solver_panel.start_solving()
        self.viewer.clear()
        self.viewer.load_level(self.current_level)
        
        self.solver_thread = threading.Thread(target=self._solve_thread, daemon=True)
        self.solver_thread.start()
        
    def _solve_thread(self):
        solution = self.solver.solve()
        self.after(0, self._on_solve_complete, solution)
        
    def _on_solver_progress(self, it, fitness, distance, reach, orb_hits, completed):
        self.after(0, self.solver_panel.update_progress, it, fitness, distance,
                   reach, orb_hits, completed)
            
    def _on_solve_complete(self, solution):
        self.best_solution = solution
        self.solver_panel.stop_solving()
        
        if solution and solution.completed:
            self.solver_panel.set_status("Solution Found!", "success")
            self.solver_panel.btn_autoplay.configure(state="normal")
            
            # Update viewer
            self.viewer.set_solution(solution.clicks.tolist(), self.physics_sim)

            if self.solver_panel.is_auto_run_enabled():
                self.after(300, self._on_autoplay)
        else:
            self.solver_panel.set_status("Failed to solve")
            
    def _on_autoplay(self):
        if not self.best_solution or not self.current_level:
            return
            
        if not self.memory_reader.is_attached():
            self.memory_reader.attach()
            
        if not self.memory_reader.is_attached():
            self.solver_panel.set_status("GD not running!", "danger")
            return
            
        macro = clicks_to_macro(self.best_solution.clicks.tolist(), fps=240, level_name=self.current_level.name)
        
        self.solver_panel.set_status("Auto-playing...", "cyan")
        
        def play_thread():
            self.input_handler.play_macro(macro)
            self.after(0, self.solver_panel.set_status, "Finished playing", "success")
            
        threading.Thread(target=play_thread, daemon=True).start()
        
    def _on_stop(self):
        if self.solver:
            self.solver.stop()
            self.solver_panel.stop_solving()
            
    def _start_gd_monitor(self):
        def monitor():
            while True:
                if not self.memory_reader.is_attached():
                    self.memory_reader.attach()
                    
                is_connected = self.memory_reader.is_attached()
                self.after(0, self.solver_panel.set_gd_connected, is_connected)
                time.sleep(2.0)
                
        threading.Thread(target=monitor, daemon=True).start()

if __name__ == "__main__":
    app = AiCheatApp()
    app.mainloop()
