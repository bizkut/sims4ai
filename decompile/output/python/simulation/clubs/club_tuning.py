# Decompiled with unpyc3
from __future__ import annotations
from relationships.global_relationship_tuning import RelationshipGlobalTuning
from relationships.relationship_bit import RelationshipBit
from typing import TYPE_CHECKING
from ui import ui_tuning
from world.region import RegionType, Region
if TYPE_CHECKING:
    from typing import *
    from protocolbuffers.Clubs_pb2 import ClubCriteriaInfo, ClubCriteria
    from sims4.tuning.instances import HashedTunedInstanceMetaclass
    from protocolbuffers import Clubs_pb2
import random
import weakref
from broadcasters.broadcaster import Broadcaster
from broadcasters.broadcaster_effect import BroadcasterEffectLoot
from broadcasters.broadcaster_utils import BroadcasterClockType
from bucks.bucks_enums import BucksType
from buffs.tunable import TunableBuffReference, TunablePackSafeBuffReference
from clubs import UnavailableClubCriteriaError
from clubs.club_enums import ClubRuleEncouragementStatus, ClubHangoutSetting, ClubOutfitSetting
from clubs.club_sim_picker_dialog import UiClubSimPicker
from custom_schedules.custom_schedule_tuning import CustomScheduleTuning
from distributor.ops import SendClubMembershipCriteriaValidation
from distributor.rollback import ProtocolBufferRollback
from distributor.system import Distributor
from event_testing.results import TestResult
from fame.fame_tuning import FameTunables
from filters.tunable import TraitFilterTerm, AgeVariationFilterTerm, RankedStatisticFilterTerm, SkillFilterTerm, GenderFilterTerm, LivesInRegion, SpeciesFilterTerm, BaseFilterTerm, CareerFilterTerm, GenderPreferenceFilterTerm, RelationshipBitFilterTerm
from interactions import ParticipantType
from interactions.base.super_interaction import SuperInteraction
from interactions.social.social_mixer_interaction import SocialMixerInteraction
from interactions.social.social_super_interaction import SocialSuperInteraction
from interactions.utils.tunable_icon import TunableIcon, TunableIconAllPacks
from objects.terrain import TravelSuperInteraction
from scheduler import WeeklySchedule
from server.pick_info import PickType
from sims.aging.aging_tuning import AgingTuning
from sims.sim_info import SimInfo
from sims.sim_info_types import Age, Gender, GenderAttractionPreference, Species
from sims4.common import Pack, is_available_pack, get_available_packs
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactoryVariant
from sims4.tuning.dynamic_enum import DynamicEnumLocked
from sims4.tuning.instances import TunedInstanceMetaclass, lock_instance_tunables
from sims4.tuning.tunable import Tunable, TunableRange, TunableSet, TunableReference, TunableMapping, TunableEnumEntry, TunableTuple, TunableInterval, HasTunableFactory, AutoFactoryInit, TunableEnumSet, TunableVariant, OptionalTunable, TunablePackSafeReference, TunablePackSafeResourceKey, TunableSimMinute, TunableList, HasTunableSingletonFactory, TunableLotDescription
from sims4.tuning.tunable_base import GroupNames, ExportModes
from sims4.utils import flexmethod
from singletons import DEFAULT
from snippets import TunableAffordanceListReference
from tag import Tag, TunableTags
from ui.ui_dialog import UiDialogOkCancel, UiDialogOk
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
from world import get_lot_id_from_instance_id
import bucks
import enum
import event_testing
import services
import sims4.log
import snippets
logger = sims4.log.Logger('Clubs', default_owner='tastle')
CRITERIA_CLUB_MEMBERS = 'club_members'
CRITERIA_NON_MEMBERS = 'non_members'
MAX_CLUB_RULES = 10
MAX_MEMBERSHIP_CRITERIA = 5

class ClubInteractionGroupCategory(enum.Int):
    OTHER = 0
    SOCIAL = 1
    SKILL = 2
    OBJECT = 3
    ART_AND_MUSIC = 4
    FOOD_AND_DRINK = 5
    FUN_AND_GAMES = 6
    HOBBIES = 7
    HOME_ACTIVITIES = 8
    KID_ACTIVITIES = 9
    MISCHIEF_AND_MAYHEM = 10
    OUTDOOR = 11

class HouseholdValueCategory(enum.Int):
    POOR = 0
    AVERAGE = 1
    RICH = 2

class MaritalStatus(enum.Int):
    MARRIED = 0
    UNMARRIED = 1

class RelationshipStatus(enum.Int):
    SINGLE = 0
    IN_A_RELATIONSHIP = 1
    MARRIED = 2

class FameRank(DynamicEnumLocked):
    FAME_RANK_1 = 1
    FAME_RANK_2 = 2
    FAME_RANK_3 = 3
    FAME_RANK_4 = 4
    FAME_RANK_5 = 5

class CareSimType(enum.Int):
    INFANT = 0
    TODDLER = 1
    CHILD = 2
    CAT = 3
    DOG = 4
    HORSE = 5

class ClubCriteriaCategory(enum.Int, export=False):
    SKILL = 0
    TRAIT = 1
    RELATIONSHIP = 2
    CAREER = 3
    HOUSEHOLD_VALUE = 4
    AGE = 5
    CLUB_MEMBERSHIP = 6
    FAME_RANK = 7
    CARE_SIM_TYPE_SUPERVISED = 8
    OCCULT = 9
    GENDER = 10
    REGION = 11
    ROMANTIC_ATTRACTION = 12
    RELATIONSHIP_STATUS = 13

class ClubInteractionMixin:

    def __init__(self, *args, associated_club=None, **kwargs):
        super().__init__(*args, associated_club=associated_club, **kwargs)
        self.associated_club = associated_club

    @flexmethod
    def test(cls, inst, associated_club=DEFAULT, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        club_service = services.get_club_service()
        if club_service is None:
            return TestResult(False, 'There is no Club Service')
        associated_club = getattr(inst, 'associated_club', None) if associated_club is DEFAULT else associated_club
        if associated_club is None:
            return TestResult(False, 'No associated Club provided')
        if club_service.get_club_by_id(associated_club.club_id) is None:
            return TestResult(False, '{} has been deleted', associated_club)
        return super(__class__, inst_or_cls).test(associated_club=associated_club, **kwargs)

    @flexmethod
    def get_participants(cls, inst, participant_type:'ParticipantType', sim=DEFAULT, target=DEFAULT, **interaction_parameters) -> 'tuple':
        inst_or_cls = inst if inst is not None else cls
        result = super(__class__, inst_or_cls).get_participants(participant_type, sim=sim, target=target, **interaction_parameters)
        result = set(result)
        if participant_type & ParticipantType.AssociatedClub and inst is not None:
            result.add(inst.associated_club)
        if participant_type & ParticipantType.AssociatedClubMembers and inst is not None:
            result.update(inst.associated_club.members)
        if participant_type & ParticipantType.AssociatedClubLeader and inst is not None:
            result.add(inst.associated_club.leader)
        if participant_type & ParticipantType.AssociatedClubGatheringMembers and inst is not None:
            club_service = services.get_club_service()
            if club_service is not None:
                gathering = club_service.clubs_to_gatherings_map.get(inst.associated_club)
                if gathering is not None:
                    result.update(gathering.all_sims_in_situation_gen())
        return tuple(result)

class ClubSuperInteraction(ClubInteractionMixin, SuperInteraction):
    ASSOCIATED_PICK_TYPE = PickType.PICK_SIM

lock_instance_tunables(ClubSuperInteraction, _saveable=None)

class ClubSocialSuperInteraction(ClubSuperInteraction, SocialSuperInteraction):

    def get_source_social_kwargs(self):
        kwargs = super().get_source_social_kwargs()
        kwargs['associated_club'] = self.associated_club
        return kwargs

class ClubTravelHereWithGatheringSuperInteraction(ClubSuperInteraction, TravelSuperInteraction):
    ASSOCIATED_PICK_TYPE = PickType.PICK_TERRAIN

    @classmethod
    def _test(cls, target, context, **kwargs):
        return cls.travel_pick_info_test(target, context, **kwargs)

    def _run_interaction_gen(self, timeline):
        to_zone_id = self.context.pick.get_zone_id_from_pick_location()
        if to_zone_id is None:
            logger.error('Could not resolve lot id: {} into a valid zone id when traveling to adjacent lot.', self.context.pick.lot_id, owner='rmccord')
            yield
        if services.get_persistence_service().is_save_locked():
            yield
        club_service = services.get_club_service()
        situation_manager = services.get_zone_situation_manager()
        gathering = club_service.clubs_to_gatherings_map.get(self.associated_club)
        if gathering is not None:
            situation_manager.travel_existing_situation(gathering, to_zone_id)
            gathering._self_destruct()

class ClubSocialMixerInteraction(ClubInteractionMixin, SocialMixerInteraction):
    ASSOCIATED_PICK_TYPE = PickType.PICK_SIM

    @classmethod
    def get_base_content_set_score(cls, associated_club=None, **kwargs):
        base_score = super().get_base_content_set_score(**kwargs)
        if associated_club is not None and associated_club.get_gathering() is not None:
            base_score += ClubTunables.FRONT_PAGE_SCORE_BONUS_FOR_CLUB_MIXERS
        return base_score

    @property
    def super_interaction(self):
        return super(SocialMixerInteraction, self).super_interaction

    @super_interaction.setter
    def super_interaction(self, value):
        super(SocialMixerInteraction, self.__class__).super_interaction.fset(self, value)
        if self.associated_club is None:
            self.associated_club = value.associated_club
        elif value.associated_club is None:
            value.associated_club = self.associated_club

class BroadcasterEffectClubRule(BroadcasterEffectLoot):

    def apply_broadcaster_effect(self, broadcaster, affected_object):
        if not affected_object.is_sim:
            return
        club_service = services.get_club_service()
        interaction = broadcaster.interaction
        sim_info = interaction.sim.sim_info
        (encouragement, rules) = club_service.get_interaction_encouragement_status_and_rules_for_sim_info(sim_info, interaction.aop)
        if encouragement == ClubRuleEncouragementStatus.DISCOURAGED:
            affected_sim_clubs = club_service.get_clubs_for_sim_info(affected_object.sim_info)
            if affected_sim_clubs and any(rule.club in affected_sim_clubs for rule in rules):
                super()._apply_broadcaster_effect(broadcaster, affected_object)

class BroadcasterClubRule(Broadcaster):
    REMOVE_INSTANCE_TUNABLES = ('effects',)
    INSTANCE_TUNABLES = {'negative_effect': BroadcasterEffectClubRule.TunableFactory(description="""
            A broadcaster effect to run on Sims who witness a Sim running a
            discouraged Club Rule.
            """)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.effects = (self.negative_effect,)

lock_instance_tunables(BroadcasterClubRule, clock_type=BroadcasterClockType.GAME_TIME)

class ClubTunables:
    MINIMUM_CRITERIA_SKILL_LEVEL = Tunable(description="""
        Club rules and club membership criteria can specify specific skills
        that Sims must have in order for those things to apply to them. This
        tunable defines the minimum required skill level for those skills.
        """, tunable_type=int, default=3)
    MINIMUM_CRITERIA_CONFORMED_CAREER_LEVEL = Tunable(description="""
        Determines the minimum career level that a sim can be conformed
        to for Career criteria.
        """, tunable_type=int, default=1)
    CLUB_MEMBER_SIM_FILTER = TunablePackSafeReference(description="""
        A reference to a DynamicSimFilter that will be used to find club
        members. A list of additional filterTerms will be passed in when this
        is instanced depending on club admission criteria.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('DynamicSimFilter',))
    CLUB_MEMBER_LOOT = TunableReference(description="""
        Loot that is awarded when a Sim joins a Club, between the new member and
        all existing members.
        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)
    CLUB_ENCOURAGEMENT_AD_DATA = Tunable(description="""
        The default value that club rule encouragement static commodities will
        advertise at.
        """, tunable_type=int, default=64)
    CLUB_DISCOURAGEMENT_AD_DATA = Tunable(description="""
        The default value that club rule discouragement static commodities will
        advertise at.
        """, tunable_type=int, default=0)
    CLUB_ENCOURAGEMENT_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to an interaction's final autonomy score in the
        case that a club rule encourages that action. This tunable has the
        responsibility of making sure Sims will not run encouraged interactions
        100% of the time with no chance of normal things like solving motives,
        even if those actions are not encouraged.
        """, tunable_type=float, default=1.25, minimum=0)
    CLUB_ENCOURAGEMENT_SUBACTION_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to a mixer interaction's final subaction
        autonomy score in the case that it is encouraged by a club rule.
        """, tunable_type=float, default=100, minimum=1)
    CLUB_DISCOURAGEMENT_MULTIPLIER = TunableRange(description="""
        The multiplier to apply to an interaction's final autonomy score in the
        case that a club rule discourages that action. This tunable has the
        responsibility of making sure Sims will still solve for motives and not
        die, even if those actions are discouraged.
        """, tunable_type=float, default=0.5, minimum=0)
    CLUB_SEEDS_SECONDARY = TunableSet(description="""
        A set of ClubSeeds that will be used to create new Clubs when there are
        fewer than the minimum number left in the world.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CLUB_SEED), pack_safe=True))
    MINIMUM_REQUIRED_CLUBS = TunableRange(description="""
        The minimum number of Clubs that must exist in the world at all times.
        If we ever drop below this number, we will add new Clubs from the
        CLUB_SEEDS_SECONDARY list to get us back up to the minimum.
        """, tunable_type=int, minimum=1, default=5)
    DEFAULT_MEMBER_CAP = TunableRange(description="""
        The default maximum number of Sims that can be in a single Club. This
        cap can be increased with Club Perk unlocks.
        """, tunable_type=int, default=4, minimum=1)
    CLUB_RELATIONSHIP_SCORE_MULTIPLIER = TunableRange(description="""
        A multiplier to apply to the relationship score for an interaction
        between two club members.
        """, tunable_type=int, default=2, minimum=1)
    CLUB_RULE_BROADCASTER = TunablePackSafeReference(description="""
        A reference to the broadcaster triggered as part of a basic extra on
        all interactions affected by Club Rules.
        """, manager=services.get_instance_manager(sims4.resources.Types.BROADCASTER), class_restrictions=('BroadcasterClubRule',))
    CLUB_SUPER_INTERACTIONS = TunableSet(description="""
        A set of SuperInteractions that the Club System should provide to Sims.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('ClubSuperInteraction',), pack_safe=True))
    CLUB_PHONE_SUPER_INTERACTIONS = TunableSet(description="""
        A set of SuperInteractions that the Club System should provide to Sims
        through their phone.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('ClubSuperInteraction',), pack_safe=True))
    CLUB_ICONS = TunableSet(description="""
        A set of icons available for use with Clubs.
        
        Consumed by UI when populating icon options for club modification.
        """, tunable=TunableIcon(pack_safe=True), tuning_group=GroupNames.UI, export_modes=(ExportModes.ClientBinary,))
    CLUB_TRAITS = TunableSet(description="""
        A set of traits available for use with club rules and admission
        criteria.
        
        Consumed by UI when populating options for club modification.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), tuning_group=GroupNames.UI)
    CLUB_OCCULT_TRAITS = TunableSet(description="""
        A set of occult traits available for use with club rules and admission
        criteria.

        Consumed by UI when populating options for club modification.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), tuning_group=GroupNames.UI)
    CLUB_DISPLAY_INFO_TRAIT_TOOLTIP_NAME = TunableMapping(description="""
        A mapping of traits to their desired name in the tooltip. This is useful
        if the text needs to differ, e.g. \"Teen\" -> Be Mean to Teens.
        """, key_type=TunableReference(description="""
            The trait whose display name needs to be different in tooltips.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), value_type=TunableLocalizedString(description="""
            The tooltip name of the specified trait.
            """))
    CLUB_DISPLAY_INFO_MARITAL_STATUS = TunableMapping(description="""
        Tunable Mapping from MaritalStatus enums to their associated display
        names and icons.
        """, key_type=TunableEnumEntry(description="""
            A MaritalStatus enum entry.
            """, tunable_type=MaritalStatus, default=MaritalStatus.MARRIED), value_type=TunableTuple(name=TunableLocalizedString(description="""
                The name to associate with this enum entry.
                """), icon=TunableIcon(description="""
                The icon to associate with this enum entry.
                """)))
    CLUB_DISPLAY_INFO_RELATIONSHIP_STATUS = TunableMapping(description="""
        Tunable Mapping from RelationshipStatus enums to their associated display names and icons.
        """, key_type=TunableEnumEntry(description="""
            A RelationshipStatus enum entry.
            """, tunable_type=RelationshipStatus, default=RelationshipStatus.SINGLE), value_type=TunableTuple(name=TunableLocalizedString(description="""
                The name to associate with this enum entry.
                """), icon=TunableIcon(description="""
                The icon to associate with this enum entry.
                """)))
    CLUB_DISPLAY_INFO_HOUSEHOLD_VALUE = TunableMapping(description="""
        Tunable Mapping from HouseholdValueCategory enums to their associated
        display names and icons.
        """, key_type=TunableEnumEntry(description="""
            A HouseholdValueCategory enum entry.
            """, tunable_type=HouseholdValueCategory, default=HouseholdValueCategory.AVERAGE), value_type=TunableTuple(name=TunableLocalizedString(description="""
                The name to associate with this enum entry.
                """), icon=TunableIcon(description="""
                The icon to associate with this enum entry.
                """)))
    CLUB_DISPLAY_INFO_FAME_RANK = TunableMapping(description="""
        Tunable mapping from FameRank enums to their associated display names
        and icons.
        """, key_type=TunableEnumEntry(description="""
            A FameRank enum entry.
            """, tunable_type=FameRank, default=FameRank.FAME_RANK_1), value_type=TunableTuple(name=TunableLocalizedString(description="""
                The name to associate with this enum entry.
                """), icon=TunableIcon(description="""
                The icon to associate with this enum entry.
                """)))
    CLUB_DISPLAY_INFO_SIM_CARE_TYPE = TunableMapping(description="""
        Tunable mapping from CareSimType enums to their associated display names
        and icons.
        """, key_type=TunableEnumEntry(description="""
            A CareSimType enum entry.
            """, tunable_type=CareSimType, default=CareSimType.CHILD), value_type=TunableTuple(name=TunableLocalizedString(description="""
                The name to associate with this enum entry.
                """), icon=TunableIconAllPacks(description="""
                The icon to associate with this enum entry.
                """)))
    CLUB_DISPLAY_INFO_GENDER = TunableMapping(description="""
        Tunable mapping from Gender enums  to their associated display icons.
        """, key_type=TunableEnumEntry(description="""
            A Sim gender.
            """, tunable_type=Gender, default=Gender.MALE), value_type=TunableIconAllPacks(description="""
            The icon to associate with this enum entry.
            """))
    CLUB_DISPLAY_INFO_ROMANTIC_ATTRACTION = TunableMapping(description="""
        Tunable mapping from romantic attraction enums to their associated display icons.
        """, key_type=TunableEnumEntry(description="""
            A Sim gender preference.
            """, tunable_type=GenderAttractionPreference, default=GenderAttractionPreference.MALE), value_type=TunableIconAllPacks(description="""
            The icon to associate with this enum entry.
            """))
    CLUB_COLOR_MAP = TunableMapping(description="""
        A mapping from CAS tags to LocalizedStrings representing available club
        colors.
        """, key_type=TunableEnumEntry(description="""
            A color tag that can be associated with Club uniforms.
            """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True), value_type=TunableTuple(color_name=TunableLocalizedString(description="""
                The name of the tag shown to users.
                """), color_value=Tunable(description="""
                The color's actual value.
                """, tunable_type=str, default='ffffffff'), export_class_name='ColorDataTuple'), tuple_name='TunableColorData', export_modes=ExportModes.All)
    CLUB_STYLE_MAP = TunableMapping(description="""
        A mapping from CAS tags to LocalizedStrings representing available club
        styles.
        """, key_type=TunableEnumEntry(description="""
            A color tag that can be associated with Club uniforms.
            """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True), value_type=TunableTuple(style_name=TunableLocalizedString(description="""
                The name of the tag shown to users.
                """), export_class_name='StyleDataTuple'), tuple_name='TunableStyleData', export_modes=ExportModes.All)
    HOUSEHOLD_VALUE_MAP = TunableMapping(description="""
        A mapping from HouseholdValueCategory to an actual wealth interval.
        """, key_type=TunableEnumEntry(description="""
            A HouseholdValueCategory to be associated with a wealth interval.
            """, tunable_type=HouseholdValueCategory, default=HouseholdValueCategory.AVERAGE), value_type=TunableInterval(description="""
            A wealth interval that qualifies a Sim for the associated
            HouseholdValueCategory.
            """, tunable_type=int, default_lower=0, default_upper=1000, minimum=0))
    MARRIAGE_REL_BIT = TunableReference(description="""
        A reference to the marriage relationship bit for use with ClubCriteria.
        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), pack_safe=True)
    MAX_CLUBS_PER_SIM = TunableRange(description="""
        The maximum number of Clubs a single Sim can be a member of at one
        time.
        """, tunable_type=int, minimum=1, default=3)
    DEFAULT_CLUB_GATHERING_SITUATION = TunableReference(description="""
        A reference to the default situation for Club Gatherings.
        
        Used for cheat commands.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION), class_restrictions=('ClubGatheringSituation',), pack_safe=True)
    CLUB_MEMBER_CAPACITY_INCREASES = TunableMapping(description="""
        A mapping from Bucks Perk to the Cap Increase that perk rewards.
        
        These benefits are additive.
        """, key_type=TunableReference(description="""
            The perk that rewards the club with an increase in the number of
            members it is allowed to have.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True), value_type=Tunable(description="""
            The amount to increase the member cap of the club.
            """, tunable_type=int, default=1))
    NEW_RELATIONSHIP_MODS = TunableMapping(description="""
        A mapping of perk to a set of tests and a loot.
        
        If a new relationship is added while a Sim is in a club gathering and 
        all of the tests pass the loot will be applied to the relationship.
        
        NOTE: This loot will be applied using a DoubleSimResolver where Actor
        is the Sim in the club and Target is the Sim they are meeting. If 
        you don't want the bonus to be applied to relationships where both Sims
        are in the same group you should add a test for that. Also you might 
        not have access to many of the participant types you do for interaction
        tests.
        """, key_type=TunableReference(description="""
            The Perk that must be unlocked in order to potentially apply the 
            new relationship mods.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True), value_type=TunableTuple(description="""
            A tuple of Global Test Set to Loot.
            
            If all of the tests in the test set pass then the loot will be 
            applied.
            """, test_set=event_testing.tests.TunableGlobalTestSet(description="""
                A Set of tests that all must pass in order for the 
                corresponding loot to be applied.
                """), loot=TunableReference(description="""
                A reference to a loot that will be applied if all of the tests
                in the tests set pass.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), export_class_name='RelationshipModTuple'), tuple_name='TunableRelationshipMod')
    CLUB_BUCKS_REWARDS_MULTIPLIER = TunableTuple(description="""
        A combination of trait reference and multiplier.
        
        When a Sim receiving the Club Bucks has the tuned trait then they will
        get the tuned multiplier applied to the amound of reward they receive.
        """, trait=TunableReference(description="""
            The trait required to receiver the multiplier bonus to the club 
            bucks the Sim receives.
            """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), pack_safe=True), multiplier=Tunable(description="""
            The multiplier to apply to the amount of club bucks a club member 
            receives if they have the appropriate trait.
            """, tunable_type=float, default=1.0))
    BUFFS_NOT_IN_ANY_CLUB = TunableSet(description="""
        The buffs that are applied to a Sim that is not a member of any club.
        """, tunable=TunableBuffReference(pack_safe=True))
    CLUB_GATHERING_AUTO_START_GROUP_SIZE = TunableRange(description="""
        The required number of Sims in a social group necessary to auto-start a
        gathering. The most common Club among those Sims will determine the type
        of gathering to start.
        """, tunable_type=int, minimum=1, default=3)
    CLUB_GATHERING_TRAVEL_AUTO_START_GROUP_SIZE = TunableRange(description="""
        The required number of Sims that traveled to auto-start a
        gathering. The most common Club among those Sims will determine the type
        of gathering to start.
        """, tunable_type=int, minimum=1, default=3)
    CLUB_GATHERING_AUTO_START_COOLDOWN = TunableSimMinute(description="""
        The span of time since the ending of a gathering during which the same
        gathering will not be automatically started by the game.
        """, default=60)
    CLUB_ADD_MEMBER_PICKER_DIALOG = UiClubSimPicker.TunableFactory(description="""
        The picker dialog to show when adding Sims to a club.
        """, locked_args={'max_selectable': None})
    CLUB_ADD_MEMBER_FILTER = TunablePackSafeReference(description="""
        The filter to use when adding Sims to a club, relative to the active
        Sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER))
    CLUB_ADD_MEMBER_CAP = TunableRange(description="""
        The maximum number of Sims allowed in the picker to add members to a
        Club. Sims matching CLUB_ADD_MEMBER_FILTER are always prioritized
        against Sims not matching the filter.
        """, tunable_type=int, default=27, minimum=1)
    CLUB_GATHERING_AUTO_START_SCHEDULES = TunableList(description="""
        A list of weekly schedules. Each Club is randomly assigned a weekly
        schedule. While this is never surfaced to the player, the system uses
        this to determine if a Club is available for auto-started gatherings.
        This ensures that Clubs aren't constantly gathered at venues.
        """, tunable=WeeklySchedule.TunableFactory(), minlength=1)
    CLUB_BUCKS_ENCOURAGED_REWARDS_TIMER_START = TunableSimMinute(description="""
        This is the initial amount of time, in Sim minutes, to wait when a Sim runs an 
        encouraged interaction before rewarding the Sim's clubs with reward
        bucks for the interaction. 
        
        It is possible for this to reward club bucks to multiple clubs at the 
        same time.
        """, default=10)
    CLUB_BUCKS_ENCOURAGED_REWARDS_TIMER_REPEATING = TunableSimMinute(description="""
        This is the repeating amount of time, in Sim minutes, to wait before awarding more
        club bucks to the Sim's clubs for doing an encouraged interaction.
        
        It is possible for this to reward club bucks to multiple clubs at the 
        same time.
        """, default=10)
    CLUB_BUCKS_TYPE = TunableEnumEntry(description="""
        This is the enum entry for the type of bucks that clubs reward. This
        should always be set to ClubBucks.
        """, tunable_type=BucksType, default=bucks.bucks_enums.BucksType.INVALID, pack_safe=True)
    CLUB_NOTIFICATION_CREATE = TunableUiDialogNotificationSnippet(description="""
        The notification to show when a Club is created by the player.
        """, pack_safe=True)
    CLUB_NOTIFICATION_JOIN = TunableUiDialogNotificationSnippet(description="""
        The notification to show when a selectable Sim joins a Club.
        """, pack_safe=True)
    CLUB_NOTIFICATION_INVALID = TunableUiDialogNotificationSnippet(description="""
        The notification to show when a selectable Sim is removed from a Club
        because they no longer match the criteria, e.g. they have Aged Up,
        Married, etc...
        """, pack_safe=True)
    CLUB_GATHERING_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        A dialog that is shown to invite a player-controlled Sim to a Club
        gathering.
        
        The dialog is provided with several additional tokens:
         * The name of the Club
         * The name of the lot the gathering is at
         * Text specific to the venue type.
         * Text specific to the type of invite (join, drama node, 
           request for invitation)
        """)
    CLUB_GATHERING_DIALOG_TEXT_JOIN = TunableLocalizedStringFactoryVariant(description="""
        Text that is provided as a token to CLUB_GATHERING_DIALOG when the Sim
        in question has just joined the Club and is being invited to a
        gathering.
        """)
    CLUB_GATHERING_DIALOG_TEXT_DRAMA_NODE = TunableLocalizedStringFactoryVariant(description="""
        Text that is provided as a token to CLUB_GATHERING_DIALOG when the Sim
        in question is being invited to a gathering as part of a scheduled drama
        node.
        """)
    CLUB_GATHERING_DIALOG_TEXT_REQUEST_INVITE = TunableLocalizedStringFactoryVariant(description="""
        Text that is provided as a token to CLUB_GATHERING_DIALOG when the Sim
        in question has requested an invitation to a closed Club and is being
        invited to a gathering.
        """)
    CLUB_GATHERING_DIALOG_REQUEST_INVITE_NO_LOT = UiDialogOkCancel.TunableFactory(description="""
        A dialog that is shown when a player-controlled Sim requests an invite
        to a Club, but that Club has no available hangout spot. If the player
        Sim is home, they are asked whether or not it would be acceptable to
        start the gathering at the home lot.
        
        The dialog is provided with additional tokens:
         * The name of the Club
        """)
    CLUB_GATHERING_DIALOG_REQUEST_INVITE_NO_LOT_NOT_HOME = UiDialogOk.TunableFactory(description="""
        A dialog that is shown when a player-controlled Sim requests an invite
        to a Club, but that Club has no available hangout spot and the player
        Sim is not home (where they would usually offer to meet).
        
        The dialog is provided with additional tokens:
         * The name of the Club
        """)
    CLUB_GATHERING_DIALOG_REQUEST_INVITE_ACTIVE_SIM = TunableUiDialogNotificationSnippet(description="""
        A notification that is shown to a player-controlled Sim that has
        requested a Club invite to a Club which has another active Sim as a
        member.
        """, pack_safe=True)
    CLUB_GATHERING_DIALOG_REQUEST_INVITE_CURRENT_LOT = TunableUiDialogNotificationSnippet(description="""
        A notification that is shown to a player-controlled Sim that has
        requested a Club invite to a Club that is currently gathering on the
        active lot.
        """, pack_safe=True)
    CLUB_GATHERING_DIALOG_REQUEST_INVITE_UNAVAILABLE = UiDialogOk.TunableFactory(description="""
        A dialog that is shown to a player-controlled Sim that has requested a
        Club invite but is unable to travel due to region incompatibility.
        
        The dialog is provided with additional tokens:
         * The name of the Club
        """)
    CLUB_GATHERING_START_DIALOG = UiDialogOk.TunableFactory(description="""
        A dialog that shows up when a Club gathering starts because the player
        Sim has requested an Invite.
        """)
    CLUB_GATHERING_START_SELECT_LOCATION_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        A dialog that shows up when the player starts a gathering. The \"OK\"
        button travels the player to the Club's preferred hangout spot. The
        \"Cancel\" button starts the gathering in the current location.
        """)
    CLUB_GATHERING_START_RESIDENTIAL_INVALID_DIALOG = UiDialogOk.TunableFactory(description="""
        A dialog that shows up when the player starts a gathering on an invalid
        residential lot via the UI.
        """)
    CLUB_GATHERING_START_INVALID_DIALOG = UiDialogOk.TunableFactory(description="""
        A dialog that shows up when the player starts a gathering on an invalid
        lot via the UI.
        """)
    DEFAULT_MANNEQUIN_DATA = TunableTuple(description="""
        References to each of the default mannequin sim infos to use for
        club CAS.
        """, male_adult=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for male adult club CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), female_adult=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for female adult club CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), male_child=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for male child club CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)), female_child=TunablePackSafeResourceKey(description="""
            Default mannequin sim info for female child club CAS.
            """, resource_types=(sims4.resources.Types.SIMINFO,)))
    MINUTES_BETWEEN_CLUB_GATHERING_PULSES = Tunable(description="""
        This is the amount of time, in Sim minutes, that pass between when we 
        increase the amount of time a Sim has spent in a Club Gathering.
        
        Ex: If this is set to 10 minutes then once every 10 minutes after a 
        club gathering starts the amount of time that a Sim has spent in a 
        gathering will be increased by the amount of time since we last
        increased their value.
        """, tunable_type=int, default=10)
    PIE_MENU_INTERACTION_ENCOURAGED_ICON = TunableIconAllPacks(description="""
        The Icon to display in the pie menu if an interaction is encouraged.
        """)
    PIE_MENU_INTERACTION_DISCOURAGED_ICON = TunableIconAllPacks(description="""
        The Icon to display in the pie menu if an interaction is discouraged.
        """)
    FRONT_PAGE_SCORE_BONUS_FOR_ENCOURAGED_MIXER = Tunable(description="""
        The bonus added to the score of a mixer interaction when figuring out
        which mixers end up in the social front page.
        """, tunable_type=int, default=100)
    FRONT_PAGE_SCORE_BONUS_FOR_CLUB_MIXERS = Tunable(description="""
        The bonus added to the front page score of a Club mixer interaction when
        its associated Club is currently gathering.
        """, tunable_type=int, default=100)
    INITIAL_AMOUNT_OF_CLUB_BUCKS = Tunable(description="""
        The amount of club bucks that a new club starts with.
        """, tunable_type=int, default=100)
    DEFAULT_USER_CLUB_PERKS = TunableList(description="""
        The perks to unlock by default for non seeded clubs (user created clubs)
        """, tunable=TunableReference(description="""
            The reference to the perk to unlock.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True))
    PROHIBIT_CLUB_OUTFIT_BUFFS = TunableList(description="""
        A list of buffs that a Sim can have to prevent them from changing into
        their club outfit when a club situation starts.
        """, tunable=TunableReference(description="""
            The Buff that will prevent a sim from changing into their club
            outfit when a club situation starts.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True))
    SKILL_TAG_BLACKLIST = TunableTags(description="""
        A set of tags for skills which are not able to be used in the requirements for a
        club.
        """, filter_prefixes=('Skill',))

    @staticmethod
    def load_criteria_from_proto(criteria_proto_msg:'ClubCriteria') -> 'Tuple[Optional[ClubRuleCriteriaBase], bool]':
        criteria = CATEGORY_TO_CRITERIA_MAPPING[criteria_proto_msg.category]
        criteria_infos = list(criteria_proto_msg.criteria_infos)
        if not criteria.is_multi_select:
            if not criteria_infos:
                return (None, False)
            criteria_info = criteria_infos[0]
            if not criteria_info.resource_value and not (not criteria_info.enum_value and not criteria_info.resource_id):
                return (None, False)
        dependents_supervised = False
        try:
            new_criteria = criteria(criteria_infos=criteria_infos, criteria_id=criteria_proto_msg.criteria_id)
            new_criteria.required = criteria_proto_msg.required
            new_criteria.supervised = criteria_proto_msg.supervised
            if criteria_proto_msg.category == ClubCriteriaCategory.CARE_SIM_TYPE_SUPERVISED:
                dependents_supervised = criteria_proto_msg.dependents_supervised
        except UnavailableClubCriteriaError:
            new_criteria = None
        return (new_criteria, dependents_supervised)

    @staticmethod
    def send_club_criteria_validation(sim_ids:'List[int]', criteria_data:'Clubs_pb2.ClubBuildingInfo') -> 'None':
        sim_info_manager = services.sim_info_manager()
        criterias = [ClubTunables.load_criteria_from_proto(data)[0] for data in criteria_data.criterias]
        failure_pairs = []
        for sim_id in sim_ids:
            sim_info = sim_info_manager.get(sim_id)
            failed_criterias = []
            if not sim_info:
                failure_pairs.append((sim_id, failed_criterias))
            else:
                for criteria in criterias:
                    if criteria is None:
                        continue
                    if not criteria.required:
                        continue
                    if not criteria.test_sim_info(sim_info):
                        failed_criterias.append(criteria.criteria_id)
                if failed_criterias:
                    failure_pairs.append((sim_id, failed_criterias))
        op = SendClubMembershipCriteriaValidation(failure_pairs)
        Distributor.instance().add_op_with_no_owner(op)

class ClubRuleCriteriaBase(HasTunableFactory, AutoFactoryInit):

    def __init__(self, *args, criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, criteria_id:'int'=None, for_custom_schedules:'bool'=False, required:'bool'=False, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self._club = None
        self.criteria_id = criteria_id
        self.required = required
        self.supervised = True
        self.for_custom_schedules = for_custom_schedules

    @classmethod
    def test(self):
        return True

    @classmethod
    def is_multi_select(self):
        return False

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        criteria_proto.multi_select = cls.is_multi_select()
        criteria_proto.required = False
        criteria_proto.supervised = True

    def register_club(self, club):
        pass

    def test_sim_info(self, sim_info):
        raise NotImplementedError

    def save(self, club_criteria):
        club_criteria.category = self.CATEGORY
        club_criteria.multi_select = self.is_multi_select()
        club_criteria.required = self.required
        club_criteria.supervised = self.supervised

    @property
    def is_conformable(self) -> 'bool':
        raise NotImplementedError

    def generate_filter_term(self) -> 'BaseFilterTerm':
        raise NotImplementedError

class ClubRuleCriteriaMultiSelect(ClubRuleCriteriaBase):

    @classmethod
    def is_multi_select(self):
        return True

class ClubRuleCriteriaSkill(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.SKILL
    FACTORY_TUNABLES = {'skills': TunableList(description="""
            In order to pass this criteria, the target Sim must have one of
            these skills with a skill level of at least the value specified in
            MINIMUM_CRITERIA_SKILL_LEVEL.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',), pack_safe=True), unique_entries=True, minlength=1)}

    def __init__(self, *args, skills:'Tuple[HashedTunedInstanceMetaclass]'=(), criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs) -> 'None':
        super().__init__(*args, skills=skills, **kwargs)
        if criteria_infos is not None:
            self.skills = []
            skill_manager = services.get_instance_manager(sims4.resources.Types.STATISTIC)
            for criteria_info in criteria_infos:
                skill = skill_manager.get(criteria_info.resource_value.instance)
                if skill is not None:
                    self.skills.append(skill)
            if not self.skills:
                raise UnavailableClubCriteriaError

    def generate_filter_term(self) -> 'SkillFilterTerm':
        conformed_skill = random.choice(self.skills)
        min_value = ClubTunables.MINIMUM_CRITERIA_SKILL_LEVEL if not self.for_custom_schedules else CustomScheduleTuning.MINIMUM_CRITERIA_SKILL_LEVEL
        return SkillFilterTerm(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, statistic=None, only_check_statistic_owned=False, ideal_value=5, max_value=10, min_value=min_value, skill=conformed_skill, score_spread_override=None)

    @property
    def is_conformable(self) -> 'bool':
        return bool(SkillFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info, skill):
        criteria_info.name = skill.stat_name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(skill.icon)
        skill_proto = sims4.resources.get_protobuff_for_key(skill.resource_key)
        criteria_info.resource_value = skill_proto

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        skill_manager = services.get_instance_manager(sims4.resources.Types.STATISTIC)
        for skill in skill_manager.all_skills_gen():
            if skill.hidden:
                continue
            if not any(age >= Age.CHILD for age in skill.ages):
                continue
            if any(tag in ClubTunables.SKILL_TAG_BLACKLIST for tag in skill.tags):
                continue
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, skill)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for skill in self.skills:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, skill)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        for skill_type in self.skills:
            skill_or_skill_type = sim_info.get_stat_instance(skill_type) or skill_type
            skill_level = skill_or_skill_type.get_user_value()
            minimum_skill_level = ClubTunables.MINIMUM_CRITERIA_SKILL_LEVEL if not self.for_custom_schedules else CustomScheduleTuning.MINIMUM_CRITERIA_SKILL_LEVEL
            if skill_level >= minimum_skill_level:
                return True
        return False

class ClubRuleCriteriaTrait(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.TRAIT
    FACTORY_TUNABLES = {'traits': TunableList(description="""
            In order to pass this criteria, the target Sim must have one of
            these Traits.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True), unique_entries=True, minlength=1)}

    def __init__(self, *args, traits:'Tuple[HashedTunedInstanceMetaclass]'=(), criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs) -> 'None':
        super().__init__(*args, traits=traits, **kwargs)
        if criteria_infos is not None:
            self.traits = []
            trait_manager = services.get_instance_manager(sims4.resources.Types.TRAIT)
            for criteria_info in criteria_infos:
                trait = trait_manager.get(criteria_info.resource_value.instance)
                if trait is not None:
                    self.traits.append(trait)
            if not self.traits:
                raise UnavailableClubCriteriaError

    def generate_filter_term(self) -> 'TraitFilterTerm':
        conformed_trait = random.choice(self.traits)
        return TraitFilterTerm(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, trait=conformed_trait, ignore_if_wrong_pack=True)

    @property
    def is_conformable(self) -> 'bool':
        return bool(TraitFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info, trait):
        criteria_info.name = trait.display_name_gender_neutral
        if trait in ClubTunables.CLUB_DISPLAY_INFO_TRAIT_TOOLTIP_NAME:
            criteria_info.tooltip_name = ClubTunables.CLUB_DISPLAY_INFO_TRAIT_TOOLTIP_NAME[trait]
        criteria_info.icon = sims4.resources.get_protobuff_for_key(trait.icon)
        trait_proto = sims4.resources.get_protobuff_for_key(trait.resource_key)
        criteria_info.resource_value = trait_proto

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        for trait in ClubTunables.CLUB_TRAITS:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, trait)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for trait in self.traits:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, trait)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        return any(sim_info.has_trait(trait) for trait in self.traits)

class ClubRuleCriteriaOccultTrait(ClubRuleCriteriaTrait):
    CATEGORY = ClubCriteriaCategory.OCCULT

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        for trait in ClubTunables.CLUB_OCCULT_TRAITS:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, trait)
        return ClubRuleCriteriaMultiSelect.populate_possibilities(criteria_proto)

class ClubRuleCriteriaRelationship(ClubRuleCriteriaBase):
    CATEGORY = ClubCriteriaCategory.RELATIONSHIP
    FACTORY_TUNABLES = {'marital_status': TunableEnumEntry(description="""
            Marital status a Sim must have in order to pass this criteria.
            """, tunable_type=MaritalStatus, default=MaritalStatus.MARRIED)}

    def __init__(self, *args, marital_status=None, criteria_infos=None, **kwargs):
        super().__init__(*args, marital_status=marital_status, **kwargs)
        if criteria_infos is not None:
            self.marital_status = criteria_infos[0].enum_value

    @classmethod
    def _populate_criteria_info(cls, criteria_info, marital_status):
        possibility_space = ClubTunables.CLUB_DISPLAY_INFO_MARITAL_STATUS.get(marital_status)
        if possibility_space is None:
            return
        criteria_info.name = possibility_space.name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(possibility_space.icon)
        criteria_info.enum_value = marital_status

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        for marital_status in MaritalStatus:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, marital_status)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
            self._populate_criteria_info(criteria_info, self.marital_status)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        is_married = sim_info.spouse_sim_id is not None
        if self.marital_status == MaritalStatus.MARRIED:
            return is_married
        elif self.marital_status == MaritalStatus.UNMARRIED:
            return not is_married

class ClubRuleCriteriaRelationshipStatus(ClubRuleCriteriaBase):
    CATEGORY = ClubCriteriaCategory.RELATIONSHIP_STATUS
    FACTORY_TUNABLES = {'relationship_status': TunableEnumEntry(description="""
            Relationship status a Sim must have in order to pass this criteria.
            """, tunable_type=RelationshipStatus, default=RelationshipStatus.SINGLE)}

    def __init__(self, *args, relationship_status=None, criteria_infos=None, **kwargs):
        super().__init__(*args, relationship_status=relationship_status, **kwargs)
        self._desired_bits_for_enum = {RelationshipStatus.SINGLE: [None], RelationshipStatus.IN_A_RELATIONSHIP: RelationshipGlobalTuning.SIGNIFICANT_OTHER_RELATIONSHIP_BITS, RelationshipStatus.MARRIED: [RelationshipGlobalTuning.MARRIAGE_RELATIONSHIP_BIT]}
        self._undesired_bits_for_enum = {RelationshipStatus.SINGLE: RelationshipGlobalTuning.SIGNIFICANT_OTHER_RELATIONSHIP_BITS + (RelationshipGlobalTuning.MARRIAGE_RELATIONSHIP_BIT,), RelationshipStatus.IN_A_RELATIONSHIP: [RelationshipGlobalTuning.MARRIAGE_RELATIONSHIP_BIT], RelationshipStatus.MARRIED: RelationshipGlobalTuning.SIGNIFICANT_OTHER_RELATIONSHIP_BITS}
        if criteria_infos is not None:
            self.relationship_status = criteria_infos[0].enum_value

    @classmethod
    def _populate_criteria_info(cls, criteria_info:'ClubCriteriaInfo', relationship_status:'int') -> 'None':
        possibility_space = ClubTunables.CLUB_DISPLAY_INFO_RELATIONSHIP_STATUS.get(relationship_status)
        if possibility_space is None:
            return
        criteria_info.name = possibility_space.name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(possibility_space.icon)
        criteria_info.enum_value = relationship_status

    @classmethod
    def populate_possibilities(cls, criteria_proto:'ClubCriteria') -> 'None':
        for relationship_status in RelationshipStatus:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, relationship_status)
        return super().populate_possibilities(criteria_proto)

    def _get_bits(self) -> 'Tuple[Set[Optional[RelationshipBit]], Set[Optional[RelationshipBit]]]':
        desired_bits = set()
        undesired_bits = set()
        for bit in self._desired_bits_for_enum[self.relationship_status]:
            if bit is not None:
                desired_bits.add(bit)
        for bit in self._undesired_bits_for_enum[self.relationship_status]:
            if bit is not None:
                undesired_bits.add(bit)
        return (desired_bits, undesired_bits)

    def generate_filter_term(self) -> 'BaseFilterTerm':
        (desired_bits, undesired_bits) = self._get_bits()
        desired_bit = random.choice(list(desired_bits))
        return RelationshipBitFilterTerm(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, requesting_sim_override=False, relationship_selector=RelationshipBitFilterTerm._RelationshipRequestingSim(), combine_strategy=RelationshipBitFilterTerm._MatchAnyStrategy(), white_list={desired_bit}, black_list=undesired_bits, reverse_bit_lookup=False)

    def is_conformable(self) -> 'bool':
        return bool(RelationshipBitFilterTerm.is_sim_info_conformable)

    def save(self, club_criteria:'ClubCriteria'):
        with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
            self._populate_criteria_info(criteria_info, self.relationship_status)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
        (desired_bits, undesired_bits) = self._get_bits()
        relationship_bits = set(sim_info.relationship_tracker.get_all_bits())
        if len(desired_bits) == 0:
            return len(relationship_bits & undesired_bits) == 0
        return len(relationship_bits & undesired_bits) == 0 and len(relationship_bits & desired_bits) > 0

class ClubRuleCriteriaCareer(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.CAREER
    FACTORY_TUNABLES = {'careers': TunableList(description="""
            In order to pass this criteria, the target Sim must have one of
            these Careers.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER), class_restrictions=('Career',), pack_safe=True), unique_entries=True, minlength=1)}

    def __init__(self, *args, careers=(), criteria_infos=None, **kwargs):
        super().__init__(*args, careers=careers, **kwargs)
        if criteria_infos is not None:
            self.careers = []
            career_manager = services.get_instance_manager(sims4.resources.Types.CAREER)
            for criteria_info in criteria_infos:
                career = career_manager.get(criteria_info.resource_value.instance)
                if career is not None:
                    self.careers.append(career)
            if not self.careers:
                raise UnavailableClubCriteriaError

    def generate_filter_term(self) -> 'CareerFilterTerm':
        conformed_career = random.choice(self.careers)
        min_value = ClubTunables.MINIMUM_CRITERIA_CONFORMED_CAREER_LEVEL if not self.for_custom_schedules else CustomScheduleTuning.MINIMUM_CRITERIA_CAREER_LEVEL
        return CareerFilterTerm(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, career=CareerFilterTerm._CareerTypeExplicit(career_type=conformed_career), career_location=None, career_schedule=None, career_seniority=True, career_level=CareerFilterTerm._CareerUserLevelFilter(career_user_level=min_value), only_requesting_sim_careers=False)

    @property
    def is_conformable(self) -> 'bool':
        return bool(CareerFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info, career):
        criteria_info.name = career.start_track.career_name_gender_neutral
        criteria_info.icon = sims4.resources.get_protobuff_for_key(career.start_track.icon)
        career_proto = sims4.resources.get_protobuff_for_key(career.resource_key)
        criteria_info.resource_value = career_proto

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        career_service = services.get_career_service()
        for career in career_service.get_career_list():
            if not career.available_for_club_criteria:
                continue
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, career)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for career in self.careers:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, career)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        if any(career.guid64 in sim_info.careers for career in self.careers):
            return True
        extra_careers = []
        for sim_career_uid in sim_info.careers:
            sim_career = sim_info.career_tracker.get_career_by_uid(sim_career_uid)
            if sim_career is not None and sim_career.current_level_tuning.ageup_branch_career is not None:
                extra_career = sim_career.current_level_tuning.ageup_branch_career(sim_info)
                extra_careers.append(extra_career.guid64)
        return any(career.guid64 in extra_careers for career in self.careers)

class ClubRuleCriteriaHouseholdValue(ClubRuleCriteriaBase):
    CATEGORY = ClubCriteriaCategory.HOUSEHOLD_VALUE
    FACTORY_TUNABLES = {'household_value': TunableEnumEntry(description="""
            In order to pass this criteria, the target sim must have a
            household value in this enum value's associated interval.
            """, tunable_type=HouseholdValueCategory, default=HouseholdValueCategory.AVERAGE)}

    def __init__(self, *args, household_value=None, criteria_infos=None, **kwargs):
        super().__init__(*args, household_value=household_value, **kwargs)
        if criteria_infos is not None:
            self.household_value = criteria_infos[0].enum_value

    @classmethod
    def _populate_criteria_info(cls, criteria_info, household_value):
        possibility_space = ClubTunables.CLUB_DISPLAY_INFO_HOUSEHOLD_VALUE.get(household_value)
        if possibility_space is None:
            return
        criteria_info.name = possibility_space.name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(possibility_space.icon)
        criteria_info.enum_value = household_value

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        for household_value in HouseholdValueCategory:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, household_value)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
            self._populate_criteria_info(criteria_info, self.household_value)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        interval = ClubTunables.HOUSEHOLD_VALUE_MAP[self.household_value]
        return interval.lower_bound <= sim_info.household.household_net_worth() <= interval.upper_bound

class ClubRuleCriteriaAge(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.AGE
    FACTORY_TUNABLES = {'ages': TunableEnumSet(description="""
            In order to pass this criteria, the target Sim must be one of the
            specified ages.
            """, enum_type=Age, enum_default=Age.ADULT)}

    def __init__(self, *args, ages:'Optional[Set[Age]]'=None, criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs):
        super().__init__(*args, ages=ages, **kwargs)
        if criteria_infos is not None:
            self.ages = set(criteria_info.enum_value for criteria_info in criteria_infos)

    def generate_filter_term(self) -> 'AgeVariationFilterTerm':
        return AgeVariationFilterTerm(minimum_filter_score=0, force_filter_term=self.required, allowed_ages=self.ages)

    @property
    def is_conformable(self) -> 'bool':
        return bool(AgeVariationFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info, age):
        aging_data = AgingTuning.get_aging_data(Species.HUMAN)
        age_transition_data = aging_data.get_age_transition_data(age)
        age_trait = age_transition_data.age_trait
        if age_trait is None:
            return
        criteria_info.name = age_trait.display_name_gender_neutral
        if age_trait in ClubTunables.CLUB_DISPLAY_INFO_TRAIT_TOOLTIP_NAME:
            criteria_info.tooltip_name = ClubTunables.CLUB_DISPLAY_INFO_TRAIT_TOOLTIP_NAME[age_trait]
        criteria_info.icon = sims4.resources.get_protobuff_for_key(age_trait.icon)
        criteria_info.enum_value = age

    @classmethod
    def populate_possibilities(cls, criteria_proto, is_business:'bool'=False):
        for age in Age:
            if not (is_business and age <= Age.CHILD):
                if age <= Age.TODDLER:
                    continue
                with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                    cls._populate_criteria_info(criteria_info, age)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for age in self.ages:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, age)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        return sim_info.age in self.ages

class ClubRuleCriteriaClubMembership(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.CLUB_MEMBERSHIP
    FACTORY_TUNABLES = {'required_club_seeds': TunableSet(description="""
            In order to pass this criteria, the target Sim must be a member of
            one the specified Clubs.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CLUB_SEED), pack_safe=True))}

    def __init__(self, *args, required_club_seeds=(), criteria_infos=None, **kwargs):
        super().__init__(*args, required_club_seeds=required_club_seeds, **kwargs)
        self._required_club_ids = []
        if criteria_infos is not None:
            for criteria_info in criteria_infos:
                self._required_club_ids.append(criteria_info.resource_id)
        else:
            club_service = services.get_club_service()
            for required_club_seed in self.required_club_seeds:
                required_club = club_service.get_club_by_seed(required_club_seed)
                if required_club is not None:
                    self._required_club_ids.append(required_club.club_id)

    @classmethod
    def _populate_criteria_info(cls, criteria_info, club):
        criteria_info.name = club.name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(club.icon)
        criteria_info.resource_id = club.club_id

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        club_service = services.get_club_service()
        if club_service is None:
            return
        for club in club_service.clubs:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, club)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        club_service = services.get_club_service()
        if club_service is not None:
            if not self._required_club_ids:
                for required_club_seed in self.required_club_seeds:
                    required_club = club_service.get_club_by_seed(required_club_seed)
                    if required_club is not None:
                        self._required_club_ids.append(required_club.club_id)
        for required_club in self._required_club_ids:
            required_club = club_service.get_club_by_id(required_club)
            if required_club is not None:
                with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                    self._populate_criteria_info(criteria_info, required_club)
        return super().save(club_criteria)

    def register_club(self, club):
        self._club = weakref.ref(club)

    def test_sim_info(self, sim_info):
        club = self._club()
        if club is None:
            logger.error('Attempting to test ClubRule {} with Sim {}, but the associated Club no longer exists.', self, sim_info)
            return False
        club_service = services.get_club_service()
        if club_service is None:
            logger.error("Attempting to test a ClubRule {} with Sim {}, but the ClubService isn't loaded.", self, sim_info)
            return False
        for required_club_id in self._required_club_ids:
            club = club_service.get_club_by_id(required_club_id)
            if club is not None and sim_info in club.members:
                return True
        return False

class ClubRuleCriteriaFameRank(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.FAME_RANK
    FACTORY_TUNABLES = {'fame_rank_requirements': TunableEnumSet(description="""
            In order to pass this criteria, the Sim must have a fame rank
            that has been selected.
            """, enum_type=FameRank, enum_default=FameRank.FAME_RANK_1)}

    def __init__(self, *args, fame_rank_requirements:'Optional[Set[FameRank]]'=None, criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs):
        super().__init__(*args, fame_rank_requirements=fame_rank_requirements, **kwargs)
        if criteria_infos is not None:
            self.fame_rank_requirements = set(criteria_info.enum_value for criteria_info in criteria_infos)

    def generate_filter_term(self) -> 'RankedStatisticFilterTerm':
        ideal_value = random.choice(list(self.fame_rank_requirements))
        return RankedStatisticFilterTerm(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, statistic=None, only_check_statistic_owned=False, score_spread_override=None, ranked_statistic=FameTunables.FAME_RANKED_STATISTIC, min_value=int(min(self.fame_rank_requirements)), max_value=int(max(self.fame_rank_requirements)), ideal_value=ideal_value, use_rank=True)

    @property
    def is_conformable(self) -> 'bool':
        return bool(RankedStatisticFilterTerm.is_sim_info_conformable)

    @classmethod
    def test(cls):
        return FameTunables.FAME_RANKED_STATISTIC is not None

    @classmethod
    def _populate_criteria_info(cls, criteria_info, fame_rank):
        possibility_space = ClubTunables.CLUB_DISPLAY_INFO_FAME_RANK.get(fame_rank)
        if possibility_space is None:
            return
        criteria_info.name = possibility_space.name
        criteria_info.icon = sims4.resources.get_protobuff_for_key(possibility_space.icon)
        criteria_info.enum_value = fame_rank

    @classmethod
    def populate_possibilities(cls, criteria_proto):
        for fame_rank in FameRank:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, fame_rank)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for rank in self.fame_rank_requirements:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, rank)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        fame_stat = sim_info.commodity_tracker.get_statistic(FameTunables.FAME_RANKED_STATISTIC)
        if fame_stat is None:
            return False
        fame_rank = fame_stat.rank_level
        return fame_rank in self.fame_rank_requirements

class ClubRuleCriteriaCareSimTypeSupervised(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.CARE_SIM_TYPE_SUPERVISED
    FACTORY_TUNABLES = {'care_sim_type_requirements': TunableEnumSet(description="""
            In order to pass this criteria, the Sim must have a specified
            type of dependent sim in their household
            """, enum_type=CareSimType, enum_default=CareSimType.CHILD)}

    def __init__(self, *args, care_sim_type_requirements=None, criteria_infos=None, **kwargs):
        super().__init__(*args, care_sim_type_requirements=care_sim_type_requirements, **kwargs)
        if criteria_infos is not None:
            self.care_sim_type_requirements = set(criteria_info.enum_value for criteria_info in criteria_infos)

    @staticmethod
    def _populate_criteria_info(criteria_info, sim_type):
        possibility_space = ClubTunables.CLUB_DISPLAY_INFO_SIM_CARE_TYPE.get(sim_type)
        if possibility_space is None:
            return
        criteria_info.icon = sims4.resources.get_protobuff_for_key(possibility_space.icon)
        criteria_info.name = possibility_space.name
        criteria_info.enum_value = sim_type

    @classmethod
    def populate_possibilities(cls, criteria_proto:'ClubCriteria'):
        for sim_type in CareSimType:
            if sim_type == CareSimType.HORSE and not is_available_pack(Pack.EP14):
                continue
            if sim_type == CareSimType.CAT and not is_available_pack(Pack.EP04):
                continue
            if sim_type == CareSimType.DOG and not is_available_pack(Pack.EP04):
                continue
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, sim_type)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria):
        for sim_type in self.care_sim_type_requirements:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, sim_type)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info):
        return len(self.get_matching_sims_in_household(sim_info)) > 0

    def get_matching_sims_in_household(self, sim_info):
        household = sim_info.household
        if household.household_size < 2:
            return []
        matching_info = []
        for sim_info in household.sim_infos:
            if sim_info.get_sim_instance():
                continue
            if CareSimType.CHILD in self.care_sim_type_requirements and sim_info.age == Age.CHILD and sim_info.species == Species.HUMAN:
                matching_info.append(sim_info)
            if CareSimType.TODDLER in self.care_sim_type_requirements and sim_info.age == Age.TODDLER:
                matching_info.append(sim_info)
            if CareSimType.INFANT in self.care_sim_type_requirements and sim_info.age == Age.INFANT:
                matching_info.append(sim_info)
            if CareSimType.HORSE in self.care_sim_type_requirements and sim_info.species == Species.HORSE:
                matching_info.append(sim_info)
            if CareSimType.CAT in self.care_sim_type_requirements and sim_info.species == Species.CAT:
                matching_info.append(sim_info)
            if CareSimType.DOG in self.care_sim_type_requirements and sim_info.species == Species.DOG:
                matching_info.append(sim_info)
        return matching_info

class ClubRuleCriteriaGender(ClubRuleCriteriaBase):
    CATEGORY = ClubCriteriaCategory.GENDER
    FACTORY_TUNABLES = {'gender': TunableEnumEntry(description="""
            Gender a Sim must have in order to pass this criteria.
            """, tunable_type=Gender, default=Gender.MALE)}

    def __init__(self, *args, gender:'Optional[Gender]'=None, criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs) -> 'None':
        super().__init__(*args, gender=gender, **kwargs)
        if criteria_infos is not None:
            self.gender = criteria_infos[0].enum_value

    def generate_filter_term(self) -> 'GenderFilterTerm':
        return GenderFilterTerm(minimum_filter_score=0, force_filter_term=self.required, gender=self.gender)

    @property
    def is_conformable(self) -> 'bool':
        return bool(GenderFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info:'ClubCriteriaInfo', gender:'Gender') -> 'None':
        species_strings = SimInfo.GENDER_STRINGS[Species.HUMAN]
        criteria_info.name = species_strings.male_string if gender == Gender.MALE else species_strings.female_string
        criteria_info.enum_value = gender
        gender_icon = ClubTunables.CLUB_DISPLAY_INFO_GENDER.get(gender, None)
        if gender_icon is not None:
            criteria_info.icon = sims4.resources.get_protobuff_for_key(gender_icon)

    @classmethod
    def populate_possibilities(cls, criteria_proto:'ClubCriteria') -> 'None':
        for gender in Gender:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, gender)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria:'ClubCriteria'):
        with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
            self._populate_criteria_info(criteria_info, self.gender)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
        return bool(self.generate_filter_term().calculate_score(sim_info))

class ClubRuleCriteriaRomanticAttraction(ClubRuleCriteriaBase):
    CATEGORY = ClubCriteriaCategory.ROMANTIC_ATTRACTION
    FACTORY_TUNABLES = {'gender_preference': TunableEnumEntry(description="""
            Gender preference a Sim must have in order to pass this criteria.
            """, tunable_type=GenderAttractionPreference, default=GenderAttractionPreference.MALE)}

    def __init__(self, *args, gender_preference:'Optional[GenderAttractionPreference]'=None, criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs) -> 'None':
        super().__init__(*args, gender_preference=gender_preference, **kwargs)
        if len(criteria_infos) is not 0:
            self.gender_preference = criteria_infos[0].enum_value

    def generate_filter_term(self) -> 'GenderPreferenceFilterTerm':
        return GenderPreferenceFilterTerm(minimum_filter_score=0, force_filter_term=self.required, consider_exploration=False, fallback_if_no_preference_is_set=False, gender_preference=self.gender_preference)

    @property
    def is_conformable(self) -> 'bool':
        return bool(GenderPreferenceFilterTerm.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info:'ClubCriteriaInfo', gender_preference:'GenderAttractionPreference') -> 'None':
        if gender_preference == 0 or gender_preference is None:
            return
        criteria_info.name = SimInfo.ROMANTIC_ATTRACTION_FILTER_STRINGS[gender_preference]
        criteria_info.enum_value = gender_preference
        attraction_icon = ClubTunables.CLUB_DISPLAY_INFO_ROMANTIC_ATTRACTION.get(gender_preference, None)
        if attraction_icon is not None:
            criteria_info.icon = sims4.resources.get_protobuff_for_key(attraction_icon)

    @classmethod
    def populate_possibilities(cls, criteria_proto:'ClubCriteria') -> 'None':
        for attraction_preference in GenderAttractionPreference:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                cls._populate_criteria_info(criteria_info, attraction_preference)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria:'ClubCriteria'):
        with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
            self._populate_criteria_info(criteria_info, self.gender_preference)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
        return bool(self.generate_filter_term().calculate_score(sim_info))

class ClubRuleCriteriaRegion(ClubRuleCriteriaMultiSelect):
    CATEGORY = ClubCriteriaCategory.REGION
    FACTORY_TUNABLES = {'regions': TunableList(description="""
            In order to pass this criteria, the target Sim must be from
            one of these worlds.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.REGION), class_restrictions=('Region',), pack_safe=True), unique_entries=True, minlength=1)}

    def __init__(self, *args, regions:'Tuple[HashedTunedInstanceMetaclass]'=(), criteria_infos:'Optional[List[ClubCriteriaInfo]]'=None, **kwargs):
        super().__init__(*args, regions=regions, **kwargs)
        if criteria_infos is not None:
            self.regions = []
            region_manager = services.get_instance_manager(sims4.resources.Types.REGION)
            for criteria_info in criteria_infos:
                region = region_manager.get(criteria_info.resource_value.instance)
                if region is not None:
                    self.regions.append(region)
            if not self.regions:
                raise UnavailableClubCriteriaError

    def generate_filter_term(self) -> 'LivesInRegion':
        return LivesInRegion(minimum_filter_score=0, force_filter_term=self.required, invert_score=False, region=self.regions, street_for_creation=None)

    @property
    def is_conformable(self) -> 'bool':
        return bool(LivesInRegion.is_sim_info_conformable)

    @classmethod
    def _populate_criteria_info(cls, criteria_info:'ClubCriteriaInfo', region_tuning_instance:'HashedTunedInstanceMetaclass') -> 'None':
        criteria_info.icon = sims4.resources.get_protobuff_for_key(region_tuning_instance.region_icon)
        criteria_info.resource_value = sims4.resources.get_protobuff_for_key(region_tuning_instance.resource_key)
        region_name = ui_tuning.UiTuning.get_region_name_from_region(region_tuning_instance)
        if region_name:
            criteria_info.name = region_name

    @classmethod
    def populate_possibilities(cls, criteria_proto:'ClubCriteria') -> 'None':
        available_packs = get_available_packs()
        player_facing_residential_regions = []
        for pack in available_packs:
            if pack not in ui_tuning.UiTuning.PACK_SPECIFIC_DATA:
                continue
            pack_specific_region_list = ui_tuning.UiTuning.PACK_SPECIFIC_DATA[pack].region_list
            player_facing_regions = [region for region in pack_specific_region_list if region.is_player_facing and region.region_type == RegionType.REGIONTYPE_RESIDENTIAL]
            player_facing_residential_regions.extend(player_facing_regions)
        for region_data in player_facing_residential_regions:
            with ProtocolBufferRollback(criteria_proto.criteria_infos) as criteria_info:
                tuning_instance = Region.REGION_DESCRIPTION_TUNING_MAP.get(region_data.region_resource)
                cls._populate_criteria_info(criteria_info, tuning_instance)
        return super().populate_possibilities(criteria_proto)

    def save(self, club_criteria:'ClubCriteria') -> 'None':
        for region in self.regions:
            with ProtocolBufferRollback(club_criteria.criteria_infos) as criteria_info:
                self._populate_criteria_info(criteria_info, region)
        return super().save(club_criteria)

    def test_sim_info(self, sim_info:'SimInfo') -> 'bool':
        return bool(self.generate_filter_term().calculate_score(sim_info))

CATEGORY_TO_CRITERIA_MAPPING = {ClubCriteriaCategory.SKILL: ClubRuleCriteriaSkill, ClubCriteriaCategory.TRAIT: ClubRuleCriteriaTrait, ClubCriteriaCategory.RELATIONSHIP: ClubRuleCriteriaRelationship, ClubCriteriaCategory.CAREER: ClubRuleCriteriaCareer, ClubCriteriaCategory.HOUSEHOLD_VALUE: ClubRuleCriteriaHouseholdValue, ClubCriteriaCategory.AGE: ClubRuleCriteriaAge, ClubCriteriaCategory.CLUB_MEMBERSHIP: ClubRuleCriteriaClubMembership, ClubCriteriaCategory.FAME_RANK: ClubRuleCriteriaFameRank, ClubCriteriaCategory.CARE_SIM_TYPE_SUPERVISED: ClubRuleCriteriaCareSimTypeSupervised, ClubCriteriaCategory.OCCULT: ClubRuleCriteriaOccultTrait, ClubCriteriaCategory.GENDER: ClubRuleCriteriaGender, ClubCriteriaCategory.REGION: ClubRuleCriteriaRegion, ClubCriteriaCategory.ROMANTIC_ATTRACTION: ClubRuleCriteriaRomanticAttraction, ClubCriteriaCategory.RELATIONSHIP_STATUS: ClubRuleCriteriaRelationshipStatus}

class TunableClubAdmissionCriteriaVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, skill=ClubRuleCriteriaSkill.TunableFactory(), trait=ClubRuleCriteriaTrait.TunableFactory(), relationship=ClubRuleCriteriaRelationship.TunableFactory(), career=ClubRuleCriteriaCareer.TunableFactory(), household_value=ClubRuleCriteriaHouseholdValue.TunableFactory(), age=ClubRuleCriteriaAge.TunableFactory(), fame_rank=ClubRuleCriteriaFameRank.TunableFactory(), default='skill', **kwargs)

class TunableClubRuleCriteriaVariant(TunableClubAdmissionCriteriaVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, club_membership=ClubRuleCriteriaClubMembership.TunableFactory(), **kwargs)

class ClubInteractionGroup(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP)):
    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            The name for this interaction group.
            """, tuning_group=GroupNames.UI, export_modes=(ExportModes.ClientBinary,)), 'small_business_employee_tooltip': TunableMapping(description="""
            Mapping from the Pack to its associated small business employee tooltip strings.
            """, key_type=TunableEnumEntry(description="""
                The pack containing the strings.
                """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableList(description="""
                A list of tooltips for Small business employee rule for this interaction group. 
                """, tunable=TunableLocalizedString()), export_modes=(ExportModes.ClientBinary,), tuning_group=GroupNames.UI, tuple_name='RulesTooltipsStringsTuple'), 'small_business_customer_tooltip': TunableMapping(description="""
            Mapping from the Pack to its associated small business customer tooltip strings.
            """, key_type=TunableEnumEntry(description="""
                The pack containing the strings.
                """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableList(description="""
                A list of tooltips for Small business customer rule for this interaction group. 
                """, tunable=TunableLocalizedString()), export_modes=(ExportModes.ClientBinary,), tuning_group=GroupNames.UI, tuple_name='RulesTooltipsStringsTuple'), 'tooltip_template': TunableLocalizedString(description="""
            A template for the compound string representation of an encouraged
            Club rule for this interaction group.
            
            e.g. Flirt with {1.String} -> Flirt with Adults
            """, tuning_group=GroupNames.UI, export_modes=(ExportModes.ClientBinary,)), 'tooltip_template_negative': TunableLocalizedString(description="""
            A template for the compound string representation of a discouraged
            Club rule for this interaction group.
            
            e.g. Don't Use Alien Powers on {0.String} -> Don't Use Alien Powers
            on Teenagers
            """, tuning_group=GroupNames.UI, export_modes=(ExportModes.ClientBinary,)), 'category': TunableEnumEntry(description="""
            The category this interaction group should be associated with when
            shown in the UI.
            """, tunable_type=ClubInteractionGroupCategory, default=ClubInteractionGroupCategory.OTHER, export_modes=(ExportModes.ClientBinary,)), 'affordances': TunableSet(description="""
            A set of affordances associated with this interaction group.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)), 'affordance_lists': TunableSet(description=""",
            A set of affordance lists associated with this interaction group.
            """, tunable=TunableAffordanceListReference(pack_safe=True)), 'child_safe': Tunable(description="""
            If checked, this interaction group can be associated with children
            when building ClubRules. If unchecked, we will disallow this.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'teen_safe': Tunable(description="""
            If checked, this interaction group can be associated with teens when
            building ClubRules. If unchecked, we will disallow this.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'club_rule': Tunable(description="""
            If checked, this interaction group can be used as a club rule for clubs.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'small_business_customer_rule': Tunable(description="""
            If checked, this interaction group can be used as a customer rule for
            a small business.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'small_business_employee_rule': Tunable(description="""
            If checked, this interaction group can be used as an employee rule for
            a small business.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'club_bucks_reward': Tunable(description="""
            The number of Club Bucks to reward a Sim following a rule that 
            encourages this InteractionGroup whenever the timer goes off.  The 
            tuning for how often the timer goes off can be found in ClubTunables.
            """, tunable_type=float, default=1), 'is_targeted': Tunable(description="""
            If checked, this interaction group contains interactions that
            target other Sims. If unchecked, this interaction group contains
            interactions that do not target other Sims.
            """, tunable_type=bool, default=True, export_modes=(ExportModes.ClientBinary,)), 'category_icon': TunableIcon(description="""
            The icon associated with this Interaction Group.
            """, allow_none=True, export_modes=(ExportModes.ClientBinary,)), 'custom_schedule_enabled': OptionalTunable(description="""
            Whether or not this group is available at all for Custom Schedules.
            """, tunable=TunableTuple(tooltip_text=TunableMapping(description="""
                    Mapping from the Pack to its associated tooltip strings.
                    """, key_type=TunableEnumEntry(description="""
                        The pack containing the strings.
                        """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableList(description="""
                        A list of tooltips for rules for this interaction group. 
                        """, tunable=TunableLocalizedString()), export_modes=ExportModes.ClientBinary, tuple_name='RulesTooltipsStringsTuple'), activities_rule=Tunable(description="""
                    If checked, this interaction group can be used as a scheduled activity for a role.
                    """, tunable_type=bool, default=True, export_modes=ExportModes.ClientBinary), behavior_rule=Tunable(description="""
                    If checked, this interaction group can be used as a generic behavior for a timeslot
                    """, tunable_type=bool, default=True, export_modes=ExportModes.ClientBinary), shufflable=Tunable(description="""
                    If checked, this interaction group can be shuffled to in Activity Shuffle challenges.
                    """, tunable_type=bool, default=True, export_modes=ExportModes.ServerXML), additional_buff=TunablePackSafeBuffReference(description="""
                    This buff is applied to sims adhering to this ClubInteractionGroup. It is removed
                    when this is no longer active.
                    """, allow_none=True, export_modes=ExportModes.ServerXML), export_class_name='ClubCustomScheduleOptions', export_modes=ExportModes.ClientBinary), export_modes=ExportModes.ClientBinary)}

    def __iter__(self):
        all_items = set(affordance for affordance in self.affordances)
        for affordance_list in self.affordance_lists:
            all_items.update(set(affordance for affordance in affordance_list))
        yield from all_items

class ClubRule(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'action': TunableReference(description="""
            The ClubInteractionGroup that this rule applies to.
            """, manager=services.get_instance_manager(sims4.resources.Types.CLUB_INTERACTION_GROUP), display_name='1. Action'), 'with_whom': OptionalTunable(tunable=TunableClubRuleCriteriaVariant(description="""
                If specified, this rule will only apply to cases where the
                actions set in \"1_action\" are targeting a Sim that matches
                these criteria.
                """), display_name='2. With Whom'), 'restriction': TunableVariant(description="""
            Whether this rule encourages or discourages its action.
            """, locked_args={'Encouraged': ClubRuleEncouragementStatus.ENCOURAGED, 'Discouraged': ClubRuleEncouragementStatus.DISCOURAGED}, default='Encouraged', display_name='3. Restriction')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.club = None
        if self.with_whom is not None:
            self.with_whom = self.with_whom()

    @property
    def is_encouraged(self):
        return self.restriction == ClubRuleEncouragementStatus.ENCOURAGED

    def register_club(self, club):
        self.club = club
        if self.with_whom is not None:
            self.with_whom.register_club(club)

(_, TunableClubRuleSnippet) = snippets.define_snippet('ClubRule', ClubRule.TunableFactory())

class ClubSeed(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CLUB_SEED)):

    class _ClubHangoutNone(HasTunableSingletonFactory, AutoFactoryInit):

        def get_hangout_data(self):
            return (ClubHangoutSetting.HANGOUT_NONE, None, 0)

    class _ClubHangoutVenue(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'venue': TunableReference(manager=services.get_instance_manager(sims4.resources.Types.VENUE))}

        def get_hangout_data(self):
            return (ClubHangoutSetting.HANGOUT_VENUE, self.venue, 0)

    class _ClubHangoutLot(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'lot': TunableLotDescription()}

        def get_hangout_data(self):
            lot_id = get_lot_id_from_instance_id(self.lot)
            zone_id = services.get_persistence_service().resolve_lot_id_into_zone_id(lot_id, ignore_neighborhood_id=True)
            return (ClubHangoutSetting.HANGOUT_LOT, None, zone_id)

    INSTANCE_TUNABLES = {'name': TunableLocalizedString(description="""
            This Club's display name.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'icon': TunableIcon(tuning_group=GroupNames.UI), 'club_description': TunableLocalizedString(description="""
            This Club's description.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'initial_number_of_memebers': TunableInterval(description="""
            An interval specifying the maximum and minimum initial number of
            members, including the Club leader, this club will be created with.
            
            Maximum number of initial members corresponds to the maximum number
            of members allowed in a club.
            """, tunable_type=int, default_lower=8, default_upper=10, minimum=1, maximum=10), 'hangout': TunableVariant(description="""
            Specify where this Club regularly hangs out.
            """, no_hangout=_ClubHangoutNone.TunableFactory(), venue=_ClubHangoutVenue.TunableFactory(), lot=_ClubHangoutLot.TunableFactory(), default='no_hangout'), 'membership_criteria': TunableSet(description="""
            A set of criteria that all club members must pass to be admitted to
            and remain a member of this club.
            """, tunable=TunableClubAdmissionCriteriaVariant(), maxlength=MAX_MEMBERSHIP_CRITERIA), 'club_rules': TunableSet(description="""
            A set of rules that all club members must adhere to.
            """, tunable=TunableClubRuleSnippet(pack_safe=True), maxlength=MAX_CLUB_RULES), 'invite_only': Tunable(description="""
            If checked, this Club is invite-only and Sims cannot join unless
            they're invited to. If unchecked, Sims can join this Club without
            being asked.
            """, tunable_type=bool, default=False), 'unlocked_rewards': TunableSet(description="""
            A set of ClubRewards this club will have pre-unlocked when it's
            created.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True)), 'associated_color': OptionalTunable(TunableEnumEntry(description="""
            The color tag associated with this Club.
            """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True, tuning_group=GroupNames.CLOTHING_CHANGE)), 'uniform_male_child': OptionalTunable(TunablePackSafeResourceKey(description="""
            A uniform for male children in this club.
            """, resource_types=(sims4.resources.Types.SIMINFO,), tuning_group=GroupNames.CLOTHING_CHANGE)), 'uniform_female_child': OptionalTunable(TunablePackSafeResourceKey(description="""
            A uniform for female children in this club.
            """, resource_types=(sims4.resources.Types.SIMINFO,), tuning_group=GroupNames.CLOTHING_CHANGE)), 'uniform_male_adult': OptionalTunable(TunablePackSafeResourceKey(description="""
            A uniform for male adult-sized Sims in this club.
            """, resource_types=(sims4.resources.Types.SIMINFO,), tuning_group=GroupNames.CLOTHING_CHANGE)), 'uniform_female_adult': OptionalTunable(TunablePackSafeResourceKey(description="""
            A uniform for female adult-sized Sims in this club.
            """, resource_types=(sims4.resources.Types.SIMINFO,), tuning_group=GroupNames.CLOTHING_CHANGE)), 'club_outfit_setting': TunableEnumEntry(description="""
            The Club Outfit Setting that the group is set to when it is created.
            
            This needs to be set properly so that when a player starts a
            gathering the Sims will spin into the appropriate outfit. For 
            example if you want to create a pre-seeded club that has an outfit
            that is setup in Club CAS then this should be set to OVERRIDE. If
            instead that group is supposed to use the clubs colors then set
            this to COLOR.
            """, tunable_type=ClubOutfitSetting, default=ClubOutfitSetting.NO_OUTFIT, tuning_group=GroupNames.CLOTHING_CHANGE), 'associated_style': OptionalTunable(description="""
            If Enabled allows tuning the Style of the club outfit.
            
            You'll need to use an appropriate style Tag since Tag includes lots
            of different things. An exmaple would be Style_Boho or Style_Country.
            
            The club_outfit_setting does not need to be set to STYLE in order 
            to tune this. If this is tuned and the club_outfit_setting is not
            set to STYLE this will still show up as the default Style choice
            for the club in the UI.
            """, tunable=TunableEnumEntry(description="""
                The tag representation of the desired style. For instance
                Style_Country.
                """, tunable_type=Tag, default=Tag.INVALID, pack_safe=True, tuning_group=GroupNames.CLOTHING_CHANGE))}

    @classmethod
    def create_club(cls, leader=None, members=None, refresh_cache=True):
        club_service = services.get_club_service()
        if club_service is None:
            logger.error('Attempting to create a club {} when there is no Club Service.', cls)
            return
        if leader is not None and members is not None:
            seed_members = (leader, members)
        else:
            seed_members = None
        return club_service.create_club(club_seed=cls, seed_members=seed_members, from_load=False, refresh_cache=refresh_cache)

