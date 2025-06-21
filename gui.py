import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.pyplot as plt
import simulation # Import the refactored simulation script
import copy # For deepcopying params for cache check

# Default values from the simulation script (or user's original script)
DEFAULTS = {
    "region_xmin": -200.0, "region_xmax": 200.0, "region_ymin": -50.0, "region_ymax": 50.0,
    "grid_nx": 200, "grid_ny": 50, "obs_height_z": 0.0, # Reduced default grid for faster GUI testing
    "l1_top": 0.0, "l1_bottom": -10.0, "l1_density": 1900.0,
    "l2_top": -10.0, "l2_bottom": -30.0, "l2_density": 1700.0,
    "l3_top": -30.0, "l3_bottom": -100.0, "l3_density": 2300.0,
    "cavity_xmin": -20.0, "cavity_xmax": 20.0, "cavity_ymin": -10.0, "cavity_ymax": 10.0,
    "cavity_top": -40.0, "cavity_bottom": -60.0, "cavity_density": -4900.0,
    "building_xmin": 11.0, "building_xmax": 21.0, "building_ymin": -5.0, "building_ymax": 5.0,
    "building_top": 16.0, "building_bottom": -2.0, "building_density": 2500.0,
    "vis_elev": 0.0, "vis_azim": 120.0, "vis_zmin": -120.0, "vis_zmax": 30.0
}

class GravityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gravity Simulation Configuration")
        self.root.geometry("700x850")

        self.style = ttk.Style(self.root)
        self.style.theme_use('clam')

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        self.vars = {}
        self.cached_sim_params = None
        self.cached_calc_data = None

        self._create_tabs()
        self._create_action_buttons()

        self.plot_windows = {}
        self.load_defaults_callback()

    def _create_tabs(self):
        self.tab_global = ttk.Frame(self.notebook)
        self.tab_layers = ttk.Frame(self.notebook)
        self.tab_features = ttk.Frame(self.notebook)
        self.tab_visualization = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_global, text='Global & Grid')
        self.notebook.add(self.tab_layers, text='Geological Layers')
        self.notebook.add(self.tab_features, text='Features')
        self.notebook.add(self.tab_visualization, text='Visualization')

        self._populate_global_tab()
        self._populate_layers_tab()
        self._populate_features_tab()
        self._populate_visualization_tab()

    def _create_input_entry(self, parent, label_text, var_key, default_value, row, col_label=0, col_entry=1, entry_type='float', **kwargs):
        ttk.Label(parent, text=label_text).grid(row=row, column=col_label, padx=5, pady=3, sticky='w')
        if entry_type == 'int':
            var = tk.IntVar(value=int(default_value))
        else:
            var = tk.DoubleVar(value=float(default_value))

        self.vars[var_key] = var
        entry = ttk.Entry(parent, textvariable=var, width=10, **kwargs)
        entry.grid(row=row, column=col_entry, padx=5, pady=3, sticky='ew')
        # Track changes to invalidate cache
        var.trace_add("write", lambda *args, vk=var_key: self._invalidate_cache_on_param_change(vk))
        return var

    def _invalidate_cache_on_param_change(self, var_key):
        # Visualization params changing should not invalidate data cache, only plot cache (if any)
        # For simplicity now, any tracked var change invalidates data.
        # More sophisticated would be to group params (sim vs viz)
        vis_params_keys = ["vis_elev", "vis_azim", "vis_zmin", "vis_zmax"]
        if var_key not in vis_params_keys:
            # print(f"Data cache invalidated due to change in: {var_key}")
            self.cached_calc_data = None
            self.cached_sim_params = None


    def _populate_global_tab(self):
        frame = ttk.Labelframe(self.tab_global, text="Domain Size", padding=(10,5))
        frame.pack(fill='x', padx=10, pady=5)
        frame.columnconfigure(1, weight=1); frame.columnconfigure(3, weight=1)
        self._create_input_entry(frame, "Domain Xmin (m):", "region_xmin", DEFAULTS["region_xmin"], 0, 0)
        self._create_input_entry(frame, "Domain Xmax (m):", "region_xmax", DEFAULTS["region_xmax"], 0, 2)
        self._create_input_entry(frame, "Domain Ymin (m):", "region_ymin", DEFAULTS["region_ymin"], 1, 0)
        self._create_input_entry(frame, "Domain Ymax (m):", "region_ymax", DEFAULTS["region_ymax"], 1, 2)

        frame_grid = ttk.Labelframe(self.tab_global, text="Observation Grid", padding=(10,5))
        frame_grid.pack(fill='x', padx=10, pady=5)
        frame_grid.columnconfigure(1, weight=1); frame_grid.columnconfigure(3, weight=1)
        self._create_input_entry(frame_grid, "Grid Res. Nx:", "grid_nx", DEFAULTS["grid_nx"], 0,0, entry_type='int')
        self._create_input_entry(frame_grid, "Grid Res. Ny:", "grid_ny", DEFAULTS["grid_ny"], 0,2, entry_type='int')
        self._create_input_entry(frame_grid, "Obs. Height Z (m):", "obs_height_z", DEFAULTS["obs_height_z"], 1,0)

    def _populate_layers_tab(self):
        layers_notebook = ttk.Notebook(self.tab_layers)
        layers_notebook.pack(expand=True, fill='both', padx=5, pady=5)
        layer_params = [
            ("Layer 1 (Top)", "l1", {"top": DEFAULTS["l1_top"], "bottom": DEFAULTS["l1_bottom"], "density": DEFAULTS["l1_density"]}),
            ("L2 (Intermediate)", "l2", {"top": DEFAULTS["l2_top"], "bottom": DEFAULTS["l2_bottom"], "density": DEFAULTS["l2_density"]}),
            ("Layer 3 (Deep)", "l3", {"top": DEFAULTS["l3_top"], "bottom": DEFAULTS["l3_bottom"], "density": DEFAULTS["l3_density"]})
        ]
        for name, prefix, params_dict in layer_params:
            tab = ttk.Frame(layers_notebook)
            layers_notebook.add(tab, text=name)
            frame = ttk.Labelframe(tab, text=f"{name} Properties", padding=(10,5))
            frame.pack(fill='both', expand=True, padx=10, pady=10)
            frame.columnconfigure(1, weight=1)
            self._create_input_entry(frame, "Top Z (m):", f"{prefix}_top", params_dict["top"], 0)
            self._create_input_entry(frame, "Bottom Z (m):", f"{prefix}_bottom", params_dict["bottom"], 1)
            self._create_input_entry(frame, "Density (kg/m³):", f"{prefix}_density", params_dict["density"], 2)

    def _populate_features_tab(self):
        features_notebook = ttk.Notebook(self.tab_features)
        features_notebook.pack(expand=True, fill='both', padx=5, pady=5)
        tab_cavity = ttk.Frame(features_notebook); features_notebook.add(tab_cavity, text='Cavity')
        fc = ttk.Labelframe(tab_cavity, text="Cavity Properties", padding=(10,5))
        fc.pack(fill='both', expand=True, padx=10, pady=10)
        fc.columnconfigure(1, weight=1); fc.columnconfigure(3, weight=1)
        self._create_input_entry(fc, "Xmin (m):", "cavity_xmin", DEFAULTS["cavity_xmin"], 0,0)
        self._create_input_entry(fc, "Xmax (m):", "cavity_xmax", DEFAULTS["cavity_xmax"], 0,2)
        self._create_input_entry(fc, "Ymin (m):", "cavity_ymin", DEFAULTS["cavity_ymin"], 1,0)
        self._create_input_entry(fc, "Ymax (m):", "cavity_ymax", DEFAULTS["cavity_ymax"], 1,2)
        self._create_input_entry(fc, "Top Z (m):", "cavity_top", DEFAULTS["cavity_top"], 2,0)
        self._create_input_entry(fc, "Bottom Z (m):", "cavity_bottom", DEFAULTS["cavity_bottom"], 2,2)
        self._create_input_entry(fc, "Density Contrast:", "cavity_density", DEFAULTS["cavity_density"], 3,0, col_entry=1)

        tab_building = ttk.Frame(features_notebook); features_notebook.add(tab_building, text='Building')
        fb = ttk.Labelframe(tab_building, text="Building Properties", padding=(10,5))
        fb.pack(fill='both', expand=True, padx=10, pady=10)
        fb.columnconfigure(1, weight=1); fb.columnconfigure(3, weight=1)
        self._create_input_entry(fb, "Xmin (m):", "building_xmin", DEFAULTS["building_xmin"], 0,0)
        self._create_input_entry(fb, "Xmax (m):", "building_xmax", DEFAULTS["building_xmax"], 0,2)
        self._create_input_entry(fb, "Ymin (m):", "building_ymin", DEFAULTS["building_ymin"], 1,0)
        self._create_input_entry(fb, "Ymax (m):", "building_ymax", DEFAULTS["building_ymax"], 1,2)
        self._create_input_entry(fb, "Top Z (m):", "building_top", DEFAULTS["building_top"], 2,0)
        self._create_input_entry(fb, "Bottom Z (m):", "building_bottom", DEFAULTS["building_bottom"], 2,2)
        self._create_input_entry(fb, "Density (kg/m³):", "building_density", DEFAULTS["building_density"], 3,0, col_entry=1)

    def _populate_visualization_tab(self):
        frame_view = ttk.Labelframe(self.tab_visualization, text="3D View Control", padding=(10,5))
        frame_view.pack(fill='x', padx=10, pady=5); frame_view.columnconfigure(1, weight=1)
        self._create_input_entry(frame_view, "Elevation Angle:", "vis_elev", DEFAULTS["vis_elev"], 0)
        self._create_input_entry(frame_view, "Azimuth Angle:", "vis_azim", DEFAULTS["vis_azim"], 1)

        frame_zlim = ttk.Labelframe(self.tab_visualization, text="3D Plot Z-Limits", padding=(10,5))
        frame_zlim.pack(fill='x', padx=10, pady=5); frame_zlim.columnconfigure(1, weight=1)
        self._create_input_entry(frame_zlim, "Min Z Display:", "vis_zmin", DEFAULTS["vis_zmin"], 0)
        self._create_input_entry(frame_zlim, "Max Z Display:", "vis_zmax", DEFAULTS["vis_zmax"], 1)

    def _create_action_buttons(self):
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill='x', padx=10, pady=(5,10), side='bottom')
        btn_configs = [
            ("Run & Plot All", self.run_all_callback),
            ("Plot 3D Model", self.plot_3d_callback),
            ("Plot Anomalies", self.plot_anomalies_callback),
            ("Load Defaults", self.load_defaults_callback)
        ]
        for text, cmd in btn_configs:
            ttk.Button(button_frame, text=text, command=cmd).pack(side='left', padx=3, expand=True, fill='x')
        ttk.Button(button_frame, text="Quit", command=self.root.quit).pack(side='right', padx=3)

    def _get_sim_params_from_gui(self):
        params_raw = {key: var.get() for key, var in self.vars.items()}
        params = {}
        for key, val_str in params_raw.items():
            try:
                params[key] = int(val_str) if key in ["grid_nx", "grid_ny"] else float(val_str)
            except ValueError:
                messagebox.showerror("Input Error", f"Invalid input for {key.replace('_', ' ').title()}: '{val_str}' is not a number.")
                return None

        def v_b(mn, mx, n, d=False): # validate_bounds
            op, text = ((mn < mx), "strictly less than") if not d else ((mn < mx), "numerically greater than (e.g. Top 0, Bottom -10)")
            # For depth, top is "larger" (less negative or more positive) than bottom. So top > bottom.
            # Example: top=0, bottom=-10. Correct is 0 > -10.
            # For GUI: user enters -10 for bottom, 0 for top. params["l1_bottom"] = -10, params["l1_top"] = 0
            # So we need params[f"{prefix}_top"] > params[f"{prefix}_bottom"]
            # The check for depth should be if top_val <= bottom_val, then error.
            if d: # depth check: top should be > bottom
                if mn >= mx: # e.g. top -20, bottom -10 -> -20 >= -10 is false. Correct. top -10, bottom -20 -> -10 >= -20 true. Error.
                             # No, this is wrong. top_val = -10, bottom_val = -20. mx = -10, mn = -20. mn < mx.
                             # For depth, top_val should be greater than bottom_val.
                             # So if params["prefix_top"] <= params["prefix_bottom"] -> error
                    messagebox.showerror("Input Error", f"{n}: Top Z must be numerically greater than Bottom Z (e.g., Top 0, Bottom -10).")
                    return False
            elif mn >= mx: # Normal check min < max
                 messagebox.showerror("Input Error", f"{n}: Min value must be {text} Max value.")
                 return False
            return True

        if not v_b(params["region_xmin"], params["region_xmax"], "Domain X"): return None
        if not v_b(params["region_ymin"], params["region_ymax"], "Domain Y"): return None

        if not v_b(params["l1_bottom"], params["l1_top"], "Layer 1 Z", d=True): return None
        if not v_b(params["l2_bottom"], params["l2_top"], "Layer 2 Z", d=True): return None
        if not v_b(params["l3_bottom"], params["l3_top"], "Layer 3 Z", d=True): return None

        if not v_b(params["cavity_xmin"], params["cavity_xmax"], "Cavity X"): return None
        if not v_b(params["cavity_ymin"], params["cavity_ymax"], "Cavity Y"): return None
        if not v_b(params["cavity_bottom"], params["cavity_top"], "Cavity Z", d=True): return None

        if not v_b(params["building_xmin"], params["building_xmax"], "Building X"): return None
        if not v_b(params["building_ymin"], params["building_ymax"], "Building Y"): return None
        if not v_b(params["building_bottom"], params["building_top"], "Building Z", d=True): return None

        if params["grid_nx"] <= 0 or params["grid_ny"] <= 0:
            messagebox.showerror("Input Error", "Grid resolutions (Nx, Ny) must be positive integers.")
            return None

        # Prepare for simulation.py structure
        sim_params_final = copy.deepcopy(params) # Start with all validated individual params
        sim_params_final["region"] = (params["region_xmin"], params["region_xmax"], params["region_ymin"], params["region_ymax"])
        sim_params_final["shape"] = (params["grid_nx"], params["grid_ny"])
        sim_params_final["extra_coords"] = params["obs_height_z"]
        sim_params_final["cavity_corners"] = (params["cavity_xmin"], params["cavity_xmax"], params["cavity_ymin"], params["cavity_ymax"])
        sim_params_final["building_corners"] = (params["building_xmin"], params["building_xmax"], params["building_ymin"], params["building_ymax"])
        return sim_params_final

    def _display_figure_in_new_window(self, fig, title="Plot"):
        if title in self.plot_windows and self.plot_windows[title].winfo_exists():
            self.plot_windows[title].destroy()
        plot_window = tk.Toplevel(self.root); plot_window.title(title); plot_window.geometry("900x700")
        canvas = FigureCanvasTkAgg(fig, master=plot_window)
        NavigationToolbar2Tk(canvas, plot_window)
        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.plot_windows[title] = plot_window
        canvas.draw_idle()

    def _get_or_calculate_data(self, sim_params):
        # Check if current sim_params (excluding viz-only ones) match cached ones
        params_for_cache_check = {k: v for k, v in sim_params.items() if k not in ["vis_elev", "vis_azim", "vis_zmin", "vis_zmax"]}

        if self.cached_calc_data is not None and self.cached_sim_params == params_for_cache_check:
            # print("Using cached calculation data.")
            return self.cached_calc_data

        # print("Calculating new data.")
        plt.close('all')
        self.cached_calc_data = simulation.calculate_gravity_components(sim_params)
        self.cached_sim_params = params_for_cache_check # Cache the params that led to this data
        return self.cached_calc_data

    def run_all_callback(self):
        sim_params = self._get_sim_params_from_gui()
        if sim_params is None: return
        try:
            calculated_data = self._get_or_calculate_data(sim_params)
            if calculated_data is None: return # Should not happen if _get_sim_params_from_gui worked

            # Clear only plot windows related to "all plots" before regenerating
            all_plot_keys = ["3d_model", "true_anomaly", "comparative_anomalies", "cross_section_cavity",
                             "cross_section_building", "total_anomaly_cavity", "total_anomaly_building",
                             "corrected_trend_anomaly"]
            for key in all_plot_keys:
                 if key in self.plot_windows and self.plot_windows[key].winfo_exists():
                    self.plot_windows[key].destroy()

            figures = simulation.generate_all_plots(sim_params, calculated_data)
            plot_titles = simulation.DEFAULT_PLOT_TITLES if hasattr(simulation, 'DEFAULT_PLOT_TITLES') else {} # Get titles from simulation if defined

            for key, fig_obj in figures.items():
                title = plot_titles.get(key, key.replace("_", " ").title()) # Default title from key
                self._display_figure_in_new_window(fig_obj, title)
            messagebox.showinfo("Simulation Complete", "Simulation and all plots generated.")
        except Exception as e:
            messagebox.showerror("Simulation Error", f"An error occurred: {e}\n{traceback.format_exc()}")


    def plot_3d_callback(self):
        sim_params = self._get_sim_params_from_gui()
        if sim_params is None: return
        try:
            # 3D model plot only depends on geometric params, not full gravity calculation usually
            # However, our current plot_3d_model in simulation.py doesn't take calculated_data
            # We pass sim_params which includes view angles.
            # For future, if 3D plot needs data (e.g. coloring by density), it would need calculated_data.
            # No need to call _get_or_calculate_data if plot_3d_model is purely geometric.

            # If plot_3d_model is purely geometric and doesn't need calculated_data:
            fig_3d = simulation.plot_3d_model(sim_params)
            self._display_figure_in_new_window(fig_3d, "3D Model")

        except Exception as e:
            messagebox.showerror("Plotting Error", f"Failed to generate 3D plot: {e}\n{traceback.format_exc()}")

    def plot_anomalies_callback(self):
        sim_params = self._get_sim_params_from_gui()
        if sim_params is None: return
        try:
            calculated_data = self._get_or_calculate_data(sim_params)
            if calculated_data is None: return

            anomaly_plot_keys_map = {
                "true_anomaly": simulation.plot_true_anomaly,
                "comparative_anomalies": simulation.plot_comparative_anomalies,
                "total_anomaly_cavity": lambda p,d: simulation.plot_total_anomaly(p,d,kind="cavity"),
                "total_anomaly_building": lambda p,d: simulation.plot_total_anomaly(p,d,kind="building_cavity"),
                "corrected_trend_anomaly": simulation.plot_corrected_trend_anomaly
            }
            plot_titles = simulation.DEFAULT_PLOT_TITLES if hasattr(simulation, 'DEFAULT_PLOT_TITLES') else {}

            for key, plot_func in anomaly_plot_keys_map.items():
                fig = plot_func(sim_params, calculated_data)
                title = plot_titles.get(key, key.replace("_", " ").title())
                self._display_figure_in_new_window(fig, title)
            messagebox.showinfo("Plotting Complete", "Anomaly plots generated.")
        except Exception as e:
            messagebox.showerror("Plotting Error", f"Failed to generate anomaly plots: {e}\n{traceback.format_exc()}")

    def load_defaults_callback(self):
        for key, default_val in DEFAULTS.items():
            if key in self.vars:
                self.vars[key].set(default_val)
        self.cached_calc_data = None # Invalidate cache when defaults are loaded
        self.cached_sim_params = None
        # print("Defaults Loaded, cache invalidated.")

import traceback # Add this at the top if not already there

if __name__ == '__main__':
    main_root = tk.Tk()
    app = GravityApp(main_root)
    main_root.mainloop()
