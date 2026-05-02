# Decompiled with unpyc3
from animation.animation_element import animate_states
from animation.locked_params import LockedParamCategory, LockedParamsContext, can_log_asm_parameters
from balloon.balloon_utils import create_weighted_random_balloon_request
from balloon.balloon_variant import BalloonVariant
from event_testing.resolver import SingleObjectResolver
from interactions.utils.tested_variant import TunableTestedVariant
from objects.components.types import IDLE_COMPONENT
from objects.slots import get_surface_height_parameter_for_object
from routing.walkstyle.walkstyle_tuning import TunableWalkstyle
from sims4.tuning.instances import TunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import Tunable, TunableList, OptionalTunable, TunableInteractionAsmResourceKey, TunableTuple
from sims4.tuning.tunable_base import SourceQueries
from sims4.utils import blueprintmethod
from singletons import DEFAULT
import animation
import elements
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('ObjectAnimations', default_owner='rmccord')

class ObjectPose(TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ANIMATION)):
    INSTANCE_TUNABLES = {'asm': TunableInteractionAsmResourceKey(description="""
            The animation state machine for this pose.
            """, default=None), 'state_name': Tunable(description="""
            The animation state name for this pose.
            """, tunable_type=str, default=None, source_location='asm', source_query=SourceQueries.ASMState)}

    def __init__(self, init_blueprint_func=None, *args, **kwargs):
        if init_blueprint_func is not None:
            init_blueprint_func(self)

class ObjectAnimationElement(elements.ParentElement, TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ANIMATION)):
    ASM_SOURCE = 'asm_key'
    INSTANCE_TUNABLES = {ASM_SOURCE: TunableInteractionAsmResourceKey(description="""
            The ASM to use.
            """, default=None, category='asm'), 'actor_name': Tunable(description="""
            The name of the actor in the ASM.
            """, tunable_type=str, default=None, source_location=ASM_SOURCE, source_query=SourceQueries.ASMActorAll), 'target_name': OptionalTunable(description="""
            If enabled, some portion of this object animation expects the actor
            to interact with another object. The object must be set by whatever
            system uses the ASM. In and of itself, the Idle component never sets
            this actor.
            """, tunable=Tunable(tunable_type=str, default=None, source_location='../' + ASM_SOURCE, source_query=SourceQueries.ASMActorAll)), 'initial_state': OptionalTunable(description="""
            The name of the initial state in the ASM you expect your actor to be
            in when running this AnimationElement. If you do not tune this we
            will use the entry state which is usually what you want.
            """, tunable=Tunable(tunable_type=str, default=None, source_location='../' + ASM_SOURCE, source_query=SourceQueries.ASMState), disabled_value=DEFAULT, disabled_name='use_default', enabled_name='custom_state_name'), 'begin_states': TunableList(description="""
            A list of states to play.
            """, tunable=str, source_location=ASM_SOURCE, source_query=SourceQueries.ASMState), 'end_states': TunableList(description="""
            A list of states to play after looping.
            """, tunable=str, source_location=ASM_SOURCE, source_query=SourceQueries.ASMState), 'balloon_tuning': TunableTuple(balloons=TunableList(description="""
                A list of possible balloons to show.
                """, tunable=BalloonVariant.TunableFactory()), balloon_delay=Tunable(description="""
                The number of seconds after the start of the animation
                to trigger the balloon. A negative number will count backwards
                from the end of the animation.
                """, tunable_type=float, default=0), balloon_delay_random_offset=Tunable(description="""
                A random time offset added to balloon requests.
                Will always offset the delay time later and requires the delay
                time be set to a number. A value of 0 has no randomization.
                """, tunable_type=float, default=0)), 'repeat': Tunable(description="""
            If this is checked, then the begin_states will loop until the
            controlling sequence (e.g. state change on idle component) ends. 
            At that point, end_states will play.
            
            This tunable allows you to create looping one-shot states. The
            effects of this tunable on already looping states is undefined.
            """, tunable_type=bool, default=False), 'use_surface_height': Tunable(description="""
            If checked, the asm will be provided with the surfaceHeight
            global parameter, which uses slot height tuning to resolve the 
            height of the target object to a parameter value. 
            """, tunable_type=bool, default=False), 'include_object_children_in_fade': Tunable(description="""
            If True, fade events on the object will apply to the object's
            children. If False, only the object is affected by the fade event.
            """, tunable_type=bool, default=False), 'animation_walkstyle_override': OptionalTunable(description="""
            If enabled, we will send this walkstyle for the walkstyle and
            walkstyle_override parameter on the actor in the ASM.
            """, tunable=TunableTestedVariant(description="""
                Specify the single walkstyle to use, or a suite of tests
                to decide which walkstyle to use for the animation.
                """, tunable_type=TunableWalkstyle(description="""
                    The walkstyle override to use.
                    """), is_noncallable_type=True))}

    def __init__(self, owner, use_asm_cache=True, target=None, use_surface_height=False, init_blueprint_func=None, **animate_kwargs):
        super().__init__()
        if init_blueprint_func is not None:
            init_blueprint_func(self)
        self.owner = owner
        self.target = target
        self.animate_kwargs = animate_kwargs
        self._use_asm_cache = use_asm_cache
        self._use_surface_height = use_surface_height

    @blueprintmethod
    def append_to_arb(self, asm, arb):
        for state_name in self.begin_states:
            asm.request(state_name, arb)

    @blueprintmethod
    def append_exit_to_arb(self, asm, arb):
        for state_name in self.end_states:
            asm.request(state_name, arb)

    def set_walkstyle_asm_parameter(self, asm):
        if self.animation_walkstyle_override is None:
            return
        resolver = SingleObjectResolver(self.owner)

        def set_asm_param(walkstyle, walkstyle_actor, walkstyle_actor_name):
            if walkstyle_actor is None or walkstyle is None or walkstyle_actor_name is None:
                return
            tested_result = walkstyle(resolver=resolver)
            if tested_result is None:
                return
            if can_log_asm_parameters():
                param_context = LockedParamsContext(LockedParamCategory.WALKSTYLE, str(walkstyle), 'From Object Animation tested result for ' + str(self.owner))
            else:
                param_context = None
            asm.set_logged_actor_parameter(walkstyle_actor_name, walkstyle_actor, 'walkstyle', tested_result.animation_parameter, context=param_context)
            asm.set_logged_actor_parameter(walkstyle_actor_name, walkstyle_actor, 'walkstyle_override', tested_result, context=param_context)

        set_asm_param(self.animation_walkstyle_override, self.owner, self.actor_name)

    def get_asm(self, use_cache=True, **kwargs):
        idle_component = self.owner.get_component(IDLE_COMPONENT)
        if idle_component is None:
            logger.error('Trying to setup an object animation {}, {} on an object {} with no Idle Component.', self, self.asm_key, self.owner)
            return
        asm = idle_component.get_asm(self.asm_key, self.actor_name, use_cache=self._use_asm_cache and use_cache, **kwargs)
        if self.target is not None:
            if self.target_name is not None:
                asm.add_potentially_virtual_actor(self.actor_name, self.owner, self.target_name, self.target)
            if self.use_surface_height:
                surface_height = get_surface_height_parameter_for_object(self.target)
                if can_log_asm_parameters():
                    param_context = LockedParamsContext(LockedParamCategory.IDLE_COMPONENT, str(self.target), 'Evaluated because of use_surface_height tuning')
                else:
                    param_context = None
                asm.set_logged_parameter('surfaceHeight', surface_height, context=param_context)
        parent_obj = self.owner.parent
        if parent_obj is not None and parent_obj.is_part and parent_obj.subroot_index is not None:
            if can_log_asm_parameters():
                param_context = LockedParamsContext(LockedParamCategory.IDLE_COMPONENT, str(parent_obj), 'From parent object part')
            else:
                param_context = None
            asm.set_logged_actor_parameter(self.actor_name, self.owner, 'subrootFrom', parent_obj.part_suffix, context=param_context)
        return asm

    def get_balloon_request(self):
        resolver = SingleObjectResolver(self.owner)
        return create_weighted_random_balloon_request(self.balloon_tuning.balloons, self.owner, resolver, delay=self.balloon_tuning.balloon_delay, delay_randomization=self.balloon_tuning.balloon_delay_random_offset)

    def _run(self, timeline):
        if self.asm_key is None:
            return True
        asm = self.get_asm()
        if asm is None:
            return False
        asm.context.include_object_children_in_fade = self.include_object_children_in_fade
        balloon_request = self.get_balloon_request()
        self.set_walkstyle_asm_parameter(asm)
        return timeline.run_child(animate_states(asm, self.begin_states, self.end_states, repeat_begin_states=self.repeat, balloon_requests=(balloon_request,) if balloon_request is not None else None, **self.animate_kwargs))

