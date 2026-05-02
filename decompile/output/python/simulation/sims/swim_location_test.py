# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from event_testing import test_base
from event_testing.results import TestResult
from caches import cached_test
from interactions import ParticipantTypeSingle
from routing import SurfaceType
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableVariant, Tunable

def get_routing_surface_type(sim, check_vehicle_surface) -> 'SurfaceType':
    vehicle = sim.parented_vehicle
    if check_vehicle_surface and vehicle is not None:
        routing_surface = vehicle.routing_surface
    else:
        routing_surface = sim.routing_surface
    return routing_surface.type

def is_sim_or_vehicle_in_pool(sim, check_vehicle_surface) -> 'bool':
    vehicle = sim.parented_vehicle
    if check_vehicle_surface and vehicle is not None:
        in_pool = vehicle.in_pool
    else:
        in_pool = sim.in_pool
    return in_pool

class _SwimInPoolTest:

    def evaluate(self, sim, in_tooltip, invert, check_vehicle_surface=False):
        routing_surface_type = get_routing_surface_type(sim, check_vehicle_surface)
        if routing_surface_type == SurfaceType.SURFACETYPE_POOL and is_sim_or_vehicle_in_pool(sim, check_vehicle_surface):
            if invert:
                return TestResult(False, 'Test inverted: {} is in a pool.', sim, tooltip=in_tooltip)
            return TestResult.TRUE
        if invert:
            return TestResult.TRUE
        else:
            return TestResult(False, '{} is not in a pool.', sim, tooltip=in_tooltip)

class _SwimInOceanTest:

    def evaluate(self, sim, in_tooltip, invert, check_vehicle_surface=False):
        routing_surface_type = get_routing_surface_type(sim, check_vehicle_surface)
        if routing_surface_type == SurfaceType.SURFACETYPE_POOL and not is_sim_or_vehicle_in_pool(sim, check_vehicle_surface):
            if invert:
                return TestResult(False, 'Test inverted: {} is in an ocean.', sim, tooltip=in_tooltip)
            return TestResult.TRUE
        if invert:
            return TestResult.TRUE
        else:
            return TestResult(False, '{} is not in an ocean.', sim, tooltip=in_tooltip)

class _SimInWaterTest:

    def evaluate(self, sim, in_tooltip, invert, check_vehicle_surface=False):
        routing_surface_type = get_routing_surface_type(sim, check_vehicle_surface)
        if routing_surface_type == SurfaceType.SURFACETYPE_POOL:
            if invert:
                return TestResult(False, 'Test inverted: {} is in the water.', sim, tooltip=in_tooltip)
            return TestResult.TRUE
        if invert:
            return TestResult.TRUE
        else:
            return TestResult(False, '{} is not in the water.', sim, tooltip=in_tooltip)

class SwimLocationTest(HasTunableSingletonFactory, AutoFactoryInit, test_base.BaseTest):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The subject to test to determine whether they are
            in a certain body of water
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'test': TunableVariant(description="""
            The type of body of water we are testing for
            """, default='swim_in_pool', locked_args={'swim_in_pool': _SwimInPoolTest(), 'swim_in_ocean': _SwimInOceanTest(), 'any': _SimInWaterTest()}), 'invert': Tunable(description="""
            Inverts the result of tuned test.
            """, tunable_type=bool, default=False), 'check_vehicle_surface': Tunable(description="""
            If True, and the Sim is in a vehicle, uses the vehicles routing surface instead.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'subjects': self.subject}

    @cached_test
    def __call__(self, subjects):
        subject = next(iter(subjects), None)
        if subject is None:
            return TestResult(False, 'SwimLocationTest: Subject is None')
        if subject.is_sim:
            sim = subject.get_sim_instance()
            if sim is None:
                return TestResult(False, 'SwimLocationTest: Sim is not instanced')
            return self.test.evaluate(sim, self.tooltip, self.invert, self.check_vehicle_surface)
        else:
            return TestResult(False, 'SwimLocationTest: Subject is not a Sim')

