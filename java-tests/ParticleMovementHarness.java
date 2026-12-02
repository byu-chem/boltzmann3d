import edu.byu.chem.boltzmann.model.physics.Particle1D;
import edu.byu.chem.boltzmann.model.physics.Particle2D;
import edu.byu.chem.boltzmann.model.physics.Particle3D;
import edu.byu.chem.boltzmann.model.physics.Particle;
import edu.byu.chem.boltzmann.model.physics.Physics;
import edu.byu.chem.boltzmann.model.physics.Collision;
import edu.byu.chem.boltzmann.model.physics.Calendar;
import edu.byu.chem.boltzmann.model.physics.EventInfo;
import edu.byu.chem.boltzmann.model.physics.Thermostat;
import edu.byu.chem.boltzmann.model.physics.Piston;
import edu.byu.chem.boltzmann.model.physics.WallController;
import edu.byu.chem.boltzmann.model.physics.Wall;
import edu.byu.chem.boltzmann.model.statistics.Formulas;
import edu.byu.chem.boltzmann.utils.Units;
import edu.byu.chem.boltzmann.utils.Units.Energy;
import edu.byu.chem.boltzmann.utils.data.ParticleType;
import edu.byu.chem.boltzmann.utils.data.ReactionRelationship;
import edu.byu.chem.boltzmann.utils.data.SimulationInfo;
import edu.byu.chem.boltzmann.utils.data.SimulationInfoSupplier;
import edu.byu.chem.boltzmann.utils.data.StatSettingsInfo;
import edu.byu.chem.boltzmann.utils.Units.Time;
import edu.byu.chem.boltzmann.model.statistics.interfaces.StatisticID;
import java.awt.Color;
import java.lang.reflect.Proxy;
import java.util.Locale;

/**
 * Small standalone check of the Java particle movement methods.
 *
 * Run from the repository root after compiling the project:
 *   ant compile
 *   javac -cp "bin:lib/*" -d bin/test-harness java-tests/ParticleMovementHarness.java
 *   java -cp "bin/test-harness:bin:lib/*" ParticleMovementHarness
 */
public final class ParticleMovementHarness {

    private static final double TOLERANCE = 1.0e-12;

    private ParticleMovementHarness() {
    }

    public static void main(String[] args) {
        SimulationInfo simulationInfo = new SimulationInfo();
        ParticleType testType = new ParticleType(1.0, 1.0, Color.RED, "test");

        testOneDimension(simulationInfo, testType);
        testTwoDimensions(simulationInfo, testType);
        testThreeDimensions(simulationInfo, testType);
        testRepeatedMoves(simulationInfo, testType);
        testFractionalValues(simulationInfo, testType);
        testOneDimensionalElasticCollision(simulationInfo);
        testOneDimensionalCollisionPrediction(simulationInfo);
        testOneDimensionalEnergyWell(testType);
        testTwoDimensionalEnergyWell();
        testThreeDimensionalEnergyWell();
        testTwoDimensionalAttractiveWallWell();
        testTwoDimensionalWallHeatReservoir();
        testOneDimensionalReaction();
        testOneDimensionalReverseReaction();
        testSuppressedReverseReaction();
        testTwoDimensionalParticleCollision();
        testThreeDimensionalParticleCollision();
        testPeriodicParticleCollisionAcrossBoundary();
        testOneDimensionalWallHandling();
        testOneDimensionalIsothermalPistonAndThermostat();
        testOneDimensionalPistonEventOrdering();
        testPhysicsAdvanceLoopAfterPistonTargetChanges();
        testPhysicsAdvanceLoopIsothermalPistonAndThermostat();
        testPhysicsAdvanceLoopExactPistonWallTie();
        testPhysicsAdvanceLoopSimultaneousCornerWallCollisions();
        testPhysicsAdvanceLoopForSimultaneousParticleCollisions();
        testPhysicsAdvanceLoopParticleCollisionTiedWithDivider();
        testPhysicsAdvanceLoopThreeParticleSimultaneousCollision();
        testPhysicsAdvanceLoopForwardAndReverseReaction();
        testPhysicsAdvanceLoopParticleWallExactTie();
        testPhysicsAdvanceLoopPeriodicWrapThenCollision();
        testPhysicsAdvanceLoopPairWellEntryAndExit();
        testPhysicsAdvanceLoopWallWellAndReservoir();
        testPhysicsAdvanceLoopDividerHoleModes();
        testFiniteSystemKineticEnergyCorrection();
        testTwoDimensionalIsothermalPistonAndThermostat();
        testThreeDimensionalIsothermalPistonAndThermostat();
        testTwoDimensionalWallHandling();
        testThreeDimensionalWallHandling();
        testOneDimensionalDividerHandling();
        testTwoDimensionalDividerHandling();
        testThreeDimensionalDividerHandling();
        testTwoDimensionalDividerHole();
        testScaledDividerHoleParity();

        System.out.println("All Java particle movement checks passed.");
    }

    private static void testOneDimension(
            SimulationInfo simulationInfo, ParticleType particleType) {
        Particle1D particle = new Particle1D(
                new double[]{2.0}, new double[]{3.0}, 0.0,
                particleType, simulationInfo);

        particle.moveToTime(4.0);

        assertClose("1D position", particle.getX(), 14.0);
        assertClose("1D x velocity", particle.getXVel(), 3.0);
        System.out.println("1D PASS: position=14.0 velocity=3.0 time=4.0");
    }

    private static void testTwoDimensions(
            SimulationInfo simulationInfo, ParticleType particleType) {
        Particle2D particle = new Particle2D(
                new double[]{1.0, 5.0}, new double[]{2.0, -1.0}, 0.0,
                particleType, simulationInfo);

        particle.moveToTime(3.0);

        assertClose("2D x position", particle.getX(), 7.0);
        assertClose("2D y position", particle.getY(), 2.0);
        assertClose("2D x velocity", particle.getXVel(), 2.0);
        assertClose("2D y velocity", particle.getYVel(), -1.0);
        System.out.println("2D PASS: position=(7.0, 2.0) velocity=(2.0, -1.0) time=3.0");
    }

    private static void testThreeDimensions(
            SimulationInfo simulationInfo, ParticleType particleType) {
        Particle3D particle = new Particle3D(
                new double[]{1.0, 2.0, 3.0},
                new double[]{2.0, -1.0, 0.5}, 0.0,
                particleType, simulationInfo);

        particle.moveToTime(2.0);

        assertClose("3D x position", particle.getX(), 5.0);
        assertClose("3D y position", particle.getY(), 0.0);
        assertClose("3D z position", particle.getZ(), 4.0);
        assertClose("3D x velocity", particle.getXVel(), 2.0);
        assertClose("3D y velocity", particle.getYVel(), -1.0);
        assertClose("3D z velocity", particle.getZVel(), 0.5);
        System.out.println("3D PASS: position=(5.0, 0.0, 4.0) velocity=(2.0, -1.0, 0.5) time=2.0");
    }

    private static void testRepeatedMoves(
            SimulationInfo simulationInfo, ParticleType particleType) {
        Particle1D particle = new Particle1D(
                new double[]{0.0}, new double[]{2.0}, 0.0,
                particleType, simulationInfo);

        particle.moveToTime(1.5);
        particle.moveToTime(4.0);

        assertClose("repeated-move position", particle.getX(), 8.0);
        System.out.println("Repeated moves PASS: position=8.0 after time=4.0");
    }

    private static void testFractionalValues(
            SimulationInfo simulationInfo, ParticleType particleType) {
        Particle1D particle = new Particle1D(
                new double[]{0.1}, new double[]{0.2}, 0.1,
                particleType, simulationInfo);

        particle.moveToTime(0.4);

        assertClose("fractional position", particle.getX(), 0.16000000000000003);
        System.out.printf(Locale.ROOT, "Fractional position: %.17g%n", particle.getX());
    }

    private static void testOneDimensionalElasticCollision(
            SimulationInfo simulationInfo) {
        ParticleType lightType = new ParticleType(1.0, 1.0, Color.RED, "light");
        ParticleType heavyType = new ParticleType(2.0, 1.0, Color.BLUE, "heavy");
        Particle1D first = new Particle1D(
                new double[]{0.0}, new double[]{3.0}, 0.0,
                lightType, simulationInfo);
        Particle1D second = new Particle1D(
                new double[]{4.0}, new double[]{-1.0}, 0.0,
                heavyType, simulationInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, 0.5, 0, 1, 0);

        first.collideWith(second, collision);

        assertClose("collision first position", first.getX(), 1.5);
        assertClose("collision second position", second.getX(), 3.5);
        assertClose("collision first velocity", first.getXVel(), -7.0 / 3.0);
        assertClose("collision second velocity", second.getXVel(), 5.0 / 3.0);
        System.out.printf(Locale.ROOT,
                "1D elastic collision PASS: positions=(%.17g, %.17g) velocities=(%.17g, %.17g)%n",
                first.getX(), second.getX(), first.getXVel(), second.getXVel());
    }

    private static void testOneDimensionalCollisionPrediction(
            SimulationInfo simulationInfo) {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        Particle1D approachingFirst = new Particle1D(
                new double[]{0.0}, new double[]{1.0}, 0.0,
                particleType, simulationInfo);
        Particle1D approachingSecond = new Particle1D(
                new double[]{5.0}, new double[]{-1.0}, 0.0,
                particleType, simulationInfo);
        EventInfo predicted = new EventInfo(
                Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        approachingFirst.predCol(approachingSecond, null, predicted);
        assertClose("approaching collision time", predicted.colTime, 1.5);

        Particle1D recedingFirst = new Particle1D(
                new double[]{0.0}, new double[]{-1.0}, 0.0,
                particleType, simulationInfo);
        Particle1D recedingSecond = new Particle1D(
                new double[]{5.0}, new double[]{1.0}, 0.0,
                particleType, simulationInfo);
        EventInfo noCollision = new EventInfo(
                Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        recedingFirst.predCol(recedingSecond, null, noCollision);
        if (noCollision.colTime != Calendar.MAXTIME) {
            throw new AssertionError(
                    "receding particles expected no collision but got "
                    + noCollision.colTime);
        }

        Particle1D laterState = new Particle1D(
                new double[]{1.0}, new double[]{1.0}, 1.0,
                particleType, simulationInfo);
        Particle1D earlierState = new Particle1D(
                new double[]{5.0}, new double[]{-1.0}, 0.0,
                particleType, simulationInfo);
        EventInfo asynchronousPrediction = new EventInfo(
                Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        laterState.predCol(earlierState, null, asynchronousPrediction);
        assertClose("asynchronous collision time", asynchronousPrediction.colTime, 1.5);

        System.out.println(
                "1D collision prediction PASS: approaching=1.5 receding=no collision asynchronous=1.5");
    }

    private static void testOneDimensionalEnergyWell(ParticleType particleType) {
        SimulationInfo entryInfo = createSimulationInfo(
                particleType, 1, 30.0, 0.0, 0.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, true, 2.0, 1.0);
        Particle1D enteringFirst = new Particle1D(
                new double[]{2.0}, new double[]{1.0}, 0.0, particleType, entryInfo);
        Particle1D enteringSecond = new Particle1D(
                new double[]{8.0}, new double[]{-1.0}, 0.0, particleType, entryInfo);
        EventInfo entry = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        enteringFirst.predCol(enteringSecond, null, entry);
        if (entry.colType != Collision.ENTER_WELL) {
            throw new AssertionError("expected ENTER_WELL but got collision type " + entry.colType);
        }
        assertClose("well entry time", entry.colTime, 1.0);
        enteringFirst.collideWith(enteringSecond, entry);
        assertClose("well entry first velocity", enteringFirst.getXVel(), Math.sqrt(2.0));
        assertClose("well entry second velocity", enteringSecond.getXVel(), -Math.sqrt(2.0));

        SimulationInfo exitInfo = createSimulationInfo(
                particleType, 1, 30.0, 0.0, 0.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, true, 2.0, 0.5);
        Particle1D exitingFirst = new Particle1D(
                new double[]{2.0}, new double[]{-1.0}, 0.0, particleType, exitInfo);
        Particle1D exitingSecond = new Particle1D(
                new double[]{5.5}, new double[]{1.0}, 0.0, particleType, exitInfo);
        EventInfo lastEntry = new EventInfo(Collision.ENTER_WELL, Calendar.MINTIME, 0, 1, 0);
        EventInfo exit = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        exitingFirst.predCol(exitingSecond, lastEntry, exit);
        if (exit.colType != Collision.EXIT_WELL) {
            throw new AssertionError("expected EXIT_WELL but got collision type " + exit.colType);
        }
        assertClose("well exit time", exit.colTime, 0.25);
        exitingFirst.collideWith(exitingSecond, exit);
        assertClose("well exit first velocity", exitingFirst.getXVel(), -Math.sqrt(2.0) / 2.0);
        assertClose("well exit second velocity", exitingSecond.getXVel(), Math.sqrt(2.0) / 2.0);

        SimulationInfo trappedInfo = createSimulationInfo(
                particleType, 1, 30.0, 0.0, 0.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, true, 2.0, 4.0);
        Particle1D trappedFirst = new Particle1D(
                new double[]{2.0}, new double[]{-1.0}, 0.0, particleType, trappedInfo);
        Particle1D trappedSecond = new Particle1D(
                new double[]{5.5}, new double[]{1.0}, 0.0, particleType, trappedInfo);
        EventInfo trappedLastEntry = new EventInfo(
                Collision.ENTER_WELL, Calendar.MINTIME, 0, 1, 0);
        EventInfo trappedExit = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        trappedFirst.predCol(trappedSecond, trappedLastEntry, trappedExit);
        assertClose("trapped well exit time", trappedExit.colTime, 0.25);
        trappedFirst.collideWith(trappedSecond, trappedExit);
        if (trappedExit.colType != Collision.ENTER_WELL) {
            throw new AssertionError("insufficient exit energy should leave the pair in the well");
        }
        assertClose("trapped first velocity", trappedFirst.getXVel(), 1.0);
        assertClose("trapped second velocity", trappedSecond.getXVel(), -1.0);
        System.out.println(
                "1D energy well PASS: entry, exit, and insufficient-energy reflection match Java equations");
    }

    private static void testThreeDimensionalEnergyWell() {
        ParticleType particleType = new ParticleType(1.0, 0.75, Color.RED, "well-test");
        SimulationInfo wellInfo = createSimulationInfo(
                particleType, 3, 100.0, 100.0, 100.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, true, 2.0, 0.0001);

        Particle3D first = new Particle3D(
                new double[]{10.0, 10.0, 10.0},
                new double[]{20.0, 0.0, 0.0}, 0.0,
                particleType, wellInfo);
        Particle3D second = new Particle3D(
                new double[]{20.0, 12.0, 11.0},
                new double[]{-20.0, 0.0, 0.0}, 0.0,
                particleType, wellInfo);

        EventInfo entry = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, null, entry);
        if (entry.colType != Collision.ENTER_WELL) {
            throw new AssertionError("expected 3D ENTER_WELL but got " + entry.colType);
        }
        assertClose("3D well entry time", entry.colTime, 0.2);

        first.collideWith(second, entry);
        double[] normal = unitVector(
                second.getX() - first.getX(),
                second.getY() - first.getY(),
                second.getZ() - first.getZ());
        assertTangentialVelocityPreserved(
                "3D entry first", new double[]{20.0, 0.0, 0.0}, first, normal);
        assertTangentialVelocityPreserved(
                "3D entry second", new double[]{-20.0, 0.0, 0.0}, second, normal);
        printThreeDimensionalWellState("3D well entry", entry, first, second);

        EventInfo exit = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, entry, exit);
        if (exit.colType != Collision.EXIT_WELL) {
            throw new AssertionError("expected 3D EXIT_WELL but got " + exit.colType);
        }
        first.collideWith(second, exit);
        printThreeDimensionalWellState("3D well exit", exit, first, second);

        Particle3D trappedFirst = new Particle3D(
                new double[]{10.0, 10.0, 10.0},
                new double[]{-5.0, -2.5, -2.5}, 0.0,
                particleType, wellInfo);
        Particle3D trappedSecond = new Particle3D(
                new double[]{12.0, 11.0, 11.0},
                new double[]{5.0, 2.5, 2.5}, 0.0,
                particleType, wellInfo);
        EventInfo lastEntry = new EventInfo(
                Collision.ENTER_WELL, Calendar.MINTIME, 0, 1, 0);
        EventInfo trappedExit = new EventInfo(
                Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        trappedFirst.predCol(trappedSecond, lastEntry, trappedExit);
        if (trappedExit.colType != Collision.EXIT_WELL) {
            throw new AssertionError(
                    "expected predicted 3D EXIT_WELL for trapped test but got "
                    + trappedExit.colType);
        }
        trappedFirst.collideWith(trappedSecond, trappedExit);
        if (trappedExit.colType != Collision.ENTER_WELL) {
            throw new AssertionError(
                    "insufficient 3D exit energy should be classified as ENTER_WELL");
        }
        printThreeDimensionalWellState(
                "3D trapped well reflection", trappedExit, trappedFirst, trappedSecond);
        System.out.println(
                "3D energy well PASS: entry, exit, trapped reflection, and tangential velocity");
    }

    private static void testTwoDimensionalEnergyWell() {
        ParticleType particleType = new ParticleType(1.0, 0.75, Color.RED, "well-test");
        SimulationInfo wellInfo = createSimulationInfo(
                particleType, 2, 100.0, 100.0, 100.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, true, 2.0, 0.0001);

        Particle2D first = new Particle2D(
                new double[]{10.0, 10.0}, new double[]{20.0, 0.0}, 0.0,
                particleType, wellInfo);
        Particle2D second = new Particle2D(
                new double[]{20.0, 12.0}, new double[]{-20.0, 0.0}, 0.0,
                particleType, wellInfo);
        EventInfo entry = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, null, entry);
        if (entry.colType != Collision.ENTER_WELL) {
            throw new AssertionError("expected 2D ENTER_WELL but got " + entry.colType);
        }
        assertClose("2D well entry time", entry.colTime, (10.0 - Math.sqrt(5.0)) / 40.0);

        first.collideWith(second, entry);
        double normalX = (second.getX() - first.getX()) / 3.0;
        double normalY = (second.getY() - first.getY()) / 3.0;
        double tangentX = -normalY;
        double tangentY = normalX;
        assertClose("2D entry first tangent",
                first.getXVel() * tangentX + first.getYVel() * tangentY,
                20.0 * tangentX);
        assertClose("2D entry second tangent",
                second.getXVel() * tangentX + second.getYVel() * tangentY,
                -20.0 * tangentX);
        printTwoDimensionalWellState("2D well entry", entry, first, second);

        EventInfo exit = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, entry, exit);
        if (exit.colType != Collision.EXIT_WELL) {
            throw new AssertionError("expected 2D EXIT_WELL but got " + exit.colType);
        }
        first.collideWith(second, exit);
        printTwoDimensionalWellState("2D well exit", exit, first, second);

        Particle2D trappedFirst = new Particle2D(
                new double[]{10.0, 10.0}, new double[]{-5.0, -2.5}, 0.0,
                particleType, wellInfo);
        Particle2D trappedSecond = new Particle2D(
                new double[]{12.0, 11.0}, new double[]{5.0, 2.5}, 0.0,
                particleType, wellInfo);
        EventInfo lastEntry = new EventInfo(
                Collision.ENTER_WELL, Calendar.MINTIME, 0, 1, 0);
        EventInfo trappedExit = new EventInfo(
                Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        trappedFirst.predCol(trappedSecond, lastEntry, trappedExit);
        if (trappedExit.colType != Collision.EXIT_WELL) {
            throw new AssertionError(
                    "expected predicted 2D EXIT_WELL for trapped test but got "
                    + trappedExit.colType);
        }
        trappedFirst.collideWith(trappedSecond, trappedExit);
        if (trappedExit.colType != Collision.WELL_REFLECT) {
            throw new AssertionError("insufficient 2D exit energy should reflect inside the well");
        }
        printTwoDimensionalWellState(
                "2D trapped well reflection", trappedExit, trappedFirst, trappedSecond);
        System.out.println(
                "2D energy well PASS: entry, exit, trapped reflection, and tangential velocity");
    }

    private static void testTwoDimensionalAttractiveWallWell() {
        ParticleType particleType = new ParticleType(2.0, 0.5, Color.RED, "wall-test");
        SimulationInfo wallInfo = createSimulationInfo(
                particleType, 2, 20.0, 20.0, 20.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, false, 0.0, 0.0, true, 3.0, 0.0001);
        Particle2D entering = new Particle2D(
                new double[]{4.0, 8.0}, new double[]{1.5, -2.0}, 0.0,
                particleType, wallInfo);
        EventInfo entry = entering.predBoundaryCol(null, false);
        if (entry.colType != Collision.ENTER_GRAVITY_WELL) {
            throw new AssertionError(
                    "expected attractive wall entry but got collision type " + entry.colType);
        }
        assertClose("attractive wall entry time", entry.colTime, 2.5);
        entering.boundaryCollide(entry, null, new Thermostat(false));
        double velocityChange = Math.sqrt(
                Units.convert(Units.Energy.KILOJOULE_PER_MOLE,
                        Units.Energy.AMU_JOULE, 0.0001) * 2.0 / 2.0);
        assertClose("attractive wall entry y", entering.getY(), 3.0);
        assertClose("attractive wall entry y velocity", entering.getYVel(), -2.0 - velocityChange);

        Particle2D exiting = new Particle2D(
                new double[]{4.0, 2.0}, new double[]{1.5, 2.0}, 0.0,
                particleType, wallInfo);
        EventInfo exit = exiting.predBoundaryCol(null, false);
        if (exit.colType != Collision.EXIT_GRAVITY_WELL) {
            throw new AssertionError(
                    "expected attractive wall exit but got collision type " + exit.colType);
        }
        assertClose("attractive wall exit time", exit.colTime, 0.5);
        exiting.boundaryCollide(exit, null, new Thermostat(false));
        assertClose("attractive wall exit y", exiting.getY(), 3.0);
        assertClose("attractive wall exit y velocity", exiting.getYVel(), 2.0 - velocityChange);
        System.out.printf(Locale.ROOT,
                "Attractive wall well PASS: entry vy=%.15g exit vy=%.15g change=%.15g%n",
                entering.getYVel(), exiting.getYVel(), velocityChange);
    }

    private static void testTwoDimensionalWallHeatReservoir() {
        ParticleType particleType = new ParticleType(2.0, 0.5, Color.RED, "reservoir-test");
        SimulationInfo wallInfo = createSimulationInfo(
                particleType, 2, 20.0, 20.0, 20.0,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES,
                0.0, false, false, 0.0, 0.0,
                true, 3.0, 0.0001, true, 315.0);
        Particle2D particle = new Particle2D(
                new double[]{5.0, 2.0}, new double[]{3.0, -4.0}, 0.0,
                particleType, wallInfo);
        EventInfo wall = particle.predBoundaryCol(null, false);
        if (wall.colType != Collision.WALL || wall.side != Wall.BOTTOM) {
            throw new AssertionError("expected a lower-wall reservoir collision");
        }
        assertClose("heat-reservoir wall time", wall.colTime, 0.375);
        particle.boundaryCollide(wall, null, new Thermostat(false));

        double targetEnergyJoules = 2.0 * 1.3806504e-23 * 315.0 / 2.0;
        double targetEnergy = Units.convert(
                Units.Energy.JOULE, Units.Energy.AMU_JOULE, targetEnergyJoules);
        double maxEnergyChange = 0.5 * 2.0 * 4.0 * 4.0 * 0.1;
        double velocityChange = Math.sqrt(2.0 * maxEnergyChange / 2.0);
        assertClose("heat-reservoir wall x velocity", particle.getXVel(), 3.0);
        assertClose("heat-reservoir wall y velocity", particle.getYVel(), 4.0 + velocityChange);
        System.out.printf(Locale.ROOT,
                "Wall heat reservoir PASS: targetKE=%.15g post-collision vy=%.15g%n",
                targetEnergy, particle.getYVel());
    }

    private static void testOneDimensionalReaction() {
        ParticleType red = new ParticleType(1.0, 0.5, Color.RED, "reactant");
        ParticleType blue = new ParticleType(1.0, 0.5, Color.BLUE, "product");
        double forwardActivationEnergy = 1.0e-6;
        double reverseActivationEnergy = 0.25e-6;
        SimulationInfo reactionInfo = createReactionSimulationInfo(
                red, blue, forwardActivationEnergy, reverseActivationEnergy, false);
        Particle1D first = new Particle1D(
                new double[]{2.0}, new double[]{3.0}, 0.0, red, reactionInfo);
        Particle1D second = new Particle1D(
                new double[]{8.0}, new double[]{-1.0}, 0.0, red, reactionInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, null, collision);
        assertClose("reaction collision time", collision.colTime, 1.25);
        first.collideWith(second, collision);

        if (!first.getDisplayColor().equals(Color.BLUE)
                || !second.getDisplayColor().equals(Color.BLUE)) {
            throw new AssertionError("forward reaction did not convert both particles to blue");
        }
        double deltaEnergy = Units.convert(
                Units.Energy.KILOJOULE_PER_MOLE,
                Units.Energy.AMU_JOULE,
                forwardActivationEnergy - reverseActivationEnergy);
        double postRelativeSpeed = Math.sqrt(16.0 - 2.0 * deltaEnergy / 0.5);
        assertClose("reaction first velocity", first.getXVel(), (2.0 - postRelativeSpeed) / 2.0);
        assertClose("reaction second velocity", second.getXVel(), (2.0 + postRelativeSpeed) / 2.0);
        System.out.printf(Locale.ROOT,
                "1D reaction PASS: products=blue/blue velocities=(%.15g, %.15g)%n",
                first.getXVel(), second.getXVel());
    }

    private static void testOneDimensionalReverseReaction() {
        ParticleType red = new ParticleType(1.0, 0.5, Color.RED, "reactant");
        ParticleType blue = new ParticleType(1.0, 0.5, Color.BLUE, "product");
        double forwardActivationEnergy = 1.0e-6;
        double reverseActivationEnergy = 0.25e-6;
        SimulationInfo reactionInfo = createReactionSimulationInfo(
                red, blue, forwardActivationEnergy, reverseActivationEnergy, false);
        Particle1D first = new Particle1D(
                new double[]{2.0}, new double[]{3.0}, 0.0, blue, reactionInfo);
        Particle1D second = new Particle1D(
                new double[]{8.0}, new double[]{-1.0}, 0.0, blue, reactionInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, null, collision);
        first.collideWith(second, collision);

        if (!first.getDisplayColor().equals(Color.RED)
                || !second.getDisplayColor().equals(Color.RED)) {
            throw new AssertionError("reverse reaction did not convert both particles to red");
        }
        double deltaEnergy = Units.convert(
                Units.Energy.KILOJOULE_PER_MOLE,
                Units.Energy.AMU_JOULE,
                reverseActivationEnergy - forwardActivationEnergy);
        double postRelativeSpeed = Math.sqrt(16.0 - 2.0 * deltaEnergy / 0.5);
        assertClose("reverse reaction first velocity", first.getXVel(), (2.0 - postRelativeSpeed) / 2.0);
        assertClose("reverse reaction second velocity", second.getXVel(), (2.0 + postRelativeSpeed) / 2.0);
        System.out.printf(Locale.ROOT,
                "1D reverse reaction PASS: reactants=red/red velocities=(%.15g, %.15g)%n",
                first.getXVel(), second.getXVel());
    }

    private static void testSuppressedReverseReaction() {
        ParticleType red = new ParticleType(1.0, 0.5, Color.RED, "reactant");
        ParticleType blue = new ParticleType(1.0, 0.5, Color.BLUE, "product");
        SimulationInfo reactionInfo = createReactionSimulationInfo(
                red, blue, 1.0e-6, 0.25e-6, true);
        Particle1D first = new Particle1D(
                new double[]{2.0}, new double[]{3.0}, 0.0, blue, reactionInfo);
        Particle1D second = new Particle1D(
                new double[]{8.0}, new double[]{-1.0}, 0.0, blue, reactionInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first.predCol(second, null, collision);
        first.collideWith(second, collision);

        if (!first.getDisplayColor().equals(Color.BLUE)
                || !second.getDisplayColor().equals(Color.BLUE)) {
            throw new AssertionError("suppressed reverse reaction changed particle types");
        }
        assertClose("suppressed reverse first velocity", first.getXVel(), -1.0);
        assertClose("suppressed reverse second velocity", second.getXVel(), 3.0);
        System.out.println("1D suppressed reverse reaction PASS: products remain blue/blue");
    }

    private static SimulationInfo createReactionSimulationInfo(
            final ParticleType reactant,
            final ParticleType product,
            final double forwardActivationEnergy,
            final double reverseActivationEnergy,
            final boolean suppressReverse) {
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                    }
                    if ("getDimension".equals(name)) {
                        return 1;
                    }
                    if ("getArenaXSize".equals(name)) {
                        return 20.0;
                    }
                    if ("getNumberOfParticleTypes".equals(name)) {
                        return 2;
                    }
                    if ("getParticleType".equals(name)) {
                        return ((Integer) args[0]) == 0 ? reactant : product;
                    }
                    if ("getNumberOfParticles".equals(name)) {
                        return 1;
                    }
                    if ("getParticlePosition".equals(name)) {
                        return new double[]{((Integer) args[0]) == 0 ? 2.0 : 8.0, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return new double[]{((Integer) args[0]) == 0 ? 3.0 : -1.0, 0.0, 0.0};
                    }
                    if ("isReactionModeSelected".equals(name)) {
                        return true;
                    }
                    if ("getNumberOfReactionRelationships".equals(name)) {
                        return 1;
                    }
                    if ("getReactionRelationship".equals(name)) {
                        return new ReactionRelationship(
                                reactant, product, forwardActivationEnergy,
                                reverseActivationEnergy, false, suppressReverse);
                    }
                    if ("getRecordedStatistics".equals(name)) {
                        return new StatisticID[0];
                    }

                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) {
                        return false;
                    }
                    if (returnType == int.class) {
                        return 0;
                    }
                    if (returnType == double.class) {
                        return 0.0;
                    }
                    return null;
                });
        return new SimulationInfo(supplier);
    }

    private static void printTwoDimensionalWellState(
            String label, EventInfo event, Particle2D first, Particle2D second) {
        System.out.printf(Locale.ROOT,
                "%s: event=%d time=%.15g p1=(%.15g,%.15g) v1=(%.15g,%.15g) "
                        + "p2=(%.15g,%.15g) v2=(%.15g,%.15g)%n",
                label, event.colType, event.colTime,
                first.getX(), first.getY(), first.getXVel(), first.getYVel(),
                second.getX(), second.getY(), second.getXVel(), second.getYVel());
    }

    private static double[] unitVector(double x, double y, double z) {
        double magnitude = Math.sqrt(x * x + y * y + z * z);
        return new double[]{x / magnitude, y / magnitude, z / magnitude};
    }

    private static void assertTangentialVelocityPreserved(
            String label, double[] before, Particle3D after, double[] normal) {
        double[] actual = {after.getXVel(), after.getYVel(), after.getZVel()};
        double changeX = actual[0] - before[0];
        double changeY = actual[1] - before[1];
        double changeZ = actual[2] - before[2];
        double normalChange = changeX * normal[0]
                + changeY * normal[1]
                + changeZ * normal[2];
        assertClose(label + " tangential x", changeX - normalChange * normal[0], 0.0);
        assertClose(label + " tangential y", changeY - normalChange * normal[1], 0.0);
        assertClose(label + " tangential z", changeZ - normalChange * normal[2], 0.0);
    }

    private static void printThreeDimensionalWellState(
            String label, EventInfo event, Particle3D first, Particle3D second) {
        System.out.printf(Locale.ROOT,
                "%s: event=%d time=%.15g p1=(%.15g,%.15g,%.15g) "
                        + "v1=(%.15g,%.15g,%.15g) p2=(%.15g,%.15g,%.15g) "
                        + "v2=(%.15g,%.15g,%.15g)%n",
                label, event.colType, event.colTime,
                first.getX(), first.getY(), first.getZ(),
                first.getXVel(), first.getYVel(), first.getZVel(),
                second.getX(), second.getY(), second.getZ(),
                second.getXVel(), second.getYVel(), second.getZVel());
    }

    private static void testTwoDimensionalParticleCollision() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo reflectingInfo = createReflectingSimulationInfo(
                particleType, 2, 10.0, 10.0, 10.0);
        Particle2D first = new Particle2D(
                new double[]{0.0, 0.0}, new double[]{1.0, 0.0}, 0.0,
                particleType, reflectingInfo);
        Particle2D second = new Particle2D(
                new double[]{5.0, 1.0}, new double[]{-1.0, 0.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        first.predCol(second, null, collision);
        assertClose("2D particle collision time", collision.colTime, (5.0 - Math.sqrt(3.0)) / 2.0);
        first.collideWith(second, collision);
        assertClose("2D first x velocity", first.getXVel(), -0.5);
        assertClose("2D first y velocity", first.getYVel(), -Math.sqrt(3.0) / 2.0);
        assertClose("2D second x velocity", second.getXVel(), 0.5);
        assertClose("2D second y velocity", second.getYVel(), Math.sqrt(3.0) / 2.0);
        System.out.printf(Locale.ROOT,
                "2D particle collision PASS: time=%.12f velocities=(%.12f, %.12f), (%.12f, %.12f)%n",
                collision.colTime, first.getXVel(), first.getYVel(),
                second.getXVel(), second.getYVel());
    }

    private static void testThreeDimensionalParticleCollision() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo reflectingInfo = createReflectingSimulationInfo(
                particleType, 3, 10.0, 10.0, 10.0);
        Particle3D first = new Particle3D(
                new double[]{0.0, 0.0, 0.0}, new double[]{1.0, 0.0, 0.0}, 0.0,
                particleType, reflectingInfo);
        Particle3D second = new Particle3D(
                new double[]{5.0, 1.0, 1.0}, new double[]{-1.0, 0.0, 0.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        first.predCol(second, null, collision);
        assertClose("3D particle collision time", collision.colTime, (5.0 - Math.sqrt(2.0)) / 2.0);
        first.collideWith(second, collision);
        assertClose("3D first x velocity", first.getXVel(), 0.0);
        assertClose("3D first y velocity", first.getYVel(), -Math.sqrt(2.0) / 2.0);
        assertClose("3D first z velocity", first.getZVel(), -Math.sqrt(2.0) / 2.0);
        assertClose("3D second x velocity", second.getXVel(), 0.0);
        assertClose("3D second y velocity", second.getYVel(), Math.sqrt(2.0) / 2.0);
        assertClose("3D second z velocity", second.getZVel(), Math.sqrt(2.0) / 2.0);
        System.out.printf(Locale.ROOT,
                "3D particle collision PASS: time=%.12f velocities=(%.12f, %.12f, %.12f), (%.12f, %.12f, %.12f)%n",
                collision.colTime, first.getXVel(), first.getYVel(), first.getZVel(),
                second.getXVel(), second.getYVel(), second.getZVel());
    }

    private static void testPeriodicParticleCollisionAcrossBoundary() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo periodicInfo = createSimulationInfo(
                particleType, 1, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.PERIODIC_BOUNDARIES);
        Particle1D first = new Particle1D(
                new double[]{2.0}, new double[]{-1.0}, 0.0,
                particleType, periodicInfo);
        Particle1D second = new Particle1D(
                new double[]{9.5}, new double[]{1.0}, 0.0,
                particleType, periodicInfo);
        EventInfo collision = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);

        first.predCol(second, null, collision);
        assertClose("periodic collision time", collision.colTime, 0.25);
        first.collideWith(second, collision);
        assertClose("periodic first velocity", first.getXVel(), 1.0);
        assertClose("periodic second velocity", second.getXVel(), -1.0);

        SimulationInfo periodic2DInfo = createSimulationInfo(
                particleType, 2, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.PERIODIC_BOUNDARIES);
        Particle2D first2D = new Particle2D(
                new double[]{2.0, 5.0}, new double[]{-1.0, 0.0}, 0.0,
                particleType, periodic2DInfo);
        Particle2D second2D = new Particle2D(
                new double[]{9.5, 5.0}, new double[]{1.0, 0.0}, 0.0,
                particleType, periodic2DInfo);
        EventInfo collision2D = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first2D.predCol(second2D, null, collision2D);
        assertClose("2D periodic collision time", collision2D.colTime, 0.25);
        first2D.collideWith(second2D, collision2D);
        assertClose("2D periodic first velocity", first2D.getXVel(), 1.0);
        assertClose("2D periodic second velocity", second2D.getXVel(), -1.0);

        SimulationInfo periodic3DInfo = createSimulationInfo(
                particleType, 3, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.PERIODIC_BOUNDARIES);
        Particle3D first3D = new Particle3D(
                new double[]{2.0, 5.0, 5.0}, new double[]{-1.0, 0.0, 0.0}, 0.0,
                particleType, periodic3DInfo);
        Particle3D second3D = new Particle3D(
                new double[]{9.5, 5.0, 5.0}, new double[]{1.0, 0.0, 0.0}, 0.0,
                particleType, periodic3DInfo);
        EventInfo collision3D = new EventInfo(Collision.PARTICLE, Calendar.MAXTIME, 0, 1, 0);
        first3D.predCol(second3D, null, collision3D);
        assertClose("3D periodic collision time", collision3D.colTime, 0.25);
        first3D.collideWith(second3D, collision3D);
        assertClose("3D periodic first velocity", first3D.getXVel(), 1.0);
        assertClose("3D periodic second velocity", second3D.getXVel(), -1.0);
        System.out.println(
                "Periodic image collision PASS in 1D/2D/3D: time=0.25 velocities=(1.0, -1.0)");
    }

    private static void testOneDimensionalIsothermalPistonAndThermostat() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "piston-test");
        SimulationInfo simulationInfo = createSimulationInfo(
                particleType, 1, 20.0, 0.0, 0.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Particle1D particle = new Particle1D(
                new double[]{5.0}, new double[]{1.0}, 0.0,
                particleType, simulationInfo);
        Piston piston = new Piston(0.0, 0.0, 0.5, simulationInfo);
        piston.setSpeed(2.0);
        piston.setTargetLevel(0.5);
        Thermostat thermostat = new Thermostat(true);
        thermostat.setThermostatController(new WallController());

        EventInfo pistonEvent = particle.predPistonCol(piston);
        if (pistonEvent.colType != Collision.PISTON) {
            throw new AssertionError("expected piston event, got " + pistonEvent.colType);
        }
        assertClose("Java piston event time", pistonEvent.colTime, 14.0 / 3.0);
        particle.boundaryCollide(pistonEvent, piston, thermostat);
        assertClose("Java piston impact position", particle.getX(), 29.0 / 3.0);
        assertClose("Java piston impact velocity", particle.getXVel(), -5.0);
        assertCloseRelative(
                "Java piston accumulated deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));

        double wallTime = pistonEvent.colTime + (particle.getX() - particle.getRadius()) / 5.0;
        EventInfo wallEvent = new EventInfo(
                Collision.WALL, wallTime, 0, 0, Wall.LEFT);
        particle.boundaryCollide(wallEvent, piston, thermostat);
        assertClose("Java thermostat wall velocity", particle.getXVel(), Math.sqrt(12.5));
        assertCloseRelative(
                "Java post-wall accumulated deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 5.75));

        System.out.printf(Locale.ROOT,
                "Isothermal piston: event=%.15g x=%.15g vx=%.15g deltaKE=%.15g J%n",
                pistonEvent.colTime, 29.0 / 3.0, -5.0,
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));
        System.out.printf(Locale.ROOT,
                "Thermostat wall: event=%.15g x=%.15g vx=%.15g deltaKE=%.15g J%n",
                wallTime, particle.getX(), particle.getXVel(), thermostat.getDeltaKE());
    }

    private static void testOneDimensionalPistonEventOrdering() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "piston-test");
        SimulationInfo simulationInfo = createSimulationInfo(
                particleType, 1, 20.0, 0.0, 0.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Piston piston = new Piston(0.0, 0.0, 0.5, simulationInfo);
        piston.setSpeed(2.0);
        piston.setTargetLevel(0.0);

        // The piston moves away, stops at x=20 at t=5, and is caught at t=14.
        // That is also when the particle reaches the right wall. The Java
        // boundary predictor keeps the wall event on an exact time tie.
        Particle1D catching = new Particle1D(
                new double[]{5.0}, new double[]{1.0}, 0.0,
                particleType, simulationInfo);
        EventInfo pistonEvent = catching.predPistonCol(piston);
        assertClose("Java piston stop then catch time", pistonEvent.colTime, 14.0);
        EventInfo selected = catching.predBoundaryCol(piston, false);
        if (selected.colType != Collision.WALL || selected.side != Wall.RIGHT) {
            throw new AssertionError(
                    "wall should win an exact piston/wall tie, got type="
                    + selected.colType + " side=" + selected.side);
        }
        assertClose("Java piston/wall tied event time", selected.colTime, 14.0);
        Calendar calendar = new Calendar(1);
        EventInfo scheduled = queueBoundaryEvent(calendar, selected, Collision.PISTON_ALL);
        if (scheduled.colType != Collision.WALL || scheduled.side != Wall.RIGHT) {
            throw new AssertionError("Java calendar should schedule the right wall at the tie");
        }
        assertClose("Java calendar piston/wall tie time", scheduled.colTime, 14.0);
        catching.boundaryCollide(scheduled, piston, new Thermostat(false));
        assertClose("Java 1D scheduled wall position", catching.getX(), 19.0);
        assertClose("Java 1D scheduled wall velocity", catching.getXVel(), -1.0);

        // A particle moving left separates from the right-moving piston, so
        // its only predicted event is the left arena wall.
        Particle1D departing = new Particle1D(
                new double[]{5.0}, new double[]{-1.0}, 0.0,
                particleType, simulationInfo);
        EventInfo noPistonEvent = departing.predPistonCol(piston);
        if (noPistonEvent.colTime != Calendar.MAXTIME) {
            throw new AssertionError("particle moving away should have no piston event");
        }
        EventInfo leftWall = departing.predBoundaryCol(piston, false);
        if (leftWall.colType != Collision.WALL || leftWall.side != Wall.LEFT) {
            throw new AssertionError("expected the departing particle's left-wall event");
        }
        assertClose("Java departing particle wall time", leftWall.colTime, 4.0);
        departing.boundaryCollide(leftWall, piston, new Thermostat(false));
        assertClose("Java 1D departing wall position", departing.getX(), 1.0);
        assertClose("Java 1D departing wall velocity", departing.getXVel(), 1.0);
        piston.MoveToTime(14.0);
        EventInfo afterTiePrediction = catching.predBoundaryCol(piston, false);
        EventInfo afterTieScheduled = queueBoundaryEvent(
                calendar, afterTiePrediction, Collision.PARTICLE_1);
        if (afterTieScheduled.colType != Collision.WALL || afterTieScheduled.side != Wall.LEFT) {
            throw new AssertionError("Java calendar should refresh the next left-wall event");
        }
        assertClose("Java rescheduled wall after piston tie", afterTieScheduled.colTime, 32.0);

        SimulationInfo simulationInfo2D = createSimulationInfo(
                particleType, 2, 20.0, 20.0, 0.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Piston piston2D = new Piston(0.0, 0.0, 0.5, simulationInfo2D);
        piston2D.setSpeed(2.0);
        piston2D.setTargetLevel(0.0);
        Particle2D catching2D = new Particle2D(
                new double[]{5.0, 5.0}, new double[]{0.0, 1.0}, 0.0,
                particleType, simulationInfo2D);
        EventInfo pistonEvent2D = catching2D.predPistonCol(piston2D);
        assertClose("Java 2D piston stop then catch time", pistonEvent2D.colTime, 14.0);
        EventInfo selected2D = catching2D.predBoundaryCol(piston2D, false);
        if (selected2D.colType != Collision.WALL || selected2D.side != Wall.TOP) {
            throw new AssertionError("2D top wall should win exact piston tie");
        }
        assertClose("Java 2D piston/wall tie time", selected2D.colTime, 14.0);
        Calendar calendar2D = new Calendar(1);
        EventInfo scheduled2D = queueBoundaryEvent(
                calendar2D, selected2D, Collision.PISTON_ALL);
        assertClose("Java 2D calendar tie time", scheduled2D.colTime, 14.0);
        catching2D.boundaryCollide(scheduled2D, piston2D, new Thermostat(false));
        assertClose("Java 2D scheduled wall y", catching2D.getY(), 19.0);
        assertClose("Java 2D scheduled wall vy", catching2D.getYVel(), -1.0);
        Particle2D departing2D = new Particle2D(
                new double[]{5.0, 5.0}, new double[]{0.0, -1.0}, 0.0,
                particleType, simulationInfo2D);
        if (departing2D.predPistonCol(piston2D).colTime != Calendar.MAXTIME) {
            throw new AssertionError("2D particle moving away should have no piston event");
        }
        EventInfo bottomWall2D = departing2D.predBoundaryCol(piston2D, false);
        if (bottomWall2D.colType != Collision.WALL || bottomWall2D.side != Wall.BOTTOM) {
            throw new AssertionError("expected 2D bottom-wall event");
        }
        assertClose("Java 2D departing wall time", bottomWall2D.colTime, 4.0);
        departing2D.boundaryCollide(bottomWall2D, piston2D, new Thermostat(false));
        assertClose("Java 2D departing wall y", departing2D.getY(), 1.0);
        assertClose("Java 2D departing wall vy", departing2D.getYVel(), 1.0);
        piston2D.MoveToTime(14.0);

        SimulationInfo simulationInfo3D = createSimulationInfo(
                particleType, 3, 20.0, 20.0, 20.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Piston piston3D = new Piston(0.0, 0.0, 0.5, simulationInfo3D);
        piston3D.setSpeed(2.0);
        piston3D.setTargetLevel(0.0);
        Particle3D catching3D = new Particle3D(
                new double[]{5.0, 5.0, 5.0}, new double[]{0.0, 1.0, 0.0}, 0.0,
                particleType, simulationInfo3D);
        EventInfo pistonEvent3D = catching3D.predPistonCol(piston3D);
        assertClose("Java 3D piston stop then catch time", pistonEvent3D.colTime, 14.0);
        EventInfo selected3D = catching3D.predBoundaryCol(piston3D, false);
        if (selected3D.colType != Collision.WALL || selected3D.side != Wall.TOP) {
            throw new AssertionError("3D top wall should win exact piston tie");
        }
        assertClose("Java 3D piston/wall tie time", selected3D.colTime, 14.0);
        Calendar calendar3D = new Calendar(1);
        EventInfo scheduled3D = queueBoundaryEvent(
                calendar3D, selected3D, Collision.PISTON_ALL);
        assertClose("Java 3D calendar tie time", scheduled3D.colTime, 14.0);
        catching3D.boundaryCollide(scheduled3D, piston3D, new Thermostat(false));
        assertClose("Java 3D scheduled wall y", catching3D.getY(), 19.0);
        assertClose("Java 3D scheduled wall vy", catching3D.getYVel(), -1.0);
        Particle3D departing3D = new Particle3D(
                new double[]{5.0, 5.0, 5.0}, new double[]{0.0, -1.0, 0.0}, 0.0,
                particleType, simulationInfo3D);
        if (departing3D.predPistonCol(piston3D).colTime != Calendar.MAXTIME) {
            throw new AssertionError("3D particle moving away should have no piston event");
        }
        EventInfo bottomWall3D = departing3D.predBoundaryCol(piston3D, false);
        if (bottomWall3D.colType != Collision.WALL || bottomWall3D.side != Wall.BOTTOM) {
            throw new AssertionError("expected 3D bottom-wall event");
        }
        assertClose("Java 3D departing wall time", bottomWall3D.colTime, 4.0);
        departing3D.boundaryCollide(bottomWall3D, piston3D, new Thermostat(false));
        assertClose("Java 3D departing wall y", departing3D.getY(), 1.0);
        assertClose("Java 3D departing wall vy", departing3D.getYVel(), 1.0);
        piston3D.MoveToTime(14.0);

        System.out.println(
                "Piston event ordering PASS: 1D/2D/3D stopped-piston ties select the wall; "
                + "departing particles have no piston event");
    }

    private static EventInfo queueBoundaryEvent(
            Calendar calendar, EventInfo prediction, int updateAction) {
        calendar.MarkEventToUpdate(new EventInfo(updateAction));
        calendar.Update(
                prediction.colType,
                prediction.part1,
                prediction.part2,
                prediction.side,
                prediction.colTime,
                prediction.particlesInvolved);
        calendar.FindMinimum();
        return calendar.NextEvent();
    }

    private static void testPhysicsAdvanceLoopAfterPistonTargetChanges() {
        final ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "loop-test");
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.MOVABLE_PISTON;
                    }
                    if ("getDimension".equals(name)) {
                        return 1;
                    }
                    if ("getArenaXSize".equals(name)) {
                        return 50.0;
                    }
                    if ("getNumberOfParticleTypes".equals(name)) {
                        return 1;
                    }
                    if ("getParticleType".equals(name)) {
                        return particleType;
                    }
                    if ("getNumberOfParticles".equals(name)) {
                        return 2;
                    }
                    if ("getParticlePosition".equals(name)) {
                        return ((Integer) args[1]) == 0
                                ? new double[]{10.0, 0.0, 0.0}
                                : new double[]{24.0, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return ((Integer) args[1]) == 0
                                ? new double[]{4.0, 0.0, 0.0}
                                : new double[]{0.0, 0.0, 0.0};
                    }
                    if ("getRecordedStatistics".equals(name)) {
                        return new StatisticID[0];
                    }

                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) {
                        return false;
                    }
                    if (returnType == int.class) {
                        return 0;
                    }
                    if (returnType == double.class) {
                        return 0.0;
                    }
                    return null;
                });
        SimulationInfo simulationInfo = new SimulationInfo(supplier);
        simulationInfo.maxPistonLevel = 0.5;
        Physics physics = new Physics(simulationInfo, new StatSettingsInfo());

        physics.AdjustPistonLevel(
                0.4, Piston.PistonMode.ADIABATIC, 1.0);
        physics.setFrameDuration(4.0, Time.SECOND);
        physics.advanceToNextFrame();
        physics.advanceToNextFrame();

        Particle[] particlesAtFour = physics.getParticles();
        assertClose("full-loop t=4 first particle x", particlesAtFour[0].getX(), 22.0);
        assertClose("full-loop t=4 first particle vx", particlesAtFour[0].getXVel(), 0.0);
        assertClose("full-loop t=4 second particle x", particlesAtFour[1].getX(), 28.0);
        assertClose("full-loop t=4 second particle vx", particlesAtFour[1].getXVel(), 4.0);
        assertClose("full-loop t=4 piston x", physics.getPiston().getPosition(), 46.0);

        physics.AdjustPistonLevel(
                0.5, Piston.PistonMode.ADIABATIC, 1.0);
        physics.setFrameDuration(11.0, Time.SECOND);
        physics.advanceToNextFrame();

        Particle[] particlesAtFifteen = physics.getParticles();
        assertClose("full-loop t=15 first particle x", particlesAtFifteen[0].getX(), 8.0);
        assertClose("full-loop t=15 first particle vx", particlesAtFifteen[0].getXVel(), 6.0);
        assertClose("full-loop t=15 second particle x", particlesAtFifteen[1].getX(), 24.0);
        assertClose("full-loop t=15 second particle vx", particlesAtFifteen[1].getXVel(), 0.0);
        assertClose("full-loop t=15 piston x", physics.getPiston().getPosition(), 35.0);

        System.out.println(
                "Physics.advanceToTime multi-particle piston target-change PASS: "
                + "t=4 p=(22,28) v=(0,4) piston=46; "
                + "t=15 p=(8,24) v=(6,0) piston=35");
    }

    private static void testPhysicsAdvanceLoopIsothermalPistonAndThermostat() {
        final double epsilon = 1.0e-8;
        final double pistonTime = 14.0 / 3.0;
        final double wallTime = 6.4;
        final double pistonDeltaKE = Units.convert(
                Energy.AMU_JOULE, Energy.JOULE, 12.0);
        final double wallDeltaKE = Units.convert(
                Energy.AMU_JOULE, Energy.JOULE, 5.75);
        for (int dimension : new int[]{1, 2, 3}) {
            final ParticleType particleType = new ParticleType(
                    1.0, 1.0, Color.RED, "isothermal-loop");
            final int pistonAxis = dimension == 1 ? 0 : 1;
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.MOVABLE_PISTON;
                        }
                        if ("getDimension".equals(name)) return dimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 20.0;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return 1;
                        if ("getParticlePosition".equals(name)) {
                            return dimension == 1
                                    ? new double[]{5.0, 0.0, 0.0}
                                    : dimension == 2
                                            ? new double[]{5.0, 5.0, 0.0}
                                            : new double[]{5.0, 5.0, 5.0};
                        }
                        if ("getParticleVelocity".equals(name)) {
                            return dimension == 1
                                    ? new double[]{1.0, 0.0, 0.0}
                                    : dimension == 2
                                            ? new double[]{0.5, 1.0, 0.0}
                                            : new double[]{0.5, 1.0, 0.25};
                        }
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            SimulationInfo simulationInfo = new SimulationInfo(supplier);
            simulationInfo.maxPistonLevel = 0.5;
            Physics physics = new Physics(simulationInfo, new StatSettingsInfo());
            physics.AdjustPistonLevel(
                    0.5, Piston.PistonMode.ISOTHERMAL, 2.0);
            physics.advanceToNextFrame();

            physics.setFrameDuration(pistonTime - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle particle = physics.getParticles()[0];
            assertClose("isothermal piston not early " + dimension + "D",
                    physics.getTime(), pistonTime - epsilon);
            assertClose("pre-piston velocity " + dimension + "D",
                    velocityAxis(particle, pistonAxis), 1.0);
            assertCloseRelative("pre-piston thermostat energy " + dimension + "D",
                    physics.getThermostat().getDeltaKE(), 0.0);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("isothermal piston time " + dimension + "D",
                    physics.getTime(), pistonTime + epsilon);
            assertClose("isothermal piston normal velocity " + dimension + "D",
                    velocityAxis(particle, pistonAxis), -5.0);
            assertCloseRelative("isothermal piston accumulated energy " + dimension + "D",
                    physics.getThermostat().getDeltaKE(), pistonDeltaKE);

            physics.setFrameDuration(wallTime - pistonTime - 2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("thermostat wall not early " + dimension + "D",
                    physics.getTime(), wallTime - epsilon);
            assertClose("pre-wall normal velocity " + dimension + "D",
                    velocityAxis(particle, pistonAxis), -5.0);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            double thermostatWallVelocity = Math.sqrt(12.5);
            assertClose("thermostat wall time " + dimension + "D",
                    physics.getTime(), wallTime + epsilon);
            assertClose("thermostat wall normal velocity " + dimension + "D",
                    velocityAxis(particle, pistonAxis), thermostatWallVelocity);
            assertCloseRelative("post-wall accumulated energy " + dimension + "D",
                    physics.getThermostat().getDeltaKE(), wallDeltaKE);
            if (dimension == 1) {
                assertClose("1D thermostat wall position", particle.getX(),
                        1.0 + thermostatWallVelocity * epsilon);
            } else {
                assertClose("multi-D thermostat wall x",
                        particle.getX(), 8.2 + 0.5 * epsilon);
                assertClose("multi-D thermostat wall y",
                        particle.getY(), 1.0 + thermostatWallVelocity * epsilon);
                if (dimension == 3) {
                    assertClose("3D thermostat wall z",
                            particle.getZ(), 6.6 + 0.25 * epsilon);
                }
            }
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD isothermal-piston/thermostat PASS: "
                            + "piston=%.12f wall=%.12f deltaKE=%.12g J%n",
                    dimension, pistonTime, wallTime,
                    physics.getThermostat().getDeltaKE());
        }
    }

    private static void testPhysicsAdvanceLoopExactPistonWallTie() {
        final double epsilon = 1.0e-8;
        for (int dimension : new int[]{1, 2, 3}) {
            final ParticleType particleType = new ParticleType(
                    1.0, 1.0, Color.RED, "piston-wall-tie-loop");
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.MOVABLE_PISTON;
                        }
                        if ("getDimension".equals(name)) return dimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 20.0;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return 1;
                        if ("getParticlePosition".equals(name)) {
                            return dimension == 1
                                    ? new double[]{5.0, 0.0, 0.0}
                                    : dimension == 2
                                            ? new double[]{5.0, 5.0, 0.0}
                                            : new double[]{5.0, 5.0, 5.0};
                        }
                        if ("getParticleVelocity".equals(name)) {
                            return dimension == 1
                                    ? new double[]{1.0, 0.0, 0.0}
                                    : new double[]{0.0, 1.0, 0.0};
                        }
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            SimulationInfo simulationInfo = new SimulationInfo(supplier);
            simulationInfo.maxPistonLevel = 0.5;
            Physics physics = new Physics(simulationInfo, new StatSettingsInfo());
            physics.getPiston().setCurLevel(0.5);
            physics.AdjustPistonLevel(0.0, Piston.PistonMode.ADIABATIC, 2.0);
            physics.advanceToNextFrame();

            physics.setFrameDuration(14.0 - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle particle = physics.getParticles()[0];
            assertClose("piston/wall tie not early " + dimension + "D",
                    physics.getTime(), 14.0 - epsilon);
            assertClose("piston/wall pre-tie position " + dimension + "D",
                    positionAxis(particle, dimension == 1 ? 0 : 1), 19.0 - epsilon);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("piston/wall tie time " + dimension + "D",
                    physics.getTime(), 14.0 + epsilon);
            assertClose("wall wins piston tie " + dimension + "D",
                    velocityAxis(particle, dimension == 1 ? 0 : 1), -1.0);
            assertClose("post-tie position " + dimension + "D",
                    positionAxis(particle, dimension == 1 ? 0 : 1), 19.0 - epsilon);

            physics.setFrameDuration(18.0 - 2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("rescheduled wall not early " + dimension + "D",
                    physics.getTime(), 32.0 - epsilon);
            assertClose("before rescheduled wall position " + dimension + "D",
                    positionAxis(particle, dimension == 1 ? 0 : 1), 1.0 + epsilon);
            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("rescheduled wall time " + dimension + "D",
                    physics.getTime(), 32.0 + epsilon);
            assertClose("rescheduled wall velocity " + dimension + "D",
                    velocityAxis(particle, dimension == 1 ? 0 : 1), 1.0);
            assertClose("rescheduled wall position " + dimension + "D",
                    positionAxis(particle, dimension == 1 ? 0 : 1), 1.0 + epsilon);
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD exact piston/wall tie PASS: "
                            + "tie=14 next wall=32 final normal velocity=1%n",
                    dimension);
        }
    }

    private static void testPhysicsAdvanceLoopSimultaneousCornerWallCollisions() {
        final double epsilon = 1.0e-8;
        for (int dimension = 2; dimension <= 3; dimension++) {
            final int currentDimension = dimension;
            final ParticleType particleType = new ParticleType(
                    1.0, 0.5, Color.RED, "corner-wall-loop");
            final double[] position = {8.5, 8.5, 8.5};
            final double[] velocity = {1.0, 1.0, 1.0};
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                        }
                        if ("getDimension".equals(name)) return currentDimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 10.0;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return 1;
                        if ("getParticlePosition".equals(name)) return position;
                        if ("getParticleVelocity".equals(name)) return velocity;
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
            physics.advanceToNextFrame();
            physics.setFrameDuration(1.0 - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle beforeCorner = physics.getParticles()[0];
            assertClose("corner wall event not processed early " + dimension + "D",
                    physics.getTime(), 1.0 - epsilon);
            for (int axis = 0; axis < dimension; axis++) {
                assertClose("corner pre-impact velocity " + dimension + "D axis " + axis,
                        velocityAxis(beforeCorner, axis), 1.0);
            }

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle afterCorner = physics.getParticles()[0];
            for (int axis = 0; axis < dimension; axis++) {
                assertClose("corner reflected velocity " + dimension + "D axis " + axis,
                        velocityAxis(afterCorner, axis), -1.0);
                assertClose("corner reflected position " + dimension + "D axis " + axis,
                        positionAxis(afterCorner, axis), 9.5 - epsilon);
            }
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD simultaneous corner-wall impacts PASS: "
                            + "%d tied axes reflected and rescheduled%n",
                    dimension, dimension);
        }
    }

    private static void testPhysicsAdvanceLoopForSimultaneousParticleCollisions() {
        for (int dimension : new int[]{2, 3}) {
            final ParticleType particleType = new ParticleType(
                    1.0, 1.0, Color.RED, "simultaneous-collision-loop");
            final double[][] positions = dimension == 2
                    ? new double[][]{
                        {2.0, 2.0, 0.0}, {7.0, 3.0, 0.0},
                        {2.0, 10.0, 0.0}, {7.0, 11.0, 0.0}}
                    : new double[][]{
                        {2.0, 2.0, 2.0}, {7.0, 3.0, 3.0},
                        {2.0, 10.0, 10.0}, {7.0, 11.0, 11.0}};
            final double[][] velocities = dimension == 2
                    ? new double[][]{
                        {1.0, 0.0, 0.0}, {-1.0, 0.0, 0.0},
                        {1.0, 0.0, 0.0}, {-1.0, 0.0, 0.0}}
                    : new double[][]{
                        {1.0, 0.0, 0.0}, {-1.0, 0.0, 0.0},
                        {1.0, 0.0, 0.0}, {-1.0, 0.0, 0.0}};
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                        }
                        if ("getDimension".equals(name)) {
                            return dimension;
                        }
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) {
                            return 20.0;
                        }
                        if ("getNumberOfParticleTypes".equals(name)) {
                            return 1;
                        }
                        if ("getParticleType".equals(name)) {
                            return particleType;
                        }
                        if ("getNumberOfParticles".equals(name)) {
                            return positions.length;
                        }
                        if ("getParticlePosition".equals(name)) {
                            return positions[(Integer) args[1]];
                        }
                        if ("getParticleVelocity".equals(name)) {
                            return velocities[(Integer) args[1]];
                        }
                        if ("getRecordedStatistics".equals(name)) {
                            return new StatisticID[0];
                        }
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            Physics physics = new Physics(
                    new SimulationInfo(supplier), new StatSettingsInfo());
            double collisionTime = dimension == 2
                    ? (5.0 - Math.sqrt(3.0)) / 2.0
                    : (5.0 - Math.sqrt(2.0)) / 2.0;
            double epsilon = 1.0e-8;
            physics.setFrameDuration(collisionTime - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            physics.advanceToNextFrame();

            Particle[] beforeCollision = physics.getParticles();
            for (int i = 0; i < beforeCollision.length; i++) {
                assertClose("simultaneous collision must not occur early " + dimension
                                + "D particle " + i,
                        beforeCollision[i].getXVel(), velocities[i][0]);
            }

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] afterCollision = physics.getParticles();
            double[] expectedY = dimension == 2
                    ? new double[]{-Math.sqrt(3.0) / 2.0, Math.sqrt(3.0) / 2.0,
                        -Math.sqrt(3.0) / 2.0, Math.sqrt(3.0) / 2.0}
                    : new double[]{-Math.sqrt(2.0) / 2.0, Math.sqrt(2.0) / 2.0,
                        -Math.sqrt(2.0) / 2.0, Math.sqrt(2.0) / 2.0};
            double[] expectedX = dimension == 2
                    ? new double[]{-0.5, 0.5, -0.5, 0.5}
                    : new double[]{0.0, 0.0, 0.0, 0.0};
            for (int i = 0; i < afterCollision.length; i++) {
                assertClose("simultaneous collision x velocity " + dimension
                                + "D particle " + i,
                        afterCollision[i].getXVel(), expectedX[i]);
                assertClose("simultaneous collision y velocity " + dimension
                                + "D particle " + i,
                        afterCollision[i].getYVel(), expectedY[i]);
                if (dimension == 3) {
                    assertClose("simultaneous collision z velocity particle " + i,
                            afterCollision[i].getZVel(), expectedY[i]);
                }
            }
            assertClose("full-loop collision time " + dimension + "D",
                    physics.getTime(), collisionTime + epsilon);
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD simultaneous particle collisions PASS: "
                            + "predicted time=%.12f; both pairs processed%n",
                    dimension, collisionTime);
        }
    }

    private static void testPhysicsAdvanceLoopParticleCollisionTiedWithDivider() {
        final double scale = 1.0e-9;
        final double epsilon = 1.0e-8;
        final double radius = 0.5 * scale;
        final double dividerHalfWidth = scale;
        final double leftContact = 10.0 * scale - dividerHalfWidth - radius;
        final double startX = 7.5 * scale;
        final double xSpeed = leftContact - startX;
        final double initialGap = Math.nextDown(2.0 * scale);
        final double approachSpeed = Math.nextDown(Math.nextDown(scale));

        for (int dimension : new int[]{2, 3}) {
            final int currentDimension = dimension;
            final ParticleType particleType = new ParticleType(
                    1.0, radius, Color.RED, "particle-divider-tie");
            final double[][] positions = dimension == 2
                    ? new double[][]{
                        {startX, 4.0 * scale, 0.0},
                        {startX, 4.0 * scale + initialGap, 0.0}}
                    : new double[][]{
                        {startX, 4.0 * scale, 10.0 * scale},
                        {startX, 4.0 * scale + initialGap, 10.0 * scale}};
            final double[][] velocities = dimension == 2
                    ? new double[][]{
                        {xSpeed, 0.0, 0.0}, {xSpeed, -approachSpeed, 0.0}}
                    : new double[][]{
                        {xSpeed, 0.0, 0.0}, {xSpeed, -approachSpeed, 0.0}};
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.DIVIDED_ARENA;
                        }
                        if ("getDimension".equals(name)) return currentDimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 20.0 * scale;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return positions.length;
                        if ("getParticlePosition".equals(name)) {
                            return positions[(Integer) args[1]];
                        }
                        if ("getParticleVelocity".equals(name)) {
                            return velocities[(Integer) args[1]];
                        }
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
            physics.advanceToNextFrame();
            physics.setFrameDuration(1.0 - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] beforeTie = physics.getParticles();
            for (int index = 0; index < beforeTie.length; index++) {
                assertClose("particle/divider tie not early " + dimension + "D particle " + index,
                        velocityAxis(beforeTie[index], 0) / scale,
                        xSpeed / scale);
            }

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] afterTie = physics.getParticles();
            for (int index = 0; index < afterTie.length; index++) {
                assertClose("particle/divider reflected vx " + dimension + "D particle " + index,
                        velocityAxis(afterTie[index], 0) / scale,
                        -xSpeed / scale);
                assertClose("particle/divider reflected x " + dimension + "D particle " + index,
                        positionAxis(afterTie[index], 0) / scale,
                        leftContact / scale - (xSpeed / scale) * epsilon);
            }
            assertClose("particle/divider collision exchanged vy " + dimension + "D first",
                    velocityAxis(afterTie[0], 1) / scale,
                    -approachSpeed / scale);
            assertClose("particle/divider collision exchanged vy " + dimension + "D second",
                    velocityAxis(afterTie[1], 1) / scale, 0.0);
            assertClose("particle/divider collision final y " + dimension + "D first",
                    positionAxis(afterTie[0], 1) / scale,
                    4.0 - (approachSpeed / scale) * epsilon);
            assertClose("particle/divider collision final y " + dimension + "D second",
                    positionAxis(afterTie[1], 1) / scale,
                    (4.0 * scale + initialGap) / scale - approachSpeed / scale);
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD particle/divider exact tie PASS: "
                            + "pair collision and both divider reflections processed%n",
                    dimension);
        }
    }

    private static void testPhysicsAdvanceLoopThreeParticleSimultaneousCollision() {
        final double epsilon = 1.0e-8;
        final ParticleType particleType = new ParticleType(
                1.0, 0.5, Color.RED, "three-particle-tie");
        final double[][] positions = {
            {2.0, 0.0, 0.0}, {4.0, 0.0, 0.0}, {6.0, 0.0, 0.0}};
        final double[][] velocities = {
            {1.0, 0.0, 0.0}, {0.0, 0.0, 0.0}, {-1.0, 0.0, 0.0}};
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                    }
                    if ("getDimension".equals(name)) return 1;
                    if ("getArenaXSize".equals(name)) return 20.0;
                    if ("getNumberOfParticleTypes".equals(name)) return 1;
                    if ("getParticleType".equals(name)) return particleType;
                    if ("getNumberOfParticles".equals(name)) return positions.length;
                    if ("getParticlePosition".equals(name)) {
                        return positions[(Integer) args[1]];
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return velocities[(Integer) args[1]];
                    }
                    if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) return false;
                    if (returnType == int.class) return 0;
                    if (returnType == double.class) return 0.0;
                    return null;
                });
        Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
        physics.advanceToNextFrame();
        physics.setFrameDuration(1.0 - epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeCollision = physics.getParticles();
        for (int index = 0; index < beforeCollision.length; index++) {
            assertClose("three-particle event not early " + index,
                    velocityAxis(beforeCollision[index], 0), velocities[index][0]);
        }

        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterCollision = physics.getParticles();
        double[] expectedVelocities = {-1.0, 0.0, 1.0};
        double[] expectedPositions = {3.0 - epsilon, 4.0, 5.0 + epsilon};
        for (int index = 0; index < afterCollision.length; index++) {
            assertClose("three-particle event velocity " + index,
                    velocityAxis(afterCollision[index], 0), expectedVelocities[index]);
            assertClose("three-particle event position " + index,
                    positionAxis(afterCollision[index], 0), expectedPositions[index]);
        }
        System.out.println(
                "Physics.advanceToTime 1D shared-particle simultaneous collision PASS: "
                        + "three pair impacts resolved at t=1");
    }

    private static void testPhysicsAdvanceLoopForwardAndReverseReaction() {
        final ParticleType reactant = new ParticleType(1.0, 0.5, Color.RED, "reactant");
        final ParticleType product = new ParticleType(1.0, 0.5, Color.BLUE, "product");
        final double forwardActivationEnergy = 1.0e-6;
        final double reverseActivationEnergy = 0.25e-6;
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                    }
                    if ("getDimension".equals(name)) return 1;
                    if ("getArenaXSize".equals(name)) return 20.0;
                    if ("getNumberOfParticleTypes".equals(name)) return 2;
                    if ("getParticleType".equals(name)) {
                        return ((Integer) args[0]) == 0 ? reactant : product;
                    }
                    if ("getNumberOfParticles".equals(name)) {
                        return ((Integer) args[0]) == 0 ? 2 : 0;
                    }
                    if ("getParticlePosition".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 2.0 : 8.0, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 3.0 : -1.0, 0.0, 0.0};
                    }
                    if ("isReactionModeSelected".equals(name)) return true;
                    if ("getNumberOfReactionRelationships".equals(name)) return 1;
                    if ("getReactionRelationship".equals(name)) {
                        return new ReactionRelationship(
                                reactant, product, forwardActivationEnergy,
                                reverseActivationEnergy, false, false);
                    }
                    if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) return false;
                    if (returnType == int.class) return 0;
                    if (returnType == double.class) return 0.0;
                    return null;
                });
        Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
        physics.advanceToNextFrame();
        physics.setFrameDuration(1.25, Time.SECOND);
        physics.advanceToNextFrame();

        Particle[] afterForwardReaction = physics.getParticles();
        if (!afterForwardReaction[0].getDisplayColor().equals(Color.BLUE)
                || !afterForwardReaction[1].getDisplayColor().equals(Color.BLUE)) {
            throw new AssertionError("full-loop forward reaction did not produce blue particles");
        }
        assertClose("full-loop forward reaction time", physics.getTime(), 1.25);
        double deltaEnergy = Units.convert(
                Units.Energy.KILOJOULE_PER_MOLE,
                Units.Energy.AMU_JOULE,
                forwardActivationEnergy - reverseActivationEnergy);
        double postRelativeSpeed = Math.sqrt(16.0 - 2.0 * deltaEnergy / 0.5);
        assertClose("full-loop forward reaction first velocity",
                afterForwardReaction[0].getXVel(), (2.0 - postRelativeSpeed) / 2.0);
        assertClose("full-loop forward reaction second velocity",
                afterForwardReaction[1].getXVel(), (2.0 + postRelativeSpeed) / 2.0);

        final double secondWallTime = 5.799061947384371;
        final double firstWallTime = 7.78980982256121;
        final double reverseReactionTime = 11.234603532860817;
        final double epsilon = 1.0e-8;

        physics.setFrameDuration(secondWallTime - 1.25 - epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeSecondWall = physics.getParticles();
        assertClose("full-loop before second wall time", physics.getTime(), secondWallTime - epsilon);
        if (beforeSecondWall[1].getXVel() <= 0.0) {
            throw new AssertionError("second particle hit the wall before its predicted time");
        }
        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterSecondWall = physics.getParticles();
        if (afterSecondWall[1].getXVel() >= 0.0) {
            throw new AssertionError("second particle did not reflect at the predicted wall time");
        }

        physics.setFrameDuration(firstWallTime - secondWallTime - 2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeFirstWall = physics.getParticles();
        assertClose("full-loop before first wall time", physics.getTime(), firstWallTime - epsilon);
        if (beforeFirstWall[0].getXVel() >= 0.0) {
            throw new AssertionError("first particle hit the wall before its predicted time");
        }
        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterFirstWall = physics.getParticles();
        if (afterFirstWall[0].getXVel() <= 0.0) {
            throw new AssertionError("first particle did not reflect at the predicted wall time");
        }

        physics.setFrameDuration(
                reverseReactionTime - firstWallTime - 2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeReverseReaction = physics.getParticles();
        assertClose("full-loop before reverse reaction time",
                physics.getTime(), reverseReactionTime - epsilon);
        if (!beforeReverseReaction[0].getDisplayColor().equals(Color.BLUE)
                || !beforeReverseReaction[1].getDisplayColor().equals(Color.BLUE)) {
            throw new AssertionError("reverse reaction occurred before its predicted time");
        }
        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterReverseReaction = physics.getParticles();
        if (!afterReverseReaction[0].getDisplayColor().equals(Color.RED)
                || !afterReverseReaction[1].getDisplayColor().equals(Color.RED)) {
            throw new AssertionError("full-loop reverse reaction did not restore red particles");
        }
        physics.setFrameDuration(12.0 - reverseReactionTime - epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        assertClose("full-loop reaction return time", physics.getTime(), 12.0);
        assertClose("full-loop reaction final first position",
                afterReverseReaction[0].getX(), 0.9692070657216387);
        assertClose("full-loop reaction final second position",
                afterReverseReaction[1].getX(), 5.0307929342783595);
        assertClose("full-loop reaction final first velocity",
                afterReverseReaction[0].getXVel(), -3.0);
        assertClose("full-loop reaction final second velocity",
                afterReverseReaction[1].getXVel(), 1.0);
        System.out.println(
                "Physics.advanceToTime forward/wall/reverse reaction PASS: "
                        + "events at 1.25, 5.799061947384, 7.789809822561, 11.234603532861; "
                        + "final red velocities=(-3, 1)");
    }

    private static void testPhysicsAdvanceLoopParticleWallExactTie() {
        final ParticleType particleType = new ParticleType(1.0, 0.5, Color.RED, "wall-tie");
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                    }
                    if ("getDimension".equals(name)) return 1;
                    if ("getArenaXSize".equals(name)) return 20.0;
                    if ("getNumberOfParticleTypes".equals(name)) return 1;
                    if ("getParticleType".equals(name)) return particleType;
                    if ("getNumberOfParticles".equals(name)) return 2;
                    if ("getParticlePosition".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 17.5 : 14.5, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 1.0 : 2.0, 0.0, 0.0};
                    }
                    if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) return false;
                    if (returnType == int.class) return 0;
                    if (returnType == double.class) return 0.0;
                    return null;
                });
        Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
        final double epsilon = 1.0e-8;
        physics.advanceToNextFrame();
        physics.setFrameDuration(2.0 - epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeTie = physics.getParticles();
        assertClose("particle/wall tie is not processed early", physics.getTime(), 2.0 - epsilon);
        assertClose("particle/wall tie first velocity before event", beforeTie[0].getXVel(), 1.0);
        assertClose("particle/wall tie second velocity before event", beforeTie[1].getXVel(), 2.0);

        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterTie = physics.getParticles();
        assertClose("particle/wall tie first final velocity", afterTie[0].getXVel(), -1.0);
        assertClose("particle/wall tie second final velocity", afterTie[1].getXVel(), -2.0);
        assertClose("particle/wall tie first final position", afterTie[0].getX(), 19.5 - epsilon);
        assertClose("particle/wall tie second final position", afterTie[1].getX(), 18.5 - 2.0 * epsilon);
        System.out.println(
                "Physics.advanceToTime exact particle/wall tie PASS: "
                        + "particle event first; final velocities=(-1, -2)");
    }

    private static void testPhysicsAdvanceLoopPeriodicWrapThenCollision() {
        final ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "periodic-loop");
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.PERIODIC_BOUNDARIES;
                    }
                    if ("getDimension".equals(name)) return 1;
                    if ("getArenaXSize".equals(name)) return 20.0;
                    if ("getNumberOfParticleTypes".equals(name)) return 1;
                    if ("getParticleType".equals(name)) return particleType;
                    if ("getNumberOfParticles".equals(name)) return 2;
                    if ("getParticlePosition".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 18.0 : 5.0, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return new double[]{((Integer) args[1]) == 0 ? 1.0 : -1.0, 0.0, 0.0};
                    }
                    if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) return false;
                    if (returnType == int.class) return 0;
                    if (returnType == double.class) return 0.0;
                    return null;
                });
        Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
        final double epsilon = 1.0e-8;
        physics.advanceToNextFrame();
        physics.setFrameDuration(2.0 - epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeWrap = physics.getParticles();
        assertClose("periodic wrap is not processed early", physics.getTime(), 2.0 - epsilon);
        assertClose("periodic first velocity before wrap", beforeWrap[0].getXVel(), 1.0);

        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterWrap = physics.getParticles();
        assertClose("periodic first position just after wrap", afterWrap[0].getX(), epsilon);
        assertClose("periodic first velocity after wrap", afterWrap[0].getXVel(), 1.0);

        physics.setFrameDuration(0.5 - 2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] beforeCollision = physics.getParticles();
        assertClose("periodic pair collision is not processed early", physics.getTime(), 2.5 - epsilon);
        assertClose("periodic first velocity before collision", beforeCollision[0].getXVel(), 1.0);
        assertClose("periodic second velocity before collision", beforeCollision[1].getXVel(), -1.0);

        physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
        physics.advanceToNextFrame();
        Particle[] afterCollision = physics.getParticles();
        assertClose("periodic event-loop collision first velocity", afterCollision[0].getXVel(), -1.0);
        assertClose("periodic event-loop collision second velocity", afterCollision[1].getXVel(), 1.0);
        assertClose("periodic event-loop collision first position",
                afterCollision[0].getX(), 0.5 - epsilon);
        assertClose("periodic event-loop collision second position",
                afterCollision[1].getX(), 2.5 + epsilon);
        System.out.println(
                "Physics.advanceToTime periodic wrap/reschedule/collision PASS: "
                        + "wrap=2, collision=2.5, final velocities=(-1, 1)");
    }

    private static void testPhysicsAdvanceLoopPairWellEntryAndExit() {
        for (int dimension : new int[]{2, 3}) {
            final ParticleType particleType = new ParticleType(1.0, 0.75, Color.RED, "well-loop");
            final double[][] positions = dimension == 2
                    ? new double[][]{{10.0, 10.0, 0.0}, {20.0, 12.0, 0.0}}
                    : new double[][]{{10.0, 10.0, 10.0}, {20.0, 12.0, 11.0}};
            final double[][] velocities = {
                {20.0, 0.0, 0.0}, {-20.0, 0.0, 0.0}};
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                        }
                        if ("getDimension".equals(name)) return dimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 100.0;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return 2;
                        if ("getParticlePosition".equals(name)) return positions[(Integer) args[1]];
                        if ("getParticleVelocity".equals(name)) return velocities[(Integer) args[1]];
                        if ("areAttractiveInteractionsAllowed".equals(name)) return true;
                        if ("getRadiusOfInteractionMultiplier".equals(name)) return 2.0;
                        if ("getEnergyWellDepth".equals(name)) return 0.0001;
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
            final double entryTime = dimension == 2
                    ? (10.0 - Math.sqrt(5.0)) / 40.0 : 0.2;
            final double exitTime = dimension == 2 ? 0.301801596701815 : 0.2999999999986;
            final double epsilon = 1.0e-8;
            double[][] entryPositions = dimension == 2
                    ? new double[][]{{13.8819660112501, 10.0}, {16.1180339887499, 12.0}}
                    : new double[][]{{14.0, 10.0, 10.0}, {16.0, 12.0, 11.0}};
            double[][] entryVelocities = dimension == 2
                    ? new double[][]{
                        {22.2684384223341, 2.02895300604454},
                        {-22.2684384223341, -2.02895300604454}}
                    : new double[][]{
                        {22.2222222236226, 2.22222222362264, 1.11111111181132},
                        {-22.2222222236226, -2.22222222362264, -1.11111111181132}};
            double[][] exitPositions = dimension == 2
                    ? new double[][]{
                        {16.2803502292107, 10.2185249264628},
                        {13.7196497707893, 11.7814750735372}}
                    : new double[][]{
                        {16.2222222223311, 10.2222222223592, 10.1111111111796},
                        {13.7777777776689, 11.7777777776408, 10.8888888888204}};
            double[][] exitVelocities = dimension == 2
                    ? new double[][]{
                        {19.6706679759872, 3.61452920564680},
                        {-19.6706679759872, -3.61452920564680}}
                    : new double[][]{
                        {19.5061728389529, 3.95061728613597, 1.97530864306798},
                        {-19.5061728389529, -3.95061728613597, -1.97530864306798}};

            physics.advanceToNextFrame();
            physics.setFrameDuration(entryTime - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] beforeEntry = physics.getParticles();
            assertClose("well entry not early " + dimension + "D", physics.getTime(), entryTime - epsilon);
            assertClose("well first velocity before entry", beforeEntry[0].getXVel(), 20.0);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] afterEntry = physics.getParticles();
            for (int particleIndex = 0; particleIndex < 2; particleIndex++) {
                for (int axis = 0; axis < dimension; axis++) {
                    assertClose("well entry position " + dimension + "D",
                            positionAxis(afterEntry[particleIndex], axis),
                            entryPositions[particleIndex][axis]
                                    + entryVelocities[particleIndex][axis] * epsilon);
                    assertClose("well entry velocity " + dimension + "D",
                            velocityAxis(afterEntry[particleIndex], axis),
                            entryVelocities[particleIndex][axis]);
                }
            }

            physics.setFrameDuration(exitTime - entryTime - 2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] beforeExit = physics.getParticles();
            assertClose("well exit not early " + dimension + "D", physics.getTime(), exitTime - epsilon);
            for (int particleIndex = 0; particleIndex < 2; particleIndex++) {
                assertClose("well remains entered before exit", beforeExit[particleIndex].getXVel(),
                        entryVelocities[particleIndex][0]);
            }

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle[] afterExit = physics.getParticles();
            for (int particleIndex = 0; particleIndex < 2; particleIndex++) {
                for (int axis = 0; axis < dimension; axis++) {
                    assertClose("well exit position " + dimension + "D",
                            positionAxis(afterExit[particleIndex], axis),
                            exitPositions[particleIndex][axis]
                                    + exitVelocities[particleIndex][axis] * epsilon);
                    assertClose("well exit velocity " + dimension + "D",
                            velocityAxis(afterExit[particleIndex], axis),
                            exitVelocities[particleIndex][axis]);
                }
            }
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD pair-well entry/exit PASS: "
                            + "entry=%.12f exit=%.12f%n",
                    dimension, entryTime, exitTime);
        }
    }

    private static void testPhysicsAdvanceLoopWallWellAndReservoir() {
        final double epsilon = 1.0e-8;
        for (int dimension : new int[]{2, 3}) {
            final ParticleType particleType = new ParticleType(
                    2.0, 0.5, Color.RED, "wall-well-loop");
            SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                    SimulationInfoSupplier.class.getClassLoader(),
                    new Class<?>[]{SimulationInfoSupplier.class},
                    (proxy, method, args) -> {
                        String name = method.getName();
                        if ("getArenaType".equals(name)) {
                            return SimulationInfo.ArenaType.REFLECTING_BOUNDARIES;
                        }
                        if ("getDimension".equals(name)) return dimension;
                        if ("getArenaXSize".equals(name)
                                || "getArenaYSize".equals(name)
                                || "getArenaZSize".equals(name)) return 20.0;
                        if ("getNumberOfParticleTypes".equals(name)) return 1;
                        if ("getParticleType".equals(name)) return particleType;
                        if ("getNumberOfParticles".equals(name)) return 1;
                        if ("getParticlePosition".equals(name)) {
                            return dimension == 2
                                    ? new double[]{5.0, 8.0, 0.0}
                                    : new double[]{5.0, 8.0, 10.0};
                        }
                        if ("getParticleVelocity".equals(name)) {
                            return dimension == 2
                                    ? new double[]{1.0, -2.0, 0.0}
                                    : new double[]{1.0, -2.0, 0.25};
                        }
                        if ("includeAttractiveWall".equals(name)) return true;
                        if ("getAttractiveWall".equals(name)) {
                            return SimulationInfo.WallEnum.BOTTOM;
                        }
                        if ("getWallWellWidth".equals(name)) return 3.0;
                        if ("getWallWellDepth".equals(name)) return 0.0001;
                        if ("includeHeatReservoir".equals(name)) return true;
                        if ("getInitialReservoirTemperature".equals(name)) return 315.0;
                        if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                        Class<?> returnType = method.getReturnType();
                        if (returnType == boolean.class) return false;
                        if (returnType == int.class) return 0;
                        if (returnType == double.class) return 0.0;
                        return null;
                    });
            Physics physics = new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
            physics.advanceToNextFrame();

            final double entryTime = 2.5;
            physics.setFrameDuration(entryTime - epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            Particle particle = physics.getParticles()[0];
            assertClose("wall-well entry not early " + dimension + "D",
                    physics.getTime(), entryTime - epsilon);
            assertClose("wall-well before entry y", particle.getY(), 3.0 + 2.0 * epsilon);
            assertClose("wall-well before entry vy", particle.getYVel(), -2.0);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            double wellVelocityChange = Math.sqrt(Units.convert(
                    Units.Energy.KILOJOULE_PER_MOLE,
                    Units.Energy.AMU_JOULE, 0.0001) * 2.0 / 2.0);
            double entryVelocity = -2.0 - wellVelocityChange;
            assertClose("wall-well entry vy " + dimension + "D",
                    particle.getYVel(), entryVelocity);
            assertClose("wall-well entry y " + dimension + "D",
                    particle.getY(), 3.0 + entryVelocity * epsilon);

            final double wallTime = entryTime + 2.5 / -entryVelocity;
            physics.setFrameDuration(wallTime - entryTime - 2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("reservoir wall not early " + dimension + "D",
                    physics.getTime(), wallTime - epsilon);
            assertClose("reservoir before wall y", particle.getY(),
                    0.5 - entryVelocity * epsilon);
            assertClose("reservoir before wall vy", particle.getYVel(), entryVelocity);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            final double reservoirVelocity = particle.getYVel();
            assertClose("reservoir wall y " + dimension + "D",
                    particle.getY(), 0.5 + reservoirVelocity * epsilon);
            assertClose("reservoir preserves x velocity", particle.getXVel(), 1.0);
            if (dimension == 3) {
                assertClose("reservoir preserves z velocity", particle.getZVel(), 0.25);
            }

            final double exitTime = wallTime + 2.5 / reservoirVelocity;
            physics.setFrameDuration(exitTime - wallTime - 2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            assertClose("wall-well exit not early " + dimension + "D",
                    physics.getTime(), exitTime - epsilon);
            assertClose("wall-well before exit y", particle.getY(),
                    3.0 - reservoirVelocity * epsilon);
            assertClose("wall-well before exit vy", particle.getYVel(), reservoirVelocity);

            physics.setFrameDuration(2.0 * epsilon, Time.SECOND);
            physics.advanceToNextFrame();
            double exitVelocity = reservoirVelocity - wellVelocityChange;
            assertClose("wall-well exit vy " + dimension + "D",
                    particle.getYVel(), exitVelocity);
            assertClose("wall-well exit y " + dimension + "D",
                    particle.getY(), 3.0 + exitVelocity * epsilon);
            assertClose("wall-well event loop final time " + dimension + "D",
                    physics.getTime(), exitTime + epsilon);
            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD wall-well/reservoir PASS: "
                            + "entry=%.12f wall=%.12f exit=%.12f "
                            + "vEntry=%.12f vWall=%.12f vExit=%.12f%n",
                    dimension, entryTime, wallTime, exitTime,
                    entryVelocity, reservoirVelocity, exitVelocity);
        }
    }

    private static void testPhysicsAdvanceLoopDividerHoleModes() {
        final double scale = 1.0e-9;
        final double epsilon = 1.0e-8;
        for (int dimension : new int[]{2, 3}) {
            double[] centeredPosition = dimension == 2
                    ? new double[]{2.0 * scale, 5.0 * scale, 0.0}
                    : new double[]{2.0 * scale, 5.0 * scale, 5.0 * scale};
            double[] straightVelocity = new double[]{scale, 0.0, 0.0};

            Physics passagePhysics = createDividerHoleLoopPhysics(
                    dimension, centeredPosition, straightVelocity);
            passagePhysics.advanceToNextFrame();
            passagePhysics.setArenaHoleOpen(true);
            passagePhysics.setFrameDuration(4.0, Time.SECOND);
            passagePhysics.advanceToNextFrame();
            Particle passage = passagePhysics.getParticles()[0];
            assertCloseRelative("open-hole passage x " + dimension + "D",
                    passage.getX(), 6.0 * scale);
            assertCloseRelative("open-hole passage y " + dimension + "D",
                    passage.getY(), 5.0 * scale);
            assertCloseRelative("open-hole passage vx " + dimension + "D",
                    passage.getXVel(), scale);

            Physics closedPhysics = createDividerHoleLoopPhysics(
                    dimension, centeredPosition, straightVelocity);
            closedPhysics.advanceToNextFrame();
            closedPhysics.setFrameDuration(1.5 + epsilon, Time.SECOND);
            closedPhysics.advanceToNextFrame();
            Particle closed = closedPhysics.getParticles()[0];
            assertClose("closed-hole divider event time " + dimension + "D",
                    closedPhysics.getTime(), 1.5 + epsilon);
            assertCloseRelative("closed-hole reflection x " + dimension + "D",
                    closed.getX(), 3.5 * scale - scale * epsilon);
            assertCloseRelative("closed-hole reflection vx " + dimension + "D",
                    closed.getXVel(), -scale);

            double edgeY = dimension == 2 ? 6.6 : 7.9;
            double edgeTime = dimension == 2
                    ? 2.461483519286548 : 1.5033370452904227;
            double edgeVx = dimension == 2
                    ? 0.7422222222222207 : -0.9911111111111115;
            double edgeVy = dimension == 2
                    ? -0.6701538426656289 : -0.13303670708529466;
            double edgeX = dimension == 2
                    ? 4.461483519286548 : 3.503337045290423;
            double[] edgePosition = dimension == 2
                    ? new double[]{2.0 * scale, edgeY * scale, 0.0}
                    : new double[]{2.0 * scale, edgeY * scale, 5.0 * scale};
            Physics edgePhysics = createDividerHoleLoopPhysics(
                    dimension, edgePosition, straightVelocity);
            edgePhysics.advanceToNextFrame();
            edgePhysics.setArenaHoleOpen(true);
            edgePhysics.setFrameDuration(edgeTime + epsilon, Time.SECOND);
            edgePhysics.advanceToNextFrame();
            Particle edge = edgePhysics.getParticles()[0];
            assertClose("hole-edge event time " + dimension + "D",
                    edgePhysics.getTime(), edgeTime + epsilon);
            assertCloseRelative("hole-edge vx " + dimension + "D",
                    edge.getXVel(), edgeVx * scale);
            assertCloseRelative("hole-edge vy " + dimension + "D",
                    edge.getYVel(), edgeVy * scale);
            assertCloseRelative("hole-edge x " + dimension + "D",
                    edge.getX(), (edgeX + edgeVx * epsilon) * scale);
            assertCloseRelative("hole-edge y " + dimension + "D",
                    edge.getY(), (edgeY + edgeVy * epsilon) * scale);
            if (dimension == 3) {
                assertCloseRelative("hole-edge z " + dimension + "D",
                        edge.getZ(), 5.0 * scale);
            }

            Physics togglePhysics = createDividerHoleLoopPhysics(
                    dimension, centeredPosition, straightVelocity);
            togglePhysics.advanceToNextFrame();
            togglePhysics.setArenaHoleOpen(true);
            togglePhysics.setFrameDuration(0.25, Time.SECOND);
            togglePhysics.advanceToNextFrame();
            togglePhysics.setArenaHoleOpen(false);
            togglePhysics.setFrameDuration(1.25 + epsilon, Time.SECOND);
            togglePhysics.advanceToNextFrame();
            Particle toggledClosed = togglePhysics.getParticles()[0];
            assertCloseRelative("toggled-closed reflection x " + dimension + "D",
                    toggledClosed.getX(), 3.5 * scale - scale * epsilon);
            assertCloseRelative("toggled-closed reflection vx " + dimension + "D",
                    toggledClosed.getXVel(), -scale);

            Physics reopenedPhysics = createDividerHoleLoopPhysics(
                    dimension, centeredPosition, straightVelocity);
            reopenedPhysics.advanceToNextFrame();
            reopenedPhysics.setFrameDuration(0.25, Time.SECOND);
            reopenedPhysics.advanceToNextFrame();
            reopenedPhysics.setArenaHoleOpen(true);
            reopenedPhysics.setFrameDuration(3.75, Time.SECOND);
            reopenedPhysics.advanceToNextFrame();
            Particle reopened = reopenedPhysics.getParticles()[0];
            assertCloseRelative("reopened-hole passage x " + dimension + "D",
                    reopened.getX(), 6.0 * scale);
            assertCloseRelative("reopened-hole passage vx " + dimension + "D",
                    reopened.getXVel(), scale);

            System.out.printf(Locale.ROOT,
                    "Physics.advanceToTime %dD divider-hole modes PASS: "
                            + "open passage=6.0 nm, closed reflection=1.5, "
                            + "edge=%.12f, close/reopen rescheduled%n",
                    dimension, edgeTime);
        }
    }

    private static Physics createDividerHoleLoopPhysics(
            final int dimension, final double[] position, final double[] velocity) {
        final double scale = 1.0e-9;
        final ParticleType particleType = new ParticleType(
                1.0, 0.5 * scale, Color.RED, "divider-hole-loop");
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return SimulationInfo.ArenaType.DIVIDED_ARENA_WITH_HOLE;
                    }
                    if ("getDimension".equals(name)) return dimension;
                    if ("getArenaXSize".equals(name)
                            || "getArenaYSize".equals(name)
                            || "getArenaZSize".equals(name)) return 10.0 * scale;
                    if ("getHoleDiameter".equals(name)) return 4.0 * scale;
                    if ("isMaxwellDemonModeSelected".equals(name)) return true;
                    if ("getNumberOfParticleTypes".equals(name)) return 1;
                    if ("getParticleType".equals(name)) return particleType;
                    if ("getNumberOfParticles".equals(name)) return 1;
                    if ("getParticlePosition".equals(name)) return position;
                    if ("getParticleVelocity".equals(name)) return velocity;
                    if ("getRecordedStatistics".equals(name)) return new StatisticID[0];
                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) return false;
                    if (returnType == int.class) return 0;
                    if (returnType == double.class) return 0.0;
                    return null;
                });
        return new Physics(new SimulationInfo(supplier), new StatSettingsInfo());
    }

    private static void testFiniteSystemKineticEnergyCorrection() {
        double temperature = 300.0;
        double particleMassKg = 2.0e-26;
        double totalMassKg = 1.0e-25;
        int totalParticles = 6;
        for (int dimension = 1; dimension <= 3; dimension++) {
            double uncorrected = Formulas.avgKineticEnergy(temperature, dimension);
            double corrected = Formulas.correctedKE(
                    particleMassKg,
                    temperature,
                    dimension,
                    totalParticles,
                    totalMassKg);
            assertCloseRelative(
                    "Java uncorrected mean KE " + dimension + "D",
                    uncorrected,
                    dimension * 1.3806504e-23 * temperature / 2.0);
            assertCloseRelative(
                    "Java finite-corrected mean KE " + dimension + "D",
                    corrected,
                    uncorrected * 0.96);
            double width = Formulas.KEWidth(temperature, particleMassKg, dimension);
            double correctedWidth = Formulas.correctedKEWidth(
                    temperature,
                    particleMassKg,
                    dimension,
                    false,
                    totalParticles,
                    totalMassKg);
            double periodicCorrectedWidth = Formulas.correctedKEWidth(
                    temperature,
                    particleMassKg,
                    dimension,
                    true,
                    totalParticles,
                    totalMassKg);
            assertCloseRelative(
                    "Java corrected KE width ignores periodic flag " + dimension + "D",
                    correctedWidth,
                    periodicCorrectedWidth);
            System.out.printf(Locale.ROOT,
                    "Finite-system KE %dD: baseline=%.15g J corrected=%.15g J%n",
                    dimension, uncorrected, corrected);
            System.out.printf(Locale.ROOT,
                    "Finite-system KE width %dD: baseline=%.15g J corrected=%.15g J%n",
                    dimension, width, correctedWidth);
        }
        System.out.println(
                "Finite-system kinetic-energy mean and width corrections PASS in 1D/2D/3D");
    }

    private static void testTwoDimensionalIsothermalPistonAndThermostat() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "piston-test");
        SimulationInfo simulationInfo = createSimulationInfo(
                particleType, 2, 20.0, 20.0, 0.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Particle2D particle = new Particle2D(
                new double[]{5.0, 5.0}, new double[]{0.5, 1.0}, 0.0,
                particleType, simulationInfo);
        Piston piston = new Piston(0.0, 0.0, 0.5, simulationInfo);
        piston.setSpeed(2.0);
        piston.setTargetLevel(0.5);
        Thermostat thermostat = new Thermostat(true);
        thermostat.setThermostatController(new WallController());

        EventInfo pistonEvent = particle.predPistonCol(piston);
        assertClose("Java 2D piston event time", pistonEvent.colTime, 14.0 / 3.0);
        particle.boundaryCollide(pistonEvent, piston, thermostat);
        assertClose("Java 2D piston x", particle.getX(), 22.0 / 3.0);
        assertClose("Java 2D piston y", particle.getY(), 29.0 / 3.0);
        assertClose("Java 2D piston vx", particle.getXVel(), 0.5);
        assertClose("Java 2D piston vy", particle.getYVel(), -5.0);
        assertCloseRelative(
                "Java 2D piston deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));

        double wallTime = pistonEvent.colTime + (particle.getY() - particle.getRadius()) / 5.0;
        particle.boundaryCollide(
                new EventInfo(Collision.WALL, wallTime, 0, 0, Wall.BOTTOM),
                piston, thermostat);
        assertClose("Java 2D thermostat vx", particle.getXVel(), 0.5);
        assertClose("Java 2D thermostat vy", particle.getYVel(), Math.sqrt(12.5));
        assertCloseRelative(
                "Java 2D post-wall deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 5.75));
        System.out.printf(Locale.ROOT,
                "2D isothermal piston: event=%.15g p=(%.15g,%.15g) v=(%.15g,%.15g) deltaKE=%.15g J%n",
                pistonEvent.colTime, 22.0 / 3.0, 29.0 / 3.0, 0.5, -5.0,
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));
        System.out.printf(Locale.ROOT,
                "2D thermostat wall: event=%.15g p=(%.15g,%.15g) v=(%.15g,%.15g) deltaKE=%.15g J%n",
                wallTime, particle.getX(), particle.getY(), particle.getXVel(),
                particle.getYVel(), thermostat.getDeltaKE());
    }

    private static void testThreeDimensionalIsothermalPistonAndThermostat() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "piston-test");
        SimulationInfo simulationInfo = createSimulationInfo(
                particleType, 3, 20.0, 20.0, 20.0,
                SimulationInfo.ArenaType.MOVABLE_PISTON);
        Particle3D particle = new Particle3D(
                new double[]{5.0, 5.0, 5.0},
                new double[]{0.5, 1.0, 0.25}, 0.0,
                particleType, simulationInfo);
        Piston piston = new Piston(0.0, 0.0, 0.5, simulationInfo);
        piston.setSpeed(2.0);
        piston.setTargetLevel(0.5);
        Thermostat thermostat = new Thermostat(true);
        thermostat.setThermostatController(new WallController());

        EventInfo pistonEvent = particle.predPistonCol(piston);
        assertClose("Java 3D piston event time", pistonEvent.colTime, 14.0 / 3.0);
        particle.boundaryCollide(pistonEvent, piston, thermostat);
        assertClose("Java 3D piston x", particle.getX(), 22.0 / 3.0);
        assertClose("Java 3D piston y", particle.getY(), 29.0 / 3.0);
        assertClose("Java 3D piston z", particle.getZ(), 37.0 / 6.0);
        assertClose("Java 3D piston vx", particle.getXVel(), 0.5);
        assertClose("Java 3D piston vy", particle.getYVel(), -5.0);
        assertClose("Java 3D piston vz", particle.getZVel(), 0.25);
        assertCloseRelative(
                "Java 3D piston deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));

        double wallTime = pistonEvent.colTime + (particle.getY() - particle.getRadius()) / 5.0;
        particle.boundaryCollide(
                new EventInfo(Collision.WALL, wallTime, 0, 0, Wall.BOTTOM),
                piston, thermostat);
        assertClose("Java 3D thermostat vx", particle.getXVel(), 0.5);
        assertClose("Java 3D thermostat vy", particle.getYVel(), Math.sqrt(12.5));
        assertClose("Java 3D thermostat vz", particle.getZVel(), 0.25);
        assertCloseRelative(
                "Java 3D post-wall deltaKE", thermostat.getDeltaKE(),
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 5.75));
        System.out.printf(Locale.ROOT,
                "3D isothermal piston: event=%.15g p=(%.15g,%.15g,%.15g) v=(%.15g,%.15g,%.15g) deltaKE=%.15g J%n",
                pistonEvent.colTime, 22.0 / 3.0, 29.0 / 3.0, 37.0 / 6.0,
                0.5, -5.0, 0.25,
                Units.convert(Energy.AMU_JOULE, Energy.JOULE, 12.0));
        System.out.printf(Locale.ROOT,
                "3D thermostat wall: event=%.15g p=(%.15g,%.15g,%.15g) v=(%.15g,%.15g,%.15g) deltaKE=%.15g J%n",
                wallTime, particle.getX(), particle.getY(), particle.getZ(),
                particle.getXVel(), particle.getYVel(), particle.getZVel(),
                thermostat.getDeltaKE());
    }

    private static void testOneDimensionalWallHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo reflectingInfo = createReflectingSimulationInfo(particleType, 1, 10.0, 10.0, 10.0);

        Particle1D leftMoving = new Particle1D(
                new double[]{3.0}, new double[]{-2.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo leftWall = leftMoving.predBoundaryCol(null, false);
        assertClose("left wall time", leftWall.colTime, 1.0);
        if (leftWall.colType != Collision.WALL || leftWall.side != Wall.LEFT) {
            throw new AssertionError("expected a left-wall collision");
        }
        leftMoving.boundaryCollide(leftWall, null, new Thermostat(false));
        assertClose("left wall position", leftMoving.getX(), 1.0);
        assertClose("left wall velocity", leftMoving.getXVel(), 2.0);

        Particle1D rightMoving = new Particle1D(
                new double[]{3.0}, new double[]{2.0}, 2.0,
                particleType, reflectingInfo);
        EventInfo rightWall = rightMoving.predBoundaryCol(null, false);
        assertClose("right wall time", rightWall.colTime, 5.0);
        if (rightWall.colType != Collision.WALL || rightWall.side != Wall.RIGHT) {
            throw new AssertionError("expected a right-wall collision");
        }
        rightMoving.boundaryCollide(rightWall, null, new Thermostat(false));
        assertClose("right wall position", rightMoving.getX(), 9.0);
        assertClose("right wall velocity", rightMoving.getXVel(), -2.0);

        Particle1D stationary = new Particle1D(
                new double[]{3.0}, new double[]{0.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo noWall = stationary.predBoundaryCol(null, false);
        if (noWall.colTime != Calendar.MAXTIME) {
            throw new AssertionError("stationary particle should not have a wall event");
        }

        System.out.println(
                "1D wall handling PASS: left=(time 1.0, x 1.0, v 2.0) "
                + "right=(time 5.0, x 9.0, v -2.0) stationary=no collision");
    }

    private static void testTwoDimensionalWallHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo reflectingInfo = createReflectingSimulationInfo(
                particleType, 2, 10.0, 8.0, 10.0);
        Particle2D particle = new Particle2D(
                new double[]{3.0, 4.0}, new double[]{-2.0, 1.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo wall = particle.predBoundaryCol(null, false);

        assertClose("2D wall time", wall.colTime, 1.0);
        if (wall.colType != Collision.WALL || wall.side != Wall.LEFT) {
            throw new AssertionError("expected the 2D particle to hit the left wall first");
        }
        particle.boundaryCollide(wall, null, new Thermostat(false));
        assertClose("2D wall x position", particle.getX(), 1.0);
        assertClose("2D wall y position", particle.getY(), 5.0);
        assertClose("2D wall x velocity", particle.getXVel(), 2.0);
        assertClose("2D wall y velocity", particle.getYVel(), 1.0);
        System.out.println(
                "2D wall handling PASS: time=1.0 position=(1.0, 5.0) velocity=(2.0, 1.0)");
    }

    private static void testThreeDimensionalWallHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo reflectingInfo = createReflectingSimulationInfo(
                particleType, 3, 10.0, 10.0, 10.0);
        Particle3D particle = new Particle3D(
                new double[]{2.0, 3.0, 4.0}, new double[]{0.0, -1.0, 2.0}, 0.0,
                particleType, reflectingInfo);
        EventInfo wall = particle.predBoundaryCol(null, false);

        assertClose("3D wall time", wall.colTime, 2.0);
        if (wall.colType != Collision.WALL || wall.side != Wall.BOTTOM) {
            throw new AssertionError("expected the 3D particle to hit the bottom wall first");
        }
        particle.boundaryCollide(wall, null, new Thermostat(false));
        assertClose("3D wall x position", particle.getX(), 2.0);
        assertClose("3D wall y position", particle.getY(), 1.0);
        assertClose("3D wall z position", particle.getZ(), 8.0);
        assertClose("3D wall x velocity", particle.getXVel(), 0.0);
        assertClose("3D wall y velocity", particle.getYVel(), 1.0);
        assertClose("3D wall z velocity", particle.getZVel(), 2.0);
        System.out.println(
                "3D wall handling PASS: time=2.0 position=(2.0, 1.0, 8.0) velocity=(0.0, 1.0, 2.0)");
    }

    private static void testOneDimensionalDividerHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo dividedInfo = createSimulationInfo(
                particleType, 1, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.DIVIDED_ARENA);
        Particle1D particle = new Particle1D(
                new double[]{2.0}, new double[]{1.0}, 0.0,
                particleType, dividedInfo);
        EventInfo divider = particle.predBoundaryCol(null, false);

        assertClose("1D divider time", divider.colTime, 2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (divider.colType != Collision.BARRIER || divider.side != Wall.LEFT) {
            throw new AssertionError("expected a left-side divider collision");
        }
        particle.boundaryCollide(divider, null, new Thermostat(false));
        assertClose("1D divider position", particle.getX(), 4.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("1D divider velocity", particle.getXVel(), -1.0);

        Particle1D rightSide = new Particle1D(
                new double[]{8.0}, new double[]{-1.0}, 0.0,
                particleType, dividedInfo);
        EventInfo rightDivider = rightSide.predBoundaryCol(null, false);
        assertClose("1D right divider time", rightDivider.colTime,
                2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (rightDivider.colType != Collision.BARRIER || rightDivider.side != Wall.RIGHT) {
            throw new AssertionError("expected a right-side divider collision");
        }
        rightSide.boundaryCollide(rightDivider, null, new Thermostat(false));
        assertClose("1D right divider position", rightSide.getX(),
                6.0 + SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("1D right divider velocity", rightSide.getXVel(), 1.0);
        System.out.println("1D divider handling PASS: left and right impacts");
    }

    private static void testTwoDimensionalDividerHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo dividedInfo = createSimulationInfo(
                particleType, 2, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.DIVIDED_ARENA);
        Particle2D particle = new Particle2D(
                new double[]{2.0, 4.0}, new double[]{1.0, 0.5}, 0.0,
                particleType, dividedInfo);
        EventInfo divider = particle.predBoundaryCol(null, false);

        assertClose("2D divider time", divider.colTime, 2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (divider.colType != Collision.BARRIER || divider.side != Wall.LEFT) {
            throw new AssertionError("expected a 2D left-side divider collision");
        }
        particle.boundaryCollide(divider, null, new Thermostat(false));
        assertClose("2D divider x position", particle.getX(), 4.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("2D divider y position", particle.getY(), 5.0 - 0.5 * SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("2D divider x velocity", particle.getXVel(), -1.0);
        assertClose("2D divider y velocity", particle.getYVel(), 0.5);
        System.out.println("2D divider handling PASS: x reflects and tangent motion continues");
    }

    private static void testThreeDimensionalDividerHandling() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo dividedInfo = createSimulationInfo(
                particleType, 3, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.DIVIDED_ARENA);
        Particle3D particle = new Particle3D(
                new double[]{2.0, 4.0, 3.0}, new double[]{1.0, 0.5, -0.25}, 0.0,
                particleType, dividedInfo);
        EventInfo divider = particle.predBoundaryCol(null, false);

        assertClose("3D divider time", divider.colTime, 2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (divider.colType != Collision.BARRIER || divider.side != Wall.LEFT) {
            throw new AssertionError("expected a 3D left-side divider collision");
        }
        particle.boundaryCollide(divider, null, new Thermostat(false));
        assertClose("3D divider x position", particle.getX(), 4.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("3D divider y position", particle.getY(), 5.0 - 0.5 * SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("3D divider z position", particle.getZ(), 2.5 + 0.25 * SimulationInfo.ARENA_DIVIDER_RADIUS);
        assertClose("3D divider x velocity", particle.getXVel(), -1.0);
        assertClose("3D divider y velocity", particle.getYVel(), 0.5);
        assertClose("3D divider z velocity", particle.getZVel(), -0.25);
        System.out.println("3D divider handling PASS: x reflects and tangent motion continues");
    }

    private static void testTwoDimensionalDividerHole() {
        ParticleType particleType = new ParticleType(1.0, 1.0, Color.RED, "test");
        SimulationInfo holeInfo = createSimulationInfo(
                particleType, 2, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.DIVIDED_ARENA_WITH_HOLE, 4.0);

        Particle2D throughHole = new Particle2D(
                new double[]{2.0, 5.0}, new double[]{1.0, 0.0}, 0.0,
                particleType, holeInfo);
        EventInfo passage = throughHole.predBoundaryCol(null, false);
        assertClose("2D hole next boundary time", passage.colTime, 7.0);
        if (passage.colType != Collision.WALL || passage.side != Wall.RIGHT) {
            throw new AssertionError("centered particle should pass through the divider hole");
        }
        throughHole.moveToTime(4.0);
        assertClose("2D hole passage x", throughHole.getX(), 6.0);
        assertClose("2D hole passage x velocity", throughHole.getXVel(), 1.0);

        Particle2D solidPart = new Particle2D(
                new double[]{2.0, 8.0}, new double[]{1.0, 0.0}, 0.0,
                particleType, holeInfo);
        EventInfo barrier = solidPart.predBoundaryCol(null, false);
        assertClose("2D hole solid-part time", barrier.colTime,
                2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (barrier.colType != Collision.BARRIER || barrier.side != Wall.LEFT) {
            throw new AssertionError("particle outside the opening should hit the divider");
        }
        solidPart.boundaryCollide(barrier, null, new Thermostat(false));
        assertClose("2D hole solid-part velocity", solidPart.getXVel(), -1.0);

        Particle2D holeEdge = new Particle2D(
                new double[]{2.0, 6.9}, new double[]{1.0, 0.0}, 0.0,
                particleType, holeInfo);
        EventInfo edge = holeEdge.predBoundaryCol(null, false);
        if (edge.colType != Collision.EDGE) {
            throw new AssertionError("particle near the opening edge should hit its edge particle");
        }
        double initialXVelocity = holeEdge.getXVel();
        holeEdge.boundaryCollide(edge, null, new Thermostat(false));
        if (Math.abs(holeEdge.getXVel() - initialXVelocity) < TOLERANCE) {
            throw new AssertionError("hole-edge collision should change the velocity direction");
        }

        SimulationInfo demonInfo = createSimulationInfo(
                particleType, 2, 10.0, 10.0, 10.0,
                SimulationInfo.ArenaType.DIVIDED_ARENA_WITH_HOLE, 4.0, true);
        Particle2D demonParticle = new Particle2D(
                new double[]{2.0, 5.0}, new double[]{1.0, 0.0}, 0.0,
                particleType, demonInfo);
        EventInfo openDemonHole = demonParticle.predBoundaryCol(null, true);
        assertClose("open demon-hole event time", openDemonHole.colTime, 7.0);
        if (openDemonHole.colType != Collision.WALL) {
            throw new AssertionError("open Maxwell-demon hole should allow passage");
        }
        EventInfo closedDemonHole = demonParticle.predBoundaryCol(null, false);
        assertClose("closed demon-hole event time", closedDemonHole.colTime,
                2.0 - SimulationInfo.ARENA_DIVIDER_RADIUS);
        if (closedDemonHole.colType != Collision.BARRIER) {
            throw new AssertionError("closed Maxwell-demon hole should act as a divider");
        }
        System.out.println(
                "2D divider hole PASS: passage, solid divider, edge reflection, open/closed state");
    }

    private static void testScaledDividerHoleParity() {
        final double scale = 1.0e-9;
        final double arenaLength = 10.0 * scale;
        final double particleRadius = 0.5 * scale;
        final double holeDiameter = 4.0 * scale;
        ParticleType particleType = new ParticleType(1.0, particleRadius, Color.RED, "hole-parity");

        SimulationInfo info2D = createSimulationInfo(
                particleType, 2, arenaLength, arenaLength, arenaLength,
                SimulationInfo.ArenaType.DIVIDED_ARENA_WITH_HOLE,
                holeDiameter, true);
        Particle2D through2D = new Particle2D(
                new double[]{2.0 * scale, 5.0 * scale},
                new double[]{scale, 0.0}, 0.0, particleType, info2D);
        EventInfo throughEvent2D = through2D.predBoundaryCol(null, true);
        if (throughEvent2D.colType != Collision.WALL || throughEvent2D.side != Wall.RIGHT) {
            throw new AssertionError("2D centered particle should pass through the open hole");
        }
        assertClose("2D hole passage event time", throughEvent2D.colTime, 7.5);
        through2D.moveToTime(4.0);
        assertClose("2D hole passage x", through2D.getX(), 6.0 * scale);
        assertClose("2D hole passage y", through2D.getY(), 5.0 * scale);

        Particle2D solid2D = new Particle2D(
                new double[]{2.0 * scale, 8.1 * scale},
                new double[]{scale, 0.0}, 0.0, particleType, info2D);
        EventInfo solidEvent2D = solid2D.predBoundaryCol(null, true);
        if (solidEvent2D.colType != Collision.BARRIER || solidEvent2D.side != Wall.LEFT) {
            throw new AssertionError("2D particle outside the opening should hit the divider");
        }
        assertClose("2D solid divider event time", solidEvent2D.colTime, 1.5);
        solid2D.boundaryCollide(solidEvent2D, null, new Thermostat(false));
        assertClose("2D solid divider x", solid2D.getX(), 3.5 * scale);
        assertClose("2D solid divider vx", solid2D.getXVel(), -scale);

        Particle2D edge2D = new Particle2D(
                new double[]{2.0 * scale, 6.6 * scale},
                new double[]{scale, 0.0}, 0.0, particleType, info2D);
        EventInfo edgeEvent2D = edge2D.predBoundaryCol(null, true);
        if (edgeEvent2D.colType != Collision.EDGE) {
            throw new AssertionError("2D near-edge trajectory should hit the hole edge");
        }
        assertClose("2D hole edge event time", edgeEvent2D.colTime, 2.461483519286548);
        edge2D.boundaryCollide(edgeEvent2D, null, new Thermostat(false));
        assertClose("2D hole edge vx", edge2D.getXVel(), 0.7422222222222207 * scale);
        assertClose("2D hole edge vy", edge2D.getYVel(), -0.6701538426656289 * scale);

        Particle2D closed2D = new Particle2D(
                new double[]{2.0 * scale, 5.0 * scale},
                new double[]{scale, 0.0}, 0.0, particleType, info2D);
        EventInfo closedEvent2D = closed2D.predBoundaryCol(null, false);
        if (closedEvent2D.colType != Collision.BARRIER || closedEvent2D.side != Wall.LEFT) {
            throw new AssertionError("closed 2D hole should act as a solid divider");
        }
        assertClose("2D closed-hole event time", closedEvent2D.colTime, 1.5);

        SimulationInfo info3D = createSimulationInfo(
                particleType, 3, arenaLength, arenaLength, arenaLength,
                SimulationInfo.ArenaType.DIVIDED_ARENA_WITH_HOLE,
                holeDiameter, true);
        Particle3D through3D = new Particle3D(
                new double[]{2.0 * scale, 5.0 * scale, 5.0 * scale},
                new double[]{scale, 0.0, 0.0}, 0.0, particleType, info3D);
        EventInfo throughEvent3D = through3D.predBoundaryCol(null, true);
        if (throughEvent3D.colType != Collision.WALL || throughEvent3D.side != Wall.RIGHT) {
            throw new AssertionError("3D centered particle should pass through the open hole");
        }
        assertClose("3D hole passage event time", throughEvent3D.colTime, 7.5);
        through3D.moveToTime(4.0);
        assertClose("3D hole passage x", through3D.getX(), 6.0 * scale);
        assertClose("3D hole passage y", through3D.getY(), 5.0 * scale);
        assertClose("3D hole passage z", through3D.getZ(), 5.0 * scale);

        Particle3D solid3D = new Particle3D(
                new double[]{2.0 * scale, 8.1 * scale, 5.0 * scale},
                new double[]{scale, 0.0, 0.0}, 0.0, particleType, info3D);
        EventInfo solidEvent3D = solid3D.predBoundaryCol(null, true);
        if (solidEvent3D.colType != Collision.BARRIER || solidEvent3D.side != Wall.LEFT) {
            throw new AssertionError("3D particle outside the opening should hit the divider");
        }
        assertClose("3D solid divider event time", solidEvent3D.colTime, 1.5);
        solid3D.boundaryCollide(solidEvent3D, null, new Thermostat(false));
        assertClose("3D solid divider x", solid3D.getX(), 3.5 * scale);
        assertClose("3D solid divider vx", solid3D.getXVel(), -scale);

        Particle3D edge3D = new Particle3D(
                new double[]{2.0 * scale, 7.9 * scale, 5.0 * scale},
                new double[]{scale, 0.0, 0.0}, 0.0, particleType, info3D);
        EventInfo edgeEvent3D = edge3D.predBoundaryCol(null, true);
        if (edgeEvent3D.colType != Collision.EDGE) {
            throw new AssertionError("3D near-edge trajectory should hit the hole edge");
        }
        assertClose("3D hole edge event time", edgeEvent3D.colTime, 1.5033370452904227);
        edge3D.boundaryCollide(edgeEvent3D, null, new Thermostat(false));
        assertClose("3D hole edge vx", edge3D.getXVel(), -0.9911111111111115 * scale);
        assertClose("3D hole edge vy", edge3D.getYVel(), -0.13303670708529466 * scale);

        Particle3D closed3D = new Particle3D(
                new double[]{2.0 * scale, 5.0 * scale, 5.0 * scale},
                new double[]{scale, 0.0, 0.0}, 0.0, particleType, info3D);
        EventInfo closedEvent3D = closed3D.predBoundaryCol(null, false);
        if (closedEvent3D.colType != Collision.BARRIER || closedEvent3D.side != Wall.LEFT) {
            throw new AssertionError("closed 3D hole should act as a solid divider");
        }
        assertClose("3D closed-hole event time", closedEvent3D.colTime, 1.5);

        System.out.println(
                "Scaled divider-hole parity PASS: open passage, solid barrier, edge reflection, "
                + "and closed hole in 2D/3D");
    }

    private static SimulationInfo createReflectingSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                SimulationInfo.ArenaType.REFLECTING_BOUNDARIES);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                arenaType, 0.0);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType,
            final double holeDiameter) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                arenaType, holeDiameter, false);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType,
            final double holeDiameter,
            final boolean maxwellDemonMode) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                arenaType, holeDiameter, maxwellDemonMode, false, 0.0, 0.0);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType,
            final double holeDiameter,
            final boolean maxwellDemonMode,
            final boolean attractiveInteractions,
            final double interactionRadiusMultiplier,
            final double energyWellDepth) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                arenaType, holeDiameter, maxwellDemonMode, attractiveInteractions,
                interactionRadiusMultiplier, energyWellDepth, false, 0.0, 0.0);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType,
            final double holeDiameter,
            final boolean maxwellDemonMode,
            final boolean attractiveInteractions,
            final double interactionRadiusMultiplier,
            final double energyWellDepth,
            final boolean attractiveWall,
            final double wallWellWidth,
            final double wallWellDepth) {
        return createSimulationInfo(
                particleType, dimension, arenaXSize, arenaYSize, arenaZSize,
                arenaType, holeDiameter, maxwellDemonMode, attractiveInteractions,
                interactionRadiusMultiplier, energyWellDepth, attractiveWall,
                wallWellWidth, wallWellDepth, false, 0.0);
    }

    private static SimulationInfo createSimulationInfo(
            final ParticleType particleType,
            final int dimension,
            final double arenaXSize,
            final double arenaYSize,
            final double arenaZSize,
            final SimulationInfo.ArenaType arenaType,
            final double holeDiameter,
            final boolean maxwellDemonMode,
            final boolean attractiveInteractions,
            final double interactionRadiusMultiplier,
            final double energyWellDepth,
            final boolean attractiveWall,
            final double wallWellWidth,
            final double wallWellDepth,
            final boolean heatReservoir,
            final double reservoirTemperature) {
        SimulationInfoSupplier supplier = (SimulationInfoSupplier) Proxy.newProxyInstance(
                SimulationInfoSupplier.class.getClassLoader(),
                new Class<?>[]{SimulationInfoSupplier.class},
                (proxy, method, args) -> {
                    String name = method.getName();
                    if ("getArenaType".equals(name)) {
                        return arenaType;
                    }
                    if ("getDimension".equals(name)) {
                        return dimension;
                    }
                    if ("getArenaXSize".equals(name)) {
                        return arenaXSize;
                    }
                    if ("getArenaYSize".equals(name)) {
                        return arenaYSize;
                    }
                    if ("getArenaZSize".equals(name)) {
                        return arenaZSize;
                    }
                    if ("getHoleDiameter".equals(name)) {
                        return holeDiameter;
                    }
                    if ("isMaxwellDemonModeSelected".equals(name)) {
                        return maxwellDemonMode;
                    }
                    if ("areAttractiveInteractionsAllowed".equals(name)) {
                        return attractiveInteractions;
                    }
                    if ("getRadiusOfInteractionMultiplier".equals(name)) {
                        return interactionRadiusMultiplier;
                    }
                    if ("getEnergyWellDepth".equals(name)) {
                        return energyWellDepth;
                    }
                    if ("includeAttractiveWall".equals(name)) {
                        return attractiveWall;
                    }
                    if ("getAttractiveWall".equals(name)) {
                        return SimulationInfo.WallEnum.BOTTOM;
                    }
                    if ("getWallWellWidth".equals(name)) {
                        return wallWellWidth;
                    }
                    if ("getWallWellDepth".equals(name)) {
                        return wallWellDepth;
                    }
                    if ("includeHeatReservoir".equals(name)) {
                        return heatReservoir;
                    }
                    if ("getInitialReservoirTemperature".equals(name)) {
                        return reservoirTemperature;
                    }
                    if ("getNumberOfParticleTypes".equals(name)) {
                        return 1;
                    }
                    if ("getParticleType".equals(name)) {
                        return particleType;
                    }
                    if ("getNumberOfParticles".equals(name)) {
                        return 1;
                    }
                    if ("getParticlePosition".equals(name)) {
                        return new double[]{5.0, 0.0, 0.0};
                    }
                    if ("getParticleVelocity".equals(name)) {
                        return new double[]{0.0, 0.0, 0.0};
                    }
                    if ("getRecordedStatistics".equals(name)) {
                        return new StatisticID[0];
                    }

                    Class<?> returnType = method.getReturnType();
                    if (returnType == boolean.class) {
                        return false;
                    }
                    if (returnType == int.class) {
                        return 0;
                    }
                    if (returnType == double.class) {
                        return 0.0;
                    }
                    return null;
                });
        return new SimulationInfo(supplier);
    }

    private static void assertClose(String label, double actual, double expected) {
        if (Math.abs(actual - expected) > TOLERANCE) {
            throw new AssertionError(
                    label + " expected " + expected + " but got " + actual);
        }
    }

    private static double positionAxis(Particle particle, int axis) {
        if (axis == 0) return particle.getX();
        if (axis == 1) return particle.getY();
        return particle.getZ();
    }

    private static double velocityAxis(Particle particle, int axis) {
        if (axis == 0) return particle.getXVel();
        if (axis == 1) return particle.getYVel();
        return particle.getZVel();
    }

    private static void assertCloseRelative(
            String label, double actual, double expected) {
        double tolerance = Math.max(1.0e-40, Math.abs(expected) * 1.0e-12);
        if (Math.abs(actual - expected) > tolerance) {
            throw new AssertionError(
                    label + " expected " + expected + " but got " + actual);
        }
    }
}
