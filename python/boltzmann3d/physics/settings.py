"""Validated settings and initial-condition generation for simulations."""

from dataclasses import dataclass
import math
import random

from .particle import Particle
from .piston import Piston, PistonMode
from .reaction import ReactionRule
from .simulation import BoundaryMode, Simulation
from .thermostat import WallThermostat


@dataclass(frozen=True)
class ParticleTypeSettings:
    """Physical properties and population count for one particle species."""

    species: str = "red"
    count: int = 2
    mass: float = 1.0
    radius: float = 0.5
    energy_well_depth: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.species, str) or not self.species.strip():
            raise ValueError("Particle species must be a nonempty string")
        if isinstance(self.count, bool) or not isinstance(self.count, int) or self.count < 0:
            raise ValueError("Particle count must be a nonnegative integer")
        for name in ("mass", "radius", "energy_well_depth"):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"Particle {name} must be finite")
            object.__setattr__(self, name, value)
        if self.mass <= 0.0:
            raise ValueError("Particle mass must be positive")
        if self.radius < 0.0:
            raise ValueError("Particle radius cannot be negative")
        if self.energy_well_depth < 0.0:
            raise ValueError("Particle energy-well depth cannot be negative")


@dataclass(frozen=True)
class PistonSettings:
    """Initial piston position, target, speed, and thermostat mode."""

    current_level: float = 0.0
    target_level: float = 0.0
    speed: float = 1.0
    mode: PistonMode = PistonMode.ADIABATIC

    def __post_init__(self) -> None:
        for name in ("current_level", "target_level", "speed"):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"Piston {name.replace('_', ' ')} must be finite")
            object.__setattr__(self, name, value)
        if not 0.0 <= self.current_level <= 1.0:
            raise ValueError("Piston current level must be between 0 and 1")
        if not 0.0 <= self.target_level <= 1.0:
            raise ValueError("Piston target level must be between 0 and 1")
        if self.speed <= 0.0:
            raise ValueError("Piston speed must be positive")
        if not isinstance(self.mode, PistonMode):
            raise ValueError("Piston mode must be a PistonMode value")


@dataclass(frozen=True)
class ThermostatSettings:
    """Wall-thermostat configuration and accumulated energy state."""

    enabled: bool = False
    delta_ke_joules: float = 0.0
    damp_factor: float = 0.1

    def __post_init__(self) -> None:
        if not isinstance(self.enabled, bool):
            raise ValueError("Thermostat enabled setting must be a boolean")
        for name in ("delta_ke_joules", "damp_factor"):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"Thermostat {name.replace('_', ' ')} must be finite")
            object.__setattr__(self, name, value)
        if self.damp_factor < 0.0:
            raise ValueError("Thermostat damp factor cannot be negative")


@dataclass(frozen=True)
class SimulationSettings:
    """Complete construction settings for a 1D, 2D, or 3D simulation.

    When explicit initial positions or velocities are omitted, reproducible
    nonoverlapping positions and random directions at ``initial_speed`` are
    generated from ``random_seed``.
    """

    arena_sizes: tuple[float, ...] = (40.0, 40.0)
    boundary_mode: BoundaryMode = "reflecting"
    particle_types: tuple[ParticleTypeSettings, ...] = (ParticleTypeSettings(),)
    initial_positions: tuple[tuple[float, ...], ...] | None = None
    initial_velocities: tuple[tuple[float, ...], ...] | None = None
    initial_speed: float = 1.0
    random_seed: int = 0
    divider_half_width: float = 0.0
    hole_diameter: float | None = None
    hole_open: bool = True
    interaction_radius_multiplier: float | None = None
    wall_well_width: float | None = None
    wall_well_depth: float | None = None
    heat_reservoir_temperature: float | None = None
    reaction_rules: tuple[ReactionRule, ...] = ()
    piston: PistonSettings | None = None
    thermostat: ThermostatSettings = ThermostatSettings()

    def __post_init__(self) -> None:
        sizes = tuple(float(size) for size in self.arena_sizes)
        if len(sizes) not in (1, 2, 3) or any(
            not math.isfinite(size) or size <= 0.0 for size in sizes
        ):
            raise ValueError("Arena must have one, two, or three finite positive dimensions")
        object.__setattr__(self, "arena_sizes", sizes)

        if self.boundary_mode not in ("reflecting", "periodic", "divided"):
            raise ValueError("Boundary mode must be reflecting, periodic, or divided")
        types = tuple(self.particle_types)
        if not types or any(not isinstance(item, ParticleTypeSettings) for item in types):
            raise ValueError("At least one ParticleTypeSettings value is required")
        if len({item.species for item in types}) != len(types):
            raise ValueError("Particle species names must be unique")
        if sum(item.count for item in types) <= 0:
            raise ValueError("Simulation must contain at least one particle")
        object.__setattr__(self, "particle_types", types)

        initial_speed = float(self.initial_speed)
        if not math.isfinite(initial_speed) or initial_speed < 0.0:
            raise ValueError("Initial speed must be finite and nonnegative")
        object.__setattr__(self, "initial_speed", initial_speed)
        if isinstance(self.random_seed, bool) or not isinstance(self.random_seed, int):
            raise ValueError("Random seed must be an integer")

        divider_half_width = float(self.divider_half_width)
        if not math.isfinite(divider_half_width) or divider_half_width < 0.0:
            raise ValueError("Divider half-width must be finite and nonnegative")
        object.__setattr__(self, "divider_half_width", divider_half_width)
        if not isinstance(self.hole_open, bool):
            raise ValueError("Hole-open setting must be a boolean")

        if self.hole_diameter is not None:
            hole_diameter = float(self.hole_diameter)
            if not math.isfinite(hole_diameter) or hole_diameter <= 0.0:
                raise ValueError("Hole diameter must be finite and positive")
            object.__setattr__(self, "hole_diameter", hole_diameter)
            if self.boundary_mode != "divided":
                raise ValueError("A divider hole requires divided boundaries")
            if self.dimension not in (2, 3):
                raise ValueError("A divider hole requires a 2D or 3D arena")
            if any(hole_diameter >= size for size in sizes[1:]):
                raise ValueError("Hole diameter must be smaller than each transverse arena size")

        if self.interaction_radius_multiplier is not None:
            multiplier = float(self.interaction_radius_multiplier)
            if not math.isfinite(multiplier) or multiplier <= 1.0:
                raise ValueError("Interaction radius multiplier must be finite and greater than 1")
            object.__setattr__(self, "interaction_radius_multiplier", multiplier)
            if self.boundary_mode == "periodic":
                raise ValueError("Attractive pair wells are not supported with periodic boundaries")

        if (self.wall_well_width is None) != (self.wall_well_depth is None):
            raise ValueError("Wall well width and depth must be supplied together")
        if self.wall_well_width is not None:
            width = float(self.wall_well_width)
            depth = float(self.wall_well_depth)
            if not math.isfinite(width) or width <= 0.0:
                raise ValueError("Wall well width must be finite and positive")
            if not math.isfinite(depth) or depth < 0.0:
                raise ValueError("Wall well depth must be finite and nonnegative")
            object.__setattr__(self, "wall_well_width", width)
            object.__setattr__(self, "wall_well_depth", depth)
            if self.dimension not in (2, 3):
                raise ValueError("Attractive wall wells require a 2D or 3D arena")
            if self.boundary_mode == "periodic":
                raise ValueError("Attractive wall wells require nonperiodic boundaries")

        if self.heat_reservoir_temperature is not None:
            temperature = float(self.heat_reservoir_temperature)
            if not math.isfinite(temperature) or temperature < 0.0:
                raise ValueError("Heat-reservoir temperature must be finite and nonnegative")
            object.__setattr__(self, "heat_reservoir_temperature", temperature)
            if self.wall_well_width is None:
                raise ValueError("A heat reservoir requires an attractive wall well")

        rules = tuple(self.reaction_rules)
        if any(not isinstance(rule, ReactionRule) for rule in rules):
            raise ValueError("Reaction rules must contain ReactionRule values")
        object.__setattr__(self, "reaction_rules", rules)
        if self.piston is not None and not isinstance(self.piston, PistonSettings):
            raise ValueError("Piston must be a PistonSettings value")
        if self.piston is not None and self.boundary_mode != "reflecting":
            raise ValueError("A movable piston requires reflecting boundaries")
        if not isinstance(self.thermostat, ThermostatSettings):
            raise ValueError("Thermostat must be a ThermostatSettings value")

        total_count = sum(item.count for item in types)
        object.__setattr__(
            self,
            "initial_positions",
            self._validate_initial_vectors(self.initial_positions, total_count, "position"),
        )
        object.__setattr__(
            self,
            "initial_velocities",
            self._validate_initial_vectors(self.initial_velocities, total_count, "velocity"),
        )

    @property
    def dimension(self) -> int:
        """Number of coordinate axes in the configured arena."""
        return len(self.arena_sizes)

    @property
    def particle_count(self) -> int:
        """Total number of configured particles."""
        return sum(item.count for item in self.particle_types)

    def build_simulation(self) -> Simulation:
        """Create particles and a physics simulation from these settings."""
        rng = random.Random(self.random_seed)
        types = [item for item in self.particle_types for _ in range(item.count)]
        positions = self.initial_positions or self._generate_positions(types, rng)
        velocities = self.initial_velocities or tuple(
            self._random_velocity(rng) for _ in types
        )
        particles = [
            Particle(
                position=positions[index],
                velocity=velocities[index],
                mass=particle_type.mass,
                radius=particle_type.radius,
                energy_well_depth=particle_type.energy_well_depth,
                species=particle_type.species,
            )
            for index, particle_type in enumerate(types)
        ]
        for index, particle in enumerate(particles):
            for other_index in range(index + 1, len(particles)):
                other = particles[other_index]
                if self._distance_squared(particle.position, other.position) < (
                    particle.radius + other.radius
                ) ** 2:
                    raise ValueError("Initial particle positions cannot overlap")

        piston = None
        if self.piston is not None:
            piston_axis = 0 if self.dimension == 1 else 1
            piston = Piston(
                arena_length=self.arena_sizes[piston_axis],
                current_level=self.piston.current_level,
                target_level=self.piston.target_level,
                speed=self.piston.speed,
            )
        thermostat = WallThermostat(
            enabled=self.thermostat.enabled,
            delta_ke_joules=self.thermostat.delta_ke_joules,
            damp_factor=self.thermostat.damp_factor,
        )
        simulation = Simulation(
            particles,
            self.arena_sizes,
            boundary_mode=self.boundary_mode,
            divider_half_width=self.divider_half_width,
            hole_diameter=self.hole_diameter,
            hole_open=self.hole_open,
            interaction_radius_multiplier=self.interaction_radius_multiplier,
            wall_well_width=self.wall_well_width,
            wall_well_depth=self.wall_well_depth,
            heat_reservoir_temperature=self.heat_reservoir_temperature,
            reaction_rules=self.reaction_rules,
            piston=piston,
            thermostat=thermostat,
        )
        if piston is not None and self.piston is not None:
            if self.piston.mode is PistonMode.ISOTHERMAL:
                simulation.set_piston_mode(self.piston.mode)
        return simulation

    def _validate_initial_vectors(
        self,
        values: tuple[tuple[float, ...], ...] | None,
        count: int,
        label: str,
    ) -> tuple[tuple[float, ...], ...] | None:
        if values is None:
            return None
        vectors = tuple(tuple(float(component) for component in vector) for vector in values)
        if len(vectors) != count:
            raise ValueError(f"Initial {label}s must contain one vector per particle")
        for vector in vectors:
            if len(vector) != self.dimension or any(not math.isfinite(value) for value in vector):
                raise ValueError(f"Each initial {label} must have {self.dimension} finite components")
        return vectors

    def _random_velocity(self, rng: random.Random) -> tuple[float, ...]:
        if self.initial_speed == 0.0:
            return (0.0,) * self.dimension
        components = [rng.gauss(0.0, 1.0) for _ in range(self.dimension)]
        norm = math.sqrt(sum(component * component for component in components))
        return tuple(self.initial_speed * component / norm for component in components)

    def _generate_positions(
        self,
        particle_types: list[ParticleTypeSettings],
        rng: random.Random,
    ) -> tuple[tuple[float, ...], ...]:
        positions: list[tuple[float, ...]] = []
        for particle_type in particle_types:
            for _ in range(500):
                candidate = self._random_position(particle_type.radius, rng)
                if all(
                    self._distance_squared(candidate, other)
                    >= (particle_type.radius + other_type.radius) ** 2
                    for other, other_type in zip(positions, particle_types[: len(positions)])
                ):
                    positions.append(candidate)
                    break
            else:
                raise ValueError(
                    "Could not place all particles without overlap; increase the arena "
                    "dimensions or reduce particle counts/radii"
                )
        return tuple(positions)

    def _random_position(self, radius: float, rng: random.Random) -> tuple[float, ...]:
        lower = [0.0 if self.boundary_mode == "periodic" else radius] * self.dimension
        upper = [
            size if self.boundary_mode == "periodic" else size - radius
            for size in self.arena_sizes
        ]
        if self.piston is not None:
            axis = 0 if self.dimension == 1 else 1
            piston_position = (1.0 - self.piston.current_level) * self.arena_sizes[axis]
            upper[axis] = min(upper[axis], piston_position - radius)

        if self.boundary_mode == "divided":
            center = self.arena_sizes[0] / 2.0
            left_edge = center - self.divider_half_width - radius
            right_edge = center + self.divider_half_width + radius
            intervals = []
            if left_edge >= lower[0]:
                intervals.append((lower[0], left_edge))
            if upper[0] >= right_edge:
                intervals.append((right_edge, upper[0]))
            widths = [end - start for start, end in intervals]
            total_width = sum(widths)
            if total_width <= 0.0:
                raise ValueError("Arena is too narrow for a particle beside the divider")
            selection = rng.random() * total_width
            for (start, end), width in zip(intervals, widths):
                if selection <= width:
                    lower[0], upper[0] = start, end
                    break
                selection -= width

        if any(end < start for start, end in zip(lower, upper)):
            raise ValueError("Arena is too small for a configured particle")
        return tuple(rng.uniform(start, end) for start, end in zip(lower, upper))

    def _distance_squared(
        self,
        first: tuple[float, ...],
        second: tuple[float, ...],
    ) -> float:
        deltas = [abs(a - b) for a, b in zip(first, second)]
        if self.boundary_mode == "periodic":
            deltas = [min(delta, size - delta) for delta, size in zip(deltas, self.arena_sizes)]
        return sum(delta * delta for delta in deltas)
