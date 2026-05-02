# Decompiled with unpyc3
from event_testing.tests import TunableTestSet
from sims4.tuning.tunable import TunableRange
from tag import TunableTags
from tunable_multiplier import TestedSum
from tunable_time import TunableTimeOfDay

class SicknessTuning:
    SICKNESS_TIME_OF_DAY = TunableTimeOfDay(description="""
        Hour of day in which sicknesses will be distributed to Sims.
        """, default_hour=3)
    SICKNESS_TESTS = TunableTestSet(description="""
        Test sets determining whether or not a given Sim may become sick at all.
        These tests run before we attempt to roll on whether or not 
        the Sim can avoid becoming sick. 
        (ORs of ANDs)
        """)
    SICKNESS_CHANCE = TestedSum.TunableFactory(description="""
        Chance of any given Sim to become sick.  
        
        Chance is out of 100.
        
        When the sum of the base value and values from passed tests are
        greater than 100, the Sim is guaranteed to become sick during a 
        sickness distribution pass.
        
        When 0 or below, the Sim will not get sick.
        """)
    PREVIOUS_SICKNESSES_TO_TRACK = TunableRange(description="""
        Number of previous sicknesses to track.  Can use this to help promote
        variation of sicknesses a Sim receives over time.""", tunable_type=int, minimum=0, default=1)
    EXAM_TYPES_TAGS = TunableTags(description="""
        Tags that represent the different types of objects that are used
        to run exams.
        """, filter_prefixes=('interaction',))

