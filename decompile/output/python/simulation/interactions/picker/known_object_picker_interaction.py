# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from collections import namedtuple
from distributor.shared_messages import IconInfoData
from event_testing.resolver import InteractionResolver
from interactions import ParticipantType, ParticipantTypeSavedActor
from interactions.base.picker_interaction import ObjectPickerInteraction
from objects.game_object import GameObject
from singletons import DEFAULT
from sims4.localization import LocalizationHelperTuning
from sims4.tuning.tunable import TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, OptionalTunable
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import flexmethod
from ui.ui_dialog_picker import ObjectPickerRow
from world.region import Region
import build_buy
import enum
import event_testing
import services
import sims4.log
import tag
logger = sims4.log.Logger('KnownObjectPickerInteraction', default_owner='mmikolajczyk')
_ObjectData = namedtuple('ObjectData', ('zone_id', 'object_id', 'guid', 'name', 'description', 'travel_destination_zone_id'))

class KnowledgeType(enum.Int):
    KNOWN = 0
    UNKNOWN = 1
    ALL = 2

class KnownObjectPickerInteraction(ObjectPickerInteraction):

    class _ZoneVariant(HasTunableSingletonFactory, AutoFactoryInit):

        @flexmethod
        def _objects_by_type_gen(cls, inst, all_object_data, known_objects_ids, knowledge_type):
            for data in all_object_data:
                if knowledge_type == KnowledgeType.ALL:
                    yield data
                elif not knowledge_type == KnowledgeType.KNOWN and data.object_id in known_objects_ids:
                    yield data
                elif knowledge_type == KnowledgeType.UNKNOWN and data.object_id not in known_objects_ids:
                    yield data

    class _InZoneVariant(_ZoneVariant):

        @flexmethod
        def _get_objects_gen(cls, inst, target, context, all_object_data, known_objects_ids, knowledge_type, **kwargs):
            current_zone_id = services.current_zone_id()
            for data in cls._objects_by_type_gen(all_object_data, known_objects_ids, knowledge_type):
                object_zone_id = data.travel_destination_zone_id if data.travel_destination_zone_id != 0 else data.zone_id
                if object_zone_id == current_zone_id:
                    yield data

    class _OutOfZoneVariant(_ZoneVariant):

        @flexmethod
        def _get_objects_gen(cls, inst, target, context, all_object_data, known_objects_ids, knowledge_type, **kwargs):
            current_zone_id = services.current_zone_id()
            for data in cls._objects_by_type_gen(all_object_data, known_objects_ids, knowledge_type):
                if data.zone_id != current_zone_id and data.travel_destination_zone_id != current_zone_id:
                    yield data

    class _AnywhereVariant(_ZoneVariant):

        @flexmethod
        def _get_objects_gen(cls, inst, target, context, all_object_data, known_objects_ids, knowledge_type, **kwargs):
            for data in cls._objects_by_type_gen(all_object_data, known_objects_ids, knowledge_type):
                yield data

    INSTANCE_TUNABLES = {'variant': TunableVariant(description="""
            Location from where the objects will be shown.
            """, in_zone=_InZoneVariant.TunableFactory(), out_of_zone=_OutOfZoneVariant.TunableFactory(), anywhere=_AnywhereVariant.TunableFactory(), default='anywhere', tuning_group=GroupNames.PICKERTUNING), 'knowledge_tag': TunableEnumEntry(description="""
            The tag for the knowledge type eg. secret_passageways.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True, tuning_group=GroupNames.PICKERTUNING), 'out_of_zone_icon': sims4.tuning.tunable.TunableResourceKey(None, resource_types=sims4.resources.CompoundTypes.IMAGE, description="""
            The icon to be displayed to the right of object outside of the current zone.
            """, export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.PICKERTUNING), 'participant_to_save_on_selection': TunableEnumEntry(description="""
            The participant that will be saved as the saved_participant specified.
            """, tunable_type=ParticipantType, default=ParticipantType.PickedItemId, tuning_group=GroupNames.PICKERTUNING), 'saved_participant_slot': TunableEnumEntry(description="""
            The saved participant slot that participant will be saved as.
            """, tunable_type=ParticipantTypeSavedActor, default=ParticipantTypeSavedActor.SavedActor1, tuning_group=GroupNames.PICKERTUNING), 'additional_tests': OptionalTunable(description="""
            Additional tests to further trim Objects selected to show up in the picker.
            """, tunable=event_testing.tests.TunableTestSetWithTooltip(tuning_group=GroupNames.TESTS), tuning_group=GroupNames.PICKERTUNING), 'knowledge_type': TunableEnumEntry(description="""
            The type of knowledge to filter objects by.
            KNOWN - Only known objects will be shown.
            UNKNOWN - Only unknown objects will be shown.
            ALL - All objects will be shown.
            """, tunable_type=KnowledgeType, default=KnowledgeType.KNOWN, tuning_group=GroupNames.PICKERTUNING)}

    @classmethod
    def has_valid_choice(cls, target, context, **kwargs):
        return any(cls.picker_rows_gen(target, context, **kwargs))

    @flexmethod
    def get_object_data_gen(cls, inst, target, context, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        object_relationship_service = services.get_global_sim_object_relationship_service()
        if object_relationship_service is None:
            return
        all_cached_object_data = [_ObjectData(data[0], data[1], data[2], data[3], data[4], data[5]) for data in build_buy.get_zones_cached_objects(cls.knowledge_tag)]
        known_objects_ids = object_relationship_service.get_objects_by_sim(context.sim.sim_id, cls.knowledge_tag)
        for data in inst_or_cls.variant._get_objects_gen(target, context, all_cached_object_data, known_objects_ids, cls.knowledge_type, **kwargs):
            yield data

    @flexmethod
    def picker_rows_gen(cls, inst, target, context, **kwargs):
        inst_or_cls = inst if inst is not None else cls
        object_manager = services.object_manager()
        interaction_parameters = {}
        resolver = InteractionResolver(cls, inst, target=target, context=context, **interaction_parameters)
        for data in cls.get_object_data_gen(target, context, **kwargs):
            obj = object_manager.get(data.object_id)
            interaction_parameters['picked_item_ids'] = {data.object_id}
            resolver.interaction_parameters = interaction_parameters
            if not not obj is not None and not (not not inst_or_cls.additional_tests is not None and not inst_or_cls.additional_tests.run_tests(resolver)):
                continue
            row = inst_or_cls.create_row(data, context=context, target=target, is_selected=False)
            yield row

    @flexmethod
    def _get_objects_gen(cls, inst, target, context, **kwargs):
        for data in cls.get_object_data_gen(target, context, **kwargs):
            yield data.object_id

    @flexmethod
    def create_row(cls, inst, row_obj_data, context=DEFAULT, target=DEFAULT, is_selected=False):
        persistence_service = services.get_persistence_service()
        zone_id = row_obj_data.travel_destination_zone_id if row_obj_data.travel_destination_zone_id != 0 else row_obj_data.zone_id
        zone_data = persistence_service.get_zone_proto_buff(zone_id)
        neighborhood = persistence_service.get_neighborhood_proto_buff(zone_data.neighborhood_id)
        region_instance = Region.REGION_DESCRIPTION_TUNING_MAP.get(neighborhood.region_id)
        icon = sims4.resources.get_protobuff_for_key(region_instance.region_icon)
        same_zone = context.sim.zone_id == zone_id
        object_manager = services.object_manager()
        obj = object_manager.get(row_obj_data.object_id) if object_manager is not None else None
        obj_def = services.definition_manager().get(row_obj_data.guid)
        if obj is not None:
            object_name = LocalizationHelperTuning.get_object_name(obj)
        elif row_obj_data.name is not None:
            object_name = LocalizationHelperTuning.get_raw_text(row_obj_data.name)
        else:
            definition = services.definition_manager().get(obj_def.id)
            object_name = LocalizationHelperTuning.get_object_name(definition)
        row = ObjectPickerRow(object_id=row_obj_data.object_id, name=object_name, row_description=LocalizationHelperTuning.get_raw_text(neighborhood.name), icon_info=IconInfoData(icon_resource=icon), def_id=obj_def.id, rarity_text=LocalizationHelperTuning.get_raw_text(zone_data.name), tag=obj if obj is not None else [zone_id, row_obj_data.object_id], is_selected=False, status_icons=[] if same_zone else [IconInfoData(icon_resource=cls.out_of_zone_icon)])
        if cls.cell_enabled_tests is not None:
            interaction_parameters = {}
            interaction_parameters['picked_item_ids'] = {row_obj_data.object_id}
            resolver = InteractionResolver(cls, inst, target=target, context=context, **interaction_parameters)
            result = cls.cell_enabled_tests.run_tests(resolver)
            if not result:
                row.is_enable = False
                if result.tooltip is not None:
                    row.row_tooltip = result.tooltip
        return row

    def _on_picker_selected(self, dialog):
        if dialog.accepted:
            tag_obj = dialog.get_single_result_tag()
            if isinstance(tag_obj, GameObject):
                self.interaction_parameters['picked_item_ids'] = {tag_obj.id}
            else:
                self.interaction_parameters['picked_item_ids'] = {tag_obj[1]}
            participant = self.get_participant(self.participant_to_save_on_selection)
            for (index, flag) in enumerate(list(ParticipantTypeSavedActor)):
                if self.saved_participant_slot == flag:
                    break
            self.set_saved_participant(index, participant)
            if isinstance(tag_obj, GameObject):
                super()._on_picker_selected(dialog)
            else:
                self._push_continuation(self.target)
                self._send_telemetry(self.target, 1)

