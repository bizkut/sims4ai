# Decompiled with unpyc3
import services
from element_utils import build_critical_section_with_finally, build_element
from event_testing.resolver import SingleObjectResolver
from event_testing.tests import TunableTestSet
from interactions import ParticipantType, ParticipantTypeSingle
from interactions.liability import Liability
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot_basic_op import BaseLootOperation
from objects import ALL_HIDDEN_REASONS
from sims4.tuning.tunable import TunableEnumEntry, OptionalTunable, TunableTuple, Tunable, HasTunableSingletonFactory, TunableVariant, AutoFactoryInit
from sims4.tuning.tunable_hash import TunableStringHash32
from tag import TunableTags
from tunable_utils.tunable_object_generator import TunableObjectGeneratorVariant
from vfx import PlayEffect

class _VisualEffectLifetimeOneShot(HasTunableSingletonFactory):

    def start_visual_effect(self, vfx):
        vfx.start_one_shot()

    def get_visual_effect_sequence(self, vfx_element, sequence):
        return sequence

class _VisualEffectLifetimeInteraction(HasTunableSingletonFactory):

    def start_visual_effect(self, vfx):
        vfx.start()

    def get_visual_effect_sequence(self, vfx_element, sequence):
        return build_critical_section_with_finally(sequence, vfx_element._stop_vfx)

class _VisualEffectLifetimeContinuationLiability(Liability):
    LIABILITY_TOKEN = '_VisualEffectLifetimeContinuationLiability'

    def __init__(self, vfx_element, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vfx_element = vfx_element

    def release(self):
        self._vfx_element._stop_vfx()

class _VisualEffectLifetimeContinuation(HasTunableSingletonFactory):

    def start_visual_effect(self, vfx):
        vfx.start()

    def get_visual_effect_sequence(self, vfx_element, sequence):

        def attach_liability(_):
            liability = _VisualEffectLifetimeContinuationLiability(vfx_element)
            vfx_element.interaction.add_liability(liability.LIABILITY_TOKEN, liability)

        return build_element((attach_liability, sequence))

class _VisualEffectLifetimeAnimationEvent(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'event': Tunable(description="""
            The event triggering the VFX stop.
            """, tunable_type=int, default=100)}

    def start_visual_effect(self, vfx):
        vfx.start()

    def get_visual_effect_sequence(self, vfx_element, sequence):
        got_callback = False

        def callback(*_, **__):
            nonlocal got_callback
            if got_callback:
                return
            got_callback = True
            vfx_element._stop_vfx()

        vfx_element.interaction.store_event_handler(callback, handler_id=self.event)
        return build_critical_section_with_finally(sequence, callback)

class PlayVisualEffectMixin:
    FACTORY_TUNABLES = {'vfx': PlayEffect.TunableFactory(description="""
            The effect to play.
            """), 'vfx_target': OptionalTunable(description="""
            If enabled, the visual effect is set to target a specific joint on
            another object or Sim.
            """, tunable=TunableTuple(participant=TunableEnumEntry(description="""
                    The participant this visual effect targets.
                    """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.TargetSim), joint_name=TunableStringHash32(description="""
                    The name of the slot this effect is targeted to.
                    """, default='_FX_')))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def _start_vfx(self, participant, target_participant):
        vfx_params = {}
        if target_participant is not None:
            vfx_params['target_actor_id'] = target_participant.id
            vfx_params['target_joint_name_hash'] = self.vfx_target.joint_name
        running_vfx = self.vfx(participant, **vfx_params)
        self.vfx_lifetime.start_visual_effect(running_vfx)
        return running_vfx

class PlayVisualEffectElement(XevtTriggeredElement, PlayVisualEffectMixin):
    FACTORY_TUNABLES = {'participant': TunableObjectGeneratorVariant(description="""
            The object or objects to play the effect on.
            """, participant_default=ParticipantType.Object), 'vfx_lifetime': TunableVariant(description="""
            Define how the lifetime of this visual effect is managed.
            """, interaction=_VisualEffectLifetimeInteraction.TunableFactory(), continuation=_VisualEffectLifetimeContinuation.TunableFactory(), one_shot=_VisualEffectLifetimeOneShot.TunableFactory(), animation_event=_VisualEffectLifetimeAnimationEvent.TunableFactory(), default='one_shot')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._running_vfx = None

    def _stop_vfx(self, *_, **__):
        if self._running_vfx is not None:
            for vfx in self._running_vfx:
                vfx.stop()

    def _do_behavior(self):
        if self._running_vfx is not None:
            return
        self._running_vfx = []
        target_participant = None
        if self.vfx_target is not None:
            target_participant = self.interaction.get_participant(self.vfx_target.participant)
            if target_participant is None:
                return
        from sims.sim_info import SimInfo
        resolver = self.interaction.get_resolver()
        for participant in self.participant.get_objects(resolver):
            if participant.is_sim and isinstance(participant, SimInfo):
                participant = participant.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
            vfx = self._start_vfx(participant, target_participant)
            self._running_vfx.append(vfx)

    def _build_outer_elements(self, sequence):
        sequence = super()._build_outer_elements(sequence)
        return self.vfx_lifetime.get_visual_effect_sequence(self, sequence)

class PlayVisualEffectLootOp(BaseLootOperation, PlayVisualEffectMixin):

    def __init__(self, vfx, vfx_target, **kwargs):
        super().__init__(**kwargs)
        self.vfx = vfx
        self.vfx_target = vfx_target
        self.vfx_lifetime = _VisualEffectLifetimeOneShot()

    def _apply_to_subject_and_target(self, subject, target, resolver):
        target_participant = None
        if self.vfx_target is not None:
            target_participant = resolver.get_participant(self.vfx_target.participant)
            if target_participant is None:
                return
        from sims.sim_info import SimInfo
        if subject.is_sim and isinstance(subject, SimInfo):
            subject = subject.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
            if subject is None:
                return
        self._start_vfx(subject, target_participant)

class PlayVFXOnObjectsWithTagsLootOp(BaseLootOperation, PlayVisualEffectMixin):
    FACTORY_TUNABLES = {'object_filter': TunableTuple(description="""
            Each object from the object manager that have following tuned tags and pass the tests
            will be passed in as the subject of the vfx and play the effect.
            """, tags=TunableTags(description="""
                A set of tags. Any objects in the world that have any of these
                tags will receive the visual effect (as long as they pass
                the tuned tests).
                """), tests=TunableTestSet(description="""
                Tests that will run on each object. For each object, if tests pass,
                the vfx will be applied to the object.
                """)), 'locked_args': {'subject': None, 'subject_filter_tests': None, 'tests': None, 'vfx_target': None}}

    def __init__(self, vfx, vfx_target, object_filter, **kwargs):
        super().__init__(**kwargs)
        self.vfx = vfx
        self.vfx_target = vfx_target
        self.tags = object_filter.tags
        self.tests = object_filter.tests
        self.vfx_lifetime = _VisualEffectLifetimeOneShot()

    def _apply_to_subject_and_target(self, subject, target, resolver):
        obj_man = services.object_manager()
        if obj_man is None:
            return
        for obj in obj_man.get_objects_matching_tags(self.tags, match_any=True):
            resolver = SingleObjectResolver(obj)
            if not self.tests.run_tests(resolver):
                continue
            self._start_vfx(obj, None)

