import math
import unittest

from boltzmann3d.physics import ParticleTypeSettings, SimulationSettings


class SimulationSettingsTests(unittest.TestCase):
    def test_default_settings_build_two_particles_in_a_two_dimensional_arena(self) -> None:
        settings = SimulationSettings()

        simulation = settings.build_simulation()

        self.assertEqual(settings.dimension, 2)
        self.assertEqual(settings.particle_count, 2)
        self.assertEqual(simulation.arena_sizes, (40.0, 40.0))
        self.assertEqual([particle.species for particle in simulation.particles], ["red", "red"])

    def test_multiple_particle_types_and_explicit_initial_state_are_preserved(self) -> None:
        settings = SimulationSettings(
            arena_sizes=(30.0, 30.0),
            particle_types=(
                ParticleTypeSettings("red", count=2, mass=1.0, radius=0.5),
                ParticleTypeSettings("blue", count=1, mass=2.0, radius=0.75),
            ),
            initial_positions=((4.0, 4.0), (8.0, 8.0), (20.0, 20.0)),
            initial_velocities=((1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)),
        )

        simulation = settings.build_simulation()

        self.assertEqual([particle.species for particle in simulation.particles], [
            "red", "red", "blue"
        ])
        self.assertEqual([particle.mass for particle in simulation.particles], [1.0, 1.0, 2.0])
        self.assertEqual([particle.radius for particle in simulation.particles], [0.5, 0.5, 0.75])
        self.assertEqual(
            tuple(particle.position for particle in simulation.particles),
            settings.initial_positions,
        )
        self.assertEqual(
            tuple(particle.velocity for particle in simulation.particles),
            settings.initial_velocities,
        )

    def test_generated_initial_conditions_are_repeatable_and_nonoverlapping(self) -> None:
        settings = SimulationSettings(
            arena_sizes=(30.0, 30.0),
            particle_types=(ParticleTypeSettings("red", count=12, radius=0.5),),
            initial_speed=2.5,
            random_seed=781,
        )

        first = settings.build_simulation()
        second = settings.build_simulation()

        first_states = tuple(
            (particle.position, particle.velocity) for particle in first.particles
        )
        second_states = tuple(
            (particle.position, particle.velocity) for particle in second.particles
        )
        self.assertEqual(first_states, second_states)
        for particle in first.particles:
            self.assertAlmostEqual(
                math.sqrt(sum(component * component for component in particle.velocity)),
                settings.initial_speed,
            )
        for index, particle in enumerate(first.particles):
            for other in first.particles[index + 1 :]:
                self.assertGreaterEqual(
                    math.dist(particle.position, other.position),
                    particle.radius + other.radius,
                )


if __name__ == "__main__":
    unittest.main()
