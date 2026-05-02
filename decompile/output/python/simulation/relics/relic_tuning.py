# Decompiled with unpyc3
from sims4.localization import TunableLocalizedString
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableTuple, TunableReference, TunableMapping, TunableEnumEntry, OptionalTunable, TunableSet
import services
import sims4.resources
logger = sims4.log.Logger('Relic Tuning', default_owner='trevor')

class RelicComboId(DynamicEnum):
    INVALID = 0

class RelicTuning:
    RELIC_DISCOVERY_DATA = TunableMapping(description="""
        A mapping of Relic Combo IDs and the data associated with that relic
        combination.
        """, key_name='relic_combo_id', key_type=TunableEnumEntry(description="""
            The Relic Combination ID to use as a reference to this
            combination.
            """, tunable_type=RelicComboId, default=RelicComboId.INVALID, invalid_enums=(RelicComboId.INVALID,)), value_name='relic_combo_data', value_type=TunableTuple(description="""
            The data about a set of fused objects.
            """, object_a=TunableSet(description="""
                A set of objects that count towards this relic combination.
                For examples, since all of the crystals do the same thing,
                they can all be in one set instead of creating a new entry
                for each crystal/relic combo.
                """, tunable=TunableReference(description="""
                    A reference to the first part of the relic.
                    """, manager=services.definition_manager(), pack_safe=True)), object_b=TunableSet(description="""
                A set of objects that count towards this relic combination.
                For examples, since all of the crystals do the same thing,
                they can all be in one set instead of creating a new entry
                for each crystal/relic combo.
                """, tunable=TunableReference(description="""
                    A reference to the second part of the relic.
                    """, manager=services.definition_manager(), pack_safe=True)), object_a_state=OptionalTunable(description="""
                If enabled, the participant being checked against Object A
                must also be in this state to qualify for this relic
                combination. For example, a crystal is required to be in the
                high quality state to count towards the high quality relic
                discovery.
                """, tunable=TunableReference(description="""
                    A state value Object A needs to be in to qualify for
                    this relic combo.
                    """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',), pack_safe=True)), object_b_state=OptionalTunable(description="""
                If enabled, the participant being checked against Object B
                must also be in this state to qualify for this relic
                combination. For example, a crystal is required to be in the
                high quality state to count towards the high quality relic
                discovery.
                """, tunable=TunableReference(description="""
                    A state value Object A needs to be in to qualify for
                    this relic combo.
                    """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',), pack_safe=True)), undiscovered_picker_description_text=OptionalTunable(description="""
                If this is set to Link To Other Relic Data, instead of using
                the Default Undiscovered Text, we'll use whatever text is
                available for linked relic combination.
                
                For instance, if this is the tuning for the llama-chaos
                relic being combined with a gem, this could be enabled and
                point to the \"llama top chaos bottom\" combo so that data
                will be provided if the Sim hasn't learned about this
                specific combination yet.
                """, enabled_name='link_to_other_relic_data', disabled_name='use_default_undiscovered_text', tunable=TunableEnumEntry(description="""
                    The Relic Combination ID to use as a reference to this
                    combination.
                    """, tunable_type=RelicComboId, default=RelicComboId.INVALID, invalid_enums=(RelicComboId.INVALID,))), discovered_picker_description_text=TunableLocalizedString(description="""
                The relic description text to use if this relic/gem
                combination is known by the Sim.
                """), hovertip_data=OptionalTunable(description="""
                If enabled, this combination can also provide it's information
                to the hovertip of the tuned object.
                """, tunable=TunableTuple(description="""
                    The objects and potential required states.
                    """, objects=TunableSet(description="""
                        A set of objects that will provide the information from
                        this relic combo.
                        """, tunable=TunableReference(description="""
                            A reference to the second part of the relic.
                            """, manager=services.definition_manager(), pack_safe=True)), object_state=OptionalTunable(description="""
                        If enabled, the participant being checked against Object A
                        must also be in this state to qualify for this relic
                        combination. For example, a crystal is required to be in the
                        high quality state to count towards the high quality relic
                        discovery.
                        """, tunable=TunableReference(description="""
                            A state value Object A needs to be in to qualify for
                            this relic combo.
                            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',), pack_safe=True))))))
    DEFAULT_UNDISCOVERED_TEXT = TunableLocalizedString(description="""
        The default text to use when something hasn't been discovered yet.
        """)
    IN_WORLD_HOVERTIP_TEXT = TunableLocalizedString(description="""
        The hovertip text to show on relics when they're in the world. When
        they're in the inventory, they'll use the hovertip text tuned on the
        relic data.
        """)

    @classmethod
    def get_relic_combo_id_data_tuple_for_objects(cls, object_a, object_b):
        for (combo_id, combo_data) in RelicTuning.RELIC_DISCOVERY_DATA.items():
            if object_a.definition in combo_data.object_a and object_b.definition in combo_data.object_b and cls._objects_in_correct_states(object_a, combo_data.object_a_state, object_b, combo_data.object_b_state):
                return (combo_id, combo_data)
            if object_a.definition in combo_data.object_b and object_b.definition in combo_data.object_a and cls._objects_in_correct_states(object_a, combo_data.object_b_state, object_b, combo_data.object_a_state):
                return (combo_id, combo_data)
        return (None, None)

    @classmethod
    def _objects_in_correct_states(cls, object_a, object_a_state, object_b, object_b_state):
        if object_a_state is not None and not object_a.state_value_active(object_a_state):
            return False
        elif object_b_state is not None and not object_b.state_value_active(object_b_state):
            return False
        return True

    @classmethod
    def get_relic_combo_data_for_combo_id(cls, combo_id):
        return RelicTuning.RELIC_DISCOVERY_DATA.get(combo_id, None)

    @classmethod
    def get_relic_combo_id_data_tuple_for_hovertip(cls, hovertip_object):
        for (combo_id, combo_data) in RelicTuning.RELIC_DISCOVERY_DATA.items():
            hovertip_data = combo_data.hovertip_data
            if hovertip_data is None:
                continue
            if hovertip_object.definition in hovertip_data.objects:
                if hovertip_data.object_state is not None and not hovertip_object.state_value_active(hovertip_data.object_state):
                    continue
                return (combo_id, combo_data)
        return (None, None)

