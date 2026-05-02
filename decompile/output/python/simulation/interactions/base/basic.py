# Decompiled with unpyc3
import buffs.buff_ops
import careers.career_tuning
import interactions
import services
import sims4.log
from animation.animation_utils import get_tested_animation_override
from animation.animation_xevt_element import AnimationXevtElement, ObjectAnimationXevtElement
from animation.arb_accumulator import with_skippable_animation_time
from autonomy.content_sets import ContentSetWithOverrides, ContentSet
from balloon.tunable_balloon import TunableBalloon
from broadcasters.broadcaster_request import BroadcasterRequest
from buffs.buff_element import BuffFireAndForgetElement
from buffs.tunable import TunableBuffElement
from business.business_elements import BusinessBuyLot, BusinessEmployeeAction, SmallBusinessEmployeeAction
from call_to_action.call_to_action_elements import TurnOffCallToAction
from carry.carry_elements import ExitCarryWhileHolding, EnterCarryWhileHolding, TransferCarryWhileHolding, ChangeCarryWhileHolding, CreateAndEnterCarryWhileHolding
from crafting.create_photo_memory import CreatePhotoMemory
from crafting.set_photo_filter import SetPhotoFilter
from crafting.take_photo import TakePhoto
from custom_schedules.custom_schedule_ops import RemoveFromSchedule
from drama_scheduler.festival_contest_ops import FestivalContestSubmitElement
from ensemble.ensemble_ops import AddToEnsemble, DestroyEnsemble, RemoveFromEnsemble
from event_testing.tests import TunableTestSet
from familiars.familiar_elments import BindFamiliarElement, DismissFamiliarElement
from family_tree.family_tree_forgery_ops import ForgeryDiscoveryElement, SecretChildChosenPartnerParentElement
from imaginary_friends.imaginary_friend_elements import DismissImaginaryFriendElement, RemoveImaginaryFriendElement
from interactions import ParticipantType
from interactions.payment.payment_element import PaymentElement
from interactions.push_affordance_on_parent import PushAffordanceOnRandomParent
from interactions.push_npc_leave_lot_now import PushNpcLeaveLotNowInteraction
from interactions.utils.adventure import Adventure
from interactions.utils.animation_reference import TunableAnimationReference
from interactions.utils.audio import TunableAudioModificationElement, TunableAudioSting, TunablePlayStoredAudioFromSource
from interactions.utils.camera import CameraFocusElement, SetWallsUpOverrideElement
from interactions.utils.creation import ObjectCreationElement, SimCreationElement
from interactions.utils.destruction import ObjectDestructionElement
from interactions.utils.filter_elements import InviteSimElement
from interactions.utils.interaction_elements import FadeChildrenElement, SetVisibilityStateElement, UpdatePhysique, PutNearElement, AddToHouseholdElement, ReplaceObject, SaveParticipantElement, SwitcActivehHouseholdElement, UpdateDisplayNumber, SetRoutingInfoAndState, ProceduralAnimationRotationElement, RemoveDependentFromHouseholdElement
from interactions.utils.life_event import TunableLifeEventElement
from interactions.utils.loot_element import LootElement
from interactions.utils.notification import NotificationElement
from interactions.utils.parent_object import ParentObjectElement, ParentObjectWithRoutingFormationSlave
from interactions.utils.plumbbob import TunableReslotPlumbbob
from interactions.utils.reactions import ReactionTriggerElement
from interactions.utils.routing_elements import RouteToLocationElement
from interactions.utils.sim_focus import TunableFocusElement
from interactions.utils.statistic_element import PeriodicStatisticChangeElement, TunableProgressiveStatisticChangeElement, TunableStatisticIncrementDecrement, TunableStatisticDecayByCategory, TunableStatisticTransferRemove, TunableExitConditionSnippet, ConditionalActionRestriction, ConditionalInteractionAction
from interactions.utils.tunable import TunableSetClockSpeed, ServiceNpcRequest, TunableSetSimSleeping, DoCommand, SetGoodbyeNotificationElement
from interactions.utils.visual_effect import PlayVisualEffectElement
from jewelry_crafting.jewelry_elements import JewelryWearElement, JewelryRemoveElement
from lot_decoration.lot_decoration_elements import LotDecorationElement
from notebook.notebook_entry_elements import NotebookDisplayElement
from objects.components.autonomy import TunableParameterizedAutonomy
from objects.components.canvas_component import UpdateFamilyPortrait, PaintingStateTransfer, UpdateObjectValue, CreatePhotoboothPortrait
from objects.components.footprint_component import TunableFootprintToggleElement
from objects.components.game.game_element_join import GameElementJoin
from objects.components.game_component import TunableSetGameTarget
from objects.components.inventory_elements import DeliverBill, DestroySpecifiedObjectsFromTargetInventory, InventoryTransfer, PutObjectInMail
from objects.components.name_component import NameTransfer
from objects.components.object_relationship_social import ObjectRelationshipSocialTrigger
from objects.components.state import TunableStateChange, TunableTransienceChange, SetStaggeredStateElement
from objects.components.stolen_component import ReturnStolenObject, MarkObjectAsStolen
from objects.components.stored_audio_component import TransferStoredAudioComponent
from objects.components.stored_sim_info_component import StoreSimElement
from objects.gardening.gardening_component_crop_plant_element import HarvestCropsElement
from objects.household_inventory_management import SendToInventory
from objects.parenting_utils import SetAsHeadElement
from objects.set_location_element import SetLocationElement
from objects.slot_elements import SlotObjectsFromInventory, SlotItemTransfer
from postures.set_posture_element import SetPosture
from rabbit_hole.rabbit_hole_element import RabbitHoleElement, MultiRabbitHoleElement
from relationships.relationship_bit_change import TunableRelationshipBitElement
from reservation.unreserve_object_element import UnreserveObjectElement
from retail.retail_elements import RetailCustomerAction
from routing.formation.formation_element import RoutingFormationElement, ReleaseRoutingFormationElement
from routing.route_events.route_event_provider import RouteEventProviderRequest
from sickness.sickness_elements import TrackDiagnosticAction
from sims.aging.aging_element import ChangeAgeElement, AgeUpMomentElement
from sims.family_recipes.family_recipes_elements import FamilyRecipeTeachTrackElement
from sims.occult.switch_occult_element import SwitchOccultElement
from sims.outfits.outfit_change_element import ChangeOutfitElement
from sims.pregnancy.pregnancy_element import PregnancyElement
from sims.royalty_tracker import TunableRoyaltyPayment
from sims.university.university_elements import UniversityEnrollmentElement
from sims4.tuning.tunable import OptionalTunable, TunableVariant, TunableList, AutoFactoryInit, HasTunableSingletonFactory, TunableFactory, TunableReference, TunableTuple, Tunable, TunableEnumEntry
from sims4.tuning.tunable_base import FilterTag
from singletons import DEFAULT
from situations.tunable import CreateSituationElement, TunableUserAskNPCToLeave, TunableMakeNPCLeaveMustRun, TunableSummonNpc, JoinSituationElement, LeaveSituationElement, DestroySituationsByTagsElement
from tattoo.tattoo_elements import TattooTrackElement, TattooRemoveElement, CheckTattooDataNotificationElement, StorePickedTattoo
from travel_group.travel_group_elements import TravelGroupAdd, TravelGroupRemove, TravelGroupExtend, TravelGroupEnd, TravelGroupClaimObject
from trends.trend_recording import RecordTrendsElement
from tutorials.tutorial import TutorialOpenElement
from world.dynamic_spawn_point import DynamicSpawnPointElement
from world.travel_elements import TravelToObject
logger = sims4.log.Logger('Basic')
AFFORDANCE_LOADED_CALLBACK_STR = 'on_affordance_loaded_callback'

class _BasicContent(HasTunableSingletonFactory, AutoFactoryInit):
    animation_ref = None
    animation_ref_overrides = None
    periodic_stat_change = None
    progressive_stat_change = None
    statistic_reduction_by_category = None
    conditional_actions = None
    start_autonomous_inertial = False
    start_user_directed_inertial = False
    staging = False
    sleeping = False
    content_set = None
    FACTORY_TUNABLES = {'allow_holster': OptionalTunable(description="""
            If enabled, specify an override as to whether or not this
            interaction allows holstering. If left unspecified, then only
            staging interactions will allow holstering.
            
            For example: a one-shot interaction where the Grim Reaper dooms a
            Sim disallows carry. Normally, the Grim Reaper would be unable to
            holster his scythe. We override holstering to be allowed such that
            the scythe can indeed be holstered.
            """, tunable=Tunable(description="""
                Whether or not holstering is explicitly allowed or not.
                """, tunable_type=bool, default=True), disabled_name='use_default', enabled_name='override'), 'route_to_location': OptionalTunable(description="""
            If enabled, this will force the Sim to route to a particular set of
            constraints. This will occur between the animation's begin and end
            states.
            """, tunable=RouteToLocationElement.TunableFactory()), 'allow_with_unholsterable_object': OptionalTunable(description="""
            If enabled, specify an override to the default behavior for this
            interaction when carrying an object that is tuned to be
            unholsterable (e.g. a toddler or a puppy).
            
            By default:
             * Mixer interactions have this set to True. So, unless overridden,
             a mixer is allowed to execute normally when carrying an
             unholsterable object. The Sim will continue the carry and execute
             the mixer. If unchecked, the Sim will put the object down before
             running the mixer.
             
             * Super interactions have this set to False. So, unless overridden,
             a super interaction is not allowed to execute (or will cancel the
             carry) when carrying an unholsterable object.
             
            e.g.
             * Warm Hands at Fireplace. This is a super interaction. When
             carrying a toddler, for example, we want to the Sim to execute the
             interaction and mask the animation. So we override this value and
             set it to True.
              
             * Tell Joke about Fashion. This is a mixer interaction whose
             animation does not read if unable to use the hands. We override
             this so Sims put down toddlers before running it.
            """, tunable=Tunable(description="""
                Whether or not this interaction is allowed to execute when
                carrying an incompatible, unholsterable object.
                """, tunable_type=bool, default=True), disabled_name='use_default', enabled_name='override'), 'link_carried_sims': OptionalTunable(description="""
            If enabled, this interaction will push a CARRIED_SIM_PROXY_AFFORDANCE 
            on sims who are being carried on the actor or target. They will be
            linked such that cancelling either the wait interaction on the
            carried sims or this original interaction will cancel every other
            linked interaction.
            
            If tests are tuned, then we will only do this if they pass. If none
            are tuned, then we always link.
            """, tunable=TunableTestSet(description="""
                If any tests are tuned, we will only link carried sims if they
                pass.
                """))}

    def __call__(self, interaction, sequence=(), **kwargs):
        if self.route_to_location is not None:
            sequence = self.route_to_location(interaction, sequence=sequence)
        actor_or_object_target = interaction.target_type & interactions.TargetType.ACTOR or interaction.target_type & interactions.TargetType.OBJECT
        last_affordance_is_affordance = not interaction.simless and interaction.sim.last_affordance is interaction.affordance
        animation_ref = self.animation_ref
        if animation_ref is not None:
            if self.animation_ref_overrides is not None:
                animation_ref_override = get_tested_animation_override(interaction.sim, self.animation_ref_overrides)
                if animation_ref_override is not None:
                    animation_ref = animation_ref_override
            animation_sequence = animation_ref(interaction, sequence=sequence, **kwargs)
            last_affordance_is_affordance = interaction.sim.last_animation_factory == animation_ref.factory
        if actor_or_object_target and last_affordance_is_affordance and not (not interaction.is_super and not (self.sleeping == True and animation_ref is not None and not animation_sequence.repeat)):
            skip_animation = interaction.sim.asm_auto_exit.asm is not None
        else:
            skip_animation = False
        if animation_ref is not None and not skip_animation:
            sequence = animation_sequence
        if self.periodic_stat_change is not None:
            sequence = self.periodic_stat_change(interaction, sequence=sequence)
        if self.progressive_stat_change is not None:
            sequence = self.progressive_stat_change(interaction, sequence=sequence)
        if self.statistic_reduction_by_category is not None:
            sequence = self.statistic_reduction_by_category(interaction, sequence=sequence)
        if self.sleeping and animation_ref is not None:
            if not animation_sequence.repeat:
                sequence = with_skippable_animation_time((interaction.sim,), sequence=sequence)
        return sequence

    def validate_tuning(self, interaction):
        pass

class NoContent(_BasicContent):
    start_autonomous_inertial = True
    start_user_directed_inertial = True

class OneShotContent(_BasicContent):

    @TunableFactory.factory_option
    def animation_callback(callback=DEFAULT):
        return {'animation_ref': TunableAnimationReference(description=""" 
                A non-looping animation reference.
                """, callback=callback, allow_none=True), 'periodic_stat_change': OptionalTunable(description="""
                Statistic changes tuned to occur every specified interval.
                """, tunable=PeriodicStatisticChangeElement.TunableFactory(locked_args={'show_while_routing': False}))}

class _FlexibleLengthContent(_BasicContent):
    FACTORY_TUNABLES = {'progressive_stat_change': OptionalTunable(description="""
            Statistic changes tuned to change a certain amount over the course
            of an interaction.
            """, tunable=TunableProgressiveStatisticChangeElement()), 'periodic_stat_change': OptionalTunable(description="""
            Statistic changes tuned to occur every specified interval.
            """, tunable=PeriodicStatisticChangeElement.TunableFactory(locked_args={'show_while_routing': False})), 'statistic_reduction_by_category': OptionalTunable(description="""
            Increase the decay of some commodities over time.
            Useful for removing a category of buffs from a Sim.""", tunable=TunableStatisticDecayByCategory()), 'conditional_actions': TunableList(description="""
            A list of conditional actions for this interaction. Conditional
            actions are behavior, such as giving loot and canceling interaction,
            that trigger based upon a condition or list of conditions, e.g. 
            time or a commodity hitting a set number.
            
            Example behavior that can be accomplished with this:
            - Guarantee a Sim will play with a doll for 30 minutes.
            - Stop the interaction when the object breaks.
            """, tunable=TunableExitConditionSnippet(pack_safe=True)), 'start_autonomous_inertial': Tunable(bool, True, needs_tuning=True, description="""
            Inertial interactions will run only for as long autonomy fails to
            find another interaction that outscores it. As soon as a higher-
            scoring interaction is found, the inertial interaction is canceled
            and the other interaction runs.
            
            The opposite of inertial is guaranteed. A guaranteed interaction
            will never be displaced by autonomy, even if there are higher
            scoring interactions available to the Sim.

            This option controls which mode the interaction starts in if
            autonomy starts it. If started guaranteed, this interaction can be
            set back to inertial with a conditional action.
            
            Please use this with care. If an interaction starts guaranteed but
            nothing ever sets the interaction back to inertial or otherwise end
            the interaction, this interaction will never end without direct
            user intervention.
            """), 'start_user_directed_inertial': Tunable(bool, False, needs_tuning=True, description="""
            Inertial interactions will run only for as long autonomy fails to
            find another interaction that outscores it. As soon as a higher-
            scoring interaction is found, the inertial interaction is canceled
            and the other interaction runs.
            
            The opposite of inertial is guaranteed. A guaranteed interaction
            will never be displaced by autonomy, even if there are higher
            scoring interactions available to the Sim.

            This option controls which mode the interaction starts in if the
            user starts it. If started guaranteed, this interaction can be
            set back to inertial with a conditional action.
            
            Please use this with care. If an interaction starts guaranteed but
            nothing ever sets the interaction back to inertial or otherwise end
            the interaction, this interaction will never end without direct
            user intervention.
            """)}

class _LoopingContentBase(HasTunableSingletonFactory, AutoFactoryInit):
    sleeping = True

    @TunableFactory.factory_option
    def animation_callback(callback=DEFAULT):
        return {'animation_ref': TunableAnimationReference(description=""" 
                A looping animation reference.
                """, callback=callback, allow_none=True, reload_dependent=True), 'animation_ref_overrides': OptionalTunable(description="""
                If enabled, apply the first animation reference that passes 
                corresponding tests, instead of the default animation reference. 
                If none pass, then use the default animation_ref.
                """, tunable=TunableList(description="""
                    A list of animation references and test tuples.
                    """, tunable=TunableTuple(description="""
                        An animation override and test tuple.
                        """, override=TunableAnimationReference(description="""
                            The animation reference override to apply if the 
                            tests pass.
                            """, pack_safe=True, callback=None), tests=TunableTestSet(description="""
                            A series of tests that must pass in order for this 
                            animation reference override to be applied.
                            """))))}

class LoopingContent(_LoopingContentBase, _FlexibleLengthContent):

    def validate_tuning(self, interaction):
        if not self.start_autonomous_inertial:
            for conditional_action in self.conditional_actions:
                if conditional_action.restrictions != ConditionalActionRestriction.USER_DIRECTED_ONLY and conditional_action.interaction_action != ConditionalInteractionAction.NO_ACTION:
                    break
            else:
                logger.error("Interaction {} has looping content that has no way to end. Autonomously, it doesn't start inertial, and it has no conditional action for exiting or going inertial.", interaction, owner='tingyul')
        if not self.start_user_directed_inertial:
            for conditional_action in self.conditional_actions:
                if conditional_action.restrictions != ConditionalActionRestriction.AUTONOMOUS_ONLY and conditional_action.interaction_action != ConditionalInteractionAction.NO_ACTION:
                    break
            else:
                logger.error("Interaction {} has looping content that has no way to end. User directed, it doesn't start inertial, and it has no conditional action for exiting or going inertial.", interaction, owner='tingyul')

class _StagingContentBase(HasTunableSingletonFactory, AutoFactoryInit):
    staging = True

    @TunableFactory.factory_option
    def animation_callback(callback=DEFAULT):
        return {'animation_ref': OptionalTunable(TunableAnimationReference(description=""" 
                A non-looping animation reference.
                """, callback=callback, allow_none=True, reload_dependent=True))}

    FACTORY_TUNABLES = {'content_set': lambda : ContentSetWithOverrides.TunableFactory(), 'push_affordance_on_run': OptionalTunable(TunableTuple(actor=TunableEnumEntry(description="""
                        The participant of this interaction that is going to have
                        the specified affordance pushed upon them.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), target=OptionalTunable(description="""
                        If enabled, specify a participant to be used as the
                        interaction's target.
                        """, tunable=TunableEnumEntry(description="""
                            The participant to be used as the interaction's
                            target.
                            """, tunable_type=ParticipantType, default=ParticipantType.Object), enabled_by_default=True), carry_target=OptionalTunable(description="""
                        If enabled, specify a participant to be used as the
                        interaction's carry target.
                        If disabled carry_target will be set to None.
                        """, tunable=TunableEnumEntry(description="""
                            The participant to be used as the interaction's
                            carry target.
                            """, tunable_type=ParticipantType, default=ParticipantType.Object), disabled_name='No_carry_target'), affordance=TunableReference(description="""
                        When this interaction is run, the tuned affordance will be
                        pushed if possible. 
                        
                        e.g: when Stereo dance is run, we also push the listen to
                        music interaction
                        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), link_cancelling_to_affordance=Tunable(description="""
                        If True, when the above tuned affordance is cancelled, This
                        interaction will cancel too. 
                        
                        e.g.: When sim is dancing and listening to music, if the
                        listen to music interaction is cancelled, the dance will
                        cancel too.
                        """, tunable_type=bool, default=True))), 'post_stage_autonomy_commodities': TunableList(description="""
                An ordered list of parameterized autonomy requests to run when
                this interaction has staged.
                """, tunable=TunableParameterizedAutonomy()), 'only_use_mixers_from_SI': Tunable(description="""
                If checked then sub-action autonomy will only use mixers from
                this SI.
                """, tunable_type=bool, default=False)}

class StagingContent(_StagingContentBase, _FlexibleLengthContent):
    EMPTY = _StagingContentBase(animation_ref=None, content_set=ContentSet.EMPTY_LINKS, push_affordance_on_run=None, post_stage_autonomy_commodities=(), only_use_mixers_from_SI=False)

class FlexibleLengthContent(_FlexibleLengthContent):

    @TunableFactory.factory_option
    def animation_callback(callback=DEFAULT):
        return {'content': TunableVariant(staging_content=_StagingContentBase.TunableFactory(animation_callback=callback), looping_content=_LoopingContentBase.TunableFactory(animation_callback=callback), default='staging_content')}

    CONTENT_OVERRIDES = ('animation_ref', 'push_affordance_on_run', 'post_stage_autonomy_commodities', 'only_use_mixers_from_SI', 'staging', 'sleeping', 'content_set')

    def __getattribute__(self, name):
        if name in FlexibleLengthContent.CONTENT_OVERRIDES:
            content = object.__getattribute__(self, 'content')
            try:
                return object.__getattribute__(content, name)
            except AttributeError:
                return object.__getattribute__(self, name)
        return object.__getattribute__(self, name)

class TunableBasicContentSet(TunableVariant):

    def __init__(self, default=None, no_content=False, one_shot=False, looping_animation=False, flexible_length=False, animation_callback=DEFAULT, description=None, **kwargs):
        options = {}
        if one_shot is True:
            options['one_shot'] = OneShotContent.TunableFactory(animation_callback=(animation_callback,))
        if looping_animation is True:
            options['looping_animation'] = LoopingContent.TunableFactory(animation_callback=(animation_callback,), locked_args={'start_autonomous_inertial': False, 'start_user_directed_inertial': False}, tuning_filter=FilterTag.EXPERT_MODE)
        if flexible_length is True:
            options['flexible_length'] = FlexibleLengthContent.TunableFactory(animation_callback=(animation_callback,))
        if no_content is True:
            options['no_content'] = NoContent.TunableFactory()
        if default is not None:
            options['default'] = default
        kwargs.update(options)
        super().__init__(description=description, **kwargs)

class BasicExtraVariantCore(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(add_to_ensemble=AddToEnsemble.TunableFactory(), add_to_household=AddToHouseholdElement.TunableFactory(), add_to_travel_group=TravelGroupAdd.TunableFactory(), adventure=Adventure.TunableFactory(), age_moment=AgeUpMomentElement.TunableFactory(), animation=AnimationXevtElement.TunableFactory(), audio_modification=TunableAudioModificationElement(), audio_sting=TunableAudioSting.TunableFactory(), balloon=TunableBalloon(), broadcaster=BroadcasterRequest.TunableFactory(), buff=TunableBuffElement(), buff_fire_and_forget=BuffFireAndForgetElement.TunableFactory(), buff_removal=buffs.buff_ops.BuffRemovalOp.TunableFactory(), business_buy_lot=BusinessBuyLot.TunableFactory(), business_employee_action=BusinessEmployeeAction.TunableFactory(), call_to_action_turn_off=TurnOffCallToAction.TunableFactory(), camera_focus=CameraFocusElement.TunableFactory(), career_selection=careers.career_tuning.CareerSelectElement.TunableFactory(), create_and_enter_carry_while_holding=CreateAndEnterCarryWhileHolding.TunableFactory(locked_args={'carry_track_override': 'disabled', 'target': None, 'carry_obj_participant_type': ParticipantType.Invalid}), change_age=ChangeAgeElement.TunableFactory(), change_outfit=ChangeOutfitElement.TunableFactory(), create_object=ObjectCreationElement.TunableFactory(), create_photo_memory=CreatePhotoMemory.TunableFactory(), create_photobooth_portrait=CreatePhotoboothPortrait.TunableFactory(), create_sim=SimCreationElement.TunableFactory(), create_situation=CreateSituationElement.TunableFactory(), deliver_bill=DeliverBill.TunableFactory(), destroy_ensemble=DestroyEnsemble.TunableFactory(), destroy_object=ObjectDestructionElement.TunableFactory(), destroy_situations_by_tags=DestroySituationsByTagsElement.TunableFactory(), destroy_specified_objects_from_target_inventory=DestroySpecifiedObjectsFromTargetInventory.TunableFactory(), display_notebook_ui=NotebookDisplayElement.TunableFactory(), do_command=DoCommand.TunableFactory(), dynamic_spawn_point=DynamicSpawnPointElement.TunableFactory(), end_vacation=TravelGroupEnd.TunableFactory(), exit_carry_while_holding=ExitCarryWhileHolding.TunableFactory(), extend_vacation=TravelGroupExtend.TunableFactory(), enter_carry_while_holding=EnterCarryWhileHolding.TunableFactory(), change_carry_while_holding=ChangeCarryWhileHolding.TunableFactory(), fade_children=FadeChildrenElement.TunableFactory(), familiar_bind=BindFamiliarElement.TunableFactory(), familiar_dismiss=DismissFamiliarElement.TunableFactory(), family_recipe_teach=FamilyRecipeTeachTrackElement.TunableFactory(), focus=TunableFocusElement(), footprint_toggle=TunableFootprintToggleElement(), forgery_discovery=ForgeryDiscoveryElement.TunableFactory(), harvest_crops=HarvestCropsElement.TunableFactory(), imaginary_friend_dismiss=DismissImaginaryFriendElement.TunableFactory(), imaginary_friend_remove=RemoveImaginaryFriendElement.TunableFactory(), inventory_transfer=InventoryTransfer.TunableFactory(), invite=InviteSimElement.TunableFactory(), jewelry_wear=JewelryWearElement.TunableFactory(), jewelry_remove=JewelryRemoveElement.TunableFactory(), join_game=GameElementJoin.TunableFactory(), join_situation=JoinSituationElement.TunableFactory(), leave_situation=LeaveSituationElement.TunableFactory(), loot=LootElement.TunableFactory(), lot_decoration=LotDecorationElement.TunableFactory(), life_event=TunableLifeEventElement(), mark_object_as_stolen=MarkObjectAsStolen.TunableFactory(), notification=NotificationElement.TunableFactory(), npc_summon=TunableSummonNpc(), object_animation=ObjectAnimationXevtElement.TunableFactory(), object_relationship_social=ObjectRelationshipSocialTrigger.TunableFactory(), painting_state_transfer=PaintingStateTransfer.TunableFactory(), parent_object=ParentObjectElement.TunableFactory(), parent_object_with_routing_slave=ParentObjectWithRoutingFormationSlave.TunableFactory(), payment=PaymentElement.TunableFactory(), play_stored_audio_from_source=TunablePlayStoredAudioFromSource.TunableFactory(), pregnancy=PregnancyElement.TunableFactory(), procedural_animation_rotation=ProceduralAnimationRotationElement.TunableFactory(), push_affordance_on_random_parent=PushAffordanceOnRandomParent.TunableFactory(), push_leave_lot_interaction=PushNpcLeaveLotNowInteraction.TunableFactory(), put_near=PutNearElement.TunableFactory(), put_npc_in_leave_now_must_run_situation=TunableMakeNPCLeaveMustRun(), put_object_in_mail=PutObjectInMail.TunableFactory(), put_sim_in_rabbit_hole=RabbitHoleElement.TunableFactory(), put_sims_in_shared_rabbit_hole=MultiRabbitHoleElement.TunableFactory(), record_trends=RecordTrendsElement.TunableFactory(), relationship_bit=TunableRelationshipBitElement(), release_routing_formation=ReleaseRoutingFormationElement.TunableFactory(), remove_dependent_from_household=RemoveDependentFromHouseholdElement.TunableFactory(), remove_from_ensemble=RemoveFromEnsemble.TunableFactory(), remove_from_schedule=RemoveFromSchedule.TunableFactory(), remove_from_travel_group=TravelGroupRemove.TunableFactory(), replace_object=ReplaceObject.TunableFactory(), reslot_plumbbob=TunableReslotPlumbbob(), retail_customer_action=RetailCustomerAction.TunableFactory(), return_stolen_object=ReturnStolenObject.TunableFactory(), route_events=RouteEventProviderRequest.TunableFactory(), routing_formation=RoutingFormationElement.TunableFactory(), royalty_payment=TunableRoyaltyPayment.TunableFactory(), save_participant=SaveParticipantElement.TunableFactory(), secret_child_chosen_partner_parent=SecretChildChosenPartnerParentElement.TunableFactory(), send_to_inventory=SendToInventory.TunableFactory(), service_npc_request=ServiceNpcRequest.TunableFactory(), set_as_head=SetAsHeadElement.TunableFactory(), set_game_speed=TunableSetClockSpeed.TunableFactory(), set_game_target=TunableSetGameTarget(), set_goodbye_notification=SetGoodbyeNotificationElement.TunableFactory(), set_photo_filter=SetPhotoFilter.TunableFactory(), set_posture=SetPosture.TunableFactory(), set_routing_info_and_state=SetRoutingInfoAndState.TunableFactory(), set_sim_sleeping=TunableSetSimSleeping(), set_staggered_state=SetStaggeredStateElement.TunableFactory(), set_visibility_state=SetVisibilityStateElement.TunableFactory(), slot_objects_from_inventory=SlotObjectsFromInventory.TunableFactory(), special_case_moac_set_location=SetLocationElement.TunableFactory(), slot_item_transfer=SlotItemTransfer.TunableFactory(), small_business_employee_action=SmallBusinessEmployeeAction.TunableFactory(), stat_increment_decrement=TunableStatisticIncrementDecrement(), stat_transfer_remove=TunableStatisticTransferRemove(), state_change=TunableStateChange(), store_sim=StoreSimElement.TunableFactory(), submit_to_festival_contest=FestivalContestSubmitElement.TunableFactory(), switch_active_household=SwitcActivehHouseholdElement.TunableFactory(), switch_occult=SwitchOccultElement.TunableFactory(), tattoo_track=TattooTrackElement.TunableFactory(), tattoo_remove=TattooRemoveElement.TunableFactory(), tattoo_check=CheckTattooDataNotificationElement.TunableFactory(), tattoo_store_picked_tattoo=StorePickedTattoo.TunableFactory(), take_photo=TakePhoto.TunableFactory(), track_diagnostic_action=TrackDiagnosticAction.TunableFactory(), transfer_carry_while_holding=TransferCarryWhileHolding.TunableFactory(), transfer_name=NameTransfer.TunableFactory(), transfer_stored_audio_component=TransferStoredAudioComponent.TunableFactory(), transience_change=TunableTransienceChange(), travel_group_claim_object=TravelGroupClaimObject.TunableFactory(), travel_to_object=TravelToObject.TunableFactory(), trigger_reaction=ReactionTriggerElement.TunableFactory(), tutorial=TutorialOpenElement.TunableFactory(), university_enrollment_ui=UniversityEnrollmentElement.TunableFactory(), unreserve_object_early=UnreserveObjectElement.TunableFactory(), update_family_portrait=UpdateFamilyPortrait.TunableFactory(), update_object_value=UpdateObjectValue.TunableFactory(), update_physique=UpdatePhysique.TunableFactory(), update_display_number=UpdateDisplayNumber.TunableFactory(), user_ask_npc_to_leave=TunableUserAskNPCToLeave(), walls_up_override=SetWallsUpOverrideElement.TunableFactory(), vfx=PlayVisualEffectElement.TunableFactory(), **kwargs)

class BasicExtraVariant(BasicExtraVariantCore):
    pass

BASIC_EXTRA_DESCRIPTION = """
    Basic extras add additional non-periodic behavior to an interaction.
    Elements in this list come in two kinds: ones that act once and ones
    that do something at the beginning and end of an interaction.
    
    The first kind generally causes a discrete change in the world at a
    specified moment. Most of these tunables give you the option of
    specifying the moment in time when the behavior should trigger,
    usually at the beginning of the interaction, the end of the
    interaction, or on an xevent.
    
    The other kind of element is one that starts some modifying behavior
    which ends at the end of the interaction.  These do things like
    modify the Sim's focus or modify audio properties.
    
    The order of the elements you add to this list does matter: the
    elements that come earlier in the list surround the behavior of
    elements that come later.  In most cases this order isn't
    significant, but it is possible that one element could depend on the
    behavior of another having already occurred.  Consult a GPE if you
    aren't sure.
    
    e.g. You want a sound modifier to be in effect while running this
    interaction, and while the sound is playing, you want the Sim's
    focus to be affected:
     * add an 'audio_modification' element
     * add a 'focus' element
     
    In this case, the audio_modification element will start before the
    focus one, and it will end after the focus one.  (This example is
    somewhat contrived since both the beginning and ending of both
    elements will happen on the same frame so the order doesn't actually
    matter.)
         
    e.g. You want an object state to change at a particular xevent, such
    as a toilet becoming flushed when the Sim touches the handle:
     * add a 'state' element, using the xevent id agreed on in the DR or
       IR to fill in the timing.
    """

class TunableBasicExtrasCore(TunableList):

    def __init__(self, description=BASIC_EXTRA_DESCRIPTION, **kwargs):
        super().__init__(description=description, tunable=BasicExtraVariantCore(), **kwargs)

class TunableBasicExtras(TunableList):

    def __init__(self, description=BASIC_EXTRA_DESCRIPTION, **kwargs):
        super().__init__(description=description, tunable=BasicExtraVariant(), **kwargs)

class TunableBasicExtrasFrag(TunableList, is_fragment=True):

    def __init__(self, description=BASIC_EXTRA_DESCRIPTION, **kwargs):
        super().__init__(description=description, tunable=BasicExtraVariant(), **kwargs)

