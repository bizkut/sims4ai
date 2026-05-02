# Decompiled with unpyc3
from luck.luck_tuning import LuckTuning
from sims4.tuning.tunable import TunableTuple, TunableRange, Tunable

class TunableLuckOptionData(TunableTuple):

    def __init__(self, description='The luck specific data for this option.', **kwargs):
        super().__init__(description=description, player_perception=TunableRange(description=f'"\n                The players perception of the option,\n                from "{LuckTuning.PERCEPTION_RANGE.lower_bound} to {LuckTuning.PERCEPTION_RANGE.upper_bound}. For example, if a sim\n                is fishing, pulling up a boot would be\n                seen as {LuckTuning.PERCEPTION_RANGE.lower_bound}, while pulling up a treasure\n                chest would be seen as {LuckTuning.PERCEPTION_RANGE.upper_bound}.\n                ', tunable_type=float, default=0, minimum=LuckTuning.PERCEPTION_RANGE.lower_bound, maximum=LuckTuning.PERCEPTION_RANGE.upper_bound), show_impacts=Tunable(description="""
                If luck influences the selection process and selects this option,
                and this bool is True, then we will telegraph that impact to the player.
                An example of when to turn this off is for \"do nothing\" options, where
                we don't want the game to say \"luck chose something!\" but nothing
                visibly happened for the player.
                """, tunable_type=bool, default=True), **kwargs)

