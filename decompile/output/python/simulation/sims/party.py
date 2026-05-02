# Decompiled with unpyc3
from interactions import ParticipantType
from sims4.tuning.tunable import TunableList
from statistics.statistic_ops import TunableStatisticChange

class Party:
    RALLY_FALSE_ADS = TunableList(description=""" 
        A list of false advertisement for rallyable interactions. Use this
        tunable to entice Sims to autonomously choose rallyable over non-
        rallyable interactions.
        """, tunable=TunableStatisticChange(locked_args={'subject': ParticipantType.Actor, 'advertise': True}))

