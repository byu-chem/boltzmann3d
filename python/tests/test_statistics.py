import unittest

from boltzmann3d.physics import (
    Particle,
    Simulation,
    calculate_radial_distribution,
    calculate_simulation_statistics,
)
from boltzmann3d.physics.simulation import ATOMIC_MASS_UNIT_KILOGRAMS


class MeasuredStatisticsTests(unittest.TestCase):
    def test_one_dimensional_cumulative_pressure_averages_both_walls(self) -> None:
        particle = Particle(position=(5.0,), velocity=(-2.0,), mass=1.0, radius=1.0)
        simulation = Simulation([particle], (10.0,))

        simulation.advance_to(4.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_pressure,
            0.5 * ATOMIC_MASS_UNIT_KILOGRAMS,
        )

    def test_two_dimensional_pressure_uses_effective_wall_height(self) -> None:
        particle = Particle(
            position=(5.0, 10.0), velocity=(-2.0, 0.0), mass=1.0, radius=1.0
        )
        simulation = Simulation([particle], (10.0, 20.0))

        simulation.advance_to(4.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_pressure,
            ATOMIC_MASS_UNIT_KILOGRAMS / 36.0,
        )

    def test_three_dimensional_pressure_uses_effective_wall_area(self) -> None:
        particle = Particle(
            position=(5.0, 10.0, 15.0),
            velocity=(-2.0, 0.0, 0.0),
            mass=1.0,
            radius=1.0,
        )
        simulation = Simulation([particle], (10.0, 20.0, 30.0))

        simulation.advance_to(4.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_pressure,
            ATOMIC_MASS_UNIT_KILOGRAMS / (36.0 * 28.0),
        )

    def test_measured_collision_rate_counts_both_particles_in_each_pair_event(self) -> None:
        first = Particle(position=(2.0,), velocity=(1.0,), radius=1.0)
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([first, second], (20.0,))

        events = simulation.advance_to(4.0)

        self.assertEqual([event.kind for event in events], ["particle"])
        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(statistics.measured_collision_rate_per_particle, 0.25)

    def test_time_since_collision_resets_for_both_particles_after_pair_event(self) -> None:
        first = Particle(position=(2.0,), velocity=(1.0,), radius=1.0)
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([first, second], (20.0,))

        simulation.advance_to(4.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertEqual(simulation.particle_times_since_collision, (2.0, 2.0))
        self.assertEqual(statistics.average_time_since_particle_collision, 2.0)

    def test_radial_distribution_uses_periodic_minimum_image_distance(self) -> None:
        first = Particle(position=(0.5, 5.0), velocity=(0.0, 0.0), radius=0.1)
        second = Particle(position=(9.5, 5.0), velocity=(0.0, 0.0), radius=0.1)
        simulation = Simulation([first, second], (10.0, 10.0), boundary_mode="periodic")

        distribution = calculate_radial_distribution(simulation, bins=10)

        self.assertAlmostEqual(distribution.maximum_radius, 10.0 / (2.0 ** 0.5))
        self.assertEqual(sum(distribution.weighted_pair_counts), 1.0)
        occupied_bin = distribution.weighted_pair_counts.index(1.0)
        self.assertGreater(distribution.bin_centers[occupied_bin], 0.5)
        self.assertLess(distribution.bin_centers[occupied_bin], 1.5)
        self.assertGreater(distribution.values[occupied_bin], 0.0)

    def test_radial_distribution_normalizes_weighted_samples_to_ideal_box_geometry(self) -> None:
        first = Particle(position=(1.0, 1.0), velocity=(0.0, 0.0), radius=0.1)
        second = Particle(position=(3.0, 1.0), velocity=(0.0, 0.0), radius=0.1)
        simulation = Simulation([first, second], (10.0, 10.0))

        current = calculate_radial_distribution(simulation, bins=12)
        sampled = calculate_radial_distribution(
            simulation,
            bins=12,
            distance_samples=(2.0, 2.0),
            sample_weights=(0.5, 1.5),
        )

        self.assertEqual(sum(sampled.weighted_pair_counts), 2.0)
        self.assertEqual(current.values, sampled.values)
        self.assertAlmostEqual(sum(current.weighted_pair_counts), 1.0)

    def test_periodic_pressure_includes_initial_kinetic_contribution(self) -> None:
        particle = Particle(position=(5.0,), velocity=(2.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,), boundary_mode="periodic")

        simulation.advance_to(2.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_pressure,
            4.0 * ATOMIC_MASS_UNIT_KILOGRAMS / 10.0,
        )

    def test_periodic_pressure_includes_virial_pair_collision_term(self) -> None:
        first = Particle(position=(2.0,), velocity=(-1.0,), radius=1.0)
        second = Particle(position=(8.0,), velocity=(1.0,), radius=1.0)
        simulation = Simulation(
            [first, second], (10.0,), boundary_mode="periodic"
        )

        events = simulation.advance_to(3.0)

        self.assertEqual([event.kind for event in events], ["particle"])
        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_pressure,
            (2.0 + 4.0 / 3.0) * ATOMIC_MASS_UNIT_KILOGRAMS / 10.0,
        )


if __name__ == "__main__":
    unittest.main()
