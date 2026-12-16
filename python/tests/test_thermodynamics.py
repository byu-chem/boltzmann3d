import math
import unittest

from boltzmann3d.physics import (
    BOLTZMANN_CONSTANT_JOULES_PER_KELVIN,
    kinetic_energy_probability_density,
)


class KineticEnergyDistributionTests(unittest.TestCase):
    def test_two_dimensional_distribution_matches_java_exponential_form(self) -> None:
        temperature = 300.0
        thermal_energy = BOLTZMANN_CONSTANT_JOULES_PER_KELVIN * temperature

        self.assertAlmostEqual(
            kinetic_energy_probability_density(thermal_energy, temperature, 2),
            math.exp(-1.0) / thermal_energy,
        )

    def test_three_dimensional_distribution_is_normalized_gamma_density(self) -> None:
        temperature = 300.0
        thermal_energy = BOLTZMANN_CONSTANT_JOULES_PER_KELVIN * temperature
        energy = thermal_energy
        expected = (
            math.sqrt(energy)
            * math.exp(-energy / thermal_energy)
            / (math.gamma(1.5) * thermal_energy**1.5)
        )

        self.assertAlmostEqual(
            kinetic_energy_probability_density(energy, temperature, 3), expected
        )

    def test_distribution_is_zero_at_zero_energy_or_temperature(self) -> None:
        self.assertEqual(kinetic_energy_probability_density(0.0, 300.0, 3), 0.0)
        self.assertEqual(kinetic_energy_probability_density(1.0, 0.0, 3), 0.0)

    def test_distribution_rejects_unsupported_dimension(self) -> None:
        with self.assertRaises(ValueError):
            kinetic_energy_probability_density(1.0, 300.0, 4)


if __name__ == "__main__":
    unittest.main()
