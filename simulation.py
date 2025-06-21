import numpy as np
import harmonica as hm
import verde as vd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.colors as mcolors

# Default parameters for standalone testing (values will come from GUI)
DEFAULT_PARAMS = {
    "region": (-200., 200., -50., 50.), "shape": (200, 50), "extra_coords": 0., # Reduced shape for faster testing
    "l1_top": 0., "l1_bottom": -10., "l1_density": 1900.,
    "l2_top": -10., "l2_bottom": -30., "l2_density": 1700.,
    "l3_top": -30., "l3_bottom": -100., "l3_density": 2300.,
    "cavity_corners": (-20., 20., -10., 10.), "cavity_top": -40., "cavity_bottom": -60., "cavity_density": -4900.,
    "building_corners": (11., 21., -5., 5.), "building_top": 16., "building_bottom": -2., "building_density": 2500.,
    "view_elev": 0., "view_azim": 120., "zlim_min": -120., "zlim_max": 30.
}

DEFAULT_PLOT_TITLES = {
    "3d_model": "3D Geological Model",
    "true_anomaly": "True Anomaly (Cavity & Building)",
    "comparative_anomalies": "Comparative Anomalies (Cavity, Building, Combined)",
    "cross_section_cavity": "Vertical Cross-Section (Y=0) with Cavity",
    "cross_section_building": "Vertical Cross-Section (Y=0) with Cavity & Building",
    "total_anomaly_cavity": "Total Anomaly (Layers + Cavity)",
    "total_anomaly_building_cavity": "Total Anomaly (Layers + Cavity + Building)", # Matched key from GUI
    "corrected_trend_anomaly": "Anomaly Corrected for Regional Trend (X-linear)"
}

# Helper to draw prisms (used by plot_3d_model)
def _draw_prism_geometry(ax, corners, top, bottom, color, label):
    x_min, x_max, y_min, y_max = corners
    z_min, z_max = bottom, top
    verts = [
        [[x_min, y_min, z_min], [x_max, y_min, z_min], [x_max, y_max, z_min], [x_min, y_max, z_min]],
        [[x_min, y_min, z_max], [x_max, y_min, z_max], [x_max, y_max, z_max], [x_min, y_max, z_max]],
        [[x_min, y_min, z_min], [x_min, y_min, z_max], [x_min, y_max, z_max], [x_min, y_max, z_min]],
        [[x_max, y_min, z_min], [x_max, y_min, z_max], [x_max, y_max, z_max], [x_max, y_max, z_min]],
        [[x_min, y_min, z_min], [x_max, y_min, z_min], [x_max, y_min, z_max], [x_min, y_min, z_max]],
        [[x_min, y_max, z_min], [x_max, y_max, z_min], [x_max, y_max, z_max], [x_min, y_max, z_max]],
    ]
    ax.add_collection3d(Poly3DCollection(verts, alpha=0.4, linewidths=1, edgecolors='k', facecolor=color, label=label))

def calculate_gravity_components(params):
    """
    Calculates all gravity components based on the input parameters.
    Returns a dictionary of calculated data.
    """
    # Unpack parameters needed for calculation
    region = params["region"]
    shape = params["shape"] # Already (nx, ny) tuple
    extra_coords = params["extra_coords"]

    l1_top, l1_bottom, l1_density = params["l1_top"], params["l1_bottom"], params["l1_density"]
    l2_top, l2_bottom, l2_density = params["l2_top"], params["l2_bottom"], params["l2_density"]
    l3_top, l3_bottom, l3_density = params["l3_top"], params["l3_bottom"], params["l3_density"]

    cavity_corners, cavity_top, cavity_bottom, cavity_density = \
        params["cavity_corners"], params["cavity_top"], params["cavity_bottom"], params["cavity_density"]

    building_corners, building_top, building_bottom, building_density = \
        params["building_corners"], params["building_top"], params["building_bottom"], params["building_density"]

    # Derived parameters
    layer_base_corners = [region[0], region[1], region[2], region[3]] # for layers

    coordinates = vd.grid_coordinates(region=region, shape=shape, extra_coords=extra_coords)

    # --- Gravity Calculations ---
    g_l1 = hm.prism_gravity(coordinates, [layer_base_corners + [l1_bottom, l1_top]], l1_density, field="g_z")
    g_l2 = hm.prism_gravity(coordinates, [layer_base_corners + [l2_bottom, l2_top]], l2_density, field="g_z")
    g_l3 = hm.prism_gravity(coordinates, [layer_base_corners + [l3_bottom, l3_top]], l3_density, field="g_z")

    g_cavity = hm.prism_gravity(coordinates, [list(cavity_corners) + [cavity_bottom, cavity_top]], cavity_density, field="g_z")
    g_building = hm.prism_gravity(coordinates, [list(building_corners) + [building_bottom, building_top]], building_density, field="g_z")

    g_total_layers = g_l1 + g_l2 + g_l3
    g_total_with_cavity = g_total_layers + g_cavity
    g_total_with_building_cavity = g_total_with_cavity + g_building
    g_true_anomaly = g_cavity + g_building # Effect of cavity and building only

    # Regional trend correction (on total_with_cavity)
    x_flat = coordinates[0].flatten()
    g_values_flat = g_total_with_cavity.flatten()
    trend_coeffs = np.polyfit(x_flat, g_values_flat, 1) # Linear trend along X
    regional_trend = np.polyval(trend_coeffs, coordinates[0])
    g_corrected_trend = g_total_with_cavity - regional_trend

    return {
        "coordinates": coordinates, "shape": shape, # Keep shape for reshaping
        "g_l1": g_l1, "g_l2": g_l2, "g_l3": g_l3,
        "g_cavity": g_cavity, "g_building": g_building,
        "g_total_layers": g_total_layers,
        "g_total_with_cavity": g_total_with_cavity,
        "g_total_with_building_cavity": g_total_with_building_cavity,
        "g_true_anomaly": g_true_anomaly,
        "g_corrected_trend": g_corrected_trend
    }

# --- Individual Plotting Functions ---

def plot_3d_model(params, ax=None):
    if ax is None:
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection='3d')
    else:
        fig = ax.get_figure()
        ax.clear() # Clear existing axes for redraw

    region = params["region"]
    layer_base_corners = [region[0], region[1], region[2], region[3]]

    _draw_prism_geometry(ax, layer_base_corners, params["l3_top"], params["l3_bottom"], 'darkblue', "Deep Layer")
    _draw_prism_geometry(ax, layer_base_corners, params["l2_top"], params["l2_bottom"], 'deepskyblue', "Intermediate Layer")
    _draw_prism_geometry(ax, layer_base_corners, params["l1_top"], params["l1_bottom"], 'lightblue', "Top Layer")
    _draw_prism_geometry(ax, params["cavity_corners"], params["cavity_top"], params["cavity_bottom"], 'red', "Cavity")
    _draw_prism_geometry(ax, params["building_corners"], params["building_top"], params["building_bottom"], 'gray', "Building")

    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)"); ax.set_zlabel("Depth (m)")
    ax.set_title("3D Geological Model")
    ax.set_zlim(params["zlim_min"], params["zlim_max"])
    ax.view_init(elev=params["view_elev"], azim=params["view_azim"])
    ax.legend()
    return fig

def plot_true_anomaly(params, calculated_data, ax=None):
    if ax is None:
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
    else:
        fig = ax.get_figure()
        ax.clear()

    coords = calculated_data["coordinates"]
    shape = calculated_data["shape"]
    g_true = calculated_data["g_true_anomaly"]

    contour = ax.contourf(*coords[:2], g_true.reshape(shape), levels=30, cmap="viridis")
    fig.colorbar(contour, ax=ax, label="Gravity Anomaly (mGal)")
    ax.set_title("True Anomaly (Cavity & Building Only)")
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")

    cav_c = params["cavity_corners"]
    bld_c = params["building_corners"]
    ax.scatter([(cav_c[0]+cav_c[1])/2], [(cav_c[2]+cav_c[3])/2], c='red', marker='x', s=100, label="Cavity Center")
    ax.add_patch(plt.Rectangle((bld_c[0], bld_c[2]), bld_c[1]-bld_c[0], bld_c[3]-bld_c[2], ec='k', fc='none', lw=2, label='Building'))
    ax.axis('equal'); ax.legend(); ax.grid(True, linestyle='--', alpha=0.6)
    return fig

def plot_comparative_anomalies(params, calculated_data, fig_axes=None):
    g_cavity = calculated_data["g_cavity"]
    g_building = calculated_data["g_building"]
    g_true = calculated_data["g_true_anomaly"]
    coords = calculated_data["coordinates"]
    shape = calculated_data["shape"]

    if fig_axes is None:
        fig, axes = plt.subplots(1, 3, figsize=(18, 6), sharey=True, constrained_layout=True)
    else:
        fig, axes = fig_axes
        for ax_i in axes: ax_i.clear()

    vmin = min(g_cavity.min(), g_building.min(), g_true.min())
    vmax = max(g_cavity.max(), g_building.max(), g_true.max())
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
    cmap = "coolwarm"

    # Plot 1: Cavity
    axes[0].contourf(*coords[:2], g_cavity.reshape(shape), levels=100, cmap=cmap, norm=norm)
    axes[0].set_title("Cavity Anomaly"); axes[0].set_xlabel("X (m)"); axes[0].set_ylabel("Y (m)")
    cav_c = params["cavity_corners"]
    axes[0].scatter([(cav_c[0]+cav_c[1])/2], [(cav_c[2]+cav_c[3])/2], c='k', marker='x', s=100, label="Cavity")
    axes[0].set_aspect('equal'); axes[0].grid(True, alpha=0.4); axes[0].legend()

    # Plot 2: Building
    axes[1].contourf(*coords[:2], g_building.reshape(shape), levels=100, cmap=cmap, norm=norm)
    axes[1].set_title("Building Anomaly"); axes[1].set_xlabel("X (m)")
    bld_c = params["building_corners"]
    axes[1].add_patch(plt.Rectangle((bld_c[0], bld_c[2]), bld_c[1]-bld_c[0], bld_c[3]-bld_c[2], ec='k', fc='none', lw=2, label='Building'))
    axes[1].set_aspect('equal'); axes[1].grid(True, alpha=0.4); axes[1].legend()

    # Plot 3: Combined
    axes[2].contourf(*coords[:2], g_true.reshape(shape), levels=100, cmap=cmap, norm=norm)
    axes[2].set_title("Combined (Cavity+Building)"); axes[2].set_xlabel("X (m)")
    axes[2].scatter([(cav_c[0]+cav_c[1])/2], [(cav_c[2]+cav_c[3])/2], c='k', marker='x', s=100, label="Cavity")
    axes[2].add_patch(plt.Rectangle((bld_c[0], bld_c[2]), bld_c[1]-bld_c[0], bld_c[3]-bld_c[2], ec='k', fc='none', lw=2, label='Building'))
    axes[2].set_aspect('equal'); axes[2].grid(True, alpha=0.4); axes[2].legend()

    # Remove existing colorbar if any before adding new one
    for cb_ax in fig.get_axes():
        if isinstance(cb_ax, plt.Axes) and cb_ax not in axes : # Heuristic to find colorbar axes
            if len(cb_ax.images) == 0 and len(cb_ax.lines) == 0 and len(cb_ax.patches) == 0 and len(cb_ax.collections)==0:
                 fig.delaxes(cb_ax) # remove old colorbar axis
                 break # assume only one

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    fig.colorbar(sm, ax=axes.tolist(), label="Gravity Anomaly (mGal)", shrink=0.8, aspect=30)
    fig.suptitle("Comparative 'True' Anomalies", fontsize=14)
    return fig

def plot_cross_section(params, calculated_data, plot_building=False, ax=None):
    if ax is None:
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
    else:
        fig = ax.get_figure()
        ax.clear()

    depths = [params["l1_top"], params["l1_bottom"], params["l2_bottom"], params["l3_bottom"]]
    colors = ['lightblue', 'deepskyblue', 'darkblue']
    labels = ['Top Layer', 'Intermediate Layer', 'Deep Layer']
    x_range = [params["region"][0], params["region"][1]]

    for i in range(len(depths) - 1):
        ax.fill_between(x_range, depths[i], depths[i+1], color=colors[i], label=labels[i])

    cav_c = params["cavity_corners"]
    ax.fill_between([cav_c[0], cav_c[1]], params["cavity_bottom"], params["cavity_top"], color='red', label="Cavity")

    title = "Vertical Cross-Section (Y=0) with Cavity"
    if plot_building:
        bld_c = params["building_corners"]
        ax.fill_between([bld_c[0],bld_c[1]], params["building_bottom"], params["building_top"], color='gray', label="Building")
        title = "Vertical Cross-Section (Y=0) with Cavity & Building"

    ax.set_xlabel("X (m)"); ax.set_ylabel("Depth (m)")
    ax.set_title(title); ax.legend()
    return fig

def plot_total_anomaly(params, calculated_data, kind="cavity", ax=None): # kind can be "cavity" or "building_cavity"
    if ax is None:
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
    else:
        fig = ax.get_figure()
        ax.clear()

    coords = calculated_data["coordinates"]
    shape = calculated_data["shape"]

    if kind == "cavity":
        g_plot = calculated_data["g_total_with_cavity"]
        title = "Total Anomaly (Layers + Cavity)"
        feature_c = params["cavity_corners"]
        feature_label = "Cavity Center"
        feature_marker = 'x'
    elif kind == "building_cavity":
        g_plot = calculated_data["g_total_with_building_cavity"]
        title = "Total Anomaly (Layers + Cavity + Building)"
        # Mark building as it's the last addition, or both if desired
        feature_c = params["building_corners"]
        feature_label = "Building Center"
        feature_marker = 's'
    else:
        raise ValueError("Invalid kind for plot_total_anomaly")

    contour = ax.contourf(*coords[:2], g_plot.reshape(shape), levels=20, cmap="coolwarm")
    fig.colorbar(contour, ax=ax, label="Gravity Anomaly (mGal)")
    ax.set_title(title); ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    ax.scatter([(feature_c[0]+feature_c[1])/2], [(feature_c[2]+feature_c[3])/2], c='k', marker=feature_marker, label=feature_label)
    ax.legend(); ax.grid(True, alpha=0.4); ax.axis('equal')
    return fig

def plot_corrected_trend_anomaly(params, calculated_data, ax=None):
    if ax is None:
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111)
    else:
        fig = ax.get_figure()
        ax.clear()

    coords = calculated_data["coordinates"]
    shape = calculated_data["shape"]
    g_corrected = calculated_data["g_corrected_trend"]

    contour = ax.contourf(*coords[:2], g_corrected.reshape(shape), levels=20, cmap="coolwarm")
    fig.colorbar(contour, ax=ax, label="Gravity Anomaly (mGal)")
    ax.set_title("Anomaly Corrected for Regional Trend (X-linear)");
    ax.set_xlabel("X (m)"); ax.set_ylabel("Y (m)")
    cav_c = params["cavity_corners"]
    ax.scatter([(cav_c[0]+cav_c[1])/2], [(cav_c[2]+cav_c[3])/2], c='k', marker='x', label="Cavity Center")
    ax.legend(); ax.grid(True, alpha=0.4); ax.axis('equal')
    return fig

# --- Main Orchestration for Plots ---
def generate_all_plots(params, calculated_data):
    """ Generates all standard plots using calculated data. """
    figures = {}
    figures["3d_model"] = plot_3d_model(params)
    figures["true_anomaly"] = plot_true_anomaly(params, calculated_data)
    figures["comparative_anomalies"] = plot_comparative_anomalies(params, calculated_data)
    figures["cross_section_cavity"] = plot_cross_section(params, calculated_data, plot_building=False)
    figures["cross_section_building"] = plot_cross_section(params, calculated_data, plot_building=True)
    figures["total_anomaly_cavity"] = plot_total_anomaly(params, calculated_data, kind="cavity")
    figures["total_anomaly_building"] = plot_total_anomaly(params, calculated_data, kind="building_cavity")
    figures["corrected_trend_anomaly"] = plot_corrected_trend_anomaly(params, calculated_data)
    return figures

# --- Main execution for testing ---
if __name__ == '__main__':
    print("Running simulation with default parameters for testing...")

    # 1. Calculate gravity components
    data = calculate_gravity_components(DEFAULT_PARAMS)
    print("Gravity components calculated.")

    # 2. Generate all plots using the calculated data
    all_figures = generate_all_plots(DEFAULT_PARAMS, data)
    print(f"Generated {len(all_figures)} figures.")

    plt.show() # Display all generated figures
    print("Testing complete.")
