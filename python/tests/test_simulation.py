import math
import unittest

from boltzmann3d.physics import Particle, Piston, PistonMode, ReactionRule, Simulation


class SimulationEventLoopTests(unittest.TestCase):
    def assert_events_match_with_tolerance(
        self, actual, expected, *, places: int = 12
    ) -> None:
        if expected is None:
            self.assertIsNone(actual)
            return
        self.assertIsNotNone(actual)
        self.assertEqual(actual.kind, expected.kind)
        self.assertEqual(actual.particle_indices, expected.particle_indices)
        self.assertEqual(actual.axis, expected.axis)
        self.assertEqual(actual.image_offset, expected.image_offset)
        self.assertEqual(actual.wrapped_coordinate, expected.wrapped_coordinate)
        self.assertEqual(actual.side, expected.side)
        self.assertEqual(actual.obstacle_position, expected.obstacle_position)
        self.assertAlmostEqual(actual.time, expected.time, places=places)

    def test_multi_particle_piston_target_change_matches_java_advance_loop(self) -> None:
        first = Particle(position=(10.0,), velocity=(4.0,), radius=1.0)
        second = Particle(position=(24.0,), velocity=(0.0,), radius=1.0)
        piston = Piston(arena_length=50.0, speed=1.0)
        simulation = Simulation([first, second], (50.0,), piston=piston)

        simulation.set_piston_target_level(
            0.4, speed=1.0, mode=PistonMode.ADIABATIC
        )
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        first_events = simulation.advance_to(4.0)
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

        self.assertEqual(
            [(event.kind, event.time) for event in first_events],
            [("particle", 3.0)],
        )
        self.assertEqual(first.position, (22.0,))
        self.assertEqual(first.velocity, (0.0,))
        self.assertEqual(second.position, (28.0,))
        self.assertEqual(second.velocity, (4.0,))
        self.assertEqual(piston.position, 46.0)

        simulation.set_piston_target_level(
            0.5, speed=1.0, mode=PistonMode.ADIABATIC
        )
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        later_events = simulation.advance_to(15.0)

        self.assertEqual(
            [event.kind for event in later_events], ["piston", "particle", "wall"]
        )
        self.assertAlmostEqual(later_events[0].time, 7.4)
        self.assertAlmostEqual(later_events[1].time, 31.0 / 3.0)
        self.assertAlmostEqual(later_events[2].time, 83.0 / 6.0)
        self.assertAlmostEqual(first.position[0], 8.0)
        self.assertEqual(first.velocity, (6.0,))
        self.assertEqual(second.position, (24.0,))
        self.assertEqual(second.velocity, (0.0,))
        self.assertEqual(piston.position, 35.0)

    def test_isothermal_piston_and_thermostat_full_event_loop_match_java(self) -> None:
        atomic_mass_unit_kg = 1.660538782e-27
        epsilon = 1.0e-8
        piston_time = 14.0 / 3.0
        wall_time = 6.4
        for dimension in (1, 2, 3):
            with self.subTest(dimension=dimension):
                piston_axis = 0 if dimension == 1 else 1
                if dimension == 1:
                    position = (5.0,)
                    velocity = (1.0,)
                elif dimension == 2:
                    position = (5.0, 5.0)
                    velocity = (0.5, 1.0)
                else:
                    position = (5.0, 5.0, 5.0)
                    velocity = (0.5, 1.0, 0.25)
                particle = Particle(
                    position=position,
                    velocity=velocity,
                    mass=1.0,
                    radius=1.0,
                )
                piston = Piston(arena_length=20.0, speed=2.0)
                simulation = Simulation(
                    [particle], (20.0,) * dimension, piston=piston
                )
                simulation.set_piston_target_level(
                    0.5, speed=2.0, mode=PistonMode.ISOTHERMAL
                )
                thermostat = simulation.thermostat
                self.assertIsNotNone(thermostat)

                piston_event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    piston_event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(piston_event)
                self.assertEqual((piston_event.kind, piston_event.axis), ("piston", piston_axis))
                self.assertAlmostEqual(piston_event.time, piston_time, places=12)
                self.assertEqual(simulation.advance_to(piston_time - epsilon), ())
                self.assertAlmostEqual(particle.velocity[piston_axis], 1.0)
                piston_events = simulation.advance_to(piston_time + epsilon)
                self.assertEqual([event.kind for event in piston_events], ["piston"])
                self.assertAlmostEqual(piston_events[0].time, piston_time, places=12)
                self.assertAlmostEqual(particle.velocity[piston_axis], -5.0)
                self.assertAlmostEqual(
                    thermostat.delta_ke_joules,
                    12.0 * atomic_mass_unit_kg,
                    delta=12.0 * atomic_mass_unit_kg * 1.0e-12,
                )

                if dimension == 1:
                    piston_position = (29.0 / 3.0,)
                    piston_velocity = (-5.0,)
                elif dimension == 2:
                    piston_position = (22.0 / 3.0, 29.0 / 3.0)
                    piston_velocity = (0.5, -5.0)
                else:
                    piston_position = (22.0 / 3.0, 29.0 / 3.0, 37.0 / 6.0)
                    piston_velocity = (0.5, -5.0, 0.25)
                self.assert_vector_almost_equal(
                    particle.position,
                    tuple(p + v * epsilon for p, v in zip(piston_position, piston_velocity)),
                )

                wall_event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    wall_event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(wall_event)
                self.assertEqual((wall_event.kind, wall_event.axis), ("wall", piston_axis))
                self.assertAlmostEqual(wall_event.time, wall_time, places=12)
                self.assertEqual(simulation.advance_to(wall_time - epsilon), ())
                wall_events = simulation.advance_to(wall_time + epsilon)
                self.assertEqual([event.kind for event in wall_events], ["wall"])
                self.assertAlmostEqual(wall_events[0].time, wall_time, places=12)
                self.assertAlmostEqual(
                    particle.velocity[piston_axis], math.sqrt(12.5), places=12
                )
                self.assertAlmostEqual(
                    thermostat.delta_ke_joules,
                    5.75 * atomic_mass_unit_kg,
                    delta=5.75 * atomic_mass_unit_kg * 1.0e-12,
                )

                if dimension == 1:
                    wall_position = (1.0,)
                    wall_velocity = (math.sqrt(12.5),)
                elif dimension == 2:
                    wall_position = (8.2, 1.0)
                    wall_velocity = (0.5, math.sqrt(12.5))
                else:
                    wall_position = (8.2, 1.0, 6.6)
                    wall_velocity = (0.5, math.sqrt(12.5), 0.25)
                self.assert_vector_almost_equal(
                    particle.position,
                    tuple(p + v * epsilon for p, v in zip(wall_position, wall_velocity)),
                )

    def test_piston_wall_exact_tie_matches_java_event_order(self) -> None:
        particle = Particle(position=(5.0,), velocity=(1.0,), radius=1.0)
        piston = Piston(
            arena_length=20.0,
            current_level=0.5,
            target_level=0.5,
            speed=2.0,
        )
        simulation = Simulation([particle], (20.0,), piston=piston)
        simulation.set_piston_target_level(0.0, speed=2.0)

        event = simulation.next_event()

        self.assert_events_match_with_tolerance(
            event, simulation.next_event_bruteforce()
        )
        self.assertIsNotNone(event)
        self.assertEqual((event.kind, event.time, event.axis), ("wall", 14.0, 0))
        processed = simulation.advance_to(14.0)
        self.assertEqual([(item.kind, item.time) for item in processed], [("wall", 14.0)])
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        self.assertAlmostEqual(simulation.next_event().time, 32.0)

    def test_exact_piston_wall_tie_full_event_loop_matches_java_in_1d_2d_3d(self) -> None:
        epsilon = 1.0e-8
        for dimension in (1, 2, 3):
            with self.subTest(dimension=dimension):
                piston_axis = 0 if dimension == 1 else 1
                if dimension == 1:
                    position = (5.0,)
                    velocity = (1.0,)
                elif dimension == 2:
                    position = (5.0, 5.0)
                    velocity = (0.0, 1.0)
                else:
                    position = (5.0, 5.0, 5.0)
                    velocity = (0.0, 1.0, 0.0)
                particle = Particle(position=position, velocity=velocity, radius=1.0)
                piston = Piston(
                    arena_length=20.0,
                    current_level=0.5,
                    target_level=0.0,
                    speed=2.0,
                )
                simulation = Simulation(
                    [particle], (20.0,) * dimension, piston=piston
                )
                tie_event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    tie_event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(tie_event)
                self.assertEqual((tie_event.kind, tie_event.axis), ("wall", piston_axis))
                self.assertAlmostEqual(tie_event.time, 14.0, places=12)

                self.assertEqual(simulation.advance_to(14.0 - epsilon), ())
                self.assertAlmostEqual(particle.velocity[piston_axis], 1.0)
                events = simulation.advance_to(14.0 + epsilon)
                self.assertEqual(
                    [(event.kind, event.time) for event in events], [("wall", 14.0)]
                )
                self.assertAlmostEqual(particle.velocity[piston_axis], -1.0)
                self.assertAlmostEqual(particle.position[piston_axis], 19.0 - epsilon)

                next_wall = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    next_wall, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(next_wall)
                self.assertEqual((next_wall.kind, next_wall.axis), ("wall", piston_axis))
                self.assertAlmostEqual(next_wall.time, 32.0, places=12)
                self.assertEqual(simulation.advance_to(32.0 - epsilon), ())
                later_events = simulation.advance_to(32.0 + epsilon)
                self.assertEqual(
                    [(event.kind, event.time) for event in later_events], [("wall", 32.0)]
                )
                self.assertAlmostEqual(particle.velocity[piston_axis], 1.0)
                self.assertAlmostEqual(particle.position[piston_axis], 1.0 + epsilon)

    def test_simultaneous_two_and_three_dimensional_collisions_match_java_loop(self) -> None:
        for dimension in (2, 3):
            if dimension == 2:
                positions = ((2.0, 2.0), (7.0, 3.0), (2.0, 10.0), (7.0, 11.0))
                expected_y = (-math.sqrt(3.0) / 2.0, math.sqrt(3.0) / 2.0) * 2
                expected_x = (-0.5, 0.5) * 2
                collision_time = (5.0 - math.sqrt(3.0)) / 2.0
            else:
                positions = (
                    (2.0, 2.0, 2.0), (7.0, 3.0, 3.0),
                    (2.0, 10.0, 10.0), (7.0, 11.0, 11.0),
                )
                expected_y = (-math.sqrt(2.0) / 2.0, math.sqrt(2.0) / 2.0) * 2
                expected_x = (0.0,) * 4
                collision_time = (5.0 - math.sqrt(2.0)) / 2.0
            particles = [
                Particle(position=position, velocity=(1.0,) + (0.0,) * (dimension - 1))
                if index % 2 == 0
                else Particle(position=position, velocity=(-1.0,) + (0.0,) * (dimension - 1))
                for index, position in enumerate(positions)
            ]
            simulation = Simulation(particles, (20.0,) * dimension)

            early_events = simulation.advance_to(collision_time - 1.0e-8)
            self.assertEqual(early_events, ())
            self.assertEqual(
                [particle.velocity[0] for particle in particles],
                [1.0, -1.0, 1.0, -1.0],
            )
            events = simulation.advance_to(collision_time + 1.0e-8)

            self.assertEqual(
                [(event.kind, event.particle_indices) for event in events],
                [("particle", (0, 1)), ("particle", (2, 3))],
            )
            for event in events:
                self.assertAlmostEqual(event.time, collision_time, places=12)
            for index, particle in enumerate(particles):
                self.assertAlmostEqual(particle.velocity[0], expected_x[index], places=12)
                self.assertAlmostEqual(particle.velocity[1], expected_y[index], places=12)
                if dimension == 3:
                    self.assertAlmostEqual(particle.velocity[2], expected_y[index], places=12)

    def test_particle_collision_tied_with_divider_impact_matches_java_loop(self) -> None:
        scale = 1.0e-9
        epsilon = 1.0e-8
        divider_half_width = scale
        divider_center = 10.0 * scale
        radius = 0.5 * scale
        left_contact = divider_center - divider_half_width - radius
        start_x = 7.5 * scale
        x_speed = left_contact - start_x
        initial_gap = math.nextafter(2.0 * scale, -math.inf)
        approach_speed = math.nextafter(math.nextafter(scale, -math.inf), -math.inf)

        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                first = Particle(
                    position=(start_x, 4.0 * scale) + ((10.0 * scale,) if dimension == 3 else ()),
                    velocity=(x_speed, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=radius,
                )
                second = Particle(
                    position=(start_x, 4.0 * scale + initial_gap)
                    + ((10.0 * scale,) if dimension == 3 else ()),
                    velocity=(x_speed, -approach_speed)
                    + ((0.0,) if dimension == 3 else ()),
                    radius=radius,
                )
                simulation = Simulation(
                    [first, second],
                    (20.0 * scale,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=divider_half_width,
                )

                self.assertEqual(simulation.next_event().kind, "particle")
                before_tie = simulation.advance_to(1.0 - epsilon)
                self.assertEqual(before_tie, ())
                events = simulation.advance_to(1.0 + epsilon)
                self.assertEqual(
                    [(event.kind, event.particle_indices) for event in events],
                    [("particle", (0, 1)), ("divider", (0,)), ("divider", (1,))],
                )
                for event in events:
                    self.assertAlmostEqual(event.time, 1.0, places=12)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in first.velocity),
                    (-x_speed / scale, -approach_speed / scale)
                    + ((0.0,) if dimension == 3 else ()),
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in second.velocity),
                    (-x_speed / scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                )

    def test_three_particle_simultaneous_collision_matches_java_loop(self) -> None:
        epsilon = 1.0e-8
        particles = [
            Particle(position=(2.0,), velocity=(1.0,), radius=0.5),
            Particle(position=(4.0,), velocity=(0.0,), radius=0.5),
            Particle(position=(6.0,), velocity=(-1.0,), radius=0.5),
        ]
        simulation = Simulation(particles, (20.0,))

        before_triple = simulation.advance_to(1.0 - epsilon)
        self.assertEqual(before_triple, ())
        self.assertEqual([particle.velocity[0] for particle in particles], [1.0, 0.0, -1.0])
        events = simulation.advance_to(1.0 + epsilon)
        self.assertEqual(
            [(event.kind, event.particle_indices) for event in events],
            [("particle", (0, 1)), ("particle", (1, 2)), ("particle", (0, 1))],
        )
        self.assertTrue(all(event.time == 1.0 for event in events))
        self.assertEqual([particle.velocity[0] for particle in particles], [-1.0, 0.0, 1.0])
        self.assertAlmostEqual(particles[0].position[0], 3.0 - epsilon, places=12)
        self.assertAlmostEqual(particles[1].position[0], 4.0, places=12)
        self.assertAlmostEqual(particles[2].position[0], 5.0 + epsilon, places=12)

    def test_exact_particle_wall_tie_matches_java_event_order(self) -> None:
        first = Particle(position=(17.5,), velocity=(1.0,), radius=0.5)
        second = Particle(position=(14.5,), velocity=(2.0,), radius=0.5)
        simulation = Simulation([first, second], (20.0,))

        first_event = simulation.next_event()
        self.assertIsNotNone(first_event)
        self.assertEqual((first_event.kind, first_event.time), ("particle", 2.0))
        self.assertEqual(first_event.particle_indices, (0, 1))
        self.assert_events_match_with_tolerance(
            first_event, simulation.next_event_bruteforce()
        )

        early_events = simulation.advance_to(2.0 - 1.0e-8)
        self.assertEqual(early_events, ())
        self.assertEqual((first.velocity, second.velocity), ((1.0,), (2.0,)))
        events = simulation.advance_to(2.0 + 1.0e-8)

        self.assertEqual(
            [(event.kind, event.time, event.particle_indices) for event in events],
            [
                ("particle", 2.0, (0, 1)),
                ("wall", 2.0, (0,)),
                ("particle", 2.0, (0, 1)),
                ("wall", 2.0, (0,)),
            ],
        )
        self.assertEqual(first.velocity, (-1.0,))
        self.assertEqual(second.velocity, (-2.0,))
        self.assertAlmostEqual(first.position[0], 19.5 - 1.0e-8, places=12)
        self.assertAlmostEqual(second.position[0], 18.5 - 2.0e-8, places=12)

    def test_simultaneous_corner_wall_collisions_match_java_loop(self) -> None:
        epsilon = 1.0e-8
        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                particle = Particle(
                    position=(8.5,) * dimension,
                    velocity=(1.0,) * dimension,
                    radius=0.5,
                )
                simulation = Simulation([particle], (10.0,) * dimension)

                before_corner = simulation.advance_to(1.0 - epsilon)
                self.assertEqual(before_corner, ())
                self.assertEqual(particle.velocity, (1.0,) * dimension)

                corner_events = simulation.advance_to(1.0 + epsilon)
                self.assertEqual(
                    [(event.kind, event.time, event.axis) for event in corner_events],
                    [("wall", 1.0, axis) for axis in range(dimension)],
                )
                self.assertEqual(particle.velocity, (-1.0,) * dimension)
                for coordinate in particle.position:
                    self.assertAlmostEqual(coordinate, 9.5 - epsilon, places=12)

    def test_simulation_applies_reaction_rule_at_particle_collision(self) -> None:
        first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5)
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=0.5)
        simulation = Simulation(
            [first, second],
            (30.0,),
            reaction_rule=ReactionRule(1.0e-6, 0.25e-6),
        )

        events = simulation.advance_to(1.25)

        self.assertEqual([(event.kind, event.time) for event in events], [("particle", 1.25)])
        self.assertEqual((first.species, second.species), ("blue", "blue"))

    def test_forward_reaction_wall_bounces_and_reverse_reaction_match_java_loop(self) -> None:
        first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5)
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=0.5)
        simulation = Simulation(
            [first, second],
            (20.0,),
            reaction_rule=ReactionRule(1.0e-6, 0.25e-6),
        )

        forward_events = simulation.advance_to(1.25)

        self.assertEqual(
            [(event.kind, event.time) for event in forward_events],
            [("particle", 1.25)],
        )
        self.assertEqual((first.species, second.species), ("blue", "blue"))
        self.assertAlmostEqual(first.velocity[0], -0.802775637586342, places=12)
        self.assertAlmostEqual(second.velocity[0], 2.80277563758634, places=12)

        later_events = simulation.advance_to(12.0)

        self.assertEqual(
            [event.kind for event in later_events],
            ["wall", "wall", "particle"],
        )
        self.assertAlmostEqual(later_events[0].time, 5.799061947384371, places=12)
        self.assertAlmostEqual(later_events[1].time, 7.78980982256121, places=12)
        self.assertAlmostEqual(later_events[2].time, 11.234603532860817, places=12)
        self.assertEqual((first.species, second.species), ("red", "red"))
        self.assertEqual(first.velocity, (-3.0,))
        self.assertEqual(second.velocity, (1.0,))
        self.assertAlmostEqual(first.position[0], 0.9692070657216387, places=12)
        self.assertAlmostEqual(second.position[0], 5.0307929342783595, places=12)

    def test_simulation_collides_particles_with_different_physical_types(self) -> None:
        heavy = Particle(
            position=(2.0,), velocity=(3.0,), mass=2.0, radius=0.5, species="heavy"
        )
        large = Particle(
            position=(8.0,), velocity=(-1.0,), mass=1.0, radius=1.5, species="large"
        )
        simulation = Simulation([heavy, large], (20.0,))

        events = simulation.advance_to(1.0)

        self.assertEqual([(event.kind, event.time) for event in events], [("particle", 1.0)])
        self.assertAlmostEqual(heavy.velocity[0], 1.0 / 3.0)
        self.assertAlmostEqual(large.velocity[0], 13.0 / 3.0)
        self.assertAlmostEqual(
            heavy.mass * heavy.velocity[0] + large.mass * large.velocity[0], 5.0
        )

    def test_simulation_selects_reaction_relationship_by_particle_species(self) -> None:
        rules = (
            ReactionRule(1.1e-5, 2.0e-6, "A", "B"),
            ReactionRule(8.0e-6, 2.0e-6, "C", "D"),
        )
        c_first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5, species="C")
        c_second = Particle(position=(8.0,), velocity=(-3.0,), radius=0.5, species="C")
        c_simulation = Simulation([c_first, c_second], (20.0,), reaction_rules=rules)

        c_events = c_simulation.advance_to(1.0)

        self.assertEqual([event.kind for event in c_events], ["particle"])
        self.assertEqual((c_first.species, c_second.species), ("D", "D"))
        self.assertAlmostEqual(
            0.5 * c_first.mass * c_first.velocity[0] ** 2
            + 0.5 * c_second.mass * c_second.velocity[0] ** 2,
            3.0e-6
            * 1_000.0 / 6.02214179e23 / 1.660538782e-27,
        )

        a_first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5, species="A")
        a_second = Particle(position=(8.0,), velocity=(-3.0,), radius=0.5, species="A")
        a_simulation = Simulation([a_first, a_second], (20.0,), reaction_rules=rules)

        a_simulation.advance_to(1.0)

        self.assertEqual((a_first.species, a_second.species), ("A", "A"))

        d_first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5, species="D")
        d_second = Particle(position=(8.0,), velocity=(-3.0,), radius=0.5, species="D")
        d_simulation = Simulation([d_first, d_second], (20.0,), reaction_rules=rules)

        d_simulation.advance_to(1.0)

        self.assertEqual((d_first.species, d_second.species), ("C", "C"))

    def test_simulation_rejects_ambiguous_reaction_relationships(self) -> None:
        with self.assertRaisesRegex(ValueError, "only one reaction relationship"):
            Simulation(
                [],
                (20.0,),
                reaction_rules=(
                    ReactionRule(1.0e-6, 1.0e-6, "A", "B"),
                    ReactionRule(1.0e-6, 1.0e-6, "B", "C"),
                ),
            )

    def test_simulation_applies_reverse_reaction_at_particle_collision(self) -> None:
        first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5, species="blue")
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=0.5, species="blue")
        simulation = Simulation(
            [first, second],
            (30.0,),
            reaction_rule=ReactionRule(1.0e-6, 0.25e-6),
        )

        events = simulation.advance_to(1.25)

        self.assertEqual([(event.kind, event.time) for event in events], [("particle", 1.25)])
        self.assertEqual((first.species, second.species), ("red", "red"))
        self.assertAlmostEqual(first.velocity[0], -1.17944947189082)
        self.assertAlmostEqual(second.velocity[0], 3.17944947189082)

    def test_suppressed_reverse_reaction_only_performs_elastic_collision(self) -> None:
        first = Particle(position=(2.0,), velocity=(3.0,), radius=0.5, species="blue")
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=0.5, species="blue")
        simulation = Simulation(
            [first, second],
            (30.0,),
            reaction_rule=ReactionRule(1.0e-6, 0.25e-6, suppress_reverse=True),
        )

        events = simulation.advance_to(1.25)

        self.assertEqual([(event.kind, event.time) for event in events], [("particle", 1.25)])
        self.assertEqual((first.species, second.species), ("blue", "blue"))
        self.assertEqual((first.velocity, second.velocity), ((-1.0,), (3.0,)))

    def test_attractive_wall_well_entry_matches_java_velocity_change(self) -> None:
        particle = Particle(
            position=(4.0, 8.0), velocity=(1.5, -2.0), mass=2.0, radius=0.5
        )
        simulation = Simulation(
            [particle], (20.0, 20.0), wall_well_width=3.0, wall_well_depth=0.0001
        )

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        events = simulation.advance_to(2.5)
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

        self.assertEqual(
            [(event.kind, event.time) for event in events],
            [("wall_well_entry", 2.5)],
        )
        self.assertEqual(particle.position, (7.75, 3.0))
        expected_change = math.sqrt(
            2.0 * 0.0001 * (1_000.0 / 6.02214179e23 / 1.660538782e-27) / 2.0
        )
        self.assertAlmostEqual(particle.velocity[0], 1.5)
        self.assertAlmostEqual(particle.velocity[1], -2.0 - expected_change)

    def test_attractive_wall_well_exit_changes_only_y_velocity(self) -> None:
        particle = Particle(
            position=(4.0, 2.0, 5.0), velocity=(1.5, 2.0, -0.5), mass=1.0
        )
        simulation = Simulation(
            [particle], (20.0, 20.0, 20.0), wall_well_width=3.0, wall_well_depth=0.0001
        )

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        events = simulation.advance_to(0.5)

        self.assertEqual(
            [(event.kind, event.time) for event in events],
            [("wall_well_exit", 0.5)],
        )
        self.assertEqual(particle.position, (4.75, 3.0, 4.75))
        self.assertEqual(particle.velocity[0], 1.5)
        self.assertEqual(particle.velocity[2], -0.5)

    def test_attractive_wall_well_exit_matches_java_velocity_change(self) -> None:
        particle = Particle(
            position=(4.0, 2.0), velocity=(1.5, 2.0), mass=2.0, radius=0.5
        )
        simulation = Simulation(
            [particle], (20.0, 20.0), wall_well_width=3.0, wall_well_depth=0.0001
        )
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

        events = simulation.advance_to(0.5)

        self.assertEqual(
            [(event.kind, event.time) for event in events],
            [("wall_well_exit", 0.5)],
        )
        expected_change = math.sqrt(
            2.0 * 0.0001 * (1_000.0 / 6.02214179e23 / 1.660538782e-27) / 2.0
        )
        self.assertEqual(particle.position, (4.75, 3.0))
        self.assertAlmostEqual(particle.velocity[0], 1.5)
        self.assertAlmostEqual(particle.velocity[1], 2.0 - expected_change)
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        self.assertLess(particle.velocity[1], 2.0)

    def test_wall_well_and_heat_reservoir_full_event_loop_matches_java(self) -> None:
        java_reference = {
            2: {
                "entry_time": 2.5,
                "entry_vy": -12.0000000035011,
                "wall_time": 2.708333333273,
                "wall_vy": 15.794733196810,
                "exit_time": 2.866613942945,
                "exit_vy": 5.794733193309,
            },
            3: {
                "entry_time": 2.5,
                "entry_vy": -12.0000000035011,
                "wall_time": 2.708333333273,
                "wall_vy": 15.794733196810,
                "exit_time": 2.866613942945,
                "exit_vy": 5.794733193309,
            },
        }
        epsilon = 1.0e-8

        for dimension, reference in java_reference.items():
            with self.subTest(dimension=dimension):
                particle = Particle(
                    position=(5.0, 8.0) + ((10.0,) if dimension == 3 else ()),
                    velocity=(1.0, -2.0) + ((0.25,) if dimension == 3 else ()),
                    mass=2.0,
                    radius=0.5,
                )
                simulation = Simulation(
                    [particle],
                    (20.0,) * dimension,
                    wall_well_width=3.0,
                    wall_well_depth=0.0001,
                    heat_reservoir_temperature=315.0,
                )

                entry = simulation.next_event()
                self.assertIsNotNone(entry)
                self.assertEqual(entry.kind, "wall_well_entry")
                self.assertAlmostEqual(entry.time, reference["entry_time"], places=12)
                self.assertEqual(simulation.advance_to(entry.time - epsilon), ())
                self.assertEqual(
                    [event.kind for event in simulation.advance_to(entry.time + epsilon)],
                    ["wall_well_entry"],
                )
                self.assertAlmostEqual(particle.velocity[1], reference["entry_vy"], places=10)
                self.assertAlmostEqual(particle.position[1], 3.0 + reference["entry_vy"] * epsilon, places=10)

                wall = simulation.next_event()
                self.assertIsNotNone(wall)
                self.assertEqual(wall.kind, "wall")
                self.assertEqual(wall.axis, 1)
                self.assertAlmostEqual(wall.time, reference["wall_time"], places=10)
                self.assertEqual(simulation.advance_to(wall.time - epsilon), ())
                self.assertEqual(
                    [event.kind for event in simulation.advance_to(wall.time + epsilon)],
                    ["wall"],
                )
                self.assertAlmostEqual(particle.velocity[1], reference["wall_vy"], places=10)
                self.assertAlmostEqual(
                    particle.position[1], 0.5 + reference["wall_vy"] * epsilon, places=10
                )
                self.assertAlmostEqual(particle.velocity[0], 1.0)
                if dimension == 3:
                    self.assertAlmostEqual(particle.velocity[2], 0.25)

                exit_event = simulation.next_event()
                self.assertIsNotNone(exit_event)
                self.assertEqual(exit_event.kind, "wall_well_exit")
                self.assertAlmostEqual(exit_event.time, reference["exit_time"], places=10)
                self.assertEqual(simulation.advance_to(exit_event.time - epsilon), ())
                self.assertEqual(
                    [event.kind for event in simulation.advance_to(exit_event.time + epsilon)],
                    ["wall_well_exit"],
                )
                self.assertAlmostEqual(particle.velocity[1], reference["exit_vy"], places=10)
                self.assertAlmostEqual(
                    particle.position[1], 3.0 + reference["exit_vy"] * epsilon, places=10
                )
                self.assertAlmostEqual(
                    particle.position[0], 5.0 + reference["exit_time"] + epsilon, places=10
                )
                if dimension == 3:
                    self.assertAlmostEqual(
                        particle.position[2],
                        10.0 + 0.25 * (reference["exit_time"] + epsilon),
                        places=10,
                    )

    def test_attractive_wall_well_requires_matching_parameters(self) -> None:
        with self.assertRaises(ValueError):
            Simulation(
                [Particle(position=(1.0, 2.0), velocity=(0.0, 0.0))],
                (10.0, 10.0),
                wall_well_width=2.0,
            )

    def test_wall_heat_reservoir_matches_java_bounded_velocity_adjustment(self) -> None:
        particle = Particle(
            position=(5.0, 2.0), velocity=(3.0, -4.0), mass=2.0, radius=0.5
        )
        simulation = Simulation(
            [particle],
            (20.0, 20.0),
            wall_well_width=3.0,
            wall_well_depth=0.0001,
            heat_reservoir_temperature=315.0,
        )

        events = simulation.advance_to(0.375)

        self.assertEqual([(event.kind, event.time, event.axis) for event in events], [("wall", 0.375, 1)])
        expected_change = math.sqrt(0.1 * 0.5 * 2.0 * 4.0**2 * 2.0 / 2.0)
        self.assertAlmostEqual(particle.velocity[0], 3.0)
        self.assertAlmostEqual(particle.velocity[1], 4.0 + expected_change)

    def test_heat_reservoir_requires_a_wall_well(self) -> None:
        with self.assertRaises(ValueError):
            Simulation(
                [Particle(position=(2.0, 2.0), velocity=(0.0, 0.0))],
                (10.0, 10.0),
                heat_reservoir_temperature=315.0,
            )

    def test_next_event_selects_earliest_particle_or_wall_collision(self) -> None:
        wall_particle = Particle(position=(2.0,), velocity=(-1.0,), radius=1.0)
        collision_first = Particle(position=(3.0,), velocity=(1.0,), radius=1.0)
        collision_second = Particle(position=(8.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation(
            [wall_particle, collision_first, collision_second], (10.0,)
        )

        event = simulation.next_event()

        self.assertIsNotNone(event)
        self.assertEqual(event.kind, "wall")
        self.assertEqual(event.time, 1.0)
        self.assertEqual(event.particle_indices, (0,))
        self.assertEqual(event.axis, 0)
        self.assert_events_match_with_tolerance(event, simulation.next_event_bruteforce())
        self.assertEqual(wall_particle.position, (2.0,))

    def test_incremental_calendar_matches_bruteforce_through_collisions(self) -> None:
        particles = [
            Particle(position=(3.0,), velocity=(1.0,), radius=0.5),
            Particle(position=(8.0,), velocity=(-0.5,), radius=0.5),
            Particle(position=(14.0,), velocity=(0.2,), radius=0.5),
            Particle(position=(20.0,), velocity=(-0.8,), radius=0.5),
        ]
        simulation = Simulation(particles, (24.0,))
        processed_count = 0

        for _ in range(40):
            reference_event = simulation.next_event_bruteforce()
            calendar_event = simulation.next_event()
            self.assert_events_match_with_tolerance(calendar_event, reference_event)
            if calendar_event is None:
                break
            processed = simulation.advance_to(calendar_event.time)
            self.assertTrue(
                any(
                    event.kind == calendar_event.kind
                    and event.particle_indices == calendar_event.particle_indices
                    and abs(event.time - calendar_event.time) <= 1.0e-12
                    for event in processed
                ),
                msg=f"expected {calendar_event}, processed {processed}",
            )
            processed_count += len(processed)
            self.assert_events_match_with_tolerance(
                simulation.next_event(), simulation.next_event_bruteforce()
            )

        self.assertGreater(processed_count, 8)

    def test_advance_to_processes_multiple_successive_wall_bounces(self) -> None:
        particle = Particle(position=(5.0,), velocity=(2.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,))

        events = simulation.advance_to(7.0)

        self.assertEqual([(event.time, event.axis) for event in events], [(2.0, 0), (6.0, 0)])
        self.assertEqual(particle.position, (3.0,))
        self.assertEqual(particle.velocity, (2.0,))
        self.assertEqual(particle.time, 7.0)
        self.assertEqual(simulation.current_time, 7.0)

    def test_advance_to_processes_particle_collision_then_continues_motion(self) -> None:
        first = Particle(position=(2.0,), velocity=(1.0,), radius=1.0)
        second = Particle(position=(8.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([first, second], (20.0,))

        events = simulation.advance_to(3.0)

        self.assertEqual(len(events), 1)
        self.assertEqual((events[0].kind, events[0].time), ("particle", 2.0))
        self.assertEqual(first.position, (3.0,))
        self.assertEqual(second.position, (7.0,))
        self.assertEqual(first.velocity, (-1.0,))
        self.assertEqual(second.velocity, (1.0,))

    def test_advance_to_processes_wall_before_later_particle_collision(self) -> None:
        first = Particle(position=(2.0,), velocity=(-1.0,), radius=1.0)
        second = Particle(position=(6.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([first, second], (10.0,))

        events = simulation.advance_to(2.0)

        self.assertEqual(
            [(event.kind, event.time) for event in events],
            [("wall", 1.0), ("particle", 2.0)],
        )
        self.assertEqual(first.position, (2.0,))
        self.assertEqual(first.velocity, (-1.0,))
        self.assertEqual(second.position, (4.0,))
        self.assertEqual(second.velocity, (1.0,))

    def test_simulation_handles_2d_and_3d_events(self) -> None:
        two_d = Particle(position=(3.0, 4.0), velocity=(-2.0, 1.0), radius=1.0)
        three_d = Particle(
            position=(3.0, 4.0, 5.0), velocity=(-2.0, 1.0, 0.0), radius=1.0
        )
        two_d_simulation = Simulation([two_d], (10.0, 10.0))
        three_d_simulation = Simulation([three_d], (10.0, 10.0, 10.0))

        two_d_events = two_d_simulation.advance_to(1.5)
        three_d_events = three_d_simulation.advance_to(1.5)

        self.assertEqual([(event.time, event.axis) for event in two_d_events], [(1.0, 0)])
        self.assertEqual(two_d.position, (2.0, 5.5))
        self.assertEqual(two_d.velocity, (2.0, 1.0))
        self.assertEqual([(event.time, event.axis) for event in three_d_events], [(1.0, 0)])
        self.assertEqual(three_d.position, (2.0, 5.5, 5.0))
        self.assertEqual(three_d.velocity, (2.0, 1.0, 0.0))

    def test_simulation_advances_particles_without_any_events(self) -> None:
        particle = Particle(position=(5.0,), velocity=(0.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,))

        self.assertEqual(simulation.advance_to(4.0), ())
        self.assertEqual(particle.position, (5.0,))
        self.assertEqual(particle.time, 4.0)

    def test_simulation_aligns_particles_with_different_initial_times(self) -> None:
        earlier = Particle(position=(1.0,), velocity=(2.0,), time=0.0, radius=1.0)
        later = Particle(position=(8.0,), velocity=(0.0,), time=2.0, radius=1.0)

        simulation = Simulation([earlier, later], (10.0,))

        self.assertEqual(simulation.current_time, 2.0)
        self.assertEqual(earlier.position, (5.0,))
        self.assertEqual(earlier.time, 2.0)

    def test_simulation_rejects_advancing_backwards(self) -> None:
        simulation = Simulation(
            [Particle(position=(5.0,), velocity=(0.0,), radius=1.0)], (10.0,)
        )

        with self.assertRaises(ValueError):
            simulation.advance_to(-1.0)

    def test_simulation_requires_matching_arena_dimension(self) -> None:
        with self.assertRaises(ValueError):
            Simulation(
                [Particle(position=(5.0, 5.0), velocity=(0.0, 0.0), radius=1.0)],
                (10.0,),
            )

    def test_periodic_particle_wraps_from_right_edge_and_keeps_velocity(self) -> None:
        particle = Particle(position=(9.0,), velocity=(2.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,), boundary_mode="periodic")

        events = simulation.advance_to(1.0)

        self.assertEqual([(event.kind, event.time) for event in events], [("wrap", 0.5)])
        self.assertEqual(particle.position, (1.0,))
        self.assertEqual(particle.velocity, (2.0,))
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

    def test_periodic_particle_wraps_from_left_edge_and_keeps_velocity(self) -> None:
        particle = Particle(position=(1.0,), velocity=(-2.0,), radius=1.0)
        simulation = Simulation([particle], (10.0,), boundary_mode="periodic")

        events = simulation.advance_to(1.0)

        self.assertEqual([(event.kind, event.time) for event in events], [("wrap", 0.5)])
        self.assertEqual(particle.position, (9.0,))
        self.assertEqual(particle.velocity, (-2.0,))

    def test_periodic_particles_collide_across_an_arena_edge(self) -> None:
        first = Particle(position=(1.5,), velocity=(-1.0,), radius=1.0)
        second = Particle(position=(8.5,), velocity=(1.0,), radius=1.0)
        simulation = Simulation(
            [first, second], (10.0,), boundary_mode="periodic"
        )

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        events = simulation.advance_to(1.0)

        self.assertEqual(len(events), 1)
        self.assertEqual((events[0].kind, events[0].time), ("particle", 0.5))
        self.assertEqual(events[0].image_offset, (-10.0,))
        self.assertEqual(first.position, (1.5,))
        self.assertEqual(second.position, (8.5,))
        self.assertEqual(first.velocity, (1.0,))
        self.assertEqual(second.velocity, (-1.0,))
        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

    def test_periodic_image_collisions_work_in_two_and_three_dimensions(self) -> None:
        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                first = Particle(
                    position=(2.0,) + (5.0,) * (dimension - 1),
                    velocity=(-1.0,) + (0.0,) * (dimension - 1),
                    radius=1.0,
                )
                second = Particle(
                    position=(9.5,) + (5.0,) * (dimension - 1),
                    velocity=(1.0,) + (0.0,) * (dimension - 1),
                    radius=1.0,
                )
                simulation = Simulation(
                    [first, second],
                    (10.0,) * dimension,
                    boundary_mode="periodic",
                )

                events = simulation.advance_to(0.25)

                self.assertEqual(len(events), 1)
                self.assertEqual(events[0].kind, "particle")
                self.assertEqual(events[0].time, 0.25)
                self.assertEqual(events[0].image_offset, (-10.0,) + (0.0,) * (dimension - 1))
                self.assertEqual(first.velocity, (1.0,) + (0.0,) * (dimension - 1))
                self.assertEqual(second.velocity, (-1.0,) + (0.0,) * (dimension - 1))

    def test_periodic_wrap_reschedules_collision_to_match_java_loop(self) -> None:
        first = Particle(position=(18.0,), velocity=(1.0,), radius=1.0)
        second = Particle(position=(5.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([first, second], (20.0,), boundary_mode="periodic")

        initial_event = simulation.next_event()
        self.assertIsNotNone(initial_event)
        self.assertEqual((initial_event.kind, initial_event.time), ("wrap", 2.0))
        self.assertEqual(initial_event.particle_indices, (0,))
        self.assert_events_match_with_tolerance(
            initial_event, simulation.next_event_bruteforce()
        )

        early_wrap_events = simulation.advance_to(2.0 - 1.0e-8)
        self.assertEqual(early_wrap_events, ())
        self.assertEqual(first.velocity, (1.0,))
        wrap_events = simulation.advance_to(2.0 + 1.0e-8)
        self.assertEqual(
            [(event.kind, event.time, event.particle_indices) for event in wrap_events],
            [("wrap", 2.0, (0,))],
        )
        self.assertAlmostEqual(first.position[0], 1.0e-8, places=12)
        self.assertEqual(first.velocity, (1.0,))
        rescheduled = simulation.next_event()
        self.assertIsNotNone(rescheduled)
        self.assertEqual((rescheduled.kind, rescheduled.time), ("particle", 2.5))
        self.assert_events_match_with_tolerance(
            rescheduled, simulation.next_event_bruteforce()
        )

        before_collision_events = simulation.advance_to(2.5 - 1.0e-8)
        self.assertEqual(before_collision_events, ())
        self.assertEqual((first.velocity, second.velocity), ((1.0,), (-1.0,)))
        collision_events = simulation.advance_to(2.5 + 1.0e-8)
        self.assertEqual(
            [(event.kind, event.time, event.particle_indices) for event in collision_events],
            [("particle", 2.5, (0, 1))],
        )
        self.assertEqual((first.velocity, second.velocity), ((-1.0,), (1.0,)))
        self.assertAlmostEqual(first.position[0], 0.5 - 1.0e-8, places=12)
        self.assertAlmostEqual(second.position[0], 2.5 + 1.0e-8, places=12)

    def test_periodic_wraps_independently_on_each_axis(self) -> None:
        particle = Particle(
            position=(9.5, 0.5), velocity=(1.0, -1.0), radius=1.0
        )
        simulation = Simulation(
            [particle], (10.0, 10.0), boundary_mode="periodic"
        )

        events = simulation.advance_to(1.0)

        self.assertEqual(
            [(event.kind, event.time, event.axis) for event in events],
            [("wrap", 0.5, 0), ("wrap", 0.5, 1)],
        )
        self.assertEqual(particle.position, (0.5, 9.5))

    def test_periodic_mode_rejects_a_particle_larger_than_an_arena_axis(self) -> None:
        particle = Particle(position=(1.0,), velocity=(0.0,), radius=1.0)

        with self.assertRaises(ValueError):
            Simulation([particle], (2.0,), boundary_mode="periodic")

    def test_divided_arena_particle_bounces_from_left_side(self) -> None:
        particle = Particle(position=(2.0,), velocity=(1.0,), radius=1.0)
        simulation = Simulation(
            [particle], (10.0,), boundary_mode="divided", divider_half_width=0.25
        )

        events = simulation.advance_to(3.0)

        self.assertEqual([(event.kind, event.time, event.side) for event in events], [
            ("divider", 1.75, "left")
        ])
        self.assertEqual(particle.position, (2.5,))
        self.assertEqual(particle.velocity, (-1.0,))

    def test_divided_arena_particle_bounces_from_right_side(self) -> None:
        particle = Particle(position=(8.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation(
            [particle], (10.0,), boundary_mode="divided", divider_half_width=0.25
        )

        events = simulation.advance_to(3.0)

        self.assertEqual([(event.kind, event.time, event.side) for event in events], [
            ("divider", 1.75, "right")
        ])
        self.assertEqual(particle.position, (7.5,))
        self.assertEqual(particle.velocity, (1.0,))

    def test_particles_on_opposite_sides_cannot_collide_through_divider(self) -> None:
        left = Particle(position=(3.0,), velocity=(1.0,), radius=1.0)
        right = Particle(position=(7.0,), velocity=(-1.0,), radius=1.0)
        simulation = Simulation([left, right], (10.0,), boundary_mode="divided")

        events = simulation.advance_to(1.0)

        self.assertEqual([event.kind for event in events], ["divider", "divider"])
        self.assertEqual(left.position, (4.0,))
        self.assertEqual(right.position, (6.0,))
        self.assertEqual(left.velocity, (-1.0,))
        self.assertEqual(right.velocity, (1.0,))

    def test_divider_prediction_uses_java_divider_half_width(self) -> None:
        particle = Particle(position=(2.0,), velocity=(1.0,), radius=1.0)
        simulation = Simulation(
            [particle], (10.0,), boundary_mode="divided", divider_half_width=1.0e-9
        )

        event = simulation.next_event()

        self.assertIsNotNone(event)
        self.assertEqual(event.kind, "divider")
        self.assertAlmostEqual(event.time, 2.0 - 1.0e-9, places=12)
        self.assertEqual(event.side, "left")

    def test_divided_arena_preserves_tangent_motion_in_2d_and_3d(self) -> None:
        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                particle = Particle(
                    position=(2.0,) + (4.0,) * (dimension - 1),
                    velocity=(1.0,) + (2.0,) * (dimension - 1),
                    radius=1.0,
                )
                simulation = Simulation(
                    [particle],
                    (10.0,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=0.25,
                )

                events = simulation.advance_to(2.0)

                self.assertEqual([(event.kind, event.time, event.side) for event in events], [
                    ("divider", 1.75, "left")
                ])
                self.assertEqual(particle.position, (3.5,) + (8.0,) * (dimension - 1))
                self.assertEqual(particle.velocity, (-1.0,) + (2.0,) * (dimension - 1))

    def test_divider_impacts_match_java_in_2d_and_3d(self) -> None:
        divider_half_width = 1.0e-9
        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                particle = Particle(
                    position=(2.0, 4.0) + ((3.0,) if dimension == 3 else ()),
                    velocity=(1.0, 0.5) + ((-0.25,) if dimension == 3 else ()),
                    radius=1.0,
                )
                simulation = Simulation(
                    [particle],
                    (10.0,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=divider_half_width,
                )
                event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(event)
                self.assertEqual((event.kind, event.side), ("divider", "left"))
                self.assertAlmostEqual(event.time, 2.0 - divider_half_width, places=12)
                simulation.advance_to(event.time)
                expected_position = (
                    4.0 - divider_half_width,
                    5.0 - 0.5 * divider_half_width,
                ) + ((2.5 + 0.25 * divider_half_width,) if dimension == 3 else ())
                expected_velocity = (-1.0, 0.5) + ((-0.25,) if dimension == 3 else ())
                self.assert_vector_almost_equal(particle.position, expected_position)
                self.assert_vector_almost_equal(particle.velocity, expected_velocity)
                self.assert_events_match_with_tolerance(
                    simulation.next_event(), simulation.next_event_bruteforce()
                )

    def test_divided_arena_rejects_particle_overlapping_divider(self) -> None:
        particle = Particle(position=(5.0,), velocity=(0.0,), radius=1.0)

        with self.assertRaises(ValueError):
            Simulation([particle], (10.0,), boundary_mode="divided")

    def test_divided_arena_requires_room_on_both_sides(self) -> None:
        particle = Particle(position=(2.0,), velocity=(0.0,), radius=1.0)

        with self.assertRaises(ValueError):
            Simulation(
                [particle], (10.0,), boundary_mode="divided", divider_half_width=4.0
            )

    def test_particle_passes_through_center_of_divider_hole_in_2d_and_3d(self) -> None:
        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                particle = Particle(
                    position=(2.0,) + (5.0,) * (dimension - 1),
                    velocity=(1.0,) + (0.0,) * (dimension - 1),
                    radius=0.5,
                )
                simulation = Simulation(
                    [particle],
                    (10.0,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=0.1,
                    hole_diameter=4.0,
                )

                events = simulation.advance_to(4.0)

                self.assertEqual(events, ())
                self.assertEqual(particle.position, (6.0,) + (5.0,) * (dimension - 1))
                self.assertEqual(particle.velocity, (1.0,) + (0.0,) * (dimension - 1))

    def test_particle_hits_solid_divider_outside_hole(self) -> None:
        particle = Particle(position=(2.0, 8.0), velocity=(1.0, 0.0), radius=0.5)
        simulation = Simulation(
            [particle],
            (10.0, 10.0),
            boundary_mode="divided",
            divider_half_width=0.1,
            hole_diameter=4.0,
        )

        events = simulation.advance_to(3.0)

        self.assertEqual(len(events), 1)
        self.assertEqual((events[0].kind, events[0].side), ("divider", "left"))
        self.assertAlmostEqual(events[0].time, 2.4)
        self.assertAlmostEqual(particle.position[0], 3.8)
        self.assertEqual(particle.velocity, (-1.0, 0.0))

    def test_particle_reflects_from_hole_edge(self) -> None:
        particle = Particle(position=(2.0, 6.9), velocity=(1.0, 0.0), radius=0.5)
        simulation = Simulation(
            [particle],
            (10.0, 10.0),
            boundary_mode="divided",
            divider_half_width=0.1,
            hole_diameter=4.0,
        )

        events = simulation.advance_to(3.0)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].kind, "edge")
        self.assertAlmostEqual(events[0].time, 3.0 - math.sqrt(0.32), places=12)
        self.assertAlmostEqual(
            sum(component * component for component in particle.velocity), 1.0
        )
        self.assertLess(particle.velocity[0], 0.0)
        self.assertNotEqual(particle.velocity[1], 0.0)

    def test_divider_hole_modes_match_java_in_2d_and_3d(self) -> None:
        scale = 1.0e-9
        expected_edge = {
            2: {
                "y": 6.6,
                "time": 2.461483519286548,
                "position": (4.461483519286548, 6.6),
                "velocity": (0.7422222222222207, -0.6701538426656289),
            },
            3: {
                "y": 7.9,
                "time": 1.5033370452904227,
                "position": (3.503337045290423, 7.9, 5.0),
                "velocity": (-0.9911111111111115, -0.13303670708529466, 0.0),
            },
        }

        for dimension in (2, 3):
            with self.subTest(dimension=dimension):
                through = Particle(
                    position=(2.0 * scale, 5.0 * scale)
                    + ((5.0 * scale,) if dimension == 3 else ()),
                    velocity=(scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=0.5 * scale,
                )
                simulation = Simulation(
                    [through],
                    (10.0 * scale,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                )
                event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(event)
                self.assertEqual((event.kind, event.axis), ("wall", 0))
                self.assertAlmostEqual(event.time, 7.5, places=12)
                simulation.advance_to(4.0)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in through.position),
                    (6.0, 5.0) + ((5.0,) if dimension == 3 else ()),
                )
                self.assert_events_match_with_tolerance(
                    simulation.next_event(), simulation.next_event_bruteforce()
                )

                solid = Particle(
                    position=(2.0 * scale, 8.1 * scale)
                    + ((5.0 * scale,) if dimension == 3 else ()),
                    velocity=(scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=0.5 * scale,
                )
                solid_simulation = Simulation(
                    [solid],
                    (10.0 * scale,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                )
                solid_event = solid_simulation.next_event()
                self.assert_events_match_with_tolerance(
                    solid_event, solid_simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(solid_event)
                self.assertEqual((solid_event.kind, solid_event.side), ("divider", "left"))
                self.assertAlmostEqual(solid_event.time, 1.5, places=12)
                solid_simulation.advance_to(solid_event.time)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in solid.position),
                    (3.5, 8.1) + ((5.0,) if dimension == 3 else ()),
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in solid.velocity),
                    (-1.0, 0.0) + ((0.0,) if dimension == 3 else ()),
                )

                edge_reference = expected_edge[dimension]
                edge = Particle(
                    position=(2.0 * scale, edge_reference["y"] * scale)
                    + ((5.0 * scale,) if dimension == 3 else ()),
                    velocity=(scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=0.5 * scale,
                )
                edge_simulation = Simulation(
                    [edge],
                    (10.0 * scale,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                )
                edge_event = edge_simulation.next_event()
                self.assert_events_match_with_tolerance(
                    edge_event, edge_simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(edge_event)
                self.assertEqual(edge_event.kind, "edge")
                self.assertAlmostEqual(edge_event.time, edge_reference["time"], places=12)
                edge_simulation.advance_to(edge_event.time)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in edge.position),
                    edge_reference["position"],
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in edge.velocity),
                    edge_reference["velocity"],
                )

                closed = Particle(
                    position=(2.0 * scale, 5.0 * scale)
                    + ((5.0 * scale,) if dimension == 3 else ()),
                    velocity=(scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=0.5 * scale,
                )
                closed_simulation = Simulation(
                    [closed],
                    (10.0 * scale,) * dimension,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                )
                closed_simulation.set_hole_open(False)
                closed_event = closed_simulation.next_event()
                self.assert_events_match_with_tolerance(
                    closed_event, closed_simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(closed_event)
                self.assertEqual((closed_event.kind, closed_event.side), ("divider", "left"))
                self.assertAlmostEqual(closed_event.time, 1.5, places=12)

    def test_closing_and_reopening_hole_recomputes_next_event(self) -> None:
        particle = Particle(position=(2.0, 5.0), velocity=(1.0, 0.0), radius=0.5)
        simulation = Simulation(
            [particle],
            (10.0, 10.0),
            boundary_mode="divided",
            divider_half_width=0.1,
            hole_diameter=4.0,
        )

        open_event = simulation.next_event()
        self.assert_events_match_with_tolerance(
            open_event, simulation.next_event_bruteforce()
        )
        self.assertIsNotNone(open_event)
        self.assertEqual(open_event.kind, "wall")
        self.assertAlmostEqual(open_event.time, 7.5)

        simulation.set_hole_open(False)
        closed_event = simulation.next_event()
        self.assert_events_match_with_tolerance(
            closed_event, simulation.next_event_bruteforce()
        )
        self.assertIsNotNone(closed_event)
        self.assertEqual(closed_event.kind, "divider")
        self.assertAlmostEqual(closed_event.time, 2.4)

        simulation.set_hole_open(True)
        reopened_event = simulation.next_event()
        self.assert_events_match_with_tolerance(
            reopened_event, simulation.next_event_bruteforce()
        )
        self.assertIsNotNone(reopened_event)
        self.assertEqual(reopened_event.kind, "wall")
        self.assertAlmostEqual(reopened_event.time, 7.5)

    def test_divider_hole_modes_full_event_loop_match_java_in_2d_and_3d(self) -> None:
        scale = 1.0e-9
        epsilon = 1.0e-8
        edge_reference = {
            2: (
                6.6,
                2.461483519286548,
                4.461483519286548,
                0.7422222222222207,
                -0.6701538426656289,
            ),
            3: (
                7.9,
                1.5033370452904227,
                3.503337045290423,
                -0.9911111111111115,
                -0.13303670708529466,
            ),
        }

        for dimension, reference in edge_reference.items():
            with self.subTest(dimension=dimension):
                transverse_position = (5.0,) * (dimension - 1)
                transverse_velocity = (0.0,) * (dimension - 1)
                sizes = (10.0 * scale,) * dimension

                passage_particle = Particle(
                    position=(2.0 * scale,) + tuple(v * scale for v in transverse_position),
                    velocity=(scale,) + tuple(v * scale for v in transverse_velocity),
                    radius=0.5 * scale,
                )
                passage = Simulation(
                    [passage_particle],
                    sizes,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                    hole_open=False,
                )
                passage.set_hole_open(True)
                self.assertEqual(passage.advance_to(4.0), ())
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in passage_particle.position),
                    (6.0,) + transverse_position,
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in passage_particle.velocity),
                    (1.0,) + transverse_velocity,
                )

                closed_particle = Particle(
                    position=(2.0 * scale,) + tuple(v * scale for v in transverse_position),
                    velocity=(scale,) + tuple(v * scale for v in transverse_velocity),
                    radius=0.5 * scale,
                )
                closed = Simulation(
                    [closed_particle],
                    sizes,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                    hole_open=False,
                )
                closed_events = closed.advance_to(1.5 + epsilon)
                self.assertEqual(
                    [(event.kind, event.side) for event in closed_events],
                    [("divider", "left")],
                )
                self.assertAlmostEqual(closed_events[0].time, 1.5, places=12)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in closed_particle.position),
                    (3.5 - epsilon,) + transverse_position,
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in closed_particle.velocity),
                    (-1.0,) + transverse_velocity,
                )

                edge_y, edge_time, edge_x, edge_vx, edge_vy = reference
                edge_particle = Particle(
                    position=(2.0 * scale, edge_y * scale)
                    + ((5.0 * scale,) if dimension == 3 else ()),
                    velocity=(scale, 0.0) + ((0.0,) if dimension == 3 else ()),
                    radius=0.5 * scale,
                )
                edge_simulation = Simulation(
                    [edge_particle],
                    sizes,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                )
                edge_events = edge_simulation.advance_to(edge_time + epsilon)
                self.assertEqual([event.kind for event in edge_events], ["edge"])
                self.assertAlmostEqual(edge_events[0].time, edge_time, places=12)
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in edge_particle.velocity),
                    (edge_vx, edge_vy) + ((0.0,) if dimension == 3 else ()),
                )
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in edge_particle.position),
                    (edge_x + edge_vx * epsilon, edge_y + edge_vy * epsilon)
                    + ((5.0,) if dimension == 3 else ()),
                )

                toggled_closed_particle = Particle(
                    position=(2.0 * scale,) + tuple(v * scale for v in transverse_position),
                    velocity=(scale,) + tuple(v * scale for v in transverse_velocity),
                    radius=0.5 * scale,
                )
                toggled_closed = Simulation(
                    [toggled_closed_particle],
                    sizes,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                    hole_open=False,
                )
                toggled_closed.set_hole_open(True)
                self.assertEqual(toggled_closed.advance_to(0.25), ())
                toggled_closed.set_hole_open(False)
                rescheduled_closed = toggled_closed.next_event()
                self.assert_events_match_with_tolerance(
                    rescheduled_closed, toggled_closed.next_event_bruteforce()
                )
                self.assertIsNotNone(rescheduled_closed)
                self.assertEqual(rescheduled_closed.kind, "divider")
                self.assertAlmostEqual(rescheduled_closed.time, 1.5, places=12)
                toggle_events = toggled_closed.advance_to(1.5 + epsilon)
                self.assertEqual([event.kind for event in toggle_events], ["divider"])
                self.assertAlmostEqual(toggle_events[0].time, 1.5, places=12)

                reopened_particle = Particle(
                    position=(2.0 * scale,) + tuple(v * scale for v in transverse_position),
                    velocity=(scale,) + tuple(v * scale for v in transverse_velocity),
                    radius=0.5 * scale,
                )
                reopened = Simulation(
                    [reopened_particle],
                    sizes,
                    boundary_mode="divided",
                    divider_half_width=scale,
                    hole_diameter=4.0 * scale,
                    hole_open=False,
                )
                self.assertEqual(reopened.advance_to(0.25), ())
                reopened.set_hole_open(True)
                rescheduled_open = reopened.next_event()
                self.assert_events_match_with_tolerance(
                    rescheduled_open, reopened.next_event_bruteforce()
                )
                self.assertIsNotNone(rescheduled_open)
                self.assertEqual(rescheduled_open.kind, "wall")
                self.assertAlmostEqual(rescheduled_open.time, 7.5, places=12)
                self.assertEqual(reopened.advance_to(4.0), ())
                self.assert_vector_almost_equal(
                    tuple(value / scale for value in reopened_particle.position),
                    (6.0,) + transverse_position,
                )

    def test_cannot_close_hole_while_particle_overlaps_divider(self) -> None:
        particle = Particle(position=(5.0, 5.0), velocity=(0.0, 0.0), radius=0.5)
        simulation = Simulation(
            [particle],
            (10.0, 10.0),
            boundary_mode="divided",
            divider_half_width=0.1,
            hole_diameter=4.0,
        )

        with self.assertRaises(ValueError):
            simulation.set_hole_open(False)
        self.assertTrue(simulation.hole_open)

    def test_hole_state_requires_a_hole_and_a_boolean(self) -> None:
        particle_without_hole = Particle(
            position=(2.0,), velocity=(0.0,), radius=0.5
        )
        solid = Simulation([particle_without_hole], (10.0,), boundary_mode="divided")
        with self.assertRaises(ValueError):
            solid.set_hole_open(False)

        hole_particle = Particle(position=(2.0, 5.0), velocity=(0.0, 0.0), radius=0.5)
        with self.assertRaises(ValueError):
            Simulation(
                [hole_particle],
                (10.0, 10.0),
                boundary_mode="divided",
                hole_diameter=4.0,
                hole_open=1,
            )

    def test_energy_well_entry_changes_1d_velocities_at_well_radius(self) -> None:
        first = Particle(
            position=(2.0,), velocity=(1.0,), mass=1.0, radius=1.0,
            energy_well_depth=1.0,
        )
        second = Particle(
            position=(8.0,), velocity=(-1.0,), mass=1.0, radius=1.0,
            energy_well_depth=1.0,
        )
        simulation = Simulation(
            [first, second], (30.0,), interaction_radius_multiplier=2.0
        )

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        events = simulation.advance_to(1.0)

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

        self.assertEqual([(event.kind, event.time) for event in events], [
            ("well_entry", 1.0)
        ])
        self.assertAlmostEqual(first.position[0], 3.0)
        self.assertAlmostEqual(second.position[0], 7.0)
        self.assertAlmostEqual(first.velocity[0], math.sqrt(2.0))
        self.assertAlmostEqual(second.velocity[0], -math.sqrt(2.0))
        self.assertAlmostEqual(first.mass * first.velocity[0] + second.mass * second.velocity[0], 0.0)

    def test_energy_well_entry_and_exit_match_java_in_2d_and_3d(self) -> None:
        expected = {
            2: {
                "entry_time": (10.0 - math.sqrt(5.0)) / 40.0,
                "entry_first_position": (13.8819660112501, 10.0),
                "entry_first_velocity": (22.2684384223341, 2.02895300604454),
                "entry_second_position": (16.1180339887499, 12.0),
                "entry_second_velocity": (-22.2684384223341, -2.02895300604454),
                "exit_time": 0.301801596701815,
                "exit_first_position": (16.2803502292107, 10.2185249264628),
                "exit_first_velocity": (19.6706679759872, 3.61452920564680),
                "exit_second_position": (13.7196497707893, 11.7814750735372),
                "exit_second_velocity": (-19.6706679759872, -3.61452920564680),
            },
            3: {
                "entry_time": 0.2,
                "entry_first_position": (14.0, 10.0, 10.0),
                "entry_first_velocity": (
                    22.2222222236226, 2.22222222362264, 1.11111111181132
                ),
                "entry_second_position": (16.0, 12.0, 11.0),
                "entry_second_velocity": (
                    -22.2222222236226, -2.22222222362264, -1.11111111181132
                ),
                "exit_time": 0.2999999999986,
                "exit_first_position": (
                    16.2222222223311, 10.2222222223592, 10.1111111111796
                ),
                "exit_first_velocity": (
                    19.5061728389529, 3.95061728613597, 1.97530864306798
                ),
                "exit_second_position": (
                    13.7777777776689, 11.7777777776408, 10.8888888888204
                ),
                "exit_second_velocity": (
                    -19.5061728389529, -3.95061728613597, -1.97530864306798
                ),
            },
        }

        for dimension, reference in expected.items():
            with self.subTest(dimension=dimension):
                first = Particle(
                    position=(10.0,) * dimension,
                    velocity=(20.0,) + (0.0,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                second = Particle(
                    position=(20.0, 12.0) + ((11.0,) if dimension == 3 else ()),
                    velocity=(-20.0,) + (0.0,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                simulation = Simulation(
                    [first, second],
                    (100.0,) * dimension,
                    interaction_radius_multiplier=2.0,
                )

                entry = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    entry, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(entry)
                self.assertEqual(entry.kind, "well_entry")
                self.assertAlmostEqual(entry.time, reference["entry_time"], places=12)
                simulation.advance_to(entry.time)
                self.assert_events_match_with_tolerance(
                    simulation.next_event(), simulation.next_event_bruteforce()
                )
                self.assert_vector_almost_equal(
                    first.position, reference["entry_first_position"]
                )
                self.assert_vector_almost_equal(
                    first.velocity, reference["entry_first_velocity"]
                )
                self.assert_vector_almost_equal(
                    second.position, reference["entry_second_position"]
                )
                self.assert_vector_almost_equal(
                    second.velocity, reference["entry_second_velocity"]
                )

                exit_event = simulation.next_event()
                self.assertIsNotNone(exit_event)
                self.assertEqual(exit_event.kind, "well_exit")
                self.assertAlmostEqual(exit_event.time, reference["exit_time"], places=12)
                simulation.advance_to(exit_event.time)
                self.assert_events_match_with_tolerance(
                    simulation.next_event(), simulation.next_event_bruteforce()
                )
                self.assert_vector_almost_equal(
                    first.position, reference["exit_first_position"]
                )
                self.assert_vector_almost_equal(
                    first.velocity, reference["exit_first_velocity"]
                )
                self.assert_vector_almost_equal(
                    second.position, reference["exit_second_position"]
                )
                self.assert_vector_almost_equal(
                    second.velocity, reference["exit_second_velocity"]
                )

    def test_pair_well_entry_and_exit_full_event_loop_matches_java(self) -> None:
        references = {
            2: (
                (10.0 - math.sqrt(5.0)) / 40.0,
                0.301801596701815,
                (19.6706679759872, 3.61452920564680),
                (-19.6706679759872, -3.61452920564680),
                (16.2803502292107, 10.2185249264628),
                (13.7196497707893, 11.7814750735372),
            ),
            3: (
                0.2,
                0.2999999999986,
                (19.5061728389529, 3.95061728613597, 1.97530864306798),
                (-19.5061728389529, -3.95061728613597, -1.97530864306798),
                (16.2222222223311, 10.2222222223592, 10.1111111111796),
                (13.7777777776689, 11.7777777776408, 10.8888888888204),
            ),
        }

        epsilon = 1.0e-8
        for dimension, reference in references.items():
            entry_time, exit_time, first_velocity, second_velocity, first_position, second_position = reference
            with self.subTest(dimension=dimension):
                first = Particle(
                    position=(10.0,) * dimension,
                    velocity=(20.0,) + (0.0,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                second = Particle(
                    position=(20.0, 12.0) + ((11.0,) if dimension == 3 else ()),
                    velocity=(-20.0,) + (0.0,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                simulation = Simulation(
                    [first, second],
                    (100.0,) * dimension,
                    interaction_radius_multiplier=2.0,
                )

                before_entry = simulation.advance_to(entry_time - epsilon)
                self.assertEqual(before_entry, ())
                self.assertAlmostEqual(first.velocity[0], 20.0)
                events = simulation.advance_to(exit_time + epsilon)
                self.assertEqual(
                    [event.kind for event in events], ["well_entry", "well_exit"]
                )
                self.assertAlmostEqual(events[0].time, entry_time, places=12)
                self.assertAlmostEqual(events[1].time, exit_time, places=12)
                self.assert_vector_almost_equal(first.velocity, first_velocity)
                self.assert_vector_almost_equal(second.velocity, second_velocity)
                self.assert_vector_almost_equal(
                    first.position,
                    tuple(p + v * epsilon for p, v in zip(first_position, first_velocity)),
                )
                self.assert_vector_almost_equal(
                    second.position,
                    tuple(p + v * epsilon for p, v in zip(second_position, second_velocity)),
                )

        trapped_references = {
            2: {
                "event_time": 0.0683281572999748,
                "first_position": (9.65835921350013, 9.82917960675006),
                "first_velocity": (5.0, 2.5),
                "second_position": (12.3416407864999, 11.1708203932499),
                "second_velocity": (-5.0, -2.5),
            },
            3: {
                "event_time": 0.0449489742783178,
                "first_position": (9.77525512860841, 9.88762756430421, 9.88762756430421),
                "first_velocity": (5.0, 2.5, 2.5),
                "second_position": (12.2247448713916, 11.1123724356958, 11.1123724356958),
                "second_velocity": (-5.0, -2.5, -2.5),
            },
        }
        for dimension, reference in trapped_references.items():
            with self.subTest(dimension=dimension, trapped=True):
                first = Particle(
                    position=(10.0,) * dimension,
                    velocity=(-5.0,) + (-2.5,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                second = Particle(
                    position=(12.0, 11.0) + ((11.0,) if dimension == 3 else ()),
                    velocity=(5.0,) + (2.5,) * (dimension - 1),
                    radius=0.75,
                    energy_well_depth=0.0001,
                )
                simulation = Simulation(
                    [first, second],
                    (100.0,) * dimension,
                    interaction_radius_multiplier=2.0,
                )
                event = simulation.next_event()
                self.assert_events_match_with_tolerance(
                    event, simulation.next_event_bruteforce()
                )
                self.assertIsNotNone(event)
                self.assertEqual(event.kind, "well_exit")
                self.assertAlmostEqual(event.time, reference["event_time"], places=12)
                simulation.advance_to(event.time)
                self.assert_events_match_with_tolerance(
                    simulation.next_event(), simulation.next_event_bruteforce()
                )
                self.assert_vector_almost_equal(
                    first.position, reference["first_position"]
                )
                self.assert_vector_almost_equal(
                    first.velocity, reference["first_velocity"]
                )
                self.assert_vector_almost_equal(
                    second.position, reference["second_position"]
                )
                self.assert_vector_almost_equal(
                    second.velocity, reference["second_velocity"]
                )
                self.assertIn((0, 1), simulation._inside_interaction_wells)

    def assert_vector_almost_equal(
        self, actual: tuple[float, ...], expected: tuple[float, ...]
    ) -> None:
        self.assertEqual(len(actual), len(expected))
        for actual_component, expected_component in zip(actual, expected):
            self.assertAlmostEqual(actual_component, expected_component, places=11)

    def test_energy_well_exit_slows_particles_when_they_have_enough_energy(self) -> None:
        first = Particle(
            position=(2.0,), velocity=(-1.0,), mass=1.0, radius=1.0,
            energy_well_depth=0.5,
        )
        second = Particle(
            position=(5.5,), velocity=(1.0,), mass=1.0, radius=1.0,
            energy_well_depth=0.5,
        )
        simulation = Simulation(
            [first, second], (30.0,), interaction_radius_multiplier=2.0
        )

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )
        events = simulation.advance_to(0.25)

        self.assert_events_match_with_tolerance(
            simulation.next_event(), simulation.next_event_bruteforce()
        )

        self.assertEqual([(event.kind, event.time) for event in events], [
            ("well_exit", 0.25)
        ])
        self.assertAlmostEqual(first.velocity[0], -math.sqrt(2.0) / 2.0)
        self.assertAlmostEqual(second.velocity[0], math.sqrt(2.0) / 2.0)
        self.assertNotIn((0, 1), simulation._inside_interaction_wells)

    def test_energy_well_exit_reflects_particles_without_enough_energy(self) -> None:
        first = Particle(
            position=(2.0,), velocity=(-1.0,), mass=1.0, radius=1.0,
            energy_well_depth=4.0,
        )
        second = Particle(
            position=(5.5,), velocity=(1.0,), mass=1.0, radius=1.0,
            energy_well_depth=4.0,
        )
        simulation = Simulation(
            [first, second], (30.0,), interaction_radius_multiplier=2.0
        )

        events = simulation.advance_to(0.25)

        self.assertEqual([(event.kind, event.time) for event in events], [
            ("well_exit", 0.25)
        ])
        self.assertEqual(first.velocity, (1.0,))
        self.assertEqual(second.velocity, (-1.0,))
        self.assertIn((0, 1), simulation._inside_interaction_wells)
        next_event = simulation.next_event()
        self.assert_events_match_with_tolerance(
            next_event, simulation.next_event_bruteforce()
        )
        self.assertIsNotNone(next_event)
        self.assertEqual(next_event.kind, "particle")
        self.assertAlmostEqual(next_event.time, 1.25)

    def test_energy_well_settings_support_1d_2d_and_3d_but_not_periodic(self) -> None:
        with self.assertRaises(ValueError):
            Particle(position=(0.0,), velocity=(0.0,), energy_well_depth=-1.0)

        particle_2d = Particle(position=(5.0, 5.0), velocity=(0.0, 0.0))
        Simulation(
            [particle_2d],
            (10.0, 10.0),
            interaction_radius_multiplier=2.0,
        )

        particle_3d = Particle(position=(5.0, 5.0, 5.0), velocity=(0.0, 0.0, 0.0))
        Simulation(
            [particle_3d],
            (10.0, 10.0, 10.0),
            interaction_radius_multiplier=2.0,
        )

        particle_1d = Particle(position=(5.0,), velocity=(0.0,))
        with self.assertRaises(ValueError):
            Simulation(
                [particle_1d],
                (10.0,),
                boundary_mode="periodic",
                interaction_radius_multiplier=2.0,
            )

    def test_divider_hole_rejects_1d_and_invalid_sizes(self) -> None:
        particle_1d = Particle(position=(2.0,), velocity=(1.0,), radius=0.5)
        with self.assertRaises(ValueError):
            Simulation(
                [particle_1d], (10.0,), boundary_mode="divided", hole_diameter=2.0
            )

        particle_2d = Particle(position=(2.0, 5.0), velocity=(0.0, 0.0), radius=0.5)
        with self.assertRaises(ValueError):
            Simulation(
                [particle_2d],
                (10.0, 10.0),
                boundary_mode="divided",
                hole_diameter=10.0,
            )

    def test_simulation_rejects_unknown_boundary_mode(self) -> None:
        with self.assertRaises(ValueError):
            Simulation(
                [Particle(position=(5.0,), velocity=(0.0,), radius=1.0)],
                (10.0,),
                boundary_mode="open",
            )


if __name__ == "__main__":
    unittest.main()
