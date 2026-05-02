# Decompiled with unpyc3
import services
import sims4
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableReference, TunableResourceKey, OptionalTunable, TunableList, Tunable, TunableMapping
from sims4.tuning.tunable_base import GroupNames
from situations.situation_goal import TunableWeightedSituationGoalReference

class SituationGoalTuningMixin:
    INSTANCE_TUNABLES = FACTORY_TUNABLES = {'main_goal': TunableReference(description="""
            The main goal of the situation. e.g. Get Married
            .""", manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL), allow_none=True, tuning_group=GroupNames.GOALS), 'main_goal_audio_sting': TunableResourceKey(description="""
            The sound to play when the main goal of this situation
            completes.
            """, allow_none=True, default=None, resource_types=(sims4.resources.Types.PROPX,), tuning_group=GroupNames.AUDIO), 'minor_goal_chains': TunableList(description="""
            A list of goal sets, each one starting a chain of goal sets, for selecting minor goals.
            The list is in priority order, first being the most important.
            At most one goal will be selected from each chain.
            """, tunable=TunableReference(description="""
                A goal set to use for selecting minor goals.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL_SET), class_restrictions=('SituationGoalSet',), pack_safe=True), tuning_group=GroupNames.GOALS), 'goal_sub_text': OptionalTunable(description="""
            If enabled, the tuned text will be shown under the goal list.
            """, tunable=TunableLocalizedString(), tuning_group=GroupNames.GOALS), 'goal_button_text': OptionalTunable(description="""
            If enabled, button with tuned text will be added at 
            the bottom of goals display.
            """, tunable=TunableLocalizedString(), tuning_group=GroupNames.GOALS), 'offer_completed_goals': Tunable(description="""
            If selected, goals that have been completed could be offered again.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.GOALS), 'activity_goals': TunableMapping(description="""
            Goals that will be set based off activities chosen. Ideally, there
            should be goals for each of the activities in available_activities.
            When one or more is tuned here with Activity Situation Goal Tracker, the
            activity goal icon shows for the situation cell in Situation Creation UI.
            """, key_name='Activity', key_type=TunableReference(description="""
                An available activity for this Situation.
                """, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_TRADITION), class_restrictions=('SituationActivity',), pack_safe=True), value_type=TunableList(description="""
                Weighted list of goals associated with this activity.
                """, tunable=TunableWeightedSituationGoalReference(pack_safe=True)), tuning_group=GroupNames.GOALS)}

