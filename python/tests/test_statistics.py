import unittest

from boltzmann3d.physics import Particle, Simulation, calculate_simulation_statistics
from boltzmann3d.physics.simulation import ATOMIC_MASS_UNIT_KILOGRAMS


class MeasuredWallPressureTests(unittest.TestCase):
    def test_one_dimensional_cumulative_pressure_averages_both_walls(self) -> None:
        particle = Particle(position=(5.0,), velocity=(-2.0,), mass=1.0, radius=1.0)
        simulation = Simulation([particle], (10.0,))

        simulation.advance_to(4.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertAlmostEqual(
            statistics.measured_wall_pressure,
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
            statistics.measured_wall_pressure,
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
            statistics.measured_wall_pressure,
            ATOMIC_MASS_UNIT_KILOGRAMS / (36.0 * 28.0),
        )

    def test_periodic_simulation_has_no_wall_pressure(self) -> None:
        particle = Particle(position=(5.0,), velocity=(1.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,), boundary_mode="periodic")

        simulation.advance_to(2.0)

        statistics = calculate_simulation_statistics(simulation)
        self.assertIsNone(statistics.measured_wall_pressure)


if __name__ == "__main__":
    unittest.main()
