# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from routing.portals.portal_location import _PortalLocation
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableRange, TunableVariant

class PortalCostTraversalLength(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'multiplier': TunableRange(tunable_type=float, default=1, minimum=0)}

    def __call__(self, start:'_PortalLocation', end:'_PortalLocation', *_, **__) -> 'float':
        if self.multiplier == 1:
            return -1
        cost = (start.position - end.position).magnitude()*self.multiplier
        return cost

class PortalCostAsymmetrical(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'go_there_cost': TunableRange(tunable_type=float, default=1, minimum=0, maximum=9999), 'go_back_cost': TunableRange(tunable_type=float, default=1, minimum=0, maximum=9999)}

    def __call__(self, is_going_there:'bool', *_, **__) -> 'float':
        if is_going_there:
            return self.go_there_cost
        return self.go_back_cost

class PortalCostFixed(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'cost': TunableRange(tunable_type=float, default=1, minimum=0, maximum=9999)}

    def __call__(self, *_, **__) -> 'float':
        return self.cost

class TunablePortalCostVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        return super().__init__(*args, traversal_length=PortalCostTraversalLength.TunableFactory(), fixed_cost=PortalCostFixed.TunableFactory(), asymmetrical_fixed_cost=PortalCostAsymmetrical.TunableFactory(), default='traversal_length', **kwargs)

