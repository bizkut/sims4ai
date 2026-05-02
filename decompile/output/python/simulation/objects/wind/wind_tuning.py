# Decompiled with unpyc3
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, Tunable, TunableTuple, TunableVariant

class WindSpeedEffect(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'wind_speed': TunableTuple(spin_speed=TunableVariant(description="""
                The spin speed level to set for the sim.
                The locked float are fixed enums on the client.
                """, locked_args={'OFF': 0.0, 'NORMAL': 3.0, 'FAST': 8.0}, default='OFF'), transition_speed=Tunable(description="""
                Set the transition speed of the object.
                The transition speed defines the speed of the
                transition between spin speeds.
                """, tunable_type=float, default=1.0))}

