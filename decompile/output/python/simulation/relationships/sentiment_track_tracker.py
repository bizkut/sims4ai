# Decompiled with unpyc3
from __future__ import annotations
from event_testing.test_events import TestEvent
from sims.sim_info import SimInfo
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from relationships.sentiment_track import SentimentTrack
import alarms
import clock
import date_and_time
import services
import sims4.resources
from balloon.balloon_enums import BALLOON_TYPE_LOOKUP, BalloonTypeEnum
from balloon.balloon_request import BalloonRequest
from balloon.tunable_balloon import TunableBalloon
from date_and_time import create_time_span, TimeSpan
from distributor.shared_messages import IconInfoData
from event_testing.resolver import DoubleSimResolver, SingleSimResolver, Resolver
from interactions.utils.tunable_icon import TunableIconVariant
from objects.components.types import PROXIMITY_COMPONENT
from relationships.relationship_enums import SentimentSignType, SentimentType
from relationships.relationship_track_tracker import RelationshipTrackTracker
from sims.sim_info_types import Age
from sims4.math import Threshold
from sims4.random import weighted_random_item
from sims4.tuning.geometric import TunableVector3
from sims4.tuning.tunable import Tunable, TunableRange, TunableSimMinute, TunableTuple, TunableEnumEntry, TunableResourceKey
from tunable_multiplier import TunableMultiplier
logger = sims4.log.Logger('Relationship', default_owner='boster')

class DelayedBalloonInfo:

    def __init__(self):
        self.owner_sim_info = None
        self.track_type = None
        self.icon_info = None
        self.alarm_handle = None

class SentimentTrackTracker(RelationshipTrackTracker):
    SENTIMENT_CAP = TunableRange(description="""
        Maximum amount of sentiments that one sim can have towards another individual sim.
        If someone wants to make this a value higher than 4, please sync up with a GPE lead first.
        """, tunable_type=int, default=4, maximum=4, minimum=1)
    MAX_AGE_CHANGING_SENTIMENT_CAP = Tunable(description="""
        Maximum amount of age changing sentiments a Sim can have.
        """, tunable_type=int, default=3)
    PROXIMITY_LOOT_COOLDOWN = TunableSimMinute(description="""
        The number of seconds until a sim is allowed to attempt to roll to get a buff from a SentimentTrack that 
        they have towards a specific sim.
        """, default=100, minimum=0)
    PROXIMITY_NO_LOOT_CHANCE_WEIGHT = TunableMultiplier.TunableFactory(description="""
        The weighted chance that a sim may roll to not get a loot when coming in proximity of a sim that they have a
        sentiment towards.
        """)
    NEGATIVE_LONG_TERM_VALUE_THRESHOLD = Tunable(description="""
        The SentimentTrack value below which a positive long-term SentimentTrack can replace a negative 
        long-term SentimentTrack
        """, tunable_type=int, default=1)
    LONG_TERM_PRIORITY_VALUE_THRESHOLD = Tunable(description="""
        The SentimentTrack value below which a lower priority long-term SentimentTrack can replace a higher priority 
        long-term SentimentTrack.
        """, tunable_type=int, default=1)
    PRIORITY_VALUE_ADJUSTMENT = Tunable(description="""
        When failing to add an opposite sign long-term SentimentTrack due to existing having higher priority,
        This will be a whole number value added to the existing long term SentimentTrack value.
        """, tunable_type=int, default=0)
    LONG_TERM_VALUE_ADJUSTMENT = Tunable(description="""
        When failing to add a positive long-term SentimentTrack. This will be a whole number value added to the 
        negative long term SentimentTrack value.
        """, tunable_type=int, default=1)
    NEGATIVE_SHORT_TERM_VALUE_THRESHOLD = Tunable(description="""
        SentimentTrack value below which a positive short-term SentimentTrack can
        replace all negative short-term SentimentTracks
        """, tunable_type=int, default=1)
    SHORT_TERM_VALUE_ADJUSTMENT = Tunable(description="""
        When failing to add a positive short-term SentimentTrack. This will be a whole number value added to the 
        existing negative short term SentimentTrack values.
        """, tunable_type=int, default=1)
    BALLOON_DATA = TunableTuple(description="""
        Information that will be used to create a balloon when a sentiment gets added to a sim.
        """, balloon_types=TunableTuple(description="""
            The Visual Style of the balloon background.
            """, default_type=TunableEnumEntry(description="""
                The default visual style of the balloon background.
                """, tunable_type=BalloonTypeEnum, default=BalloonTypeEnum.SENTIMENT), infant_type=TunableEnumEntry(description="""
                The infant's visual style of the balloon background.
                """, tunable_type=BalloonTypeEnum, default=BalloonTypeEnum.SENTIMENT_INFANT)), icon=TunableIconVariant(description="""
            The Icon that will be showed within the balloon.
            """), overlay=TunableResourceKey(description="""
            The overlay for the balloon, if present.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True), duration=TunableRange(description="""
            The duration, in seconds, that a balloon should last.
            """, tunable_type=float, default=TunableBalloon.BALLOON_DURATION, minimum=0.0), balloon_view_offsets=TunableTuple(description="""
            The Vector3 offsets from the balloon bone to the thought balloon. 
            """, default_offset=TunableVector3(description="""
                The default Vector3 offset from the balloon bone to the thought balloon. 
                """, default=TunableVector3.DEFAULT_ZERO), infant_offset=TunableVector3(description="""
                The infant Vector3 offset from the balloon bone to the thought balloon. 
                """, default=TunableVector3.DEFAULT_ZERO)), balloon_stack_window_seconds=TunableRange(description="""
            The delay in seconds that a sentiment bubble should wait and see
            if similar sentiments on the same sim is triggered (generally towards multiple other sims).
            If similar sentiments are detected within the time window, they will be condensed into a 
            \"multi-sentiment\" visual treatment. Numbers are in sim seconds 
            """, tunable_type=int, default=10, minimum=10), multi_sim_icon=TunableResourceKey(description="""
            The Icon that will be showed within the balloon for sentiments towards multiple sims.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True))
    _balloon_info_map = {}
    __slots__ = 'proximity_cooldown_end_time'

    def __init__(self, rel_data):
        super().__init__(rel_data)
        self.proximity_cooldown_end_time = None
        services.get_event_manager().register_single_event(self, TestEvent.AgedUp)

    def on_sim_creation(self, sim):
        if len(self) > 0:
            instanced_actor = services.sim_info_manager().get(self.rel_data.sim_id_a).get_sim_instance()
            if instanced_actor is sim:
                instanced_actor.get_component(PROXIMITY_COMPONENT).register_proximity_callback(self.rel_data.sim_id_b, self._on_target_in_proximity)

    def on_initial_startup(self):
        self.add_on_remove_callback(self._on_num_sentiments_changed)

    def _try_add_sentiment_longterm(self, new_track:'SentimentTrack', current_short_term_list:'List[SentimentTrack]', current_long_term:'SentimentTrack') -> 'bool':
        if len(current_short_term_list) > 0 and current_short_term_list[0].sign != new_track.sign:
            self._remove_sentiment_list(current_short_term_list)
            current_short_term_list = []
        if current_long_term is None:
            if len(self) >= SentimentTrackTracker.SENTIMENT_CAP and len(current_short_term_list) > 0:
                self._remove_statistic_and_rel_bit(current_short_term_list[0])
            return True
        if new_track.long_term_priority != current_long_term.long_term_priority:
            current_priority = -1 if current_long_term.long_term_priority is None else current_long_term.long_term_priority
            new_priority = -1 if new_track.long_term_priority is None else new_track.long_term_priority
            if current_priority < new_priority:
                self._remove_statistic_and_rel_bit(current_long_term)
                return True
            minutes_to_decay = current_long_term.get_decay_time(Threshold(value=0))
            if minutes_to_decay < SentimentTrackTracker.LONG_TERM_PRIORITY_VALUE_THRESHOLD:
                self._remove_statistic_and_rel_bit(current_long_term)
                return True
            if new_track.sign != current_long_term.sign:
                self.add_value(current_long_term.stat_type, SentimentTrackTracker.PRIORITY_VALUE_ADJUSTMENT)
            return False
        if new_track.sign == current_long_term.sign or current_long_term.sign is SentimentSignType.POSITIVE:
            self._remove_statistic_and_rel_bit(current_long_term)
            return True
        minutes_to_decay = current_long_term.get_decay_time(Threshold(value=0))
        if minutes_to_decay < SentimentTrackTracker.NEGATIVE_LONG_TERM_VALUE_THRESHOLD:
            self._remove_statistic_and_rel_bit(current_long_term)
            return True
        self.add_value(current_long_term.stat_type, SentimentTrackTracker.LONG_TERM_VALUE_ADJUSTMENT)
        return False

    def _remove_sentiment_list(self, sentiment_list:'List[SentimentTrack]') -> 'None':
        for sentiment_track in sentiment_list:
            self._remove_statistic_and_rel_bit(sentiment_track)

    def _remove_statistic_and_rel_bit(self, sentiment_track:'SentimentTrack') -> 'None':
        self._clean_up_rel_bits(sentiment_track)
        self.remove_statistic(sentiment_track.stat_type)

    def _clean_up_rel_bits(self, sentiment_track:'SentimentTrack') -> 'None':
        old_bit = sentiment_track.get_active_bit()
        if old_bit is not None:
            sim_id_a = sentiment_track.tracker.rel_data.sim_id_a
            sim_id_b = sentiment_track.tracker.rel_data.sim_id_b
            sentiment_track.tracker.rel_data.relationship.remove_bit(sim_id_b, sim_id_a, old_bit)

    def _try_add_sentiment_shortterm(self, new_track:'SentimentTrack', current_short_term_list:'List[SentimentTrack]', current_long_term:'SentimentTrack') -> 'bool':
        if len(current_short_term_list) > 0:
            if new_track.sign == current_short_term_list[0].sign:
                if new_track.stat_type in current_short_term_list:
                    self._remove_statistic_and_rel_bit(new_track)
                elif len(self) >= SentimentTrackTracker.SENTIMENT_CAP:
                    self._remove_statistic_and_rel_bit(current_short_term_list[0])
                return True
            if new_track.sign is SentimentSignType.NEGATIVE:
                self._remove_sentiment_list(current_short_term_list)
                return True
            furthest_from_decay = current_short_term_list[-1]
            if self.get_value(furthest_from_decay.stat_type) < SentimentTrackTracker.NEGATIVE_SHORT_TERM_VALUE_THRESHOLD:
                self._remove_sentiment_list(current_short_term_list)
                return True
            for short_term_track in current_short_term_list:
                self.add_value(short_term_track.stat_type, SentimentTrackTracker.SHORT_TERM_VALUE_ADJUSTMENT)
            return False
        return current_long_term is None or SentimentTrackTracker.SENTIMENT_CAP >= 2

    def set_max(self, stat_type):
        stat = self.add_statistic(stat_type)
        if stat is not None:
            self.set_value(stat_type, stat.max_value)

    def _can_add_sentiment_age_changing(self, current_age_changing_list:'List[SentimentTrack]') -> 'bool':
        return len(current_age_changing_list) < self.MAX_AGE_CHANGING_SENTIMENT_CAP

    def update_age_changing_sentiments(self, sim_info:'SimInfo') -> 'None':
        actor_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_a)
        new_age = sim_info.age
        if actor_sim_info != sim_info:
            return
        for track in self:
            if track.duration != SentimentType.AGE_CHANGING:
                continue
            age_up_data_list = track.age_up_map.get(new_age, None)
            if age_up_data_list is None:
                continue
            target_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_b)
            resolver = DoubleSimResolver(actor_sim_info, target_sim_info)
            for age_up_data in age_up_data_list:
                if age_up_data.tests.run_tests(resolver):
                    self._remove_statistic_and_rel_bit(track)
                    self.add_statistic(age_up_data.new_sentiment)
                    break

    def add_statistic(self, new_track, owner=None, **kwargs):
        if self.rel_data.is_object_rel():
            logger.error("""Error, can not apply a sentiment towards an object. 
                            Implement an ObjectSentimentTrackTracker class if we need to support
                            sim->object sentiments""")
            return
        current_short_term_list = []
        current_long_term = None
        current_age_changing_list = []
        for current_track in self:
            if current_track.duration == SentimentType.LONG:
                current_long_term = current_track
            elif current_track.duration == SentimentType.SHORT:
                current_short_term_list.append(current_track)
            else:
                current_age_changing_list.append(current_track)
        if current_short_term_list:
            current_short_term_list.sort(key=lambda t: self.get_value(t))
        if current_age_changing_list:
            current_age_changing_list.sort(key=lambda t: self.get_value(t))
        if new_track.duration == SentimentType.AGE_CHANGING:
            can_add = self._can_add_sentiment_age_changing(current_age_changing_list)
        elif new_track.duration == SentimentType.LONG:
            can_add = self._try_add_sentiment_longterm(new_track, current_short_term_list, current_long_term)
        else:
            can_add = self._try_add_sentiment_shortterm(new_track, current_short_term_list, current_long_term)
        stat = None
        if can_add:
            stat = super().add_statistic(new_track, owner, **kwargs)
        if stat is not None:
            self._on_num_sentiments_changed()
            self.show_sentiment_balloon(stat)
        return stat

    def _cancel_alarm(self):
        balloon_info = SentimentTrackTracker._balloon_info_map.get(self.rel_data.sim_id_a)
        if balloon_info is not None and balloon_info.alarm_handle is not None:
            alarms.cancel_alarm(balloon_info.alarm_handle)
            balloon_info.alarm_handle = None

    def _unregister_proximity_callback(self):
        actor_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_a)
        if actor_sim_info is None:
            return
        instanced_actor = actor_sim_info.get_sim_instance()
        if instanced_actor:
            proximity_component = instanced_actor.get_component(PROXIMITY_COMPONENT)
            if proximity_component.has_proximity_callback(self.rel_data.sim_id_b, self._on_target_in_proximity):
                proximity_component.unregister_proximity_callback(self.rel_data.sim_id_b, self._on_target_in_proximity)

    def destroy(self):
        self._cancel_alarm()
        self._unregister_proximity_callback()
        services.get_event_manager().unregister_single_event(self, TestEvent.AgedUp)
        if self.rel_data.sim_id_a in SentimentTrackTracker._balloon_info_map:
            del SentimentTrackTracker._balloon_info_map[self.rel_data.sim_id_a]
        super().destroy()

    def _get_balloon_view_offset(self, sim_info):
        if sim_info is not None and sim_info.age == Age.INFANT:
            return self.BALLOON_DATA.balloon_view_offsets.infant_offset
        else:
            return self.BALLOON_DATA.balloon_view_offsets.default_offset

    def _get_balloon_type(self, sim_info):
        if sim_info is not None and sim_info.age == Age.INFANT:
            return self.BALLOON_DATA.balloon_types.infant_type
        else:
            return self.BALLOON_DATA.balloon_types.default_type

    def _show_delayed_balloon(self, handle):
        balloon_info = SentimentTrackTracker._balloon_info_map.get(self.rel_data.sim_id_a)
        sim_info = balloon_info.owner_sim_info
        (balloon_type, priority) = BALLOON_TYPE_LOOKUP[self._get_balloon_type(sim_info)]
        request = BalloonRequest(sim_info, None, None, self.BALLOON_DATA.overlay, balloon_type, priority, self.BALLOON_DATA.duration, None, None, balloon_info.icon_info, self._get_balloon_view_offset(sim_info), balloon_info.track_type)
        request.distribute()
        self._cancel_alarm()
        del SentimentTrackTracker._balloon_info_map[self.rel_data.sim_id_a]

    def show_sentiment_balloon(self, new_track_stat):
        balloon_owner_sim_info = services.object_manager().get(self.rel_data.sim_id_a)
        sentiment_target_sim_info = services.object_manager().get(self.rel_data.sim_id_b)
        if balloon_owner_sim_info is None or sentiment_target_sim_info is None:
            return
        balloon_info = SentimentTrackTracker._balloon_info_map.get(self.rel_data.sim_id_a)
        if balloon_info is None:
            SentimentTrackTracker._balloon_info_map[self.rel_data.sim_id_a] = balloon_info = DelayedBalloonInfo()
            resolver = SingleSimResolver(sentiment_target_sim_info)
            balloon_info.icon_info = self.BALLOON_DATA.icon(resolver, balloon_target_override=None)
            balloon_info.track_type = new_track_stat
            balloon_info.owner_sim_info = balloon_owner_sim_info
        else:
            balloon_info.icon_info = IconInfoData(self.BALLOON_DATA.multi_sim_icon)
        self._cancel_alarm()
        alarm_duration = TimeSpan(self.BALLOON_DATA.balloon_stack_window_seconds*date_and_time.REAL_MILLISECONDS_PER_SIM_SECOND)
        balloon_info.alarm_handle = alarms.add_alarm(self, alarm_duration, self._show_delayed_balloon)

    def set_value(self, stat_type, value, apply_initial_modifier=False, **kwargs):
        super().set_value(stat_type, value, apply_initial_modifier, **kwargs)

    def _on_num_sentiments_changed(self, *_):
        actor_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_a)
        if actor_sim_info is None:
            return
        instanced_actor = actor_sim_info.get_sim_instance()
        if instanced_actor is not None:
            num_sentiments = len(self)
            if num_sentiments == 0:
                instanced_actor.get_component(PROXIMITY_COMPONENT).unregister_proximity_callback(self.rel_data.sim_id_b, self._on_target_in_proximity)
            elif num_sentiments == 1:
                target_sim_id = self.rel_data.sim_id_b
                callback = self._on_target_in_proximity
                proximity_component = instanced_actor.get_component(PROXIMITY_COMPONENT)
                if not proximity_component.has_proximity_callback(target_sim_id, callback):
                    proximity_component.register_proximity_callback(self.rel_data.sim_id_b, self._on_target_in_proximity)
                    self.proximity_cooldown_end_time = services.time_service().sim_now + create_time_span(minutes=self.PROXIMITY_LOOT_COOLDOWN)

    def _on_target_in_proximity(self, target_sim):
        sim_now = services.time_service().sim_now
        if self.proximity_cooldown_end_time is not None and sim_now < self.proximity_cooldown_end_time:
            return
        self.proximity_cooldown_end_time = sim_now + clock.interval_in_sim_minutes(self.PROXIMITY_LOOT_COOLDOWN)
        actor_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_a)
        target_sim_info = services.sim_info_manager().get(self.rel_data.sim_id_b)
        resolver = DoubleSimResolver(actor_sim_info, target_sim_info)
        is_target_sim_bassinet = target_sim.is_bassinet
        weighted_loots = [(sentiment.proximity_loot_chance_weight.get_multiplier(resolver), sentiment.loot_on_proximity) for sentiment in self if not is_target_sim_bassinet or sentiment.should_proximity_loot_include_bassinet]
        weighted_loots.append((self.PROXIMITY_NO_LOOT_CHANCE_WEIGHT.get_multiplier(resolver), None))
        random_loots = weighted_random_item(weighted_loots)
        if random_loots is not None:
            for loot in random_loots:
                loot.apply_to_resolver(resolver)

    def handle_event(self, sim_info:'SimInfo', event:'TestEvent', resolver:'Resolver') -> 'None':
        self.update_age_changing_sentiments(sim_info)

