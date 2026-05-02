# Decompiled with unpyc3
from protocolbuffers import Consts_pb2
import services
from event_testing.tests import TunableTestSet
from interactions import ParticipantType, ParticipantTypeSingleSim
from interactions.utils.destruction_liability import DeleteObjectLiability, DELETE_OBJECT_LIABILITY
from interactions.utils.interaction_elements import XevtTriggeredElement
from objects.client_object_mixin import ClientObjectMixin
from sims.funds import FundsSource, get_funds_for_source
from sims4.tuning.tunable import TunableEnumEntry, OptionalTunable, TunableTuple, TunableRange, TunableSet, TunableEnumWithFilter, Tunable, TunableSimMinute
from singletons import DEFAULT
from tag import Tag
from tunable_multiplier import TunableMultiplier
from tunable_utils.tunable_object_generator import TunableObjectGeneratorVariant

class ObjectDestructionElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'objects_to_destroy': TunableObjectGeneratorVariant(description="""
            The objects to destroy.
            """, participant_default=ParticipantType.Object), 'display_only': Tunable(description="""
            An ObjectDestructionElement marked as display_only will affect an affordance's
            display name (by appending the Simoleon cost in parentheses), but
            will not destroy objects or award values when run.
            """, tunable_type=bool, default=False), 'tag_restriction': OptionalTunable(description="""
            If enabled, only objects that have the tag inside this tuned set
            will get destroyed. Disable means all objects found as the
            participant will get destroyed.
            """, tunable=TunableSet(description="""
                Tags for the objects to delete.
                """, tunable=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['object', 'func'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True)), disabled_name='no_restriction', enabled_name='add_restriction'), 'tests': TunableTestSet(description="""
            Tests that each object to destroy must pass in order for it to
            actually be destroyed.
            """), 'award_value': OptionalTunable(description="""
            If necessary, define how an amount corresponding to the objects'
            value is distributed among Sims.
            """, tunable=TunableTuple(recipients=TunableEnumEntry(description="""
                    Who to award funds to.  If more than one participant is
                    specified, the value will be evenly divided among the
                    recipients.
                    """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), multiplier=TunableRange(description="""
                    Value multiplier for the award.
                    """, tunable_type=float, default=1.0), tested_multipliers=TunableMultiplier.TunableFactory(description="""
                    Each multiplier that passes its test set will be applied to
                    each award payment.
                    """), is_sell_action=Tunable(description="""
                    Whether this is for the purpose of item selling. This should be set when the 
                    award recipient is the active sim who is receiving the award from selling an 
                    object. When set, the value will be affected by ObjectSellPriceModifiers.
                    """, tunable_type=bool, default=True))), 'check_self_or_parts_in_use': Tunable(description="""
            If unchecked, the destruction element checks if an object is in use
            by the Sim that is performing this interaction. If checked, check
            if the object or any of its parts are in use by anything. This
            should only be used after checking with a GPE, as it is intended
            for when objects are being reserved outside of tuning, such as
            by a situation.            
            """, tunable_type=bool, default=False), 'fade_duration': OptionalTunable(tunable=TunableSimMinute(description="""
                The number of sim minutes it should take for objects to fade out
                when getting destroyed.
                """, default=1.2), disabled_name='use_default_fade_duration', enabled_name='use_custom_fade_duration')}

    def __init__(self, interaction, **kwargs):
        super().__init__(interaction, **kwargs)
        self._destroyed_objects = []

    def _get_objects_to_destroy_gen(cls, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        sim = interaction.sim if context is DEFAULT else context.sim
        target = interaction.target if target is DEFAULT else target
        objects = cls.objects_to_destroy.get_objects(interaction, sim=sim, target=target, **interaction_parameters)
        for obj in objects:
            resolver = interaction.get_resolver(target=obj, context=context, **interaction_parameters)
            if not not cls.tag_restriction is not None and not obj.definition.has_build_buy_tag(*cls.tag_restriction):
                continue
            if not cls.tests.run_tests(resolver):
                continue
            yield obj

    def _get_object_value(cls, obj, interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
        award = cls.award_value
        if award is None:
            return 0
        target = interaction.target if target is DEFAULT else target
        resolver = interaction.get_resolver(target=target, context=context, **interaction_parameters)
        multiplier = award.tested_multipliers.get_multiplier(resolver)
        sell_price_modifier = 1
        sim = interaction.sim if context is DEFAULT else context.sim
        if award.is_sell_action and sim is not None and sim is services.get_active_sim():
            sell_price_modifier = sim.get_item_sell_price_modifier(obj)
        return round(obj.current_value*award.multiplier*multiplier*sell_price_modifier)

    @classmethod
    def on_affordance_loaded_callback(cls, affordance, object_destruction_element, object_tuning_id=DEFAULT):

        def get_simoleon_delta(interaction, target=DEFAULT, context=DEFAULT, **interaction_parameters):
            award_value = object_destruction_element.award_value
            if award_value is None:
                return (0, FundsSource.HOUSEHOLD)
            objs = tuple(ObjectDestructionElement._get_objects_to_destroy_gen(object_destruction_element, interaction, target=target, context=context, **interaction_parameters))
            value = sum(ObjectDestructionElement._get_object_value(object_destruction_element, o, interaction, target=target, context=context, **interaction_parameters) for o in objs)
            return (value, FundsSource.HOUSEHOLD)

        affordance.register_simoleon_delta_callback(get_simoleon_delta, object_tuning_id=object_tuning_id)

    def _destroy_objects(self):
        interaction = self.interaction
        sim = self.interaction.sim
        fade_duration = self.fade_duration if self.fade_duration is not None else ClientObjectMixin.FADE_DURATION
        for object_to_destroy in self._destroyed_objects:
            if self.check_self_or_parts_in_use:
                in_use = object_to_destroy.self_or_part_in_use
            else:
                in_use = object_to_destroy.in_use_by(sim, owner=interaction)
            if object_to_destroy.is_part:
                obj = object_to_destroy.part_owner
            else:
                obj = object_to_destroy
            if self.interaction.is_saved_participant(obj) or obj.parts and any(self.interaction.is_saved_participant(obj_part) for obj_part in obj.parts):
                obj.remove_from_client(fade_duration=fade_duration)
                delete_liability = DeleteObjectLiability([obj])
                self.interaction.add_liability(DELETE_OBJECT_LIABILITY, delete_liability)
                return
            if in_use:
                obj.transient = True
                obj.remove_from_client(fade_duration=fade_duration)
            else:
                if obj is interaction.target:
                    interaction.set_target(None)
                obj.destroy(source=interaction, cause='Destroying object in basic extra.', fade_duration=fade_duration)

    def _do_behavior(self):
        if self.display_only:
            return True
        value = 0
        tags = frozenset()
        fade_duration = self.fade_duration if self.fade_duration is not None else ClientObjectMixin.FADE_DURATION
        for obj in self._get_objects_to_destroy_gen(self.interaction):
            self._destroyed_objects.append(obj)
            if obj.is_part:
                obj = obj.part_owner
            value += self._get_object_value(obj, self.interaction)
            tags |= obj.get_tags()
            if obj.is_in_inventory():
                inventory = obj.get_inventory()
                inventory.try_remove_object_by_id(obj.id)
            else:
                if obj.parent is not None:
                    obj.set_parent(None, transform=obj.transform, routing_surface=obj.routing_surface)
                obj_footprint_comp = obj.footprint_component
                if obj_footprint_comp is not None:
                    obj_footprint_comp.disable_footprint(force_disable=True)
                obj.remove_from_client(fade_duration=fade_duration)
                obj.base_value = 0
        if value:
            awardee = self.interaction.get_participant(self.award_value.recipients) if self.award_value is not None else None
            if awardee is not None:
                if self.interaction is not None:
                    tags |= self.interaction.get_category_tags()
                funds = get_funds_for_source(FundsSource.HOUSEHOLD, sim=awardee)
                funds.add(value, Consts_pb2.TELEMETRY_OBJECT_SELL, awardee, tags=tags)
        if self._destroy_objects:
            if self.interaction.is_finishing:
                self._destroy_objects()
            else:
                self.interaction.super_interaction.add_exit_function(self._destroy_objects)

