"""Simulation-level measured thermodynamic values and predictions."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations, product
import math
from typing import TYPE_CHECKING

from .particle import Particle
from .thermodynamics import (
    BOLTZMANN_CONSTANT_JOULES_PER_KELVIN,
    predict_average_collision_rate,
    predict_collision_rate_for_type,
    predict_pressure,
)

if TYPE_CHECKING:
    from .simulation import Simulation


ATOMIC_MASS_UNIT_KILOGRAMS = 1.660538782e-27


@dataclass(frozen=True)
class ParticleTypeStatistics:
    """Count and predicted collision rate for one simulated particle type."""

    species: str
    mass_amu: float
    radius: float
    count: int
    predicted_collision_rate_per_particle: float


@dataclass(frozen=True)
class SimulationStatistics:
    """Thermodynamic values derived from current state and collision history."""

    temperature_kelvin: float
    particle_types: tuple[ParticleTypeStatistics, ...]
    average_collision_rate_per_particle: float
    measured_collision_rate_per_particle: float
    average_time_since_particle_collision: float
    predicted_pressure: float
    measured_pressure: float
    real_gas_corrections: bool


@dataclass(frozen=True)
class RadialDistributionStatistics:
    """Finite-box-normalized pair-distance distribution."""

    bin_centers: tuple[float, ...]
    values: tuple[float, ...]
    weighted_pair_counts: tuple[float, ...]
    maximum_radius: float


def calculate_simulation_statistics(
    simulation: "Simulation",
    *,
    real_gas_corrections: bool = False,
) -> SimulationStatistics:
    """Calculate temperature, measured pressure, and Java-style predictions.

    Particle mass is interpreted as amu, particle velocity as m/s, and
    particle radius and arena dimensions as meters. Particle types are grouped
    by species, mass, and radius so distinct physical types remain separate.
    """
    dimension = len(simulation.arena_sizes)
    grouped: dict[tuple[str, float, float], list[Particle]] = {}
    total_kinetic_energy_joules = 0.0
    for particle in simulation.particles:
        key = (particle.species, particle.mass, particle.radius)
        grouped.setdefault(key, []).append(particle)
        mass_kg = particle.mass * ATOMIC_MASS_UNIT_KILOGRAMS
        speed_squared = sum(component * component for component in particle.velocity)
        total_kinetic_energy_joules += 0.5 * mass_kg * speed_squared

    total_particle_count = len(simulation.particles)
    if total_particle_count == 0:
        temperature_kelvin = 0.0
    else:
        temperature_kelvin = (
            2.0
            * total_kinetic_energy_joules
            / (
                total_particle_count
                * dimension
                * BOLTZMANN_CONSTANT_JOULES_PER_KELVIN
            )
        )

    type_keys = tuple(grouped)
    type_radii = tuple(key[2] for key in type_keys)
    type_masses_kg = tuple(
        key[1] * ATOMIC_MASS_UNIT_KILOGRAMS for key in type_keys
    )
    type_counts = tuple(len(grouped[key]) for key in type_keys)
    periodic = simulation.boundary_mode == "periodic"
    solid_divider = (
        simulation.boundary_mode == "divided"
        and simulation.hole_diameter is None
    )
    divider_radius = simulation.divider_half_width

    type_statistics = tuple(
        ParticleTypeStatistics(
            species=species,
            mass_amu=mass_amu,
            radius=radius,
            count=type_counts[index],
            predicted_collision_rate_per_particle=predict_collision_rate_for_type(
                index,
                type_radii,
                type_masses_kg,
                type_counts,
                temperature_kelvin,
                simulation.arena_sizes,
                periodic=periodic,
                divided=solid_divider,
                real_gas_corrections=real_gas_corrections,
                divider_radius=divider_radius,
            ),
        )
        for index, (species, mass_amu, radius) in enumerate(type_keys)
    )
    selected_type_indices = tuple(range(len(type_keys)))

    return SimulationStatistics(
        temperature_kelvin=temperature_kelvin,
        particle_types=type_statistics,
        average_collision_rate_per_particle=predict_average_collision_rate(
            selected_type_indices,
            type_radii,
            type_masses_kg,
            type_counts,
            temperature_kelvin,
            simulation.arena_sizes,
            periodic=periodic,
            divided=solid_divider,
            real_gas_corrections=real_gas_corrections,
            divider_radius=divider_radius,
        ),
        measured_collision_rate_per_particle=(
            simulation.measured_collision_rate_per_particle
        ),
        average_time_since_particle_collision=(
            simulation.average_time_since_particle_collision
        ),
        predicted_pressure=predict_pressure(
            selected_type_indices,
            type_radii,
            type_counts,
            temperature_kelvin,
            simulation.arena_sizes,
            periodic=periodic,
            divided=solid_divider,
            real_gas_corrections=real_gas_corrections,
            divider_radius=divider_radius,
        ),
        measured_pressure=simulation.measured_pressure,
        real_gas_corrections=real_gas_corrections,
    )


@lru_cache(maxsize=32)
def _ideal_pair_distance_probabilities(
    arena_sizes: tuple[float, ...], periodic: bool, bin_count: int
) -> tuple[float, ...]:
    """Estimate ideal pair-distance bin probabilities for a finite box."""
    limits = tuple(size / 2.0 if periodic else size for size in arena_sizes)
    maximum_radius = math.sqrt(sum(limit * limit for limit in limits))
    if maximum_radius <= 0.0:
        return tuple(0.0 for _ in range(bin_count))

    subdivisions = 48
    axes: list[tuple[tuple[float, float], ...]] = []
    for size, limit in zip(arena_sizes, limits):
        step = limit / subdivisions
        samples = []
        for index in range(subdivisions):
            difference = (index + 0.5) * step
            density = (
                2.0 / size
                if periodic
                else 2.0 * (1.0 - difference / size) / size
            )
            samples.append((difference, density * step))
        axes.append(tuple(samples))

    probabilities = [0.0] * bin_count
    for differences in product(*axes):
        distance = math.sqrt(sum(value * value for value, _ in differences))
        bin_index = min(
            bin_count - 1,
            int(distance / maximum_radius * bin_count),
        )
        probability = math.prod(weight for _, weight in differences)
        probabilities[bin_index] += probability
    total_probability = sum(probabilities)
    if total_probability <= 0.0:
        return tuple(0.0 for _ in range(bin_count))
    return tuple(value / total_probability for value in probabilities)


def calculate_radial_distribution(
    simulation: "Simulation",
    *,
    species: str | None = None,
    bins: int = 20,
    distance_samples: tuple[float, ...] | list[float] | None = None,
    sample_weights: tuple[float, ...] | list[float] | None = None,
) -> RadialDistributionStatistics:
    """Return pair-distance g(r), corrected for finite rectangular geometry.

    By default, every unordered pair in the selected species subset contributes
    one current sample. ``distance_samples`` and ``sample_weights`` let the UI
    reuse this normalization for elapsed-time-weighted cumulative samples.
    Periodic distances use the minimum-image convention.
    """
    if bins < 1:
        raise ValueError("bins must be positive")
    selected = [
        particle
        for particle in simulation.particles
        if species is None or particle.species == species
    ]
    periodic = simulation.boundary_mode == "periodic"
    limits = tuple(
        size / 2.0 if periodic else size for size in simulation.arena_sizes
    )
    maximum_radius = math.sqrt(sum(limit * limit for limit in limits))
    if distance_samples is None:
        distances = []
        for first, second in combinations(selected, 2):
            squared_distance = 0.0
            for axis, size in enumerate(simulation.arena_sizes):
                delta = abs(first.position[axis] - second.position[axis])
                if periodic:
                    delta = min(delta, size - delta)
                squared_distance += delta * delta
            distances.append(math.sqrt(squared_distance))
    else:
        distances = list(distance_samples)
    weights = [1.0] * len(distances) if sample_weights is None else list(sample_weights)
    if len(weights) != len(distances):
        raise ValueError("sample_weights must match distance_samples")
    if any(weight < 0.0 for weight in weights):
        raise ValueError("sample weights cannot be negative")

    if maximum_radius <= 0.0:
        return RadialDistributionStatistics((), (), (), maximum_radius)
    width = maximum_radius / bins
    weighted_counts = [0.0] * bins
    for distance, weight in zip(distances, weights):
        if distance < 0.0:
            raise ValueError("pair distances cannot be negative")
        index = min(bins - 1, int(distance / width))
        weighted_counts[index] += weight

    total_pair_weight = sum(weights)
    ideal_probabilities = _ideal_pair_distance_probabilities(
        tuple(simulation.arena_sizes), periodic, bins
    )
    values = tuple(
        observed / (total_pair_weight * expected)
        if total_pair_weight > 0.0 and expected > 0.0
        else 0.0
        for observed, expected in zip(weighted_counts, ideal_probabilities)
    )
    centers = tuple((index + 0.5) * width for index in range(bins))
    return RadialDistributionStatistics(
        centers,
        values,
        tuple(weighted_counts),
        maximum_radius,
    )
