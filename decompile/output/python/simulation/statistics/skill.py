# Decompiled with unpyc3
from distributor.ops import GenericProtocolBufferOp
from distributor.shared_messages import add_object_message, IconInfoData
from distributor.system import Distributor
from event_testing import test_events
from event_testing.resolver import SingleSimResolver
from event_testing.tests import TunableTestVariant
from interactions import ParticipantType
from interactions.utils.tunable_icon import TunableIcon
from interactions.utils.tunable_provided_affordances import TunableProvidedAffordances
from objects.mixins import ProvidedAffordanceData
from protocolbuffers import Commodities_pb2
from protocolbuffers import SimObjectAttributes_pb2 as protocols
from protocolbuffers.Consts_pb2 import MSG_SIM_SKILL_UPDATE
from protocolbuffers.DistributorOps_pb2 import Operation
from protocolbuffers.Localization_pb2 import LocalizedStringToken
from rewards.reward_enums import RewardDestination
from sims.sim_info_types import Age, Species
from sims.sim_info_utils import apply_super_affordance_commodity_flags, remove_super_affordance_commodity_flags
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.math import Threshold
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.geometric import TunableVector2, TunableCurve
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableList, TunableEnumEntry, TunableMapping, TunableSet, TunableTuple, OptionalTunable, TunableReference, TunableRange, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes, GroupNames
from sims4.utils import classproperty, flexmethod, constproperty
from singletons import DEFAULT
from statistics.base_statistic import StatisticChangeDirection
from statistics.progressive_statistic_callback_mixin import ProgressiveStatisticCallbackMixin
from statistics.skill_loot_data import SkillEffectiveness
from statistics.tunable import TunableStatAsmParam
from tag import TunableTag
from ui.ui_dialog import UiDialogResponse
from ui.ui_dialog_notification import UiDialogNotification
import caches
import collections
import distributor
import enum
import gsi_handlers.sim_handlers_log
import operator
import rewards.reward_tuning
import services
import sims4.log
import sims4.resources
import statistics.continuous_statistic_tuning
import tag
import telemetry_helper
import ui.screen_slam
logger = sims4.log.Logger('Skills')
TELEMETRY_GROUP_SKILLS = 'SKIL'
TELEMETRY_HOOK_SKILL_LEVEL_UP = 'SKLU'
TELEMETRY_HOOK_SKILL_INTERACTION = 'SKIA'
TELEMETRY_HOOK_SKILL_INTERACTION_FIRST_TIME = 'SKIF'
TELEMETRY_FIELD_SKILL_ID = 'skid'
TELEMETRY_FIELD_SKILL_LEVEL = 'sklv'
TELEMETRY_FIELD_SKILL_AFFORDANCE = 'skaf'
TELEMETRY_FIELD_SKILL_AFFORDANCE_SUCCESS = 'safs'
TELEMETRY_FIELD_SKILL_AFFORDANCE_VALUE_ADD = 'safv'
TELEMETRY_INTERACTION_NOT_AVAILABLE = 'not_available'
skill_telemetry_writer = sims4.telemetry.TelemetryWriter(TELEMETRY_GROUP_SKILLS)

class SkillLevelType(enum.Int):
    MAJOR = 0
    MINOR = 1
    CHILD = 2
    TEEN = 3
    VAMPIRE_LORE = 4
    TODDLER = 5
    POTTY = 6

class SkillCategory(DynamicEnum):
    DEFAULT = 0
    CHILD = 1

class TunableSkillMultiplier(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(affordance_list=TunableList(description="""
                List of affordances this multiplier will effect.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), reload_dependent=True)), curve=TunableCurve(description="""
                Tunable curve where the X-axis defines the skill level, and
                the Y-axis defines the associated multiplier.
                """, x_axis_name='Skill Level', y_axis_name='Multiplier'), use_effective_skill=Tunable(description="""
                If checked, this modifier will look at the current
                effective skill value.  If unchecked, this modifier will
                look at the actual skill value.
                """, tunable_type=bool, needs_tuning=True, default=True), **kwargs)

class Skill(ProgressiveStatisticCallbackMixin, statistics.continuous_statistic_tuning.TunedContinuousStatistic, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)):
    SKILL_LEVEL_LIST = TunableMapping(description="""
        A mapping defining the level boundaries for each skill type.
        """, key_type=SkillLevelType, value_type=TunableList(description="""
            The level boundaries for skill type, specified as a delta from the
            previous value.
            """, tunable=Tunable(tunable_type=int, default=0)), tuple_name='SkillLevelListMappingTuple', export_modes=ExportModes.All)
    SKILL_EFFECTIVENESS_GAIN = TunableMapping(description="""
        Skill gain points based on skill effectiveness.
        """, key_type=SkillEffectiveness, value_type=TunableCurve())
    DYNAMIC_SKILL_INTERVAL = TunableRange(description="""
        Interval used when dynamic loot is used in a
        PeriodicStatisticChangeElement.
        """, tunable_type=float, default=1, minimum=1)
    INSTANCE_TUNABLES = {'stat_name': TunableLocalizedString(description="""
            The name of this skill.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'skill_description': TunableLocalizedStringFactory(description="""
            The skill's normal description.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'locked_description': TunableLocalizedString(description="""
            The skill description when it's locked.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'icon': TunableIcon(description="""
            Icon to be displayed for the Skill.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'tooltip_icon_list': TunableList(description="""
            A list of icons to show in the tooltip of this
            skill.
            """, tunable=TunableIcon(description="""
                Icon that is displayed what types of objects help
                improve this skill.
                """), export_modes=(ExportModes.ClientBinary,), tuning_group=GroupNames.UI), 'tutorial': TunableReference(description="""
            Tutorial instance for this skill. This will be used to bring up the
            skill lesson from the first notification for Sim to know this skill.
            """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), allow_none=True, class_restrictions=('Tutorial',), tuning_group=GroupNames.UI), 'priority': Tunable(description="""
            Skill priority.  Higher priority skills will trump other skills when
            being displayed on the UI. When a Sim gains multiple skills at the
            same time, only the highest priority one will display a progress bar
            over the Sim's head.
            """, tunable_type=int, default=1, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'next_level_teaser': TunableList(description="""
            Tooltip which describes what the next level entails.
            """, tunable=TunableLocalizedString(), export_modes=(ExportModes.ClientBinary,), tuning_group=GroupNames.UI), 'mood_id': TunableReference(description="""
            When this mood is set and active sim matches mood, the UI will
            display a special effect on the skill bar to represent that this
            skill is getting a bonus because of the mood.
            """, manager=services.get_instance_manager(sims4.resources.Types.MOOD), allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'stat_asm_param': TunableStatAsmParam.TunableFactory(tuning_group=GroupNames.ANIMATION), 'hidden': Tunable(description="""
            If checked, this skill will be hidden.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All, tuning_group=GroupNames.AVAILABILITY), 'update_client_for_npcs': Tunable(description="""
            Whether this skill will send update messages to the client
            for non-active household sims (NPCs).
            
            e.g. A toddler's communication skill determines the VOX they use, so
            the client needs to know the skill level for all toddlers in order
            for this work properly.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'update_client_for_hidden_skill': Tunable(description="""
            Whether this skill will send update messages to the client
            even when it is hidden.
            
            e.g. An infant's communication skill is hidden but it determines 
            the VOX they use, so the client needs to know the skill level for 
            all infants in order for this work properly.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'ages': TunableSet(description="""
            Allowed ages for this skill.
            """, tunable=TunableEnumEntry(tunable_type=Age, default=Age.ADULT, export_modes=ExportModes.All), tuning_group=GroupNames.AVAILABILITY), 'ad_data': TunableList(description="""
            A list of Vector2 points that define the desire curve for this
            commodity.
            """, tunable=TunableVector2(description="""
                Point on a Curve
                """, default=sims4.math.Vector2(0, 0)), tuning_group=GroupNames.AUTONOMY), 'weight': Tunable(description="""
            The weight of the Skill with regards to autonomy.  It's ignored for
            the purposes of sorting stats, but it's applied when scoring the
            actual statistic operation for the SI.
            """, tunable_type=float, default=0.5, tuning_group=GroupNames.AUTONOMY), 'statistic_multipliers': TunableMapping(description="""
            Multipliers this skill applies to other statistics based on its
            value.
            """, key_type=TunableReference(description="""
                The statistic this multiplier will be applied to.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), reload_dependent=True), value_type=TunableTuple(curve=TunableCurve(description="""
                    Tunable curve where the X-axis defines the skill level, and
                    the Y-axis defines the associated multiplier.
                    """, x_axis_name='Skill Level', y_axis_name='Multiplier'), direction=TunableEnumEntry(description="""
                    Direction where the multiplier should work on the
                    statistic.  For example, a tuned decrease for an object's
                    brokenness rate will not also increase the time it takes to
                    repair it.
                    """, tunable_type=StatisticChangeDirection, default=StatisticChangeDirection.INCREASE), use_effective_skill=Tunable(description="""
                    If checked, this modifier will look at the current
                    effective skill value.  If unchecked, this modifier will
                    look at the actual skill value.
                    """, tunable_type=bool, needs_tuning=True, default=True)), tuning_group=GroupNames.MULTIPLIERS), 'success_chance_multipliers': TunableList(description="""
            Multipliers this skill applies to the success chance of
            affordances.
            
            These only apply to the actor Sim of a dual outcome
            interaction.
            """, tunable=TunableSkillMultiplier(), tuning_group=GroupNames.MULTIPLIERS), 'monetary_payout_multipliers': TunableList(description="""
            Multipliers this skill applies to the monetary payout amount of
            affordances.
            """, tunable=TunableSkillMultiplier(), tuning_group=GroupNames.MULTIPLIERS), 'tags': TunableList(description="""
            The associated categories of the skill
            """, tunable=TunableEnumEntry(tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), tuning_group=GroupNames.CORE), 'skill_level_type': TunableEnumEntry(description="""
            Skill level list to use.
            """, tunable_type=SkillLevelType, default=SkillLevelType.MAJOR, export_modes=ExportModes.All, tuning_group=GroupNames.CORE), 'level_data': TunableMapping(description="""
            Level-specific information, such as notifications to be displayed to
            level up.
            """, key_type=int, value_type=TunableTuple(level_up_notification=UiDialogNotification.TunableFactory(description="""
                    The notification to display when the Sim obtains this level.
                    The text will be provided two tokens: the Sim owning the
                    skill and a number representing the 1-based skill level
                    """, locked_args={'text_tokens': DEFAULT, 'icon': None, 'primary_icon_response': UiDialogResponse(text=None, ui_request=UiDialogResponse.UiDialogUiRequest.SHOW_SKILL_PANEL), 'secondary_icon': None}), level_up_screen_slam=OptionalTunable(description="""
                    Screen slam to show when reaches this skill level.
                    Localization Tokens: Sim - {0.SimFirstName}, Skill Name - 
                    {1.String}, Skill Number - {2.Number}
                    """, tunable=ui.screen_slam.TunableScreenSlamSnippet()), skill_level_buff=OptionalTunable(tunable=TunableReference(description="""
                        The buff to place on a Sim when they reach this specific
                        level of skill.
                        """, manager=services.get_instance_manager(sims4.resources.Types.BUFF))), rewards=TunableList(description="""
                    A reward to give for achieving this level.
                    """, tunable=rewards.reward_tuning.TunableSpecificReward(pack_safe=True)), loot=TunableList(description="""
                    A loot to apply for achieving this level.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), super_affordances=TunableSet(description="""
                    Super affordances this adds to the Sim.
                    """, tunable=TunableReference(description="""
                        A super affordance added to this Sim.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True)), target_super_affordances=TunableProvidedAffordances(description="""
                    Super affordances this adds to the target.
                    """, locked_args={'target': ParticipantType.Object, 'carry_target': ParticipantType.Invalid, 'is_linked': False, 'unlink_if_running': False}), actor_mixers=TunableMapping(description="""
                    Mixers this adds to an associated actor object. (When targeting
                    something else.)
                    """, key_type=TunableReference(description="""
                        The super affordance these mixers are associated with.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True), value_type=TunableSet(description="""
                        Set of mixer affordances associated with the super affordance.
                        """, tunable=TunableReference(description="""
                            Linked mixer affordance.
                            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), category='asm', class_restrictions=('MixerInteraction',), pack_safe=True)))), tuning_group=GroupNames.CORE), 'age_up_skill_transition_data': OptionalTunable(description="""
            Data used to modify the value of a new skill based on the level
            of this skill.
            
            e.g. Toddler Communication skill transfers into Child Social skill.
            """, tunable=TunableTuple(new_skill=TunablePackSafeReference(description="""
                    The new skill.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), skill_data=TunableMapping(description="""
                    A mapping between this skill's levels and the
                    new skill's internal value.
                    
                    The keys are user facing skill levels.
                    
                    The values are the internal statistic value, not the user
                    facing skill level.
                    """, key_type=Tunable(description="""
                        This skill's level.
                        
                        This is the actual user facing skill level.
                        """, tunable_type=int, default=0), value_type=Tunable(description="""
                        The new skill's value.
                        
                        This is the internal statistic
                        value, not the user facing skill level.\"
                        """, tunable_type=int, default=0)), test_based_skill_data=OptionalTunable(description="""
                    Optional test based skill data that will be used if test passes. 
                    If test is not pass, use above skill data instead.
                    """, tunable=TunableTuple(description="""
                        A test and a skill data.
                        """, test=TunableTestVariant(description="""
                            Pass this test to use the tuned skill data.
                            """), skill_data=TunableMapping(description="""
                            A mapping between this skill's levels and the
                            new skill's internal value.
    
                            The keys are user facing skill levels.
    
                            The values are the internal statistic value, not the user
                            facing skill level.
                            """, key_type=Tunable(description="""
                                This skill's level.
    
                                This is the actual user facing skill level.
                                """, tunable_type=int, default=0), value_type=Tunable(description="""
                                The new skill's value.
                                
                                This is the internal statistic
                                value, not the user facing skill level.\"
                                """, tunable_type=int, default=0))))), tuning_group=GroupNames.SPECIAL_CASES), 'skill_unlocks_on_max': TunableList(description="""
            A list of skills that become unlocked when this skill is maxed.
            """, tunable=TunableReference(description="""
                A skill to unlock.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',), pack_safe=True), tuning_group=GroupNames.SPECIAL_CASES), 'trend_tag': OptionalTunable(description="""
            If enabled, we associate this skill with a particular trend via tag
            which you can find in trend_tuning.
            """, tunable=TunableTag(description="""
                The trend tag we associate with this skill
                """, filter_prefixes=('func_trend',))), 'whim_set': OptionalTunable(description="""
            If enabled, this skill will offer a whim set to any sim
            that has this skill.
            """, tunable=TunableReference(description="""
                A whim set that is active when this skill is above level 0.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'skill_category': TunableEnumEntry(description="""
            The category in which this skill will display in the Skill Panel.
            """, tunable_type=SkillCategory, default=SkillCategory.DEFAULT, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'packs_needed_for_skill_picker_display': TunableList(description="""
            Pack entitlement needed for this Skill to display in skill pickers.
            """, tunable=TunableEnumEntry(tunable_type=sims4.common.Pack, default=sims4.common.Pack.BASE_GAME), tuning_group=GroupNames.UI)}
    REMOVE_INSTANCE_TUNABLES = ('min_value_tuning', 'max_value_tuning', 'decay_rate', '_default_convergence_value')

    def __init__(self, tracker):
        self._skill_level_buff = None
        self._user_value = None
        super().__init__(tracker, self.initial_value)
        self._delta_enabled = True
        self._max_level_update_sent = False

    @classmethod
    def _tuning_loaded_callback(cls):
        super()._tuning_loaded_callback()
        level_list = cls.get_level_list()
        cls.max_level = len(level_list)
        cls.min_value_tuning = 0
        cls.max_value_tuning = sum(level_list)
        cls._default_convergence_value = cls.min_value_tuning
        cls._build_utility_curve_from_tuning_data(cls.ad_data)
        for stat in cls.statistic_multipliers:
            multiplier = cls.statistic_multipliers[stat]
            curve = multiplier.curve
            direction = multiplier.direction
            use_effective_skill = multiplier.use_effective_skill
            stat.add_skill_based_statistic_multiplier(cls, curve, direction, use_effective_skill)
        for multiplier in cls.success_chance_multipliers:
            curve = multiplier.curve
            use_effective_skill = multiplier.use_effective_skill
            for affordance in multiplier.affordance_list:
                affordance.add_skill_multiplier(affordance.success_chance_multipliers, cls, curve, use_effective_skill)
        for multiplier in cls.monetary_payout_multipliers:
            curve = multiplier.curve
            use_effective_skill = multiplier.use_effective_skill
            for affordance in multiplier.affordance_list:
                affordance.add_skill_multiplier(affordance.monetary_payout_multipliers, cls, curve, use_effective_skill)
        cls._default_user_value = cls.convert_to_user_value(cls.get_value())

    @classmethod
    def _verify_tuning_callback(cls):
        success_multiplier_affordances = []
        for multiplier in cls.success_chance_multipliers:
            success_multiplier_affordances.extend(multiplier.affordance_list)
        if len(success_multiplier_affordances) != len(set(success_multiplier_affordances)):
            logger.error("The same affordance has been tuned more than once under {}'s success multipliers, and they will overwrite each other. Please fix in tuning.", cls, owner='tastle')
        monetary_payout_multiplier_affordances = []
        for multiplier in cls.monetary_payout_multipliers:
            monetary_payout_multiplier_affordances.extend(multiplier.affordance_list)
        if len(monetary_payout_multiplier_affordances) != len(set(monetary_payout_multiplier_affordances)):
            logger.error("The same affordance has been tuned more than once under {}'s monetary payout multipliers, and they will overwrite each other. Please fix in tuning.", cls, owner='tastle')

    @classproperty
    def skill_type(cls):
        return cls

    @constproperty
    def is_skill():
        return True

    @classproperty
    def autonomy_weight(cls):
        return cls.weight

    @constproperty
    def remove_on_convergence():
        return False

    @classproperty
    def valid_for_stat_testing(cls):
        return True

    @classmethod
    def can_add(cls, owner, force_add=False, **kwargs):
        if force_add:
            return True
        for skill in owner.all_skills():
            if cls in skill.skill_unlocks_on_max and skill.reached_max_level:
                return True
        if owner.age not in cls.ages:
            return False
        if owner.statistic_component.prevent_skills_from_being_added:
            return False
        return super().can_add(owner, **kwargs)

    @classmethod
    def convert_to_user_value(cls, value):
        level_list = cls.get_level_list()
        if not level_list:
            return 0
        current_value = value
        for (level, level_threshold) in enumerate(level_list):
            current_value -= level_threshold
            if current_value < 0:
                return level
        return level + 1

    @classmethod
    def convert_from_user_value(cls, user_value):
        (level_min, _) = cls._get_level_bounds(user_value)
        return level_min

    @classmethod
    def create_skill_update_msg(cls, sim_id, stat_value):
        skill_msg = Commodities_pb2.Skill_Update()
        skill_msg.skill_id = cls.guid64
        skill_msg.curr_points = int(stat_value)
        skill_msg.sim_id = sim_id
        return skill_msg

    @classmethod
    def get_level_list(cls):
        return cls.SKILL_LEVEL_LIST.get(cls.skill_level_type)

    @classmethod
    def get_skill_effectiveness_points_gain(cls, effectiveness_level, level):
        skill_gain_curve = cls.SKILL_EFFECTIVENESS_GAIN.get(effectiveness_level)
        if skill_gain_curve is not None:
            return skill_gain_curve.get(level)
        logger.error('{} does not exist in SKILL_EFFECTIVENESS_GAIN mapping', effectiveness_level)
        return 0

    def _get_level_data_for_skill_level(self, skill_level):
        level_data = self.level_data.get(skill_level)
        if level_data is None:
            logger.debug('No level data found for skill [{}] at level [{}].', self, skill_level)
        return level_data

    @property
    def is_initial_value(self):
        return self.initial_value == self.get_value()

    def should_send_update(self, sim_info, stat_value):
        if sim_info.is_npc and not self.update_client_for_npcs:
            return False
        if self.hidden and not self.update_client_for_hidden_skill:
            return False
        if Skill.convert_to_user_value(stat_value) == 0:
            return False
        if self.reached_max_level:
            if self._max_level_update_sent:
                return False
            self._max_level_update_sent = True
        return True

    def on_initial_startup(self):
        super().on_initial_startup()
        self._user_value = None
        skill_level = self.get_user_value()
        self._update_skill_level_buff(skill_level)

    def on_add(self):
        super().on_add()
        self._tracker.owner.add_modifiers_for_skill(self)
        level_data = self._get_level_data_for_skill_level(self.get_user_value())
        if level_data is not None:
            provided_affordances = []
            for provided_affordance in level_data.target_super_affordances:
                provided_affordance_data = ProvidedAffordanceData(provided_affordance.affordance, provided_affordance.object_filter, provided_affordance.allow_self)
                provided_affordances.append(provided_affordance_data)
            self._tracker.add_to_affordance_caches(level_data.super_affordances, provided_affordances)
            self._tracker.add_to_actor_mixer_cache(level_data.actor_mixers)
            sim = self._tracker._owner.get_sim_instance()
            apply_super_affordance_commodity_flags(sim, self, level_data.super_affordances)

    def on_remove(self, on_destroy=False):
        super().on_remove(on_destroy=on_destroy)
        self._destory_callback_handle()
        if not on_destroy:
            self._send_skill_delete_message()
        if self._skill_level_buff is not None:
            self._tracker.owner.remove_buff(self._skill_level_buff)
            self._skill_level_buff = None
        if not on_destroy:
            self._tracker.update_affordance_caches()
        sim = self._tracker._owner.get_sim_instance()
        remove_super_affordance_commodity_flags(sim, self)

    def on_zone_load(self):
        self._max_level_update_sent = False

    def _apply_multipliers_to_continuous_statistics(self):
        for stat in self.statistic_multipliers:
            if stat.continuous:
                owner_stat = self.tracker.get_statistic(stat)
                if owner_stat is not None:
                    owner_stat._recalculate_modified_decay_rate()

    @classproperty
    def default_value(cls):
        return cls.initial_value

    @flexmethod
    def get_user_value(cls, inst):
        if inst is not None:
            if inst._user_value is not None:
                return inst._user_value
            inst._user_value = super(__class__, inst).get_user_value()
            return inst._user_value
        return cls._default_user_value

    def _clear_user_value_cache(self):
        self._user_value = None

    def set_value(self, value, *args, from_load=False, interaction=None, **kwargs):
        old_value = self.get_value()
        super().set_value(value, *args, **kwargs)
        if from_load:
            self._user_value = None
            return
        event_manager = services.get_event_manager()
        sim_info = self._tracker._owner
        new_value = self.get_value()
        new_level = self.convert_to_user_value(value)
        self._user_value = new_level
        if old_value == self.initial_value or old_value != new_value:
            event_manager.process_event(test_events.TestEvent.SkillValueChange, sim_info=sim_info, skill=self, statistic=self.stat_type, custom_keys=(self.stat_type,))
        old_level = self.convert_to_user_value(old_value)
        if old_level < new_level or old_value == self.initial_value:
            self._apply_multipliers_to_continuous_statistics()
            event_manager.process_event(test_events.TestEvent.SkillLevelChange, sim_info=sim_info, skill=self, new_level=new_level, custom_keys=(self.stat_type,))

    def add_value(self, add_amount, interaction=None, **kwargs):
        old_value = self.get_value()
        if old_value == self.initial_value:
            telemhook = TELEMETRY_HOOK_SKILL_INTERACTION_FIRST_TIME
        else:
            telemhook = TELEMETRY_HOOK_SKILL_INTERACTION
        super().add_value(add_amount, interaction=interaction)
        if interaction is not None:
            interaction_name = interaction.affordance.__name__
        else:
            interaction_name = TELEMETRY_INTERACTION_NOT_AVAILABLE
        self.on_skill_updated(telemhook, old_value, self.get_value(), interaction_name)

    def _update_value(self):
        old_value = self._value
        if gsi_handlers.sim_handlers_log.skill_change_archiver.enabled:
            last_update = self._last_update
        time_delta = super()._update_value()
        new_value = self._value
        if old_value < new_value:
            old_level = self.convert_to_user_value(old_value)
            new_level = self.convert_to_user_value(new_value)
            self._user_value = new_level
            event_manager = services.get_event_manager()
            sim_info = self._tracker._owner if self._tracker is not None else None
            if old_value == self.initial_value:
                telemhook = TELEMETRY_HOOK_SKILL_INTERACTION_FIRST_TIME
                self.on_skill_updated(telemhook, old_value, new_value, TELEMETRY_INTERACTION_NOT_AVAILABLE)
            event_manager.process_event(test_events.TestEvent.SkillValueChange, sim_info=sim_info, skill=self, statistic=self.stat_type, custom_keys=(self.stat_type,))
            if gsi_handlers.sim_handlers_log.skill_change_archiver.enabled and self.tracker.owner.is_sim:
                gsi_handlers.sim_handlers_log.archive_skill_change(self.tracker.owner, self, time_delta, old_value, new_value, new_level, last_update)
            if old_level < new_level or old_value == self.initial_value:
                if self._tracker is not None:
                    self._tracker.notify_watchers(self.stat_type, self._value, self._value)
                event_manager.process_event(test_events.TestEvent.SkillLevelChange, sim_info=sim_info, skill=self, new_level=new_level, custom_keys=(self.stat_type,))

    def _on_statistic_modifier_changed(self, notify_watcher=True):
        super()._on_statistic_modifier_changed(notify_watcher=notify_watcher)
        if not self.reached_max_level:
            return
        event_manager = services.get_event_manager()
        sim_info = self._tracker._owner if self._tracker is not None else None
        event_manager.process_event(test_events.TestEvent.SkillValueChange, sim_info=sim_info, skill=self, statistic=self.stat_type, custom_keys=(self.stat_type,))

    def on_skill_updated(self, telemhook, old_value, new_value, affordance_name):
        owner_sim_info = self._tracker._owner
        if owner_sim_info.is_selectable:
            with telemetry_helper.begin_hook(skill_telemetry_writer, telemhook, sim_info=owner_sim_info) as hook:
                hook.write_guid(TELEMETRY_FIELD_SKILL_ID, self.guid64)
                hook.write_string(TELEMETRY_FIELD_SKILL_AFFORDANCE, affordance_name)
                hook.write_bool(TELEMETRY_FIELD_SKILL_AFFORDANCE_SUCCESS, True)
                hook.write_int(TELEMETRY_FIELD_SKILL_AFFORDANCE_VALUE_ADD, new_value - old_value)
        if old_value == self.initial_value:
            skill_level = self.convert_to_user_value(old_value)
            self._handle_skill_up(skill_level)

    def _send_skill_delete_message(self):
        if self.tracker.owner.is_npc:
            return
        skill_msg = Commodities_pb2.SkillDelete()
        skill_msg.skill_id = self.guid64
        op = GenericProtocolBufferOp(Operation.SIM_SKILL_DELETE, skill_msg)
        Distributor.instance().add_op(self.tracker.owner, op)

    @staticmethod
    def _callback_handler(stat_inst):
        stat_inst._clear_user_value_cache()
        new_level = stat_inst.get_user_value()
        old_level = new_level - 1
        stat_inst.on_skill_level_up(old_level, new_level)
        stat_inst.refresh_threshold_callback()

    def _handle_skill_up(self, skill_level):
        self._show_level_notification(skill_level)
        self._update_skill_level_buff(skill_level)
        self._try_give_skill_up_payout(skill_level)
        self._tracker.update_affordance_caches()
        sim = self._tracker._owner.get_sim_instance()
        remove_super_affordance_commodity_flags(sim, self)
        super_affordances = tuple(self._tracker.get_cached_super_affordances_gen())
        apply_super_affordance_commodity_flags(sim, self, super_affordances)

    def _recalculate_modified_decay_rate(self):
        pass

    def refresh_level_up_callback(self):
        self._destory_callback_handle()

        def _on_level_up_callback(stat_inst):
            stat_inst._clear_user_value_cache()
            new_level = stat_inst.get_user_value()
            old_level = new_level - 1
            stat_inst.on_skill_level_up(old_level, new_level)
            stat_inst.refresh_level_up_callback()

        self._callback_handle = self.create_and_add_callback_listener(Threshold(self._get_next_level_bound(), operator.ge), _on_level_up_callback)

    def on_skill_level_up(self, old_level, new_level):
        tracker = self.tracker
        sim_info = tracker._owner
        if self.reached_max_level:
            for skill in self.skill_unlocks_on_max:
                skill_instance = tracker.add_statistic(skill, force_add=True)
                skill_instance.set_value(skill.initial_value)
        with telemetry_helper.begin_hook(skill_telemetry_writer, TELEMETRY_HOOK_SKILL_LEVEL_UP, sim_info=sim_info) as hook:
            hook.write_guid(TELEMETRY_FIELD_SKILL_ID, self.guid64)
            hook.write_int(TELEMETRY_FIELD_SKILL_LEVEL, new_level)
        self._handle_skill_up(new_level)
        services.get_event_manager().process_event(test_events.TestEvent.SkillValueChange, sim_info=sim_info, statistic=self.stat_type, custom_keys=(self.stat_type,))

    def _show_level_notification(self, skill_level, ignore_npc_check=False):
        sim_info = self._tracker._owner
        if ignore_npc_check or not sim_info.is_npc:
            if skill_level == 1:
                tutorial_service = services.get_tutorial_service()
                if tutorial_service is not None and tutorial_service.is_tutorial_running():
                    return
            level_data = self._get_level_data_for_skill_level(skill_level)
            if level_data is not None:
                tutorial_id = None
                if self.tutorial is not None and skill_level == 1:
                    tutorial_id = self.tutorial.guid64
                notification = level_data.level_up_notification(sim_info, resolver=SingleSimResolver(sim_info))
                if sim_info.species != Species.HUMAN:
                    notification.primary_icon_response.ui_request = UiDialogResponse.UiDialogUiRequest.NO_REQUEST
                notification.show_dialog(icon_override=IconInfoData(icon_resource=self.icon), secondary_icon_override=IconInfoData(obj_instance=sim_info), additional_tokens=(skill_level,), tutorial_id=tutorial_id)
                if level_data.level_up_screen_slam is not None:
                    level_data.level_up_screen_slam.send_screen_slam_message(sim_info, sim_info, self.stat_name, skill_level)

    def _update_skill_level_buff(self, skill_level):
        level_data = self._get_level_data_for_skill_level(skill_level)
        new_buff = level_data.skill_level_buff if level_data is not None else None
        if self._skill_level_buff is not None:
            self._tracker.owner.remove_buff(self._skill_level_buff)
            self._skill_level_buff = None
        if new_buff is not None:
            self._skill_level_buff = self._tracker.owner.add_buff(new_buff)

    def _try_give_skill_up_payout(self, skill_level):
        level_data = self._get_level_data_for_skill_level(skill_level)
        if level_data is None:
            return
        if level_data.rewards:
            for reward in level_data.rewards:
                reward().open_reward(self._tracker.owner, reward_destination=RewardDestination.SIM, reward_source=self)
        if level_data.loot:
            resolver = SingleSimResolver(self._tracker.owner)
            for loot in level_data.loot:
                loot.apply_to_resolver(resolver)

    def force_show_level_notification(self, skill_level):
        self._show_level_notification(skill_level, ignore_npc_check=True)

    @classmethod
    def send_commodity_update_message(cls, sim_info, old_value, new_value):
        stat_instance = sim_info.get_statistic(cls.stat_type, add=False)
        if stat_instance is None or not stat_instance.should_send_update(sim_info, new_value):
            return
        msg = cls.create_skill_update_msg(sim_info.id, new_value)
        add_object_message(sim_info, MSG_SIM_SKILL_UPDATE, msg, False)
        change_rate = stat_instance.get_change_rate()
        hide_progress_bar = False
        if sim_info.is_npc or sim_info.is_skill_bar_suppressed() or stat_instance.hidden:
            hide_progress_bar = True
        op = distributor.ops.SkillProgressUpdate(cls.guid64, change_rate, new_value, hide_progress_bar)
        distributor.ops.record(sim_info, op)

    @classmethod
    def save_for_delayed_active_lod(cls, commodity_proto, commodities, skills, ranked_statistics):
        skills.append(commodity_proto)

    def get_save_message(self, tracker):
        current_value = self.get_saved_value()
        if current_value == self.initial_value:
            return
        message = protocols.Skill()
        message.name_hash = self.guid64
        message.value = current_value
        if self._time_of_last_value_change:
            message.time_of_last_value_change = self._time_of_last_value_change.absolute_ticks()
        return message

    def save_statistic(self, commodities, skills, ranked_stats, tracker):
        save_message = self.get_save_message(tracker)
        if save_message is not None:
            skills.append(save_message)

    def unlocks_skills_on_max(self):
        return True

    def can_decay(self):
        return False

    def get_skill_provided_affordances(self):
        level_data = self._get_level_data_for_skill_level(self.get_user_value())
        if level_data is None:
            return ((), ())
        return (level_data.super_affordances, level_data.target_super_affordances)

    def get_skill_provided_actor_mixers(self):
        level_data = self._get_level_data_for_skill_level(self.get_user_value())
        if level_data is None:
            return
        return level_data.actor_mixers

    def get_actor_mixers(self, super_interaction):
        level_data = self._get_level_data_for_skill_level(self.get_user_value())
        if level_data is None:
            return []
        mixers = level_data.actor_mixers.get(super_interaction, tuple()) if level_data is not None else []
        return mixers

    @flexmethod
    def populate_localization_token(cls, inst, token):
        inst_or_cls = inst if inst is not None else cls
        token.type = LocalizedStringToken.STRING
        token.text_string = inst_or_cls.stat_name

