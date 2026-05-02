# Decompiled with unpyc3
import date_and_time
import elements
import sims4
from animation.animation_utils import flush_all_animations
from element_utils import build_element
from elements import SubclassableGeneratorElement
from event_testing.resolver import SingleObjectResolver
from interactions.utils.loot_ops import StateChangeLootOp
from interactions.utils.routing import PlanRoute, FollowPath
from interactions.utils.tested_variant import TunableTestedVariant
from routing.object_routing.object_route_variants import ObjectRoutingBehaviorFromWaypointGenerator, ObjectRoutingBehaviorFromRoutingSlotConstraint, ObjectRouteFromRoutingFormation, ObjectRouteFromFGL, ObjectRouteFromTargetObject, ObjectRouteFromParticipantType, ObjectRoutingBehaviorFromLocator, ObjectRouteFromCreatedObject, ObjectRouteFromSocialTransform
from routing.object_routing.object_routing_behavior_actions import ObjectRoutingBehaviorActionDestroyObjects, ObjectRoutingBehaviorActionAnimation, ObjectRoutingBehaviorActionApplyLoot, ObjectRoutingBehaviorActionProceduralAnimationRotation
from routing.object_routing.object_routing_priority import ObjectRoutingPriority
from routing.walkstyle.walkstyle_request import WalkStyleRequest
from services.object_routing_service import ObjectRoutingService
from sims4.callback_utils import CallableList
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunableList, TunableVariant, TunableSet, Tunable, TunableEnumEntry, TunableReference
import element_utils
import services
logger = sims4.log.Logger('ObjectRoutingBehavior', default_owner='bnguyen')

class ObjectRoutingBehavior(SubclassableGeneratorElement, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'route': TunableVariant(description="""
            Define how this object routes when this behavior is active.
            """, from_waypoints=ObjectRoutingBehaviorFromWaypointGenerator.TunableFactory(), DEPRECATED_from_slot_constraint=ObjectRoutingBehaviorFromRoutingSlotConstraint.TunableFactory(description="""
                Do Not Use! This option has been deprecated and replaced with from_target_object option. That should
                be able to do anything this could do. If you have any questions please see your friendly GPE.
                """, deprecated=True), from_routing_formation=ObjectRouteFromRoutingFormation.TunableFactory(), from_fgl=ObjectRouteFromFGL.TunableFactory(), from_target_object=ObjectRouteFromTargetObject.TunableFactory(), from_created_object=ObjectRouteFromCreatedObject.TunableFactory(), DEPRECATED_from_participant_type=ObjectRouteFromParticipantType.TunableFactory(description="""
                Do Not Use! This option has been deprecated and replaced with the from_target_object option. That should
                be able to do anything this can do plus some extra functionality. If you have any questions please see
                your friendly GPE.
                """, deprecated=True), from_locator=ObjectRoutingBehaviorFromLocator.TunableFactory(), from_social_transform=ObjectRouteFromSocialTransform.TunableFactory(locked_args={'one_shot': True}), default='from_waypoints'), 'pre_route_animation': OptionalTunable(description="""
            If enabled, the routing object will play this animation before any
            route planning/following happens.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ANIMATION), class_restrictions=('ObjectAnimationElement',))), 'routing_actions': TunableList(description="""
            A list of things the routing object can do once they have reached a routing destination.
            -These will not play if the object doesn't perform a route, if the route fails, the behavior is cancelled,
             or after a hard stop (restarted/destroyed).
            -This is a good place to tune behaviors that you want to happen ONLY if the object reaches its destination.
            
            Notes:
            -Use target_action_rules instead if your route type is FromTargetObject.
            -If this behavior uses waypoints, routing actions will occur after every waypoint destination is reached.
            
            Example usage:
            Assume you have a routing behavior that gets a robot vacuum to route to a dust pile, play an animation, then
            destroy the dust pile.  The animation and object destruction would be handled as routing actions since they
            should only occur if the robot vacuum actually reaches the dust pile.
            """, tunable=TunableVariant(play_animation=ObjectRoutingBehaviorActionAnimation.TunableFactory(), destroy_objects=ObjectRoutingBehaviorActionDestroyObjects.TunableFactory(), apply_loot=ObjectRoutingBehaviorActionApplyLoot.TunableFactory(), procedural_animation_rotation=ObjectRoutingBehaviorActionProceduralAnimationRotation.TunableFactory(), default='play_animation')), 'termination_loot': TunableSet(description="""
            WARNING: Pushing states here that can trigger new routing behaviors can cause problems.  You should tune
            these state changes in \"routing actions\", \"target action rules\", or \"success loot\". 
        
            Loot that is applied to the routing object when the behavior is terminated.
            -These are granted  after normal completion, if any route fails occur, or the behavior is cancelled.
            -These will not be granted after a hard stop (restarted/destroyed).
            -This is a good place to tune loot that must occur at the end of the routing behavior.
            
            Notes:
            -There are few valid examples where you'd actually want to use this.  In general, a combination
            of \"success loot\" and \"route fail loot\" is usually the better option.
            
            Example usage:
            (This is a purely theoretical example) Assume you have a routing behavior that gets an object to route to a
            location then destroy itself.  Let's also assume you want the object to be destroyed no matter if the
            route failed or the behavior was cancelled. This is where you'd want to tune the destruction loot.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'success_loot': TunableSet(description="""
            Loot that is applied to the routing object when the behavior completes successfully.
            -Success in this case means the behavior was not cancelled mid route, a route fail did not occur,
             and the routing actions have completed successfully.
            -This loot is not granted after a hard stop (restarted/destroyed).
            -This is a good place to tune loot that you want to occur at the end of a successful routing behavior run.
            
            Example usage:
            Assume you have a routing behavior that gets a chicken to route to a food pile, eat from it, then \"walk away\"
            if the behavior completed successfully.  The state to trigger the \"walk away\" behavior would be tuned here.
            If a sim runs \"call over\" on the chicken while it is routing to the food pile, the \"walk away\" would
            be skipped since the behavior did not complete successfully due to it being cancelled by the new behavior
            pushed by the \"call over\" interaction.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',))), 'walkstyle_override': OptionalTunable(description="""
            If enabled, we will override the default walkstyle for any routes
            in this routing behavior.
            """, tunable=TunableTestedVariant(description="""
                Specify a walkstyle override to use (either a single walkstyle
                or pick one based on tests). 
                """, tunable_type=WalkStyleRequest.TunableFactory(description="""
                    The walkstyle override to use.
                    """), is_noncallable_type=True)), 'clear_locomotion_mask': Tunable(description="""
            If enabled, override the locomotion queue mask.  This mask controls
            which Animation Requests and XEvents get blocked during locomotion.
            By default, the mask blocks everything.  If cleared, it blocks
            nothing.  It also lowers the animation track used by locomotion to 
            9,999 from the default of 10,000.  Use with care, ask your GPE.
            """, tunable_type=bool, default=False), 'object_routing_priority': TunableEnumEntry(description="""
            ObjectRoutingBehaviors with a higher value priority will be allowed to route more often when at the routing
            SoftCap.  Values are defined in ObjectRoutingPriority module tuning.
            """, tunable_type=ObjectRoutingPriority, default=ObjectRoutingPriority.NONE, invalid_enums=(ObjectRoutingPriority.NONE,)), 'interruptible': Tunable(description="""
            When at the routing SoftCap, multi-route behaviors can be interrupted to allow other objects to route.
            If this value is set to false and this behavior has multiple routes, it won't be interrupted.
            """, tunable_type=bool, default=True)}

    def __init__(self, obj, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._obj = obj
        self._route_data = self.route(obj)
        self._canceled = False
        self._pre_route_element = None
        self._path_element = None
        self._route_successful = False
        self._on_run_completed = CallableList()
        self._run_route_success = True
        self.restarting = False

    @classmethod
    def _get_tuning_suggestions(cls, print_suggestion):
        state_change_loot = []
        for loot in cls.termination_loot:
            for action in loot.loot_actions:
                if type(action) is StateChangeLootOp:
                    state_change_loot.append(loot)
                    break
        if len(state_change_loot) > 0:
            print_suggestion('The following loot actions contain state changes and are tuned as termination loot: {}. If any of these states lead to a new routing behavior, they should be tuned in: routing actions, success loot, or target action rules instead.', state_change_loot, owner='bnguyen')

    def consumes_social_transform_constraint(self):
        return self._route_data.consumes_social_transform_constraint()

    def register_run_completed_callback(self, callback):
        self._on_run_completed.register(callback)

    def _do_single_route_gen(self, timeline, route):
        if not (route and route.goals):
            yield from self._do_route_fail_gen(timeline)
            self._route_data.release_target()
            return True
            yield
        self._path_element = plan_primitive = PlanRoute(route, self._obj)
        result = yield from element_utils.run_child(timeline, plan_primitive)
        if not result:
            return result
            yield
        nodes = plan_primitive.path.nodes
        if not (nodes and nodes.plan_success):
            yield from self._do_route_fail_gen(timeline)
            return True
            yield
        if self._canceled:
            return False
            yield
        plan_primitive.path.blended_orientation = self._route_data.get_randomize_orientation()
        mask_override = None
        track_override = None
        if self.clear_locomotion_mask:
            mask_override = 0
            track_override = 9999
        self._path_element = follow_path_element = FollowPath(self._obj, plan_primitive.path, track_override=track_override, mask_override=mask_override)
        result = yield from element_utils.run_child(timeline, follow_path_element)
        if not result:
            return result
            yield
        if self._canceled:
            return False
            yield
        for action in self.routing_actions:
            result = yield from action.run_action_gen(timeline, self._obj, self._route_data.get_target())
            if not result:
                return result
                yield
        self._route_successful = True
        return True
        yield

    def _run_gen(self, timeline):
        yield from self._acquire_routing_reservation(timeline)
        if self.pre_route_animation is not None:
            animation_element = self.pre_route_animation(self._obj)
            self._pre_route_element = build_element((animation_element, flush_all_animations))
            anim_result = yield from element_utils.run_child(timeline, self._pre_route_element)
            if not anim_result:
                self._on_run_completed(False)
                services.get_object_routing_service().release_routing_reservation(self._obj)
                return anim_result
                yield
        result = yield from self._run_gen_internal(timeline)
        self._on_run_completed(result and self._run_route_success)
        if self._route_data.one_shot and self._obj.get_running_behavior() is self:
            self._obj.stop_running_object_routing_behavior()
        return True
        yield

    def _run_gen_internal(self, timeline):

        def do_routes(timeline):
            result = False
            object_routing_service = services.get_object_routing_service()
            route_gen = self._route_data.get_routes_gen()
            while True:
                try:
                    route = next(route_gen)
                except StopIteration as ex:
                    if ex.value is False:
                        yield from self._do_route_fail_gen(timeline)
                        result = False
                    break
                except Exception as ex:
                    logger.exception('Exception while generating object routes: ', exc=ex)
                    result = False
                    break
                if not object_routing_service.has_routing_reservation(self._obj):
                    yield from self._acquire_routing_reservation(timeline)
                result = yield from self._do_single_route_gen(timeline, route)
                if self.interruptible:
                    object_routing_service.release_routing_reservation(self._obj)
                if not result:
                    break
            object_routing_service.release_routing_reservation(self._obj)
            if not result:
                yield from element_utils.run_child(timeline, element_utils.sleep_until_next_tick_element())
            return result
            yield

        route_result = True
        should_plan_route = self._route_data.should_plan_route()
        if should_plan_route:
            if self.walkstyle_override is None:
                route_result = yield from do_routes(timeline)
            else:
                resolver = SingleObjectResolver(self._obj)
                walkstyle_override = self.walkstyle_override(resolver=resolver)
                walkstyle_request = walkstyle_override(self._obj)
                route_result = yield from element_utils.run_child(timeline, walkstyle_request(sequence=do_routes))
        else:
            services.get_object_routing_service().release_routing_reservation(self._obj)
        target = self._route_data.get_target()
        if target:
            route_result = yield from self._perform_target_action_rules(target, timeline, route_result)
        elif not should_plan_route:
            self._route_data.on_no_target()
        if not self.restarting:
            resolver = SingleObjectResolver(self._obj)
            for loot_action in self.termination_loot:
                loot_action.apply_to_resolver(resolver)
            if self._route_successful:
                for loot_action in self.success_loot:
                    loot_action.apply_to_resolver(resolver)
        if not self._route_data.should_plan_route():
            yield from element_utils.run_child(timeline, element_utils.sleep_until_next_tick_element())
        if not route_result:
            self._route_data.release_target()
        return route_result
        yield

    def _perform_target_action_rules(self, target, timeline, route_result):

        def _perform_target_action_rules_internal(handler):
            try:
                yield from self._route_data.do_target_action_rules_gen(timeline, self._route_successful)
            finally:
                handler.end_reservation()

        if target.is_sim or not self._route_data.requires_target_reservation():
            yield from self._route_data.do_target_action_rules_gen(timeline, self._route_successful)
        elif not target.is_terrain:
            existing_reservation_handler = self._route_data.get_target_reservation_handler()
            if existing_reservation_handler:
                yield from _perform_target_action_rules_internal(existing_reservation_handler)
            else:
                reservation_handler = target.get_reservation_handler(self._obj)
                if reservation_handler and reservation_handler.may_reserve():
                    reservation_handler.begin_reservation()
                    yield from _perform_target_action_rules_internal(reservation_handler)
                else:
                    self._route_data.on_no_target()
                    route_result = False
        return route_result
        yield

    def _do_route_fail_gen(self, timeline):
        self._run_route_success = False
        yield from self._route_data.do_route_fail_gen(timeline)

    def release_target(self):
        self._route_data.release_target()

    def _soft_stop(self):
        self._canceled = True
        if self._pre_route_element is not None:
            self._pre_route_element.trigger_soft_stop()
        if self._path_element is not None:
            self._path_element.trigger_soft_stop()
        services.get_object_routing_service().stop_routable_object(self._obj, False)
        return super()._soft_stop()

    def _hard_stop(self):
        services.get_object_routing_service().stop_routable_object(self._obj, True)
        super()._hard_stop()

    def get_target_object(self):
        if self._route_data is not None:
            return self._route_data.get_target_object()
        else:
            return

    def _acquire_routing_reservation(self, timeline):
        object_routing_service = services.get_object_routing_service()
        while not self._canceled and not object_routing_service.has_routing_reservation(self._obj):
            if object_routing_service.can_object_route(self._obj):
                object_routing_service.acquire_routing_reservation(self._obj)
            else:
                wait_time_span = date_and_time.create_time_span(minutes=ObjectRoutingService.ROUTE_WAIT_DURATION)
                self._pre_route_element = build_element((elements.SoftSleepElement(wait_time_span),))
                object_routing_service.register_sleep_element(self._obj, self._pre_route_element)
                yield from element_utils.run_child(timeline, self._pre_route_element)

    def needs_replan(self):
        if self._path_element is None or self._path_element.path is None or self._path_element.path.nodes is None:
            return False
        return self._path_element.path.nodes.needs_replan()

