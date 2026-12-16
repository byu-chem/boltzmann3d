# Java-to-Python Conversion Checklist

This checklist tracks feature parity between the Java application and the Python desktop application. “Implemented” means Python code exists; it does not mean every Java edge case has been compared yet. Keep Java production code available as the reference until the remaining items are complete.

## Physics

- [x] Particle position, velocity, and straight-line movement in 1D, 2D, and 3D.
- [x] Collision-time prediction and elastic particle collisions in 1D, 2D, and 3D.
- [x] Reflecting arena walls.
- [x] Periodic boundaries and particle wrapping.
- [x] Divided arenas, including solid dividers and openings.
- [x] Pairwise attractive square-well interactions.
- [x] Attractive wall well and lower-wall heat-reservoir behavior in 2D/3D.
- [x] Collision-triggered forward and reverse reaction rules.
- [x] Java wall-thermostat collision scaling and accumulated kinetic-energy tracking.
- [x] Basic movable-piston kinematics and particle collisions in 1D, 2D, and 3D.
- [x] Adiabatic/isothermal piston mode switching and isothermal coupling to wall-thermostat energy tracking.
- [ ] Compare each implemented behavior against Java, including edge cases and collision ordering.
- [x] Compare controlled 1D/2D/3D isothermal piston impacts and following thermostat-adjusted wall collisions against Java particle methods.
- [x] Compare 1D/2D/3D piston prediction when the piston stops before a particle catches it, an exact piston/wall event tie, and a particle moving away from the piston against Java's particle boundary predictor.
- [x] Compare Java Calendar boundary-row selection and rescheduling after piston/wall events with Python event processing for controlled 1D/2D/3D cases.
- [x] Exercise the full Java `Physics.advanceToTime` loop after piston target changes and with multiple particles. The Java and Python comparison processes a particle collision, changes the piston target, then processes a piston collision, a rescheduled particle collision, and a wall collision (`ParticleMovementHarness.testPhysicsAdvanceLoopAfterPistonTargetChanges` and `test_multi_particle_piston_target_change_matches_java_advance_loop`).
- [x] Compare full Java/Python event-loop handling of an isothermal piston impact followed by a thermostat-adjusted wall collision in 1D/2D/3D, including the thermostat's accumulated kinetic-energy change (`ParticleMovementHarness.testPhysicsAdvanceLoopIsothermalPistonAndThermostat` and `test_isothermal_piston_and_thermostat_full_event_loop_match_java`).
- [x] Compare full Java/Python handling of an exact piston/wall tie in 1D/2D/3D, then verify the next wall event is rescheduled and processed correctly (`ParticleMovementHarness.testPhysicsAdvanceLoopExactPistonWallTie` and `test_exact_piston_wall_tie_full_event_loop_matches_java_in_1d_2d_3d`).
- [x] Compare full Java/Python handling of simultaneous reflecting-wall impacts at a 2D corner and 3D corner, confirming each tied axis is rescheduled and reflected (`ParticleMovementHarness.testPhysicsAdvanceLoopSimultaneousCornerWallCollisions` and `test_simultaneous_corner_wall_collisions_match_java_loop`).
- [x] Compare Java/Python handling of a particle collision tied with both particles' divider impacts in 2D/3D, including event ordering and post-impact states (`ParticleMovementHarness.testPhysicsAdvanceLoopParticleCollisionTiedWithDivider` and `test_particle_collision_tied_with_divider_impact_matches_java_loop`).
- [x] Compare full Java/Python event-loop handling of simultaneous 2D and 3D particle collisions. The tests verify the collisions are not processed before their predicted time, both equal-time pairs are processed, and the post-collision velocities match (`ParticleMovementHarness.testPhysicsAdvanceLoopForSimultaneousParticleCollisions` and `test_simultaneous_two_and_three_dimensional_collisions_match_java_loop`).
- [x] Compare Java/Python resolution of a 1D simultaneous three-particle collision sharing the middle particle, including the resulting three-event cascade and final states (`ParticleMovementHarness.testPhysicsAdvanceLoopThreeParticleSimultaneousCollision` and `test_three_particle_simultaneous_collision_matches_java_loop`).
- [x] Compare a full-loop 1D tie between a particle collision and a reflecting-wall collision. Python records the particle/wall/particle/wall sequence; Java and Python finish with matching particle positions and velocities (`ParticleMovementHarness.testPhysicsAdvanceLoopParticleWallExactTie` and `test_exact_particle_wall_tie_matches_java_event_order`).
- [x] Compare a full-loop periodic wrap followed by a rescheduled particle collision. Both implementations wrap at time 2.0, collide at time 2.5, and reach matching post-collision states (`ParticleMovementHarness.testPhysicsAdvanceLoopPeriodicWrapThenCollision` and `test_periodic_wrap_reschedules_collision_to_match_java_loop`).
- [x] Compare full Java/Python event-loop handling of attractive pair-well entry and exit in 2D and 3D. The checks advance across each transition, confirm the event times, and compare both particles' post-exit states (`ParticleMovementHarness.testPhysicsAdvanceLoopPairWellEntryAndExit` and `test_pair_well_entry_and_exit_full_event_loop_matches_java`).
- [x] Compare the full Java/Python wall-well and lower-wall heat-reservoir event loop in 2D and 3D. Both checks bracket well entry, reservoir collision, and well exit, then compare event times and post-transition velocities and positions (`ParticleMovementHarness.testPhysicsAdvanceLoopWallWellAndReservoir` and `test_wall_well_and_heat_reservoir_full_event_loop_matches_java`).
- [x] Compare full Java/Python divided-arena hole event loops in 2D and 3D: open passage, closed-divider reflection, hole-edge reflection, and rescheduling when the hole closes or reopens (`ParticleMovementHarness.testPhysicsAdvanceLoopDividerHoleModes` and `test_divider_hole_modes_full_event_loop_match_java_in_2d_and_3d`).
- [x] Compare a forward reaction, subsequent wall bounces, and reverse reaction through the full Java/Python event loops. The checks record the event times, intermediate species and velocities, and final positions and velocities (`ParticleMovementHarness.testPhysicsAdvanceLoopForwardAndReverseReaction` and `test_forward_reaction_wall_bounces_and_reverse_reaction_match_java_loop`).
- [x] Port and compare Java's periodic finite-system correction for predicted average kinetic energy in 1D/2D/3D.
- [x] Port and compare Java's finite-system correction for kinetic-energy width in 1D/2D/3D.
- [x] Port and compare Java's finite-system corrected average-speed prediction in 1D/2D/3D.
- [x] Match Java's corrected RMS-speed behavior: ordinary RMS speed for nonperiodic arenas; periodic prediction remains unsupported.
- [x] Port and compare Java's finite-system corrected velocity-width prediction in 1D/2D/3D; periodic prediction remains unsupported because corrected RMS speed is unsupported.
- [x] Port Java's real-gas prediction corrections for collision rates and pressure.
  - [x] Port and compare the 2D/3D `realGasQx` polynomial.
  - [x] Port and compare the 1D/2D/3D `realGasB2` pair-radius term.
  - [x] Port and compare the finite-arena `realGasB2Correction` for reflecting, periodic, divided, and divided-with-hole cases.
  - [x] Port and compare Java's type-radius-adjusted effective volume in 1D/2D/3D arena cases.
  - [x] Port and compare `realGasX` for two particle types across reflecting, periodic, and divided arenas.
  - [x] Apply `realGasX`/`realGasQx` to per-type and particle-count-weighted collision-rate predictions, with Java comparisons.
  - [x] Apply Java's `1 + x * Q(x)` pressure correction in 2D/3D and excluded-length pressure correction in 1D.
- [x] Support multiple particle types and reaction relationships in the simulation model. Particles retain independent species, mass, radius, and well-depth values; simulations can configure multiple disjoint `A + A <-> B + B` rules and select them from each colliding pair's species. Covered by heterogeneous-collision and multi-rule forward/reverse tests.
- [x] Replace repeated all-pairs event searches with an incremental event calendar. The initial calendar build remains O(N²), while each processed event reschedules only events involving changed particles; `next_event_bruteforce()` remains as a correctness oracle. In this environment, the 3D reflecting benchmark measured a 448 ms cold build and 2.3 ms per event step at 512 particles, versus 411 ms for one all-pairs search.
- [x] Compare calendar predictions against the brute-force oracle before and after periodic wraps/image collisions, pair and wall well transitions, divider-hole toggles, piston target changes, and an exact piston/wall tie. The Python event comparison uses a 1e-12 time tolerance; the Java `ParticleMovementHarness` reference cases pass.

## Comparison and correctness

- [x] Java comparison harness exists in `java-tests/ParticleMovementHarness.java`.
- [x] Python unit tests exist in `python/tests/`.
- [ ] Keep matching Java and Python input cases for movement, collisions, boundaries, wells, reactions, and supported arena modes.
- [x] Match Java's 2D/3D attractive pair-well entry, exit, and insufficient-energy reflection cases, including event times and both particles' positions and velocities; expected values are recorded in `test_energy_well_entry_and_exit_match_java_in_2d_and_3d` with 1e-11 component and 1e-12 time tolerances.
- [x] Match Java's 2D attractive wall-well exit case, including event time, final position, and velocity change; expected values are recorded in `test_attractive_wall_well_exit_matches_java_velocity_change`.
- [x] Match Java's 2D/3D divider impact times, positions, and tangent velocities with the Java divider half-width; expected values are recorded in `test_divider_impacts_match_java_in_2d_and_3d`.
- [x] Match Java's scaled 2D/3D divider-hole passage, solid-barrier, closed-hole, and edge-reflection cases; expected times and post-impact states are recorded in `test_divider_hole_modes_match_java_in_2d_and_3d`.
- [ ] Record expected outputs and comparison tolerances. Floating-point results can differ by tiny rounding amounts even when both implementations use the same equations.
- [ ] Run the full Java and Python comparison suite after each physics feature is ported.

## Simulation setup and desktop application

- [x] Expose the movable piston in the Panda3D prototype with a visible marker and P-key control in 1D/2D/3D.
- [x] Generate configurable initial particle positions and velocities for realistic multi-particle simulations with reproducible random seeds and overlap avoidance (`SimulationSettings.build_simulation`).
- [x] Add a Python simulation-settings model for particle types/counts, arena dimensions and mode, wells, reactions, piston, and thermostat options (`physics/settings.py`).
- [ ] Decide whether Python must load and save Java `.set` files; implement that compatibility if it remains a requirement.
- [ ] Build the full PySide6 desktop interface for settings, simulation controls, and readouts. The initial window now has menus, dimension/scenario selectors, pause/resume/reset controls, a Matplotlib speed histogram with an ideal-gas prediction curve, temperature/pressure/collision-rate readouts, and custom-run controls for arena dimensions, red/blue particle counts, mass/radius, initial speed, pair/wall-well settings, reservoir temperature, reversible reaction activation energies, boundary mode, divider thickness, divider-hole settings, piston motion/mode, and thermostat damping; broader physics settings and plots remain.
- [x] Embed the existing Panda3D prototype in the PySide6 desktop window.
- [ ] Replace the hard-coded two-particle demos with configurable simulations. The desktop now has a custom settings mode for arena dimensions, red/blue populations, mass/radius, initial speed, pair/wall wells, heat reservoir, reversible reactions, boundary settings, piston motion/mode, and thermostat damping; the existing two-particle scenarios remain as presets.
- [x] Add stepping and simulation-speed controls. The desktop has dimension, pause/resume, single-step, reset, and 0.1×–10× speed controls.

## Statistics, plots, and delivery

- [ ] Port Java statistics used by the application, such as temperature, pressure, speed distributions, and radial-distribution data where enabled.
  - [x] Measure cumulative wall pressure from x-wall collision impulses in nonperiodic arenas, with Java's effective wall area and dimension-specific N, N/m, or Pa units.
  - [x] Measure periodic virial pressure from initial kinetic energy and particle-collision virials, with dimension-specific N, N/m, or Pa units; show measured pressure beside the prediction.
  - [x] Measure cumulative particle-collision rate per particle and display it beside the predicted rate.
  - [x] Add a Python radial-distribution plot with finite-box geometry normalization and periodic minimum-image distances. Java's `RadialDistribution` is currently an unimplemented, disabled stub.
  - [x] Add instantaneous and elapsed-time-sampled per-particle kinetic-energy distributions, with Java's ideal-gas prediction curve.
- [x] Connect temperature, collision-rate, and pressure predictions to a simulation-level Python statistics API.
- [x] Connect temperature, predicted pressure, and average predicted collision rate to desktop readouts.
- [x] Track each particle's elapsed time since its last pair collision; show the mean and add an instantaneous/cumulative-sampled time-since-collision histogram with an exponential collision-rate prediction curve.
- [x] Show measured average speed and RMS speed for the selected particles.
  - [x] Switch those readouts between current values and elapsed-time-weighted cumulative values with the distribution mode.
- [ ] Recreate the remaining Java plots and readouts in the Python desktop interface.
  - [x] Overlay the ideal-gas speed-distribution prediction on the instantaneous-speed histogram.
  - [x] Add instantaneous and sampled-cumulative distribution modes, weighted by elapsed simulation time between desktop readouts and reset with the scene.
- [ ] Port supported project presets and save/load behavior.
- [ ] Document installation, launch, settings, and controls for Python users.
- [ ] Package the Python desktop application for the target operating systems.
- [ ] Remove or archive Java only after the Python feature checklist and comparison suite are complete.

## Current implementation references

- Python physics: `python/boltzmann3d/physics/`
- Panda3D prototype: `python/boltzmann3d/panda3d/`
- PySide6 entry point: `python/boltzmann3d/PySide6/app.py`
- Java physics reference: `src/edu/byu/chem/boltzmann/model/physics/`
- Java settings persistence: `src/edu/byu/chem/boltzmann/model/io/`
- Java comparison harness: `java-tests/ParticleMovementHarness.java`
