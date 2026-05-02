# Decompiled with unpyc3
import services
import sims4
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, Tunable, TunableReference
from sims4.tuning.tunable_base import ExportModes

class KingdomSimClientFixup(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'level': Tunable(description="""
            The level of the kingdom this Sim belongs to.
            """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary), 'priority': Tunable(description="""
            The priority of the sim in the kingdom.
            """, tunable_type=int, default=1, export_modes=ExportModes.ClientBinary), 'inheriting_premade_sim': TunableReference(description="""
        The premade Sim that will inherit the title and kingdom of this Sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), export_modes=ExportModes.ClientBinary, class_restrictions='PremadeSimTemplate')}

