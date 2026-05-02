# Decompiled with unpyc3
from __future__ import annotations
import collections
import operator
import telemetry_helper
from event_testing.resolver import DoubleSimResolver, SingleSimResolver
from relationships.cross_age_tuning import CrossAgeTuningSnippet
from relationships.relationship_enums import RelationshipTrackType
from relationships.relationship_track_bit_data_tuning import TunableRelationshipIntervalBitData
from relationships.tunable import TunableRelationshipBitData, TunableRelationshipTrack2dLink
from sims.sim_info_types import Species
from sims4.localization import TunableLocalizedString
from sims4.math import Threshold
from sims4.telemetry import TelemetryWriter
from sims4.tuning.geometric import TunableVector2, TunableWeightedUtilityCurveAndWeight
from sims4.tuning.instances import HashedTunedInstanceMetaclass, lock_instance_tunables
from sims4.tuning.tunable import TunableVariant, TunableList, TunableReference, TunableRange, Tunable, TunableSet, OptionalTunable, TunableTuple, TunableThreshold, TunableInterval, TunablePackSafeReference, TunableEnumEntry, TunableMapping
from sims4.tuning.tunable_base import GroupNames, ExportModes
from sims4.utils import classproperty
from statistics.continuous_statistic_tuning import TunedContinuousStatistic
from tunable_multiplier import TestedSum
import alarms
import date_and_time
import event_testing.tests
import services
import sims
import sims4.log
import sims4.resources
import sims4.tuning
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from interactions.utils.tunable_icon import TunableIcon
    from relationships.relationship_objects.relationship import Relationship
    from relationships.relationship_bit import RelationshipBit
    from relationships.tunable import BitTrackNode, BaseRelationshipTrackData
    from sims.sim_info_tracker import SimInfoTracker
    from sims4.tuning.instance_manager import InstanceManager
    from statistics.base_statistic import BaseStatistic
    from statistics.continuous_statistic_tuning import _DecayOverrideNode
    import Commodities_pb2
logger = sims4.log.Logger('Relationship', default_owner='msantander')
TELEMETRY_GROUP_COMMODITIES = 'COMO'
TELEMETRY_HOOK_STATE_UP = 'UPPP'
TELEMETRY_HOOK_STATE_DOWN = 'DOWN'
TELEMETRY_HOOK_DECAY_RATE_CHANGE = 'RCHG'
writer = TelemetryWriter(TELEMETRY_GROUP_COMMODITIES)

class BaseRelationshipTrack:
    INSTANCE_TUNABLES = {'bit_data_tuning': TunableVariant(description="""
            Bit tuning for all the bits that compose this relationship 
            track.
            The structure tuned here, either 2d or simple track should include 
            bits for all the possible range of the track.
            """, bit_set=TunableRelationshipBitData(), _2dMatrix=TunableRelationshipTrack2dLink(), bit_intervals=TunableRelationshipIntervalBitData.TunableFactory()), '_neutral_bit': TunableReference(description="""
            The neutral bit for this relationship track.  This is the bit
            that is displayed when there are holes in the relationship
            track's bit data.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), tuning_group=GroupNames.CORE), 'ad_data': TunableList(description="""
            A list of Vector2 points that define the desire curve for this 
            relationship track.
            """, tunable=TunableVector2(description="""
                Point on a Curve.
                """, default=sims4.math.Vector2(0, 0)), tuning_group=GroupNames.SPECIAL_CASES), '_add_bit_on_threshold': OptionalTunable(description="""
            If enabled, the referenced bit will be added this track reaches the
            threshold.
            """, tunable=TunableTuple(description="""
                The bit & threshold pair.
                """, bit=TunableReference(description="""
                    The bit to add.
                    """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)), threshold=TunableThreshold(description="""
                    The threshold at which to add this bit.
                    """)), tuning_group=GroupNames.CORE), 'causes_delayed_removal_on_convergence': Tunable(description="""
            If True, this track may cause the relationship to get culled
            when it reaches convergence.  This is not guaranteed, based on
            the culling rules.  Sim relationships will NOT be culled if any
            of the folling conditions are met: 
            - Sim has any relationship bits that are tuned to prevent this. 
            - The sims are in the same household
            
            Note: This value is ignored by the Relationship Culling Story
            Progression Action.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.CORE), 'tested_initial_modifier': OptionalTunable(description="""
            If enabled, a modifier will be applied to the initial value when
            the track is created.
            """, tunable=TestedSum.TunableFactory(description="""
                The test to run and the outcome if test passes.
                """), tuning_group=GroupNames.CORE), 'visible_test_set': OptionalTunable(event_testing.tests.TunableTestSet(description="""
                If set, tests whether relationship should be sent to client. If
                no test given, then as soon as track is added to the
                relationship, it will be visible to client.
                """), disabled_name='always_visible', enabled_name='run_test', tuning_group=GroupNames.SPECIAL_CASES), 'delay_until_decay_is_applied': OptionalTunable(description="""
            If enabled, the decay for this track will be disabled whenever
            the value changes by any means other than decay.  It will then 
            be re-enabled after this amount of time (in sim minutes) passes.
            """, tunable=TunableRange(description="""
                The amount of time, in sim minutes, that it takes before 
                decay is enabled.
                """, tunable_type=int, default=10, minimum=1), tuning_group=GroupNames.DECAY), 'display_priority': OptionalTunable(description="""
            The display priority of this relationship track.  Tracks with a
            display priority will be displayed in ascending order in the UI.
            
            So a relationship track with a display priority of 1 will show
            above a relationship track with a display priority of 2.
            Relationship tracks with the same display priority will show up
            in potentially non-deterministic ways.
            """, tunable=TunableRange(description="""
                The display priority of the relationship track.
                """, tunable_type=int, default=0, minimum=0), export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'headline': OptionalTunable(description="""
            If enabled when this relationship track updates we will display
            a headline update to the UI.
            """, tunable=TunableReference(description="""
                The headline that we want to send down.
                """, manager=services.get_instance_manager(sims4.resources.Types.HEADLINE)), tuning_group=GroupNames.UI), 'display_popup_priority': TunableRange(description="""
            The display popup priority.  This is the priority that the
            relationship score increases will display if there are multiple
            relationship changes at the same time.
            """, tunable_type=int, default=0, minimum=0, tuning_group=GroupNames.UI), 'display_in_sim_profile': Tunable(description="""
            If checked, this relationship track can be shown in the Sim
            Profile.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'persist_at_convergence': Tunable(description="""
            If unchecked, this track will not be persisted if it is at
            convergence. This prevents a ton of tracks, in particular short
            term context tracks, from piling up on relationships with a value
            of 0.
            
            If checked, the track will be persisted even if it is at 0. This
            should only used on tracks where its presence matters.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'track_name': TunableLocalizedString(description="""
            Localized name of this relationship tracker displayed in game.
            """, allow_none=True, tuning_group=GroupNames.UI)}

    def __init__(self, tracker:'SimInfoTracker') -> 'None':
        super().__init__(tracker, self.initial_value)
        self._per_instance_data = self.bit_data.get_track_instance_data(self)
        self.visible_to_client = True if self.visible_test_set is None else False
        self._decay_alarm_handle = None
        self._cached_ticks_until_decay_begins = -1
        self._convergence_callback_data = None
        self._set_initial_decay()
        if not self._tracker.suppress_callback_setup_during_load:
            self._create_convergence_callback()

    def on_add(self) -> 'None':
        if not self.tracker.suppress_callback_setup_during_load:
            self._per_instance_data.setup_callbacks()
            (old_bit, new_bit) = self.update_instance_data()
            if not self.tracker.load_in_progress:
                sim_id_a = self.tracker.rel_data.sim_id_a
                sim_id_b = self.tracker.rel_data.sim_id_b
                if old_bit is not None and old_bit is not new_bit:
                    self.tracker.rel_data.relationship.remove_bit(sim_id_b, sim_id_a, old_bit)
                if new_bit is not None and not self.tracker.rel_data.relationship.has_bit(sim_id_b, new_bit):
                    self.tracker.rel_data.relationship.add_relationship_bit(sim_id_b, sim_id_a, new_bit)
        if self._add_bit_on_threshold is not None:
            self.create_and_add_callback_listener(self._add_bit_on_threshold.threshold, self._on_add_bit_from_threshold_callback)

    def _cleanup_convergence_callback(self):
        self.remove_callback_listener(self._convergence_callback_data)

    def _set_initial_decay(self):
        if self._should_decay():
            self.decay_enabled = True

    def _should_decay(self):
        if self.decay_rate == 0:
            return False
        if self.tracker.is_track_locked(self):
            return False
        if self.tracker.rel_data.is_object_rel():
            return True
        if self.decay_only_affects_played_sims:
            if not services.sim_info_manager():
                return False
            sim_info = self.tracker.rel_data.relationship.find_sim_info_a()
            target_sim_info = self.tracker.rel_data.relationship.find_sim_info_b()
            if sim_info is None or target_sim_info is None:
                return False
            active_household = services.active_household()
            if active_household is None:
                return False
            if sim_info in active_household or target_sim_info in active_household:
                return True
            if sim_info.is_player_sim or target_sim_info.is_player_sim:
                if not self.tracker.rel_data.relationship.can_cull_relationship(consider_convergence=False):
                    return False
                current_value = self.get_value()
                if self.decay_affecting_played_sims.range_decay_threshold.lower_bound < current_value < self.decay_affecting_played_sims.range_decay_threshold.upper_bound:
                    return True
        else:
            return True
        return False

    def _create_convergence_callback(self):
        if self._convergence_callback_data is None:
            self._convergence_callback_data = self.create_and_add_callback_listener(Threshold(self.convergence_value, operator.eq), self._on_convergence_callback)
        else:
            logger.error('Track {} attempted to create convergence callback twice.'.format(self))

    def _on_convergence_callback(self, _):
        if self.tracker.rel_data.relationship is None:
            logger.warn("_on_convergence_callback triggered after self.tracker.rel_data.relationship was destroyed. This shouldn't be happening. SP18+ this should be upgraded to an error.")
            return
        logger.debug('Track {} reached convergence; rel might get culled for {}', self, self.tracker.rel_data)
        self.tracker.rel_data.track_reached_convergence(self)

    @classmethod
    def _tuning_loaded_callback(cls):
        super()._tuning_loaded_callback()
        cls.bit_data = cls.bit_data_tuning()
        cls.bit_data.set_neutral_bit(cls._neutral_bit)
        cls.bit_data.build_track_data()
        cls._build_utility_curve_from_tuning_data(cls.ad_data)

    def fixup_callbacks_during_load(self) -> 'None':
        if not self._tracker.suppress_callback_setup_during_load:
            self._create_convergence_callback()
        super().fixup_callbacks_during_load()
        self._per_instance_data.setup_callbacks()

    def update_instance_data(self) -> 'Tuple[RelationshipBit, RelationshipBit]':
        return self._per_instance_data.request_full_update()

    def reset_decay_alarm(self, use_cached_time:'bool'=False) -> 'None':
        self._destroy_decay_alarm()
        if self.delay_until_decay_is_applied is not None and self._should_decay():
            delay_time_span = None
            if use_cached_time:
                if self._cached_ticks_until_decay_begins > 0:
                    delay_time_span = date_and_time.TimeSpan(self._cached_ticks_until_decay_begins)
                elif self._cached_ticks_until_decay_begins == 0:
                    self.decay_enabled = True
                    return
            if delay_time_span is None:
                delay_time_span = date_and_time.create_time_span(minutes=self.delay_until_decay_is_applied)
            self._decay_alarm_handle = alarms.add_alarm(self, delay_time_span, self._decay_alarm_callback, cross_zone=True)
            self.decay_enabled = False

    def get_bit_for_client(self) -> 'RelationshipBit':
        active_bit = self.get_active_bit()
        if active_bit is None:
            return self._neutral_bit
        return active_bit

    def get_active_bit(self) -> 'RelationshipBit':
        return self._per_instance_data.get_active_bit()

    def _destroy_decay_alarm(self):
        if self._decay_alarm_handle is not None:
            alarms.cancel_alarm(self._decay_alarm_handle)
            self._decay_alarm_handle = None

    def get_saved_ticks_until_decay_begins(self) -> 'int':
        if self.decay_enabled:
            return 0
        if self._decay_alarm_handle:
            return self._decay_alarm_handle.get_remaining_time().in_ticks()
        return self._cached_ticks_until_decay_begins

    def set_time_until_decay_begins(self, ticks_until_decay_begins:'int') -> 'None':
        if self.delay_until_decay_is_applied is None:
            self._cached_ticks_until_decay_begins = ticks_until_decay_begins
            if self._cached_ticks_until_decay_begins != 0.0 and self._cached_ticks_until_decay_begins != -1.0:
                logger.error('Rel Track {} loaded with bad persisted value {}', self, self._cached_ticks_until_decay_begins)
            return
        max_tuning = date_and_time.create_time_span(minutes=self.delay_until_decay_is_applied).in_ticks()
        self._cached_ticks_until_decay_begins = min(ticks_until_decay_begins, max_tuning)
        if self._cached_ticks_until_decay_begins < -1.0:
            logger.error('Rel Track {} loaded with bad persisted value {}', self, self._cached_ticks_until_decay_begins)

    def update_track_index(self, relationship:'Relationship') -> 'None':
        self._per_instance_data.full_load_update(relationship)

    @classproperty
    def track_type(cls) -> 'RelationshipTrackType':
        raise NotImplementedError

    def build_single_relationship_track_proto(self, relationship_track_update:'Commodities_pb2.RelationshipTrack') -> 'None':
        relationship_track_update.track_score = self.get_value()
        relationship_track_update.track_bit_id = self.get_bit_for_client().guid64
        relationship_track_update.track_id = self.guid64
        relationship_track_update.track_popup_priority = self.display_popup_priority
        relationship_track_update.change_rate = self.get_change_rate()
        relationship_track_update.track_name = self.track_name

class RelationshipTrack(BaseRelationshipTrack, TunedContinuousStatistic, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)):
    FRIENDSHIP_TRACK = TunableReference(description="""
        A reference to the friendship track so that the client knows which
        track is the friendship one.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', export_modes=sims4.tuning.tunable_base.ExportModes.ClientBinary)
    FRIENDSHIP_TRACK_FILTER_THRESHOLD = Tunable(description="""
        Value that the client will use when filtering friendship on the Sim
        Picker.  Sims that have a track value equal to or above this value will
        be shown with the friendship filter.
        """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)
    ROMANCE_TRACK = TunableReference(description="""
        A reference to the romance track so that the client knows which
        track is the romance one.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', export_modes=ExportModes.All)
    ROMANCE_TRACK_FILTER_THRESHOLD = Tunable(description="""
        Value that the client will use when filtering romance on the Sim
        Picker.  Sims that have a track value equal to or above this value will
        be shown with the romance filter.
        """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)
    ROMANCE_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker for
        filtering based on romance.  If a Sim has any of these bits then they
        will be displayed in the Sim Picker when filtering for romance.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering romance in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)), export_modes=ExportModes.ClientBinary)
    FRIENDSHIP_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker for
        filtering based on friendship.  If a Sim has any of these bits then
        they will be displayed in the Sim Picker when filtering for romance.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering romance in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT)), export_modes=ExportModes.ClientBinary)
    COWORKER_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker and
        the Relationship Panel for filtering sims met through careers.
        If a Sim has any of these bits then they will be displayed when the
        filter is active.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering coworkers in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    FAMILY_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Relationships Panel for
        filtering sims that are family members with the selected sim.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering family members in the Relationship Panel.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    ROOMMATE_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker and
        the Relationship Panel for filtering roommate sims.
        If a Sim has any of these bits then they will be displayed when the
        filter is active.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering roommates in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    SIM_TO_ANIMAL_OBJECT_FRIENDSHIP_TRACK = TunablePackSafeReference(description="""
        A reference to the sim_to_animal_object_friendship track so that the client knows which
        track is the sim to animal object friendship track.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', export_modes=ExportModes.ClientBinary)
    SIM_TO_ANIMAL_OBJECT_FRIENDSHIP_TRACK_FILTER_THRESHOLD = Tunable(description="""
        Value that the client will use when filtering friendship on the Sim 
        Picker. Pets that have a track value equal to or above this value will 
        be shown with the friendship filter.
        """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)
    SIM_TO_PET_FRIENDSHIP_TRACK = TunablePackSafeReference(description="""
        A reference to the sim_to_pet_friendship track so that the client knows which
        track is the sim to pet friendship track.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', export_modes=ExportModes.ClientBinary)
    SIM_TO_PET_FRIENDSHIP_TRACK_FILTER_THRESHOLD = Tunable(description="""
        Value that the client will use when filtering friendship on the Sim
        Picker.  Pets that have a track value equal to or above this value will
        be shown with the friendship filter.
        """, tunable_type=int, default=0, export_modes=ExportModes.ClientBinary)
    PET_TO_PET_FRIENDSHIP_TRACK = TunablePackSafeReference(description="""
        A reference to the pet_to_pet_friendship track so that the client knows which
        track is the pet to pet friendship track.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', export_modes=ExportModes.ClientBinary)
    SOCIAL_MEDIA_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker and
        the Relationship Panel for filtering social media friends sims.
        If a Sim has any of these bits then they will be displayed when the
        filter is active.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering social media friends in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    MULTI_UNIT_TRACK_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker and
        the Relationship Panel for filtering multi unit sims.
        If a Sim has any of these bits then they will be displayed when the
        business filter is active.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering multi unit sims.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    STAYOVER_FILTER_BITS = TunableSet(description="""
        A set of relationship bits that will be used in the Sim Picker and
        the Relationship Panel for filtering stayover guest sims.
        If a Sim has any of these bits then they will be displayed when the
        filter is active.
        """, tunable=TunableReference(description="""
            A specific bit used for filtering stayover guests in the Sim Picker.
            """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True), export_modes=ExportModes.ClientBinary)
    SIM_PROFILE_TRACKS = TunableSet(description="""
        A set of relationship tracks that will be displayed in the Sim Profile.
        
        Specifically, these tracks are displayed in the
        \"Sim A's Feelings About Sim B\" sections of the Sim Profile.
        """, tunable=TunableReference(description="""
            A specific track that will be displayed in the Sim Profile.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='RelationshipTrack', pack_safe=True), export_modes=ExportModes.All)
    REMOVE_INSTANCE_TUNABLES = ('stat_asm_param', 'persisted_tuning')
    INSTANCE_TUNABLES = {'relationship_obj_prefence_curve': TunableWeightedUtilityCurveAndWeight(description="""
            This curve lets you modify autonomous desire to interact with an 
            object if you have a relationship of this type with the object's
            crafter.
            """, tuning_group=GroupNames.SPECIAL_CASES), 'decay_affecting_played_sims': OptionalTunable(description="""
            If enabled, the decay is only enabled if one or both of the sims in
            the relationship are played sims.
            """, tunable=TunableTuple(range_decay_threshold=TunableInterval(description="""
                    If relationship value is outside the interval, and neither sim is
                    a played sim, then decay is disabled.
                    """, tunable_type=float, default_lower=-20, default_upper=35)), tuning_group=GroupNames.DECAY), 'species_requirements': OptionalTunable(description="""
            If enabled then this relationship track will have species
            requirements if it is attempting to be given to a pair of Sims.
            """, tunable=TunableTuple(description="""
                Two sets of species that determine if a pair of Sims can be given
                this relationship track.  Each pair of Sims must match themselves
                to the opposite species lists.
                Example 1:
                species_list_one = { HUMAN }
                species_list_two = { DOG }
                
                Will pass if a Human and a Dog Sim are being attempted to give this
                relationship track.  This will not be allowed if two Humans or two
                Dogs are attempted to be given this track.
                
                Example 2:
                species_list_one = { HUMAN }
                species_list_two = { HUMAN, DOG }
                
                Will pass for a relationship between two Humans or a Dog and a
                Human are attempted to be given this track.
                """, species_list_one=TunableSet(description="""
                    A set of species that one of the Sims must have to be
                    given this relationship track.
                    """, tunable=TunableEnumEntry(description="""
                        A species that one of the Sims must have to be given
                        this relationship track.
                        """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,))), species_list_two=TunableSet(description="""
                    A set of species that one of the Sims must have to be
                    given this relationship track.
                    """, tunable=TunableEnumEntry(description="""
                        A species that one of the Sims must have to be given
                        this relationship track.
                        """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,))))), 'cross_age_multipliers': OptionalTunable(description="""
             When tuned, applies cross age multipliers based on age of subject and target 
             on relationship change operations
             """, tunable=TunableTuple(description="""
                 The distinctive cross age tuning for gain and loss multipliers.
                 """, gain_multipliers=CrossAgeTuningSnippet(), loss_multipliers=CrossAgeTuningSnippet())), '_send_telemetry_on_value_changed': Tunable(description="""
            If True, telemetry events for up/down state change will be sent.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.TELEMETRY), '_AB_interval_decay_rates': OptionalTunable(description="""
            If enabled, will allow AB Testing to switch the interval decay rate
            for this stat using an AB Testing ID that Analytics provides.
            
            NOTE: This is intended as a temporary solution for EP16. If you are
            working with this tuning after EP16, please talk to an engineer for
            the correct solution.
            """, tunable=TunableMapping(key_type=Tunable(description="""
                    The AB ID that Analytics provides.
                    """, tunable_type=int, default=0), value_type=TunableList(description="""
                    A list of decay rate overrides.  Whenever the value of the stat
                    falls into this range, the decay rate is overridden with the value
                    specified. This overrides the base decay, so all decay modifiers
                    will still apply. The ranges are inclusive on the lower bound and
                    exclusive on the upper bound.  Overlapping values are not allowed
                    and will behave in an undefined manner.
                    """, tunable=TunableTuple(description="""
                        The interval/decay_override pair.
                        """, interval=TunableInterval(description="""
                            The range at which this override will apply.  It is inclusive
                            on the lower bound and exclusive on the upper bound.
                            """, tunable_type=float, default_lower=-100, default_upper=100), decay_override=Tunable(description="""
                            The value that the base decay will be overridden with.
                            """, tunable_type=float, default=0.0)))), tuning_group=GroupNames.CORE)}
    CURRENT_AB_DECAY_RATES = None
    bit_data = None
    __annotations__['bit_data'] = 'BaseRelationshipTrackData'

    def __init__(self, tracker:'SimInfoTracker') -> 'None':
        super().__init__(tracker)
        self._first_same_sex_relationship_callback_data = None

    @classproperty
    def is_short_term_context(cls) -> 'bool':
        return False

    @classproperty
    def decay_only_affects_played_sims(cls) -> 'bool':
        return cls.decay_affecting_played_sims is not None

    @classproperty
    def track_type(cls) -> 'RelationshipTrackType':
        return RelationshipTrackType.RELATIONSHIP

    def on_add(self) -> 'None':
        super().on_add()
        if self._should_initialize_first_same_sex_relationship_callback():
            self._first_same_sex_relationship_callback_data = self.create_and_add_callback_listener(Threshold(sims.global_gender_preference_tuning.GlobalGenderPreferenceTuning.ENABLE_AUTOGENERATION_SAME_SEX_PREFERENCE_THRESHOLD, operator.ge), self._first_same_sex_relationship_callback)

    def on_remove(self, on_destroy:'bool'=False) -> 'None':
        self.remove_callback_listener(self._first_same_sex_relationship_callback_data)
        self._cleanup_convergence_callback()
        super().on_remove(on_destroy=on_destroy)
        self._destroy_decay_alarm()

    def set_value(self, value:'float', *args, headline_icon_modifier:'TunableIcon'=None, **kwargs) -> 'None':
        self._update_value()
        if self.tracker.is_track_locked(self):
            return
        old_value = self._value
        delta = value - old_value
        sim_info_a = self.tracker.rel_data.relationship.find_sim_info_a()
        sim_info_b = self.tracker.rel_data.relationship.find_sim_info_b()
        if sim_info_a is not None and sim_info_b is not None:
            event_manager = services.get_event_manager()
            event_manager.process_event(event_testing.test_events.TestEvent.PrerelationshipChanged, sim_info=sim_info_a, sim_id=sim_info_a.sim_id, target_sim_id=sim_info_b.sim_id)
            event_manager.process_event(event_testing.test_events.TestEvent.PrerelationshipChanged, sim_info=sim_info_b, sim_id=sim_info_b.sim_id, target_sim_id=sim_info_a.sim_id)
        super().set_value(value, *args, **kwargs)
        self._update_visiblity()
        self.reset_decay_alarm()
        self.tracker.rel_data.relationship.send_relationship_info(deltas={self: delta}, headline_icon_modifier=headline_icon_modifier)
        if sim_info_a is not None and sim_info_b is not None:
            event_manager.process_event(event_testing.test_events.TestEvent.RelationshipChanged, sim_info=sim_info_a, sim_id=sim_info_a.sim_id, target_sim_id=sim_info_b.sim_id, delta=delta, track=self)
            event_manager.process_event(event_testing.test_events.TestEvent.RelationshipChanged, sim_info=sim_info_b, sim_id=sim_info_b.sim_id, target_sim_id=sim_info_a.sim_id)
            if self._send_telemetry_on_value_changed and old_value != value:
                with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_STATE_DOWN if old_value > value else TELEMETRY_HOOK_STATE_UP, sim_info=sim_info_a) as hook:
                    guid = getattr(self, 'guid64', None)
                    if guid is not None:
                        hook.write_guid('stat', self.guid64)
                    else:
                        logger.info('{} does not have a guid64', self)
                    hook.write_int('rscr', value)
                    hook.write_int('tsim', sim_info_b.sim_id)

    @property
    def is_visible(self) -> 'bool':
        return self.visible_to_client

    def apply_social_group_decay(self) -> 'None':
        pass

    def remove_social_group_decay(self) -> 'None':
        pass

    def _on_statistic_modifier_changed(self, notify_watcher:'bool'=True) -> 'None':
        super()._on_statistic_modifier_changed(notify_watcher=notify_watcher)
        if self._statistic_modifier == 0:
            self.reset_decay_alarm()
        self.tracker.rel_data.relationship.send_relationship_info()

    def _update_visiblity(self) -> 'None':
        if not self.visible_to_client:
            sim_info_manager = services.sim_info_manager()
            sim_info_a = sim_info_manager.get(self.tracker.rel_data.sim_id_a)
            if sim_info_a is None:
                return
            sim_info_b = sim_info_manager.get(self.tracker.rel_data.sim_id_b)
            if sim_info_b is None:
                return
            resolver = DoubleSimResolver(sim_info_a, sim_info_b)
            if self.visible_test_set is not None:
                self.visible_to_client = True if self.visible_test_set.run_tests(resolver) else False
            else:
                self.visible_to_client = True

    @staticmethod
    def check_relationship_track_display_priorities(statistic_manager:'InstanceManager') -> 'None':
        return

    @classmethod
    def type_id(cls) -> 'int':
        return cls.guid64

    @classmethod
    def get_bit_track_node_for_bit(cls, relationship_bit:'RelationshipBit') -> 'Optional[BitTrackNode]':
        for node in cls.bit_data.bit_track_node_gen():
            if node.bit is relationship_bit:
                return node

    @classmethod
    def bit_track_node_gen(cls) -> 'Generator[BitTrackNode]':
        for node in cls.bit_data.bit_track_node_gen():
            yield node

    @classmethod
    def get_bit_at_relationship_value(cls, value:'float') -> 'RelationshipBit':
        track_notes = tuple(cls.bit_track_node_gen())
        if value >= 0:
            for bit_node in reversed(track_notes):
                if value >= bit_node.add_value:
                    return bit_node.bit or cls._neutral_bit
        else:
            for bit_node in track_notes:
                if value < bit_node.add_value:
                    return bit_node.bit or cls._neutral_bit
        return cls._neutral_bit

    @classproperty
    def persisted(cls) -> 'bool':
        return True

    def get_bit_data_set(self) -> 'Set[RelationshipBit]':
        return self._per_instance_data.bit_data_set

    def get_active_bit_by_value(self) -> 'RelationshipBit':
        return self._per_instance_data.get_active_bit_by_value()

    def _decay_alarm_callback(self, handle:'alarms.AlarmHandle') -> 'None':
        self._destroy_decay_alarm()
        self.decay_enabled = True
        self._cached_ticks_until_decay_begins = 0
        sim_info_a = self.tracker.rel_data.relationship.find_sim_info_a()
        sim_info_b = self.tracker.rel_data.relationship.find_sim_info_b()
        if sim_info_a is not None and sim_info_b is not None and (sim_info_a.is_selectable or sim_info_b.is_selectable):
            self.tracker.rel_data.relationship.send_relationship_info()
        current_decay_rate = self.get_decay_rate()
        if current_decay_rate != 0:
            self._send_decay_rate_changed_telemetry(0, current_decay_rate)

    def _send_decay_rate_changed_telemetry(self, old_value:'float', new_value:'float') -> 'None':
        actor_sim_info = self.tracker.rel_data.relationship.find_sim_info_a()
        with telemetry_helper.begin_hook(writer, TELEMETRY_HOOK_DECAY_RATE_CHANGE, sim_info=actor_sim_info) as hook:
            guid = getattr(self, 'guid64', None)
            if guid is not None:
                hook.write_guid('stat', self.guid64)
            else:
                logger.info('{} does not have a guid64', self)
            hook.write_float('oval', old_value)
            hook.write_float('nval', new_value)
            hook.write_int('tsim', self.tracker.rel_data.sim_id_b)

    def _on_add_bit_from_threshold_callback(self, _:'BaseStatistic') -> 'None':
        logger.debug('Track {} is adding its extra bit: {}'.format(self, self._add_bit_on_threshold.bit))
        self.tracker.rel_data.relationship.add_relationship_bit(self.tracker.rel_data.sim_id_a, self.tracker.rel_data.sim_id_b, self._add_bit_on_threshold.bit)

    def _should_initialize_first_same_sex_relationship_callback(self) -> 'bool':
        if self.stat_type is not self.ROMANCE_TRACK:
            return False
        if sims.global_gender_preference_tuning.GlobalGenderPreferenceTuning.enable_autogeneration_same_sex_preference:
            return False
        sim_info_a = self.tracker.rel_data.relationship.find_sim_info_a()
        sim_info_b = self.tracker.rel_data.relationship.find_sim_info_b()
        if sim_info_a is None or sim_info_b is None:
            return False
        if sim_info_a.gender is not sim_info_b.gender:
            return False
        elif sim_info_a.is_npc and sim_info_b.is_npc:
            return False
        return True

    def _first_same_sex_relationship_callback(self, _:'BaseStatistic') -> 'None':
        sims.global_gender_preference_tuning.GlobalGenderPreferenceTuning.enable_autogeneration_same_sex_preference = True
        self.remove_callback_listener(self._first_same_sex_relationship_callback_data)

    def _try_get_active_decay_rates_list(self) -> 'Optional[List[_DecayOverrideNode]]':
        if self.CURRENT_AB_DECAY_RATES is not None:
            return self.CURRENT_AB_DECAY_RATES
        return super()._try_get_active_decay_rates_list()

    def _try_get_active_change_callback(self) -> 'Optional[Callable[[Any], None]]':
        if self.CURRENT_AB_DECAY_RATES is not None:
            return self._on_decay_rate_override_changed
        return super()._try_get_active_change_callback()

    def _set_ab_testing_group(self, new_ab_group_id:'int', pre_decay_rate_change_call:'Callable[[float, float], None]') -> 'None':
        if self._AB_interval_decay_rates is not None and new_ab_group_id in self._AB_interval_decay_rates:
            self.CURRENT_AB_DECAY_RATES = self._initialize_interval_decay_rates_list(self._AB_interval_decay_rates[new_ab_group_id], self.decay_rate)
            override = self._try_get_decay_node_in_interval(self.CURRENT_AB_DECAY_RATES)
            pre_decay_rate_change_call(self.decay_rate, override.decay_override)
            self._on_decay_rate_override_changed(None)

    def _clear_ab_testing_group(self) -> 'None':
        if self.CURRENT_AB_DECAY_RATES is None:
            return
        self.CURRENT_AB_DECAY_RATES = None
        self._on_decay_rate_override_changed(None)

services.get_instance_manager(sims4.resources.Types.STATISTIC).add_on_load_complete(RelationshipTrack.check_relationship_track_display_priorities)

class ShortTermContextRelationshipTrack(RelationshipTrack):
    INSTANCE_TUNABLES = {'socialization_decay_modifier': TunableRange(description="""
            A multiplier to apply to the decay rate if the two Sims that this
            relationship track applies to are socializing.
            """, tunable_type=float, default=1, minimum=0, tuning_group=GroupNames.DECAY), 'decay_to_initial_modifier': Tunable(description="""
            If True, this track will converge to the tested modifier calculated
            at the time the sims last left a social group.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.CORE)}

    @classproperty
    def is_short_term_context(cls):
        return True

    def on_add(self):
        super().on_add()
        sim_a = self.tracker.rel_data.relationship.find_sim_a()
        sim_b = self.tracker.rel_data.relationship.find_sim_b()
        if sim_a is not None and sim_b is not None and sim_a.is_in_group_with(sim_b):
            self.apply_social_group_decay()

    def apply_social_group_decay(self):
        if self.socialization_decay_modifier != 1:
            self.add_decay_rate_modifier(self.socialization_decay_modifier)

    def remove_social_group_decay(self):
        if self.socialization_decay_modifier != 1:
            self.remove_decay_rate_modifier(self.socialization_decay_modifier)
        if self.decay_to_initial_modifier and self.tested_initial_modifier is not None:
            sim_info_a = self.tracker.rel_data.relationship.find_sim_info_a()
            sim_info_b = self.tracker.rel_data.relationship.find_sim_info_b()
            if sim_info_a is None or sim_info_b is None:
                return
            self.convergence_value = self._default_convergence_value + self.tested_initial_modifier.get_max_modifier(DoubleSimResolver(sim_info_a, sim_info_b))

lock_instance_tunables(ShortTermContextRelationshipTrack, visible_test_set=None)

class ObjectRelationshipTrack(BaseRelationshipTrack, TunedContinuousStatistic, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)):
    OBJECT_BASED_FRIENDSHIP_TRACKS = TunableMapping(description="""
        A mapping of sets of objects with a specific tag to a friendship track.
        Any value added to the tuned track will apply to all objects within the set.
        """, key_type=TunableReference(description="""
            This track can be referenced by all objects with the tuned tag.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='ObjectRelationshipTrack', pack_safe=True), value_type=TunableReference(description="""
            Tags that define the objects in the track.
            """, manager=services.get_instance_manager(sims4.resources.Types.TAG_SET), pack_safe=True), tuple_name='ObjectBasedFriendshipTrackTuple', export_modes=ExportModes.All)
    INSTANCE_TUNABLES = {'can_name_object': Tunable(description="""
            If enabled, then the relationship between Sim and an object can be 
            assigned a name by the player, which can be treated as the name
            of the object(s).
            """, tunable_type=bool, default=False)}
    bit_data = None

    @classproperty
    def track_type(cls):
        return RelationshipTrackType.RELATIONSHIP

    def on_remove(self, on_destroy=False):
        self._cleanup_convergence_callback()
        super().on_remove(on_destroy=on_destroy)
        self._destroy_decay_alarm()

    def set_value(self, value, *args, headline_icon_modifier=None, **kwargs):
        self._update_value()
        if self.tracker.is_track_locked(self):
            return
        old_value = self._value
        delta = value - old_value
        super().set_value(value, *args, **kwargs)
        self._update_visiblity()
        self.reset_decay_alarm()
        self.tracker.rel_data.relationship.send_relationship_info(deltas={self: delta}, headline_icon_modifier=headline_icon_modifier)

    def set_name_override(self, name_override_obj):
        self.tracker.rel_data.relationship.send_relationship_info(name_override_obj=name_override_obj)

    def _update_visiblity(self) -> 'None':
        if not self.visible_to_client:
            sim_info_manager = services.sim_info_manager()
            sim_info_a = sim_info_manager.get(self.tracker.rel_data.sim_id_a)
            if sim_info_a is None:
                return
            resolver = SingleSimResolver(sim_info_a)
            if self.visible_test_set is not None:
                self.visible_to_client = True if self.visible_test_set.run_tests(resolver) else False
            else:
                self.visible_to_client = True

    @classmethod
    def get_object_definitions(cls, track):
        tags = cls.OBJECT_BASED_FRIENDSHIP_TRACKS[track]
        return services.definition_manager().get_definitions_for_tags_gen(tags.tags)

