# Decompiled with unpyc3
from situations.dynamic_situation_goal_tracker import DynamicSituationGoalTracker, SimpleSituationGoalTracker, ActivitySituationGoalTracker
from situations.situation_goal_tracker import SituationGoalTracker
from situations.situation_graphed_goal_tracker import SituationGraphedGoalTracker
from situations.situation_serialization import GoalTrackerType
from sims4.tuning.tunable import TunableFactory, TunableVariant
FORCE_USER_FACING_GOAL_TRACKERS = [GoalTrackerType.SIMPLE_GOAL_TRACKER]

class TunableSituationGoalTracker(TunableFactory):

    @staticmethod
    def _get_situation_goal_tracker(situation=None):
        return (GoalTrackerType.STANDARD_GOAL_TRACKER, None if situation is None else SituationGoalTracker(situation))

    FACTORY_TYPE = _get_situation_goal_tracker

class TunableDynamicSituationGoalTracker(TunableFactory):

    @staticmethod
    def _get_dynamic_goal_tracker(situation=None):
        return (GoalTrackerType.DYNAMIC_GOAL_TRACKER, None if situation is None else DynamicSituationGoalTracker(situation))

    FACTORY_TYPE = _get_dynamic_goal_tracker

class TunableSimpleSituationGoalTracker(TunableFactory):

    @staticmethod
    def _get_simple_goal_tracker(situation=None):
        return (GoalTrackerType.SIMPLE_GOAL_TRACKER, None if situation is None else SimpleSituationGoalTracker(situation))

    FACTORY_TYPE = _get_simple_goal_tracker

class TunableActivitySituationGoalTracker(TunableFactory):

    @staticmethod
    def _get_activity_goal_tracker(situation=None):
        return (GoalTrackerType.ACTIVITY_GOAL_TRACKER, None if situation is None else ActivitySituationGoalTracker(situation))

    FACTORY_TYPE = _get_activity_goal_tracker

class TunableSituationGraphedGoalTracker(TunableFactory):

    @staticmethod
    def _get_situation_graphed_goal_tracker(situation=None):
        return (GoalTrackerType.STANDARD_GRAPHED_GOAL_TRACKER, None if situation is None else SituationGraphedGoalTracker(situation))

    FACTORY_TYPE = _get_situation_graphed_goal_tracker

class TunableSituationGoalTrackerVariant(TunableVariant):

    def __init__(self, *args, default='situation_goal_tracker', **kwargs):
        super().__init__(*args, situation_goal_tracker=TunableSituationGoalTracker(description="""
                Standard goal tracker used by situations with chained major and minor goals.
                """), dynamic_situation_goal_tracker=TunableDynamicSituationGoalTracker(description="""
                Goal tracker that tracks a list of goals and associated preferences. Goals are
                unchained, without major/minor structure.
                
                Primary use is for Holidays.
                """), simple_situation_goal_tracker=TunableSimpleSituationGoalTracker(description="""
                Goal tracker that tracks a list of goals. Goals are unchained, without major/minor
                structure.
                """), activity_situation_goal_tracker=TunableActivitySituationGoalTracker(description="""
                Goal tracker that uses activities selected by the user to determine a list of goals.
                Goals are unchained, but maintain a major/minor structure.
                """), situation_graphed_goal_tracker=TunableSituationGraphedGoalTracker(description="""
                Standard goal tracker used by situations with graphed minor goals.
                """), default=default, **kwargs)

