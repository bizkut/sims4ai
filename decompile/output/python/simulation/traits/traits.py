# Decompiled with unpyc3
from __future__ import annotations
from _sims4_collections import frozendict
from animation.animation_constants import InteractionAsmType
from animation.animation_overlay import AnimationOverlay
from autonomy.content_sets import ContentSet
from buffs.tunable import TunableBuffReference
from crafting.food_restrictions_utils import FoodRestrictionUtils
from event_testing.common_event_tests import CommonEventTestVariant
from event_testing.tests import TunableTestSet
from interactions import ParticipantTypeReactionlet
from interactions.utils.animation_reference import TunableAnimationReference
from interactions.utils.animation_selector import TunableAnimationSelector
from objects.mixins import SuperAffordanceProviderMixin, MixerActorMixin, MixerProviderMixin
from objects.mixins import TargetSuperAffordanceProviderMixin
from sims import sim_info_types
from sims.culling.culling_tuning import CullingBehaviorDefault, CullingBehaviorImmune, CullingBehaviorImportanceAsNpc
from sims.lod_mixin import HasTunableLodMixin
from sims.outfits.outfit_enums import OutfitChangeReason
from sims.sim_info_types import Species, Age, Gender
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.resources import CompoundTypes
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.instances import HashedTunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableResourceKey, OptionalTunable, TunableReference, TunableList, TunableSet, TunableMapping, Tunable, TunableTuple, TunableEnumFlags, TunableEnumWithFilter, TunableVariant, TunableInteractionAsmResourceKey, TunableStyle, TunableEntitlement, TunableEnumSet, HasTunableSingletonFactory, AutoFactoryInit
from sims4.tuning.tunable_base import ExportModes, SourceQueries, GroupNames
from sims4.utils import constproperty, blueprintmethod, blueprintproperty
from sims.fixup.sim_info_career_fixup_action import _SimInfoCareerFixupAction
from sims.fixup.sim_info_fixup_action import SimInfoFixupActionTiming
from sims.fixup.sim_info_perk_fixup_action import _SimInfoPerkFixupAction
from sims.fixup.sim_info_skill_fixup_action import _SimInfoSkillFixupAction
from sims.fixup.sim_info_unlock_fixup_action import _SimInfoUnlockFixupAction
from sims.occult.occult_enums import OccultType
from sims4.common import Pack
from sims4.tuning.tunable import TunableEnumEntry
from traits.preference_enums import PreferenceTypes
from traits.trait_day_night_tracking import DayNightTracking
from traits.trait_plumbbob_override import PlumbbobOverrideRequest
from traits.trait_type import TraitType
from traits.trait_voice_effect import VoiceEffectRequest
from vfx.vfx_mask import VFXMask, ExcludeVFXMask
import enum
import services
import sims4.log
import tag
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from statistics.commodity import Commodity
    from typing import *
    from sims.sim_info import SimInfo
logger = sims4.log.Logger('Trait', default_owner='cjiang')

def are_traits_conflicting(trait_a, trait_b):
    if trait_a is None or trait_b is None:
        return False
    return trait_a.is_conflicting(trait_b)

def get_possible_traits(sim_info_data, trait_type=TraitType.PERSONALITY):
    trait_manager = services.get_instance_manager(sims4.resources.Types.TRAIT)
    return [trait for trait in trait_manager.types.values() if trait.trait_type == trait_type and trait.is_valid_trait(sim_info_data)]

class TraitBuffReplacementPriority(DynamicEnum):
    NORMAL = 0

class TraitUICategory(DynamicEnum):
    PERSONALITY = 0
    GENDER = 1
    IDENTITY = 2
    BREEDABLE = 3
    SPECIAL = 4
    RELATIONSHIP_EXPECTATIONS = 5
    EXPLORING_RELATIONSHIP_EXPECTATIONS = 6
    SEXUAL_ORIENTATION_WOOHOO_ATTRACTED = 7
    SEXUAL_ORIENTATION_WOOHOO_NOT_ATTRACTED = 8
    SEXUAL_ORIENTATION_ROMANCE_ATTRACTED = 9
    SEXUAL_ORIENTATION_ROMANCE_NOT_ATTRACTED = 10
    EXPLORING_SEXUAL_ORIENTATION = 11

class InvalidReincarnationPassOverTraitReason(enum.Int, export=False):
    INVALID = 0
    EXIST = 1
    CONFLICT = 2

class TraitApperanceOverrideCriterion(TunableVariant):

    class _AgeCriteria(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'ages': TunableEnumSet(description="""
                The list of ages to match.
                """, enum_type=Age, enum_default=Age.YOUNGADULT, export_modes=ExportModes.All)}

        def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
            return any([sim_info.age == age for age in self.ages])

        def matches_on_any(self, match_age:'Optional[Age]'=None, match_occult_type:'Optional[OccultType]'=None, match_trait:'Optional[Trait]'=None) -> 'bool':
            return match_age is not None and any([match_age == age for age in self.ages])

    class _OccultTest(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'occult_types': TunableEnumFlags(description="""
                The list of occult types to match.
                """, enum_type=OccultType, default=OccultType.HUMAN, export_modes=ExportModes.All)}

        def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
            occult_tracker = sim_info.occult_tracker
            return occult_tracker is not None and all([occult_tracker.has_occult_type(occult) for occult in self.occult_types])

        def matches_on_any(self, match_age:'Optional[Age]'=None, match_occult_type:'Optional[OccultType]'=None, match_trait:'Optional[Trait]'=None) -> 'bool':
            return match_occult_type is not None and any([match_occult_type == occult for occult in self.occult_types])

    class _TraitTest(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'traits': TunableList(description="""
                The list of traits to match.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), export_modes=ExportModes.All)}

        def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
            trait_tracker = sim_info.trait_tracker
            return trait_tracker is not None and all([trait_tracker.has_trait(trait) for trait in self.traits])

        def matches_on_any(self, match_age:'Optional[Age]'=None, match_occult_type:'Optional[OccultType]'=None, match_trait:'Optional[Trait]'=None) -> 'bool':
            return match_trait is not None and any([match_trait == trait for trait in self.traits])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, age=TraitApperanceOverrideCriterion._AgeCriteria().TunableFactory(description="""
                Test the current sim's age.
                """, export_class_name='TraitAppearanceOverrideAgeCriteria', export_modes=ExportModes.All), occult_type=TraitApperanceOverrideCriterion._OccultTest().TunableFactory(description="""
                Test the current sim's occult type. The sim must possess all
                occult types to match.
                """, export_class_name='TraitAppearanceOverrideOccultCriteria', export_modes=ExportModes.All), traits=TraitApperanceOverrideCriterion._TraitTest().TunableFactory(description="""
                Test a list of traits the sim must have. The sim must possess all traits
                to match.
                """, export_class_name='TraitAppearanceOverrideTraitCriteria', export_modes=ExportModes.All), **kwargs)

class TraitAppearanceOverrideTuple(TunableTuple):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, match_all=TunableList(description="""
                The list of criteria the sim must match before this
                override is accepted.
                """, tunable=TraitApperanceOverrideCriterion(export_modes=ExportModes.All), export_modes=ExportModes.All), display_name_override=TunableLocalizedStringFactory(description="""
                The trait's display name. This string is provided with the owning
                Sim as its only token.
                """, allow_none=True, export_modes=ExportModes.All), trait_description=TunableLocalizedStringFactory(description="""
                The trait's description.
                """, allow_none=True, export_modes=ExportModes.All), trait_origin_description=TunableLocalizedString(description="""
                A description of how the Sim obtained this trait. Can be overloaded
                for other uses in certain cases:
                - When the trait type is AGENT this string is the name of the 
                    agency's Trade type and will be provided with the owning sim 
                    as its token.
                - When the trait type is HIDDEN and the trait is used by the CAS
                    STORIES flow, this can be used as a secondary description in 
                    the CAS Stories UI. If this trait is tagged as a CAREER CAS 
                    stories trait, this description will be used to explain which 
                    skills are also granted with this career.
                """, allow_none=True, export_modes=ExportModes.All), icon=TunableResourceKey(description="""
                The trait's icon.
                """, allow_none=True, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.All), pie_menu_icon=TunableResourceKey(description="""
                The trait's pie menu icon.
                """, resource_types=CompoundTypes.IMAGE, default=None, allow_none=True, export_modes=ExportModes.ServerXML), **kwargs)

class Trait(TuningClassMixin, SuperAffordanceProviderMixin, TargetSuperAffordanceProviderMixin, HasTunableLodMixin, MixerActorMixin, MixerProviderMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)):
    EQUIP_SLOT_NUMBER_MAP = TunableMapping(description="""
        The number of personality traits available to Sims of specific ages.
        """, key_type=TunableEnumEntry(description="""
            The Sim's age.
            """, tunable_type=sim_info_types.Age, default=sim_info_types.Age.YOUNGADULT), value_type=Tunable(description="""
            The number of personality traits available to a Sim of the specified
            age.
            """, tunable_type=int, default=3), key_name='Age', value_name='Slot Number')
    PERSONALITY_TRAIT_TAG = TunableEnumEntry(description="""
        The tag that marks a trait as a personality trait.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,))
    DAY_NIGHT_TRACKING_BUFF_TAG = TunableEnumWithFilter(description="""
        The tag that marks buffs as opting in to Day Night Tracking on traits..
        """, tunable_type=tag.Tag, filter_prefixes=['buff'], default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,))
    INSTANCE_TUNABLES = {'trait_type': TunableEnumEntry(description="""
            The type of the trait.
            """, tunable_type=TraitType, default=TraitType.PERSONALITY, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'display_name': TunableLocalizedStringFactory(description="""
            The trait's display name. This string is provided with the owning
            Sim as its only token.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'display_name_gender_neutral': TunableLocalizedString(description="""
            The trait's gender-neutral display name. This string is not provided
            any tokens, and thus can't rely on context to properly form
            masculine and feminine forms.
            Currently only used by Clubs & Death reasons in Family Tree.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'trait_description': TunableLocalizedStringFactory(description="""
            The trait's description.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'trait_origin_description': TunableLocalizedString(description="""
            A description of how the Sim obtained this trait. Can be overloaded
            for other uses in certain cases:
            - When the trait type is AGENT this string is the name of the 
                agency's Trade type and will be provided with the owning sim 
                as its token.
            - When the trait type is HIDDEN and the trait is used by the CAS
                STORIES flow, this can be used as a secondary description in 
                the CAS Stories UI. If this trait is tagged as a CAREER CAS 
                stories trait, this description will be used to explain which 
                skills are also granted with this career.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'icon': TunableResourceKey(description="""
            The trait's icon.
            """, allow_none=True, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE), 'pie_menu_icon': TunableResourceKey(description="""
            The trait's pie menu icon.
            """, resource_types=CompoundTypes.IMAGE, default=None, allow_none=True, tuning_group=GroupNames.APPEARANCE), 'animation_overlays': TunableList(description="""
            A list of animation overlays to play on the Sim this trait is attached
            to. They are added when this trait is added, and removed when it is removed.
            """, tunable=AnimationOverlay.TunableFactory(), tuning_group=GroupNames.ANIMATION), 'listen_animation_overrides': OptionalTunable(description="""
            If enabled, this tunable will provide listen animation overrides 
            for this trait.
            """, tunable=TunableTuple(description="""
                Tunables that define which listen animation overrides should be
                applied.
                """, default_override=TunableAnimationReference(description="""
                    The default listen animation override.  This should only be
                    applied if the override map is not defined, or if the 
                    interaction in question is not in the override map.
                    """, callback=None), override_map=TunableMapping(description="""
                    A mapping of listen animation overrides to affordances.
                    """, key_type=TunableReference(description="""
                        The affordance that should have its listen animation overridden.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), value_type=TunableAnimationReference(description="""
                        The listen animation for this affordance.
                        """, callback=None))), tuning_group=GroupNames.ANIMATION), 'reactionlet_overrides': OptionalTunable(description="""
            If enabled, this tunable will provide reactionlet overrides for 
            this trait .
            """, tunable=TunableTuple(description="""
                Tunables that define which reactionlet overrides should be 
                applied.
                """, default_override=TunableAnimationSelector(description="""
                    The default reactionlet override.  This should only be 
                    applied if the override map is not defined, or if the 
                    interaction in question is not in the override map.
                    """, interaction_asm_type=InteractionAsmType.Reactionlet, override_animation_context=True, participant_enum_override=(ParticipantTypeReactionlet, ParticipantTypeReactionlet.Invalid)), override_map=TunableMapping(description="""
                    A mapping of reactionlet overrides to affordances.
                    """, key_type=TunableReference(description="""
                        The affordance that should have its reactionlet overridden.
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), value_type=TunableAnimationSelector(description="""
                        The reactionlet override for this affordance.
                        """, interaction_asm_type=InteractionAsmType.Reactionlet, override_animation_context=True, participant_enum_override=(ParticipantTypeReactionlet, ParticipantTypeReactionlet.Invalid)))), tuning_group=GroupNames.ANIMATION), 'trait_asm_overrides': TunableTuple(description="""
            Tunables that will specify if a Trait will add any parameters
            to the Sim and how it will affect their boundary conditions.
            """, param_type=OptionalTunable(description="""
                Define if this trait is parameterized as an on/off value or as
                part of an enumeration.
                """, tunable=Tunable(description="""
                    The name of the parameter enumeration. For example, if this
                    value is tailType, then the tailType actor parameter is set
                    to the value specified in param_value, for this Sim.
                    """, tunable_type=str, default=None), disabled_name='boolean', enabled_name='enum'), trait_asm_param=Tunable(description="""
                The ASM parameter for this trait. If unset, it will be auto-
                generated depending on the instance name (e.g. 'trait_Clumsy').
                """, tunable_type=str, default=None), consider_for_boundary_conditions=Tunable(description="""
                If enabled the trait_asm_param will be considered when a Sim
                is building the goals and validating against its boundary
                conditions.
                This should ONLY be enabled, if we need this parameter for
                cases like a posture transition, or boundary specific cases. 
                On regular cases like an animation outcome, this is not needed.
                i.e. Vampire trait has an isVampire parameter set to True, so
                when animatin out of the coffin it does different get in/out 
                animations.  When this is enabled, isVampire will be set to 
                False for every other Sim.
                """, tunable_type=bool, default=False), tuning_group=GroupNames.ANIMATION), 'ages': TunableSet(description="""
            The allowed ages for this trait. If no ages are specified, then all
            ages are considered valid.
            """, tunable=TunableEnumEntry(tunable_type=Age, default=None, export_modes=ExportModes.All), tuning_group=GroupNames.AVAILABILITY), 'genders': TunableSet(description="""
            The allowed genders for this trait. If no genders are specified,
            then all genders are considered valid.
            """, tunable=TunableEnumEntry(tunable_type=Gender, default=None, export_modes=ExportModes.All), tuning_group=GroupNames.AVAILABILITY), 'species': TunableSet(description="""
            The allowed species for this trait. If not species are specified,
            then all species are considered valid.
            """, tunable=TunableEnumEntry(tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,), export_modes=ExportModes.All), tuning_group=GroupNames.AVAILABILITY), 'occults': TunableSet(description="""
            The allowed occults for this trait. If no Occult is specified,
            then all Occults are valid.
            """, tunable=TunableEnumEntry(tunable_type=OccultType, default=None, export_modes=ExportModes.All), tuning_group=GroupNames.AVAILABILITY), 'conflicting_traits': TunableList(description="""
            Conflicting traits for this trait. If the Sim has any of the
            specified traits, then they are not allowed to be equipped with this
            one.
            
            e.g.
             Family Oriented conflicts with Hates Children, and vice-versa.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), export_modes=ExportModes.All, tuning_group=GroupNames.AVAILABILITY), 'is_npc_only': Tunable(description="""
            If checked, this trait will get removed from Sims that have a home
            when the zone is loaded or whenever they switch to a household that
            has a home zone.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.AVAILABILITY), 'entitlement': OptionalTunable(description="""
            If enabled, this trait is locked by an entitlement. Otherwise,
            this trait is available to all players.
            """, tunable=TunableEntitlement(description="""
                Entitlement required to get this trait.
                """), tuning_group=GroupNames.AVAILABILITY), 'cas_allowed_pack': TunableEnumEntry(description="""
            Will only be allowed for the specified pack,
            """, tunable_type=Pack, default=Pack.BASE_GAME, export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'cas_selected_icon': TunableResourceKey(description="""
            Icon to be displayed in CAS when this trait has already been applied
            to a Sim.
            Currently used by Walk Styles.
            """, resource_types=CompoundTypes.IMAGE, default=None, allow_none=True, export_modes=(ExportModes.ClientBinary,), tuning_group=GroupNames.CAS), 'cas_idle_asm_key': TunableInteractionAsmResourceKey(description="""
            The ASM to use for the CAS idle.
            """, default=None, allow_none=True, category='asm', export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'cas_idle_asm_state': Tunable(description="""
            The state to play for the CAS idle.
            """, tunable_type=str, default=None, source_location='cas_idle_asm_key', source_query=SourceQueries.ASMState, export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'cas_trait_asm_param': Tunable(description="""
            The ASM parameter for this trait for use with CAS ASM state machine,
            driven by selection of this Trait, i.e. when a player selects the a
            romantic trait, the Flirty ASM is given to the state machine to
            play. The name tuned here must match the animation state name
            parameter expected in Swing.
            """, tunable_type=str, default=None, export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'thumbnail_type_asm_param': Tunable(description="""
            If enabled the ASM param \"ThumbnailType\" will be given the same value as trait_asm_param
            """, tunable_type=str, default='', allow_empty=True, export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.CAS), 'cas_trait_vfx': Tunable(description="""
            The VFX File Name of the effect that we want to play when the trait is selected.
            i.e. Death By Electricity Trait -> ghost_death_by_electricity
            """, tunable_type=str, default='', allow_empty=True, export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'cas_trait_hidden': Tunable(description="""
            If unchecked, trait is hidden upon entering CAS. If checked, 
            trait will appear as normal within CAS.

            Current Usage: Hiding temporary ghost types within CAS
            """, tunable_type=bool, default=False, export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'tags': TunableList(description="""
            The associated categories of the trait. Need to distinguish among
            'Personality Traits', 'Achievement Traits' and 'Walkstyle
            Traits'.
            """, tunable=TunableEnumEntry(tunable_type=tag.Tag, default=tag.Tag.INVALID), export_modes=ExportModes.All, tuning_group=GroupNames.CAS), 'sim_info_fixup_actions': TunableList(description="""
            A list of fixup actions which will be performed on a sim_info with
            this trait when it is loaded.
            """, tunable=TunableVariant(career_fixup_action=_SimInfoCareerFixupAction.TunableFactory(description="""
                    A fix up action to set a career with a specific level.
                    """), skill_fixup_action=_SimInfoSkillFixupAction.TunableFactory(description="""
                    A fix up action to set a skill with a specific level.
                    """), unlock_fixup_action=_SimInfoUnlockFixupAction.TunableFactory(description="""
                    A fix up action to unlock certain things for a Sim
                    """), perk_fixup_action=_SimInfoPerkFixupAction.TunableFactory(description="""
                    A fix up action to grant perks to a Sim. It checks perk required
                    unlock tuning and unlocks prerequisite perks first.
                    """), default='career_fixup_action'), tuning_group=GroupNames.CAS), 'sim_info_fixup_actions_timing': TunableEnumEntry(description="""
            This is DEPRECATED, don't tune this field. We usually don't do trait-based
            fixup unless it's related to CAS stories. We keep this field only for legacy
            support reason.
            
            This is mostly to optimize performance when applying fix-ups to
            a Sim.  We ideally would not like to spend time scanning every Sim 
            on every load to see if they need fixups.  Please be sure you 
            consult a GPE whenever you are creating fixup tuning.
            """, tunable_type=SimInfoFixupActionTiming, default=SimInfoFixupActionTiming.ON_FIRST_SIMINFO_LOAD, tuning_group=GroupNames.DEPRECATED, deprecated=True), 'teleport_style_interaction_to_inject': TunableReference(description="""
             When this trait is added to a Sim, if a teleport style interaction
             is specified, any time another interaction runs, we may run this
             teleport style interaction to shorten or replace the route to the 
             target.
             """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('TeleportStyleSuperInteraction',), allow_none=True, tuning_group=GroupNames.SPECIAL_CASES), 'interactions': OptionalTunable(description="""
            Mixer interactions that are available to Sims equipped with this
            trait.
            """, tunable=ContentSet.TunableFactory(locked_args={'phase_affordances': frozendict(), 'phase_tuning': None})), 'buffs_add_on_spawn_only': Tunable(description="""
            If unchecked, buffs are added to the Sim as soon as this trait is
            added. If checked, buffs will be added only when the Sim is
            instantiated and removed when the Sim uninstantiates.
            
            General guidelines: If the buffs only matter to Sims, for example
            buffs that alter autonomy behavior or walkstyle, this should be
            checked.
            """, tunable_type=bool, default=True), 'always_on_buffs': TunableList(description="""
            Buffs that should always remain on the Sim when this trait is on the Sim.
            Buffs tuned in this list are unaffected by the \"Add On Spawn Only\" toggle
            and will not be removed when the Sim travels.
            """, tunable=TunableBuffReference(pack_safe=True), unique_entries=True), 'buffs': TunableList(description="""
            Buffs that should be added to the Sim whenever this trait is
            equipped.
            """, tunable=TunableBuffReference(pack_safe=True), unique_entries=True), 'buffs_proximity': TunableList(description="""
            Proximity buffs that are active when this trait is equipped.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF))), 'buff_replacements': TunableMapping(description="""
            A mapping of buff replacement. If Sim has this trait on, whenever he
            get the buff tuned in the key of the mapping, it will get replaced
            by the value of the mapping.
            """, key_type=TunableReference(description="""
                Buff that will get replaced to apply on Sim by this trait.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), reload_dependent=True, pack_safe=True), value_type=TunableTuple(description="""
                Data specific to this buff replacement.
                """, buff_type=TunableReference(description="""
                    Buff used to replace the buff tuned as key.
                    """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), reload_dependent=True, pack_safe=True), buff_reason=OptionalTunable(description="""
                    If enabled, override the buff reason.
                    """, tunable=TunableLocalizedString(description="""
                        The overridden buff reason.
                        """)), buff_replacement_priority=TunableEnumEntry(description="""
                    The priority of this buff replacement, relative to other
                    replacements. Tune this to be a higher value if you want
                    this replacement to take precedence.
                    
                    e.g.
                     (NORMAL) trait_HatesChildren (buff_FirstTrimester -> 
                                                   buff_FirstTrimester_HatesChildren)
                     (HIGH)   trait_Male (buff_FirstTrimester -> 
                                          buff_FirstTrimester_Male)
                                          
                     In this case, both traits have overrides on the pregnancy
                     buffs. However, we don't want males impregnated by aliens
                     that happen to hate children to lose their alien-specific
                     buffs. Therefore we tune the male replacement at a higher
                     priority.
                    """, tunable_type=TraitBuffReplacementPriority, default=TraitBuffReplacementPriority.NORMAL))), 'excluded_mood_types': TunableList(TunableReference(description="""
            List of moods that are prevented by having this trait.
            """, manager=services.get_instance_manager(sims4.resources.Types.MOOD))), 'outfit_replacements': TunableMapping(description="""
            A mapping of outfit replacements. If the Sim has this trait, outfit
            change requests are intercepted to produce the tuned result. If
            multiple traits with outfit replacements exist, the behavior is
            undefined.
            
            Tuning 'Invalid' as a key acts as a fallback and applies to all
            reasons.
            
            Tuning 'Invalid' as a value keeps a Sim in their current outfit.
            """, key_type=TunableEnumEntry(tunable_type=OutfitChangeReason, default=OutfitChangeReason.Invalid), value_type=TunableEnumEntry(tunable_type=OutfitChangeReason, default=OutfitChangeReason.Invalid)), 'disable_aging': OptionalTunable(description="""
            If enabled, aging out of specific ages can be disabled.
            """, tunable=TunableTuple(description="""
                The tuning that disables aging out of specific age groups.
                """, allowed_ages=TunableSet(description="""
                    A list of ages that the Sim CAN age out of. If an age is in
                    this list then the Sim is allowed to age out of it. If an
                    age is not in this list than a Sim is not allowed to age out
                    of it. For example, if the list only contains Child and
                    Teen, then a Child Sim would be able to age up to Teen and
                    a Teen Sim would be able to age up to Young Adult. But, a
                    Young Adult, Adult, or Elder Sim would not be able to age
                    up.
                    """, tunable=TunableEnumEntry(Age, default=Age.ADULT)), tooltip=OptionalTunable(description="""
                    When enabled, this tooltip will be displayed in the aging
                    progress bar when aging is disabled because of the trait.
                    """, tunable=TunableLocalizedStringFactory(description="""
                        The string that displays in the aging UI when aging up
                        is disabled due to the trait.
                        """))), tuning_group=GroupNames.SPECIAL_CASES), 'can_die': Tunable(description="""
            When set, Sims with this trait are allowed to die. When unset, Sims
            are prevented from dying.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), 'culling_behavior': TunableVariant(description="""
            The culling behavior of a Sim with this trait.
            """, default_behavior=CullingBehaviorDefault.TunableFactory(), immune_to_culling=CullingBehaviorImmune.TunableFactory(), importance_as_npc_score=CullingBehaviorImportanceAsNpc.TunableFactory(), default='default_behavior', tuning_group=GroupNames.SPECIAL_CASES), 'always_send_test_event_on_add': Tunable(description="""
            If checked, will send out a test event when added to a trait
            tracker even if the receiving sim is hidden or not instanced.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'voice_effect': OptionalTunable(description="""
            The voice effect of a Sim with this trait. This is prioritized
            against other traits with voice effects.
            
            The Sim may only have one voice effect at a time.
            """, tunable=VoiceEffectRequest.TunableFactory()), 'plumbbob_override': OptionalTunable(description="""
            If enabled, allows a new plumbbob model to be used when a Sim has
            this occult type.
            """, tunable=PlumbbobOverrideRequest.TunableFactory()), 'vfx_mask': OptionalTunable(description="""
            If enabled when this trait is added the masks will be applied to
            the Sim affecting the visibility of specific VFX.
            Example: TRAIT_CHILDREN will provide a mask MASK_CHILDREN which 
            the monster battle object will only display VFX for any Sim 
            using that mask.
            """, tunable=TunableEnumFlags(description="""
                Mask that will be added to the Sim's mask when the trait is
                added.
                """, enum_type=VFXMask), enabled_name='apply_vfx_mask', disabled_name='no_vfx_mask'), 'exclude_vfx_mask': OptionalTunable(description="""
            If enabled, when this trait is added to a Sim, the mask will be 
            applied, making VFX invisible that are also tagged with this flag.
            """, tunable=TunableEnumFlags(description="""
                The Exclude VFX Mask that will be applied.
                """, enum_type=ExcludeVFXMask), enabled_name='apply_exclude_vfx_mask', disabled_name='no_exclude_vfx_mask'), 'day_night_tracking': OptionalTunable(description="""
            If enabled, allows this trait to track various aspects of day and
            night via buffs on the owning Sim.
            
            For example, if this is enabled and the Sunlight Buff is tuned with
            buffs, the Sim will get the buffs added every time they're in
            sunlight and removed when they're no longer in sunlight.
            """, tunable=DayNightTracking.TunableFactory()), 'persistable': Tunable(description="""
            If checked then this trait will be saved onto the sim.  If
            unchecked then the trait will not be saved.
            Example unchecking:
            Traits that are applied for the sim being in the region.
            """, tunable_type=bool, default=True), 'initial_commodities': TunableSet(description="""
            A list of commodities that will be added to a sim on load, if the
            sim has this trait. Visible commodities are displayed in the motive
            panel. Use Initial Non Motive Commodities to add a visible commodity
            that isn't displayed in the motive panel.
            
            If a given commodity is also blacklisted by another trait that the
            sim also has, it will NOT be added.
            
            Example:
            Adult Age Trait adds Hunger.
            Vampire Trait blacklists Hunger.
            Hunger will not be added.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True)), 'conditional_commodities': TunableList(description="""
            List of commodities that are conditionally added to a sim, if the
            sim has this trait.  
            
            If a given commodity is also blacklisted by another trait that the
            sim also has, it will NOT be added.
            
            There are no test event listeners on these conditional commodities, instead, the
            evaluation of the tests will run on load and when a trait with conditional commodities
            is added/removed. 
            """, tunable=TunableTuple(description="""
                Tuple of the commodity and its corresponding test set. 
                """, commodity=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True), tests=TunableTestSet(description="""
                    Tests that must pass to add the commodity. 
                    """), delay=Tunable(description="""
                    If checked then this commodity will not be tested for addition until after all sims and households 
                    have been loaded.  This may be needed for some tests such as Region which is set after traits have
                    been loaded.  Use cautiously, as other stuff being loaded won't be able to successfully test against
                    this commodity (or anything added by this commodity) during the load process.
                    
                    Note: Testing against other loaded traits themselves does NOT need delay checked.  Testing against 
                    buffs or commodities (or stuff added by same) added by traits WILL need delay checked.  Testing
                    against other delayed conditional commodities (or stuff added by same) is \"Don't do that\".  Test 
                    against the trait and what the conditional commodities/stuff added by them test for if needed.
                    """, tunable_type=bool, default=False))), 'initial_commodities_blacklist': TunableSet(description="""
            A list of commodities that will be prevented from being
            added to a sim that has this trait.
            
            This always takes priority over any commodities listed in any
            trait's Initial Commodities and Initial Non Motive Commodities.
            
            Example:
            Adult Age Trait adds Hunger.
            Vampire Trait blacklists Hunger.
            Hunger will not be added.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True)), 'initial_non_motive_commodities': TunableSet(description="""
            A list of commodities that will be added to a sim on load, if the
            sim has this trait. Visible commodities are provided to the UI, but
            won't appear in the motive panel. These commodities are expected
            to have custom UI added.
            
            If a given commodity is also blacklisted by another trait that the
            sim also has, it will NOT be added.
            
            Example:
            Adult Age Trait adds Hunger.
            Vampire Trait blacklists Hunger.
            Hunger will not be added.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True)), 'ui_commodity_sort_override': OptionalTunable(description="""
            Optional list of commodities to override the default UI sort order.
            """, tunable=TunableList(description="""
                The position of the commodity in this list represents the sort order.
                Add all possible combination of traits in the list.
                If we have two traits which have sort override, we will implement
                a priority system to determine which determines which trait sort
                order to use.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)))), 'ui_category': OptionalTunable(description="""
            If enabled then this trait will be displayed in a specific category
            within the relationship panel/Sim Profile if this trait would be displayed
            within that panel.
            """, tunable=TunableEnumEntry(description="""
                The UI trait category that we use to categorize this trait
                within the relationship panel/Sim Profile.
                """, tunable_type=TraitUICategory, default=TraitUICategory.PERSONALITY), export_modes=ExportModes.All, enabled_name='ui_trait_category_tag'), 'loot_on_trait_add': OptionalTunable(description="""
            If tuned, this list of loots will be applied when trait is added in game.
            """, tunable=TunableList(description="""
                List of loot to apply on the sim when this trait is added not
                through CAS.
                """, tunable=TunableReference(description="""
                    Loot to apply.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))), 'loot_on_trait_remove': OptionalTunable(description="""
            If tuned, this list of loots will be applied when trait is removed in game.
            """, tunable=TunableList(description="""
                List of loot to apply on the sim when this trait is removed not
                through CAS.
                """, tunable=TunableReference(description="""
                    Loot to apply.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True))), 'npc_leave_lot_interactions': OptionalTunable(description="""
            If enabled, allows tuning a set of Leave Lot and Leave Lot Must Run
            interactions that this trait provides. NPC Sims with this trait will
            use these interactions to leave the lot instead of the defaults.
            """, tunable=TunableTuple(description="""
                Leave Lot Now and Leave Lot Now Must Run interactions.
                """, leave_lot_now_interactions=TunableSet(TunableReference(description="""
                    If tuned, the Sim will consider these interaction when trying to run
                    any \"leave lot\" situation.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), allow_none=False, pack_safe=True)), leave_lot_now_must_run_interactions=TunableSet(TunableReference(description="""
                    If tuned, the Sim will consider these interaction when trying to run
                    any \"leave lot must run\" situation.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), allow_none=False, pack_safe=True)))), 'hide_relationships': Tunable(description="""
            If checked, then any relationships with a Sim who has this trait
            will not be displayed in the UI. This is done by keeping the
            relationship from having any tracks to actually track which keeps
            it out of the UI.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.RELATIONSHIP), 'whim_set': OptionalTunable(description="""
            If enabled then this trait will offer a whim set to the Sim when it
            is active.
            """, tunable=TunableReference(description="""
                A whim set that is active when this trait is active.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions=('ObjectivelessWhimSet',))), 'allow_from_gallery': Tunable(description="""
            If checked, then this trait is allowed to be transferred over from
            Sims downloaded from the gallery.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.SPECIAL_CASES), 'remove_on_death': Tunable(description="""
            If checked, when a Sim dies this trait will be removed.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'build_buy_purchase_tracking': OptionalTunable(description="""
            If enabled, allows this trait to track various build-buy purchases
            via event listening in the trait tracker.
            """, tunable=TunableList(description="""
                Loots to apply to the hamper when clothing pile is being put.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))), 'event_test_based_loots': TunableList(description="""
            A list of tests that are connected to events and loots to play
            when those tests pass.  These will only be tested for non-NPC
            Sims.
            """, tunable=TunableTuple(test=CommonEventTestVariant(description="""
                    A test event that is linked to giving the loot.
                    """), loot=TunableReference(description="""
                    The loot to apply when the events pass.
                    """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))), 'restricted_ingredients': TunableList(description="""
            A list of food ingredients that sims with this trait will have 
            negative effects to when eaten.
            """, tunable=TunableEnumEntry(description="""
                A food ingredient that sims with this trait will have negative
                effects to when eaten.
                """, tunable_type=FoodRestrictionUtils.FoodRestrictionEnum, default=FoodRestrictionUtils.FoodRestrictionEnum.INVALID, invalid_enums=(FoodRestrictionUtils.FoodRestrictionEnum.INVALID,))), 'bb_filter_tags': tag.TunableTags(description="""
            If this trait is used to filter the BB catalog, these tags will be
            used to apply the filter.
            """, export_modes=ExportModes.ClientBinary), 'bb_filter_styles': TunableList(description="""
            If this trait is used to filter the BB catalog, these styles will be
            applied to the filter.
            """, tunable=TunableStyle(description="""
                The style to use as a filter.
                """), allow_none=True, export_modes=ExportModes.ClientBinary), 'disallow_from_decorator_gigs': Tunable(description="""
            If checked, disallow using this trait in decorator gigs.
            """, tunable_type=bool, default=False), 'refresh_sim_thumbnail': Tunable(description="""
            If checked, refresh the sim thumbnail when a new trait is added or removed.
            """, tunable_type=bool, default=False, export_modes=ExportModes.All), 'reincarnation_carry_over_traits': OptionalTunable(description="""
            If enabled, sim's who are reincarnated will have these traits added to them.
            """, tunable=TunableList(tunable=TunableReference(description="""
                Trait that will be added to reincarnated sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True))), 'display_overrides': TunableList(description="""
            This provides appearance overrides to traits based on other
            details of a sim such as Age, Occult, or Traits. Appearance
            overrides are applied in CAS and regular Gameplay. They are
            not applied in other contexts such as the website. 
            Note: an Icon is required for applying the override.
            """, tunable=TraitAppearanceOverrideTuple(), export_modes=ExportModes.All, tuning_group=GroupNames.APPEARANCE)}
    _asm_param_name = None
    default_trait_params = set()
    trait_statistic = None

    def __init__(self, init_blueprint_func=None):
        if init_blueprint_func is not None:
            init_blueprint_func(self)

    def __repr__(self):
        return '<Trait:({})>'.format(self.__name__)

    def __str__(self):
        return '{}'.format(self.__name__)

    @blueprintmethod
    def _tuning_loaded_callback(self):
        self._asm_param_name = self.trait_asm_overrides.trait_asm_param
        if self._asm_param_name is None:
            self._asm_param_name = self.__name__
        if self.trait_asm_overrides.trait_asm_param is not None and self.trait_asm_overrides.consider_for_boundary_conditions:
            self.default_trait_params.add(self.trait_asm_overrides.trait_asm_param)
        for (buff, replacement_buff) in self.buff_replacements.items():
            if buff.trait_replacement_buffs is None:
                buff.trait_replacement_buffs = {}
            buff.trait_replacement_buffs[self] = replacement_buff
        for mood in self.excluded_mood_types:
            if mood.excluding_traits is None:
                mood.excluding_traits = []
            mood.excluding_traits.append(self)

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        if self.display_name:
            if not self.display_name_gender_neutral.hash:
                logger.error('Trait {} specifies a display name. It must also specify a gender-neutral display name. These must use different string keys.', self, owner='BadTuning')
            if self.display_name._string_id == self.display_name_gender_neutral.hash:
                logger.error('Trait {} has the same string tuned for its display name and its gender-neutral display name. These must be different strings for localization.', self, owner='BadTuning')
        if self.day_night_tracking is not None:
            if not self.day_night_tracking.sunlight_buffs and not (not self.day_night_tracking.shade_buffs and not (not self.day_night_tracking.day_buffs and not self.day_night_tracking.night_buffs)):
                logger.error('Trait {} has Day Night Tracking enabled but no buffs are tuned. Either tune buffs or disable the tracking.', self, owner='BadTuning')
            else:
                tracking_buff_tag = Trait.DAY_NIGHT_TRACKING_BUFF_TAG
                if any(buff for buff in self.day_night_tracking.sunlight_buffs if not buff.buff_type.has_tag(tracking_buff_tag)) or (any(buff for buff in self.day_night_tracking.shade_buffs if not buff.buff_type.has_tag(tracking_buff_tag)) or any(buff for buff in self.day_night_tracking.day_buffs if not buff.buff_type.has_tag(tracking_buff_tag))) or any(buff for buff in self.day_night_tracking.night_buffs if not buff.buff_type.has_tag(tracking_buff_tag)):
                    logger.error("""Trait {} has Day Night tracking with an invalid
                    buff. All buffs must be tagged with {} in order to be
                    used as part of Day Night Tracking. Add these buffs with the
                    understanding that, regardless of what system added them, they
                    will always be on the Sim when the condition is met (i.e.
                    Sunlight Buffs always added with sunlight is out) and they will
                    always be removed when the condition is not met. Even if another
                    system adds the buff, they will be removed if this trait is
                    tuned to do that.
                    """, self, tracking_buff_tag)
        for buff_reference in self.buffs:
            if buff_reference.buff_type.broadcaster is not None:
                logger.error('Trait {} has a buff {} with a broadcaster tuned that will never be removed. This is a potential performance hit, and a GPE should decide whether this is the best place for such.', self, buff_reference, owner='rmccord')
        for commodity in self.initial_commodities:
            if not commodity.persisted_tuning:
                logger.error('Trait {} has an initial commodity {} that does not have persisted tuning.', self, commodity)
        for commodity_info in self.conditional_commodities:
            if not commodity_info.commodity.persisted_tuning:
                logger.error('Trait {} has a conditional initial commodity {} that does not have persisted tuning.', self, commodity_info.commodity)
            if len(commodity_info.tests) == 0:
                logger.error('Trait {} has a conditional initial commodity {} that does not have any tests.', self, commodity_info.commodity)
        for commodity in self.initial_non_motive_commodities:
            if not commodity.persisted_tuning:
                logger.error('Trait {} has an initial non-motive commodity {} that does not have persisted tuning.', self, commodity)
            if commodity in self.initial_commodities:
                logger.error('Trait {} has an initial commodity {} that is also in non-motive commodities.', self, commodity)
        if self.is_preference_trait:
            if self.trait_type not in PreferenceTypes:
                logger.error('Trait {} is a preference but has invalid trait type {}', self, self.trait_type)
        elif self.trait_type in PreferenceTypes:
            logger.error('Trait {} is NOT a preference but has a preference trait type {}', self, self.trait_type)

    @constproperty
    def is_gameplay_object_preference_trait():
        return False

    @constproperty
    def is_preference_trait():
        return False

    @constproperty
    def is_attraction_trait():
        return False

    @blueprintproperty
    def is_object_preference(self):
        return False

    @blueprintmethod
    def is_preference_subject(self, subject):
        return False

    @blueprintmethod
    def is_preference_subject_in_subject_set(self, subject_set):
        return False

    @blueprintproperty
    def is_personality_trait(self):
        return self.trait_type == TraitType.PERSONALITY

    @blueprintproperty
    def is_aspiration_trait(self):
        return self.trait_type == TraitType.ASPIRATION

    @blueprintproperty
    def is_gender_option_trait(self):
        return self.trait_type == TraitType.GENDER_OPTIONS

    @blueprintproperty
    def is_ghost_trait(self):
        return self.trait_type == TraitType.GHOST

    @blueprintproperty
    def is_robot_trait(self):
        return self.trait_type == TraitType.ROBOT

    @blueprintmethod
    def is_valid_trait(self, sim_info_data):
        if self.ages and sim_info_data.age not in self.ages:
            return False
        if self.genders and sim_info_data.gender not in self.genders:
            return False
        elif self.species and sim_info_data.species not in self.species:
            return False
        return True

    @blueprintmethod
    def get_invalid_reincarnation_pass_over_trait_reason(self, sim_info:'SimInfo') -> 'int':
        if not self.is_valid_trait(sim_info):
            return InvalidReincarnationPassOverTraitReason.INVALID
        for equipped_trait in sim_info.get_traits():
            if equipped_trait.guid64 == self.guid64:
                return InvalidReincarnationPassOverTraitReason.EXIST
            if equipped_trait.is_conflicting(self):
                return InvalidReincarnationPassOverTraitReason.CONFLICT

    @blueprintmethod
    def should_apply_fixup_actions(self, fixup_source):
        if self.sim_info_fixup_actions and self.sim_info_fixup_actions_timing == fixup_source:
            if fixup_source != SimInfoFixupActionTiming.ON_FIRST_SIMINFO_LOAD:
                logger.warn('Trait {} has fixup actions not from CAS flow.This should only happen to old saves before EP08', self, owner='yozhang')
            return True
        return False

    @blueprintmethod
    def apply_fixup_actions(self, sim_info):
        for fixup_action in self.sim_info_fixup_actions:
            fixup_action(sim_info)

    @blueprintmethod
    def can_age_up(self, current_age):
        if not self.disable_aging:
            return True
        return current_age in self.disable_aging.allowed_ages

    @blueprintmethod
    def is_conflicting(self, trait):
        if trait is None:
            return False
        if self.conflicting_traits and trait in self.conflicting_traits:
            return True
        elif trait.conflicting_traits and self in trait.conflicting_traits:
            return True
        return False

    @blueprintmethod
    def get_outfit_change_reason(self, outfit_change_reason):
        replaced_reason = self.outfit_replacements.get(outfit_change_reason if outfit_change_reason is not None else OutfitChangeReason.Invalid)
        if replaced_reason is not None:
            return replaced_reason
        elif outfit_change_reason is not None:
            replaced_reason = self.outfit_replacements.get(OutfitChangeReason.Invalid)
            if replaced_reason is not None:
                return replaced_reason
        return outfit_change_reason

    @blueprintmethod
    def get_teleport_style_interaction_to_inject(self):
        return self.teleport_style_interaction_to_inject

    @blueprintmethod
    def get_all_initial_commodities(self) -> 'Set[Commodity]':
        return self.initial_commodities | self.initial_non_motive_commodities

    @blueprintmethod
    def get_non_blacklisted_initial_commodities(self) -> 'Set[Commodity]':
        return (self.initial_commodities | self.initial_non_motive_commodities) - self.initial_commodities_blacklist

    @blueprintmethod
    def modifies_initial_commodities(self) -> 'bool':
        return self.initial_commodities or (self.initial_commodities_blacklist or self.initial_non_motive_commodities)

    @blueprintmethod
    def register_tuned_animation(self, *_, **__):
        pass

    @blueprintmethod
    def has_any_tag(self, tags:'tag.TunableTags') -> 'bool':
        if not (self.tags and tags):
            return False
        return any(tag in self.tags for tag in tags)

    @blueprintmethod
    def get_display_override_for_sim_info(self, sim_info:'Optional[SimInfo]') -> 'Optional[TraitAppearanceOverrideTuple]':
        if sim_info and self.display_overrides:
            for override in self.display_overrides:
                if all([criteria.test_sim_info(sim_info) for criteria in override.match_all]):
                    return override

    @blueprintmethod
    def get_pie_menu_icon_for_sim_info(self, sim_info:'Optional[SimInfo]') -> 'sims4.resources.Key':
        override = self.get_display_override_for_sim_info(sim_info)
        if override and override.pie_menu_icon:
            return override.pie_menu_icon
        return self.pie_menu_icon

