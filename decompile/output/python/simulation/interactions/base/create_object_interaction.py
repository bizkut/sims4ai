# Decompiled with unpyc3
from animation.animation_utils import flush_all_animations
from carry.carry_elements import CarryElementHelper
from element_utils import build_critical_section
from interactions import ParticipantType
from interactions.aop import AffordanceObjectPair
from interactions.base.super_interaction import SuperInteraction
from interactions.social.social_super_interaction import SocialSuperInteraction
from interactions.utils.tested_variant import TunableTestedVariant
from interactions.utils.tunable import TunableContinuation
from objects.components.state_references import TunableStateValueReference
from objects.helpers.create_object_helper import CreateObjectHelper
from postures import PostureTrack
from sims4.tuning.instances import lock_instance_tunables
from sims4.tuning.tunable import TunableReference, OptionalTunable, TunableEnumEntry, TunableList, TunableTuple, TunableMapping, TunableFactory, TunablePackSafeReference
from sims4.tuning.tunable_base import GroupNames
from sims4.tuning.tunable_hash import TunableStringHash32
from singletons import DEFAULT
import element_utils
import services
import sims4.log
logger = sims4.log.Logger('Carry')

class ObjectDefinition(TunableFactory):

    @staticmethod
    def verify_tunable_callback(instance_class, tunable_name, source, definition):
        if definition.cls is None or definition.cls.tuned_components.carryable is None:
            logger.error('{} is attempting to create {} as a carry, but its object tuning {} does not have a carryable component.', instance_class, definition, definition.cls)

    @staticmethod
    def factory(definition, **kwargs):
        return definition

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(definition=TunableReference(description="""
                The definition of the object.
                """, manager=services.definition_manager(), **kwargs), verify_tunable_callback=ObjectDefinition.verify_tunable_callback)

class CreateCarriedObjectMixin:
    INTERACTION_PARAM_KEY = 'CreateCarriedObjectRuntimeObjectDefinition'
    INSTANCE_TUNABLES = {'definition': OptionalTunable(description="""
            The object to create; this can be set at runtime.
            
            If 'runtime parameter' is chosen, it will look at the parameter 
            passed in at runtime to determine which object to create.
            The primary use of the 'runtime parameter' option is if
            the interaction is pushed from code so consult a GPE before using it.
            """, tunable=TunableTestedVariant(description="""
                The object to create.
                """, tunable_type=ObjectDefinition(pack_safe=True)), tuning_group=GroupNames.CREATE_CARRYABLE, disabled_name='runtime_parameter', enabled_name='tuned_definition', enabled_by_default=True), 'carry_track_override': OptionalTunable(description="""
            If enabled, specify which carry track the Sim must use to carry the
            created object.
            """, tuning_group=GroupNames.CREATE_CARRYABLE, tunable=TunableEnumEntry(description="""
                Which hand to carry the object in.
                """, tunable_type=PostureTrack, default=PostureTrack.RIGHT)), 'enter_carry_immediately': OptionalTunable(description="""
            If enabled, we are gonna run this element immediately without waiting for the 700 XEvt.
            
            No continuation affordance should be tuned to this interaction if enter_carry_immediately
            is enabled, as the owning affordance will act as the tuned continuation.
            """, tunable=TunableTuple(parenting_joint=TunableStringHash32(description="""
                    The joint of the carrier sim to parent the carryable to.
                    """), owning_affordance=TunablePackSafeReference(description="""
                    The interaction that will be pushed that will own the carry
                    state (e.g. a put down).
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))), tuning_group=GroupNames.CREATE_CARRYABLE), 'initial_states': TunableList(description="""
            A list of states to apply to the finished object as soon as it is
            created.
            """, tuning_group=GroupNames.CREATE_CARRYABLE, tunable=TunableStateValueReference()), 'continuation': TunableReference(description="""
            An interaction to push as a continuation to the carry.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), allow_none=True), 'continuation_with_affordance_overrides': OptionalTunable(description="""
            If enabled, allows you to specify a continuation to the
            carry based on a participant's object definition.
            This continuation will be pushed in addition to the tunable continuation,
            although you will rarely need to tune both at the same time.
            """, tunable=TunableTuple(continuation=TunableContinuation(description="""
                    A tunable continuation to push based on the parameters provided.
                    """), participant=TunableEnumEntry(description="""
                    When using the affordance_override mapping, this
                    is the participant we will use to get the definition.
                    """, tunable_type=ParticipantType, default=ParticipantType.PickedObject), affordance_override=TunableMapping(description="""
                    Based on the participants's object definition, you can override
                    the affordance on the tunable continuation.
                    """, key_type=TunableReference(description="""
                        The object definition to look for.
                        """, manager=services.definition_manager()), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',)))), tuning_group=GroupNames.CREATE_CARRYABLE)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._chosen_definition = None

    @property
    def create_target(self):
        return self._get_chosen_definition()

    def _get_chosen_definition(self):
        if self._chosen_definition is None:
            if self.definition is None:
                self._chosen_definition = self.interaction_parameters.get(self.INTERACTION_PARAM_KEY, None)
            else:
                self._chosen_definition = self.definition(resolver=self.get_resolver())
        return self._chosen_definition

    def _get_create_continuation_affordance(self):

        def create_continuation_affordance():
            context = self.context.clone_for_continuation(self)
            aop = AffordanceObjectPair(self.continuation, self.created_target, self.continuation, None)
            return (aop, context)

        def create_continuation_affordance_with_overrides():
            obj = self.get_participant(self.continuation_with_affordance_overrides.participant)
            if obj is not None:
                affordance_override = self.continuation_with_affordance_overrides.affordance_override.get(obj.definition)
            else:
                affordance_override = None
            interaction_parameters = {}
            if 'picked_item_ids' in self.interaction_parameters:
                interaction_parameters['picked_item_ids'] = self.interaction_parameters['picked_item_ids']
            for continuation in reversed(self.continuation_with_affordance_overrides.continuation):
                local_actors = self.get_participants(continuation.actor)
                if self.sim in local_actors:
                    aops_and_context = self.get_continuation_aop_and_context(continuation, self.sim, affordance_override=affordance_override, **interaction_parameters)
                    if aops_and_context and aops_and_context[0] is not None:
                        return aops_and_context
            return (None, None)

        if self.continuation_with_affordance_overrides is not None:
            return create_continuation_affordance_with_overrides
        elif self.continuation is not None:
            return create_continuation_affordance

    def build_basic_content(self, sequence, **kwargs):
        super_build_basic_content = super().build_basic_content

        def setup_object(obj):
            for initial_state in reversed(self.initial_states):
                obj.set_state(initial_state.state, initial_state)
            obj.set_household_owner_id(self.sim.household.id)

        self._object_create_helper = CreateObjectHelper(self.sim, self._get_chosen_definition(), self, init=setup_object, tag='CreateCarriedObjectMixin')

        def claim_object(*_, **__):
            self._object_create_helper.claim()

        def set_carry_target(_):
            if self.carry_track_override:
                self.track = self.carry_track_override
            else:
                self.track = DEFAULT
            if self.track is None:
                return False
            self.map_create_target(self.created_target)

        def enter_carry(timeline):
            result = None
            if self.enter_carry_immediately is None:
                carry_element_helper = CarryElementHelper(interaction=self, carry_target=self.created_target, callback=claim_object, create_owning_si_fn=self._get_create_continuation_affordance(), carry_track=self.track, sequence=build_critical_section(super_build_basic_content(sequence, **kwargs), flush_all_animations))
                result = yield from element_utils.run_child(timeline, carry_element_helper.enter_carry_while_holding())
            else:
                carry_element_helper = CarryElementHelper(interaction=self, carry_target=self.created_target, callback=claim_object, owning_affordance=self.enter_carry_immediately.owning_affordance, carry_track=self.track, sequence=build_critical_section(super_build_basic_content(sequence, **kwargs), flush_all_animations))
                enter_immediately_element = carry_element_helper.build_enter_carry_immediately_element(self.enter_carry_immediately.parenting_joint)
                if enter_immediately_element is None:
                    logger.error('Failed to build Enter Carry Immediately element: {}', self)
                    return
                result = yield from element_utils.run_child(timeline, enter_immediately_element)
            return result
            yield

        return (self._object_create_helper.create(set_carry_target, enter_carry), lambda _: self._object_create_helper.claimed)

lock_instance_tunables(CreateCarriedObjectMixin, use_posture_object_as_created_target=False)

class CreateCarriedObjectSuperInteraction(CreateCarriedObjectMixin, SuperInteraction):
    pass

class CreateCarriedObjectSocialSuperInteraction(CreateCarriedObjectMixin, SocialSuperInteraction):
    pass

