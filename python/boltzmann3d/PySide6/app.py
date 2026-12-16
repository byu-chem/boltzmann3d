"""PySide6 desktop interface for the Boltzmann 3D Panda3D prototype."""

from __future__ import annotations

import math
import os
import sys
from array import array
from collections.abc import Callable
from itertools import combinations

# Panda3D's Linux GLX window uses X11.  If Qt chooses Wayland while an
# XWayland display is available, QWidget.winId() is a Wayland handle rather
# than an X11 window ID, and Panda cannot use it as a parent drawable.
if sys.platform.startswith("linux") and os.environ.get("DISPLAY"):
    os.environ["QT_QPA_PLATFORM"] = "xcb"

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import numpy as np
from panda3d.core import WindowProperties
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QAction, QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..panda3d.app import BoltzmannApp
from ..physics import (
    ATOMIC_MASS_UNIT_KILOGRAMS,
    BOLTZMANN_CONSTANT_JOULES_PER_KELVIN,
    ParticleTypeSettings,
    PistonMode,
    PistonSettings,
    ReactionRule,
    SimulationSettings,
    ThermostatSettings,
    calculate_radial_distribution,
    calculate_simulation_statistics,
    kinetic_energy_probability_density,
    maxwell_boltzmann_speed_probability_density,
)


_DIMENSIONS = {"1D": 1, "2D": 2, "3D": 3}
_SCENARIOS = {
    "Pass through well": "pass",
    "Trapped in well": "trap",
    "Forward reaction": "forward_reaction",
    "Reverse reaction": "reverse_reaction",
    "Custom settings": "custom",
}


class PandaViewport(QWidget):
    """A Qt widget that hosts the Panda3D child window."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow, True)
        self.setMinimumSize(480, 360)
        self._panda: BoltzmannApp | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._step_panda)

    @property
    def panda(self) -> BoltzmannApp | None:
        return self._panda

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override name
        super().showEvent(event)
        if self._panda is None:
            self._panda = BoltzmannApp(parent_window=int(self.winId()))
            self._timer.start()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override name
        super().resizeEvent(event)
        if self._panda is not None and self._panda.win is not None:
            # getProperties() returns a const snapshot.  Send a new mutable
            # request containing only the size so Panda preserves other
            # window properties such as the Qt parent handle.
            properties = WindowProperties()
            properties.setSize(max(1, event.size().width()), max(1, event.size().height()))
            self._panda.win.requestProperties(properties)

    def _step_panda(self) -> None:
        if self._panda is not None:
            self._panda.taskMgr.step()

    def close_panda(self) -> None:
        self._timer.stop()
        if self._panda is not None:
            self._panda.destroy()
            self._panda = None


class SpeedPlot(FigureCanvasQTAgg):
    """Matplotlib speed histogram for particles in the active demo."""

    BIN_COUNT = 12

    def __init__(self, parent: QWidget | None = None) -> None:
        self.figure = Figure(figsize=(2.6, 2.0), tight_layout=True)
        self.axes = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.setParent(parent)
        self.figure.patch.set_facecolor("#eeeeee")
        self.axes.set_facecolor("white")
        self.axes.set_xlabel("Speed")
        self.axes.set_ylabel("Particles")
        self.axes.grid(False)
        self._bars = self.axes.bar(
            np.arange(self.BIN_COUNT),
            np.zeros(self.BIN_COUNT),
            color="#ff3035",
            edgecolor="white",
            linewidth=0.5,
        )
        (self._prediction_line,) = self.axes.plot(
            [], [], color="#2457a7", linewidth=1.6, label="Predicted distribution"
        )
        self._empty_label = self.axes.text(
            0.5,
            0.5,
            "No particles",
            ha="center",
            va="center",
            transform=self.axes.transAxes,
            visible=False,
        )
        self._last_values: tuple[float, ...] | None = None
        self._last_label: str | None = None
        self.draw_idle()

    def update_values(
        self,
        values: list[float],
        label: str,
        prediction_density: Callable[[np.ndarray], np.ndarray] | None = None,
        weights: list[float] | None = None,
        y_label: str = "Particles",
        empty_message: str = "No particles",
    ) -> None:
        cacheable = weights is None
        value_snapshot = tuple(values) if cacheable else values
        weight_snapshot = None if weights is None else weights
        if (
            cacheable
            and value_snapshot == self._last_values
            and label == self._last_label
            and prediction_density is None
            and len(self._prediction_line.get_xdata()) == 0
        ):
            return

        self._last_values = value_snapshot if cacheable else None
        self._last_label = label
        self.axes.set_xlabel(label)
        self.axes.set_ylabel(y_label)
        if len(value_snapshot):
            counts, edges = np.histogram(
                value_snapshot,
                bins=self.BIN_COUNT,
                weights=weight_snapshot,
            )
            for bar, left, right, count in zip(self._bars, edges[:-1], edges[1:], counts):
                bar.set_x(left)
                bar.set_width(right - left)
                bar.set_height(float(count))
            if prediction_density is not None:
                bin_centers = (edges[:-1] + edges[1:]) / 2.0
                sample_weight = (
                    float(sum(weight_snapshot))
                    if weight_snapshot is not None
                    else len(value_snapshot)
                )
                predicted_counts = (
                    prediction_density(bin_centers)
                    * sample_weight
                    * (edges[1] - edges[0])
                )
                self._prediction_line.set_data(bin_centers, predicted_counts)
                self.axes.legend(loc="upper right", fontsize="small")
            else:
                self._prediction_line.set_data([], [])
                legend = self.axes.get_legend()
                if legend is not None:
                    legend.remove()
            self.axes.set_xlim(float(edges[0]), float(edges[-1]))
            predicted_peak = (
                float(self._prediction_line.get_ydata().max())
                if len(self._prediction_line.get_ydata())
                else 0.0
            )
            self.axes.set_ylim(0, max(1.0, float(counts.max()), predicted_peak) * 1.1)
            self._empty_label.set_visible(False)
        else:
            for bar in self._bars:
                bar.set_height(0)
            self._prediction_line.set_data([], [])
            legend = self.axes.get_legend()
            if legend is not None:
                legend.remove()
            self.axes.set_xlim(0, 1)
            self.axes.set_ylim(0, 1)
            self._empty_label.set_text(empty_message)
            self._empty_label.set_visible(True)
        self.draw_idle()

    def update_distribution(
        self,
        centers: tuple[float, ...],
        values: tuple[float, ...],
        maximum_radius: float,
        *,
        empty_message: str = "No particle pairs",
    ) -> None:
        """Display a pre-binned dimensionless distribution such as g(r)."""
        self._last_values = None
        self._last_label = "Radial distribution"
        self.axes.set_xlabel("Pair separation r (m)")
        self.axes.set_ylabel("g(r)")
        self._prediction_line.set_data([], [])
        legend = self.axes.get_legend()
        if legend is not None:
            legend.remove()
        if centers and values and maximum_radius > 0.0:
            width = maximum_radius / len(centers)
            for bar, center, value in zip(self._bars, centers, values):
                bar.set_x(center - width / 2.0)
                bar.set_width(width)
                bar.set_height(value)
            self.axes.set_xlim(0.0, maximum_radius)
            self.axes.set_ylim(0.0, max(1.0, max(values)) * 1.1)
            self._empty_label.set_visible(False)
        else:
            for bar in self._bars:
                bar.set_height(0.0)
            self.axes.set_xlim(0.0, max(1.0, maximum_radius))
            self.axes.set_ylim(0.0, 1.0)
            self._empty_label.set_text(empty_message)
            self._empty_label.set_visible(True)
        self.draw_idle()


class ArenaRuler(QWidget):
    """White nanometer scale beside the arena, like the Java view."""

    def __init__(
        self, axis: str, maximum: float, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.axis = axis
        self.maximum = maximum
        if axis == "x":
            self.setFixedHeight(28)
        else:
            self.setMinimumWidth(54)
            self.setFixedWidth(54)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override name
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("white"))
        painter.setPen(QPen(QColor("#555555"), 1))
        if self.axis == "x":
            width = self.width()
            painter.drawLine(0, 1, width, 1)
            for value in self._tick_values():
                x = round((value / self.maximum) * max(1, width - 1))
                painter.drawLine(x, 1, x, 9)
                painter.drawText(x + 2, 23, f"{value} nm")
        else:
            height = self.height()
            painter.drawLine(1, 0, 1, height)
            for value in self._tick_values():
                y = round(height - (value / self.maximum) * max(1, height - 1))
                painter.drawLine(1, y, 8, y)
                painter.drawText(11, y + 4, f"{value} nm")
        painter.end()

    def set_maximum(self, maximum: float) -> None:
        self.maximum = maximum
        self.update()

    def _tick_values(self) -> tuple[int, ...]:
        step = max(1, round(self.maximum / 7 / 10) * 10)
        values = list(range(0, int(self.maximum) + 1, step))
        endpoint = round(self.maximum)
        if endpoint not in values:
            values.append(endpoint)
        return tuple(values)


class BoltzmannMainWindow(QMainWindow):
    """First desktop shell around the existing Panda3D physics demos."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Boltzmann 3D")
        self.resize(1200, 760)

        self.viewport = PandaViewport()
        self.speed_plot = SpeedPlot()
        self.particle_combo = QComboBox()
        self.particle_combo.addItems(("All particles", "Red", "Blue"))
        self.plot_combo = QComboBox()
        self.plot_combo.addItems((
            "Instantaneous speed",
            "X velocity",
            "Y velocity",
            "Z velocity",
            "Time since collision",
            "Radial distribution",
            "Kinetic energy",
        ))
        self.distribution_mode_combo = QComboBox()
        self.distribution_mode_combo.addItems(("Instantaneous", "Cumulative (sampled)"))
        self._cumulative_simulation = None
        self._cumulative_last_time: float | None = None
        self._cumulative_values: dict[tuple[str, str], array] = {}
        self._cumulative_weights: dict[tuple[str, str], array] = {}
        self._cumulative_pair_values: dict[str, array] = {}
        self._cumulative_pair_weights: dict[str, array] = {}
        self.dimension_combo = QComboBox()
        self.dimension_combo.addItems(_DIMENSIONS)
        self.dimension_combo.setCurrentText("2D")
        self.scenario_combo = QComboBox()
        self.pause_button = QPushButton("Pause")
        self.step_button = QPushButton("Step")
        self.reset_button = QPushButton("Reset")
        self.simulation_speed_spin = QDoubleSpinBox()
        self.simulation_speed_spin.setRange(0.1, 10.0)
        self.simulation_speed_spin.setDecimals(1)
        self.simulation_speed_spin.setSingleStep(0.1)
        self.simulation_speed_spin.setValue(1.0)
        self.apply_settings_button = QPushButton("Apply settings")
        self.arena_spins = tuple(self._make_arena_spin(value) for value in (64, 40, 40))
        self.red_count_spin = QSpinBox()
        self.red_count_spin.setRange(0, 500)
        self.red_count_spin.setValue(20)
        self.blue_count_spin = QSpinBox()
        self.blue_count_spin.setRange(0, 500)
        self.blue_count_spin.setValue(0)
        self.initial_speed_spin = QDoubleSpinBox()
        self.initial_speed_spin.setRange(0.0, 1000.0)
        self.initial_speed_spin.setDecimals(2)
        self.initial_speed_spin.setSingleStep(1.0)
        self.initial_speed_spin.setValue(8.0)
        self.settings_group = self._build_settings_group()
        self.particle_count_label = QLabel("Particles: 0")
        self.average_speed_label = QLabel("Average speed: —")
        self.rms_speed_label = QLabel("RMS speed: —")
        self.temperature_label = QLabel("Temperature: —")
        self.pressure_label = QLabel("Predicted pressure: —")
        self.measured_pressure_label = QLabel("Measured pressure: —")
        self.collision_rate_label = QLabel("Predicted collision rate: —")
        self.measured_collision_rate_label = QLabel("Measured collision rate: —")
        self.mean_collision_time_label = QLabel("Mean time since collision: —")
        self.time_label = QLabel("t = 0.000")

        self._build_menus()
        self._build_layout()
        self.dimension_combo.currentTextChanged.connect(self._change_dimension)
        self.scenario_combo.currentTextChanged.connect(self._change_scenario)
        self.particle_combo.currentTextChanged.connect(self._refresh_readouts)
        self.plot_combo.currentTextChanged.connect(self._refresh_readouts)
        self.distribution_mode_combo.currentTextChanged.connect(self._refresh_readouts)
        self.pause_button.clicked.connect(self._toggle_pause)
        self.step_button.clicked.connect(self._step_once)
        self.simulation_speed_spin.valueChanged.connect(self._change_simulation_speed)
        self.reset_button.clicked.connect(self._reset_scene)
        self.apply_settings_button.clicked.connect(self._apply_custom_settings)
        self.dimension_combo.currentTextChanged.connect(self._update_settings_fields)
        for spin in self.arena_spins:
            spin.valueChanged.connect(self._update_settings_fields)

        self._refresh_scenarios()
        self._update_settings_fields()
        self._update_boundary_fields()
        self._update_rulers()
        self._ui_timer = QTimer(self)
        self._ui_timer.setInterval(300)
        self._ui_timer.timeout.connect(self._refresh_readouts)
        self._ui_timer.start()

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        simulation_menu = self.menuBar().addMenu("&Simulation")
        self.pause_action = QAction("&Pause", self)
        self.pause_action.setShortcut("Space")
        self.pause_action.triggered.connect(self._toggle_pause)
        simulation_menu.addAction(self.pause_action)
        reset_action = QAction("&Reset", self)
        reset_action.setShortcut("Ctrl+R")
        reset_action.triggered.connect(self._reset_scene)
        simulation_menu.addAction(reset_action)

        view_menu = self.menuBar().addMenu("&View")
        for label, dimension in _DIMENSIONS.items():
            action = QAction(label, self)
            action.setShortcut(f"Ctrl+{dimension}")
            action.triggered.connect(
                lambda checked=False, name=label: self.dimension_combo.setCurrentText(name)
            )
            view_menu.addAction(action)

        help_menu = self.menuBar().addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _build_layout(self) -> None:
        central = QWidget()
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        splitter = QSplitter()
        sidebar = QWidget()
        sidebar.setMinimumWidth(275)
        sidebar.setMaximumWidth(300)
        graph_layout = QVBoxLayout(sidebar)
        graph_layout.setContentsMargins(10, 8, 10, 8)
        graph_layout.setSpacing(6)
        graph_layout.addWidget(QLabel("Particles:"))
        graph_layout.addWidget(self.particle_combo)
        graph_layout.addWidget(QLabel("Plot:"))
        graph_layout.addWidget(self.plot_combo)
        graph_layout.addWidget(QLabel("Distribution:"))
        graph_layout.addWidget(self.distribution_mode_combo)
        graph_layout.addWidget(self.speed_plot)
        graph_layout.addWidget(self.particle_count_label)
        graph_layout.addWidget(self.average_speed_label)
        graph_layout.addWidget(self.rms_speed_label)
        graph_layout.addWidget(self.temperature_label)
        graph_layout.addWidget(self.pressure_label)
        graph_layout.addWidget(self.measured_pressure_label)
        graph_layout.addWidget(self.collision_rate_label)
        graph_layout.addWidget(self.measured_collision_rate_label)
        graph_layout.addWidget(self.mean_collision_time_label)
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setMinimumHeight(220)
        settings_scroll.setMaximumHeight(360)
        settings_scroll.setWidget(self.settings_group)
        graph_layout.addWidget(settings_scroll, 1)
        graph_layout.addWidget(self.apply_settings_button)
        graph_layout.addStretch(1)
        splitter.addWidget(sidebar)
        arena_panel = QWidget()
        arena_layout = QVBoxLayout(arena_panel)
        arena_layout.setContentsMargins(0, 0, 0, 0)
        arena_layout.setSpacing(0)
        arena_row = QHBoxLayout()
        arena_row.setContentsMargins(0, 0, 0, 0)
        arena_row.setSpacing(0)
        arena_row.addWidget(self.viewport, 1)
        self.y_ruler = ArenaRuler("y", 40.0)
        arena_row.addWidget(self.y_ruler)
        arena_layout.addLayout(arena_row, 1)
        x_ruler_row = QHBoxLayout()
        x_ruler_row.setContentsMargins(0, 0, 0, 0)
        x_ruler_row.setSpacing(0)
        self.x_ruler = ArenaRuler("x", 64.0)
        x_ruler_row.addWidget(self.x_ruler, 1)
        x_ruler_row.addSpacing(54)
        arena_layout.addLayout(x_ruler_row)
        splitter.addWidget(arena_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 900])
        outer_layout.addWidget(splitter, 1)

        footer = QHBoxLayout()
        footer.setContentsMargins(10, 6, 10, 6)
        footer.setSpacing(8)
        footer.addWidget(QLabel("Dimension:"))
        footer.addWidget(self.dimension_combo)
        footer.addWidget(QLabel("Scenario:"))
        footer.addWidget(self.scenario_combo, 1)
        footer.addWidget(QLabel("Speed ×:"))
        footer.addWidget(self.simulation_speed_spin)
        footer.addWidget(self.time_label)
        footer.addSpacing(12)
        footer.addWidget(self.reset_button)
        footer.addWidget(self.pause_button)
        footer.addWidget(self.step_button)
        outer_layout.addLayout(footer)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")

    @staticmethod
    def _make_arena_spin(value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(4.0, 1000.0)
        spin.setDecimals(1)
        spin.setSingleStep(5.0)
        spin.setValue(value)
        return spin

    def _build_settings_group(self) -> QGroupBox:
        group = QGroupBox("Simulation settings")
        form = QFormLayout(group)
        self.settings_form = form
        self.arena_labels = tuple(QLabel(label) for label in ("Arena X (nm)", "Arena Y (nm)", "Arena Z (nm)"))
        for label, spin in zip(self.arena_labels, self.arena_spins):
            form.addRow(label, spin)
        form.addRow("Red particle count", self.red_count_spin)
        form.addRow("Blue particle count", self.blue_count_spin)
        self.mass_spin = QDoubleSpinBox()
        self.mass_spin.setRange(0.001, 1000.0)
        self.mass_spin.setDecimals(3)
        self.mass_spin.setSingleStep(0.5)
        self.mass_spin.setValue(1.0)
        self.radius_spin = QDoubleSpinBox()
        self.radius_spin.setRange(0.05, 10.0)
        self.radius_spin.setDecimals(2)
        self.radius_spin.setSingleStep(0.25)
        self.radius_spin.setValue(0.75)
        form.addRow("Particle mass", self.mass_spin)
        form.addRow("Particle radius (nm)", self.radius_spin)
        form.addRow("Initial speed (nm/s)", self.initial_speed_spin)
        self.boundary_combo = QComboBox()
        self.boundary_combo.addItem("Reflecting", "reflecting")
        self.boundary_combo.addItem("Periodic", "periodic")
        self.boundary_combo.addItem("Divided", "divided")
        self.pair_well_enabled_check = QCheckBox("Enable attractive pair well")
        self.pair_well_range_spin = QDoubleSpinBox()
        self.pair_well_range_spin.setRange(1.01, 10.0)
        self.pair_well_range_spin.setDecimals(2)
        self.pair_well_range_spin.setSingleStep(0.25)
        self.pair_well_range_spin.setValue(2.0)
        self.pair_well_depth_spin = QDoubleSpinBox()
        self.pair_well_depth_spin.setRange(0.01, 1000.0)
        self.pair_well_depth_spin.setDecimals(2)
        self.pair_well_depth_spin.setSingleStep(0.5)
        self.pair_well_depth_spin.setValue(2.0)
        self.wall_well_enabled_check = QCheckBox("Enable attractive wall well")
        self.wall_well_width_spin = QDoubleSpinBox()
        self.wall_well_width_spin.setRange(0.1, 1000.0)
        self.wall_well_width_spin.setDecimals(1)
        self.wall_well_width_spin.setSingleStep(0.5)
        self.wall_well_width_spin.setValue(2.0)
        self.wall_well_depth_spin = QDoubleSpinBox()
        self.wall_well_depth_spin.setRange(0.0, 1000.0)
        self.wall_well_depth_spin.setDecimals(6)
        self.wall_well_depth_spin.setSingleStep(0.0001)
        self.wall_well_depth_spin.setValue(0.0001)
        self.reservoir_enabled_check = QCheckBox("Enable heat reservoir")
        self.reservoir_temperature_spin = QDoubleSpinBox()
        self.reservoir_temperature_spin.setRange(0.0, 10000.0)
        self.reservoir_temperature_spin.setDecimals(1)
        self.reservoir_temperature_spin.setSingleStep(10.0)
        self.reservoir_temperature_spin.setValue(300.0)
        self.piston_enabled_check = QCheckBox("Enable movable piston")
        self.piston_enabled_check.setChecked(True)
        self.piston_current_level_spin = QDoubleSpinBox()
        self.piston_current_level_spin.setRange(0.0, 100.0)
        self.piston_current_level_spin.setDecimals(1)
        self.piston_current_level_spin.setSingleStep(5.0)
        self.piston_target_level_spin = QDoubleSpinBox()
        self.piston_target_level_spin.setRange(0.0, 100.0)
        self.piston_target_level_spin.setDecimals(1)
        self.piston_target_level_spin.setSingleStep(5.0)
        self.piston_speed_spin = QDoubleSpinBox()
        self.piston_speed_spin.setRange(0.1, 1000.0)
        self.piston_speed_spin.setDecimals(1)
        self.piston_speed_spin.setSingleStep(1.0)
        self.piston_speed_spin.setValue(8.0)
        self.piston_mode_combo = QComboBox()
        self.piston_mode_combo.addItem("Adiabatic", PistonMode.ADIABATIC)
        self.piston_mode_combo.addItem("Isothermal", PistonMode.ISOTHERMAL)
        self.piston_mode_combo.setToolTip(
            "Isothermal mode enables the thermostat during piston motion."
        )
        self.thermostat_enabled_check = QCheckBox("Enable wall thermostat")
        self.thermostat_damp_spin = QDoubleSpinBox()
        self.thermostat_damp_spin.setRange(0.0, 1.0)
        self.thermostat_damp_spin.setDecimals(2)
        self.thermostat_damp_spin.setSingleStep(0.05)
        self.thermostat_damp_spin.setValue(0.1)
        self.reaction_enabled_check = QCheckBox("Enable reversible red ↔ blue reaction")
        self.forward_activation_spin = QDoubleSpinBox()
        self.forward_activation_spin.setRange(0.0, 1000.0)
        self.forward_activation_spin.setDecimals(6)
        self.forward_activation_spin.setSingleStep(0.0001)
        self.forward_activation_spin.setValue(0.0001)
        self.reverse_activation_spin = QDoubleSpinBox()
        self.reverse_activation_spin.setRange(0.0, 1000.0)
        self.reverse_activation_spin.setDecimals(6)
        self.reverse_activation_spin.setSingleStep(0.0001)
        self.reverse_activation_spin.setValue(0.00005)
        self.divider_width_spin = QDoubleSpinBox()
        self.divider_width_spin.setRange(0.0, 20.0)
        self.divider_width_spin.setDecimals(2)
        self.divider_width_spin.setSingleStep(0.25)
        self.divider_width_spin.setValue(0.5)
        self.hole_enabled_check = QCheckBox("Add a hole")
        self.hole_diameter_spin = QDoubleSpinBox()
        self.hole_diameter_spin.setRange(0.5, 1000.0)
        self.hole_diameter_spin.setDecimals(1)
        self.hole_diameter_spin.setSingleStep(1.0)
        self.hole_diameter_spin.setValue(4.0)
        self.hole_open_check = QCheckBox("Hole is open")
        self.hole_open_check.setChecked(True)
        self.boundary_combo.currentIndexChanged.connect(self._update_boundary_fields)
        self.boundary_combo.currentIndexChanged.connect(self._update_pair_well_fields)
        self.boundary_combo.currentIndexChanged.connect(self._update_wall_well_fields)
        self.boundary_combo.currentIndexChanged.connect(self._update_piston_fields)
        self.dimension_combo.currentTextChanged.connect(self._update_wall_well_fields)
        self.pair_well_enabled_check.toggled.connect(self._update_pair_well_fields)
        self.wall_well_enabled_check.toggled.connect(self._update_wall_well_fields)
        self.reservoir_enabled_check.toggled.connect(self._update_wall_well_fields)
        self.piston_enabled_check.toggled.connect(self._update_piston_fields)
        self.piston_mode_combo.currentIndexChanged.connect(self._update_piston_fields)
        self.thermostat_enabled_check.toggled.connect(self._update_piston_fields)
        self.reaction_enabled_check.toggled.connect(self._update_reaction_fields)
        self.red_count_spin.valueChanged.connect(self._update_reaction_fields)
        self.blue_count_spin.valueChanged.connect(self._update_reaction_fields)
        self.hole_enabled_check.toggled.connect(self._update_boundary_fields)
        form.addRow("Boundary", self.boundary_combo)
        form.addRow(self.pair_well_enabled_check)
        form.addRow("Pair-well range multiplier", self.pair_well_range_spin)
        form.addRow("Pair-well depth", self.pair_well_depth_spin)
        form.addRow(self.wall_well_enabled_check)
        form.addRow("Wall-well width (nm)", self.wall_well_width_spin)
        form.addRow("Wall-well depth (kJ/mol)", self.wall_well_depth_spin)
        form.addRow(self.reservoir_enabled_check)
        form.addRow("Reservoir temperature (K)", self.reservoir_temperature_spin)
        form.addRow(self.piston_enabled_check)
        form.addRow("Piston current level (%)", self.piston_current_level_spin)
        form.addRow("Piston target level (%)", self.piston_target_level_spin)
        form.addRow("Piston speed (nm/s)", self.piston_speed_spin)
        form.addRow("Piston mode", self.piston_mode_combo)
        form.addRow(self.thermostat_enabled_check)
        form.addRow("Thermostat damping factor", self.thermostat_damp_spin)
        form.addRow(self.reaction_enabled_check)
        form.addRow("Forward activation (kJ/mol)", self.forward_activation_spin)
        form.addRow("Reverse activation (kJ/mol)", self.reverse_activation_spin)
        form.addRow("Divider half-width (nm)", self.divider_width_spin)
        form.addRow(self.hole_enabled_check)
        form.addRow("Hole diameter (nm)", self.hole_diameter_spin)
        form.addRow(self.hole_open_check)
        self._update_boundary_fields()
        self._update_pair_well_fields()
        self._update_wall_well_fields()
        self._update_piston_fields()
        self._update_reaction_fields()
        return group

    def _refresh_scenarios(self) -> None:
        dimension = _DIMENSIONS[self.dimension_combo.currentText()]
        previous = self.scenario_combo.currentText()
        labels = tuple(_SCENARIOS)
        if dimension == 1:
            labels = labels[:2] + ("Custom settings",)
        self.scenario_combo.blockSignals(True)
        self.scenario_combo.clear()
        self.scenario_combo.addItems(labels)
        if previous in labels:
            self.scenario_combo.setCurrentText(previous)
        self.scenario_combo.blockSignals(False)

    def _change_dimension(self, label: str) -> None:
        if self.viewport.panda is None:
            return
        self._refresh_scenarios()
        self._update_settings_fields()
        self._update_rulers()
        dimension = _DIMENSIONS[label]
        if _SCENARIOS.get(self.scenario_combo.currentText()) == "custom":
            self._apply_custom_settings()
            self._set_paused(False)
            return
        self.viewport.panda.switch_dimension(dimension)
        self._apply_scenario()
        self._set_paused(False)

    def _change_scenario(self, _label: str) -> None:
        if _SCENARIOS.get(self.scenario_combo.currentText()) == "custom":
            self._apply_custom_settings()
            return
        self._apply_scenario()

    def _apply_scenario(self) -> None:
        panda = self.viewport.panda
        if panda is None or panda.scene is None or not self.scenario_combo.currentText():
            return
        scenario = _SCENARIOS[self.scenario_combo.currentText()]
        if scenario in ("forward_reaction", "reverse_reaction") and panda.active_dimension == 1:
            return
        if scenario == "custom" and getattr(panda.scene, "custom_settings", None) is None:
            self._apply_custom_settings()
            return
        if scenario != "custom" and getattr(panda.scene, "custom_settings", None) is not None:
            dimension = panda.active_dimension
            panda.switch_dimension(dimension, force=True)
            default_sizes = {1: (64.0,), 2: (64.0, 40.0), 3: (64.0, 40.0, 40.0)}[dimension]
            for spin, size in zip(self.arena_spins, default_sizes):
                spin.setValue(size)
            self._update_rulers()
        panda.scene._reset_simulation(scenario)
        self._set_paused(False)

    def _build_custom_settings(self) -> SimulationSettings:
        dimension = _DIMENSIONS[self.dimension_combo.currentText()]
        return SimulationSettings(
            arena_sizes=tuple(spin.value() for spin in self.arena_spins[:dimension]),
            particle_types=tuple(
                ParticleTypeSettings(
                    species=species,
                    count=count,
                    mass=self.mass_spin.value(),
                    radius=self.radius_spin.value(),
                    energy_well_depth=(
                        self.pair_well_depth_spin.value()
                        if self.pair_well_enabled_check.isChecked()
                        and self.boundary_combo.currentData() != "periodic"
                        else 0.0
                    ),
                )
                for species, count in (
                    ("red", self.red_count_spin.value()),
                    ("blue", self.blue_count_spin.value()),
                )
                if count > 0
            ),
            initial_speed=self.initial_speed_spin.value(),
            random_seed=24,
            boundary_mode=self.boundary_combo.currentData(),
            interaction_radius_multiplier=(
                self.pair_well_range_spin.value()
                if self.pair_well_enabled_check.isChecked()
                and self.boundary_combo.currentData() != "periodic"
                else None
            ),
            reaction_rules=(
                (
                    ReactionRule(
                        forward_activation_energy=self.forward_activation_spin.value(),
                        reverse_activation_energy=self.reverse_activation_spin.value(),
                    ),
                )
                if self.reaction_enabled_check.isChecked()
                else ()
            ),
            wall_well_width=(
                self.wall_well_width_spin.value()
                if self._wall_well_supported() and self.wall_well_enabled_check.isChecked()
                else None
            ),
            wall_well_depth=(
                self.wall_well_depth_spin.value()
                if self._wall_well_supported() and self.wall_well_enabled_check.isChecked()
                else None
            ),
            heat_reservoir_temperature=(
                self.reservoir_temperature_spin.value()
                if self._wall_well_supported()
                and self.wall_well_enabled_check.isChecked()
                and self.reservoir_enabled_check.isChecked()
                else None
            ),
            divider_half_width=self.divider_width_spin.value(),
            hole_diameter=(
                self.hole_diameter_spin.value()
                if dimension >= 2 and self.hole_enabled_check.isChecked()
                else None
            ),
            hole_open=self.hole_open_check.isChecked(),
            piston=(
                PistonSettings(
                    current_level=self.piston_current_level_spin.value() / 100.0,
                    target_level=self.piston_target_level_spin.value() / 100.0,
                    speed=self.piston_speed_spin.value(),
                    mode=self.piston_mode_combo.currentData(),
                )
                if self.boundary_combo.currentData() == "reflecting"
                and self.piston_enabled_check.isChecked()
                else None
            ),
            thermostat=ThermostatSettings(
                enabled=(
                    self.thermostat_enabled_check.isChecked()
                    or (
                        self.boundary_combo.currentData() == "reflecting"
                        and self.piston_enabled_check.isChecked()
                        and self.piston_mode_combo.currentData() is PistonMode.ISOTHERMAL
                    )
                ),
                damp_factor=self.thermostat_damp_spin.value(),
            ),
        )

    def _apply_custom_settings(self) -> None:
        panda = self.viewport.panda
        if panda is None:
            return
        try:
            settings = self._build_custom_settings()
            panda.apply_simulation_settings(settings)
        except ValueError as error:
            QMessageBox.warning(self, "Invalid simulation settings", str(error))
            return
        self.scenario_combo.blockSignals(True)
        self.scenario_combo.setCurrentText("Custom settings")
        self.scenario_combo.blockSignals(False)
        self._update_rulers()
        self._set_paused(False)

    def _update_settings_fields(self, *_args) -> None:
        dimension = _DIMENSIONS[self.dimension_combo.currentText()]
        if dimension == 1:
            max_count = max(2, int(self.arena_spins[0].value() / 1.5) - 1)
        else:
            max_count = 500
        self.red_count_spin.setMaximum(max_count)
        self.blue_count_spin.setMaximum(max_count)
        if dimension >= 2:
            self.wall_well_width_spin.setMaximum(self.arena_spins[1].value())
        for axis, (label, spin) in enumerate(zip(self.arena_labels, self.arena_spins)):
            visible = axis < dimension
            label.setVisible(visible)
            spin.setVisible(visible)

    def _update_boundary_fields(self, *_args) -> None:
        divided = self.boundary_combo.currentData() == "divided"
        supports_hole = _DIMENSIONS[self.dimension_combo.currentText()] >= 2
        hole_enabled = divided and supports_hole and self.hole_enabled_check.isChecked()
        self._set_settings_field_visible(self.divider_width_spin, divided)
        self._set_settings_field_visible(self.hole_enabled_check, divided and supports_hole)
        self._set_settings_field_visible(self.hole_diameter_spin, hole_enabled)
        self._set_settings_field_visible(self.hole_open_check, hole_enabled)

    def _update_pair_well_fields(self, *_args) -> None:
        periodic = self.boundary_combo.currentData() == "periodic"
        if periodic and self.pair_well_enabled_check.isChecked():
            self.pair_well_enabled_check.setChecked(False)
        enabled = self.pair_well_enabled_check.isChecked() and not periodic
        self.pair_well_enabled_check.setEnabled(not periodic)
        self._set_settings_field_visible(self.pair_well_range_spin, enabled)
        self._set_settings_field_visible(self.pair_well_depth_spin, enabled)

    def _update_reaction_fields(self, *_args) -> None:
        has_both_species = self.red_count_spin.value() > 0 and self.blue_count_spin.value() > 0
        if not has_both_species and self.reaction_enabled_check.isChecked():
            self.reaction_enabled_check.setChecked(False)
        self.reaction_enabled_check.setEnabled(has_both_species)
        enabled = has_both_species and self.reaction_enabled_check.isChecked()
        self._set_settings_field_visible(self.forward_activation_spin, enabled)
        self._set_settings_field_visible(self.reverse_activation_spin, enabled)

    def _wall_well_supported(self) -> bool:
        return (
            _DIMENSIONS[self.dimension_combo.currentText()] >= 2
            and self.boundary_combo.currentData() != "periodic"
        )

    def _update_wall_well_fields(self, *_args) -> None:
        supported = self._wall_well_supported()
        if not supported:
            if self.wall_well_enabled_check.isChecked():
                self.wall_well_enabled_check.setChecked(False)
            if self.reservoir_enabled_check.isChecked():
                self.reservoir_enabled_check.setChecked(False)
        wall_enabled = supported and self.wall_well_enabled_check.isChecked()
        if not wall_enabled and self.reservoir_enabled_check.isChecked():
            self.reservoir_enabled_check.setChecked(False)
        reservoir_enabled = wall_enabled and self.reservoir_enabled_check.isChecked()
        self.wall_well_enabled_check.setEnabled(supported)
        self._set_settings_field_visible(self.wall_well_enabled_check, True)
        self._set_settings_field_visible(self.wall_well_width_spin, wall_enabled)
        self._set_settings_field_visible(self.wall_well_depth_spin, wall_enabled)
        self._set_settings_field_visible(self.reservoir_enabled_check, True)
        self.reservoir_enabled_check.setEnabled(wall_enabled)
        self._set_settings_field_visible(self.reservoir_temperature_spin, reservoir_enabled)

    def _update_piston_fields(self, *_args) -> None:
        reflecting = self.boundary_combo.currentData() == "reflecting"
        if not reflecting and self.piston_enabled_check.isChecked():
            self.piston_enabled_check.setChecked(False)
        piston_enabled = reflecting and self.piston_enabled_check.isChecked()
        thermostat_supported = self.boundary_combo.currentData() != "periodic"
        if not thermostat_supported and self.thermostat_enabled_check.isChecked():
            self.thermostat_enabled_check.setChecked(False)
        thermostat_active = (
            thermostat_supported
            and (
                self.thermostat_enabled_check.isChecked()
                or (
                    piston_enabled
                    and self.piston_mode_combo.currentData() is PistonMode.ISOTHERMAL
                )
            )
        )
        self.piston_enabled_check.setEnabled(reflecting)
        for control in (
            self.piston_current_level_spin,
            self.piston_target_level_spin,
            self.piston_speed_spin,
            self.piston_mode_combo,
        ):
            self._set_settings_field_visible(control, piston_enabled)
        self.thermostat_enabled_check.setEnabled(thermostat_supported)
        self._set_settings_field_visible(self.thermostat_damp_spin, thermostat_active)

    def _set_settings_field_visible(self, widget: QWidget, visible: bool) -> None:
        widget.setVisible(visible)
        label = self.settings_form.labelForField(widget)
        if label is not None:
            label.setVisible(visible)

    def _update_rulers(self) -> None:
        dimension = _DIMENSIONS[self.dimension_combo.currentText()]
        self.x_ruler.set_maximum(self.arena_spins[0].value())
        vertical_axis = 1 if dimension == 2 else 2 if dimension == 3 else None
        vertical_size = (
            self.arena_spins[vertical_axis].value() if vertical_axis is not None else 20.0
        )
        self.y_ruler.set_maximum(vertical_size)

    def _set_paused(self, paused: bool) -> None:
        panda = self.viewport.panda
        if panda is not None and panda.scene is not None:
            panda.scene.paused = paused
        label = "Resume" if paused else "Pause"
        self.pause_button.setText(label)
        self.pause_action.setText(label)
        self.statusBar().showMessage("Paused" if paused else "Running")

    def _toggle_pause(self) -> None:
        panda = self.viewport.panda
        if panda is not None and panda.scene is not None:
            self._set_paused(not panda.scene.paused)

    def _step_once(self) -> None:
        panda = self.viewport.panda
        if panda is None or panda.scene is None:
            return
        self._set_paused(True)
        panda.step_once()

    def _change_simulation_speed(self, speed: float) -> None:
        panda = self.viewport.panda
        if panda is not None:
            panda.set_simulation_speed(speed)

    def _record_cumulative_distributions(self, simulation) -> None:
        if (
            simulation is not self._cumulative_simulation
            or (
                self._cumulative_last_time is not None
                and simulation.current_time < self._cumulative_last_time
            )
        ):
            self._cumulative_simulation = simulation
            self._cumulative_last_time = simulation.current_time
            self._cumulative_values.clear()
            self._cumulative_weights.clear()
            self._cumulative_pair_values.clear()
            self._cumulative_pair_weights.clear()
            return

        previous_time = self._cumulative_last_time
        self._cumulative_last_time = simulation.current_time
        if previous_time is None:
            return
        elapsed = simulation.current_time - previous_time
        if elapsed <= 0.0:
            return

        times_since_collision = simulation.particle_times_since_collision
        for particle_index, particle in enumerate(simulation.particles):
            speed = math.sqrt(sum(component * component for component in particle.velocity))
            kinetic_energy = (
                0.5
                * particle.mass
                * ATOMIC_MASS_UNIT_KILOGRAMS
                * speed
                * speed
            )
            samples = [
                ("Instantaneous speed", speed),
                ("Kinetic energy", kinetic_energy),
            ]
            samples.extend(
                (f"{axis_name} velocity", particle.velocity[axis])
                for axis, axis_name in enumerate(("X", "Y", "Z"))
                if len(particle.velocity) > axis
            )
            samples.append(
                ("Time since collision", times_since_collision[particle_index])
            )
            for plot_name, value in samples:
                key = (particle.species, plot_name)
                self._cumulative_values.setdefault(key, array("d")).append(value)
                self._cumulative_weights.setdefault(key, array("d")).append(elapsed)
        if (
            self.plot_combo.currentText() == "Radial distribution"
            and self.distribution_mode_combo.currentText() == "Cumulative (sampled)"
        ):
            for first, second in combinations(simulation.particles, 2):
                distance_squared = 0.0
                for axis, size in enumerate(simulation.arena_sizes):
                    delta = abs(first.position[axis] - second.position[axis])
                    if simulation.boundary_mode == "periodic":
                        delta = min(delta, size - delta)
                    distance_squared += delta * delta
                pair_species = "|".join(sorted((first.species, second.species)))
                self._cumulative_pair_values.setdefault(pair_species, array("d")).append(
                    math.sqrt(distance_squared)
                )
                self._cumulative_pair_weights.setdefault(pair_species, array("d")).append(
                    elapsed
                )

    def _reset_scene(self) -> None:
        self._apply_scenario()

    def _refresh_readouts(self) -> None:
        panda = self.viewport.panda
        if panda is None or panda.scene is None:
            return
        simulation = panda.scene.simulation
        self._record_cumulative_distributions(simulation)
        selected_species = self.particle_combo.currentText().lower()
        particles = [
            particle
            for particle in simulation.particles
            if selected_species == "all particles" or particle.species == selected_species
        ]
        speeds = [
            math.sqrt(sum(component * component for component in particle.velocity))
            for particle in particles
        ]
        selected_time_since_collision = [
            elapsed
            for particle, elapsed in zip(
                simulation.particles, simulation.particle_times_since_collision
            )
            if selected_species == "all particles" or particle.species == selected_species
        ]
        statistics = calculate_simulation_statistics(simulation)
        plot = self.plot_combo.currentText()
        cumulative_mode = (
            self.distribution_mode_combo.currentText() == "Cumulative (sampled)"
        )
        prediction_density = None
        if plot == "Instantaneous speed":
            values = speeds
            axis_label = "Speed"
            if not cumulative_mode and particles and statistics.temperature_kelvin > 0.0:
                dimension = len(simulation.arena_sizes)
                type_counts: dict[float, int] = {}
                for particle in particles:
                    type_counts[particle.mass] = type_counts.get(particle.mass, 0) + 1

                def prediction_density(speeds: np.ndarray) -> np.ndarray:
                    density = np.zeros_like(speeds, dtype=float)
                    for mass_amu, count in type_counts.items():
                        mass_kg = mass_amu * ATOMIC_MASS_UNIT_KILOGRAMS
                        type_density = np.fromiter(
                            (
                                maxwell_boltzmann_speed_probability_density(
                                    float(speed),
                                    mass_kg,
                                    statistics.temperature_kelvin,
                                    dimension,
                                )
                                for speed in speeds
                            ),
                            dtype=float,
                            count=len(speeds),
                        )
                        density += (count / len(particles)) * type_density
                    return density
        elif plot in ("X velocity", "Y velocity", "Z velocity"):
            axis = {"X velocity": 0, "Y velocity": 1, "Z velocity": 2}[plot]
            values = [
                particle.velocity[axis]
                for particle in particles
                if len(particle.velocity) > axis
            ]
            axis_label = plot
        elif plot == "Time since collision":
            values = selected_time_since_collision
            axis_label = "Time since collision (s)"
            selected_type_statistics = [
                item
                for item in statistics.particle_types
                if selected_species == "all particles" or item.species == selected_species
            ]
            selected_count = sum(item.count for item in selected_type_statistics)
            if selected_count:
                predicted_rate = sum(
                    item.count * item.predicted_collision_rate_per_particle
                    for item in selected_type_statistics
                ) / selected_count
            else:
                predicted_rate = 0.0
            if predicted_rate > 0.0:
                prediction_density = lambda times: predicted_rate * np.exp(
                    -predicted_rate * times
                )
        elif plot == "Kinetic energy":
            values = [
                0.5
                * particle.mass
                * ATOMIC_MASS_UNIT_KILOGRAMS
                * sum(component * component for component in particle.velocity)
                for particle in particles
            ]
            axis_label = "Kinetic energy (J)"
            dimension = len(simulation.arena_sizes)
            if particles and dimension:
                selected_kinetic_energy = sum(values)
                selected_temperature = (
                    2.0
                    * selected_kinetic_energy
                    / (
                        len(particles)
                        * dimension
                        * BOLTZMANN_CONSTANT_JOULES_PER_KELVIN
                    )
                )
                if selected_temperature > 0.0:
                    prediction_density = lambda energies: np.fromiter(
                        (
                            kinetic_energy_probability_density(
                                float(energy), selected_temperature, dimension
                            )
                            for energy in energies
                        ),
                        dtype=float,
                        count=len(energies),
                    )
        else:
            values = []
            axis_label = "Pair separation r (m)"
        sample_weights = None
        empty_message = "No particles"
        y_label = "Particles"
        if cumulative_mode:
            if plot == "Radial distribution":
                pair_histories = [
                    (pair_species, history)
                    for pair_species, history in self._cumulative_pair_values.items()
                    if selected_species == "all particles"
                    or all(
                        species == selected_species
                        for species in pair_species.split("|")
                    )
                ]
                values = [value for _, history in pair_histories for value in history]
                sample_weights = [
                    weight
                    for pair_species, _ in pair_histories
                    for weight in self._cumulative_pair_weights[pair_species]
                ]
            else:
                selected_histories = [
                    (history_key, history_values)
                    for history_key, history_values in self._cumulative_values.items()
                    if history_key[1] == plot
                    and (selected_species == "all particles" or history_key[0] == selected_species)
                ]
                values = [
                    value
                    for _, history in selected_histories
                    for value in history
                ]
                sample_weights = [
                    weight
                    for history_key, _ in selected_histories
                    for weight in self._cumulative_weights[history_key]
                ]
            prediction_density = None
            y_label = "Particle-time"
            empty_message = "No cumulative samples yet"
        if plot == "Radial distribution":
            if cumulative_mode:
                radial_distribution = calculate_radial_distribution(
                    simulation,
                    species=(None if selected_species == "all particles" else selected_species),
                    bins=self.speed_plot.BIN_COUNT,
                    distance_samples=values,
                    sample_weights=sample_weights,
                )
            else:
                radial_distribution = calculate_radial_distribution(
                    simulation,
                    species=(None if selected_species == "all particles" else selected_species),
                    bins=self.speed_plot.BIN_COUNT,
                )
            has_pair_data = sum(radial_distribution.weighted_pair_counts) > 0.0
            self.speed_plot.update_distribution(
                radial_distribution.bin_centers if has_pair_data else (),
                radial_distribution.values if has_pair_data else (),
                radial_distribution.maximum_radius,
                empty_message=(
                    "No cumulative particle pairs yet"
                    if cumulative_mode
                    else "No particle pairs"
                ),
            )
        else:
            self.speed_plot.update_values(
                values,
                axis_label,
                prediction_density,
                sample_weights,
                y_label,
                empty_message,
            )
        particle_count_text = f"Particles: {len(particles)}"
        if self.particle_count_label.text() != particle_count_text:
            self.particle_count_label.setText(particle_count_text)
        if cumulative_mode:
            speed_histories = [
                (history_key, history_values)
                for history_key, history_values in self._cumulative_values.items()
                if history_key[1] == "Instantaneous speed"
                and (selected_species == "all particles" or history_key[0] == selected_species)
            ]
            total_particle_time = sum(
                sum(self._cumulative_weights[history_key])
                for history_key, _ in speed_histories
            )
            if total_particle_time > 0.0:
                weighted_speed = sum(
                    speed * weight
                    for history_key, history_values in speed_histories
                    for speed, weight in zip(
                        history_values, self._cumulative_weights[history_key]
                    )
                )
                weighted_speed_squared = sum(
                    speed * speed * weight
                    for history_key, history_values in speed_histories
                    for speed, weight in zip(
                        history_values, self._cumulative_weights[history_key]
                    )
                )
                average_speed = weighted_speed / total_particle_time
                rms_speed = math.sqrt(weighted_speed_squared / total_particle_time)
                average_speed_text = f"Average speed (cumulative): {average_speed:.3g} m/s"
                rms_speed_text = f"RMS speed (cumulative): {rms_speed:.3g} m/s"
            else:
                average_speed_text = "Average speed (cumulative): —"
                rms_speed_text = "RMS speed (cumulative): —"
        elif speeds:
            average_speed = sum(speeds) / len(speeds)
            rms_speed = math.sqrt(sum(speed * speed for speed in speeds) / len(speeds))
            average_speed_text = f"Average speed (current): {average_speed:.3g} m/s"
            rms_speed_text = f"RMS speed (current): {rms_speed:.3g} m/s"
        else:
            average_speed_text = "Average speed (current): —"
            rms_speed_text = "RMS speed (current): —"
        if self.average_speed_label.text() != average_speed_text:
            self.average_speed_label.setText(average_speed_text)
        if self.rms_speed_label.text() != rms_speed_text:
            self.rms_speed_label.setText(rms_speed_text)
        if selected_time_since_collision:
            mean_time_since_collision = sum(selected_time_since_collision) / len(
                selected_time_since_collision
            )
            mean_time_text = (
                f"Mean time since collision: {mean_time_since_collision:.3g} s"
            )
        else:
            mean_time_text = "Mean time since collision: —"
        if self.mean_collision_time_label.text() != mean_time_text:
            self.mean_collision_time_label.setText(mean_time_text)
        statistics_readouts = (
            (
                self.temperature_label,
                f"Temperature: {statistics.temperature_kelvin:.3g} K",
            ),
            (
                self.pressure_label,
                "Predicted pressure: "
                f"{statistics.predicted_pressure:.3g} {self._pressure_unit(simulation)}",
            ),
            (
                self.measured_pressure_label,
                self._measured_pressure_text(simulation, statistics),
            ),
            (
                self.collision_rate_label,
                "Predicted collision rate: "
                f"{statistics.average_collision_rate_per_particle:.3g} s⁻¹",
            ),
            (
                self.measured_collision_rate_label,
                "Measured collision rate per particle: "
                f"{statistics.measured_collision_rate_per_particle:.3g} s⁻¹",
            ),
        )
        for label, text in statistics_readouts:
            if label.text() != text:
                label.setText(text)
        time_text = f"t = {simulation.current_time:.3f}"
        if self.time_label.text() != time_text:
            self.time_label.setText(time_text)

    @staticmethod
    def _pressure_unit(simulation) -> str:
        return ("N", "N/m", "Pa")[len(simulation.arena_sizes) - 1]

    def _measured_pressure_text(self, simulation, statistics) -> str:
        pressure = statistics.measured_pressure
        if simulation.boundary_mode == "periodic":
            pressure_kind = "virial"
        else:
            pressure_kind = "wall"
        return (
            f"Measured {pressure_kind} pressure (since reset): {pressure:.3g} "
            f"{self._pressure_unit(simulation)}"
        )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "About Boltzmann 3D",
            "Boltzmann 3D\nPython desktop prototype using PySide6, Panda3D, and Matplotlib.",
        )

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override name
        self._ui_timer.stop()
        self.viewport.close_panda()
        super().closeEvent(event)


def main() -> None:
    """Start the PySide6 desktop application."""
    application = QApplication(sys.argv)
    application.setApplicationName("Boltzmann 3D")
    window = BoltzmannMainWindow()
    window.show()
    sys.exit(application.exec())


if __name__ == "__main__":
    main()
