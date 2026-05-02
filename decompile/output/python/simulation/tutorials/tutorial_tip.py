# Decompiled with unpyc3
from autonomy.autonomy_request import AutonomyDistanceEstimationBehavior, AutonomyPostureBehavior
from buffs.tunable import TunableBuffReference
from distributor.system import Distributor
from drama_scheduler.drama_node_types import DramaNodeType
from event_testing.resolver import DoubleSimResolver
from interactions import priority
from interactions.aop import AffordanceObjectPair
from interactions.context import InteractionContext, InteractionBucketType
from sims.household_enums import HouseholdChangeOrigin
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from sims4.tuning.tunable import TunableList, TunableReference, TunableTuple, Tunable, TunableEnumEntry, TunableSet, OptionalTunable, TunableRange, TunableResourceKey, TunableVariant, TunablePercent, TunableHouseDescription, TunablePackSafeReference, TunableEnumSet, TuningClassMixin
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import blueprintmethod
from tunable_time import TunableTimeOfDay
from snippets import TunableAffordanceFilterSnippet
from ui.ui_tuning import TunableUiMessage
from tutorials.tutorial_tip_enums import TutorialTipGameState, TutorialTipUiElement, TutorialTipGroupRequirementType, TutorialTipDisplayOption, TutorialTipActorOption, TutorialTipTestSpecificityOption, TutorialMode, TutorialTipSubtitleDisplayLocation
import autonomy
import distributor.ops
import enum
import event_testing
import services
import sims4.localization
import sims4.resources
import sims4.tuning.instances
import tutorials.tutorial
GROUP_NAME_DISPLAY_CRITERIA = 'Display Criteria'
GROUP_NAME_ACTIONS = 'Tip Actions'
GROUP_NAME_SATISFY = 'Satisfy Criteria'

class TutorialTipTuning:
    FTUE_TUNABLES = TunableTuple(description="""
        Tunables relating to the FTUE tutorial mode.
        """, start_house_description=TunableHouseDescription(description="""
            A reference to the HouseDescription resource to load into in FTUE
            """), ftue_aspiration_category=TunablePackSafeReference(description="""
            A reference to an aspiration category which is used in cas for the ftue flow
            """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_CATEGORY)), disable_ui_elements=TunableList(description="""
            Disable one or more UI elements during a phase of the tutorial, denoted by
            the starting and ending tips.
            """, tunable=TunableTuple(description="""
                Defines a set of UI elements to be disabled during a range of tips.
                """, start_tip=TunablePackSafeReference(description="""
                    When this tip becomes active or is satisfied, the target elements
                    will become disabled.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP)), end_tip=TunablePackSafeReference(description="""
                    When this tip becomes active or is satisfied, the target elements
                    will become re-enabled.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP)), reason=TunableLocalizedString(description="""
                    The reason the element has been disabled, usually displayed as a tooltip.
                    """), elements=TunableEnumSet(description="""
                    List of UI elements to disable.  Note that not all elements can be disabled.
                    """, enum_type=TutorialTipUiElement), export_class_name='TutorialTipDisableUiElements')), export_modes=(ExportModes.ClientBinary,), export_class_name='FtueDataTuple')

class TunableTutorialTipDisplay(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(cancelable=Tunable(description="""
                If this tutorial tip can be canceled.
                """, tunable_type=bool, default=True), text=TunableLocalizedStringFactory(description="""
                The text for this tip.
                Token {0} is the active sim. i.e. {0.SimFirstName}
                Token {1.String} is a 'wildcard' string to be used for things
                like aspiration names or buff names during the tutorial.
                Not used when display type is INDICATOR_ARROW.
                """, allow_none=True), action_text=TunableLocalizedStringFactory(description="""
                The action the user must make for this tip to satisfy.
                Token {0} is the active sim. i.e. {0.SimFirstName}
                Token {1.String} is a 'wildcard' string to be used for things
                like aspiration names or buff names during the tutorial.
                """, allow_none=True), timeout=TunableRange(description="""
                How long, in seconds, until this tutorial tip times out.
                """, tunable_type=int, default=1, minimum=1), ui_element=TunableEnumEntry(description="""
                The UI element associated with this tutorial tip.
                """, tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID), is_modal=Tunable(description="""
                Enable if this tip should be modal.
                Disable, if not.
                """, tunable_type=bool, default=False), icon=TunableResourceKey(description="""
                The icon to be displayed in a modal tutorial tip.
                If Is Modal is disabled, this field can be ignored.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True), icon_console=TunableResourceKey(description="""
                The icon to be displayed in a modal tutorial tip on console.
                If unset, will fall back to Icon.
                If Is Modal is disabled, this field can be ignored.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, default=None, allow_none=True, display_name='Icon (Console)', export_modes=ExportModes.ClientBinary), title=TunableLocalizedString(description="""
                The title of this tutorial tip.
                Not used when display type is INDICATOR_ARROW.
                """, allow_none=True), pagination_label=TunableLocalizedString(description="""
                The label of what page this tutorial tip is in within the
                tutorial tip group.
                Not used when display type is INDICATOR_ARROW.
                """, allow_none=True), next_tip_label=TunableLocalizedString(description="""
                This will replace the label of the 'Next Tip' button when
                provided.
                If unset, will use the default 'Next Tip' label.
                """, allow_none=True), display_type_option=TunableEnumEntry(description="""
                The display type of this tutorial tip.
                """, tunable_type=TutorialTipDisplayOption, default=TutorialTipDisplayOption.STANDARD), **kwargs)

class TutorialTipGroup(TuningClassMixin, metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP)):
    INSTANCE_TUNABLES = {'tips': TunableList(description="""
            The tips that are associated with this tip group.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTip', export_modes=ExportModes.ClientBinary)), 'group_requirement': TunableEnumEntry(description="""
            The requirement for completing this tip group. ANY means any of the
            tips in this group need to be completed for the group to be
            considered complete. ALL means all of the tips in this group need
            to be completed for the group to be considered complete.
            """, tunable_type=TutorialTipGroupRequirementType, default=TutorialTipGroupRequirementType.ALL, export_modes=ExportModes.ClientBinary)}

    def __init__(self, **kwargs):
        raise NotImplementedError

class TunableTutorialTipUiMessage(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(ui_message_cmn=OptionalTunable(description="""
                Sends a message to the UI for a tutorial tip.
                """, display_name='UI Message Common', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), ui_message_ps4=OptionalTunable(description="""
                If set, overrides the ui_message_cmn to be specific to the PS4 platform
                """, display_name='UI Message PS4 override', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), ui_message_xb1=OptionalTunable(description="""
                If set, overrides the ui_message_cmn to be specific to the XB1 platform
                """, display_name='UI Message XboxOne override', tunable=TunableUiMessage(), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), **kwargs)

class TutorialTip(TuningClassMixin, metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP)):
    INSTANCE_TUNABLES = {'required_tip_groups': TunableList(description="""
            The Tip Groups that must be complete for this tip to be valid.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTipGroup'), tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_ui_list': TunableList(description="""
            The UI elements that are required to be present in order for this
            tutorial tip to be valid.
            """, tunable=TunableEnumEntry(tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID), tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_ui_hidden_list': TunableList(description="""
            The UI elements that are required to NOT be present in order for this
            tutorial tip to be valid.
            """, tunable=TunableEnumEntry(tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID), tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_game_state': TunableEnumEntry(description="""
            The state the game must be in for this tutorial tip to be valid.
            """, tunable_type=TutorialTipGameState, default=TutorialTipGameState.GAMESTATE_NONE, tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_tips_not_satisfied': TunableList(description="""
            This is a list of tips that must be un-satisfied in order for this
            tip to activate. If any tip in this list is satisfied, this tip will
            not activate.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTip'), tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_active_tip_groups': TunableList(description="""
            The Tip Groups that must be requested for this tip to be valid.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTipGroup'), tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'platform_filter': TunableEnumEntry(description="""
            The platforms on which this tutorial tip is shown.
            """, tunable_type=tutorials.tutorial.TutorialPlatformFilter, default=tutorials.tutorial.TutorialPlatformFilter.ALL_PLATFORMS, tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'required_tutorial_mode': TunableEnumEntry(description="""
            What mode this tutorial tip should be restricted to.
            STANDARD allows this tip to be in the original / standard tutorial mode.
            FTUE allows this tip to be in the FTUE tutorial mode.
            DISABLED means this tip is valid in any mode.
            """, tunable_type=TutorialMode, default=TutorialMode.STANDARD, tuning_group=GROUP_NAME_DISPLAY_CRITERIA, export_modes=ExportModes.ClientBinary), 'display': TunableTutorialTipDisplay(description="""
            This display information for this tutorial tip.
            """, tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), 'display_narration': OptionalTunable(description="""
            Optionally play narration voice-over and display subtitles.
            """, tunable=TunableTuple(voiceover_audio=TunableResourceKey(description="""
                    Narration audio to play.
                    """, default=None, allow_none=True, resource_types=(sims4.resources.Types.PROPX,)), voiceover_audio_ps4=TunableResourceKey(description="""
                    Narration audio to play specific to PS4.
                    """, default=None, allow_none=True, resource_types=(sims4.resources.Types.PROPX,)), voiceover_audio_xb1=TunableResourceKey(description="""
                    Narration audio to play specific to XB1.
                    """, default=None, allow_none=True, resource_types=(sims4.resources.Types.PROPX,)), subtitle_text=TunableLocalizedString(description="""
                    Subtitles to display while audio narration is playing.
                    """), subtitle_display_location=TunableVariant(description="""
                    What area on the screen the subtitles should appear.
                    Top    - Use the generic top-of-screen position.
                    Bottom - Use the generic bottom-of-screen position.
                    Custom - Specify a custom position in terms of % vertically.
                    """, location=TunableEnumEntry(description="""
                        Semantic location (UX-defined) for where the subtitles should appear.
                        """, tunable_type=TutorialTipSubtitleDisplayLocation, default=TutorialTipSubtitleDisplayLocation.BOTTOM), custom=TunablePercent(description="""
                        Vertical position for the subtitles, expressed as a
                        percentage of the height of the screen.
                        """, default=90), default='location'), satisfy_when_voiceover_finished=Tunable(description="""
                    If set, the tutorial tip will be marked as satisfied when the
                    voiceover completes or is interrupted.
                    """, tunable_type=bool, default=False), delay_satisfaction_until_voiceover_finished=Tunable(description="""
                    If set, the tutorial tip will not be marked satisfied until after
                    the voiceover completes, preventing the voiceover from being
                    interrupted by external satisfaction.
                    """, tunable_type=bool, default=False), keep_subtitle_visible_until_satisfaction=Tunable(description="""
                    If set, the subtitle will remain visible until the tutorial tip is
                    marked as satisfied, even though the voiceover may have finished.
                    """, tunable_type=bool, default=False), export_class_name='TutorialTipNarrationDisplay'), tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), 'activation_ui_message': TunableTutorialTipUiMessage(description="""
            Sends a message to the UI when this tip is activated.
            """, tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), 'deactivation_ui_message': TunableTutorialTipUiMessage(description="""
            Sends a message to the UI when this tip is deactivated.
            """, tuning_group=GROUP_NAME_ACTIONS, export_modes=ExportModes.ClientBinary), 'buffs': TunableList(description="""
            Buffs that will be applied at the start of this tutorial tip.
            """, tunable=TunableBuffReference(), tuning_group=GROUP_NAME_ACTIONS), 'buffs_removed_on_deactivate': Tunable(description="""
            If enabled, this tip will remove those buffs on deactivate.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_ACTIONS), 'commodities_to_solve': TunableSet(description="""
            A set of commodities we will attempt to solve. This will result in
            the Sim's interaction queue being filled with various interactions.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), tuning_group=GROUP_NAME_ACTIONS), 'gameplay_loots': OptionalTunable(description="""
            Loots that will be given at the start of this tip.
            Actor is is the sim specified by Sim Actor.
            Target is the sim specified by Sim Target.
            """, tunable=TunableList(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), tuning_group=GROUP_NAME_ACTIONS), 'restricted_affordances': OptionalTunable(description="""
            If enabled, use the filter to determine which affordances are allowed.
            """, tunable=TunableTuple(visible_affordances=TunableAffordanceFilterSnippet(description="""
                    The filter of affordances that are visible.
                    """), tooltip=OptionalTunable(description="""
                    Tooltip when interaction is disabled by tutorial restrictions
                    If not specified, will use the default in the tutorial service
                    tuning.
                    """, tunable=sims4.localization.TunableLocalizedStringFactory()), enabled_affordances=TunableAffordanceFilterSnippet(description="""
                    The filter of visible affordances that are enabled.
                    """)), tuning_group=GROUP_NAME_ACTIONS), 'call_to_actions': OptionalTunable(description="""
            Call to actions that should persist for the duration of this tip.
            """, tunable=TunableList(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CALL_TO_ACTION), pack_safe=True)), tuning_group=GROUP_NAME_ACTIONS), 'end_drama_node': Tunable(description="""
            If enabled, this tip will end the tutorial drama node.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_ACTIONS), 'sim_actor': TunableEnumEntry(description="""
            The entity who will be the actor sim for loot, and will
            receive the items that aren't specified via loots.
            
            If there is no Tutorial Drama Node active, actor will be active
            sim
            """, tunable_type=TutorialTipActorOption, default=TutorialTipActorOption.ACTIVE_SIM, tuning_group=GROUP_NAME_ACTIONS), 'sim_target': TunableEnumEntry(description="""
            The entity who will be the target sim for loot
            
            If there is no Tutorial Drama Node active, target sim will be active
            sim.
            """, tunable_type=TutorialTipActorOption, default=TutorialTipActorOption.ACTIVE_SIM, tuning_group=GROUP_NAME_ACTIONS), 'add_target_to_actor_household': Tunable(description="""
            If enabled, target sim will be added to active sim household.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_ACTIONS), 'make_housemate_unselectable': Tunable(description="""
            If enabled, housemate will be unselectable for the duration of the
            tooltip.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_ACTIONS), 'timeout_satisfies': Tunable(description="""
            If enabled, this tip is satisfied when the timeout is reached.
            If disabled, this tip will not satisfy when the timeout is reached.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_SATISFY, export_modes=ExportModes.ClientBinary), 'gameplay_test': OptionalTunable(description="""
            Tests that, if passed, will satisfy this tutorial tip.
            Only one test needs to pass to satisfy. These are intended for tips
            where the satisfy message should be tested and sent at a later time.
            """, tunable=tutorials.tutorial.TunableTutorialTestVariant(), tuning_group=GROUP_NAME_SATISFY, export_modes=ExportModes.All), 'sim_tested': TunableEnumEntry(description="""
            The entity who must fulfill the test events.
            
            If there is no Tutorial Drama Node, player sim and housemate sim will be active
            sim.
            """, tunable_type=TutorialTipTestSpecificityOption, default=TutorialTipTestSpecificityOption.UNSPECIFIED, tuning_group=GROUP_NAME_SATISFY), 'time_of_day': OptionalTunable(description="""
            If specified, tutorialtip will be satisfied once the time passes 
            the specified time.
            """, tunable=TunableTimeOfDay(), tuning_group=GROUP_NAME_SATISFY), 'gameplay_immediate_test': OptionalTunable(description="""
            Tests that, if passed, will satisfy this tutorial tip.
            Only one test needs to pass to satisfy. These are intended for tips
            where the satisfy message should be tested and sent back immediately.
            """, tunable=tutorials.tutorial.TunableTutorialTestVariant(), tuning_group=GROUP_NAME_SATISFY, export_modes=ExportModes.All), 'satisfy_on_active_sim_change': Tunable(description="""
            If enabled, this tip is satisfied when the active sim changes
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_SATISFY, export_modes=ExportModes.All), 'satisfy_on_activate': Tunable(description="""
            If enabled, this tip is satisfied immediately when all of it's
            preconditions have been met.
            """, tunable_type=bool, default=False, tuning_group=GROUP_NAME_SATISFY, export_modes=ExportModes.ClientBinary), 'tutorial_group_to_complete_on_skip': TunableReference(description="""
            The tutorial group who will have all tutorial tips within it
            completed when the button to skip all is pressed from this tip.
            """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL_TIP), class_restrictions='TutorialTipGroup', export_modes=ExportModes.ClientBinary)}

    def __init__(self, **kwargs):
        raise NotImplementedError

    @blueprintmethod
    def activate(self):
        tutorial_service = services.get_tutorial_service()
        client = services.client_manager().get_first_client()
        actor_sim_info = client.active_sim.sim_info
        target_sim_info = actor_sim_info
        housemate_sim_info = None
        tutorial_drama_node = None
        drama_scheduler = services.drama_scheduler_service()
        if drama_scheduler is not None:
            drama_nodes = drama_scheduler.get_running_nodes_by_drama_node_type(DramaNodeType.TUTORIAL)
            if drama_nodes:
                tutorial_drama_node = drama_nodes[0]
                housemate_sim_info = tutorial_drama_node.get_housemate_sim_info()
                player_sim_info = tutorial_drama_node.get_player_sim_info()
                if self.sim_actor == TutorialTipActorOption.PLAYER_SIM:
                    actor_sim_info = player_sim_info
                elif self.sim_actor == TutorialTipActorOption.HOUSEMATE_SIM:
                    actor_sim_info = housemate_sim_info
                if self.sim_target == TutorialTipActorOption.PLAYER_SIM:
                    target_sim_info = player_sim_info
                elif self.sim_target == TutorialTipActorOption.HOUSEMATE_SIM:
                    target_sim_info = housemate_sim_info
        if self.gameplay_immediate_test is not None:
            resolver = event_testing.resolver.SingleSimResolver(actor_sim_info)
            if resolver(self.gameplay_immediate_test):
                self.satisfy()
            else:
                return
        for buff_ref in self.buffs:
            actor_sim_info.add_buff_from_op(buff_ref.buff_type, buff_reason=buff_ref.buff_reason)
        if self.gameplay_test is not None:
            services.get_event_manager().register_tests(self, [self.gameplay_test])
        if self.satisfy_on_active_sim_change:
            client = services.client_manager().get_first_client()
            if client is not None:
                client.register_active_sim_changed(self._on_active_sim_change)
        if self.commodities_to_solve:
            actor_sim = actor_sim_info.get_sim_instance()
            if actor_sim is not None:
                context = InteractionContext(actor_sim, InteractionContext.SOURCE_SCRIPT_WITH_USER_INTENT, priority.Priority.High, bucket=InteractionBucketType.DEFAULT)
                for commodity in self.commodities_to_solve:
                    if not actor_sim.queue.can_queue_visible_interaction():
                        break
                    autonomy_request = autonomy.autonomy_request.AutonomyRequest(actor_sim, autonomy_mode=autonomy.autonomy_modes.FullAutonomy, commodity_list=(commodity,), context=context, consider_scores_of_zero=True, posture_behavior=AutonomyPostureBehavior.IGNORE_SI_STATE, distance_estimation_behavior=AutonomyDistanceEstimationBehavior.ALLOW_UNREACHABLE_LOCATIONS, allow_opportunity_cost=False, autonomy_mode_label_override='Tutorial')
                    selected_interaction = services.autonomy_service().find_best_action(autonomy_request)
                    AffordanceObjectPair.execute_interaction(selected_interaction)
        if self.gameplay_loots:
            resolver = DoubleSimResolver(actor_sim_info, target_sim_info)
            for loot_action in self.gameplay_loots:
                loot_action.apply_to_resolver(resolver)
        if self.restricted_affordances is not None and tutorial_service is not None:
            tutorial_service.set_restricted_affordances(self.restricted_affordances.visible_affordances, self.restricted_affordances.tooltip, self.restricted_affordances.enabled_affordances)
        if self.call_to_actions is not None:
            call_to_action_service = services.call_to_action_service()
            for call_to_action_fact in self.call_to_actions:
                call_to_action_service.begin(call_to_action_fact, None)
        if self.add_target_to_actor_household:
            household_manager = services.household_manager()
            household_manager.switch_sim_household(target_sim_info, reason=HouseholdChangeOrigin.TUTORIAL)
        if self.make_housemate_unselectable and tutorial_service is not None:
            tutorial_service.set_unselectable_sim(housemate_sim_info)
        if self.end_drama_node and tutorial_drama_node is not None:
            tutorial_drama_node.end()
        if self.time_of_day is not None and tutorial_service is not None:
            tutorial_service.add_tutorial_alarm(self, lambda _: self.satisfy(), self.time_of_day)

    @blueprintmethod
    def _on_active_sim_change(self, old_sim, new_sim):
        self.satisfy()

    @blueprintmethod
    def handle_event(self, sim_info, event, resolver):
        if self.gameplay_test is not None and resolver(self.gameplay_test):
            if self.sim_tested != TutorialTipTestSpecificityOption.UNSPECIFIED:
                client = services.client_manager().get_first_client()
                test_sim_info = client.active_sim.sim_info
                drama_scheduler = services.drama_scheduler_service()
                if drama_scheduler is not None:
                    drama_nodes = drama_scheduler.get_running_nodes_by_drama_node_type(DramaNodeType.TUTORIAL)
                    if drama_nodes:
                        drama_node = drama_nodes[0]
                        if self.sim_tested == TutorialTipTestSpecificityOption.PLAYER_SIM:
                            test_sim_info = drama_node.get_player_sim_info()
                        elif self.sim_tested == TutorialTipTestSpecificityOption.HOUSEMATE_SIM:
                            test_sim_info = drama_node.get_housemate_sim_info()
                if test_sim_info is not sim_info:
                    return
            self.satisfy()

    @blueprintmethod
    def satisfy(self):
        op = distributor.ops.SetTutorialTipSatisfy(self.guid64)
        distributor_instance = Distributor.instance()
        distributor_instance.add_op_with_no_owner(op)

    @blueprintmethod
    def deactivate(self):
        tutorial_service = services.get_tutorial_service()
        client = services.client_manager().get_first_client()
        if self.gameplay_test is not None:
            services.get_event_manager().unregister_tests(self, (self.gameplay_test,))
        if self.satisfy_on_active_sim_change and client is not None:
            client.unregister_active_sim_changed(self._on_active_sim_change)
        if self.restricted_affordances is not None and tutorial_service is not None:
            tutorial_service.clear_restricted_affordances()
        if self.call_to_actions is not None:
            call_to_action_service = services.call_to_action_service()
            for call_to_action_fact in self.call_to_actions:
                call_to_action_service.end(call_to_action_fact)
        if self.buffs_removed_on_deactivate:
            actor_sim_info = None
            if client is not None:
                actor_sim_info = client.active_sim.sim_info
            drama_scheduler = services.drama_scheduler_service()
            if drama_scheduler is not None:
                drama_nodes = drama_scheduler.get_running_nodes_by_drama_node_type(DramaNodeType.TUTORIAL)
                if drama_nodes:
                    tutorial_drama_node = drama_nodes[0]
                    if self.sim_actor == TutorialTipActorOption.PLAYER_SIM:
                        actor_sim_info = tutorial_drama_node.get_player_sim_info()
                    elif self.sim_actor == TutorialTipActorOption.HOUSEMATE_SIM:
                        actor_sim_info = tutorial_drama_node.get_housemate_sim_info()
            if actor_sim_info is not None:
                for buff_ref in self.buffs:
                    actor_sim_info.remove_buff_by_type(buff_ref.buff_type)
        if self.time_of_day is not None and tutorial_service is not None:
            tutorial_service.remove_tutorial_alarm(self)
        if self.make_housemate_unselectable and tutorial_service is not None:
            tutorial_service.set_unselectable_sim(None)

