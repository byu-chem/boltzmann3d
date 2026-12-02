"""Compare all-pairs prediction with incremental event-calendar updates.

Run from the repository root with:
    PYTHONPATH=python python python/tests/benchmark_event_search.py
"""

import argparse
import platform
import random
import statistics
import time

from boltzmann3d.physics import Particle, Simulation


DEFAULT_SIZES = (32, 64, 128, 256, 512)
PARTICLE_RADIUS = 0.5
LATTICE_SPACING = 2.5


def make_simulation(particle_count: int) -> Simulation:
    """Create a repeatable 3D reflecting system with no initial overlaps."""
    side_count = 1
    while side_count**3 < particle_count:
        side_count += 1
    arena_length = side_count * LATTICE_SPACING
    random_source = random.Random(1729 + particle_count)
    particles = []
    for index in range(particle_count):
        grid_x = index % side_count
        grid_y = (index // side_count) % side_count
        grid_z = index // (side_count * side_count)
        particles.append(
            Particle(
                position=(
                    PARTICLE_RADIUS + 0.25 + grid_x * LATTICE_SPACING,
                    PARTICLE_RADIUS + 0.25 + grid_y * LATTICE_SPACING,
                    PARTICLE_RADIUS + 0.25 + grid_z * LATTICE_SPACING,
                ),
                velocity=(
                    random_source.uniform(-1.0, 1.0),
                    random_source.uniform(-1.0, 1.0),
                    random_source.uniform(-1.0, 1.0),
                ),
                radius=PARTICLE_RADIUS,
            )
        )
    return Simulation(particles, (arena_length,) * 3)


def median_seconds(operation, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        operation()
        samples.append(time.perf_counter() - start)
    return statistics.median(samples)


def measure(particle_count: int, repeats: int) -> tuple[float, float, float]:
    reference_simulation = make_simulation(particle_count)
    reference_simulation.next_event()  # Warm up imports and prediction paths.
    all_pairs = median_seconds(reference_simulation.next_event_bruteforce, repeats)

    calendar_simulation = make_simulation(particle_count)
    start = time.perf_counter()
    calendar_event = calendar_simulation.next_event()
    cold_calendar_build = time.perf_counter() - start
    if calendar_event is None:
        return all_pairs, cold_calendar_build, 0.0

    def advance_one_event() -> None:
        event = calendar_simulation.next_event()
        if event is not None:
            calendar_simulation.advance_to(event.time)

    event_step = median_seconds(advance_one_event, repeats)
    return all_pairs, cold_calendar_build, event_step


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        default=DEFAULT_SIZES,
        help="particle counts to measure (default: %(default)s)",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=5,
        help="timed predictions per size (default: %(default)s)",
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    if any(size < 2 for size in args.sizes):
        parser.error("every --sizes value must be at least 2")

    print(f"Python {platform.python_version()} on {platform.platform()}")
    print("3D reflecting arena; all-pairs recompute vs calendar initialization and event step")
    print("particles  candidate-pairs  all-pairs-ms  calendar-build-ms  calendar-step-ms  speedup")
    previous_seconds = None
    for particle_count in args.sizes:
        all_pairs, calendar_build, event_step = measure(particle_count, args.repeats)
        pair_count = particle_count * (particle_count - 1) // 2
        speedup = all_pairs / event_step if event_step else float("inf")
        print(
            f"{particle_count:9d}  {pair_count:15d}  "
            f"{all_pairs * 1_000:12.3f}  "
            f"{calendar_build * 1_000:17.3f}  "
            f"{event_step * 1_000:15.3f}  {speedup:6.1f}x"
        )


if __name__ == "__main__":
    main()
