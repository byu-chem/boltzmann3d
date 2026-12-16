"""Panda3D application entry point."""

import math

from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import NativeWindowHandle, TextNode, WindowProperties, loadPrcFileData

from ..physics import SimulationSettings
from .well_demo import EnergyWellScene
from .well_demo_2d import EnergyWell2DScene
from .well_demo_3d import EnergyWell3DScene


class BoltzmannApp(ShowBase):
    """Panda3D window for the Python desktop application."""

    def __init__(self, parent_window: int | None = None) -> None:
        if parent_window is not None:
            # Qt owns the outer window and event loop; Panda creates a child
            # render window that is stepped by the Qt timer.
            loadPrcFileData("boltzmann3d-qt", "window-type none\naudio-library-name null\n")
        super().__init__(windowType="none" if parent_window is not None else None)

        if parent_window is not None:
            properties = WindowProperties()
            properties.setParentWindow(NativeWindowHandle.makeInt(parent_window))
            properties.setOrigin(0, 0)
            properties.setSize(800, 600)
            self.openWindow(
                props=properties,
                type="onscreen",
                makeCamera=True,
                requireWindow=True,
            )

        window_properties = WindowProperties()
        window_properties.setTitle("Boltzmann 3D")
        self.win.requestProperties(window_properties)
        self.setBackgroundColor(0.04, 0.04, 0.06, 1.0)
        self.disableMouse()
        self.view_help = OnscreenText(
            text="F1: 1D     F2: 2D     F3: 3D",
            pos=(-1.28, 0.98),
            scale=0.04,
            align=TextNode.ALeft,
            fg=(0.9, 0.93, 0.98, 1.0),
            mayChange=False,
        )
        self.active_dimension = None
        self.scene = None
        self.simulation_speed = 1.0
        self.simulation_settings: SimulationSettings | None = None
        self.accept("f1", self.switch_dimension, [1])
        self.accept("f2", self.switch_dimension, [2])
        self.accept("f3", self.switch_dimension, [3])
        self.switch_dimension(2 if parent_window is not None else 3)

    def switch_dimension(self, dimension: int, force: bool = False) -> None:
        """Replace the active particle scene with its requested dimension."""
        scenes = {
            1: EnergyWellScene,
            2: EnergyWell2DScene,
            3: EnergyWell3DScene,
        }
        if dimension not in scenes or (dimension == self.active_dimension and not force):
            return
        self.simulation_settings = None
        self._replace_scene(dimension, None)

    def apply_simulation_settings(self, settings: SimulationSettings) -> None:
        """Rebuild the active scene from user-selected simulation settings."""
        settings.build_simulation()
        self.simulation_settings = settings
        self._replace_scene(settings.dimension, settings)

    def set_simulation_speed(self, speed: float) -> None:
        """Set the simulation-time multiplier for the active and future scenes."""
        speed = float(speed)
        if not math.isfinite(speed) or speed <= 0.0:
            raise ValueError("Simulation speed must be finite and positive")
        self.simulation_speed = speed
        if self.scene is not None:
            self.scene.simulation_speed = speed

    def step_once(self) -> None:
        """Pause the active scene and request one simulation frame."""
        if self.scene is not None:
            self.scene.request_step()

    def _replace_scene(
        self, dimension: int, settings: SimulationSettings | None
    ) -> None:
        scenes = {1: EnergyWellScene, 2: EnergyWell2DScene, 3: EnergyWell3DScene}
        if self.scene is not None:
            self.scene.destroy()

        scene_type = scenes[dimension]
        arena_sizes = (
            settings.arena_sizes
            if settings is not None
            else {1: (64.0,), 2: (64.0, 40.0), 3: (64.0, 40.0, 40.0)}[dimension]
        )
        maximum_size = max(arena_sizes)
        minimum_view_size = 20.0 if dimension == 1 else 9.6
        scale = max(maximum_size, minimum_view_size) / 64.0
        if dimension == 1:
            center = (arena_sizes[0] / 2.0, 0.0, 10.0)
            camera_position = (center[0], -78.0 * scale, 18.0)
        elif dimension == 2:
            center = (arena_sizes[0] / 2.0, 0.0, arena_sizes[1] / 2.0)
            camera_position = (center[0], -72.0 * scale, center[2])
        else:
            center = tuple(size / 2.0 for size in arena_sizes)
            camera_position = (center[0], center[1] - 92.0 * scale, center[2] + 36.0 * scale)
        self.camera.setPos(*camera_position)
        self.camera.lookAt(*center)
        self.scene = scene_type(self, settings=settings)
        self.scene.simulation_speed = self.simulation_speed
        self.active_dimension = dimension


def main() -> None:
    """Create the app and enter Panda3D's event loop."""
    app = BoltzmannApp()
    app.run()
