import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Try importing Harmonica and Verde for simulation capabilities
try:
    import harmonica as hm
    import verde
    from choclo.prism import Rectangle # For Prism class
    FATIANDO_INSTALLED = True
except ImportError:
    FATIANDO_INSTALLED = False
    print("INFO: Harmonica, Verde, or Choclo not installed. Gravity simulation will be disabled.")


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Fatiando a Terra Modeler")

        # Initialize non-widget attributes first
        self.gravity_data = None
        self.grid_coords = None
        self.results_figure_canvas = None # For Matplotlib canvas
        self.objects = []
        self.selected_object_canvas_id = None
        self._drag_data = {"x": 0, "y": 0, "item": None}
        self._init_completed = False # Flag to check __init__ completion

        try:
            # --- Main Frames ---
            self.model_editor_frame = ttk.LabelFrame(self, text="Model Editor")
            self.control_panel_frame = ttk.LabelFrame(self, text="Control Panel")
            self.results_display_frame = ttk.LabelFrame(self, text="Results Display")

            self.model_editor_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
            self.control_panel_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
            self.results_display_frame.grid(row=0, column=1, rowspan=2, padx=10, pady=10, sticky="nsew")

            self.grid_rowconfigure(0, weight=1)
            self.grid_rowconfigure(1, weight=1)
            self.grid_columnconfigure(0, weight=2)
            self.grid_columnconfigure(1, weight=1)

            # --- Model Editor Frame Content ---
            for widget in self.model_editor_frame.winfo_children(): widget.destroy() # Clear if any (e.g. during re-init)
            self.model_canvas = tk.Canvas(self.model_editor_frame, bg="white", relief=tk.SUNKEN, borderwidth=1)
            self.model_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)

            properties_frame = ttk.Frame(self.model_editor_frame)
            properties_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)

            # Input fields: Label, X, Y, Width, Height, Depth (Z-extent), Density
            self.label_var = tk.StringVar()
            ttk.Label(properties_frame, text="Label:").grid(row=0, column=0, padx=2, pady=2, sticky="w")
            self.label_entry = ttk.Entry(properties_frame, textvariable=self.label_var)
            self.label_entry.grid(row=0, column=1, columnspan=3, padx=2, pady=2, sticky="ew") # Span for label

            self.x_var = tk.DoubleVar(value=10.0)
            ttk.Label(properties_frame, text="X:").grid(row=1, column=0, padx=2, pady=2, sticky="w")
            self.x_entry = ttk.Entry(properties_frame, textvariable=self.x_var, width=7)
            self.x_entry.grid(row=1, column=1, padx=2, pady=2, sticky="ew")

            self.y_var = tk.DoubleVar(value=10.0)
            ttk.Label(properties_frame, text="Y:").grid(row=1, column=2, padx=2, pady=2, sticky="w")
            self.y_entry = ttk.Entry(properties_frame, textvariable=self.y_var, width=7)
            self.y_entry.grid(row=1, column=3, padx=2, pady=2, sticky="ew")

            self.width_var = tk.DoubleVar(value=50.0)
            ttk.Label(properties_frame, text="Width:").grid(row=2, column=0, padx=2, pady=2, sticky="w")
            self.width_entry = ttk.Entry(properties_frame, textvariable=self.width_var, width=7)
            self.width_entry.grid(row=2, column=1, padx=2, pady=2, sticky="ew")

            self.height_var = tk.DoubleVar(value=30.0)
            ttk.Label(properties_frame, text="Height:").grid(row=2, column=2, padx=2, pady=2, sticky="w")
            self.height_entry = ttk.Entry(properties_frame, textvariable=self.height_var, width=7)
            self.height_entry.grid(row=2, column=3, padx=2, pady=2, sticky="ew")

            self.depth_var = tk.DoubleVar(value=20.0) # Z-extent
            ttk.Label(properties_frame, text="Depth (Z-extent):").grid(row=3, column=0, padx=2, pady=2, sticky="w")
            self.depth_entry = ttk.Entry(properties_frame, textvariable=self.depth_var, width=7)
            self.depth_entry.grid(row=3, column=1, padx=2, pady=2, sticky="ew")

            self.density_var = tk.DoubleVar(value=2700.0)
            ttk.Label(properties_frame, text="Density (kg/m^3):").grid(row=3, column=2, padx=2, pady=2, sticky="w")
            self.density_entry = ttk.Entry(properties_frame, textvariable=self.density_var, width=7)
            self.density_entry.grid(row=3, column=3, padx=2, pady=2, sticky="ew")

            properties_frame.columnconfigure(1, weight=1)
            properties_frame.columnconfigure(3, weight=1)

            buttons_frame = ttk.Frame(self.model_editor_frame)
            buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
            self.add_building_button = ttk.Button(buttons_frame, text="Add Building", command=lambda: self.add_object("building"))
            self.add_building_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.add_void_button = ttk.Button(buttons_frame, text="Add Void", command=lambda: self.add_object("void"))
            self.add_void_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.update_props_button = ttk.Button(buttons_frame, text="Update Properties", command=self.update_selected_object_properties_from_entries)
            self.update_props_button.pack(side=tk.RIGHT, padx=5, pady=2)

            # --- Control Panel Frame Content ---
            for widget in self.control_panel_frame.winfo_children(): widget.destroy()
            cp_buttons_frame = ttk.Frame(self.control_panel_frame)
            cp_buttons_frame.pack(pady=10, padx=10, fill=tk.X)

            self.cp_add_building_button = ttk.Button(cp_buttons_frame, text="Add Building", command=lambda: self.add_object("building"))
            self.cp_add_building_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.cp_add_void_button = ttk.Button(cp_buttons_frame, text="Add Void", command=lambda: self.add_object("void"))
            self.cp_add_void_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.simulate_button = ttk.Button(cp_buttons_frame, text="Simulate Gravity", command=self.simulate_gravity)
            self.simulate_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.clear_scene_button = ttk.Button(cp_buttons_frame, text="Clear Scene", command=self.clear_scene)
            self.clear_scene_button.pack(side=tk.LEFT, padx=5, pady=2)
            self.save_model_button = ttk.Button(cp_buttons_frame, text="Save Model", command=self.save_model_placeholder)
            self.save_model_button.pack(side=tk.LEFT, padx=5, pady=2)

            sim_params_frame = ttk.LabelFrame(self.control_panel_frame, text="Simulation Parameters")
            sim_params_frame.pack(pady=10, padx=10, fill=tk.X)

            self.obs_height_var = tk.DoubleVar(value=100.0)
            ttk.Label(sim_params_frame, text="Obs. Height (Z, meters):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
            self.obs_height_entry = ttk.Entry(sim_params_frame, textvariable=self.obs_height_var, width=10)
            self.obs_height_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

            self.grid_spacing_x_var = tk.DoubleVar(value=20.0)
            ttk.Label(sim_params_frame, text="Grid Spacing X (meters):").grid(row=1, column=0, padx=5, pady=5, sticky="w")
            self.grid_spacing_x_entry = ttk.Entry(sim_params_frame, textvariable=self.grid_spacing_x_var, width=10)
            self.grid_spacing_x_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

            self.grid_spacing_y_var = tk.DoubleVar(value=20.0)
            ttk.Label(sim_params_frame, text="Grid Spacing Y (meters):").grid(row=2, column=0, padx=5, pady=5, sticky="w")
            self.grid_spacing_y_entry = ttk.Entry(sim_params_frame, textvariable=self.grid_spacing_y_var, width=10)
            self.grid_spacing_y_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")

            self.gravity_unit_var = tk.StringVar(value="mGal")
            ttk.Label(sim_params_frame, text="Gravity Unit:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
            self.gravity_unit_options = ["mGal", "µGal", "SI"]
            self.gravity_unit_menu = ttk.Combobox(sim_params_frame, textvariable=self.gravity_unit_var, values=self.gravity_unit_options, state="readonly", width=8)
            self.gravity_unit_menu.grid(row=3, column=1, padx=5, pady=5, sticky="ew")
            sim_params_frame.columnconfigure(1, weight=1)

            # --- Results Display Frame Content ---
            self.results_buttons_frame = ttk.Frame(self.results_display_frame)
            self.results_buttons_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=2)

            self.export_map_button = ttk.Button(self.results_buttons_frame, text="Export Map (PNG)", command=self.export_map_png, state=tk.DISABLED)
            self.export_map_button.pack(side=tk.LEFT, padx=5)
            self.export_data_button = ttk.Button(self.results_buttons_frame, text="Export Data (CSV)", command=self.export_data_csv, state=tk.DISABLED)
            self.export_data_button.pack(side=tk.LEFT, padx=5)

            self.plot_area_frame = ttk.Frame(self.results_display_frame)
            self.plot_area_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True, padx=5, pady=5)

            self.results_placeholder_label = ttk.Label(self.plot_area_frame, text="Results will be displayed here.", anchor="center")
            self.results_placeholder_label.pack(fill=tk.BOTH, expand=True)

            self._init_completed = True # Set flag only if all UI setup succeeds

        except Exception as e:
            print(f"Error during Application __init__: {e}")
            import traceback
            traceback.print_exc()
            # self._init_completed remains False if an error occurs during UI setup

    def add_object(self, object_type):
        try:
            x = self.x_var.get()
            y = self.y_var.get()
            width = self.width_var.get() # GUI width in pixels/meters
            height = self.height_var.get() # GUI height in pixels/meters (used for prism's N-S extent)
            depth_extent = self.depth_var.get() # Z-extent of the prism (thickness)
            density = self.density_var.get()
            label = self.label_var.get() if self.label_var.get() else f"{object_type.capitalize()} {len(self.objects) + 1}"

            if width <= 0 or height <= 0 or depth_extent <= 0:
                messagebox.showerror("Error", "Dimensions (Width, Height, Depth-extent) must be positive.")
                return
        except tk.TclError:
            messagebox.showerror("Error", "Invalid input for dimensions or density.")
            return

        color = "blue" if object_type == "building" else "grey"
        canvas_id = self.model_canvas.create_rectangle(
            x, y, x + width, y + height,
            fill=color, outline="black", tags=(object_type, "draggable")
        )

        obj_data = {
            "canvas_id": canvas_id,
            "type": object_type,
            "x": x, "y": y,
            "width": width,
            "height": height,
            "depth_extent": depth_extent,
            "density": density, "label": label
        }
        self.objects.append(obj_data)
        self.model_canvas.tag_bind(canvas_id, "<ButtonPress-1>", lambda event, c_id=canvas_id: self.on_object_press(event, c_id))
        self.model_canvas.tag_bind(canvas_id, "<B1-Motion>", self.on_object_drag)
        self.model_canvas.tag_bind(canvas_id, "<ButtonRelease-1>", self.on_object_release)
        print(f"Added {object_type}: {obj_data}")

    def get_object_by_canvas_id(self, canvas_id):
        for obj in self.objects:
            if obj["canvas_id"] == canvas_id:
                return obj
        return None

    def on_object_press(self, event, canvas_id):
        self.selected_object_canvas_id = canvas_id
        selected_obj_data = self.get_object_by_canvas_id(canvas_id)

        if selected_obj_data:
            self._drag_data["item"] = canvas_id
            bbox = self.model_canvas.bbox(canvas_id)
            self._drag_data["x_offset"] = event.x - bbox[0]
            self._drag_data["y_offset"] = event.y - bbox[1]

            self.x_var.set(selected_obj_data["x"])
            self.y_var.set(selected_obj_data["y"])
            self.width_var.set(selected_obj_data["width"])
            self.height_var.set(selected_obj_data["height"])
            self.depth_var.set(selected_obj_data["depth_extent"])
            self.density_var.set(selected_obj_data["density"])
            self.label_var.set(selected_obj_data["label"])

            self.model_canvas.tag_raise(canvas_id)
            print(f"Selected: {selected_obj_data}")

    def on_object_drag(self, event):
        if self._drag_data["item"]:
            new_x1 = event.x - self._drag_data["x_offset"]
            new_y1 = event.y - self._drag_data["y_offset"]
            selected_obj_data = self.get_object_by_canvas_id(self._drag_data["item"])
            if selected_obj_data:
                new_x2 = new_x1 + selected_obj_data["width"]
                new_y2 = new_y1 + selected_obj_data["height"]
                self.model_canvas.coords(self._drag_data["item"], new_x1, new_y1, new_x2, new_y2)
                self.x_var.set(round(new_x1, 2))
                self.y_var.set(round(new_y1, 2))

    def on_object_release(self, event):
        if self._drag_data["item"]:
            selected_obj_data = self.get_object_by_canvas_id(self._drag_data["item"])
            if selected_obj_data:
                new_coords = self.model_canvas.coords(self._drag_data["item"])
                new_x = new_coords[0]
                new_y = new_coords[1]
                selected_obj_data["x"] = new_x
                selected_obj_data["y"] = new_y
                self.x_var.set(round(new_x,2))
                self.y_var.set(round(new_y,2))
                print(f"Moved {selected_obj_data['label']} to ({new_x:.2f}, {new_y:.2f})")
        self._drag_data["item"] = None
        self._drag_data["x_offset"] = 0
        self._drag_data["y_offset"] = 0

    def update_selected_object_properties_from_entries(self):
        if not self.selected_object_canvas_id:
            messagebox.showinfo("Info", "No object selected to update.")
            return
        selected_obj_data = self.get_object_by_canvas_id(self.selected_object_canvas_id)
        if not selected_obj_data:
            messagebox.showerror("Error", "Selected object data not found.")
            return
        try:
            new_width = self.width_var.get()
            new_height = self.height_var.get()
            new_depth_extent = self.depth_var.get()
            new_density = self.density_var.get()
            new_label = self.label_var.get()

            if new_width <= 0 or new_height <= 0 or new_depth_extent <= 0:
                messagebox.showerror("Error","Dimensions (Width, Height, Depth-extent) must be positive.")
                return
        except tk.TclError:
            messagebox.showerror("Error", "Invalid input for dimensions or density.")
            return

        selected_obj_data["width"] = new_width
        selected_obj_data["height"] = new_height
        selected_obj_data["depth_extent"] = new_depth_extent
        selected_obj_data["density"] = new_density
        selected_obj_data["label"] = new_label
        selected_obj_data["x"] = self.x_var.get()
        selected_obj_data["y"] = self.y_var.get()

        self.model_canvas.coords(
            self.selected_object_canvas_id,
            selected_obj_data["x"], selected_obj_data["y"],
            selected_obj_data["x"] + new_width, selected_obj_data["y"] + new_height
        )
        print(f"Updated properties for {selected_obj_data['label']}: {selected_obj_data}")

    def simulate_gravity(self):
        if not FATIANDO_INSTALLED:
            messagebox.showerror("Error", "Harmonica/Verde/Choclo libraries not installed. Cannot simulate.")
            return

        if not self.objects:
            messagebox.showinfo("Info", "No objects in the model to simulate.")
            return

        try:
            obs_height_z = self.obs_height_var.get()
            grid_spacing_x = self.grid_spacing_x_var.get()
            grid_spacing_y = self.grid_spacing_y_var.get()
            gravity_unit_factor = 1.0
            selected_unit = self.gravity_unit_var.get()
            if selected_unit == "mGal":
                gravity_unit_factor = 1e5
            elif selected_unit == "µGal":
                gravity_unit_factor = 1e8

            if grid_spacing_x <=0 or grid_spacing_y <=0:
                messagebox.showerror("Error", "Grid spacing must be positive.")
                return

        except tk.TclError:
            messagebox.showerror("Error", "Invalid simulation parameters.")
            return

        min_x, max_x, min_y, max_y = float('inf'), float('-inf'), float('inf'), float('-inf')
        if not self.objects:
            return

        for obj_data in self.objects:
            min_x = min(min_x, obj_data["x"])
            max_x = max(max_x, obj_data["x"] + obj_data["width"])
            min_y = min(min_y, obj_data["y"])
            max_y = max(max_y, obj_data["y"] + obj_data["height"])

        padding = max(grid_spacing_x, grid_spacing_y) * 5
        region = (min_x - padding, max_x + padding, min_y - padding, max_y + padding)

        try:
            self.grid_coords = verde.grid_coordinates(
                region=region,
                spacing=(grid_spacing_x, grid_spacing_y),
                pixel_register=True
            )
            coordinates = (self.grid_coords[0].ravel(), self.grid_coords[1].ravel(), np.full_like(self.grid_coords[0].ravel(), obs_height_z))
        except Exception as e:
            messagebox.showerror("Error creating grid", f"Verde grid_coordinates failed: {e}")
            return

        prisms = []
        for obj_data in self.objects:
            prism_west = obj_data["x"]
            prism_east = obj_data["x"] + obj_data["width"]
            prism_south = obj_data["y"]
            prism_north = obj_data["y"] + obj_data["height"]

            density_val = obj_data["density"]

            if obj_data["type"] == "building":
                bottom_z = 0
                top_z = obj_data["depth_extent"]
            elif obj_data["type"] == "void":
                bottom_z = -obj_data["depth_extent"]
                top_z = 0
            else:
                continue

            prisms.append(Rectangle(
                prism_west, prism_east, prism_south, prism_north, bottom_z, top_z,
                density=density_val
            ))

        if not prisms:
            messagebox.showinfo("Info", "No valid prisms created from objects.")
            return

        try:
            self.gravity_data = hm.prism_gravity(coordinates, prisms, field="g_z") * gravity_unit_factor
            self.gravity_data = self.gravity_data.reshape(self.grid_coords[0].shape)
        except Exception as e:
            messagebox.showerror("Error during simulation", f"Harmonica prism_gravity failed: {e}")
            self.gravity_data = None
            self.grid_coords = None
            return

        self.plot_gravity_map()
        self.export_map_button.config(state=tk.NORMAL)
        self.export_data_button.config(state=tk.NORMAL)


    def clear_results_display(self):
        if self.results_figure_canvas:
            self.results_figure_canvas.get_tk_widget().destroy()
            self.results_figure_canvas = None

        for widget in self.plot_area_frame.winfo_children():
            widget.destroy()

        self.export_map_button.config(state=tk.DISABLED)
        self.export_data_button.config(state=tk.DISABLED)


    def plot_gravity_map(self):
        if self.gravity_data is None or self.grid_coords is None:
            self.clear_results_display()
            self.results_placeholder_label = ttk.Label(self.plot_area_frame, text="No data to display.", anchor="center")
            self.results_placeholder_label.pack(fill=tk.BOTH, expand=True)
            return

        self.clear_results_display()

        fig = plt.figure(figsize=(6, 5))
        ax = fig.add_subplot(111)

        try:
            mesh = ax.pcolormesh(self.grid_coords[0], self.grid_coords[1], self.gravity_data, shading='auto', cmap='viridis')
            fig.colorbar(mesh, ax=ax, label=f"Gravity Anomaly ({self.gravity_unit_var.get()})")
        except Exception as e:
            messagebox.showerror("Plotting Error", f"Failed to create pcolormesh: {e}")
            self.results_placeholder_label = ttk.Label(self.plot_area_frame, text=f"Plotting Error: {e}", anchor="center")
            self.results_placeholder_label.pack(fill=tk.BOTH, expand=True)
            return

        ax.set_xlabel("Easting (m)")
        ax.set_ylabel("Northing (m)")
        ax.set_title("Calculated Gravity Anomaly")
        ax.set_aspect('equal', adjustable='box')
        fig.tight_layout()

        self.results_figure_canvas = FigureCanvasTkAgg(fig, master=self.plot_area_frame)
        self.results_figure_canvas.draw()
        self.results_figure_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    def clear_scene(self):
        self.model_canvas.delete("all")
        self.objects.clear()
        self.selected_object_canvas_id = None

        self.label_var.set("")
        self.x_var.set(10.0)
        self.y_var.set(10.0)
        self.width_var.set(50.0)
        self.height_var.set(30.0)
        self.depth_var.set(20.0) # This is depth_extent
        self.density_var.set(2700.0) # Reset to default rock density

        self.gravity_data = None
        self.grid_coords = None
        self.clear_results_display()

        self.results_placeholder_label = ttk.Label(self.plot_area_frame, text="Results will be displayed here.", anchor="center")
        self.results_placeholder_label.pack(fill=tk.BOTH, expand=True)

        print("Scene cleared.")

    def export_map_png(self):
        if self.results_figure_canvas and self.results_figure_canvas.figure:
            filepath = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG files", "*.png"), ("All files", "*.*")],
                title="Save Gravity Map as PNG"
            )
            if filepath:
                try:
                    self.results_figure_canvas.figure.savefig(filepath)
                    messagebox.showinfo("Export Successful", f"Map saved to {filepath}")
                except Exception as e:
                    messagebox.showerror("Export Error", f"Failed to save map: {e}")
        else:
            messagebox.showwarning("No Map", "No map to export. Please run a simulation first.")

    def export_data_csv(self):
        if self.gravity_data is not None and self.grid_coords is not None:
            filepath = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                title="Save Gravity Data as CSV"
            )
            if filepath:
                try:
                    easting = self.grid_coords[0].ravel()
                    northing = self.grid_coords[1].ravel()
                    anomaly = self.gravity_data.ravel()

                    data_to_save = np.vstack((easting, northing, anomaly)).T
                    header = f"Easting (m),Northing (m),Gravity Anomaly ({self.gravity_unit_var.get()})"

                    np.savetxt(filepath, data_to_save, delimiter=",", header=header, comments="")
                    messagebox.showinfo("Export Successful", f"Data saved to {filepath}")
                except Exception as e:
                    messagebox.showerror("Export Error", f"Failed to save data: {e}")
        else:
            messagebox.showwarning("No Data", "No data to export. Please run a simulation first.")

    def save_model_placeholder(self):
        print("Save Model button clicked (placeholder).")
        # This method's UI interaction part was removed as it was clearing results_display_frame
        # which is now handled by plot_gravity_map or clear_scene.
        # If it needs to show a message, it should target a specific status bar or log area.

if __name__ == "__main__":
    app = Application()
    app.mainloop()
