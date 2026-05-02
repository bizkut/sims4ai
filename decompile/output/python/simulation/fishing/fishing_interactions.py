# Decompiled with unpyc3
from __future__ import annotations
import random
from distributor.shared_messages import IconInfoData
from event_testing.tests import TunableTestSet
from fishing.fishing_data import FishingChoiceCategory
from fishing.fishing_tuning import FishingTuning
from interactions.constraints import Nowhere
from interactions.interaction_finisher import FinishingType
from interactions.utils.outcome import TunableOutcomeActions
from luck.luck_config import LuckConfig
from luck.luck_option import TunableLuckOptionData
from luck.luck_service import LuckOption
from objects.helpers.user_footprint_helper import UserFootprintHelper
from objects.persistence_groups import PersistenceGroups
from objects.pools.pond import Pond
from objects.pools.pond_utils import PondUtils
from routing import SurfaceIdentifier, SurfaceType, get_default_discouragement_cost, FootprintType
from sims4.geometry import RelativeFacingRange, build_rectangle_from_two_points_and_radius, PolygonFootprint
from sims4.tuning.tunable import TunableTuple, TunableList, TunableReference, OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from ui.ui_dialog import TunableUiDialogOkCancelReference
from vfx import PlayEffect
import buffs.tunable
import build_buy
import element_utils
import event_testing.results
import fishing.fish_object
import interactions.base.immediate_interaction
import interactions.base.mixer_interaction
import interactions.base.super_interaction
import interactions.utils.outcome
import interactions.utils.outcome_enums
import objects.system
import services
import sims4.collections
import sims4.localization
import sims4.log
import sims4.tuning.tunable
import singletons
import tunable_multiplier
import ui.ui_dialog_notification
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from elements import Element
    from fishing.fishing_data import FishingChoiceResult
    from luck.luck_service import LuckChoiceResult
    from luck.luck_tuning import LuckLevel
    from objects.game_object import GameObject
    from protocolbuffers.Localization_pb2 import LocalizedString
    from scheduling import Timeline
    from sims.sim import Sim
    from ui.ui_dialog import UiDialogOkCancel
logger = sims4.log.Logger('Fishing', default_owner='TrevorLindsey')

class MountFishSuperInteraction(interactions.base.immediate_interaction.ImmediateSuperInteraction):

    @classmethod
    def _test(cls, target, context, **interaction_parameters):
        if not isinstance(target, fishing.fish_object.Fish):
            logger.warn('Testing the Mount Fish SI on an object that is not a Fish. This SI should not be tuned on non-Fish objects.')
            return event_testing.results.TestResult(False, 'Testing the MountFish SI on an object that is not a Fish.')
        if target.wall_mounted_object is None:
            return event_testing.results.TestResult(False, "Target Fish doesn't have a wall mounted object tuned.")
        return super()._test(target, context, **interaction_parameters)

    def _run_interaction_gen(self, timeline):
        actor_sim = self.sim
        target_fish = self.target
        mounted_definition = target_fish.wall_mounted_object
        mounted_fish = objects.system.create_object(mounted_definition)
        if mounted_fish is None:
            logger.error('Tried to create the wall mounted version of a fish, {}, and failed to create the object.', self.target)
            yield
        weight_stat = fishing.fish_object.Fish.WEIGHT_STATISTIC
        fish_stat_tracker = target_fish.get_tracker(weight_stat)
        mounted_fish_stat_tracker = mounted_fish.get_tracker(weight_stat)
        mounted_fish_stat_tracker.set_value(weight_stat, fish_stat_tracker.get_user_value(weight_stat))
        if target_fish.has_custom_name():
            mounted_fish.set_custom_name(target_fish.custom_name)
        if target_fish.has_custom_description():
            mounted_fish.set_custom_description(target_fish.custom_description)
        owner_id = target_fish.get_sim_owner_id()
        if owner_id is not None:
            mounted_fish.update_ownership(services.sim_info_manager().get(owner_id))
        mounted_fish.base_value = target_fish.current_value
        mounted_fish.update_object_tooltip()
        if not actor_sim.inventory_component.player_try_add_object(mounted_fish):
            mounted_fish.destroy(source=actor_sim, cause='Failed to add mounted fish to sims inventory.')
            logger.error("Failed to add a wall mounted fish to the sim's inventory. Perhaps the object doesn't have the correct inventory component.")

class FishingLocationSuperInteraction(interactions.base.super_interaction.SuperInteraction):

    def get_fishing_data_from_target(self):
        target = self.target
        if target is None:
            logger.error('Trying to run a Fishing Interaction on a None object. {}', self)
            return
        fishing_location_component = target.fishing_location_component
        if fishing_location_component is None:
            logger.error("Trying to run a Fishing Interaction on an object that doesn't have a Fishing Location Component. {} on {}", self, target)
            return
        return fishing_location_component.fishing_data

class FishingLocationGoFishingSuperInteraction(FishingLocationSuperInteraction):
    FISHING_WITH_BAIT_INTERACTION_NAME = sims4.localization.TunableLocalizedStringFactory(description="""
        When a Sim fishes with bait, this is the interaction name. This name
        will revert to the normal name of the interaction when they run out of
        bait.
        
        Uses the same tokens as the interaction display name.
        """)
    OUT_OF_BAIT_NOTIFICATION = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        This notification will be displayed when the player started using bait but ran out.
        Token 0 is the actor sim. e.g. {0.SimFirstName}
        Token 1 is the target fishing location (probably don't want to use this.
        Token 2 is the bait object they just ran out of. e.g. {2.ObjectCatalogName} will show the type
        """)

    def __init__(self, aop, context, *args, exit_functions=(), force_inertial=False, additional_post_run_autonomy_commodities=None, **kwargs):
        super().__init__(aop, context, *args, exit_functions=(), force_inertial=False, additional_post_run_autonomy_commodities=None, **kwargs)
        self._bait = None
        self._buff_handle_ids = []

    def build_basic_elements(self, sequence=(), **kwargs):
        sequence = super().build_basic_elements(sequence=sequence, **kwargs)
        sequence = element_utils.build_critical_section_with_finally(self._interaction_start, sequence, self._interaction_end)
        return sequence

    @property
    def bait(self):
        return self._bait

    def _interaction_start(self, _):
        fishing_partners = self.get_participants(interactions.ParticipantType.PickedSim)
        if len(fishing_partners) == 0:
            self._bait = self.get_participant(interactions.ParticipantType.PickedObject)
        self._try_apply_bait_and_buffs()

    def _try_apply_bait_and_buffs(self):
        if self._bait:
            if not self.sim.inventory_component.try_move_object_to_hidden_inventory(self._bait):
                logger.error('Tried hiding the bait object, {}, but failed.', self._bait)
                self._bait = None
            else:
                self._add_bait_buffs()
                self.sim.ui_manager.set_interaction_icon_and_name(self.id, icon=None, name=self.create_localized_string(localized_string_factory=self.FISHING_WITH_BAIT_INTERACTION_NAME))

    def _interaction_end(self, _):
        if self._bait is not None:
            sim_inventory = self.sim.inventory_component
            if not sim_inventory.try_remove_object_by_id(self._bait.id):
                logger.error("Tried removing the bait object, {}, but it couldn't be found.", self._bait)
            if not sim_inventory.player_try_add_object(self._bait):
                logger.error("Tried adding the bait object, {}, back into the sim's, {}, inventory but failed.", self._bait, self.sim)
            self._remove_bait_buffs()

    def kill_and_try_reapply_bait(self):
        if self._bait is not None:
            sim_inventory = self.sim.inventory_component
            old_bait = self._bait
            self._bait = sim_inventory.get_item_with_definition(old_bait.definition, ignore_hidden=True)
            if self._bait is not None:
                self._try_apply_bait_and_buffs()
            else:
                self._remove_bait_buffs()
                self.sim.ui_manager.set_interaction_icon_and_name(self.id, icon=None, name=self.get_name())
                notification = self.OUT_OF_BAIT_NOTIFICATION(self.sim, self.get_resolver())
                notification.show_dialog(additional_tokens=(old_bait,))
            if not sim_inventory.try_remove_object_by_id(old_bait.id):
                logger.error("Tried destroying the bait object, {}, but the destroy failed. It probably wasn't found in the sim's inventory or hidden inventory.", old_bait)
            old_bait.make_transient()

    def _add_bait_buffs(self):
        if self._bait:
            for (tag, bait_data) in FishingTuning.BAIT_TAG_DATA_MAP.items():
                if self._bait.has_tag(tag):
                    self._buff_handle_ids.append(self.sim.add_buff(bait_data.bait_buff))

    def _remove_bait_buffs(self):
        for handle_id in self._buff_handle_ids:
            self.sim.remove_buff(handle_id)
        self._buff_handle_ids = []

class PondFishingLocationGoFishingSuperInteraction(FishingLocationGoFishingSuperInteraction):
    THROW_INTO_POND_TUNING = sims4.tuning.tunable.TunableTuple(description="""
        Tuning fields for animating caught objects being thrown back into a
        pond.
        """, long_pond_throw_distance_threshold=sims4.tuning.tunable.Tunable(description="""
            The minimum distance between the sim and the edge that warrants 
            using the long throw distance when throwing caught objects
            back into the pond.
            """, tunable_type=float, default=3.65), medium_pond_throw_distance_threshold=sims4.tuning.tunable.Tunable(description="""
            The minimum distance between the sim and the edge that warrants
            using the medium throw distance when throwing caught objects back
            into the pond. If the sim is less than this distance away from the 
            fishing bobber, they will use the short throw distance
            when throwing back caught objects.
            """, tunable_type=float, default=2), throw_into_pond_xevt=sims4.tuning.tunable.Tunable(description="""
            The xevent used to play VFX when a caught object is thrown back into a
            pond. The effect is played on a script event because the vfx used
            depends on which object is chosen.
            """, tunable_type=int, default=201))
    FISHING_TARGET_ACTOR_NAME = 'pondFishingTarget'
    DISTANCE_PARAM_NAME = 'pondThrowDistance'
    LONG_DISTANCE_PARAM_VALUE = 'long'
    MEDIUM_DISTANCE_PARAM_VALUE = 'medium'
    SHORT_DISTANCE_PARAM_VALUE = 'short'

    def __init__(self, aop, context, **kwargs):
        super().__init__(aop, context, **kwargs)
        self._fishing_target = None
        self._discouragement_footprint = None

    def _entered_pipeline(self):
        self.register_on_path_planned_callback(self._path_planned_callback)
        return super()._entered_pipeline()

    @flexmethod
    def _constraint_gen(cls, inst, sim, target, *args, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        if not isinstance(target, Pond):
            yield Nowhere('PondConstraintSuperInteraction({}) target {} is not a pond.', inst_or_cls, target)
            return
        for constraint in super(__class__, inst_or_cls)._constraint_gen(sim, target, *args, **kwargs):
            if constraint.geometry is not None:
                logger.error('Constraint {} for {} has geometry. This is not allowed. All geometric constraints for pond fishing interactions must come from the cached fishing constraint on the pond object.', constraint, inst_or_cls, owner='skorman')
                yield Nowhere('Invalid geometric constraint ({}).', constraint)
                return
            yield constraint
        fishing_constraint = target.get_fishing_constraint()
        if not fishing_constraint:
            yield Nowhere('No valid fishing constraints')
            return
        yield fishing_constraint

    def _on_build_buy_exit(self):
        if self.transition is not None:
            return
        fishing_target_position = self._fishing_target.transform.translation
        fishing_target_position = sims4.math.Vector3(fishing_target_position.x, fishing_target_position.y, fishing_target_position.z)
        edges = self.target.fishing_target_positions_to_edges.get(fishing_target_position)
        if edges is None:
            self.cancel(FinishingType.OBJECT_CHANGED, cancel_reason_msg='Failed to find corresponding edge for fishing target.')
            return
        (start, stop) = edges
        edge_midpoint = (start + stop)/2
        if not self.target.validate_fishing_target_position(fishing_target_position, edge_midpoint):
            self.cancel(FinishingType.OBJECT_CHANGED, cancel_reason_msg='Fishing target is no longer valid')

    def _create_fishing_target(self, position):

        def setup_fishing_target(obj):
            obj.persistence_group = PersistenceGroups.NONE

        self._fishing_target = objects.system.create_object(PondUtils.INVISIBLE_FISHING_TARGET, init=setup_fishing_target)
        if self._fishing_target is None:
            self.cancel(FinishingType.TRANSITION_FAILURE, 'Failed to create fishing target.')
        angle = sims4.math.yaw_quaternion_to_angle(self.sim.orientation) + sims4.math.PI
        orientation = sims4.math.angle_to_yaw_quaternion(angle)
        routing_surface = SurfaceIdentifier(services.current_zone_id(), 0, SurfaceType.SURFACETYPE_POOL)
        self._fishing_target.move_to(translation=position, orientation=orientation, routing_surface=routing_surface)
        self.target.claim_fishing_target_position(position)
        build_buy.register_build_buy_exit_callback(self._on_build_buy_exit)
        sim_position = self.sim.intended_location.transform.translation
        polygon = build_rectangle_from_two_points_and_radius(position, sim_position, 0.5)
        sim_routing_surface = self.sim.routing_surface
        self._discouragement_footprint = PolygonFootprint(polygon, routing_surface=sim_routing_surface, cost=get_default_discouragement_cost(), footprint_type=FootprintType.FOOTPRINT_TYPE_OBJECT, enabled=True)
        self.sim.get_routing_context().ignore_footprint_contour(self._discouragement_footprint.footprint_id)
        UserFootprintHelper.force_move_sims_in_polygon(polygon, sim_routing_surface, exclude=(self.sim,))

    def _path_planned_callback(self, success, **kwargs):
        if not success:
            self.cancel(FinishingType.TRANSITION_FAILURE, 'Failed to plan path for pond fishing interaction')
        path_spec = self.transition._get_path_spec(self.sim)
        restrictions = path_spec.final_constraint.geometry.restrictions
        for restriction in restrictions:
            if isinstance(restriction, RelativeFacingRange):
                fishing_target_position = restriction.target
                position = sims4.math.Vector3(fishing_target_position.x, self.target.position.y, fishing_target_position.z)
                self._create_fishing_target(position)
                return
        self.cancel(FinishingType.TRANSITION_FAILURE, 'Failed to find fishing target location.')

    def setup_asm_default(self, asm, *args, **kwargs):
        if self._fishing_target is None:
            return False
        if not asm.set_actor(self.FISHING_TARGET_ACTOR_NAME, self._fishing_target):
            return False
        constraint_constants = PondUtils.FISHING_CONSTRAINT_DATA
        fishing_target_to_edge_distance = constraint_constants.distance_from_edge_to_fishing_target
        distance_vector = self._fishing_target.position - self.sim.position
        distance_squared = distance_vector.x**(2) + distance_vector.z**(2)
        pond_throw_tuning = self.THROW_INTO_POND_TUNING
        long_pond_throw_distance_squared = (fishing_target_to_edge_distance + pond_throw_tuning.long_pond_throw_distance_threshold)**(2)
        medium_pond_throw_distance_squared = (fishing_target_to_edge_distance + pond_throw_tuning.medium_pond_throw_distance_threshold)**(2)
        if distance_squared >= long_pond_throw_distance_squared:
            asm.set_parameter(self.DISTANCE_PARAM_NAME, self.LONG_DISTANCE_PARAM_VALUE)
        elif distance_squared >= medium_pond_throw_distance_squared:
            asm.set_parameter(self.DISTANCE_PARAM_NAME, self.MEDIUM_DISTANCE_PARAM_VALUE)
        else:
            asm.set_parameter(self.DISTANCE_PARAM_NAME, self.SHORT_DISTANCE_PARAM_VALUE)
        return super().setup_asm_default(asm, *args, **kwargs)

    def _exited_pipeline(self, *args, **kwargs):
        self.unregister_on_path_planned_callback(self._path_planned_callback)
        if self._fishing_target is not None:
            self.target.unclaim_fishing_target_position(self._fishing_target.position)
            self._fishing_target.destroy(source=self, cause='Fishing interaction exited pipeline')
        build_buy.unregister_build_buy_exit_callback(self._on_build_buy_exit)
        if self._discouragement_footprint is not None:
            self.sim.get_routing_context().remove_footprint_contour_override(self._discouragement_footprint.footprint_id)
        self._discouragement_footprint = None
        return super()._exited_pipeline(*args, **kwargs)

class FishingLocationExamineWaterSuperInteraction(FishingLocationSuperInteraction):
    EXAMINE_SUCCESS_NOTIFICATION = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        The notification that is displayed when a Sim successfully examines a fishing location.
        
        Notice that the text itself can't be tuned here. Those will be pulled
        from the Examine Localization Map it a fish is found that requires
        bait, or we'll use the Generic Examine Notification Text if there are
        no fish that require bait.
        """, locked_args={'text': None})
    BAIT_NOTIFICATION_TEXT_MAP = sims4.tuning.tunable.TunableMapping(key_type=sims4.tuning.tunable.TunableReference(manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True), key_name='Bait Buff', value_type=sims4.localization.TunableLocalizedStringFactory(description="""
            If the Sim examines the water and a fish in the water requires the
            tuned Bait Buff, there is a chance this is the string that will show
            up in the TNS.
            """), value_name='Notification Text')
    GENERIC_EXAMINE_NOTIFICATION_TEXT = sims4.localization.TunableLocalizedStringFactory(description="""
        If the Sim successfully examines the water but there are no fish that
        require bait, this is the string that will show in the notification.
        """)
    _notification_bait_types = singletons.EMPTY_SET

    @classmethod
    def _tuning_loaded_callback(cls):
        super()._tuning_loaded_callback()
        cls._notification_bait_types = frozenset(cls.BAIT_NOTIFICATION_TEXT_MAP)

    def _build_outcome_sequence(self):

        def end(_):
            if self.global_outcome_result == interactions.utils.outcome_enums.OutcomeResult.SUCCESS:
                self._show_success_notification()

        sequence = super()._build_outcome_sequence()
        return element_utils.build_critical_section_with_finally(sequence, end)

    def _decide_localized_string(self):
        fishing_data = self.get_fishing_data_from_target()
        if fishing_data is not None:
            required_baits = set()
            resolver = self.get_resolver()
            for fish in fishing_data.get_possible_fish_gen():
                bait = fish.fish.cls.required_bait_buff
                if bait in self._notification_bait_types and fish.fish.cls.can_catch(resolver):
                    required_baits.add(bait)
            if required_baits:
                chosen_bait = random.choice(list(required_baits))
                loc_string = self.BAIT_NOTIFICATION_TEXT_MAP.get(chosen_bait)
                return loc_string(self.sim)
        return self.GENERIC_EXAMINE_NOTIFICATION_TEXT(self.sim)

    def _show_success_notification(self):
        dialog = self.EXAMINE_SUCCESS_NOTIFICATION(self.sim, self.get_resolver(), text=lambda *_: self._decide_localized_string())
        dialog.show_dialog()

class FishingCatchMixerInteractionMixin:

    @property
    def bait(self):
        return self.super_interaction.bait

    def _get_fishing_data(self):
        return self.super_interaction.get_fishing_data_from_target()

    def create_object_and_add_to_inventory(self, sim, object_to_create, is_fish):
        if object_to_create is not None and sim.is_selectable:
            created_object = objects.system.create_object(object_to_create)
            if created_object is not None:
                created_object.update_ownership(sim)
                if is_fish:
                    created_object.initialize_fish(sim)
                if sim.inventory_component.can_add(created_object):
                    sim.inventory_component.player_try_add_object(created_object)
                elif not build_buy.move_object_to_household_inventory(created_object):
                    logger.error('FishingInteractions: Failed to add object {} to household inventory.', created_object, owner='rmccord')
            return created_object

class FishingLocationCatchMixerInteraction(FishingCatchMixerInteractionMixin, interactions.base.mixer_interaction.MixerInteraction):

    @staticmethod
    def _verify_tunable_callback(instance_class, tunable_name, source, value, **kwargs):
        if not value:
            logger.error("""Junk Objects is empty. It needs at least one junk
            item. The tuning is located in the
            FishingLocationCatchMixerInteraction module tuning""")

    JUNK_OBJECTS = TunableList(description="""
        A list of junk objects that can be caught when fishing.
        """, tunable=TunableTuple(definition=TunableReference(description="""
                The possible junk object a Sim can catch. These will just be
                randomly picked each time the Sim is supposed to catch junk.
                """, manager=services.definition_manager()), throw_into_pond_vfx=PlayEffect.TunableFactory(description="""
                The effect to play on the junk object when it is thrown back
                into a pond.
                """)), verify_tunable_callback=_verify_tunable_callback)
    BASE_CATCH_CHANCE = sims4.tuning.tunable.TunablePercent(description="""
        The base chance that a Sim will actually catch something here. This
        chance can be modified using the skill curve.
        """, default=80)
    BASE_CATCH_SUCCESS_LUCK_DATA = TunableLuckOptionData()
    BASE_CATCH_FAILURE_LUCK_DATA = TunableLuckOptionData()
    CATCH_CHANCE_MODIFIER_CURVE = tunable_multiplier.TunableSkillModifierCurve.TunableFactory(description="""
        This curve represents the chance to catch something.
        """, axis_name_overrides=('Skill Level', 'Catch Chance Multiplier'), locked_args={'subject': interactions.ParticipantType.Actor})
    BUFF_CATCH_FISH_WITH_BAIT = buffs.tunable.TunableBuffReference(description="""
        The invisible buff that a sim will get any time they catch a fish while
        using bait. This will be given along with the buff provided by Buff
        Catch Any Fish. This is meant to help aspirations/achievements know
        when a fish was caught with bait.
        """)
    CATCH_ENDANGERED_FISH = TunableTuple(description="""
        Tunings associated with endangered fish.
        """, dialog=TunableUiDialogOkCancelReference(description="""
            The dialog with ok/cancel buttons that will display, asking the 
            user if they want to release/keep endangered fish.
            """, pack_safe=True), tests=TunableTestSet(description="""
            Tests to run to see if fish is endangered.
            """), loots_on_ok=TunableList(description="""
            A list of loots to be run when Ok button clicked.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True)), loots_on_cancel=TunableList(description="""
            A list of loots to be run when Cancel button clicked.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True)))
    CATCH_FISH_NOTIFICATION = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        The notification that is displayed when a Sim successfully catches a fish.
        """, locked_args={'text': None, 'icon': None})
    CATCH_FISH_NOTIFICATION_WITH_LUCK = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        The notification that is displayed when a Sim successfully catches a fish thanks to Luck.
        """, locked_args={'text': None, 'icon': None})
    CATCH_FISH_NOTIFICATION_TEXT = sims4.localization.TunableLocalizedStringFactory(description="""
        The text of the notification that is displayed when a Sim successfully catches a fish.
        
        The localization tokens for the Text field are:
        {0} = Sim - e.g. {0.SimFirstName}
        {1} = The Fishing Location Object - e.g. {1.ObjectName}
        {2.String} = Fish Type/Default Name
        {3.String} = Localized Fish Weight, see FishObject tuning to change the localized string for fish weight
        {4.String} = Fish Value, in usual simoleon format
        """)
    CATCH_FISH_NOTIFICATION_TEXT_WITH_LUCK = sims4.localization.TunableLocalizedStringFactory(description="""
        The text of the notification that is displayed when a Sim successfully catches a fish due to luck.
        
        The localization tokens for the Text field are:
        {0} = Sim - e.g. {0.SimFirstName}
        {1} = The Fishing Location Object - e.g. {1.ObjectName}
        {2.String} = Fish Type/Default Name
        {3.String} = Localized Fish Weight, see FishObject tuning to change the localized string for fish weight
        {4.String} = Fish Value, in usual simoleon format
        {5.String} = The name of the luck level that impacted the outcome.
        """)
    CATCH_FISH_NOTIFICATION_BAIT_TEXT = sims4.localization.TunableLocalizedStringFactory(description="""
        If the Sim catches a fish because of bait, this is the text that
        will be displayed in the 'Catch Fish Notification'.
        {0.String} = Fish Type
        {1.String} = Bait Type
        """)
    CATCH_TREASURE_NOTIFICATION = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        The notification that is displayed when a Sim catches a treasure chest.
        The icon will be the object that is caught.
        In the text, token 2 is the object that is caught. This will allow the
        use of {2.ObjectName}.
        """, locked_args={'icon': None})
    CATCH_TREASURE_NOTIFICATION_WITH_LUCK = ui.ui_dialog_notification.UiDialogNotification.TunableFactory(description="""
        The notification that is displayed when a Sim catches a treasure chest thanks to Luck.
        The icon will be the object that is caught.
        In the text, token 2 is the object that is caught. This will allow the
        use of {2.ObjectName}.
        """, locked_args={'icon': None})
    TREASURE_PROP_OBJECT = sims4.tuning.tunable.TunableReference(description="""
        The object to use as the treasure chest prop.
        """, manager=services.definition_manager())
    OUTCOME_TYPE_OTHER = 0
    OUTCOME_TYPE_FISH = 1
    OUTCOME_TYPE_TREASURE = 2
    INSTANCE_TUNABLES = {'fishing_outcomes': TunableTuple(description="""
            This is how we play different content depending on fishing results.
            """, catch_fish_outcome_actions=TunableOutcomeActions(description="""
                The outcome actions that will be used if a Sim catches a fish.
                """), catch_junk_outcome_actions=TunableOutcomeActions(description="""
                The outcome actions that will be used if a Sim catches junk.
                """), catch_treasure_outcome_actions=TunableOutcomeActions(description="""
                The outcome actions that will be used if a Sim catches treasure.
                """), catch_nothing_outcome_actions=TunableOutcomeActions(description="""
                The outcome actions that will be used if a Sim catches nothing.
                """), tuning_group=GroupNames.CORE), 'luck_config': OptionalTunable(description="""
            If enabled, we will use Luck to influence the outcome.
            """, tunable=LuckConfig.TunableFactory())}
    REMOVE_INSTANCE_TUNABLES = ('outcome',)

    def _get_random_junk_info(self):
        return random.choice(self.JUNK_OBJECTS)

    def _build_outcome_sequence(self) -> 'Element':
        fishing_data = self._get_fishing_data()
        show_luck_impact = False
        current_luck_level = None
        object_to_create = None
        created_object = None
        sim = self.sim
        outcome_type = self.OUTCOME_TYPE_OTHER
        outcome_actions = self.fishing_outcomes.catch_nothing_outcome_actions
        prop_override = None
        pond_throw_vfx = None
        (succeeded, luck_result) = self._is_successful_catch()
        if luck_result is not None:
            show_luck_impact = luck_result.should_show_impacts
            current_luck_level = luck_result.luck_level
        if succeeded:
            fishing_result = fishing_data.choose_any(self.get_resolver(), self.luck_config)
            if fishing_result.chosen_category != FishingChoiceCategory.NONE and fishing_result.should_show_luck_impact:
                show_luck_impact = True
                current_luck_level = fishing_result.luck_level
            if fishing_result.chosen_category == FishingChoiceCategory.JUNK:
                outcome_actions = self.fishing_outcomes.catch_junk_outcome_actions
                junk_info = self._get_random_junk_info()
                prop_override = junk_info.definition
                pond_throw_vfx = junk_info.throw_into_pond_vfx
            elif fishing_result.chosen_category == FishingChoiceCategory.TREASURE:
                outcome_actions = self.fishing_outcomes.catch_treasure_outcome_actions
                object_to_create = fishing_result.chosen_item
                prop_override = self.TREASURE_PROP_OBJECT
                outcome_type = self.OUTCOME_TYPE_TREASURE
            elif fishing_result.chosen_category == FishingChoiceCategory.FISH:
                outcome_actions = self.fishing_outcomes.catch_fish_outcome_actions
                object_to_create = fishing_result.chosen_item
                prop_override = object_to_create
                outcome_type = self.OUTCOME_TYPE_FISH
            if object_to_create is not None and sim.is_selectable:
                created_object = objects.system.create_object(object_to_create)
                if created_object is not None:
                    created_object.update_ownership(sim)
                    self.context.create_target_override = created_object
        bait_ids = None
        if self.bait is not None:
            bait_ids = (self.bait.id,)
        self.interaction_parameters['picked_item_ids'] = bait_ids
        is_fish = outcome_actions is self.fishing_outcomes.catch_fish_outcome_actions
        outcome = FishingLocationCatchOutcome(outcome_actions, prop_override, is_fish, pond_throw_vfx)

        def end(_:'Timeline') -> 'Optional[bool]':
            if created_object is None:
                return
            resolver = self.get_resolver()
            if show_luck_impact:
                current_luck_level.impact_loot.apply_to_resolver(resolver)
                for loot in self.luck_config.loot_actions:
                    loot.apply_to_resolver(resolver)
            is_dialog_show = False
            if outcome_type == self.OUTCOME_TYPE_FISH:
                created_object.initialize_fish(sim)
                self._apply_caught_fish_buff(created_object)
                self._show_catch_fish_notification(sim, created_object, show_luck_impact, current_luck_level)
                self.super_interaction.kill_and_try_reapply_bait()
                if self.CATCH_ENDANGERED_FISH.dialog is not None and self.CATCH_ENDANGERED_FISH.tests.run_tests(resolver):
                    is_dialog_show = True
                    dialog = self.CATCH_ENDANGERED_FISH.dialog(sim, resolver=resolver)

                    def on_response(dialog:'UiDialogOkCancel') -> 'None':
                        if dialog.accepted:
                            for loot in self.CATCH_ENDANGERED_FISH.loots_on_ok:
                                loot.apply_to_resolver(resolver)
                            created_object.destroy(source=self, cause='Released endangered fish.')
                        else:
                            for loot in self.CATCH_ENDANGERED_FISH.loots_on_cancel:
                                loot.apply_to_resolver(resolver)
                            self._add_fish_to_inventory(created_object)

                    dialog.show_dialog(on_response=on_response)
            elif outcome_type == self.OUTCOME_TYPE_TREASURE:
                self._show_catch_treasure_notification(sim, created_object, show_luck_impact)
            if not is_dialog_show:
                self._add_fish_to_inventory(created_object)

        return element_utils.build_critical_section_with_finally(outcome.build_elements(self, update_global_outcome_result=True), end)

    def _add_fish_to_inventory(self, fish_object):
        if self.sim.inventory_component.can_add(fish_object):
            self.sim.inventory_component.player_try_add_object(fish_object)
        elif not build_buy.move_object_to_household_inventory(fish_object):
            logger.error('FishingInteractions: Failed to add object {} to household inventory.', fish_object, owner='rmccord')

    def _is_successful_catch(self) -> 'Tuple[bool, Optional[LuckChoiceResult]]':
        luck_service = services.get_luck_service()
        uses_luck = self.luck_config is not None and luck_service is not None
        resolver = self.get_resolver()
        modifier = self.CATCH_CHANCE_MODIFIER_CURVE.get_multiplier(resolver, self.sim)
        chance = self.BASE_CATCH_CHANCE*100*modifier
        if not uses_luck:
            return (sims4.random.random_chance(chance), None)
        inverse_chance = 100 - chance
        options = [LuckOption(weight=chance, perceived_value=self.BASE_CATCH_SUCCESS_LUCK_DATA.player_perception, user_data=True, show_luck_impacts=self.BASE_CATCH_SUCCESS_LUCK_DATA.show_impacts), LuckOption(weight=inverse_chance, perceived_value=self.BASE_CATCH_FAILURE_LUCK_DATA.player_perception, user_data=False, show_luck_impacts=self.BASE_CATCH_FAILURE_LUCK_DATA.show_impacts)]
        result = luck_service.choose_with_luck(self, options, resolver, self.luck_config)
        return (result.selected_option.user_data, result)

    def _show_catch_fish_notification(self, sim:'Sim', fish:'GameObject', show_luck_impact:'bool', current_luck_level:'Optional[LuckLevel]') -> 'None':
        notification_to_show = self.CATCH_FISH_NOTIFICATION
        if show_luck_impact:
            notification_to_show = self.CATCH_FISH_NOTIFICATION_WITH_LUCK
        notification = notification_to_show(sim, self.get_resolver(), text=lambda *_: self._get_catch_notification_text(fish, show_luck_impact, current_luck_level))
        notification.show_dialog(icon_override=IconInfoData(obj_instance=fish))

    def _get_catch_notification_text(self, fish:'GameObject', show_luck_impact:'bool', current_luck_level:'Optional[LuckLevel]') -> 'LocalizedString':
        type_loc_string = sims4.localization.LocalizationHelperTuning.get_object_name(fish.definition)
        value_loc_string = sims4.localization.LocalizationHelperTuning.get_money(fish.current_value)
        weight_loc_string = fish.get_localized_weight()
        tokens = self.get_localization_tokens() + (type_loc_string, weight_loc_string, value_loc_string)
        if show_luck_impact:
            tokens += (current_luck_level.name(self.sim),)
            text = self.CATCH_FISH_NOTIFICATION_TEXT_WITH_LUCK(*tokens)
        else:
            text = self.CATCH_FISH_NOTIFICATION_TEXT(*tokens)
        if self.sim.has_buff(fish.required_bait_buff):
            if self.bait is not None:
                bait_loc_string = sims4.localization.LocalizationHelperTuning.get_object_name(self.bait.definition)
                text = sims4.localization.LocalizationHelperTuning.get_new_line_separated_strings(text, self.CATCH_FISH_NOTIFICATION_BAIT_TEXT(type_loc_string, bait_loc_string))
            else:
                logger.error('Fish ({}) required buff exist, but bait could be found.', fish)
        return text

    def _apply_caught_fish_buff(self, fish):
        for buff_ref in fish.get_catch_buffs_gen():
            self.sim.add_buff_from_op(buff_type=buff_ref.buff_type, buff_reason=buff_ref.buff_reason)
        if self.bait is not None:
            self.sim.add_buff_from_op(buff_type=self.BUFF_CATCH_FISH_WITH_BAIT.buff_type, buff_reason=self.BUFF_CATCH_FISH_WITH_BAIT.buff_reason)

    def _show_catch_treasure_notification(self, sim:'Sim', treasure:'GameObject', show_luck_impact:'bool') -> 'None':
        notification_to_show = self.CATCH_TREASURE_NOTIFICATION
        if show_luck_impact:
            notification_to_show = self.CATCH_TREASURE_NOTIFICATION_WITH_LUCK
        notification = notification_to_show(sim, self.get_resolver())
        notification.show_dialog(icon_override=IconInfoData(obj_instance=treasure), additional_tokens=(treasure,))

class FishingLocationCatchOutcome(interactions.utils.outcome.InteractionOutcomeSingle):
    PROP_NAME = 'collectFish'
    FISH_TYPE_NAME = 'fishType'

    def __init__(self, actions, prop_override, is_fish, pond_throw_vfx):
        super().__init__(actions)
        self._prop_override = prop_override
        self._is_fish = is_fish
        self._pond_throw_vfx = pond_throw_vfx

    def _setup_pond_asm_overrides(self, interaction, asm):
        pond_throw_tuning = PondFishingLocationGoFishingSuperInteraction.THROW_INTO_POND_TUNING

        def play_pond_throw_vfx(*_, **__):
            obj = asm.get_actor_by_name(self.PROP_NAME)
            if obj is not None and obj.definition is self._prop_override:
                vfx = self._pond_throw_vfx(obj)
                vfx.start()

        interaction.store_event_handler(play_pond_throw_vfx, handler_id=pond_throw_tuning.throw_into_pond_xevt)

    def _build_elements(self, interaction):
        sim = interaction.sim

        def setup_asm_override(asm):
            result = sim.posture.setup_asm_interaction(asm, sim, None, 'x', None)
            if not result:
                return result
            prop_override = sims4.collections.FrozenAttributeDict({'states_to_override': (), 'special_cases': None, 'from_actor': None, 'definition': self._prop_override, 'sharing': None, 'set_as_actor': None, 'from_participant': None})
            if self._prop_override is not None:
                asm.set_prop_override(self.PROP_NAME, prop_override)
            if self._is_fish:
                asm.set_parameter(self.FISH_TYPE_NAME, self._prop_override.cls.fish_type)
            if self._pond_throw_vfx is not None and isinstance(interaction.target, Pond):
                self._setup_pond_asm_overrides(interaction, asm)
            return True

        return interactions.utils.outcome.build_outcome_actions(interaction, self._actions, setup_asm_override=setup_asm_override)

