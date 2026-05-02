# Decompiled with unpyc3
from animation import get_throwaway_animation_context
from animation.animation_utils import StubActor
from animation.asm import create_asm
from animation.posture_manifest import AnimationParticipant
from interactions.constraint_variants import TunableConstraintVariant
from interactions.utils.animation_reference import TunableAnimationReference
from sims.occult.occult_enums import OccultType
from sims.sim_info_types import Species
from sims4.tuning.tunable import TunableTuple, TunableResourceKey, Tunable, AutoFactoryInit, HasTunableSingletonFactory, TunableMapping, TunableEnumEntry, TunableFactory, OptionalTunable, TunableList
from sims4.tuning.tunable_base import SourceQueries
import sims4.resources
logger = sims4.log.Logger('Posture Animation Data')

def build_boundary_conditions_for_posture(anim_data, posture_type):
    logger.debug('building boundary conditions for {}', posture_type)
    for actor_param_name_tuning in anim_data.actor_param_name_list:
        actor_param_name = getattr(anim_data, actor_param_name_tuning)
        stub_actor = StubActor(1)
        asm = create_asm(anim_data._asm_key, get_throwaway_animation_context())
        asm.set_actor(actor_param_name, stub_actor)
        target_name = anim_data._target_name
        part_owner_actor_name = anim_data._part_owner_actor_name
        if target_name is not None:
            posture_target = StubActor(2)
            asm.add_potentially_virtual_actor(actor_param_name, stub_actor, target_name, posture_target)
            if part_owner_actor_name is not None:
                asm.set_actor(part_owner_actor_name, posture_target, suffix=None, actor_participant=AnimationParticipant.CONTAINER)
        asm.get_boundary_conditions_list(stub_actor, anim_data._enter_state_name, posture=posture_type, base_object_name=target_name)
        asm.get_boundary_conditions_list(stub_actor, anim_data._exit_state_name, from_state_name=anim_data._state_name, entry=False, posture=posture_type, base_object_name=target_name)

class _TunableAnimationData(TunableTuple):
    ASM_SOURCE = '_asm_key'
    ACTOR_PARAM_NAMES_LOCKED_ARGS = {'actor_param_name_list': ('_actor_param_name',)}

    def __init__(self, *args, locked_args=None, **kwargs):
        locked_args_merged = dict(self.ACTOR_PARAM_NAMES_LOCKED_ARGS)
        if locked_args:
            locked_args_merged.update(locked_args)
        super().__init__(*args, _asm_key=TunableResourceKey(description="""
                The posture ASM.
                """, default=None, resource_types=[sims4.resources.Types.STATEMACHINE], category='asm', pack_safe=True), _actor_param_name=Tunable(description="""
                The name of the actor parameter in this posture's ASM. By
                default, this is x, and you should probably not change it.
                """, tunable_type=str, default='x', source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMActorSim), _target_name=Tunable(description="""
                The actor name for the target object of this posture. Leave
                empty for postures with no target. In the case of a posture
                that targets an object, it should be the name of the object
                actor in this posture's ASM.
                """, tunable_type=str, default=None, source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMActorAll), _part_owner_actor_name=Tunable(description="""
                This tunable is used when the object has parts. In most cases, the
                state machines will only have one actor for the part that is
                involved in animation. In that case, this field should not be set.
                
                e.g. The Sit posture requires the sitTemplate actor to be set, but
                does not make a distinction between, for instance, Chairs and Sofas,
                because no animation ever involves the whole object.
                
                However, there may be cases when, although we are dealing with
                parts, the animation will need to also reference the entire object.
                In that case, the ASM will have an extra actor to account for the
                whole object, in addition to the part. Set this field to be that
                actor name.
                
                e.g. The Sleep posture on the bed animates the Sim on one part.
                However, the sheets and pillows need to animate on the entire bed.
                In that case, we need to set this field on Bed so that the state
                machine can have this actor set.
                """, tunable_type=str, default=None, source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMActorAll), _jig_name=Tunable(description="""
                The actor name for the jig created by this posture, if a jig is
                tuned.
                """, tunable_type=str, default=None, source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMActorObject), _enter_state_name=Tunable(description="""
                The name of the entry state for the posture in the ASM. All
                postures should have two public states, not including entry
                and exit. This should be the first of the two states.
                """, tunable_type=str, default=None, source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMState), _exit_state_name=Tunable(description="""
                The name of the exit state in the ASM. By default, this is
                exit.
                """, tunable_type=str, default='exit', source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMState), _state_name=Tunable(description="""
                The main state name for the looping posture pose in the
                ASM. All postures should have two public states, not
                including entry and exit. This should be the second of the
                two states.
                """, tunable_type=str, default=None, source_location=self.ASM_SOURCE, source_query=SourceQueries.ASMState), _idle_animation=TunableAnimationReference(description="""
                The animation for a Sim to play while in this posture and
                waiting for interaction behavior to start.
                """, callback=None, pack_safe=True), _idle_animation_occult_overrides=TunableMapping(description="""
                A mapping of occult type to idle animation override data.
                """, key_type=TunableEnumEntry(description="""
                    The occult type of the Sim.
                    """, tunable_type=OccultType, default=OccultType.HUMAN), value_type=TunableAnimationReference(description="""
                    Idle animation overrides to use for a Sim based on their 
                    occult type.
                    """, callback=None, pack_safe=True)), _set_locomotion_surface=Tunable(description="""
                If checked, then the Sim's locomotion surface is set to the
                target of this posture, if it exists.
                
                The locomotion surface affects the sound of the Sim's footsteps
                when locomoting. Generally, this should be unset, since most
                Sims don't route on objects as part of postures. For the cases
                where they do, however, we need to ensure the sound is properly
                overridden.
                
                e.g. The \"Sit\" posture for Cats includes sitting on objects.
                Some of those transitions involve Cats walking across the sofa.
                We need to ensure that the sound of the footsteps matches the
                fabric, instead of the floor/ground.
                """, tunable_type=bool, default=False), _carry_constraint=OptionalTunable(description="""
                If enabled, Sims in this posture need to be picked up using this
                specific constraint.
                """, tunable=TunableList(tunable=TunableConstraintVariant(description="""
                        A constraint that must be fulfilled in order to pick up
                        this Sim.
                        """)), enabled_name='Override', disabled_name='From_Carryable_Component'), calculate_pitch=Tunable(description="""
                If enabled, calculate the pitch of the posture target and send 
                it to the ASM for the posture animation. 
                """, tunable_type=bool, default=False), locked_args=locked_args_merged, **kwargs)

class _AnimationDataBase(HasTunableSingletonFactory, AutoFactoryInit):

    def get_animation_data(self, sim, target):
        raise NotImplementedError

    def get_provided_postures_gen(self):
        raise NotImplementedError

    def get_supported_postures_gen(self):
        raise NotImplementedError

    def build_boundary_conditions(self, posture_type):
        raise NotImplementedError

class AnimationDataUniversal(_AnimationDataBase):

    @TunableFactory.factory_option
    def animation_data_options(locked_args=None, **tunable_data_entries):
        return {'_animation_data': _TunableAnimationData(locked_args=locked_args, **tunable_data_entries)}

    def get_animation_data(self, sim, target):
        return self._animation_data

    def get_provided_postures_gen(self):
        asm = create_asm(self._animation_data._asm_key, get_throwaway_animation_context())
        provided_postures = asm.provided_postures
        if provided_postures:
            for species in Species:
                if species == Species.INVALID:
                    continue
                yield (species, provided_postures, asm)

    def get_supported_postures_gen(self):
        asm = create_asm(self._animation_data._asm_key, get_throwaway_animation_context())
        supported_postures = asm.get_supported_postures_for_actor(self._animation_data._actor_param_name)
        for species in Species:
            if species == Species.INVALID:
                continue
            yield (species, supported_postures, asm)

    def build_boundary_conditions(self, posture_type):
        build_boundary_conditions_for_posture(self._animation_data, posture_type)

class AnimationDataByActorSpecies(_AnimationDataBase):

    @TunableFactory.factory_option
    def animation_data_options(locked_args=None, **tunable_data_entries):
        return {'_actor_species_mapping': TunableMapping(description="""
                A mapping from actor species to animation data.
                """, key_type=TunableEnumEntry(description="""
                    Species these animations are intended for.
                    """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=_TunableAnimationData(locked_args=locked_args, **tunable_data_entries))}

    def get_animation_data(self, sim, target):
        return self._actor_species_mapping.get(sim.species)

    def get_animation_species(self):
        return self._actor_species_mapping.keys()

    def get_provided_postures_gen(self):
        for (species, animation_data) in self._actor_species_mapping.items():
            asm = create_asm(animation_data._asm_key, get_throwaway_animation_context())
            provided_postures = asm.provided_postures
            if not provided_postures:
                continue
            yield (species, provided_postures, asm)

    def get_supported_postures_gen(self):
        for (species, animation_data) in self._actor_species_mapping.items():
            asm = create_asm(animation_data._asm_key, get_throwaway_animation_context())
            supported_postures = asm.get_supported_postures_for_actor(animation_data._actor_param_name)
            yield (species, supported_postures, asm)

    def build_boundary_conditions(self, posture_type):
        for (_species, animation_data) in self._actor_species_mapping.items():
            build_boundary_conditions_for_posture(animation_data, posture_type)

class AnimationDataByActorAndTargetSpecies(_AnimationDataBase):

    @TunableFactory.factory_option
    def animation_data_options(locked_args=None, **tunable_data_entries):
        return {'_actor_species_mapping': TunableMapping(description="""
                A mapping from actor species to target-based animation data
                mappings.
                """, key_type=TunableEnumEntry(description="""
                    Species these animations are intended for.
                    """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=TunableMapping(description="""
                    A mapping of target species to animation data.
                    """, key_type=TunableEnumEntry(description="""
                        Species these animations are intended for.
                        """, tunable_type=Species, default=Species.HUMAN, invalid_enums=(Species.INVALID,)), value_type=_TunableAnimationData(locked_args=locked_args, **tunable_data_entries)))}

    def get_animation_data(self, sim, target):
        actor_animation_data = self._actor_species_mapping.get(sim.species)
        if actor_animation_data is not None:
            return actor_animation_data.get(target.species)

    def get_animation_species(self):
        return self._actor_species_mapping.keys()

    def get_animation_target_species(self, actor_species):
        actor_animation_data = self._actor_species_mapping.get(actor_species)
        if actor_animation_data is not None:
            return actor_animation_data.keys()

    def get_provided_postures_gen(self):
        for (species, target_species_data) in self._actor_species_mapping.items():
            animation_data = next(iter(target_species_data.values()), None)
            if not animation_data:
                continue
            asm = create_asm(animation_data._asm_key, get_throwaway_animation_context())
            provided_postures = asm.provided_postures
            if not provided_postures:
                continue
            yield (species, provided_postures, asm)

    def get_supported_postures_gen(self):
        for (species, target_species_data) in self._actor_species_mapping.items():
            animation_data = next(iter(target_species_data.values()), None)
            if not animation_data:
                continue
            asm = create_asm(animation_data._asm_key, get_throwaway_animation_context())
            supported_postures = asm.get_supported_postures_for_actor(animation_data._actor_param_name)
            yield (species, supported_postures, asm)

    def build_boundary_conditions(self, posture_type):
        for (_species, target_species_data) in self._actor_species_mapping.items():
            for target_species_animation_data in target_species_data.values():
                build_boundary_conditions_for_posture(target_species_animation_data, posture_type)

