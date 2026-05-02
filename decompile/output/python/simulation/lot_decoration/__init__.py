# Decompiled with unpyc3
from collections import namedtuple
from sims4.tuning.tunable import TunableSingletonFactory, TunableRealSecond
import sims4.log
decorations_logger = sims4.log.Logger('Lot Decorations', default_owner='jdimailig')
ClientLotDecorationParams = namedtuple('ClientLotDecorationParams', ('fade_duration', 'fade_variation_range', 'client_fade_delay'))
DECORATE_IMMEDIATELY = ClientLotDecorationParams(0, 0, 0)

class TunableClientLotDecorationParams(TunableSingletonFactory):
    FACTORY_TYPE = ClientLotDecorationParams

    def __init__(self, default_fade_duration=0, default_fade_variation_range=0, default_client_fade_delay=0, **kwargs):
        super().__init__(fade_duration=TunableRealSecond(description="""
                Amount of time alloted for fading in a decoration on a lot.
                """, minimum=0, default=default_fade_duration), fade_variation_range=TunableRealSecond(description="""
                Randomized variation time range for fade in that is used 
                so that all deco trims on a lot don't fade in at the same time.
                """, minimum=0, default=default_fade_variation_range), client_fade_delay=TunableRealSecond(description="""
                After an lot decoration request is made, this is the delay 
                amount given to the client decoration system before it starts 
                to fade in the lot decorations.
                
                Note when the request is processed, gameplay has already saved 
                that the lot is 'decorated', so there are save/load implications
                when this is set to a large value.
                """, minimum=0, default=default_client_fade_delay), **kwargs)

