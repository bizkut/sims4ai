# Decompiled with unpyc3
import services
import sims4
from drama_scheduler.drama_node_types import DramaNodeType
from interactions import ParticipantType
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.loot import LootOperationList
from sims4.tuning.tunable import TunableList, OptionalTunable, TunableReference, TunableTuple, TunableEnumEntry
from tunable_utils.tunable_object_generator import TunableObjectGeneratorVariant

class LootElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'loot_list': TunableList(description="""
            A list of loot operations. This includes Loot Actions and Random Weighted Loots.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True)), 'object_override': OptionalTunable(description="""
            If disabled, this loot is executed once, and all participants tuned
            in the various actions are retrieved from the owning interaction.
            
            If enabled, this loot is executed once for each of the generated
            objects. The Object participant corresponds to this object. All
            other participants (e.g. Actor) are retrieved from the owning
            interaction.
            """, tunable=TunableObjectGeneratorVariant(participant_default=ParticipantType.ObjectChildren)), 'picked_zone_for_multi_unit_event_tuning': OptionalTunable(description="""
            If enabled, find the unit_zone_id of the tenant with the desired active Multi
            Unit (APM) event.  This will be sent to the InteractionResolver as the 
            PickedZoneId participant in order to apply the loot.
            """, tunable=TunableTuple(event_target=TunableEnumEntry(description="""
                    The target of the interaction whose business unit will be used to  
                    look up active APM events.  For Property Owner event interactions, 
                    this should be set to either ActorTenantHouseholds or CurrentZoneId.
                    """, tunable_type=ParticipantType, default=ParticipantType.ActorTenantHouseholds), event_drama_node=TunableReference(description="""
                    The desired Multi Unit Event drama node.
                    """, manager=services.get_instance_manager(sims4.resources.Types.DRAMA_NODE), class_restrictions=('MultiUnitEventDramaNode',), pack_safe=True)))}

    def _do_behavior(self, *args, **kwargs):
        interaction_parameters = {}
        if self.picked_zone_for_multi_unit_event_tuning:
            picked_zone_id = self._get_multi_unit_picked_zone_id()
            if picked_zone_id is not None:
                interaction_parameters['picked_zone_id'] = {picked_zone_id}
        if self.object_override is None:
            resolver = self.interaction.get_resolver(**interaction_parameters)
            loots = (LootOperationList(resolver, self.loot_list),)
        else:
            loots = []
            for obj in self.object_override.get_objects(self.interaction):
                resolver = self.interaction.get_resolver(target=obj, **interaction_parameters)
                loots.append(LootOperationList(resolver, self.loot_list))
        for loot in loots:
            loot.apply_operations()

    def _get_multi_unit_picked_zone_id(self) -> int:
        unit_zone_ids = []
        if self.picked_zone_for_multi_unit_event_tuning.event_target == ParticipantType.ActorTenantHouseholds:
            tenant_hh_ids = services.get_multi_unit_ownership_service().get_tenants_household_ids(services.active_household_id())
            for household_id in tenant_hh_ids:
                household = services.household_manager().get(household_id)
                if household is not None:
                    unit_zone_ids.append(household.home_zone_id)
        elif self.picked_zone_for_multi_unit_event_tuning.event_target == ParticipantType.CurrentZoneId:
            unit_zone_ids = [services.current_zone_id()]
        for node in services.drama_scheduler_service().get_scheduled_nodes_by_drama_node_type(DramaNodeType.MULTI_UNIT_EVENT):
            if node.guid64 == self.picked_zone_for_multi_unit_event_tuning.event_drama_node.guid64 and node.get_unit_zone_id() in unit_zone_ids:
                return node.get_unit_zone_id()

