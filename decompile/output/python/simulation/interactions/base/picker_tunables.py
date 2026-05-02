# Decompiled with unpyc3
from sims4.tuning.tunable import TunableMapping, TunableReference, Tunable
import services
import sims4.resources

class TunableBuffWeightMultipliers(TunableMapping):

    def __init__(self, **kwargs):
        super().__init__(description="""
            A mapping of buffs to weight multipliers.  These multiplier will be applied 
            to the autonomy_weight whenever the Sim has that buff.
            """, key_type=TunableReference(services.get_instance_manager(sims4.resources.Types.BUFF), description="""
                The buff the Sim must have to apply this multiplier.
                """), value_type=Tunable(description="""
                Float value to apply to the recipe weight.  The final recipe score 
                will be autonomy_weight times the product of all applicable buff 
                weight multipliers.
                """, tunable_type=float, default=1.0), **kwargs)

