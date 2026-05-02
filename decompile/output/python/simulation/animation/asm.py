# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.game_object import GameObject
from _math import Transform
from collections import defaultdict
import _collection_utils
import itertools
import weakref
from animation import get_throwaway_animation_context
from animation.animation_bc_cache import read_bc_cache_from_resource
from animation.animation_utils import partition_boundary_on_params
from animation.locked_params import LockedParamsContext, LockedParamCategory, add_context_tuple_to_locked_params_log, add_multiple_contexts_to_locked_params_log, can_log_asm_parameters
from animation.posture_manifest import PostureManifest, PostureManifestEntry, _NOT_SPECIFIC_ACTOR_OR_NONE, MATCH_ANY, Hand, AnimationParticipant
from distributor.system import Distributor
from native.animation import ASM_ACTORTYPE_SIM
from sims.sim_info_types import Age, SpeciesExtended
from sims4.callback_utils import CallableList
from sims4.collections import frozendict
from sims4.math import transform_almost_equal_2d
from sims4.profiler_utils import create_custom_named_profiler_function
from sims4.sim_irq_service import yield_to_irq
from singletons import DEFAULT, UNSET
import caches
import distributor.ops
import native.animation
import sims4.callback_utils
import sims4.geometry
import sims4.hash_util
import sims4.log
logger = sims4.log.Logger('Animation')
with sims4.reload.protected(globals()):
    GLOBAL_SINGLE_PART_CONDITION_CACHE = {}
    GLOBAL_MULTI_PART_CONDITION_CACHE = {}
    _verbose_logging_asms = []
    inject_asm_name_in_callstack = False
    profile_boundary_condition_creation = False

def add_boundary_condition_logging(pattern):
    _verbose_logging_asms.append(pattern)

def clear_boundary_condition_logging():
    global _verbose_logging_asms
    _verbose_logging_asms = []

def purge_cache():
    Asm._bc_cache.clear()
    Asm._bc_cache_error_keys.clear()
    Asm._bc_cache_localwork_keys.clear()

sims4.callback_utils.add_callbacks(sims4.callback_utils.CallbackEvent.TUNING_CODE_RELOAD, purge_cache)
do_params_match = _collection_utils.dictionary_intersection_values_match

def _consolidate_carry_info2(posture_manifest):
    if posture_manifest is None:
        return
    result = PostureManifest()
    for p0 in posture_manifest:
        free_hands = set()
        for p1 in posture_manifest:
            if p0.actor == p1.actor and p0.specific == p1.specific and p0.family == p1.family and p0.level == p1.level and p0.surface == p1.surface and p0.provides == p1.provides and p0.left in _NOT_SPECIFIC_ACTOR_OR_NONE and p1.left in _NOT_SPECIFIC_ACTOR_OR_NONE and p0.right in _NOT_SPECIFIC_ACTOR_OR_NONE and p1.right in _NOT_SPECIFIC_ACTOR_OR_NONE and p0.back in _NOT_SPECIFIC_ACTOR_OR_NONE and p1.back in _NOT_SPECIFIC_ACTOR_OR_NONE:
                free_hands.update(p1.free_hands)
        left = p0.left
        right = p0.right
        back = p0.back
        left = MATCH_ANY if Hand.LEFT in free_hands else left
        right = MATCH_ANY if Hand.RIGHT in free_hands else right
        back = MATCH_ANY if Hand.BACK in free_hands else back
        entry = PostureManifestEntry(p0.actor, p0.specific, p0.family, p0.level, left, right, back, p0.surface, p0.provides)
        result.add(entry)
    return result

def create_asm(*args, **kwargs):
    if not inject_asm_name_in_callstack:
        asm = Asm(*args, **kwargs)
        return asm
    asm = Asm(*args, **kwargs)
    name = 'ASM: {}'.format(asm.name)
    name_f = create_custom_named_profiler_function(name)
    name_f(lambda : None)
    return asm

class BoundaryConditionRelative:
    __slots__ = ('pre_condition_reference_object_name', 'pre_condition_transform', 'pre_condition_reference_joint_name_hash', 'post_condition_reference_object_name', 'post_condition_transform', 'post_condition_reference_joint_name_hash', 'required_slots', 'debug_info')

    def __str__(self):
        pre_str = '0'
        if self.pre_condition_transform != Transform.IDENTITY():
            n = list(self.pre_condition_transform.translation)
            n.extend(self.pre_condition_transform.orientation)
            pre_str = '({:0.3},{:0.3},{:0.3}/{:0.3},{:0.3},{:0.3},{:0.3})'.format(*n)
        post_str = '0'
        if self.post_condition_transform != Transform.IDENTITY():
            n = list(self.post_condition_transform.translation)
            n.extend(self.post_condition_transform.orientation)
            post_str = '({:0.3},{:0.3},{:0.3}/{:0.3},{:0.3},{:0.3},{:0.3})'.format(*n)
        return '{}+{} -> {}+{} {}'.format(self.pre_condition_reference_object_name, pre_str, self.post_condition_reference_object_name, post_str, self.required_slots)

    def __init__(self, pre_condition_reference_object_name, pre_condition_transform, pre_condition_reference_joint_name_hash, post_condition_reference_object_name, post_condition_transform, post_condition_reference_joint_name_hash, required_slots, debug_info):
        self.pre_condition_reference_object_name = pre_condition_reference_object_name
        self.pre_condition_transform = pre_condition_transform
        self.pre_condition_reference_joint_name_hash = pre_condition_reference_joint_name_hash
        self.post_condition_reference_object_name = post_condition_reference_object_name
        self.post_condition_transform = post_condition_transform
        self.post_condition_reference_joint_name_hash = post_condition_reference_joint_name_hash
        self.required_slots = required_slots
        self.debug_info = debug_info

    def get_pre_condition_reference_object_id(self, asm):
        actor = asm.get_actor_by_name(self.pre_condition_reference_object_name)
        if actor is not None:
            return actor.id

    def get_post_condition_reference_object_id(self, asm):
        actor = asm.get_actor_by_name(self.post_condition_reference_object_name)
        if actor is not None:
            return actor.id

    def get_relative_object_id(self, asm):
        return self.get_pre_condition_reference_object_id(asm) or (self.get_post_condition_reference_object_id(asm) or None)

    def get_transforms(self, asm, part):
        pre_condition_transform = self.pre_condition_transform
        post_condition_transform = self.post_condition_transform
        pre_condition_reference_joint = self.pre_condition_reference_joint_name_hash
        post_condition_reference_joint = self.post_condition_reference_joint_name_hash
        pre_condition_reference_object = asm.get_actor_by_name(self.pre_condition_reference_object_name)
        if pre_condition_reference_object is not None and pre_condition_transform is not None:
            pre_obj_transform = pre_condition_reference_object.transform
            pre_condition_transform = Transform.concatenate(pre_condition_transform, pre_obj_transform)
        if self.post_condition_reference_object_name is None:
            post_condition_transform = pre_condition_transform
        else:
            post_condition_reference_object = asm.get_actor_by_name(self.post_condition_reference_object_name)
            if post_condition_reference_object is not None and post_condition_transform is not None:
                post_obj_transform = post_condition_reference_object.transform
                post_condition_transform = Transform.concatenate(post_condition_transform, post_obj_transform)
        return (pre_condition_transform, post_condition_transform, pre_condition_reference_joint, post_condition_reference_joint)

class Asm(native.animation.NativeAsm):
    _bc_cache = {}
    _bc_cache_error_keys = set()
    _bc_cache_localwork_keys = defaultdict(set)
    _boundaries_relative = {}
    _boundaries_params = {}
    _param_items = {}

    @staticmethod
    def _create_unique_boundary_relative(*args) -> 'BoundaryConditionRelative':
        new_hash = hash(args)
        if new_hash not in Asm._boundaries_relative:
            Asm._boundaries_relative[new_hash] = BoundaryConditionRelative(*args)
        return Asm._boundaries_relative[new_hash]

    @staticmethod
    def _create_unique_boundary_params(boundary:'BoundaryConditionRelative', boundary_to_params:'Dict[BoundaryConditionRelative, List[Any]]', param_set:'Set[Any]') -> 'Set[Any]':
        new_param = {frozendict({k: v for (k, v) in boundary_params.items() if k in param_set}) for boundary_params in boundary_to_params[boundary]}
        new_hash = hash(tuple(new_param))
        if new_hash not in Asm._boundaries_params:
            Asm._boundaries_params[new_hash] = new_param
        return Asm._boundaries_params[new_hash]

    @staticmethod
    def _is_same_actor(a:'weakref.ref', b):
        if a is None and b is None:
            return True
        if b is None:
            return False
        a_actor = a() if a is not None else None
        a_actor_id = a_actor.id if a_actor is not None else 0
        return a_actor_id == b.id

    def _log_bc_error(self, log, currently_set_actor_names, key, headline, actor_info):
        set_actor_names = []
        unset_actor_names = set(self.actors)
        for e in currently_set_actor_names:
            if isinstance(e, tuple):
                unset_actor_names.discard(e[1])
                e = '{1}[{0}]'.format(*e)
            else:
                unset_actor_names.discard(e)
            set_actor_names.append(e)
        set_actor_names.sort()
        unset_actor_names = sorted(unset_actor_names)
        log("""Boundary condition error: {}
    {}
        {} (Unset actors: {})
    The boundary information we're looking for is:
        {}: {} from {} --> {} (Posture: {})""".format(headline, actor_info, ', '.join(set_actor_names), ', '.join(unset_actor_names), *key))

    @staticmethod
    def transform_almost_equal_2d(a, b):
        return sims4.math.transform_almost_equal_2d(a, b, epsilon=sims4.geometry.ANIMATION_SLOT_EPSILON, epsilon_orientation=sims4.geometry.ANIMATION_SLOT_EPSILON)

    @staticmethod
    def transform_almost_equal_2d_safe(a, b):
        if a == b:
            return True
        if a is None or b is None:
            return False
        return transform_almost_equal_2d(a, b)

    def __init__(self, asm_key, context, posture_manifest_overrides=None):
        super().__init__(asm_key)
        self.context = context
        self._posture_manifest_overrides = posture_manifest_overrides
        self._prop_overrides = {}
        self._alt_prop_definitions = {}
        self._prop_state_values = {}
        self._vfx_overrides = {}
        self._sound_overrides = {}
        self._actors = {}
        self._virtual_actors = defaultdict(set)
        self._virtual_actor_relationships = {}
        self._on_state_changed_events = CallableList()
        self._boundary_condition_dirty = asm_key in sims4.resources.localwork_no_groupid
        self._init_locked_params_log()

    @property
    def name(self):
        return self.state_machine_name

    @property
    def context(self):
        if self._context_ref is not None:
            return self._context_ref()

    @context.setter
    def context(self, value):
        if value is not None:
            self._context_ref = weakref.ref(value)
            value.add_asm(self)
        else:
            self._context_ref = None

    @property
    def vfx_overrides(self):
        return self._vfx_overrides

    @property
    def sound_overrides(self):
        return self._sound_overrides

    @property
    def on_state_changed_events(self):
        return self._on_state_changed_events

    def dirty_boundary_conditions(self):
        self._boundary_condition_dirty = True
        self._bc_cache_localwork_keys[self.name].clear()

    def _validate_actor(self, actor):
        for existing_actor in self.actors_gen():
            if existing_actor == actor:
                return
        raise AssertionError("Attempt to get boundary conditions for an actor {} that doesn't exist in the ASM {}.".format(actor, self))

    def get_actor_by_name(self, actor_name):
        actor_info = self._actors.get(actor_name)
        if actor_info is not None:
            return actor_info[0]()
        actor_infos = self._virtual_actors.get(actor_name)
        if actor_infos:
            for actor_info in actor_infos:
                return actor_info[0]()

    def get_actor_name_from_id(self, object_id):
        if not object_id:
            return
        for (actor_name, actor_info) in self._actors.items():
            boundary_actor = actor_info[0]()
            if boundary_actor is not None and object_id == boundary_actor.id:
                return actor_name
        for (actor_name, actor_infos) in self._virtual_actors.items():
            for actor_info in actor_infos:
                boundary_actor = actor_info[0]()
                if object_id == boundary_actor.id:
                    return actor_name

    def _get_all_set_actor_names(self):
        names = set(self._actors.keys())
        virtual_names = set(e[1] for e in self._virtual_actor_relationships.keys())
        return frozenset(names | virtual_names)

    def _init_locked_params_log(self) -> 'None':
        self._locked_params_log = None
        if not can_log_asm_parameters():
            return
        init_context = LockedParamsContext(LockedParamCategory.ASM_FILE, str(self), 'From ASM initialization')
        all_param_dicts = self.get_all_parameters()
        for param_dict in all_param_dicts:
            self._locked_params_log = add_multiple_contexts_to_locked_params_log(self._locked_params_log, param_dict, init_context)

    def set_logged_parameter(self, parameter:'str', value:'Any', context:'Optional[LockedParamsContext]'=None, context_log:'Optional[frozendict]'=None) -> 'bool':
        if context_log is not None:
            self._try_add_to_locked_params_log(parameter, value, context=context, context_log=context_log)
        return self.set_parameter(parameter, value)

    def set_logged_actor_parameter(self, actor_name:'str', instance:'GameObject', parameter:'str', value:'Any', suffix:'Optional[str]'=None, context:'Optional[LockedParamsContext]'=None, context_log:'Optional[frozendict]'=None) -> 'bool':
        if context is not None or context_log is not None:
            actor_parameter = (parameter, actor_name, instance.id)
            self._try_add_to_locked_params_log(actor_parameter, value, context=context, context_log=context_log)
        return self.set_actor_parameter(actor_name, instance, parameter, value, suffix=suffix)

    def set_logged_single_actor_parameter(self, actor_name:'str', parameter:'str', value:'Any', context:'Optional[LockedParamsContext]'=None, context_log:'Optional[frozendict]'=None) -> 'bool':
        if context is not None or context_log is not None:
            single_actor_parameter = (parameter, actor_name)
            self._try_add_to_locked_params_log(single_actor_parameter, value, context=context, context_log=context_log)
        return self._set_single_actor_parameter_if_possible(actor_name, parameter, value)

    def _try_add_to_locked_params_log(self, param_key:'Union[str, Tuple[str, str], Tuple[str, str, int]]', value:'Any', context:'Optional[LockedParamsContext]'=None, context_tuple:'Optional[Tuple[LockedParamsContext]]'=None, context_log:'Optional[frozendict]'=None) -> 'None':
        if not can_log_asm_parameters():
            return
        contexts_to_add = ()
        if context_log is not None and param_key in context_log:
            contexts_to_add += context_log[param_key]
        if context is not None:
            contexts_to_add += (context,)
        if context_tuple is not None:
            contexts_to_add += context_tuple
        contexts_to_add = tuple([c.get_with_value(value) for c in contexts_to_add])
        self._locked_params_log = add_context_tuple_to_locked_params_log(self._locked_params_log, param_key, contexts_to_add)

    def _get_param_sequences_for_age_species_gen(self, param_sequence, actor_name, actor_species, actor_ages, target_name, target_species, target_ages):
        if target_name is None:
            params = itertools.product(actor_species, actor_ages)
        else:
            params = itertools.product(actor_species, actor_ages, target_species, target_ages)
        for (_actor_species, _actor_age, *target_params) in params:
            if not SpeciesExtended.is_age_valid_for_animation_cache(_actor_species, _actor_age):
                continue
            age_species_locked_args = {('species', actor_name): SpeciesExtended.get_animation_species_param(_actor_species), ('age', actor_name): _actor_age.animation_age_param}
            if target_name is not None:
                (_target_species, _target_age) = target_params
                if not SpeciesExtended.is_age_valid_for_animation_cache(_target_species, _target_age):
                    continue
                age_species_locked_args.update({('species', target_name): SpeciesExtended.get_animation_species_param(_target_species), ('age', target_name): _target_age.animation_age_param})
            items = frozendict(param_sequence, age_species_locked_args).items()
            new_dict = {}
            for param in items:
                param_hash = hash(param)
                if param_hash not in Asm._param_items:
                    Asm._param_items[param_hash] = param
                (param_key, param_value) = Asm._param_items[param_hash]
                new_dict[param_key] = param_value
            yield frozendict(new_dict)

    def _get_param_sequences_for_cache(self, actor, actor_name, to_state_name, from_state_name, posture, target_name=None):
        internal_param_sequence_list = self._get_param_sequences(actor.id, to_state_name, from_state_name, None)
        internal_param_sequence_list = internal_param_sequence_list or (None,)
        if posture is None:
            return [frozendict(x) for x in internal_param_sequence_list]
        param_sequence_list = []
        posture_key = ('posture', actor_name)
        exact_str = posture.name + '-'
        family_str = posture.family_name
        if family_str is not None:
            family_str = '-' + family_str + '-'
        for param_sequence in internal_param_sequence_list:
            if param_sequence:
                posture_param_value = param_sequence.get(posture_key)
                if not (posture_param_value is not None and (posture_param_value.startswith(exact_str) or family_str is None)):
                    if family_str not in posture_param_value:
                        continue
                    actor_age_param = ('age', actor_name)
                    if param_sequence is not None and actor_age_param in param_sequence:
                        age = Age.get_age_from_animation_param(param_sequence[actor_age_param])
                        actor_available_ages = (age,)
                    else:
                        actor_available_ages = Age.get_ages_for_animation_cache()
                    actor_species_param = ('species', actor_name)
                    if param_sequence is not None and actor_species_param in param_sequence:
                        species = SpeciesExtended.get_species_from_animation_param(param_sequence[actor_species_param])
                        actor_available_species = (species,)
                    else:
                        actor_available_species = SpeciesExtended
                    if target_name is None:
                        target_available_species = ()
                        target_available_ages = ()
                    else:
                        target_age_param = ('age', target_name)
                        if param_sequence is not None and target_age_param in param_sequence:
                            age = Age.get_age_from_animation_param(param_sequence[target_age_param])
                            target_available_ages = (age,)
                        else:
                            target_available_ages = Age.get_ages_for_animation_cache()
                        target_species_param = ('species', target_name)
                        if param_sequence is not None and target_species_param in param_sequence:
                            species = SpeciesExtended.get_species_from_animation_param(param_sequence[target_species_param])
                            target_available_species = (species,)
                        else:
                            target_available_species = SpeciesExtended
                    for age_species_param_sequence in self._get_param_sequences_for_age_species_gen(param_sequence, actor_name, actor_available_species, actor_available_ages, target_name, target_available_species, target_available_ages):
                        param_sequence_list.append(age_species_param_sequence)
            else:
                actor_age_param = ('age', actor_name)
                if param_sequence is not None and actor_age_param in param_sequence:
                    age = Age.get_age_from_animation_param(param_sequence[actor_age_param])
                    actor_available_ages = (age,)
                else:
                    actor_available_ages = Age.get_ages_for_animation_cache()
                actor_species_param = ('species', actor_name)
                if param_sequence is not None and actor_species_param in param_sequence:
                    species = SpeciesExtended.get_species_from_animation_param(param_sequence[actor_species_param])
                    actor_available_species = (species,)
                else:
                    actor_available_species = SpeciesExtended
                if target_name is None:
                    target_available_species = ()
                    target_available_ages = ()
                else:
                    target_age_param = ('age', target_name)
                    if param_sequence is not None and target_age_param in param_sequence:
                        age = Age.get_age_from_animation_param(param_sequence[target_age_param])
                        target_available_ages = (age,)
                    else:
                        target_available_ages = Age.get_ages_for_animation_cache()
                    target_species_param = ('species', target_name)
                    if param_sequence is not None and target_species_param in param_sequence:
                        species = SpeciesExtended.get_species_from_animation_param(param_sequence[target_species_param])
                        target_available_species = (species,)
                    else:
                        target_available_species = SpeciesExtended
                for age_species_param_sequence in self._get_param_sequences_for_age_species_gen(param_sequence, actor_name, actor_available_species, actor_available_ages, target_name, target_available_species, target_available_ages):
                    param_sequence_list.append(age_species_param_sequence)
        return param_sequence_list

    def _create_containment_slot_data_list(self, key, actor, actor_name, to_state_name, from_state_name, posture, entry, verbose_logging, base_object_name=None, target_name=None):
        cache_containment_slot_data_list = True
        param_sequence_list = self._get_param_sequences_for_cache(actor, actor_name, to_state_name, from_state_name, posture, target_name=target_name)
        boundary_to_params = {}
        for param_sequence in param_sequence_list:
            self.set_param_sequence(param_sequence)
            yield_to_irq()
            if verbose_logging:
                logger.warn('  Setting parameter list on ASM:')
                for (param_key, param_value) in param_sequence.items():
                    logger.warn('    {}:\t{}', param_key, param_value)
            boundary = self.get_boundary_conditions(actor, to_state_name, from_state_name)
            boundary.debug_info = None
            pre_condition_reference_object_name = base_object_name or self.get_actor_name_from_id(boundary.pre_condition_reference_object_id)
            post_condition_reference_object_name = self.get_actor_name_from_id(boundary.post_condition_reference_object_id)
            if pre_condition_reference_object_name is not None and target_name is None:
                actor_definition = self.get_actor_definition(pre_condition_reference_object_name)
                if actor_definition.actor_type == ASM_ACTORTYPE_SIM:
                    pass
                else:
                    if verbose_logging:
                        logger.warn('    Pre conditions')
                        logger.warn('      Object: {}', pre_condition_reference_object_name)
                        if boundary.pre_condition_transform is not None:
                            logger.warn('      Translation: {}', boundary.pre_condition_transform.translation)
                            logger.warn('      Orientation: {}', boundary.pre_condition_transform.orientation)
                        logger.warn('    Post conditions')
                        logger.warn('      Object: {}', post_condition_reference_object_name)
                        if boundary.post_condition_transform is not None:
                            logger.warn('      Translation: {}', boundary.post_condition_transform.translation)
                            logger.warn('      Orientation: {}', boundary.post_condition_transform.orientation)
                    required_slots = []
                    currently_set_actor_names = self._get_all_set_actor_names()
                    if boundary.required_slots:
                        for required_slot in boundary.required_slots:
                            pre_condition_surface_child_id = required_slot[0]
                            pre_condition_surface_object_id = required_slot[1]
                            pre_condition_surface_child_name = self.get_actor_name_from_id(pre_condition_surface_child_id)
                            pre_condition_surface_object_name = self.get_actor_name_from_id(pre_condition_surface_object_id)
                            if pre_condition_surface_child_name and pre_condition_surface_object_name:
                                required_slots.append((pre_condition_surface_child_name, pre_condition_surface_object_name, required_slot[2]))
                            else:
                                cache_containment_slot_data_list = False
                                self._log_bc_error(logger.error, currently_set_actor_names, key, 'missing parent or child object', "The parent or child in Maya isn't one of the following actors:")
                    required_slots = tuple(required_slots)
                    if not required_slots and boundary.pre_condition_reference_object_id is None:
                        pass
                    elif boundary.pre_condition_reference_object_id is not None and boundary.pre_condition_reference_object_id != 0 and pre_condition_reference_object_name is None:
                        pass
                    else:
                        for (boundary_existing, params_list) in boundary_to_params.items():
                            if pre_condition_reference_object_name == boundary_existing.pre_condition_reference_object_name and post_condition_reference_object_name == boundary_existing.post_condition_reference_object_name and self.transform_almost_equal_2d_safe(boundary.pre_condition_transform, boundary_existing.pre_condition_transform) and self.transform_almost_equal_2d_safe(boundary.post_condition_transform, boundary_existing.post_condition_transform) and required_slots == boundary_existing.required_slots:
                                params_list.append(param_sequence)
                                break
                        else:
                            unique_boundary_relative = Asm._create_unique_boundary_relative(pre_condition_reference_object_name, boundary.pre_condition_transform, boundary.pre_condition_reference_joint_name_hash, post_condition_reference_object_name, boundary.post_condition_transform, boundary.post_condition_reference_joint_name_hash, required_slots, boundary.debug_info)
                            boundary_to_params[unique_boundary_relative] = [param_sequence]
            else:
                if verbose_logging:
                    logger.warn('    Pre conditions')
                    logger.warn('      Object: {}', pre_condition_reference_object_name)
                    if boundary.pre_condition_transform is not None:
                        logger.warn('      Translation: {}', boundary.pre_condition_transform.translation)
                        logger.warn('      Orientation: {}', boundary.pre_condition_transform.orientation)
                    logger.warn('    Post conditions')
                    logger.warn('      Object: {}', post_condition_reference_object_name)
                    if boundary.post_condition_transform is not None:
                        logger.warn('      Translation: {}', boundary.post_condition_transform.translation)
                        logger.warn('      Orientation: {}', boundary.post_condition_transform.orientation)
                required_slots = []
                currently_set_actor_names = self._get_all_set_actor_names()
                if boundary.required_slots:
                    for required_slot in boundary.required_slots:
                        pre_condition_surface_child_id = required_slot[0]
                        pre_condition_surface_object_id = required_slot[1]
                        pre_condition_surface_child_name = self.get_actor_name_from_id(pre_condition_surface_child_id)
                        pre_condition_surface_object_name = self.get_actor_name_from_id(pre_condition_surface_object_id)
                        if pre_condition_surface_child_name and pre_condition_surface_object_name:
                            required_slots.append((pre_condition_surface_child_name, pre_condition_surface_object_name, required_slot[2]))
                        else:
                            cache_containment_slot_data_list = False
                            self._log_bc_error(logger.error, currently_set_actor_names, key, 'missing parent or child object', "The parent or child in Maya isn't one of the following actors:")
                required_slots = tuple(required_slots)
                if not required_slots and boundary.pre_condition_reference_object_id is None:
                    pass
                elif boundary.pre_condition_reference_object_id is not None and boundary.pre_condition_reference_object_id != 0 and pre_condition_reference_object_name is None:
                    pass
                else:
                    for (boundary_existing, params_list) in boundary_to_params.items():
                        if pre_condition_reference_object_name == boundary_existing.pre_condition_reference_object_name and post_condition_reference_object_name == boundary_existing.post_condition_reference_object_name and self.transform_almost_equal_2d_safe(boundary.pre_condition_transform, boundary_existing.pre_condition_transform) and self.transform_almost_equal_2d_safe(boundary.post_condition_transform, boundary_existing.post_condition_transform) and required_slots == boundary_existing.required_slots:
                            params_list.append(param_sequence)
                            break
                    else:
                        unique_boundary_relative = Asm._create_unique_boundary_relative(pre_condition_reference_object_name, boundary.pre_condition_transform, boundary.pre_condition_reference_joint_name_hash, post_condition_reference_object_name, boundary.post_condition_transform, boundary.post_condition_reference_joint_name_hash, required_slots, boundary.debug_info)
                        boundary_to_params[unique_boundary_relative] = [param_sequence]
        if verbose_logging:
            logger.warn('  Boundary -> Param Sequences')
            for (param_key, param_value) in boundary_to_params.items():
                logger.warn('    {}', param_key)
                for param_sequence in param_value:
                    logger.warn('      {}', param_sequence)
        boundary_list = []
        if len(boundary_to_params) > 0:
            if len(boundary_to_params) == 1:
                boundary_list.append((boundary_to_params.popitem()[0], [{}]))
            else:
                boundary_param_sets = partition_boundary_on_params(boundary_to_params)
                for (boundary, param_set) in boundary_param_sets.items():
                    unique_boundary_params = Asm._create_unique_boundary_params(boundary, boundary_to_params, param_set)
                    boundary_list.append((boundary, unique_boundary_params))
        relative_object_name = None
        containment_slot_data_list = []
        for (boundary_condition, slot_params_list) in boundary_list:
            relative_object_name_key = boundary_condition.pre_condition_reference_object_name or boundary_condition.post_condition_reference_object_name
            if entry:
                if boundary_condition.post_condition_reference_object_name is not None:
                    containment_transform = boundary_condition.post_condition_transform
                else:
                    containment_transform = boundary_condition.pre_condition_transform
            else:
                containment_transform = boundary_condition.pre_condition_transform
            for (containment_transform_existing, slots_to_params) in containment_slot_data_list:
                if self.transform_almost_equal_2d(containment_transform, containment_transform_existing):
                    slots_to_params.append((boundary_condition, slot_params_list))
                    break
            else:
                containment_slot_data_list.append((containment_transform, [(boundary_condition, slot_params_list)]))
        if cache_containment_slot_data_list:
            logger.debug("""Caching containment slot data list for {}: {} ({} -> {})
	KEY={}""", self.name, actor_name, from_state_name, to_state_name, key)
            self._bc_cache[key] = tuple(containment_slot_data_list)
            self._bc_cache_localwork_keys[self.name].add(key)
        return containment_slot_data_list

    def _make_boundary_conditions_list(self, actor, to_state_name, from_state_name, locked_params, entry=True, posture=DEFAULT, base_object_name=None, target=None):
        if any(pattern in str(self) for pattern in _verbose_logging_asms):
            verbose_logging = True
        else:
            verbose_logging = False
        actor_name = self.get_actor_name_from_id(actor.id)
        target_name = self.get_actor_name_from_id(target.id) if target is not None else None
        if verbose_logging:
            logger.warn('Traversing as {} ({} -> {})', actor_name, from_state_name, to_state_name)
        if posture is DEFAULT:
            posture = getattr(actor, 'posture', None)
        key = (self.name, actor_name, target_name, from_state_name, to_state_name, posture.name if posture is not None else None)
        if caches.USE_ACC_AND_BCC & caches.AccBccUsage.BCC != caches.AccBccUsage.BCC or self._boundary_condition_dirty and key not in self._bc_cache_localwork_keys[self.name]:
            containment_slot_data_list = None
        else:
            containment_slot_data_list = self._bc_cache.get(key)
        if containment_slot_data_list is None:
            logger.info("""Building containment slot data list for {}: {} ({} -> {})
	KEY={}""", self.name, actor_name, from_state_name, to_state_name, key)
            if profile_boundary_condition_creation:

                def _create_containment_slot_data_list():
                    return self._create_containment_slot_data_list(key, actor, actor_name, to_state_name, from_state_name, posture, entry, verbose_logging, base_object_name=base_object_name, target_name=target_name)

                profile_f = create_custom_named_profiler_function('ASM_bc {}'.format(self.name))
                containment_slot_data_list = profile_f(_create_containment_slot_data_list)
            else:
                containment_slot_data_list = self._create_containment_slot_data_list(key, actor, actor_name, to_state_name, from_state_name, posture, entry, verbose_logging, base_object_name=base_object_name, target_name=target_name)
        if not containment_slot_data_list:
            return ()
        age = getattr(actor, 'age', UNSET)
        if age is not UNSET:
            real_age_param = {('age', actor_name): age.animation_age_param}
            locked_params += {('age', actor_name): age.age_for_animation_cache.animation_age_param}
        else:
            real_age_param = {}
        containment_slot_data_list_filtered = []
        for (containment_slot, slots_to_params) in containment_slot_data_list:
            slots_to_params_valid = []
            for (boundary_condition, param_sequences) in slots_to_params:
                param_sequences_valid = [frozendict(param_sequence, real_age_param) for param_sequence in param_sequences if do_params_match(param_sequence, locked_params)]
                if param_sequences_valid:
                    slots_to_params_valid.append((boundary_condition, tuple(param_sequences_valid)))
            if slots_to_params_valid:
                containment_slot_data_list_filtered.append((containment_slot, tuple(slots_to_params_valid)))
        return tuple(containment_slot_data_list_filtered)

    def get_boundary_conditions_list(self, actor, to_state_name, from_state_name=DEFAULT, entry=True, locked_params=frozendict(), posture=DEFAULT, base_object_name=None, target=None):
        if from_state_name is DEFAULT:
            from_state_name = 'entry'
        boundary_list = self._make_boundary_conditions_list(actor, to_state_name, from_state_name, locked_params, entry=entry, posture=posture, base_object_name=base_object_name, target=target)
        return boundary_list

    def set_prop_override(self, prop_name, override_tuning, alternative_def=None):
        self._prop_overrides[prop_name] = override_tuning
        if alternative_def is not None:
            self._alt_prop_definitions[prop_name] = alternative_def

    def store_prop_state_values(self, prop_name, state_values):
        self._prop_state_values[prop_name] = state_values

    def set_vfx_override(self, vfx_object_name, vfx_override_name):
        self._vfx_overrides[sims4.hash_util.hash32(vfx_object_name)] = vfx_override_name

    def set_sound_override(self, sound_name, sound_id):
        self._sound_overrides[sims4.hash_util.hash64(sound_name)] = sound_id

    def get_props_in_traversal(self, from_state, to_state):
        prop_keys = super().get_props_in_traversal(from_state, to_state)
        if not prop_keys:
            return prop_keys
        result = {}
        for (prop_name, prop_key) in prop_keys.items():
            if prop_name in self._prop_overrides and self._prop_overrides[prop_name].definition is not None:
                alt_def = self._alt_prop_definitions.get(prop_name, None)
                result[prop_name] = alt_def.id if alt_def is not None else self._prop_overrides[prop_name].definition.id
            else:
                result[prop_name] = prop_key.instance
        return result

    def set_prop_as_asm_actor(self, prop_name, prop):
        if prop_name in self._prop_overrides:
            override_tuple = self._prop_overrides[prop_name]
            if override_tuple.set_as_actor is not None and not self.set_actor(override_tuple.set_as_actor, prop):
                logger.warn('{}: Failed to set prop as actor: {} to {}', self, prop_name, prop)

    def get_prop_state_override(self, prop_name, interaction=None):
        if prop_name in self._prop_overrides:
            override_tuple = self._prop_overrides[prop_name]
            if override_tuple.from_actor is not None:
                actor = self.get_actor_by_name(override_tuple.from_actor)
                if actor is not None:
                    return (actor, override_tuple.states_to_override)
            if override_tuple.from_participant is not None and interaction is not None:
                participant = interaction.get_participant(override_tuple.from_participant)
                if participant is None:
                    return (None, None)
                else:
                    return (participant, override_tuple.states_to_override)
        return (None, None)

    def get_prop_share_key(self, prop_name):
        if prop_name in self._prop_overrides:
            override_tuple = self._prop_overrides[prop_name]
            if override_tuple.sharing is not None:
                return override_tuple.sharing.get_prop_share_key(self)

    def apply_special_case_overrides(self, prop_name, prop):
        if prop_name not in self._prop_overrides:
            return
        special_cases = self._prop_overrides[prop_name].special_cases
        if special_cases is None:
            return
        cloth_actor_name = special_cases.set_baby_cloth_from_actor
        if cloth_actor_name is not None:
            actor = self.get_actor_by_name(cloth_actor_name)
            baby_skin_tone_op = distributor.ops.SetBabySkinTone(actor.sim_info.baby_cloth_and_id())
            Distributor.instance().add_op(prop, baby_skin_tone_op)

    def set_prop_state_values(self, prop_name, prop):
        state_values = self._prop_state_values.get(prop_name)
        if state_values is None:
            return
        for state_value in state_values:
            if state_value is not None:
                prop.set_state(state_value.state, state_value)

    def request(self, state_name, arb, *args, context=None, debug_context=None, interaction=None):
        context = context or self.context
        if context is None:
            logger.error('Invalid call to Asm.request() to state_name {} with no animation context on {}. Actors {}', state_name, self, self._actors, owner='rmccord')
            context = get_throwaway_animation_context()
            self.context = context
        current_state = self.current_state
        self._on_state_changed_events(self, state_name)
        context._pre_request(self, arb, state_name, interaction=interaction)
        result = super().request(state_name, arb, *args, request_id=context.request_id)
        context._post_request(self, arb, state_name)
        if result == native.animation.ASM_REQUESTRESULT_SUCCESS:
            return True
        if result == native.animation.ASM_REQUESTRESULT_TARGET_JUMPED_TO_TARGET_STATE:
            raise RuntimeError('{}: Attempt to traverse between two states ({} -> {}) where no valid path exists! Actors {}{}'.format(self, current_state, state_name, self._actors, _format_debug_context(debug_context)))
        else:
            if result == native.animation.ASM_REQUESTRESULT_TARGET_STATE_NOT_FOUND:
                logger.error("{}: Attempt to request state that doesn't exist - {}.{}", self, state_name, _format_debug_context(debug_context))
                return False
            logger.error('{}: Unknown result code when requesting state - {}.{}', self, state_name, _format_debug_context(debug_context))

    def traverse(self, from_state_name, to_state_name, arb, *args, context=None, from_boundary_conditions=False, **kwargs):
        context = context or self.context
        if not from_boundary_conditions:
            self._on_state_changed_events(self, to_state_name)
            context._pre_request(self, arb, to_state_name)
        success = super().traverse(from_state_name, to_state_name, arb, *args, request_id=context.request_id, from_boundary_conditions=from_boundary_conditions, **kwargs)
        if not from_boundary_conditions:
            context._post_request(self, arb, to_state_name)
        return success

    def set_current_state(self, state_name):
        self._on_state_changed_events(self, state_name)
        return super().set_current_state(state_name)

    def exit(self, arb, *args, context=None, **kwargs):
        context = context or self.context
        self._on_state_changed_events(self, 'exit')
        context._pre_request(self, arb, 'exit')
        success = super().exit(arb, *args, request_id=context.request_id, **kwargs)
        context._post_request(self, arb, 'exit')
        return success

    def set_actor(self, actor_name, actor, suffix=DEFAULT, actor_participant=None, **kwargs):
        actor_set = False
        if actor is None:
            if actor_name in self._actors:
                del self._actors[actor_name]
            return super().set_actor(actor_name, None)
        if suffix is DEFAULT:
            suffix = actor.part_suffix
        animation_actor = actor.animation_actor
        if actor_name in self._actors:
            (old_actor, old_suffix, _) = self._actors[actor_name]
            if Asm._is_same_actor(old_actor, animation_actor) and old_suffix == suffix:
                actor_set = True
            elif old_actor() is None:
                if self._clear_actor(actor_name):
                    del self._actors[actor_name]
                    actor_set = False
                else:
                    return False
            else:
                return False
        if not actor_set:
            if super().set_actor(actor_name, animation_actor, suffix=suffix, **kwargs):
                self._actors[actor_name] = (animation_actor.ref(), suffix, actor_participant)
                actor_set = True
            else:
                logger.warn('{}: Failed to set actor {} to {}:{}', self.name, actor_name, actor, suffix)
        if not actor_set:
            return False
        overrides = actor.get_anim_overrides(actor_name)
        if overrides:
            overrides.override_asm(self, animation_actor, suffix)
        return True

    def _get_virtual_actor_weakref_callback(self, actor_name, actor, actor_suffix):
        actor_id = actor.id

        def _weakref_callback(*_, **__):
            self._remove_virtual_actor(actor_name, actor_id, actor_suffix)
            self._remove_dead_virtual_actors()

        return _weakref_callback

    def add_virtual_actor(self, actor_name, actor, suffix=DEFAULT):
        actor_set = False
        if suffix is DEFAULT:
            suffix = actor.part_suffix
        animation_actor = actor.animation_actor
        if actor_name in self._virtual_actors:
            for (old_actor, old_suffix) in self._virtual_actors[actor_name]:
                if Asm._is_same_actor(old_actor, animation_actor) and old_suffix == suffix:
                    actor_set = True
                    break
        if not actor_set:
            if super().add_virtual_actor(actor_name, animation_actor, suffix):
                callback = self._get_virtual_actor_weakref_callback(actor_name, animation_actor, suffix)
                self._virtual_actors[actor_name].add((animation_actor.ref(callback=callback), suffix))
                actor_set = True
            else:
                logger.warn('{}: Failed to add virtual actor {}: {}:{}', self.name, actor_name, actor, suffix)
        if not actor_set:
            return False
        overrides = actor.get_anim_overrides(actor_name)
        if overrides:
            overrides.override_asm(self, animation_actor, suffix)
        return True

    def setup_part_owner(self, target, part_owner_name, custom_part_owner_actor_name):
        if part_owner_name in self.actors:
            (part_owner, _) = self.get_actor_and_suffix(part_owner_name)
            if part_owner is None:
                return self.set_actor(part_owner_name, target, suffix=None, actor_participant=AnimationParticipant.CONTAINER)
            elif custom_part_owner_actor_name is not None:
                (part_owner, _) = self.get_actor_and_suffix(custom_part_owner_actor_name)
                if part_owner is None:
                    return self.set_actor(custom_part_owner_actor_name, target, suffix=None, actor_participant=AnimationParticipant.CONTAINER)
        elif custom_part_owner_actor_name is not None:
            (part_owner, _) = self.get_actor_and_suffix(custom_part_owner_actor_name)
            if part_owner is None:
                return self.set_actor(custom_part_owner_actor_name, target, suffix=None, actor_participant=AnimationParticipant.CONTAINER)
        return True

    def _remove_dead_virtual_actors(self):
        deletes = []
        for (key, (target_ref, _)) in self._virtual_actor_relationships.items():
            target = target_ref() if target_ref is not None else None
            if target is None:
                deletes.append(key)
        for key in deletes:
            del self._virtual_actor_relationships[key]

    def remove_virtual_actor(self, name, actor, suffix=None):
        animation_actor = actor.animation_actor
        if not super().remove_virtual_actor(name, animation_actor, suffix):
            return False
        self._virtual_actors[name].remove((animation_actor.ref(), suffix))
        deletes = []
        for (key, (target_ref, target_suffix)) in self._virtual_actor_relationships.items():
            if Asm._is_same_actor(target_ref, animation_actor) and target_suffix == suffix:
                deletes.append(key)
        for key in deletes:
            del self._virtual_actor_relationships[key]
        return True

    def remove_virtual_actors_by_name(self, name):
        actor_suffixes = self._virtual_actors.get(name)
        if actor_suffixes is not None:
            for (weak_actor, suffix) in tuple(actor_suffixes):
                actor = weak_actor()
                if actor is not None:
                    self.remove_virtual_actor(name, actor, suffix)

    def specialize_virtual_actor_relationship(self, actor_name, actor, actor_suffix, target_name, target, target_suffix):
        if (actor_name, target_name) in self._virtual_actor_relationships:
            (old_target_ref, old_target_suffix) = self._virtual_actor_relationships[(actor_name, target_name)]
            if not Asm._is_same_actor(old_target_ref, target) or old_target_suffix != target_suffix:
                old_target = old_target_ref() if old_target_ref is not None else None
                if old_target is None:
                    logger.error('Virtual actor {} on {} has been garbage collected, but is still in the specialization map', target_name, self)
                else:
                    self.remove_virtual_actor(target_name, old_target, suffix=old_target_suffix)
        result = super().specialize_virtual_actor_relationship(actor_name, actor, actor_suffix, target_name, target.animation_actor, target_suffix)
        if result:
            self._virtual_actor_relationships[(actor_name, target_name)] = (target.ref(), target_suffix)
        return result

    def add_potentially_virtual_actor(self, actor_name, actor, target_name, target, part_suffix=DEFAULT, target_participant=None):
        if part_suffix is DEFAULT:
            part_suffix = target.part_suffix
        target_definition = self.get_actor_definition(target_name)
        if target_definition is None:
            if any(owner.ignore_invalid_virtual_actors for owner in self.context.get_posture_owners()):
                return False
            logger.error("Failed to add potentially virtual actor '{}' on asm '{}'. The actor does not exist.", target_name, self.name)
            return False
        if target_definition.is_virtual:
            if not self.add_virtual_actor(target_name, target, part_suffix):
                logger.error('Failed to add virtual actor {}, suffix {} on asm {}.', target_name, part_suffix, self.name)
                return False
            if not self.specialize_virtual_actor_relationship(actor_name, actor, None, target_name, target, part_suffix):
                logger.error('Failed to specialize virtual actor for (name: {}, rig: {}, suffix: {}) for ASM: {} and Sim: {}.', target_name, target.rig, part_suffix, self.name, actor)
                return False
        elif not self.set_actor(target_name, target, suffix=part_suffix, actor_participant=target_participant):
            current_target_actor = self._actors[target_name][0]() if target_name in self._actors else None
            stack_vars = sims4.log.StackVar(('interaction',)) if False else ''
            logger.error('Failed to set actor {} for actor name {} on asm {}. Part suffix:{}, actor_participant:{}, current actor: {} {}', target, target_name, self.name, part_suffix, target_participant, current_target_actor, stack_vars)
            return False
        return True

    def update_locked_params(self, locked_params, virtual_actor_map=None, ignore_virtual_suffix=False, locked_params_log:'Optional[frozendict]'=None):
        if not locked_params:
            return
        for (param_name, param_value) in locked_params.items():
            actor = None
            if not isinstance(param_name, tuple):
                self.set_logged_parameter(param_name, param_value, context_log=locked_params_log)
            else:
                (param_name, actor_name) = param_name
                if not ignore_virtual_suffix and actor_name in self._virtual_actors:
                    if not virtual_actor_map is None:
                        if actor_name not in virtual_actor_map:
                            continue
                        actor = virtual_actor_map[actor_name]
                        if actor is None:
                            raise RuntimeError('{}: Virtual actors for {} do not include {}: {}'.format(self.name, actor_name, actor, self._virtual_actors[actor_name]))
                        suffix = self.get_suffix(actor_name, actor)
                        if actor is not None:
                            self.set_logged_actor_parameter(actor_name, actor, param_name, param_value, suffix, context_log=locked_params_log)
                        else:
                            self.set_logged_parameter(param_name, param_value, context_log=locked_params_log)
                else:
                    (actor, suffix) = self.get_actor_and_suffix(actor_name)
                if actor is not None:
                    self.set_logged_actor_parameter(actor_name, actor, param_name, param_value, suffix, context_log=locked_params_log)
                else:
                    self.set_logged_parameter(param_name, param_value, context_log=locked_params_log)

    def get_actor_and_suffix(self, actor_name):
        if actor_name in self._actors:
            (actor, suffix, _) = self._actors[actor_name]
            actor = actor() if actor is not None else None
            return (actor, suffix)
        return (None, None)

    def get_virtual_actor_and_suffix(self, actor_name, target_name):
        if (actor_name, target_name) in self._virtual_actor_relationships:
            (target, suffix) = self._virtual_actor_relationships[(actor_name, target_name)]
            target = target() if target is not None else None
            return (target, suffix)
        return (None, None)

    def get_suffix(self, actor_name, actor):
        if actor_name in self._actors:
            (existing_actor, suffix, _) = self._actors[actor_name]
            if existing_actor is not None:
                existing_actor = existing_actor()
                if existing_actor == actor:
                    return suffix
        if actor_name in self._virtual_actors:
            for (existing_actor, suffix) in self._virtual_actors[actor_name]:
                if existing_actor is not None:
                    existing_actor = existing_actor()
                    if existing_actor == actor:
                        return suffix

    def actors_gen(self):
        for (actor, _, _) in self._actors.values():
            actor = actor() if actor is not None else None
            if actor is not None:
                yield actor
        for actor_list in self._virtual_actors.values():
            for (actor, _) in actor_list:
                actor = actor() if actor is not None else None
                if actor is not None:
                    yield actor

    def actors_info_gen(self):
        for (name, (actor, suffix, _)) in self._actors.items():
            actor = actor() if actor is not None else None
            if actor is not None:
                yield (name, actor, suffix)
        for (name, actor_list) in self._virtual_actors.items():
            for (actor, suffix) in actor_list:
                actor = actor() if actor is not None else None
                if actor is not None:
                    yield (name, actor, suffix)

    def get_actor_name(self, obj):
        for (name, actor, _) in self.actors_info_gen():
            if actor.id == obj.id:
                return name

    def get_all_parameters(self):
        return self._get_params()

    def get_locked_params_log(self) -> 'Optional[frozendict]':
        return self._locked_params_log

    def _apply_posture_manifest_overrides(self, manifest:'PostureManifest'):
        result = manifest
        if self._posture_manifest_overrides and manifest:
            result = PostureManifest()
            for entry in manifest:
                for (override_key, override_value) in self._posture_manifest_overrides.items():
                    if entry.matches_override_key(override_key):
                        extra_entries = entry.get_entries_with_override(override_value)
                        result.update(extra_entries)
                    else:
                        result.add(entry)
        return result

    _provided_posture_cache = {}
    _supported_posture_cache = {}

    @property
    def provided_postures(self):
        cache_key = self.state_machine_name
        if cache_key in self._provided_posture_cache:
            manifest = self._provided_posture_cache[cache_key]
        else:
            super_manifest = super().provided_postures
            manifest = PostureManifest(PostureManifestEntry(*entry, provides=True, from_asm=True) for entry in super_manifest)
            manifest = _consolidate_carry_info2(manifest)
            self._provided_posture_cache[cache_key] = manifest.intern()
        manifest = self._apply_posture_manifest_overrides(manifest)
        return manifest

    def get_supported_postures_for_actor(self, actor_name):
        cache_key = (self.state_machine_name, actor_name)
        if cache_key in self._supported_posture_cache:
            manifest = self._supported_posture_cache[cache_key]
        else:
            manifest = PostureManifest(PostureManifestEntry(*entry) for entry in super().get_supported_postures_for_actor(actor_name) or ())
            manifest = _consolidate_carry_info2(manifest)
            manifest = manifest.get_clean_manifest()
            self._supported_posture_cache[cache_key] = manifest.intern()
        manifest = self._apply_posture_manifest_overrides(manifest)
        return manifest

def get_boundary_condition_cache_debug_information():
    return [('BC_CACHE SIZE', len(Asm._bc_cache), 'dict size of _bc_cache')]

def _format_debug_context(debug_context):
    if debug_context:
        return ' (debug context: {})'.format(debug_context)
    return ''

Asm._bc_cache.update(read_bc_cache_from_resource())
