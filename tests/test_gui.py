import unittest
import tkinter as tk
from tkinter import ttk # Import ttk for type checking
import numpy as np # Import numpy for one of the tests
import os
import sys

# Add the parent directory to the Python path to import the gui module
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from gui import Application, FATIANDO_INSTALLED # FATIANDO_INSTALLED might be used by some tests

class TestAppGUI(unittest.TestCase): # Renamed for clarity
    def setUp(self):
        """Set up the test environment by creating an instance of the App."""
        self.app = Application()
        self.assertTrue(self.app._init_completed, "Application __init__ did not complete successfully")

        self.app.update_idletasks()
        self.app.update()
        self.app.update_idletasks()
        self.app.update()

    def tearDown(self):
        """Clean up after each test by destroying the app window."""
        if hasattr(self, 'app') and self.app and hasattr(self.app, 'tk') and self.app.tk:
            try:
                self.app.destroy()
            except tk.TclError as e:
                print(f"Warning: Error during app.destroy() in tearDown: {e}")
        self.app = None

    def test_initial_window_title(self):
        """Test if the main window title is set correctly."""
        self.assertEqual(self.app.title(), "Fatiando a Terra Modeler")

    def test_initial_control_panel_defaults(self):
        """Test default values of control panel parameters."""
        self.assertEqual(self.app.obs_height_var.get(), 100.0)
        self.assertEqual(self.app.grid_spacing_x_var.get(), 20.0) # Assuming this was the corrected name
        self.assertEqual(self.app.grid_spacing_y_var.get(), 20.0) # Assuming this was the corrected name
        self.assertEqual(self.app.gravity_unit_var.get(), "mGal")

        # Check initial state of results display widgets
        self.assertTrue(hasattr(self.app, 'results_placeholder_label'), "App should have 'results_placeholder_label'")
        self.assertTrue(self.app.results_placeholder_label.winfo_exists())
        self.assertEqual(self.app.results_placeholder_label.cget("text"), "Results will be displayed here.")

        self.assertTrue(hasattr(self.app, 'export_map_button'), "App should have 'export_map_button'")
        self.assertTrue(self.app.export_map_button.instate(['disabled']), "Export map button should be disabled initially")

        self.assertTrue(hasattr(self.app, 'export_data_button'), "App should have 'export_data_button'")
        self.assertTrue(self.app.export_data_button.instate(['disabled']), "Export data button should be disabled initially")

    def _set_object_properties(self, label="TestObj", x=10, y=20, w=30, h=40, d_ext=50, dens=1000):
        self.app.label_var.set(label)
        self.app.x_var.set(x)
        self.app.y_var.set(y)
        self.app.width_var.set(w)
        self.app.height_var.set(h)
        self.app.depth_var.set(d_ext) # This is for depth_extent
        self.app.density_var.set(dens)

    def test_add_building_object(self):
        """Test adding a building object."""
        initial_canvas_items = len(self.app.model_canvas.find_all())

        label, x, y, w, h, d_ext, dens = "Building1", 5.0, 10.0, 15.0, 25.0, 35.0, 2500.0
        self._set_object_properties(label, x, y, w, h, d_ext, dens)

        self.app.add_object('building')

        self.assertEqual(len(self.app.objects), 1)
        added_obj = self.app.objects[0]

        self.assertEqual(added_obj["type"], "building")
        self.assertEqual(added_obj["label"], label)
        self.assertEqual(added_obj["x"], x)
        self.assertEqual(added_obj["y"], y)
        self.assertEqual(added_obj["width"], w)
        self.assertEqual(added_obj["height"], h)
        self.assertEqual(added_obj["depth_extent"], d_ext)
        self.assertEqual(added_obj["density"], dens)

        self.assertEqual(len(self.app.model_canvas.find_all()), initial_canvas_items + 1)

    def test_add_void_object(self):
        """Test adding a void object."""
        initial_canvas_items = len(self.app.model_canvas.find_all())
        label, x, y, w, h, d_ext, dens = "Void1", 15.0, 20.0, 25.0, 35.0, 45.0, -1000.0
        self._set_object_properties(label, x, y, w, h, d_ext, dens)

        self.app.add_object('void')
        self.assertEqual(len(self.app.objects), 1)
        added_obj = self.app.objects[0]
        self.assertEqual(added_obj["type"], "void")
        # ... verify other properties as in test_add_building_object ...
        self.assertEqual(added_obj["density"], dens)
        self.assertEqual(len(self.app.model_canvas.find_all()), initial_canvas_items + 1)


    def test_clear_scene(self):
        """Test clearing the scene."""
        self._set_object_properties("Obj1")
        self.app.add_object('building')

        # Mock simulation results existing
        self.app.gravity_data = np.array([[1,2],[3,4]])
        self.app.grid_coords = (np.array([1,2]), np.array([3,4]))
        if hasattr(self.app, 'export_map_button'): # Ensure button exists before configuring
            self.app.export_map_button.config(state=tk.NORMAL)

        self.app.clear_scene()

        self.assertEqual(len(self.app.objects), 0)
        self.assertEqual(len(self.app.model_canvas.find_all()), 0)
        self.assertIsNone(self.app.gravity_data)
        self.assertIsNone(self.app.grid_coords)

        self.assertTrue(hasattr(self.app, 'results_placeholder_label'))
        self.assertTrue(self.app.results_placeholder_label.winfo_exists())
        self.assertEqual(self.app.results_placeholder_label.cget("text"), "Results will be displayed here.")

        self.assertTrue(hasattr(self.app, 'export_map_button'))
        self.assertTrue(self.app.export_map_button.instate(['disabled']), "Export map button should be disabled after clear")

if __name__ == '__main__':
    unittest.main()
