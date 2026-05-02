# Decompiled with unpyc3
import sims4
from sims4.resources import Types
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableReference, TunableTuple
import services
import tag

class EnvironmentScoreTuning:
    ENVIRONMENT_SCORE_BROADCASTER = TunableReference(description="""
        The singleton broadcaster that groups all scoring objects. The
        constraints on this broadcaster determine the constraint within which a
        Sim is affected by environment score.
        """, manager=services.get_instance_manager(sims4.resources.Types.BROADCASTER), class_restrictions=('BroadcasterEnvironmentScore',))
    ENVIRONMENT_SCORE_MOODS = TunableMapping(description="""
        Tags on Objects correspond to a particular Mood.
                
        When an object is going to contribute to the environment score, put a
        tag in it's catalog object, and make sure that tag points to a Mood
        here.
        """, key_type=TunableEnumEntry(description="""
            The Tag that corresponds to mood and environmental scoring data.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID), value_type=TunableReference(description="""
            The mood that the Sim must be in for an object that emits this mood
            to score. Corresponds to the mood_tag.
            """, manager=services.get_instance_manager(sims4.resources.Types.MOOD), class_restrictions=('Mood',)), key_name='object_tag', value_name='mood')
    NEGATIVE_ENVIRONMENT_SCORING = TunableReference(description="""
        Defines the ranges and corresponding buffs to apply for negative
        environmental contribution.
        
        Be sure to tune min, max, and the different states. The convergence
        value is what will remove the buff. Suggested to be 0.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',))
    POSITIVE_ENVIRONMENT_SCORING = TunableReference(description="""
        Defines the ranges and corresponding buffs to apply for positive
        environmental contribution.
        
        Be sure to tune min, max, and the different states. The convergence
        value is what will remove the buff. Suggested to be 0.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',))
    BUILD_OBJECTS_ENVIRONMENT_SCORING = TunableTuple(description="""
        Defines the statistics which track the value of positive and negative
        environmental contribution from build objects.
        """, negative_environment_scoring=TunableReference(description="""
            Negative environmental statistic.
            """, manager=services.get_instance_manager(Types.STATISTIC), class_restrictions=('Statistic',)), positive_environment_scoring=TunableReference(description="""
            Positive environmental statistic.
            """, manager=services.get_instance_manager(Types.STATISTIC), class_restrictions=('Statistic',)))
    ENABLE_AFFORDANCE = TunableReference(description="""
        The interaction that will turn on Environment Score for a particular
        object. This interaction should set a state on the object that will
        have multipliers of 1 and adders of 0 for all moods.
        """, manager=services.get_instance_manager(Types.INTERACTION))
    DISABLE_AFFORDANCE = TunableReference(description="""
        The interaction that will turn off Environment Score for a particular
        object. This interaction should set a state on the object that will
        have multipliers of 0 and adders of 0 for all moods.
        """, manager=services.get_instance_manager(Types.INTERACTION))
    ENABLED_STATE_VALUE = TunableReference(description="""
        A state value that indicates the object should be contributing
        Environment Score.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))
    DISABLED_STATE_VALUE = TunableReference(description="""
        A state value that indicates the object should not be contributing
        Environment Score.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))

