# Decompiled with unpyc3
from careers.career_ops import CareerTimeOffReason
from interactions.utils.loot import LootActions
from sims4.tuning.tunable import TunablePackSafeReference, TunableMapping, TunableEnumEntry, Tunable, TunableTuple, TunableList, TunableThreshold, TunableReference
from situations.situation_types import SituationMedal
from tunable_time import TunableTimeOfDay, TunableTimeSpan
from ui.ui_dialog_notification import UiDialogNotification
import enum
import services
import sims4

class HolidayState(enum.Int, export=False):
    INITIALIZED = ...
    PRE_DAY = ...
    RUNNING = ...
    SHUTDOWN = ...

class TraditionPreference(enum.Int):
    DOES_NOT_CARE = 0
    LIKES = 1
    LOVES = 2

TRADITION_PREFERENCE_CARES = frozenset((TraditionPreference.LIKES, TraditionPreference.LOVES))

class HolidayTuning:
    HOLIDAY_SITUATION = TunablePackSafeReference(description="""
        Reference to the holiday situation.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION))
    HOLIDAY_JOB = TunablePackSafeReference(description="""
        Holiday Situation Job.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB))
    HOLIDAY_DURATION = TunableTimeSpan(description="""
        The number of hours the main holidays and surprise holidays run for.
        """, default_hours=22, locked_args={'days': 0, 'minutes': 0})
    HOLIDAY_TIME_OFF_REASON = TunableEnumEntry(description="""
        The holiday time off reason.
        """, tunable_type=CareerTimeOffReason, default=CareerTimeOffReason.NO_TIME_OFF)
    MAIN_HOLIDAY_START_TIME = TunableTimeOfDay(description="""
        The start time for main holidays.
        """, default_hour=6)
    HOLIDAY_NOTIFICATION_INFORMATION = TunableMapping(description="""
        Notification to be shown based on the medal achieved.
        """, key_type=TunableEnumEntry(description="""
            The medal achieved for the situation.
            """, tunable_type=SituationMedal, default=SituationMedal.GOLD), value_type=UiDialogNotification.TunableFactory(description="""
            The notification to be shown.
            0 - Sim
            1 - Holiday Name
            """))
    HOLIDAY_SCORING_INFORMATION = TunableList(description="""
        Information related to scoring the holiday situation based on the number
        of traditions a Sim LIKES or LOVES.
        
        Order is important. The first threshold that passes returns the maximum
        score associated with it. Because of this, order the thresholds from
        greater to lesser threshold values.
        
        If no thresholds pass, the situation will have an undefined maximum
        score.
        """, tunable=TunableTuple(description="""
            The number of traditions a Sim cares about that determines the 
            maximum score to use and the rewards to be given for the holiday 
            situation.
            """, max_score=Tunable(description="""
                The maximum score for the holiday situation. 
                """, tunable_type=int, default=0), reward=TunableMapping(description="""
                Reward to be given based on the medal achieved.
                """, key_type=TunableEnumEntry(description="""
                    The medal achieved for the situation.
                    """, tunable_type=SituationMedal, default=SituationMedal.GOLD), value_type=TunableReference(description="""
                    The reward to be given.
                    """, manager=services.get_instance_manager(sims4.resources.Types.REWARD), pack_safe=True)), threshold=TunableThreshold(description="""
                The number of traditions that a Sim cares about that determines
                which score and rewards are used.
                """)))
    TRADITION_PREFERENCE_SCORE_MULTIPLIER = TunableMapping(description="""
        Map of tradition preference to score multiplier, that is used to
        modify the score a Sim receives when they complete a holiday tradition
        based on their preferences.
        """, key_type=TunableEnumEntry(description="""
            A Sim's tradition preference.
            """, tunable_type=TraditionPreference, default=TraditionPreference.LIKES), value_type=Tunable(description="""
            The score multiplier for the preference.
            """, tunable_type=float, default=1))
    HOLIDAY_DISPLAY_DELAY = TunableTimeSpan(description="""
        The number of hours that elapses from the start of the holiday
        before UI shows the full UI. 
        """, default_hours=3, locked_args={'days': 0, 'minutes': 0})

