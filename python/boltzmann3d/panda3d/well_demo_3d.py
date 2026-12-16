"""Panda3D visualization of the 3D attractive-particle interaction well.

Run with ``PYTHONPATH=python python -m boltzmann3d.panda3d.well_demo_3d``.
"""

from dataclasses import replace
import math

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock
from direct.task import Task
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    LineSegs,
    TextNode,
    WindowProperties,
)

from ..physics import (
    ParticleTypeSettings,
    PistonMode,
    PistonSettings,
    ReactionRule,
    SimulationSettings,
)


class EnergyWell3DScene:
    """Animate two 3D particles in a reflecting box with square-well physics."""

    ARENA_SIZES = (64.0, 40.0, 40.0)
    PARTICLE_RADIUS = 0.75
    INTERACTION_RADIUS_MULTIPLIER = 2.0
    WELL_RADIUS = INTERACTION_RADIUS_MULTIPLIER * 2.0 * PARTICLE_RADIUS
    WELL_DEPTH = 0.0001  # kJ/mol, sized for the demo's displayed velocities.
    WALL_WELL_WIDTH = 6.0
    RESERVOIR_TEMPERATURE = 315.0
    REACTION_RULE = ReactionRule(0.0001, 0.00005)
    SIMULATION_SPEED = 1.0
    PISTON_SPEED = 8.0
    PISTON_COMPRESSED_LEVEL = 0.2

    def __init__(
        self, app: ShowBase, settings: SimulationSettings | None = None
    ) -> None:
        self.app = app
        self.custom_settings = settings
        self.particle_count = 2 if settings is None else settings.particle_count
        if settings is not None:
            self.ARENA_SIZES = settings.arena_sizes
            self.WALL_WELL_WIDTH = (
                settings.wall_well_width
                if settings.wall_well_width is not None
                else min(self.WALL_WELL_WIDTH, min(settings.arena_sizes[1:]) / 2.0)
            )
            if settings.wall_well_depth is not None:
                self.WELL_DEPTH = settings.wall_well_depth
            if settings.heat_reservoir_temperature is not None:
                self.RESERVOIR_TEMPERATURE = settings.heat_reservoir_temperature
        self.root = app.render.attachNewNode("energy-well-3d-demo")
        self.paused = False
        self._step_requested = False
        self.simulation_speed = self.SIMULATION_SPEED
        self.wall_well_enabled = settings is not None and settings.wall_well_width is not None
        self.heat_reservoir_enabled = (
            settings is not None and settings.heat_reservoir_temperature is not None
        )
        self.mode = "pass"
        self.piston_mode = (
            settings.piston.mode
            if settings is not None and settings.piston is not None
            else PistonMode.ADIABATIC
        )
        self.last_event = "Approaching the interaction well in 3D"

        self._add_lighting()
        self._add_arena()
        self._add_wall_well_marker()
        self._add_particles()
        self._add_instructions()
        self._reset_simulation("custom" if settings is not None else "pass")

        if settings is None:
            app.accept("1", self._reset_simulation, ["pass"])
            app.accept("2", self._reset_simulation, ["trap"])
            app.accept("3", self._reset_simulation, ["forward_reaction"])
            app.accept("4", self._reset_simulation, ["reverse_reaction"])
        app.accept("r", self._reset_current_mode)
        app.accept("space", self._toggle_pause)
        if settings is None:
            app.accept("w", self._toggle_wall_well)
            app.accept("h", self._toggle_heat_reservoir)
        app.accept("p", self._toggle_piston)
        app.accept("i", self._toggle_piston_mode)

    def _add_lighting(self) -> None:
        ambient = AmbientLight("well-3d-ambient")
        ambient.setColor((0.58, 0.58, 0.62, 1.0))
        self.root.setLight(self.root.attachNewNode(ambient))

        key_light = DirectionalLight("well-3d-key-light")
        key_light.setColor((0.95, 0.9, 0.85, 1.0))
        key_path = self.root.attachNewNode(key_light)
        key_path.setHpr(-35, -45, 0)
        self.root.setLight(key_path)

    def _add_arena(self) -> None:
        width, depth, height = self.ARENA_SIZES
        corners = (
            (0.0, 0.0, 0.0),
            (width, 0.0, 0.0),
            (width, depth, 0.0),
            (0.0, depth, 0.0),
            (0.0, 0.0, height),
            (width, 0.0, height),
            (width, depth, height),
            (0.0, depth, height),
        )
        edges = (
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        )
        arena = LineSegs("well-3d-arena")
        arena.setThickness(1.5)
        arena.setColor(0.52, 0.58, 0.68, 1.0)
        for start, end in edges:
            arena.moveTo(*corners[start])
            arena.drawTo(*corners[end])
        self.root.attachNewNode(arena.create())

        piston = LineSegs("movable-piston-marker")
        piston.setThickness(4.0)
        piston.setColor(1.0, 0.72, 0.25, 1.0)
        piston.moveTo(0.0, 0.0, 0.0)
        piston.drawTo(width, 0.0, 0.0)
        piston.drawTo(width, 0.0, height)
        piston.drawTo(0.0, 0.0, height)
        piston.drawTo(0.0, 0.0, 0.0)
        self.piston_marker = self.root.attachNewNode(piston.create())
        settings = self.custom_settings
        if settings is not None and settings.boundary_mode == "divided":
            divider = LineSegs("custom-divider")
            divider.setThickness(3.0)
            divider.setColor(0.95, 0.48, 0.28, 1.0)
            center_x = width / 2.0
            half_width = settings.divider_half_width
            open_radius = (
                settings.hole_diameter / 2.0
                if settings.hole_diameter is not None and settings.hole_open
                else 0.0
            )
            center_y, center_z = depth / 2.0, height / 2.0
            y_low, y_high = center_y - open_radius, center_y + open_radius
            z_low, z_high = center_z - open_radius, center_z + open_radius
            for x in (center_x - half_width, center_x + half_width):
                if open_radius:
                    for z in (0.0, height):
                        divider.moveTo(x, 0.0, z)
                        divider.drawTo(x, y_low, z)
                        divider.moveTo(x, y_high, z)
                        divider.drawTo(x, depth, z)
                    for y in (0.0, depth):
                        divider.moveTo(x, y, 0.0)
                        divider.drawTo(x, y, z_low)
                        divider.moveTo(x, y, z_high)
                        divider.drawTo(x, y, height)
                    for y in (y_low, y_high):
                        divider.moveTo(x, y, z_low)
                        divider.drawTo(x, y, z_high)
                    for z in (z_low, z_high):
                        divider.moveTo(x, y_low, z)
                        divider.drawTo(x, y_high, z)
                else:
                    for y in (0.0, depth):
                        divider.moveTo(x, y, 0.0)
                        divider.drawTo(x, y, height)
                    for z in (0.0, height):
                        divider.moveTo(x, 0.0, z)
                        divider.drawTo(x, depth, z)
            self.root.attachNewNode(divider.create())
        if settings is not None and settings.piston is None:
            self.piston_marker.hide()

    def _add_particles(self) -> None:
        sphere_model = self.app.loader.loadModel("models/misc/sphere")
        self.particle_nodes = []
        colors = (
            ((0.96, 0.18, 0.22, 1.0),) * self.particle_count
            if self.custom_settings is not None
            else ((0.96, 0.18, 0.22, 1.0), (0.2, 0.62, 1.0, 1.0))
        )
        for color in colors:
            sphere = sphere_model.copyTo(self.root)
            sphere.setScale(self.PARTICLE_RADIUS)
            sphere.setColor(*color)
            self.particle_nodes.append(sphere)
        sphere_model.removeNode()

    def _add_wall_well_marker(self) -> None:
        width, _, height = self.ARENA_SIZES
        y = self.WALL_WELL_WIDTH
        corners = ((0.0, y, 0.0), (width, y, 0.0), (width, y, height), (0.0, y, height))
        marker = LineSegs("attractive-wall-well-marker")
        marker.setThickness(2.0)
        marker.setColor(1.0, 0.72, 0.25, 1.0)
        marker.moveTo(*corners[0])
        for corner in corners[1:] + corners[:1]:
            marker.drawTo(*corner)
        self.wall_well_marker = self.root.attachNewNode(marker.create())
        self.wall_well_marker.hide()

    def _add_instructions(self) -> None:
        self.instructions = OnscreenText(
            text=(
                "1/2: well  3/4: reaction  P: piston  I: piston mode  W: wall well  H: reservoir  SPACE: pause  R: reset"
                if self.custom_settings is None
                else "P: piston  I: piston mode  SPACE: pause  R: reset; set wells in desktop"
            ),
            pos=(-1.28, 0.92),
            scale=0.045,
            align=TextNode.ALeft,
            fg=(0.9, 0.93, 0.98, 1.0),
            mayChange=False,
        )
        self.status = OnscreenText(
            text="",
            pos=(-1.28, 0.83),
            scale=0.042,
            align=TextNode.ALeft,
            fg=(0.74, 0.9, 0.88, 1.0),
            mayChange=True,
        )

    def _reset_simulation(self, mode: str) -> None:
        self.mode = mode
        self.paused = False
        self._step_requested = False
        self.app.taskMgr.remove("energy-well-3d-update")

        if mode == "custom" and self.custom_settings is not None:
            settings = self.custom_settings
            updates = {}
            if settings.piston is not None:
                updates["piston"] = replace(settings.piston, mode=self.piston_mode)
            if updates:
                settings = replace(settings, **updates)
            self.simulation = settings.build_simulation()
            self.mode_label = "CUSTOM SETTINGS"
            self.last_event = "Simulation built from desktop settings"
            if self.wall_well_enabled:
                self.wall_well_marker.show()
            else:
                self.wall_well_marker.hide()
            self._sync_particle_nodes()
            self.app.taskMgr.add(self._update, "energy-well-3d-update")
            return

        if mode == "pass":
            # The particles miss direct contact but cross the well boundary
            # with enough radial energy to leave it again.
            positions = ((10.0, 10.0, 10.0), (50.0, 20.0, 22.0))
            velocities = ((20.0, 4.0, 6.0), (-20.0, -4.0, -6.0))
            self.last_event = "Approaching the interaction well in 3D"
            self.mode_label = "PASS AND EXIT"
            species = ("red", "red")
        elif mode == "trap":
            # The pair begins inside the well and moves outward below the
            # escape-energy threshold.
            positions = ((30.0, 18.0, 18.0), (32.0, 19.0, 19.0))
            velocities = ((-5.0, -2.5, -2.5), (5.0, 2.5, 2.5))
            self.last_event = "Pair starts inside the well with too little escape energy"
            self.mode_label = "TRAPPED PAIR"
            species = ("red", "red")
        else:
            positions = ((20.0, 20.0, 20.0), (44.0, 20.0, 20.0))
            velocities = ((16.0, 0.0, 0.0), (-16.0, 0.0, 0.0))
            if mode == "forward_reaction":
                species = ("red", "red")
                self.last_event = "Red reactants approach: a collision can make blue products"
                self.mode_label = "FORWARD REACTION"
            else:
                species = ("blue", "blue")
                self.last_event = "Blue products approach: a collision can make red reactants"
                self.mode_label = "REVERSE REACTION"

        settings = SimulationSettings(
            arena_sizes=self.ARENA_SIZES,
            particle_types=(
                ParticleTypeSettings(
                    species=species[0],
                    count=2,
                    mass=1.0,
                    radius=self.PARTICLE_RADIUS,
                    energy_well_depth=(
                        self.WELL_DEPTH if mode in ("pass", "trap") else 0.0
                    ),
                ),
            ),
            initial_positions=positions,
            initial_velocities=velocities,
            interaction_radius_multiplier=self.INTERACTION_RADIUS_MULTIPLIER,
            wall_well_width=(self.WALL_WELL_WIDTH if self.wall_well_enabled else None),
            wall_well_depth=(self.WELL_DEPTH if self.wall_well_enabled else None),
            heat_reservoir_temperature=(
                self.RESERVOIR_TEMPERATURE if self.heat_reservoir_enabled else None
            ),
            reaction_rules=(
                (self.REACTION_RULE,)
                if mode in ("forward_reaction", "reverse_reaction")
                else ()
            ),
            piston=PistonSettings(
                speed=self.PISTON_SPEED,
                mode=self.piston_mode,
            ),
        )
        self.simulation = settings.build_simulation()
        if self.wall_well_enabled:
            self.wall_well_marker.show()
        else:
            self.wall_well_marker.hide()
        self._sync_particle_nodes()
        self.app.taskMgr.add(self._update, "energy-well-3d-update")

    def _sync_particle_nodes(self) -> None:
        for index, node in enumerate(self.particle_nodes):
            if index >= len(self.simulation.particles):
                node.hide()
                continue
            node.show()
            particle = self.simulation.particles[index]
            node.setPos(*particle.position)
            node.setScale(particle.radius)
            node.setColor(
                (0.96, 0.18, 0.22, 1.0)
                if particle.species == "red"
                else (0.2, 0.62, 1.0, 1.0)
            )
        if self.simulation.piston is not None:
            self.piston_marker.setY(self.simulation.piston.position)

    def destroy(self) -> None:
        """Remove this scene before the Panda3D app switches dimensions."""
        self.app.taskMgr.remove("energy-well-3d-update")
        for key in ("1", "2", "3", "4", "p", "i", "r", "space", "w", "h"):
            self.app.ignore(key)
        self.instructions.destroy()
        self.status.destroy()
        self.root.removeNode()

    def _toggle_pause(self) -> None:
        self.paused = not self.paused

    def request_step(self) -> None:
        self.paused = True
        self._step_requested = True

    def _reset_current_mode(self) -> None:
        self._reset_simulation(self.mode)

    def _toggle_wall_well(self) -> None:
        if self.mode == "custom":
            self.last_event = "Set wall-well options in the desktop settings"
            return
        self.wall_well_enabled = not self.wall_well_enabled
        if not self.wall_well_enabled:
            self.heat_reservoir_enabled = False
        self._reset_simulation(self.mode)

    def _toggle_heat_reservoir(self) -> None:
        if self.mode == "custom":
            self.last_event = "Set heat-reservoir options in the desktop settings"
            return
        self.heat_reservoir_enabled = not self.heat_reservoir_enabled
        if self.heat_reservoir_enabled:
            self.wall_well_enabled = True
        self._reset_simulation(self.mode)

    def _toggle_piston(self) -> None:
        if self.simulation.piston is None:
            self.last_event = "No piston with these boundary settings"
            return
        target = self.simulation.piston.target_level
        next_target = 0.0 if target > 0.0 else self.PISTON_COMPRESSED_LEVEL
        self.simulation.set_piston_target_level(
            next_target, speed=self.PISTON_SPEED
        )
        direction = "outward" if next_target == 0.0 else "inward"
        self.last_event = f"Piston moving {direction}"

    def _toggle_piston_mode(self) -> None:
        if self.simulation.piston is None:
            self.last_event = "No piston with these boundary settings"
            return
        self.piston_mode = (
            PistonMode.ADIABATIC
            if self.piston_mode is PistonMode.ISOTHERMAL
            else PistonMode.ISOTHERMAL
        )
        self.simulation.set_piston_mode(self.piston_mode)
        self.last_event = f"Piston mode set to {self.piston_mode.value}"

    def _update(self, task: Task) -> int:
        step_requested = self._step_requested
        if not self.paused or step_requested:
            self._step_requested = False
            frame_time = min(globalClock.getDt(), 0.1)
            if step_requested and frame_time <= 0.0:
                frame_time = 1.0 / 60.0
            target_time = (
                self.simulation.current_time + frame_time * self.simulation_speed
            )
            previous_species = tuple(particle.species for particle in self.simulation.particles)
            events = self.simulation.advance_to(target_time)
            for event in events:
                if event.kind == "well_entry":
                    self.last_event = "Entered well: radial relative speed increased"
                elif event.kind == "well_exit":
                    pair = event.particle_indices
                    if pair in self.simulation._inside_interaction_wells:
                        self.last_event = "Escape blocked: pair reflected and remains trapped"
                    else:
                        self.last_event = "Exited well: radial relative speed decreased"
                elif event.kind == "particle":
                    indices = event.particle_indices
                    species_changed = any(
                        self.simulation.particles[index].species != previous_species[index]
                        for index in indices
                    )
                    if species_changed and self.simulation.particles[indices[0]].species == "blue":
                        self.last_event = "Forward reaction: red reactants became blue products"
                    elif species_changed:
                        self.last_event = "Reverse reaction: blue products became red reactants"
                    elif self.mode == "forward_reaction":
                        self.last_event = "Forward reaction: red reactants became blue products"
                    elif self.mode == "reverse_reaction":
                        self.last_event = "Reverse reaction: blue products became red reactants"
                    else:
                        self.last_event = "Hard-sphere collision"
                elif event.kind == "wall":
                    self.last_event = "Particle reflected from the arena wall"
                elif event.kind == "wall_well_entry":
                    self.last_event = "Entered attractive wall well: vertical speed increased"
                elif event.kind == "wall_well_exit":
                    self.last_event = "Crossed out of attractive wall well: vertical speed changed"
                elif event.kind == "piston":
                    self.last_event = "Particle collided with the moving piston"
            self._sync_particle_nodes()

        piston = self.simulation.piston
        if piston is not None:
            self.piston_marker.setY(piston.position)
        thermostat = self.simulation.thermostat
        delta_ke = 0.0 if thermostat is None else thermostat.delta_ke_joules
        first, second = self.simulation.particles
        separation = math.dist(first.position, second.position)
        state = (
            "CUSTOM GAS"
            if self.mode == "custom"
            else "INSIDE WELL" if separation <= self.WELL_RADIUS else "OUTSIDE WELL"
        )
        pause_label = "PAUSED" if self.paused else "RUNNING"
        wall_label = "ON" if self.wall_well_enabled else "OFF"
        reservoir_label = (
            f"ON ({self.RESERVOIR_TEMPERATURE:.0f} K)"
            if self.heat_reservoir_enabled
            else "OFF"
        )
        boundary_label = (
            self.custom_settings.boundary_mode.upper()
            if self.custom_settings is not None
            else "REFLECTING"
        )
        piston_label = (
            f"PISTON {self.piston_mode.value.upper()} Y={piston.position:.1f}"
            if piston is not None
            else "NO PISTON"
        )
        self.status.setText(
            f"{self.mode_label}  |  {pause_label}  |  {boundary_label}  |  {piston_label} "
            f"|  ΔKE={delta_ke:+.2e} J  |  "
            f"WALL WELL {wall_label}  |  "
            f"RESERVOIR {reservoir_label}  |  {state}  |  "
            f"separation={separation:.2f}  |  t={self.simulation.current_time:.2f}\n"
            f"{self.last_event}"
        )
        return Task.cont


class EnergyWell3DDemoApp(ShowBase):
    """Standalone desktop window for the 3D energy-well visualization."""

    def __init__(self) -> None:
        super().__init__()
        properties = WindowProperties()
        properties.setTitle("Boltzmann 3D — 3D Energy Well")
        self.win.requestProperties(properties)
        self.setBackgroundColor(0.035, 0.045, 0.065, 1.0)
        self.disableMouse()
        width, depth, height = EnergyWell3DScene.ARENA_SIZES
        target = (width / 2.0, depth / 2.0, height / 2.0)
        self.camera.setPos(target[0], -92.0, target[2] + 36.0)
        self.camera.lookAt(*target)
        self.scene = EnergyWell3DScene(self)


def main() -> None:
    """Launch the standalone 3D energy-well visualization."""
    EnergyWell3DDemoApp().run()


if __name__ == "__main__":
    main()
