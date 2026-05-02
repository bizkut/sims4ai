# Decompiled with unpyc3
from __future__ import annotations
import services
import sims4.log
from collections import defaultdict
from distributor.rollback import ProtocolBufferRollback
from event_testing.resolver import SingleSimResolver
from event_testing.weighted_objectives import WeightedObjectives
from objects.object_state_utils import ObjectStateHelper
from sims4 import random
from sims4.tuning.tunable import AutoFactoryInit, Tunable, HasTunableFactory, TunableMapping, TunableList, OptionalTunable, TunableLotDescription, TunableReference
from situations.situation import Situation
from situations.situation_guest_list import SituationGuestList
from world import get_lot_id_from_instance_id
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from event_testing.objective_tuning import Objective
    from sims.sim_info import SimInfo
logger = sims4.log.Logger('MissionObjectiveData', default_owner='trevor')

class MissionObjectiveData(HasTunableFactory, AutoFactoryInit):
    MISSION_OBJECTIVE_INVALID = 0
    MISSION_OBJECTIVE_NOT_ACTIVE = 1
    MISSION_OBJECTIVE_ACTIVE = 2
    MISSION_OBJECTIVE_COMPLETE = 3
    FACTORY_TUNABLES = {'weighted_objectives': WeightedObjectives(description="""
            A list of tested, weighted objectives. A set of tests are run against 
            the active Sim. If the tests pass, this objective and the weight are 
            added to a list for randomization. Only one Objective is selected.
            """), 'completes_mission': Tunable(description="""
            If checked, completion of this Objective will also complete the
            Mission.
            """, tunable_type=bool, default=False), 'requires_previous_objective_complete': Tunable(description="""
            If checked, this objective can only be completed if the previous
            objective in the Mission has been completed.
            """, tunable_type=bool, default=False), 'pick_objective_when_activated': Tunable(description="""
            If checked, the objective will be picked only once we can actually
            activate it. Otherwise, the objective will be picked when the mission
            itself is set up.
            Enable this if you need to test for data that comes from previous
            objectives.
            """, tunable_type=bool, default=False), 'object_state_changes_on_active': OptionalTunable(description="""
            If enabled, allows setting the tuned state on all matching objects
            when this objective is active and able to be completed.
            """, tunable=ObjectStateHelper.TunableFactory(description="""
                The objects and states to set on them.
                """)), 'object_state_changes_on_complete': OptionalTunable(description="""
            If enabled, allows setting the tuned state on all matching objects
            when this objective is complete.
            """, tunable=ObjectStateHelper.TunableFactory(description="""
                The objects and states to set on them.
                """)), 'lot_specific_situations': TunableMapping(description="""
            A mapping of Lots to Situations that should start when this 
            Objective is active and the Sim has loaded into the Zone for the
            tuned Lot.
            """, key_name='Lot Description', value_name='Situations', key_type=TunableLotDescription(description="""
                The lot this situation should start in.
                """), value_type=TunableList(description="""
                The list of Situations to start when the Sim has loaded into the
                Zone for the tuned Lot Description.
                """, tunable=TunableReference(description="""
                    A Situation to start.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION)))), 'completion_loot': TunableList(description="""
            A list of loot operations to apply when the objective is complete.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))}

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self._objectives_to_ignore_when_picking = ()
        self._selected_objective = None
        self._state = self.MISSION_OBJECTIVE_INVALID
        self._created_situations = defaultdict(list)

    @property
    def selected_objective(self):
        return self._selected_objective

    @property
    def is_active(self):
        return self._state == self.MISSION_OBJECTIVE_ACTIVE

    @property
    def is_complete(self):
        return self._state == self.MISSION_OBJECTIVE_COMPLETE

    @property
    def is_valid(self):
        return not self.is_invalid

    @property
    def is_invalid(self):
        return self._state == self.MISSION_OBJECTIVE_INVALID

    def initialize_mission_objective(self, sim_info:'SimInfo', objectives_to_ignore:'Tuple[Objective, ...]'=()) -> 'None':
        self._objectives_to_ignore_when_picking = objectives_to_ignore
        self._state = self.MISSION_OBJECTIVE_NOT_ACTIVE
        if self.pick_objective_when_activated:
            self._selected_objective = None
            for weighted_objective in self.weighted_objectives:
                if weighted_objective.objective in self._objectives_to_ignore_when_picking:
                    continue
                self._selected_objective = weighted_objective.objective
                break
        else:
            self._selected_objective = self._pick_objective(sim_info)
        if self._selected_objective is None:
            self._state = self.MISSION_OBJECTIVE_INVALID
            return
        if not self.requires_previous_objective_complete:
            self.activate_mission_objective(sim_info)

    def _pick_objective(self, sim_info:'SimInfo') -> 'Objective':
        resolver = SingleSimResolver(sim_info)
        potential_objectives = []
        for weighted_objective in self.weighted_objectives:
            if weighted_objective.objective in self._objectives_to_ignore_when_picking:
                continue
            if weighted_objective.tests.run_tests(resolver):
                potential_objectives.append((weighted_objective.weight, weighted_objective.objective))
        return random.weighted_random_item(potential_objectives)

    def activate_mission_objective(self, sim_info:'SimInfo') -> 'None':
        if self.pick_objective_when_activated:
            self._selected_objective = self._pick_objective(sim_info)
        if self._selected_objective is None:
            self._state = self.MISSION_OBJECTIVE_INVALID
            return
        self._state = self.MISSION_OBJECTIVE_ACTIVE
        self._activate_object_states(sim_info)
        self._start_situations()

    def _activate_object_states(self, sim_info):
        if self._state != self.MISSION_OBJECTIVE_ACTIVE:
            return
        if self.object_state_changes_on_active:
            self.object_state_changes_on_active.execute_helper(sim_info)

    def _start_situations(self):
        if self._state != self.MISSION_OBJECTIVE_ACTIVE:
            return
        situation_manager = services.get_zone_situation_manager()
        for (lot_desc, situations) in self.lot_specific_situations.items():
            lot_id = get_lot_id_from_instance_id(lot_desc)
            zone_id = services.get_persistence_service().resolve_lot_id_into_zone_id(lot_id, ignore_neighborhood_id=True)
            if zone_id == services.current_zone_id() and zone_id not in self._created_situations:
                for situation in situations:
                    situation_id = situation_manager.create_situation(situation, creation_source=str(self._selected_objective), guest_list=SituationGuestList(invite_only=True), user_facing=False)
                    if situation_id is not None:
                        self._created_situations[zone_id].append(situation_id)

    def complete_mission_objective(self, sim_info):
        resolver = SingleSimResolver(sim_info)
        for loot_action in self.completion_loot:
            loot_action.apply_to_resolver(resolver)
        self._selected_objective.apply_completion_loot(sim_info)
        if self.object_state_changes_on_complete:
            self.object_state_changes_on_complete.execute_helper(sim_info)
        self._state = self.MISSION_OBJECTIVE_COMPLETE

    def on_zone_load(self, sim_info):
        self._start_situations()
        self._activate_object_states(sim_info)

    def save(self, proto_data):
        proto_data.state = self._state
        proto_data.objective_id = 0 if self.is_invalid else self.selected_objective.guid64
        proto_data.ClearField('created_situations')
        if self._created_situations:
            for (zone_id, situation_ids) in self._created_situations.items():
                with ProtocolBufferRollback(proto_data.created_situations) as created_situation_data:
                    created_situation_data.zone_id = zone_id
                    created_situation_data.situation_ids.extend(situation_ids)

    def load(self, proto_data):
        objective = services.get_instance_manager(sims4.resources.Types.OBJECTIVE).get(proto_data.objective_id)
        if objective is None:
            self._state = self.MISSION_OBJECTIVE_INVALID
            return
        self._selected_objective = objective
        self._state = proto_data.state
        self._created_situations = defaultdict(list)
        for created_situation_data in proto_data.created_situations:
            self._created_situations[created_situation_data.zone_id].extend(created_situation_data.situation_ids)

