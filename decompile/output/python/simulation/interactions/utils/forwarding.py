# Decompiled with unpyc3
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit
from tunable_utils.tunable_object_filter import TunableObjectFilterVariant
import sims4.log
logger = sims4.log.Logger('Interactions')

class Forwarding(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'object_filter': TunableObjectFilterVariant(description="""
            The object we want to forward this interaction *on* must satisfy
            this filter.
            """, default=TunableObjectFilterVariant.FILTER_ALL)}

    def is_allowed_to_forward(self, interaction, obj):
        if not self.object_filter.is_object_valid(obj):
            return False
        return True

