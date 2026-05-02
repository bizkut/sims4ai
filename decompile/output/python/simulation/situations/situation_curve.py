# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
import operator
from event_testing.resolver import GlobalResolver
from event_testing.tests import TunableTestSet
from scheduler_utils import TunableDayAvailability
from sims4 import random
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableList, TunableTuple, TunableMapping, Tunable, TunableLiteralOrRandomValue, TunedIntervalLiteral, TunableFactory, TunedInterval, TunableReference
from situations.situation_shifts_enums import SituationShiftStrictness
from tunable_multiplier import TunableMultiplier
from tunable_time import Days
import date_and_time
import services
import sims4.log
if TYPE_CHECKING:
    from typing import *
    from situations.situation import Situation
    WeightedSituation = Tuple[(int, Tuple[(Situation, Dict[(str, int)])])]
logger = sims4.log.Logger('Situations')

class _DesiredSituations(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'desired_sim_count': TunableLiteralOrRandomValue(description="""
            The number of Sims desired to be participating in the situation.
            """, tunable_type=int, default=0), 'disable_churn': Tunable(description="""
            If checked, we disable churn for this shift change. That means we
            only fire the situation on shift change, not in between shifts. So
            if you have a situation in this shift and it ends, we don't spin up
            another one on the next churn (based on churn interval). Basically
            means you want a one shot situation, fire and forget.
            
            If unchecked, we will try to maintain the desired number of
            situations at every churn interval during this shift change.
            """, tunable_type=bool, default=False)}

    @TunableFactory.factory_option
    def get_create_params(user_facing=False):
        create_params = {}
        create_params_locked = {}
        if user_facing:
            create_params['user_facing'] = Tunable(description="""
                                                   If enabled, we will start the situation as user facing.
                                                   Note: We can only have one user facing situation at a time,
                                                   so make sure you aren't tuning multiple user facing
                                                   situations to occur at once.
                                                   """, tunable_type=bool, default=False)
        else:
            create_params_locked['user_facing'] = False
        return {'weighted_situations': TunableList(description="""
            A weighted list of situations to be used while fulfilling the
            desired Sim count.
            """, tunable=TunableTuple(situation=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SITUATION), pack_safe=True), params=TunableTuple(description="""
                    Situation creation parameters.
                    """, locked_args=create_params_locked, **create_params), weight=Tunable(tunable_type=int, default=1), weight_multipliers=TunableMultiplier.TunableFactory(description="""
                    Tunable tested multiplier to apply to weight.
                    
                    *IMPORTANT* The only participants that work are ones
                    available globally, such as Lot and ActiveHousehold. Only
                    use these participant types or use tests that don't rely
                    on any, such as testing all objects via Object Criteria
                    test or testing active zone with the Zone test.
                    """, locked_args={'base_value': 1}), tests=TunableTestSet(description="""
                    A set of tests that must pass for the situation and weight
                    pair to be available for selection.
                    
                    *IMPORTANT* The only participants that work are ones
                    available globally, such as Lot and ActiveHousehold. Only
                    use these participant types or use tests that don't rely
                    on any, such as testing all objects via Object Criteria
                    test or testing active zone with the Zone test.
                    """)))}

    def get_weighted_situations(self, predicate=lambda _: True):
        resolver = GlobalResolver()

        def get_weight(item):
            if not predicate(item.situation):
                return 0
            if not item.tests.run_tests(resolver):
                return 0
            return item.weight*item.weight_multipliers.get_multiplier(resolver)*item.situation.weight_multipliers.get_multiplier(resolver)

        weighted_situations = tuple((get_weight(item), (item.situation, dict(item.params.items()))) for item in self.weighted_situations)
        return weighted_situations

    def get_situation_and_params(self, predicate=lambda _: True, additional_situations=None):
        weighted_situations = self.get_weighted_situations(predicate=predicate)
        if additional_situations is not None:
            weighted_situations = tuple(weighted_situations) + tuple(additional_situations)
        situation_and_params = random.weighted_random_item(weighted_situations)
        if situation_and_params is not None:
            return situation_and_params
        return (None, {})

class SituationCurveBase:

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._additional_count_multiplier = 1

    def set_additional_count_multiplier(self, additional_count_multiplier:'int') -> 'None':
        self._additional_count_multiplier = additional_count_multiplier

    def _is_shift_churn_disabled(self, desire:'_DesiredSituations') -> 'bool':
        if desire is None:
            return False
        return desire.disable_churn

    def _get_sim_count_for_desired_situations(self, desire:'_DesiredSituations') -> 'Optional[TunedInterval, TunedIntervalLiteral]':
        if desire is None:
            return TunedIntervalLiteral(0)
        resolver = GlobalResolver()
        sim_count_multiplier = self.desired_sim_count_multipliers.get_multiplier(resolver)
        sim_count_multiplier *= self._additional_count_multiplier
        lower_bound = round(desire.desired_sim_count.lower_bound*sim_count_multiplier)
        upper_bound = round(desire.desired_sim_count.upper_bound*sim_count_multiplier)
        return TunedInterval(lower_bound, upper_bound)

    def _get_situation_and_params(self, desire:'_DesiredSituations', predicate=lambda _: True, additional_situations=None):
        if desire is None:
            return
        situation_and_params = desire.get_situation_and_params(predicate=predicate, additional_situations=additional_situations)
        return situation_and_params

    def _debug_output_schedule(self, output, weighted_situations, num_spaces):
        for (weight, situation_and_params) in weighted_situations:
            output(' '*num_spaces + '{}: {}'.format(situation_and_params[0].__name__, weight))

class SituationCurve(SituationCurveBase, HasTunableSingletonFactory, AutoFactoryInit):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, **kwargs):
        keys = set()
        for item in value.entries:
            days = item.days_of_the_week
            for (day, enabled) in days.items():
                if enabled:
                    if day in keys:
                        logger.error('WalkbyTuning {} has multiple population curves for the day {}.', source, day, owner='manus')
                    else:
                        keys.add(day)
            if item.walkby_desire_by_time_of_day:
                for hour in item.walkby_desire_by_time_of_day.keys():
                    if hour < 0 or hour > 24:
                        logger.error('Situation Curve in {} has in invalid hour of the day {}. Range: [0, 24].', source, hour, owner='manus')
            else:
                logger.error("Situation Curve in {}'s days {} has no walkby desire population curve.", source, days, owner='manus')

    FACTORY_TUNABLES = {'verify_tunable_callback': _verify_tunable_callback}

    @TunableFactory.factory_option
    def get_create_params(**kwargs):
        return {'entries': TunableList(description="""
                A list of tuples declaring a relationship between days of the week
                and desire curves.
                """, tunable=TunableTuple(description="""
                    The first value is the day of the week that maps to a desired
                    curve of population by time of the day.
                    
                    days_of_the_week    population_desire_by_time_of_day
                        M,Th,F                time_curve_1
                        W,Sa                  time_curve_2
                        
                    By production/design request we do not support multiple
                    population curves for the same day. e.g. if you want something
                    special to occur at noon on a Wednesday, make a unique curve for
                    Wednesday and apply the changes to it.
                    """, days_of_the_week=TunableDayAvailability(), walkby_desire_by_time_of_day=TunableMapping(description="""
                        Each entry in the map has two columns. The first column is
                        the hour of the day (0-24) that maps to a desired list of
                        population (second column).
                        
                        The entry with starting hour that is closest to, but before
                        the current hour will be chosen.
                        
                        Given this tuning: 
                            hour_of_day           desired_situations
                            6                     [(w1, s1), (w2, s2)]
                            10                    [(w1, s2)]
                            14                    [(w2, s5)]
                            20                    [(w9, s0)]
                            
                        if the current hour is 11, hour_of_day will be 10 and desired is [(w1, s2)].
                        if the current hour is 19, hour_of_day will be 14 and desired is [(w2, s5)].
                        if the current hour is 23, hour_of_day will be 20 and desired is [(w9, s0)].
                        if the current hour is 2, hour_of_day will be 20 and desired is [(w9, s0)]. (uses 20 tuning because it is not 6 yet)
                        
                        The entries will be automatically sorted by time.
                        """, key_name='hour_of_day', key_type=Tunable(tunable_type=int, default=0), value_name='desired_walkby_situations', value_type=_DesiredSituations.TunableFactory(get_create_params=kwargs)))), 'desired_sim_count_multipliers': TunableMultiplier.TunableFactory(description="""
                Tunable tested multiplier to apply to the desired sim count.
                """, locked_args={'base_value': 1})}

    def _get_sorted_situation_schedule(self, day):
        situation_schedule = []
        for item in self.entries:
            enabled = item.days_of_the_week.get(day, None)
            if enabled:
                for (beginning_hour, situations) in item.walkby_desire_by_time_of_day.items():
                    situation_schedule.append((beginning_hour, situations))
        situation_schedule.sort(key=operator.itemgetter(0))
        return situation_schedule

    def _get_desired_situations(self):
        if not self.entries:
            return
        time_of_day = services.time_service().sim_now
        hour_of_day = time_of_day.hour()
        day = time_of_day.day()
        situation_schedule = self._get_sorted_situation_schedule(day)
        if not situation_schedule:
            return
        entry = situation_schedule[-1]
        desire = entry[1]
        for entry in situation_schedule:
            if entry[0] <= hour_of_day:
                desire = entry[1]
            else:
                break
        return desire

    @property
    def is_shift_churn_disabled(self):
        return self._is_shift_churn_disabled(self._get_desired_situations())

    def get_desired_sim_count(self) -> 'Optional[TunedInterval, TunedIntervalLiteral]':
        return self._get_sim_count_for_desired_situations(self._get_desired_situations())

    def get_missed_situations(self, strictness:'SituationShiftStrictness'=SituationShiftStrictness.DESTROY) -> 'Optional[List[WeightedSituation]]':
        time_now = services.time_service().sim_now
        situation_schedule_today = self._get_sorted_situation_schedule(time_now.day())
        if not situation_schedule_today:
            return
        missed_situations = []
        schedule_before_now = [(scheduled_hour, desired_situations) for (scheduled_hour, desired_situations) in reversed(situation_schedule_today) if scheduled_hour <= time_now.hour()]
        schedule_after_now = [(scheduled_hour, desired_situations) for (scheduled_hour, desired_situations) in reversed(situation_schedule_today) if scheduled_hour > time_now.hour()]
        schedule_last_24_hours = schedule_before_now + schedule_after_now
        for (scheduled_hour, desired_situations) in schedule_last_24_hours:
            if len(missed_situations) > 0 and strictness == SituationShiftStrictness.DESTROY:
                break
            weighted_situations = desired_situations.get_weighted_situations()
            situation_and_params = random.weighted_random_item(weighted_situations)
            if situation_and_params is None:
                continue
            shift_duration_minutes = situation_and_params[0].duration
            if shift_duration_minutes <= 0:
                continue
            day = time_now.day()
            week = time_now.week()
            if scheduled_hour > time_now.hour():
                yesterday = (day - 1) % 7
                is_yesterday_enabled = self.entries[0].days_of_the_week.get(yesterday, None)
                if is_yesterday_enabled:
                    day = yesterday
                    if day == 6 and week >= 1:
                        week = week - 1
            time_shift_started = date_and_time.date_and_time_from_week_time(week, date_and_time.DATE_AND_TIME_ZERO) + date_and_time.create_time_span(days=day, hours=scheduled_hour)
            if time_shift_started <= time_now:
                minutes_since_shift_started = time_now.absolute_minutes() - time_shift_started.absolute_minutes()
                minutes_remaining_in_shift = shift_duration_minutes - minutes_since_shift_started
                if minutes_remaining_in_shift > 0 and situation_and_params is not None:
                    situation_and_params[1]['duration_override'] = date_and_time.create_time_span(minutes=minutes_remaining_in_shift)
                    situation_and_params[1]['desired_sim_count'] = self._get_sim_count_for_desired_situations(desired_situations).random_int()
                    missed_situations.append(situation_and_params)
        return missed_situations

    def get_timespan_to_next_shift_time(self, time_of_day):
        if not self.entries:
            return
        days_to_schedule_ahead = 1
        current_day = time_of_day.day()
        next_day = (current_day + days_to_schedule_ahead) % 7
        next_day_sorted_times = self._get_sorted_situation_schedule(next_day)
        if next_day_sorted_times:
            next_shift_hour = next_day_sorted_times[0][0]
        else:
            next_shift_hour = 0
        now = services.time_service().sim_now
        sorted_times = self._get_sorted_situation_schedule(current_day)
        scheduled_day = int(now.absolute_days())
        now_hour = now.hour()
        for (shift_hour, _) in sorted_times:
            if shift_hour > now_hour:
                next_shift_hour = shift_hour
                break
        else:
            scheduled_day += 1
        future = date_and_time.create_date_and_time(days=scheduled_day, hours=next_shift_hour)
        time_span_until = future - now
        return time_span_until

    def get_weighted_situations(self, predicate=lambda _: True):
        desire = self._get_desired_situations()
        if desire is None:
            return
        weighted_situations = desire.get_weighted_situations(predicate=predicate)
        return weighted_situations

    def get_situation_and_params(self, predicate=lambda _: True, additional_situations=None):
        return self._get_situation_and_params(self._get_desired_situations(), predicate, additional_situations)

    def debug_output_schedule(self, output):
        for entry in self.entries:
            output('Days:' + ', '.join(day.name for day in Days if entry.days_of_the_week[day]))
            situation_schedule = list((hour, desire) for (hour, desire) in entry.walkby_desire_by_time_of_day.items())
            situation_schedule.sort(key=operator.itemgetter(0))
            for (hour, desire) in situation_schedule:
                output('  Hour: {}'.format(hour))
                self._debug_output_schedule(output, desire.get_weighted_situations(), num_spaces=4)

class ShiftlessDesiredSituations(SituationCurveBase, HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {}

    @TunableFactory.factory_option
    def get_create_params(**kwargs):
        return {'_desired_situations': _DesiredSituations.TunableFactory(get_create_params=kwargs), 'desired_sim_count_multipliers': TunableMultiplier.TunableFactory(description="""
                Tunable tested multiplier to apply to the desired sim count.
                """, locked_args={'base_value': 1})}

    @property
    def is_shift_churn_disabled(self):
        return self._is_shift_churn_disabled(self._desired_situations)

    @staticmethod
    def get_missed_situations(self, strictness:'SituationShiftStrictness'=SituationShiftStrictness.DESTROY) -> 'Optional[List[WeightedSituation]]':
        return []

    def get_desired_sim_count(self):
        return self._get_sim_count_for_desired_situations(self._desired_situations)

    def get_timespan_to_next_shift_time(self, time_of_day):
        pass

    def get_situation_and_params(self, predicate=lambda _: True, additional_situations=None):
        return self._get_situation_and_params(self._desired_situations, predicate, additional_situations)

    def debug_output_schedule(self, output):
        output('Shiftless')
        self._debug_output_schedule(output, self._desired_situations.get_weighted_situations(), num_spaces=2)

