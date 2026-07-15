import customtkinter as ctk
from gui.theme import styled_button, styled_label, styled_frame, BG_CARD, ACCENT_GREEN, ACCENT_MAGENTA
from core.level_parser import LevelData
from core.objects import ObjectType, get_object_info

class SolverPanel(ctk.CTkFrame):
    def __init__(self, parent, on_analyze, on_solve, on_autoplay, on_stop, **kwargs):
        super().__init__(parent, fg_color=BG_CARD, corner_radius=8, **kwargs)
        
        self.on_analyze = on_analyze
        self.on_solve = on_solve
        self.on_autoplay = on_autoplay
        self.on_stop = on_stop
        
        self.is_solving = False
        
        self._setup_ui()
        
    def _setup_ui(self):
        # Level Info Section
        info_frame = styled_frame(self, fg_color="transparent")
        info_frame.pack(fill="x", padx=15, pady=(15, 10))
        
        self.lbl_level_name = styled_label(info_frame, "No Level Selected", font="heading")
        self.lbl_level_name.pack(anchor="w")
        
        self.lbl_stats = styled_label(info_frame, "Objects: 0 | Length: 0", variant="secondary", font="small")
        self.lbl_stats.pack(anchor="w", pady=(2, 0))
        
        self.lbl_details = styled_label(info_frame, "Hazards: 0 | Portals: 0 | Orbs: 0", variant="dim", font="small")
        self.lbl_details.pack(anchor="w", pady=(2, 10))
        
        # Controls Section
        ctrl_frame = styled_frame(self, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=15, pady=10)
        
        self.btn_analyze = styled_button(ctrl_frame, "Analyze Level", self.on_analyze, variant="primary")
        self.btn_analyze.pack(fill="x", pady=5)
        
        self.btn_solve = styled_button(ctrl_frame, "Solve with AI", self.on_solve, variant="success")
        self.btn_solve.pack(fill="x", pady=5)
        
        self.btn_stop = styled_button(ctrl_frame, "Stop", self.on_stop, variant="danger")
        self.btn_stop.pack(fill="x", pady=5)
        self.btn_stop.pack_forget()
        
        # Solver mode
        mode_frame = styled_frame(self, fg_color="transparent")
        mode_frame.pack(fill="x", padx=15, pady=10)

        styled_label(mode_frame, "AI Mode", variant="secondary").pack(anchor="w")
        self.mode_var = ctk.StringVar(value="Robust AI")
        self.cmb_mode = ctk.CTkComboBox(
            mode_frame, values=["Robust AI", "Classic GA"],
            variable=self.mode_var, state="readonly", width=200
        )
        self.cmb_mode.pack(fill="x", pady=(0, 5))

        self.auto_run_var = ctk.BooleanVar(value=True)
        self.chk_auto_run = ctk.CTkCheckBox(
            mode_frame,
            text="Auto solve and play",
            variable=self.auto_run_var,
            onvalue=True,
            offvalue=False
        )
        self.chk_auto_run.pack(anchor="w", pady=(4, 0))

        # Sliders
        sliders_frame = styled_frame(self, fg_color="transparent")
        sliders_frame.pack(fill="x", padx=15, pady=10)
        
        styled_label(sliders_frame, "Population Size", variant="secondary").pack(anchor="w")
        self.slider_pop = ctk.CTkSlider(sliders_frame, from_=50, to=500, number_of_steps=9)
        self.slider_pop.set(200)
        self.slider_pop.pack(fill="x", pady=(0, 10))
        
        styled_label(sliders_frame, "Mutation Rate", variant="secondary").pack(anchor="w")
        self.slider_mut = ctk.CTkSlider(sliders_frame, from_=0.01, to=0.10, number_of_steps=9)
        self.slider_mut.set(0.03)
        self.slider_mut.pack(fill="x", pady=(0, 10))
        
        # Progress Section
        prog_frame = styled_frame(self, fg_color="transparent")
        prog_frame.pack(fill="x", padx=15, pady=10)
        
        self.lbl_status = styled_label(prog_frame, "Status: Idle", variant="primary", font="subheading")
        self.lbl_status.pack(anchor="w", pady=(0, 10))
        
        self.lbl_gen = styled_label(prog_frame, "Iteration: 0", variant="secondary")
        self.lbl_gen.pack(anchor="w")
        
        self.lbl_dist = styled_label(prog_frame, "Best Distance: 0.0", variant="secondary")
        self.lbl_dist.pack(anchor="w")

        self.lbl_reach = styled_label(prog_frame, "Reach: 0%", variant="secondary")
        self.lbl_reach.pack(anchor="w")

        self.lbl_orbs = styled_label(prog_frame, "Orbs Hit: 0", variant="secondary")
        self.lbl_orbs.pack(anchor="w")
        
        self.prog_bar = ctk.CTkProgressBar(prog_frame)
        self.prog_bar.set(0)
        self.prog_bar.pack(fill="x", pady=10)
        
        # Autoplay Section
        auto_frame = styled_frame(self, fg_color="transparent")
        auto_frame.pack(fill="x", side="bottom", padx=15, pady=15)
        
        self.lbl_gd_status = styled_label(auto_frame, "🔴 GD Not Detected", variant="danger", font="small")
        self.lbl_gd_status.pack(pady=(0, 10))
        
        self.btn_autoplay = styled_button(auto_frame, "Auto-Play in GD", self.on_autoplay, variant="danger")
        self.btn_autoplay.configure(state="disabled")
        self.btn_autoplay.pack(fill="x", pady=5)
        
    def set_level_info(self, level_data: LevelData):
        self.lbl_level_name.configure(text=level_data.name)
        
        obj_count = len(level_data.objects)
        max_x = max([obj.x for obj in level_data.objects]) if level_data.objects else 0
        
        self.lbl_stats.configure(text=f"Objects: {obj_count} | Length: {max_x:.0f}u")
        
        hazards = 0
        portals = 0
        orbs = 0
        for obj in level_data.objects:
            info = get_object_info(obj.id)
            if info:
                if info.type == ObjectType.HAZARD: hazards += 1
                elif "PORTAL" in info.type.name: portals += 1
                elif info.type == ObjectType.ORB: orbs += 1
                
        self.lbl_details.configure(text=f"Hazards: {hazards} | Portals: {portals} | Orbs: {orbs}")
        
    def set_status(self, text: str, variant="primary"):
        self.lbl_status.configure(text=f"Status: {text}", text_color=ACCENT_GREEN if variant=="success" else ACCENT_MAGENTA if variant=="danger" else "white")
        
    def update_progress(self, it, best_fitness, best_distance, reach, orb_hits, completed, max_dist=1000.0):
        self.lbl_gen.configure(text=f"Iteration: {it}")
        self.lbl_dist.configure(text=f"Best Distance: {best_distance:.0f}u")
        self.lbl_reach.configure(text=f"Reach: {reach*100:.0f}%")
        self.lbl_orbs.configure(text=f"Orbs Hit: {orb_hits}")

        prog = min(1.0, max(0.0, reach))
        self.prog_bar.set(prog)

        if completed:
            self.set_status("Solution Found!", "success")
            self.btn_autoplay.configure(state="normal")
            self.stop_solving()
            
    def set_gd_connected(self, connected: bool):
        if connected:
            self.lbl_gd_status.configure(text="🟢 GD Connected", text_color=ACCENT_GREEN)
        else:
            self.lbl_gd_status.configure(text="🔴 GD Not Detected", text_color=ACCENT_MAGENTA)
            
    def get_solver_settings(self):
        return {
            "mode": self.mode_var.get(),
            "population_size": int(self.slider_pop.get()),
            "mutation_rate": float(self.slider_mut.get())
        }

    def is_auto_run_enabled(self) -> bool:
        return bool(self.auto_run_var.get())
        
    def start_solving(self):
        self.is_solving = True
        self.btn_analyze.configure(state="disabled")
        self.btn_solve.pack_forget()
        self.btn_stop.pack(fill="x", pady=5)
        self.set_status("Solving...")
        
    def stop_solving(self):
        self.is_solving = False
        self.btn_analyze.configure(state="normal")
        self.btn_stop.pack_forget()
        self.btn_solve.pack(fill="x", pady=5)
        if self.lbl_status.cget("text") == "Status: Solving...":
            self.set_status("Stopped")
