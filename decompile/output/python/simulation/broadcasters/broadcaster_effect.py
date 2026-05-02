# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.components.state import StateComponent, ObjectStateValue, ObjectState
    from broadcasters.broadcaster import Broadcaster
    from sims4.tuning.instances import HashedTunedInstanceMetaclass
from _collections import defaultdict
from collections import Counter, namedtuple
import random
import weakref
from autonomy.autonomy_modifier import AutonomyModifier
from event_testing.tests import TunableTestSet
from interactions import ParticipantType
from interactions.context import InteractionContext, QueueInsertStrategy
from interactions.priority import Priority
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableReference, TunableVariant, OptionalTunable, TunableEnumEntry, Tunable, TunablePercent, TunableList, TunableRange, TunableEnumFlags, TunableTuple, TunableInterval, TunableMapping, TunablePackSafeReference
from sims4.utils import classproperty
from singletons import DEFAULT
import buffs.tunable
import services
import sims4.resources

class TunableBroadcasterEffectVariant(TunableVariant):

    def __init__(self, **kwargs):
        super().__init__(affordance=BroadcasterEffectAffordance.TunableFactory(), buff=BroadcasterEffectBuff.TunableFactory(), statistic_modifier=BroadcasterEffectStatisticModifier.TunableFactory(), self_state_change=BroadcasterEffectSelfStateChange.TunableFactory(), start_fire=BroadcasterEffectStartFire.TunableFactory(), loot=BroadcasterEffectLoot.TunableFactory(), state=BroadcasterEffectStateChange.TunableFactory(), self_buff=BroadcasterEffectSelfBuff.TunableFactory(), self_loot=BroadcasterEffectSelfLoot.TunableFactory(), state_value_buff=BroadcasterEffectStateBuff.TunableFactory(), **kwargs)

class _BroadcasterEffect(AutoFactoryInit, HasTunableSingletonFactory):

    @classproperty
    def apply_when_linked(cls):
        return False

    @classproperty
    def apply_when_removed(cls):
        return False

    def register_static_callbacks(self, broadcaster_request_owner, object_tuning_id=DEFAULT):
        pass

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        pass

    def get_excluded_participant_type(self):
        pass

    def apply_broadcaster_effect(self, broadcaster, affected_object):
        if self._should_apply_broadcaster_effect(broadcaster, affected_object):
            return self._apply_broadcaster_effect(broadcaster, affected_object)

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        raise NotImplementedError

    def _should_apply_broadcaster_effect(self, broadcaster, affected_object):
        return True

    def on_broadcaster_state_changed(self, broadcaster:'Broadcaster', state:'ObjectState', old_value:'ObjectStateValue', new_value:'ObjectStateValue', affected_object) -> 'None':
        pass

class _BroadcasterEffectTested(_BroadcasterEffect):
    FACTORY_TUNABLES = {'tests': TunableTestSet(description="""
            Tests that must pass in order for the broadcaster effect to be
            applied.
            """), 'excluded_participants': OptionalTunable(description="""
            If enabled, these participants will be excluded from this broadcaster effect.
            """, tunable=TunableEnumFlags(description="""
                A set of Participants that will be excluded from having this effect
                applied to them. If the broadcaster comes from an interaction,
                these participants will come from that interaction.
                """, enum_type=ParticipantType, default=ParticipantType.Actor | ParticipantType.TargetSim))}

    def get_excluded_participant_type(self):
        return self.excluded_participants

    def _should_apply_broadcaster_effect(self, broadcaster, affected_object):
        if self.excluded_participants is not None:
            participants = None
            if broadcaster.interaction is not None:
                participants = broadcaster.interaction.get_participants(self.excluded_participants)
            elif broadcaster.excluded_participant_cache is not None:
                participants = broadcaster.excluded_participant_cache.get(self.excluded_participants)
            if participants is not None:
                if affected_object in participants:
                    return False
                if affected_object.is_sim and affected_object.sim_info is not None and affected_object.sim_info in participants:
                    return False
        resolver = broadcaster.get_resolver(affected_object)
        if not self.tests.run_tests(resolver):
            return False
        return super()._should_apply_broadcaster_effect(broadcaster, affected_object)

class _BroadcasterEffectTestedOneShot(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'affected_object_cap': OptionalTunable(description="""
            If enabled, specify the maximum number of objects that can
            be affected by this particular effect, per broadcaster. This
            is a soft- cap, since the data does not persist across
            multiple broadcaster requests nor save games.
            """, tunable=TunableRange(description="""
                The maximum number of objects that can be affected by
                this broadcaster.
                """, tunable_type=int, minimum=1, default=1))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._object_counter = weakref.WeakKeyDictionary()

    def _should_apply_broadcaster_effect(self, broadcaster, affected_object):
        result = super()._should_apply_broadcaster_effect(broadcaster, affected_object)
        if not result:
            return result
        if self.affected_object_cap is not None:
            if broadcaster not in self._object_counter:
                self._object_counter[broadcaster] = 0
            if self._object_counter[broadcaster] >= self.affected_object_cap:
                return False
            self._object_counter[broadcaster] += 1
        return result

class BroadcasterEffectBuff(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'buff': buffs.tunable.TunableBuffReference(description="""
            The buff to apply while the broadcaster actively affects the Sim.
            """), 'remove_buff': Tunable(description="""
            If enabled, the buff is automatically cleared on broadcaster
            ends. If disabled, the buff will remain.
            """, tunable_type=bool, default=True)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._buff_handles = {}

    @classproperty
    def apply_when_linked(cls):
        return True

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if not affected_object.is_sim:
            return
        key = (affected_object.id, broadcaster.broadcaster_id)
        if key not in self._buff_handles:
            buff = self.get_buff(broadcaster.broadcasting_object)
            if buff is None:
                return
            if self.remove_buff:
                handle_id = affected_object.add_buff(buff.buff_type, buff_reason=buff.buff_reason)
                if handle_id:
                    self._buff_handles[key] = handle_id
            else:
                affected_object.add_buff_from_op(buff.buff_type, buff_reason=buff.buff_reason)

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        if not affected_object.is_sim:
            return
        key = (affected_object.id, broadcaster.broadcaster_id)
        if key in self._buff_handles:
            affected_object.remove_buff(self._buff_handles[key])
            del self._buff_handles[key]

    def get_buff(self, affected_object) -> 'buffs.BuffReference':
        return self.buff

class BroadcasterEffectStateBuff(BroadcasterEffectBuff):
    FACTORY_TUNABLES = {'state': TunableReference(description="""
            State to check
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState'), 'state_value_buff_map': TunableMapping(description="""
            Map that defines which buff will be applied depending on the  state state_value
            Key: state_value: state_value
            Value: buff
            """, key_name='state_value', value_name='buff', value_type=buffs.tunable.TunableBuffReference(description="""
                The buff to apply while the broadcaster actively affects the Sim.
                """), key_type=TunablePackSafeReference(description="""
                State value""", manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))}

    def get_buff(self, affected_object) -> 'buffs.BuffReference':
        state_component = affected_object.state_component
        if state_component is None:
            return
        value = state_component.get_state(self.state)
        if value is None:
            return
        if value not in self.state_value_buff_map:
            return
        return self.state_value_buff_map[value]

    def on_broadcaster_state_changed(self, broadcaster:'Broadcaster', state:'ObjectState', old_value:'ObjectStateValue', new_value:'ObjectStateValue', affected_object) -> 'None':
        if state == self.state:
            self.remove_broadcaster_effect(broadcaster, affected_object)
            self.apply_broadcaster_effect(broadcaster, affected_object)

RandomStateKey = namedtuple('RandomStateKey', ('object_id', 'state'))

class BroadcasterEffectStateChange(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'state_change_on_enter': TunableList(description="""
            A list of states to randomize between every time an object enters
            the broadcaster, or the broadcaster pulses.
            """, tunable=TunableReference(description="""
                A state value to randomly consider setting on objects that
                enter this broadcaster.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',)), minlength=1), 'state_change_on_exit': TunableReference(description="""
            The state change to apply the the object stops being affected.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._state_ref_counts = Counter()
        self._broadcaster_object_dict = defaultdict(list)

    @classproperty
    def apply_when_linked(cls):
        return True

    def _get_counter_key(self, object_id):
        return RandomStateKey(object_id=object_id, state=self.state_change_on_exit.state)

    def _has_ref_count(self, broadcaster_id, object_id):
        if broadcaster_id not in self._broadcaster_object_dict:
            return False
        return object_id in self._broadcaster_object_dict[broadcaster_id]

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if affected_object.is_sim:
            return
        state_component = affected_object.state_component
        if state_component is None:
            return
        random_state = random.choice(self.state_change_on_enter)
        broadcaster_id = broadcaster.id
        object_id = affected_object.id
        key = self._get_counter_key(object_id)
        if not self._has_ref_count(broadcaster_id, object_id):
            self._broadcaster_object_dict[broadcaster_id].append(object_id)
            self._state_ref_counts[key] += 1
        affected_object.set_state(random_state.state, random_state)

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        if affected_object.is_sim:
            return
        broadcaster_id = broadcaster.id
        object_id = affected_object.id
        if self._has_ref_count(broadcaster_id, object_id):
            key = self._get_counter_key(object_id)
            self._broadcaster_object_dict[broadcaster_id].remove(object_id)
            if not self._broadcaster_object_dict[broadcaster_id]:
                del self._broadcaster_object_dict[broadcaster_id]
            if key in self._state_ref_counts:
                self._state_ref_counts[key] -= 1
                if not self._state_ref_counts[key]:
                    affected_object.set_state(self.state_change_on_exit.state, self.state_change_on_exit)
                    del self._state_ref_counts[key]

class BroadcasterEffectAffordance(_BroadcasterEffectTestedOneShot):
    FACTORY_TUNABLES = {'affordances': TunableList(description="""
            A list of affordances to choose from to push as a result of the
            broadcaster.
            """, tunable=TunableTuple(description="""
                A tuple of affordance to push and weight for how likely the
                affordance is to be picked.
                """, affordance=TunableReference(description="""
                    The affordance to push on Sims affected by the broadcaster.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), weight=TunableRange(description="""
                    How likely this affordance is to be picked.
                    """, tunable_type=int, minimum=1, default=1))), 'affordance_target': OptionalTunable(description="""
            If enabled, the pushed interaction will target a specified
            participant.
            """, tunable=TunableEnumEntry(description="""
                The participant to be targeted by the pushed interaction.
                """, tunable_type=ParticipantType, default=ParticipantType.Object), enabled_by_default=True), 'affordance_priority': TunableEnumEntry(description="""
            The priority at which the specified affordance is to be pushed.
            """, tunable_type=Priority, default=Priority.Low), 'affordance_run_priority': OptionalTunable(description="""
            If enabled, specify the priority at which the affordance runs. This
            may be different than 'affordance_priority'. For example. you might
            want an affordance to push at high priority such that it cancels
            existing interactions, but it runs at a lower priority such that it
            can be more easily canceled.
            """, tunable=TunableEnumEntry(description="""
                The run priority for the specified affordance.
                """, tunable_type=Priority, default=Priority.Low)), 'affordance_must_run_next': Tunable(description="""
            If set, the affordance will be inserted at the beginning of the
            Sim's queue.
            """, tunable_type=bool, default=False), 'actor_can_violate_privacy_from_owning_interaction': Tunable(description="""
            If enabled, the actor of the pushed affordance will be allowed to
            violate the privacy region from the owning interaction. If
            disabled, the actor of the pushed affordance will not be able to
            violate the privacy region created by the owning interaction.
            """, tunable_type=bool, default=True)}

    def register_static_callbacks(self, broadcaster_request_owner, object_tuning_id=DEFAULT):
        register_privacy_callback = getattr(broadcaster_request_owner, 'register_sim_can_violate_privacy_callback', None)
        if register_privacy_callback is not None:
            register_privacy_callback(self._on_privacy_violation, object_tuning_id=object_tuning_id)

    def _on_privacy_violation(self, interaction, sim):
        if self.actor_can_violate_privacy_from_owning_interaction:
            (affordance_target, context) = self._get_target_and_context(interaction.get_resolver(), sim)
            for entry in self.affordances:
                if not sim.test_super_affordance(entry.affordance, affordance_target, context):
                    return False
            return True
        return False

    def _get_target_and_context(self, resolver, affected_object):
        affordance_target = resolver.get_participant(self.affordance_target) if self.affordance_target is not None else None
        if affordance_target is not None and affordance_target.is_sim:
            affordance_target = affordance_target.get_sim_instance()
        insert_strategy = QueueInsertStrategy.NEXT if self.affordance_must_run_next else QueueInsertStrategy.LAST
        context = InteractionContext(affected_object, InteractionContext.SOURCE_SCRIPT, self.affordance_priority, run_priority=self.affordance_run_priority, insert_strategy=insert_strategy)
        return (affordance_target, context)

    def _select_and_push_affordance(self, affected_object, target, context):
        weighted_options = [(entry.weight, entry.affordance) for entry in self.affordances]
        if not weighted_options:
            return
        affordance = sims4.random.weighted_random_item(weighted_options)
        affected_object.push_super_affordance(affordance, target, context)

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if not affected_object.is_sim:
            return
        if broadcaster.interaction is not None:
            participants = broadcaster.interaction.get_participants(ParticipantType.AllSims)
            if affected_object in participants:
                return
        (affordance_target, context) = self._get_target_and_context(broadcaster.get_resolver(affected_object), affected_object)
        self._select_and_push_affordance(affected_object, affordance_target, context)

class BroadcasterEffectStatisticModifier(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'statistic': TunableReference(description="""
            The statistic to be affected by the modifier.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), 'modifier': Tunable(description="""
            The modifier to apply to the tuned statistic.
            """, tunable_type=float, default=0)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._modifier_handles = {}

    @classproperty
    def apply_when_linked(cls):
        return True

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        key = (affected_object.id, broadcaster.broadcaster_id)
        if key not in self._modifier_handles:
            autonomy_modifier = AutonomyModifier(statistic_modifiers={self.statistic: self.modifier})
            handle_id = affected_object.add_statistic_modifier(autonomy_modifier)
            if handle_id:
                self._modifier_handles[key] = handle_id

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        key = (affected_object.id, broadcaster.broadcaster_id)
        if key in self._modifier_handles:
            affected_object.remove_statistic_modifier(self._modifier_handles[key])
            del self._modifier_handles[key]

class BroadcasterEffectSelfStateChange(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'enter_state_value': TunableReference(description="""
            The state value to enter when first object gets close.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), 'exit_state_value': TunableReference(description="""
            The state value to enter when last object leaves.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')}

    @classproperty
    def apply_when_linked(cls):
        return True

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if broadcaster.get_affected_object_count() == 1:
            broadcasting_object = broadcaster.broadcasting_object
            if broadcasting_object is not None:
                state_value = self.enter_state_value
                broadcasting_object.set_state(state_value.state, state_value)

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        if broadcaster.get_affected_object_count() == 0:
            broadcasting_object = broadcaster.broadcasting_object
            if broadcasting_object is not None:
                state_value = self.exit_state_value
                broadcasting_object.set_state(state_value.state, state_value)

class BroadcasterEffectSelfBuff(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'broadcastee_count_interval': TunableInterval(description="""
            If the number of objects within this broadcaster is in this
            interval, the buff will be applied. Includes lower and upper.
            """, tunable_type=int, default_lower=1, default_upper=2, minimum=1, maximum=20), 'buff': buffs.tunable.TunableBuffReference(description="""
            The buff to apply
            """)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._buff_handles = dict()

    @classproperty
    def apply_when_linked(cls):
        return True

    def _count_is_within_interval(self, broadcaster):
        object_count = broadcaster.get_affected_object_count()
        return object_count in self.broadcastee_count_interval

    def _on_object_number_changed(self, broadcaster):
        if self._count_is_within_interval(broadcaster):
            if broadcaster not in self._buff_handles:
                broadcasting_object = broadcaster.broadcasting_object
                self._buff_handles[broadcaster] = broadcasting_object.add_buff(self.buff.buff_type, buff_reason=self.buff.buff_reason)
        elif broadcaster in self._buff_handles:
            broadcasting_object = broadcaster.broadcasting_object
            if broadcasting_object is not None:
                broadcasting_object.remove_buff(self._buff_handles[broadcaster])
            del self._buff_handles[broadcaster]

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        self._on_object_number_changed(broadcaster)

    def remove_broadcaster_effect(self, broadcaster, affected_object):
        self._on_object_number_changed(broadcaster)

class BroadcasterEffectSelfLoot(_BroadcasterEffectTested):
    FACTORY_TUNABLES = {'broadcastee_count_interval': TunableInterval(description="""
            If the number of objects within this broadcaster is in this
            interval, loot will be awarded. Includes lower and upper.
            """, tunable_type=int, default_lower=1, default_upper=2, minimum=0), 'loot_list': TunableList(description="""
            A list of loot operations.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), 'apply_loot_on_remove': Tunable(description="""
            If enabled, determine whether or not we want to apply this broadcaster's
            loot when the broadcaster is removed.
            True means we will apply the loot on removal of the broadcaster
            False means we will apply the loot as soon as enough sims enter the constraint
            """, tunable_type=bool, default=True)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._observing_objs = set()

    @classproperty
    def apply_when_linked(cls):
        return True

    @classproperty
    def apply_when_removed(cls):
        return True

    def _count_is_within_interval(self, broadcaster):
        object_count = len(self._observing_objs)
        return object_count in self.broadcastee_count_interval

    def apply_broadcaster_loot(self, broadcaster):
        if self.apply_loot_on_remove:
            self._try_apply_loot(broadcaster)
        self._observing_objs = set()

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if self._should_apply_broadcaster_effect(broadcaster, affected_object):
            self._observing_objs.add(affected_object.id)
        if not self.apply_loot_on_remove:
            self._try_apply_loot(broadcaster)

    def _try_apply_loot(self, broadcaster):
        if self._count_is_within_interval(broadcaster):
            resolver = broadcaster.get_resolver(broadcaster.broadcasting_object)
            for loot_action in self.loot_list:
                loot_action.apply_to_resolver(resolver)

class BroadcasterEffectStartFire(_BroadcasterEffectTestedOneShot):
    FACTORY_TUNABLES = {'percent_chance': TunablePercent(description="""
            A value between 0 - 100 which represents the percent chance to 
            start a fire when reacting to the broadcaster.
            """, default=50)}

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        if random.random() <= self.percent_chance:
            fire_service = services.get_fire_service()
            fire_service.spawn_fire_at_object(affected_object)

class BroadcasterEffectLoot(_BroadcasterEffectTestedOneShot):
    FACTORY_TUNABLES = {'loot_list': TunableList(description="""
            A list of loot operations.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def _apply_broadcaster_effect(self, broadcaster, affected_object):
        resolver = broadcaster.get_resolver(affected_object)
        for loot_action in self.loot_list:
            loot_action.apply_to_resolver(resolver)

