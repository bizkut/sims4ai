# Decompiled with unpyc3
from __future__ import annotations
import assertions
import buffs.buff_ops
import services
import sims.gender_preference
import sims4.log
import sims4.resources
from adoption.adoption_interaction_loot import AddAdoptedSimToFamilyLootOp
from aspirations.timed_aspiration_loot_op import TimedAspirationLootOp, ChangeChildhoodInspirationCompletedStateLootOp
from aspirations.unfinished_business_loot_op import UnfinishedBusinessAspirationLootOp
from balloon.balloon_loot_ops import ShowBalloonOp
from broadcasters.broadcaster_loot_op import BroadcasterOneShotLootOp
from bucks.bucks_loot_op import BucksLoot, AwardPerkLoot, RecyclingBucksLoot
from buffs.dynamic_buff_loot_op import DynamicBuffLootOp
from business.business_ops import ModifyCustomerFlow, SetBusinessRuleComplianceState, SetRentArrearsLoot
from business.unit_rating.unit_rating_ops import ModifyDynamicUnitRatingLootOp
from careers.career_event_ops import CareerEventLootOp
from careers.career_gig_ops import AddCareerGigOp
from careers.career_ops import CareerLevelOp, CareerLootOp, CareerStayLateOp
from clans.clan_tuning import ClanLootOp
from clubs.club_ops import SetClubGatheringVibe
from crafting.crafting_loots import RefundCraftingProcessLoot, SetupCraftedObjectLoot
from crafting.food_restrictions import FoodRestrictionOp
from developmental_milestones.developmental_milestone_ops import DevelopmentalMilestoneStateChangeLootOp, DevelopmentalMilestoneReevaluateRelationshipGoalOp
from drama_scheduler.drama_node_ops import ScheduleDramaNodeLoot, CancelScheduledDramaNodeLoot
from drama_scheduler.festival_contest_ops import FestivalContestAwardWinners, FestivalContestAddScoreMultiplier
from dynasty.dynasty_loot_ops import DynastyLootOp
from ensemble.ensemble_ops import UpdateEnsemblePlumbbobTint, UpdateEnsemblePlumbbobTexture, RemoveFromEnsembleLoot
from event_testing.test_event_loots import ProcessEventOp
from event_testing.tests import TunableTestSet
from fairy.fairy_wing_ops import SetFairyWingsOnSim
from fame.fame_loot_ops import SquadLootOp
from family_tree.family_tree_forgery_ops import ForgeryRevealLootOp, SecretChildRevealLootOp, ForgeryAddAwareSimLootOp
from global_policies.global_policy_loots import GlobalPolicyAddProgress
from headlines.headline_op import HeadlineOp
from high_school_graduation.graduation_ops import GraduationUpdateSims
from holidays.holiday_loot_ops import HolidaySearchLootOp
from imaginary_friends.imaginary_friend_loot_ops import ImaginaryFriendLootOp
from interactions import ParticipantType, ParticipantTypeSingle, ParticipantTypeSingleSim
from interactions.inventory_loot import InventoryLoot
from interactions.money_payout import MoneyChange
from interactions.object_rewards import ObjectRewardsOperation
from interactions.payment.payment_loot_ops import PaymentLoot
from interactions.social.greeting_socials.greetings import GreetingLootOp
from interactions.utils import LootType
from interactions.utils.apply_loot_to_inventory_items_loot import ApplyLootToHiddenInventoryItemsLoot
from interactions.utils.apply_overlay_loot import ApplyCanvasOverlay
from interactions.utils.audio import PlayAudioOp
from interactions.utils.compressed_multiple_inventory_loot import CompressedMultipleInventoryLoot
from interactions.utils.looping_loot_op import LoopingLootOp, LoopingLootOpWithTarget
from interactions.utils.loot_basic_op import BaseLootOperation
from interactions.utils.loot_ops import LifeExtensionLootOp, StateChangeLootOp, AddTraitLootOp, RemoveTraitLootOp, HouseholdFundsInterestLootOp, FireLootOp, UnlockLootOp, DialogLootOp, FireDeactivateSprinklerLootOp, ExtinguishNearbyFireLootOp, AwardWhimBucksLootOp, DiscoverClueLootOp, BreakThroughLootOperation, NewCrimeLootOp, RemoveNotebookEntry, DestroyObjectsFromInventoryLootOp, DestroyTargetObjectsLootOp, LockDoor, SetAccountGameplayDataOp, UnlockDoor, SummonNPC, TravelToTargetSim, UnlockHiddenAspirationTrack, SetPrimaryAspirationTrack, IncrementCommunityChallengeCount, SlotObjects, DoNothingLootOp, ResetAspiration, RefreshInventoryItemsDecayModifiers, ForceSpawnObjects, PutNearLoot, SimInteractionDialogLootOp, AddTraitListLootOp, SimInteractionLootOp, RemoveSimInfoPermanently
from interactions.utils.object_fashion_marketplace_loot import ObjectFashionMarketplaceLootOp
from interactions.utils.object_marketplace_loot import ObjectMarketplaceLootOp
from interactions.utils.reactions import ReactionLootOp
from interactions.utils.visual_effect import PlayVisualEffectLootOp, PlayVFXOnObjectsWithTagsLootOp
from kingdom.kingdom_loot_ops import KingdomLootOp
from laundry.laundry_loots import GenerateClothingPile
from loot_generic.loot_action_scored_picker import ScoredLootActionPicker
from luck.luck_config import LuckConfig
from luck.luck_option import TunableLuckOptionData
from luck.luck_service import LuckOption
from multi_unit.multi_unit_loot_ops import SetMultiUnitEventOutcomeLoot, EvictionLootOp
from narrative.narrative_loot_ops import NarrativeLootOp, NarrativeGroupProgression
from notebook.notebook_entry_ops import NotebookEntryLootOp
from objects.animals.animal_loot_ops import AnimalLootOp, UpdateAnimalPreferenceKnowledgeLootOp
from objects.components import game_component
from objects.components.heirloom_component import SetHeirloomObjectLootOp, ClearHeirloomObjectLootOp
from objects.components.hidden_inventory_tuning import HiddenInventoryTransferLoot
from objects.components.linked_object_component import UpdateLinkedObjectComponentOp
from objects.components.name_component import NameResetLootOp, TransferNameLootOp, SetNameFromObjectRelationship
from objects.components.object_relationship_component import ObjectRelationshipLootOp
from objects.components.ownable_component import TransferOwnershipLootOp
from objects.components.stored_object_info_component import StoreObjectInfoLootOp, RemoveObjectInfoLootOp
from objects.components.stored_sim_info_component import TransferStoredSimInfo, RemoveSimInfoLootOp, StoreSimInfoLootOp, StoreSimInfoLootOpWithFilter
from objects.components.tooltip_component import TransferCustomTooltip
from objects.components.transfer_painting_state import TransferPaintingStateLoot
from objects.components.utils.lost_and_found_op import LostAndFoundOp
from objects.gardening.gardening_loot_ops import CreatePlantAtLocationLootOperation, FertilizeAll
from objects.lighting.lighting_utils import LightingOp
from objects.object_creation import ObjectCreationOp
from objects.object_tag_tuning import ApplyTagsToObject
from objects.puddles.puddle_loot_op import CreatePuddlesLootOp
from organizations.organization_loot_ops import OrganizationMembershipLoot
from pets.missing_pet_tuning import MakePetMissing, PostMissingPetAlert
from reincarnation.reincarnation_loot_ops import ReincarnationLootOp
from relationships.attraction_ops import RefreshAttractionLootOp
from relationships.relationship_bit_add import RelationshipBitOnFilteredSims
from relationships.relationship_bit_change import RelationshipBitChange
from relationships.relationship_knowledge_ops import ConfrontOtherSimSecretOp, KnowOtherSimTraitOp, KnowOtherSimCareerOp, KnowOtherSimNetWorthOp, KnowOtherSimsStat, KnowOtherSimMajorOp, KnowOtherSimRelationshipStatusOp, KnowOtherSimSexualOrientationOp, KnowOtherSimSecretOp, KnowOtherSimRelTrackOp, ParticipantTypeSimSecrets, RelationshipExpectationsOp
from relationships.relationship_lock_change import UnlockRelationshipBitLock
from relics.relic_loot import AddRelicCombo
from restaurants.restaurant_ops import ClaimRestaurantTable, ClaimRestaurantSeat, ReleaseRestaurantTable, RestaurantExpediteGroupOrder
from rewards.cas_part_loot_op import CASUnlockLootOp, StoreCASPartsLootOp
from rewards.reward_operation import RewardOperation
from routing.object_routing.set_routing_info_and_state_op import SetRoutingInfoAndStateOp
from routing.path_planner.path_plan_loots import UpdateAllowedWadingDepths
from services.roommate_service_utils.roommate_loot_ops import RoommateLootOp
from sickness.sickness_loot_ops import GiveSicknessLootOp, RemoveSicknessLootOp
from sims.body_type_level.body_type_level_loot import SetBodyTypeToPreferredLevel
from sims.favorites.favorites_loot import SetFavoriteLootOp
from sims.ghost_powers.ghost_powers_loot_ops import GhostBurnoutCooldownShaderLootOp
from sims.household_utilities.utility_loot_op import UtilityModifierOp, UtilityUsageOp
from sims.object_knowledge.object_knowledge_loot_ops import AddObjectKnowledgeLootOp
from sims.secrets.sim_secret_loot_ops import ScandalSecretLootActions, RemoveChildFromHouseholdLootAction, SetSimToDeceasedLootAction, DiscoverFamilySecretLootAction
from sims.sim_creation import CreateSimLootOp
from sims.university.university_loot_ops import UniversityCourseGradeNotification, UniversityLootOp, ShowHighChanceScholarshipsLoot, ApplyForScholarshipLoot, GetScholarshipStatusLoot, ShowScholarshipDynamicSignLoot, ScholarshipActionLoot
from sims4.random import pop_weighted
from sims4.sim_irq_service import yield_to_irq
from sims4.tuning.instances import TunedInstanceMetaclass, HashedTunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableList, Tunable, TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableTuple, TunableReference, OptionalTunable
from sims4.utils import blueprintmethod, constproperty
from situations.complex.mother_plant_battle_ops import MotherplantBattleSituationStateChange
from situations.service_npcs.butler.butler_loot_ops import ButlerSituationStateChange
from situations.situation_ops import SetSituationSpecialObjectLootOp, CancelSituationGoal
from situations.tunable import CreateSituationLootOp, DestroySituationLootOp, EndCustomScheduleLootOp
from small_business.small_business_customer_loot_ops import SmallBusinessCustomerSituationStateChange
from small_business.small_business_loot_ops import SmallBusinessSetAttendanceModeLootOp, RegisterSmallBusinessLootOp, SmallBusinessOpenLootOp, SmallBusinessCloseLootOp, SmallBusinessSetLightRetailModeLootOp, SellSmallBusinessLootOp, TransferSmallBusinessLootOp, SmallBusinessSetMarkupLootOp
from social_media.social_media_loot import SocialMediaPostLoot, SocialMediaReactionLoot, SocialMediaAddFriendLoot
from statistics.statistic_ops import TunableStatisticChange, SkillEffectivenessLoot, DynamicSkillLootOp, NormalizeStatisticsOp, StatisticOperation, DynamicVariantSkillLootOp
from story_progression.story_progression_loot import SeedStoryArc
from tattoo.show_check_tattoo_notification_loot_op import ShowCheckTattooNotification
from tattoo.tattoo_loot_op import TrackTattooOp, SetQualityTattooOp, StorePickedTattooOp
from topics.tunable import TopicUpdate
from traits.gameplay_object_preference_loot import AddGameplayObjectPreferenceLootOp
from tunable_multiplier import TunableMultiplier
from typing import TYPE_CHECKING
from weather.weather_loot_ops import WeatherSetOverrideForecastLootOp, WeatherStartEventLootOp, WeatherSetSeasonLootOp
from whims.whim_loot_ops import RefreshWhimsLootOp, PushWhimsetLootOp
from wills.will_loot_ops import WillLootOp
from world.floor_feature_loot import FloorFeatureRemoveOp
from world.lot_level_loot import SetDustOverlayOp, ApplyLootToLotLevel, PlayAudioStingOnLotLevel, ApplyLootToAllLotLevels
if TYPE_CHECKING:
    from typing import *
    from event_testing.resolver import Resolver
logger = sims4.log.Logger('Interactions')

class LootOperationList:

    def __init__(self, resolver, loot_list):
        self._loot_actions = tuple(loot_list)
        self._resolver = resolver

    def apply_operations(self):
        for loot_action in self._loot_actions:
            yield_to_irq()
            loot_action.apply_to_resolver(self._resolver)

class LootActionVariant(TunableVariant):

    def __init__(self, *args, statistic_pack_safe=False, **kwargs):
        super().__init__(*args, actions=TunableReference(description="""
                Apply a set of loot operations.
                """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True), add_adopted_sim_to_family=AddAdoptedSimToFamilyLootOp.TunableFactory(), add_career_gig=AddCareerGigOp.TunableFactory(), add_gameplay_object_preference=AddGameplayObjectPreferenceLootOp.TunableFactory(), add_relic_combo=AddRelicCombo.TunableFactory(), animal_loot=AnimalLootOp.TunableFactory(target_participant_type_options={'description': """
                    The participant type to target.
                    """, 'participant_type_enum': ParticipantTypeSingle, 'default_participant': ParticipantTypeSingle.Object}), apply_canvas_overlay=ApplyCanvasOverlay.TunableFactory(), apply_loot_to_all_lot_level_objects=ApplyLootToAllLotLevels.TunableFactory(), apply_loot_to_hidden_inventory_items=ApplyLootToHiddenInventoryItemsLoot.TunableFactory(), apply_loot_to_lot_level_objects=ApplyLootToLotLevel.TunableFactory(), apply_tags_to_object=ApplyTagsToObject.TunableFactory(), audio=PlayAudioOp.TunableFactory(), award_perk=AwardPerkLoot.TunableFactory(), award_whim_bucks=AwardWhimBucksLootOp.TunableFactory(), body_type_to_preferred_level=SetBodyTypeToPreferredLevel.TunableFactory(), breakthrough_moment=BreakThroughLootOperation.TunableFactory(), bucks_loot=BucksLoot.TunableFactory(), buff=buffs.buff_ops.BuffOp.TunableFactory(), buff_removal=buffs.buff_ops.BuffRemovalOp.TunableFactory(), buff_transfer=buffs.buff_ops.BuffTransferOp.TunableFactory(target_participant_type_options={'description': """
                    Buffs are transferred from this Sim to the Subject.
                    """, 'default_participant': ParticipantType.Actor}), business_modify_customer_flow=ModifyCustomerFlow.TunableFactory(), butler_state_change=ButlerSituationStateChange.TunableFactory(), cancel_scheduled_drama_node=CancelScheduledDramaNodeLoot.TunableFactory(), cancel_situation_goal=CancelSituationGoal.TunableFactory(), career_event_loot=CareerEventLootOp.TunableFactory(), career_level=CareerLevelOp.TunableFactory(), career_loot=CareerLootOp.TunableFactory(career_options={'pack_safe': True}), career_stay_late=CareerStayLateOp.TunableFactory(), cas_unlock=CASUnlockLootOp.TunableFactory(), change_childhood_inspiration_completed_state=ChangeChildhoodInspirationCompletedStateLootOp.TunableFactory(), claim_seat=ClaimRestaurantSeat.TunableFactory(), claim_table=ClaimRestaurantTable.TunableFactory(), clan_loot=ClanLootOp.TunableFactory(), clear_heirloom_object=ClearHeirloomObjectLootOp.TunableFactory(), close_small_business=SmallBusinessCloseLootOp.TunableFactory(), compressed_multiple_inventory_loot=CompressedMultipleInventoryLoot.TunableFactory(), confront_other_sims_secret=ConfrontOtherSimSecretOp.TunableFactory(subject_participant_type_options={'description': """
                    The Sim who is about to confront another sim.
                    """}, target_participant_type_options={'description': """
                    The Sim with an unconfronted secret.
                    """, 'default_participant': ParticipantType.TargetSim, 'participant_type_enum': ParticipantTypeSingleSim}), create_notebook_entry=NotebookEntryLootOp.TunableFactory(), create_object=ObjectCreationOp.TunableFactory(), create_plant=CreatePlantAtLocationLootOperation.TunableFactory(), create_puddles=CreatePuddlesLootOp.TunableFactory(target_participant_type_options={'description': """
                    The participant of the interaction whom the puddle
                    should be placed near.
                    """, 'default_participant': ParticipantType.Object}), create_sim=CreateSimLootOp.TunableFactory(), create_situation=CreateSituationLootOp.TunableFactory(), custom_tooltip_transfer=TransferCustomTooltip.TunableFactory(), destroy_objects_from_inventory=DestroyObjectsFromInventoryLootOp.TunableFactory(), destroy_situation=DestroySituationLootOp.TunableFactory(), destroy_target_objects=DestroyTargetObjectsLootOp.TunableFactory(), developmental_milestone_state_change=DevelopmentalMilestoneStateChangeLootOp.TunableFactory(), discover_clue=DiscoverClueLootOp.TunableFactory(), dynamic_buff_loot=DynamicBuffLootOp.TunableFactory(), dynamic_skill_loot=DynamicSkillLootOp.TunableFactory(locked_args={'exclusive_to_owning_si': False}), dynamic_variant_skill_loot=DynamicVariantSkillLootOp.TunableFactory(), end_custom_schedule_loot=EndCustomScheduleLootOp.TunableFactory(), dynasty=DynastyLootOp.TunableFactory(), event=ProcessEventOp.TunableFactory(), evict_tenant=EvictionLootOp.TunableFactory(), extinguish_nearby_fire=ExtinguishNearbyFireLootOp.TunableFactory(), fertilize_all=FertilizeAll.TunableFactory(), festival_contest_add_score_multiplier=FestivalContestAddScoreMultiplier.TunableFactory(), festival_contest_get_reward=FestivalContestAwardWinners.TunableFactory(), fire=FireLootOp.TunableFactory(), fire_clean_scorch=FloorFeatureRemoveOp.TunableFactory(), fire_deactivate_sprinkler=FireDeactivateSprinklerLootOp.TunableFactory(), fix_gender_preference=sims.gender_preference.GenderPreferenceOp.TunableFactory(), food_restriction_loot=FoodRestrictionOp.TunableFactory(), force_spawn_objects=ForceSpawnObjects.TunableFactory(), forgery_add_aware_sim=ForgeryAddAwareSimLootOp.TunableFactory(), forgery_reveal=ForgeryRevealLootOp.TunableFactory(), game_over=game_component.GameOver.TunableFactory(), generate_clothing_pile=GenerateClothingPile.TunableFactory(), ghost_power_burnout_loot=GhostBurnoutCooldownShaderLootOp.TunableFactory(), give_sickness=GiveSicknessLootOp.TunableFactory(), global_policy_add_progress=GlobalPolicyAddProgress.TunableFactory(locked_args={'text': None}), graduation=GraduationUpdateSims.TunableFactory(), greeting=GreetingLootOp.TunableFactory(), headline_loot=HeadlineOp.TunableFactory(), hidden_inventory_transfer=HiddenInventoryTransferLoot.TunableFactory(), holiday_search_loot=HolidaySearchLootOp.TunableFactory(target_participant_type_options={'description': """
                    The object being searched during the active holiday.
                    """, 'default_participant': ParticipantType.Object}), imaginary_friend=ImaginaryFriendLootOp.TunableFactory(), increment_community_challenge_count=IncrementCommunityChallengeCount.TunableFactory(), interaction=SimInteractionLootOp.TunableFactory(), interest_income=HouseholdFundsInterestLootOp.TunableFactory(), inventory_loot=InventoryLoot.TunableFactory(subject_participant_type_options={'description': """
                     The participant type who has the inventory that the
                     object goes into during this loot.
                     """, 'optional': True}, target_participant_type_options={'description': """
                    The participant type of the object which would get to
                    switch inventory in the loot
                    """, 'default_participant': ParticipantType.CarriedObject}), kingdom=KingdomLootOp.TunableFactory(), know_other_sims_career=KnowOtherSimCareerOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_major=KnowOtherSimMajorOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_net_worth=KnowOtherSimNetWorthOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_rel_track=KnowOtherSimRelTrackOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_relationship_status=KnowOtherSimRelationshipStatusOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_secret=KnowOtherSimSecretOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim, 'participant_type_enum': ParticipantTypeSimSecrets}), know_other_sims_sexual_orientation=KnowOtherSimSexualOrientationOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_statistics=KnowOtherSimsStat.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), know_other_sims_trait=KnowOtherSimTraitOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim}), life_extension=LifeExtensionLootOp.TunableFactory(), lighting_loot=LightingOp.TunableFactory(), lock_door=LockDoor.TunableFactory(), looping_loot_ops=LoopingLootOp.TunableFactory(), looping_loot_ops_with_target=LoopingLootOpWithTarget.TunableFactory(target_participant_type_options={'default_participant': ParticipantType.Actor}), lost_and_found=LostAndFoundOp.TunableFactory(), make_pet_missing=MakePetMissing.TunableFactory(), modify_dynamic_unit_rating=ModifyDynamicUnitRatingLootOp.TunableFactory(), money_loot=MoneyChange.TunableFactory(), motherplant_battle_change=MotherplantBattleSituationStateChange.TunableFactory(), name_reset=NameResetLootOp.TunableFactory(), narrative=NarrativeLootOp.TunableFactory(), narrative_progression=NarrativeGroupProgression.TunableFactory(), new_crime=NewCrimeLootOp.TunableFactory(), normalize_stat=NormalizeStatisticsOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim from which to transfer the listed stats from.
                    """, 'default_participant': ParticipantType.Actor}), notification_and_dialog=DialogLootOp.TunableFactory(), object_fashion_marketplace=ObjectFashionMarketplaceLootOp.TunableFactory(), object_marketplace=ObjectMarketplaceLootOp.TunableFactory(), object_relationship=ObjectRelationshipLootOp.TunableFactory(target_participant_type_options={'description': """
                    The object whose relationship to modify.
                    """, 'default_participant': ParticipantType.Object}), object_rewards=ObjectRewardsOperation.TunableFactory(), object_knowledge=AddObjectKnowledgeLootOp.TunableFactory(), oneshot_broadcaster=BroadcasterOneShotLootOp.TunableFactory(), open_small_business=SmallBusinessOpenLootOp.TunableFactory(), organization_membership_loot=OrganizationMembershipLoot.TunableFactory(), payment_loot=PaymentLoot.TunableFactory(), play_audio_on_lot_level=PlayAudioStingOnLotLevel.TunableFactory(), play_vfx_on_objects_with_tags=PlayVFXOnObjectsWithTagsLootOp.TunableFactory(), post_missing_pet_alert=PostMissingPetAlert.TunableFactory(), push_whimset=PushWhimsetLootOp.TunableFactory(), put_near=PutNearLoot.TunableFactory(), reaction=ReactionLootOp.TunableFactory(), reincarnation=ReincarnationLootOp.TunableFactory(), recycling_bucks_loot=RecyclingBucksLoot.TunableFactory(), reevaluate_relationship_goal=DevelopmentalMilestoneReevaluateRelationshipGoalOp.TunableFactory(), refresh_attraction=RefreshAttractionLootOp.TunableFactory(), refresh_inventory_items_decay_modifiers=RefreshInventoryItemsDecayModifiers.TunableFactory(), refresh_whims=RefreshWhimsLootOp.TunableFactory(), refund_crafting_process=RefundCraftingProcessLoot.TunableFactory(), register_small_business=RegisterSmallBusinessLootOp.TunableFactory(), relationship_bits_lock=UnlockRelationshipBitLock.TunableFactory(), relationship_bits_loot=RelationshipBitChange.TunableFactory(description='A list of relationship bit operations to perform'), relationship_bits_with_filter=RelationshipBitOnFilteredSims.TunableFactory(), relationship_expectations=RelationshipExpectationsOp.TunableFactory(target_participant_type_options={'description': """
                    The Sim with the relationship expectation(s) to learn or change.
                    """, 'default_participant': ParticipantType.TargetSim}), release_table=ReleaseRestaurantTable.TunableFactory(), remove_child_from_household=RemoveChildFromHouseholdLootAction.TunableFactory(), remove_from_ensemble=RemoveFromEnsembleLoot.TunableFactory(), remove_notebook_entry=RemoveNotebookEntry.TunableFactory(), remove_object_info=RemoveObjectInfoLootOp.TunableFactory(), remove_sickness=RemoveSicknessLootOp.TunableFactory(), remove_sim_info_permanently=RemoveSimInfoPermanently.TunableFactory(), remove_stored_sim_info=RemoveSimInfoLootOp.TunableFactory(), reset_aspiration=ResetAspiration.TunableFactory(), reset_game=game_component.ResetGame.TunableFactory(), reset_high_score=game_component.ResetHighScore.TunableFactory(), restaurant_expedite_order=RestaurantExpediteGroupOrder.TunableFactory(), reward=RewardOperation.TunableFactory(), roommate_ops=RoommateLootOp.TunableFactory(), scandal_secret_loot=ScandalSecretLootActions.TunableFactory(target_participant_type_options={'description': """
                    The Sim or Sims whose information the subject Sim is learning.
                    """, 'default_participant': ParticipantType.TargetSim, 'optional': True}), secret_child_reveal=SecretChildRevealLootOp.TunableFactory(), secret_discovery_in_family=DiscoverFamilySecretLootAction.TunableFactory(), schedule_drama_node=ScheduleDramaNodeLoot.TunableFactory(), scheduled_delivery=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('ScheduledDeliveryLoot',)), scholarship_action_loot=ScholarshipActionLoot.TunableFactory(), scholarship_apply_loot=ApplyForScholarshipLoot.TunableFactory(), scholarship_get_status_loot=GetScholarshipStatusLoot.TunableFactory(), scholarship_show_high_chance_loot=ShowHighChanceScholarshipsLoot.TunableFactory(), scholarship_show_info_sign=ShowScholarshipDynamicSignLoot.TunableFactory(), scored_loot_picker=ScoredLootActionPicker.TunableFactory(), seed_story_arc=SeedStoryArc.TunableFactory(), sell_small_business=SellSmallBusinessLootOp.TunableFactory(), set_account_gameplay_data=SetAccountGameplayDataOp.TunableFactory(), set_business_rule_compliance_state=SetBusinessRuleComplianceState.TunableFactory(), set_club_gathering_vibe=SetClubGatheringVibe.TunableFactory(), set_dust_overlay=SetDustOverlayOp.TunableFactory(), set_fairy_wings_on_sim=SetFairyWingsOnSim.TunableFactory(), set_favorite=SetFavoriteLootOp.TunableFactory(target_participant_type_options={'optional': True}), set_game_outcome=game_component.SetGameOutcome.TunableFactory(), set_heirloom_object=SetHeirloomObjectLootOp.TunableFactory(), set_multi_unit_event_outcome=SetMultiUnitEventOutcomeLoot.TunableFactory(), set_name_from_object_relationship=SetNameFromObjectRelationship.TunableFactory(), set_primary_aspiration_track=SetPrimaryAspirationTrack.TunableFactory(), set_rent_arrears=SetRentArrearsLoot.TunableFactory(), set_routing_info_and_state=SetRoutingInfoAndStateOp.TunableFactory(), set_sim_to_deceased=SetSimToDeceasedLootAction.TunableFactory(), set_situation_special_object=SetSituationSpecialObjectLootOp.TunableFactory(), setup_crafted_object=SetupCraftedObjectLoot.TunableFactory(), setup_game=game_component.SetupGame.TunableFactory(), show_balloon=ShowBalloonOp.TunableFactory(), show_check_tattoo_notification=ShowCheckTattooNotification.TunableFactory(), sim_interaction_dialog=SimInteractionDialogLootOp.TunableFactory(), skill_effectiveness=SkillEffectivenessLoot.TunableFactory(), slot_objects=SlotObjects.TunableFactory(), small_business_customer_state_change=SmallBusinessCustomerSituationStateChange.TunableFactory(), small_business_set_attendance_mode=SmallBusinessSetAttendanceModeLootOp.TunableFactory(), small_business_set_light_retail_mode=SmallBusinessSetLightRetailModeLootOp.TunableFactory(), small_business_set_markup=SmallBusinessSetMarkupLootOp.TunableFactory(), small_business_transfer_business_to=TransferSmallBusinessLootOp.TunableFactory(), social_media_add_friend=SocialMediaAddFriendLoot.TunableFactory(), social_media_post=SocialMediaPostLoot.TunableFactory(), social_media_reaction=SocialMediaReactionLoot.TunableFactory(), squad_loot=SquadLootOp.TunableFactory(), state_change=StateChangeLootOp.TunableFactory(), statistics=TunableStatisticChange(statistic_override=StatisticOperation.get_statistic_override(pack_safe=statistic_pack_safe)), store_cas_parts=StoreCASPartsLootOp.TunableFactory(), store_object_info=StoreObjectInfoLootOp.TunableFactory(), store_sim_info=StoreSimInfoLootOp.TunableFactory(), store_sim_info_with_filter=StoreSimInfoLootOpWithFilter.TunableFactory(), stored_sim_info_transfer=TransferStoredSimInfo.TunableFactory(), summon_npc=SummonNPC.TunableFactory(), take_turn=game_component.TakeTurn.TunableFactory(), team_score=game_component.TeamScore.TunableFactory(), team_score_points=game_component.TeamScorePoints.TunableFactory(), timed_aspiration=TimedAspirationLootOp.TunableFactory(), topic_loot=TopicUpdate.TunableFactory(target_participant_type_options={'optional': True}), track_tattoo=TrackTattooOp.TunableFactory(), tattoo_set_quality=SetQualityTattooOp.TunableFactory(), tattoo_store_picked_tatoo=StorePickedTattooOp.TunableFactory(), trait_add=AddTraitLootOp.TunableFactory(), trait_list_add=AddTraitListLootOp.TunableFactory(), trait_remove=RemoveTraitLootOp.TunableFactory(), transfer_name_loot=TransferNameLootOp.TunableFactory(), transfer_ownership=TransferOwnershipLootOp.TunableFactory(), transfer_painting_state=TransferPaintingStateLoot.TunableFactory(), travel_to_target_sim=TravelToTargetSim.TunableFactory(), university_course_grade_notification=UniversityCourseGradeNotification.TunableFactory(), university_loot=UniversityLootOp.TunableFactory(), unfinished_business_loot=UnfinishedBusinessAspirationLootOp.TunableFactory(), unlock_door=UnlockDoor.TunableFactory(), unlock_hidden_aspiration_track=UnlockHiddenAspirationTrack.TunableFactory(), unlock_item=UnlockLootOp.TunableFactory(), update_allowed_wading_depths=UpdateAllowedWadingDepths.TunableFactory(), update_animal_preference_knowledge=UpdateAnimalPreferenceKnowledgeLootOp.TunableFactory(), update_ensemble_plumbbob_texture=UpdateEnsemblePlumbbobTexture.TunableFactory(), update_ensemble_plumbbob_tint=UpdateEnsemblePlumbbobTint.TunableFactory(), update_linked_object_component=UpdateLinkedObjectComponentOp.TunableFactory(), utility=UtilityModifierOp.TunableFactory(), utility_usage=UtilityUsageOp.TunableFactory(), vfx=PlayVisualEffectLootOp.TunableFactory(), weather_set_override_forecast=WeatherSetOverrideForecastLootOp.TunableFactory(locked_args={'subject': ParticipantType.Actor}), weather_set_season=WeatherSetSeasonLootOp.TunableFactory(locked_args={'subject': ParticipantType.Actor}), weather_start_event=WeatherStartEventLootOp.TunableFactory(locked_args={'subject': ParticipantType.Actor}), will_loot=WillLootOp.TunableFactory(), **kwargs)

class LootActions(HasTunableSingletonFactory, AutoFactoryInit, TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACTION)):
    INSTANCE_TUNABLES = {'run_test_first': Tunable(description="""
           If left unchecked, iterate over the actions and if its test succeeds
           apply the action at that moment.
           
           If checked, run through all the loot actions and collect all actions
           that passes their test.  Then apply all the actions that succeeded.
           """, tunable_type=bool, default=False), 'loot_actions': TunableList(description="""
           List of loots operations that will be awarded.
           """, tunable=LootActionVariant(statistic_pack_safe=True)), 'tests': TunableTestSet(description="""
           Tests to run before applying any of the loot actions.
           
           These are run before run_test_first is evaluated so it will not
           affect these tests.
           """)}
    FACTORY_TUNABLES = INSTANCE_TUNABLES
    _simoleon_loot = None

    @blueprintmethod
    def _tuning_loaded_callback(self):
        for action in self.loot_actions:
            if hasattr(action, 'get_simoleon_delta'):
                if self._simoleon_loot is None:
                    self._simoleon_loot = []
                self._simoleon_loot.append(action)

    @blueprintmethod
    def _verify_tuning_callback(self):
        self._validate_recursion()

    @blueprintmethod
    @assertions.not_recursive
    def _validate_recursion(self):
        for action in self.loot_actions:
            if action.loot_type == LootType.ACTIONS:
                try:
                    action._validate_recursion()
                except AssertionError:
                    logger.error('{} is an action in {} but that creates a circular dependency', action, self, owner='epanero')

    @constproperty
    def loot_type():
        return LootType.ACTIONS

    @blueprintmethod
    def get_possible_actions(self, resolver:'Resolver') -> 'List[LootActionVariant]':
        if self.tests and not self.tests.run_tests(resolver):
            return []
        valid_actions = []
        for action in self.loot_actions:
            if action.loot_type == LootType.ACTIONS:
                if action.has_possible_actions(resolver):
                    valid_actions.append(action)
                    if action.test_resolver(resolver):
                        valid_actions.append(action)
            elif action.test_resolver(resolver):
                valid_actions.append(action)
        return valid_actions

    @blueprintmethod
    def has_possible_actions(self, resolver:'Resolver') -> 'bool':
        return len(self.get_possible_actions(resolver)) > 0

    @blueprintmethod
    def get_simoleon_delta(self, *args, **kwargs):
        total_funds_category = None
        total_funds_delta = 0
        if self._simoleon_loot is not None:
            for action in self._simoleon_loot:
                (funds_delta, funds_category) = action.get_simoleon_delta(*args, **kwargs)
                if funds_category is not None:
                    total_funds_category = funds_category
                total_funds_delta += funds_delta
        return (total_funds_delta, total_funds_category)

    @blueprintmethod
    def get_loot_ops_gen(self, resolver=None, **kwargs):
        if resolver is not None and self.tests and not self.tests.run_tests(resolver):
            return
        if resolver is None or not self.run_test_first:
            are_actions_tested = False
            actions_to_yield = self.loot_actions
        else:
            are_actions_tested = True
            actions_to_yield = self.get_possible_actions(resolver)
        for action in actions_to_yield:
            if action.loot_type == LootType.ACTIONS:
                yield from action.get_loot_ops_gen(resolver=resolver, **kwargs)
            else:
                yield (action, are_actions_tested)

    @blueprintmethod
    def apply_to_resolver_and_get_display_texts(self, resolver):
        display_texts = []
        for (action, test_ran) in self.get_loot_ops_gen(resolver=resolver):
            try:
                logger.info('Action applied: {}', action)
                (success, _) = action.apply_to_resolver(resolver, skip_test=test_ran)
                if success:
                    display_texts.append(action.get_display_text(resolver=resolver))
            except Exception as ex:
                logger.exception('Exception when applying action {} for loot {}', action, self)
                raise ex
        return display_texts

    @blueprintmethod
    def apply_to_resolver(self, resolver, skip_test=False):
        for (action, test_ran) in self.get_loot_ops_gen(resolver):
            try:
                action.apply_to_resolver(resolver, skip_test=test_ran)
            except Exception as ex:
                logger.exception('Exception when applying action {} for loot {}', action, self)
                raise ex

LootActions.TunableFactory(description='[rez] <Unused>')

class WeightedSingleSimLootActions(HasTunableSingletonFactory, AutoFactoryInit, TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACTION)):
    INSTANCE_TUNABLES = {'loot_actions': TunableList(description="""
            A list of weighted Loot Actions that operate only on one Sim.
            """, tunable=TunableTuple(buff_loot=DynamicBuffLootOp.TunableFactory(), weight=Tunable(description="""
                    Accompanying weight of the loot.
                    """, tunable_type=int, default=1)))}

    def __iter__(self):
        return iter(self.loot_actions)

    @blueprintmethod
    def pick_loot_op(self):
        weighted_loots = [(loot.weight, loot.buff_loot) for loot in self.loot_actions]
        loot_op = sims4.random.weighted_random_item(weighted_loots)
        return loot_op

class RandomWeightedLoot(HasTunableSingletonFactory, AutoFactoryInit, TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACTION)):
    INSTANCE_TUNABLES = {'random_loot_actions': TunableList(description="""
            List of weighted loot actions that can be run.
            """, tunable=TunableTuple(description="""
                Weighted actions that will be randomly selected when
                the loot is executed.  The loots will be tested
                before running to guarantee the random action is valid. 
                """, action=LootActionVariant(do_nothing=DoNothingLootOp.TunableFactory(), statistic_pack_safe=True), weight=TunableMultiplier.TunableFactory(description="""
                    The weight of this potential initial moment relative
                    to other items within this list.
                    """), luck_option_config=TunableLuckOptionData())), '_luck_tuning': OptionalTunable(description="""
            If enabled, we will use luck to influence which
            random loot actions we apply.
            """, tunable=LuckConfig.TunableFactory()), 'tests': TunableTestSet(description="""
            Tests to run before applying any of the loot actions.
            """)}
    _simoleon_loot = None

    @blueprintmethod
    def _tuning_loaded_callback(self):
        self._uses_luck = self._luck_tuning is not None
        for random_action in self.random_loot_actions:
            if hasattr(random_action.action, 'get_simoleon_delta'):
                if self._simoleon_loot is None:
                    self._simoleon_loot = []
                self._simoleon_loot.append(random_action.action)

    @constproperty
    def loot_type():
        return LootType.ACTIONS

    @blueprintmethod
    def _verify_tuning_callback(self) -> 'None':
        self._validate_recursion()

    @blueprintmethod
    @assertions.not_recursive
    def _validate_recursion(self):
        for random_action in self.random_loot_actions:
            if random_action.action is not None and random_action.action.loot_type == LootType.ACTIONS:
                try:
                    random_action.action._validate_recursion()
                except AssertionError:
                    logger.error('{} is an action in {} but that creates a circular dependency', random_action.action, self, owner='Tuning')

    @blueprintmethod
    def get_possible_actions(self, resolver:'Resolver') -> 'List[LootActionVariant]':
        if self.tests and not self.tests.run_tests(resolver):
            return []
        valid_actions = []
        for random_action in self.random_loot_actions:
            action = random_action.action
            if action.loot_type == LootType.ACTIONS:
                if action.has_possible_actions(resolver):
                    valid_actions.append(action)
                    if random_action.action.test_resolver(resolver):
                        valid_actions.append(action)
            elif random_action.action.test_resolver(resolver):
                valid_actions.append(action)
        return valid_actions

    @blueprintmethod
    def has_possible_actions(self, resolver:'Resolver') -> 'bool':
        return len(self.get_possible_actions(resolver)) > 0

    @blueprintmethod
    def _get_luck_actions(self, resolver:'Optional[Resolver]'=None) -> 'List[LootActionVariant]':
        weighted_actions = []
        for random_action in self.random_loot_actions:
            action = random_action.action
            if action is None:
                continue
            weight = random_action.weight.get_multiplier(resolver)
            luck_option = LuckOption(weight, random_action.luck_option_config.player_perception, action, show_luck_impacts=random_action.luck_option_config.show_impacts)
            weighted_actions.append(luck_option)
        luck_service = services.get_luck_service()
        actions_to_return = []
        if luck_service is not None:
            result = luck_service.choose_with_luck(self, weighted_actions, resolver, self._luck_tuning)
            selected_action = result.selected_data
            if result.should_show_impacts:
                actions_to_return.append(result.luck_level.impact_loot)
                actions_to_return.extend(self._luck_tuning.loot_actions)
            if selected_action is not None:
                actions_to_return.append(selected_action)
        return actions_to_return

    @blueprintmethod
    def get_loot_ops_gen(self, resolver:'Resolver'=None, auto_select:'bool'=True) -> 'Iterator[Tuple[BaseLootOperation, bool]]':
        if resolver is not None and self.tests and not self.tests.run_tests(resolver):
            return
        if not auto_select:
            yield (self, False)
            return
        if resolver is None:
            are_actions_tested = False
            actions_to_yield = [item.action for item in self.random_loot_actions]
        elif self._uses_luck and services.get_luck_service() is not None:
            are_actions_tested = True
            actions_to_yield = self._get_luck_actions(resolver)
        else:
            are_actions_tested = True
            actions_to_yield = []
            weighted_random_actions = [(ra.weight.get_multiplier(resolver), ra.action) for ra in self.random_loot_actions]
            while weighted_random_actions:
                potential_action_index = sims4.random.weighted_random_index(weighted_random_actions)
                if potential_action_index is None:
                    return
                potential_action = weighted_random_actions.pop(potential_action_index)[1]
                if potential_action is None:
                    continue
                if potential_action.loot_type == LootType.ACTIONS:
                    valid_actions = potential_action.get_possible_actions(resolver)
                    if valid_actions:
                        actions_to_yield = (potential_action,)
                        break
                        if potential_action.loot_type == LootType.BUFF:
                            if potential_action.buff is not None and potential_action.buff.buff_type is not None and potential_action.test_resolver(resolver):
                                actions_to_yield = (potential_action,)
                                break
                        elif potential_action.test_resolver(resolver):
                            actions_to_yield = (potential_action,)
                            break
                        for action in actions_to_yield:
                            if action.loot_type == LootType.ACTIONS:
                                yield from action.get_loot_ops_gen(resolver=resolver)
                            else:
                                yield (action, are_actions_tested)
                    actions_to_yield = (potential_action,)
                    break
                elif potential_action.loot_type == LootType.BUFF:
                    if potential_action.buff is not None and potential_action.buff.buff_type is not None and potential_action.test_resolver(resolver):
                        actions_to_yield = (potential_action,)
                        break
                elif potential_action.test_resolver(resolver):
                    actions_to_yield = (potential_action,)
                    break
        for action in actions_to_yield:
            if action.loot_type == LootType.ACTIONS:
                yield from action.get_loot_ops_gen(resolver=resolver)
            else:
                yield (action, are_actions_tested)

    @blueprintmethod
    def apply_to_resolver(self, resolver, skip_test=False):
        for (action, test_ran) in self.get_loot_ops_gen(resolver):
            try:
                action.apply_to_resolver(resolver, skip_test=test_ran)
            except BaseException as ex:
                logger.exception('Exception when applying action {} for loot {}', action, self)
                raise ex

    @blueprintmethod
    def test_resolver(self, *_, **__):
        return True

    @blueprintmethod
    def apply_to_interaction_statistic_change_element(self, resolver):
        self.apply_to_resolver(resolver, skip_test=True)

    @blueprintmethod
    def get_stat(self, _interaction):
        pass

    @blueprintmethod
    def get_simoleon_delta(self, *args, **kwargs):
        total_funds_category = None
        total_funds_delta = 0
        if self._simoleon_loot is not None:
            for action in self._simoleon_loot:
                (funds_delta, funds_category) = action.get_simoleon_delta(*args, **kwargs)
                if funds_category is not None:
                    total_funds_category = funds_category
                total_funds_delta += funds_delta
        return (total_funds_delta, total_funds_category)

