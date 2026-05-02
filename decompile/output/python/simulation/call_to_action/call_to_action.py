# Decompiled with unpyc3
from distributor.ops import SetCallToAction, SetCallToActionLot
from distributor.system import Distributor
from event_testing.resolver import DoubleSimResolver
from event_testing.test_variants import TunableSituationJobTest
from filters.tunable import TunableSimFilter
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableRange, TunableColor, Tunable, TunableList, OptionalTunable, TunableTuple, TunableEnumEntry, TunableReference, TunableThreshold, TunablePackSafeReference
from interactions import ParticipantType
import relationships.relationship_tests
import enum
import services
import sims4.log
import sims.sim_info_tests
import tag
from vfx import TunablePlayEffectVariant
from world.street import get_street_instance_from_zone_id, get_zone_ids_from_street
import build_buy
logger = sims4.log.Logger('call_to_action', default_owner='nabaker')

class TunableCallToActionTestVariant(sims4.tuning.tunable.TunableVariant):

    def __init__(self, description='A tunable test support for choosing sims to be highlighted', **kwargs):
        super().__init__(has_buff=sims.sim_info_tests.BuffTest.TunableFactory(), has_job=TunableSituationJobTest(locked_args={'participant': ParticipantType.Actor}), relationship=relationships.relationship_tests.TunableRelationshipTest(locked_args={'subject': ParticipantType.Actor, 'target_sim': ParticipantType.TargetSim}), description=description, **kwargs)

class CallToActionActorType(enum.Int):
    ACTIVE_SIM = 0
    SCENARIO_SIM = 1

class CallToAction(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.CALL_TO_ACTION)):
    INSTANCE_TUNABLES = {'_color': TunableColor(description="""
            The color of the call to action.
            """), '_pulse_frequency': TunableRange(description="""
            The frequency at which the highlight pulses.
            """, tunable_type=float, default=1.0, minimum=0.1), '_thickness': TunableRange(description="""
            The thickness of the highlight.
            """, tunable_type=float, default=0.002, minimum=0.001, maximum=0.005), '_tags': tag.TunableTags(description="""
            The set of tags that are used to determine which objects to highlight.
            """), '_desired_state_threshold': OptionalTunable(TunableThreshold(description="""
             Optional additional state threshold filter for objects that already pass the tag filter.""", value=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))), '_on_active_lot': Tunable(description="""
            Whether or not objects on active lot should be highlighted.
            """, tunable_type=bool, default=True), '_on_open_street': Tunable(description="""
            Whether or not objects on open street should be highlighted.
            """, tunable_type=bool, default=True), '_target_neighbor_lots': Tunable(description="""
            Whether or not neighboring lots would be the target instead of objects or sims.
            """, tunable_type=bool, default=False), '_tutorial_text': OptionalTunable(description="""
            Text for a tutorial call to action.  If this is enabled, the
            CTA will be a tutorial CTA with the specified text.
            """, tunable=TunableLocalizedString()), '_sim_filter': OptionalTunable(description="""
            Filter to select one or more sims to recieve the CTA.
            """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))), '_sim_tests': TunableList(description="""
            Tests used to determine which sims to allow in the call to action.
            """, tunable=TunableTuple(description="""
                A combination of a test and information to choose a sim as the test target.
                """, test=TunableCallToActionTestVariant(), target_type=TunableEnumEntry(description="""
                    How to determine which sim should be chosen as the target of this test.
                    """, tunable_type=CallToActionActorType, default=CallToActionActorType.ACTIVE_SIM), scenario_role=TunableReference(description="""
                    When set and Target Type is SCENARIO_SIM this will be the role used to determine
                    what sim to target for the test.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True))), '_max_highlighted_objects': TunableRange(description="""
            The maximum number of objects that will be highlighted by this call to action.
            0 means no limit.
            """, tunable_type=int, minimum=0, default=0), 'highlighted_object_vfx': OptionalTunable(description="""
            If enabled, we will play an effect on the objects highlighted by this call to action.
            """, tunable=TunablePlayEffectVariant(description="""
                Effect to play on the objects when they are highlighted.
                """))}

    def __init__(self):
        super().__init__()
        self._owner = None
        self._sim_ids = []
        self._num_highlighted_objects = 0
        self._object_vfx_handlers = []
        self._zone_ids = []

    def get_sim_filter_gsi_name(self):
        return str(self)

    @property
    def owner(self):
        return self._owner

    def sim_passes_tests(self, sim_to_test):
        active_sim = services.client_manager().get_first_client().active_sim.sim_info
        scenario = None
        if active_sim.household and active_sim.household.scenario_tracker:
            scenario = active_sim.household.scenario_tracker.active_scenario
        for test_info in self._sim_tests:
            target_sim = active_sim
            if test_info.target_type == CallToActionActorType.SCENARIO_SIM:
                if scenario is None or test_info.scenario_role is None:
                    return False
                scenario_sims = frozenset(scenario.sim_infos_of_interest_gen([test_info.scenario_role]))
                if active_sim not in scenario_sims:
                    target_sim = next(iter(scenario_sims), None)
            if target_sim is None:
                return False
            if not DoubleSimResolver(sim_to_test, target_sim)(test_info.test):
                return False
        return True

    def reached_max_highlighted_objects(self):
        return self._max_highlighted_objects != 0 and self._num_highlighted_objects >= self._max_highlighted_objects

    def turn_on(self, owner):
        self._owner = owner
        if self._target_neighbor_lots:
            self._zone_ids = []
            active_household = services.active_household()
            if active_household is None:
                return
            street = get_street_instance_from_zone_id(active_household.home_zone_id)
            zone_ids = get_zone_ids_from_street(street)
            venue_manager = services.get_instance_manager(sims4.resources.Types.VENUE)
            if venue_manager is None:
                return
            for zone_id in zone_ids:
                if zone_id == active_household.home_zone_id:
                    continue
                venue_tuning = venue_manager.get(build_buy.get_current_venue(zone_id))
                if venue_tuning is None:
                    continue
                if venue_tuning.is_residential:
                    self._zone_ids.append(zone_id)
                    Distributor.instance().add_op_with_no_owner(SetCallToActionLot(zone_id, tutorial_text=self._tutorial_text))
                    self._num_highlighted_objects += 1
                    if self.reached_max_highlighted_objects():
                        return
        else:
            for script_object in services.object_manager().get_objects_with_tags_gen(*self._tags):
                if self._desired_state_threshold is not None:
                    desired_state = self._desired_state_threshold.value.state
                    if not script_object.has_state(desired_state):
                        continue
                    if self._desired_state_threshold.compare(script_object.get_state(desired_state)):
                        continue
                elif script_object.visible_to_client:
                    self._turn_on_object(script_object)
                    if self.reached_max_highlighted_objects():
                        return
            self._sim_ids = []
            if self._sim_filter is not None:
                constrained_sims = tuple(sim_info.sim_id for sim_info in services.sim_info_manager().instanced_sims_gen())
                active_sim = services.client_manager().get_first_client().active_sim.sim_info
                filter_result = services.sim_filter_service().submit_filter(sim_filter=self._sim_filter, callback=None, sim_constraints=constrained_sims, allow_yielding=False, requesting_sim_info=active_sim, gsi_source_fn=self.get_sim_filter_gsi_name)
                for result in filter_result:
                    if self.sim_passes_tests(result.sim_info):
                        self._sim_ids.append(result.sim_info.sim_id)
            elif self._sim_tests:
                for instanced_sim in services.sim_info_manager().instanced_sims_gen():
                    if self.sim_passes_tests(instanced_sim.sim_info):
                        self._sim_ids.append(instanced_sim.sim_id)
            if self._sim_ids:
                object_manager = services.object_manager()
                for sim_id in self._sim_ids:
                    sim = object_manager.get(sim_id)
                    self._turn_on_object(sim)
                    if self.reached_max_highlighted_objects():
                        return

    def turn_off(self):
        if self._owner is not None:
            self._owner.on_cta_ended(self.guid64)
        for script_object in services.object_manager().get_objects_with_tags_gen(*self._tags):
            Distributor.instance().add_op(script_object, SetCallToAction(0, 0, 0, None))
        object_manager = services.object_manager()
        for sim_id in self._sim_ids:
            sim = object_manager.get(sim_id)
            if sim is not None:
                Distributor.instance().add_op(sim, SetCallToAction(0, 0, 0))
        for zone_id in self._zone_ids:
            Distributor.instance().add_op_with_no_owner(SetCallToActionLot(zone_id, None))
        for object_vfx in self._object_vfx_handlers:
            object_vfx.stop()
        self._sim_ids = []
        self._num_highlighted_objects = 0
        self._object_vfx_handlers = []
        self._zone_ids = []

    def turn_on_object_on_create(self, script_object):
        if script_object.definition.has_build_buy_tag(*self._tags):
            script_object.register_on_location_changed(self._object_location_changed)
        elif script_object.is_sim and self._sim_filter is not None:
            active_sim = services.client_manager().get_first_client().active_sim.sim_info
            results = services.sim_filter_service().submit_filter(sim_filter=self._sim_filter, callback=None, sim_constraints=(script_object.sim_info.sim_id,), allow_yielding=False, requesting_sim_info=active_sim, gsi_source_fn=self.get_sim_filter_gsi_name)
            if results and self.sim_passes_tests(script_object.sim_info):
                script_object.register_on_location_changed(self._object_location_changed)
        elif script_object.is_sim and self._sim_tests and self.sim_passes_tests(script_object.sim_info):
            script_object.register_on_location_changed(self._object_location_changed)

    def _turn_on_object(self, script_object):
        if script_object.is_on_active_lot():
            if not self._on_active_lot:
                return
        elif not self._on_open_street:
            return
        Distributor.instance().add_op(script_object, SetCallToAction(self._color, self._pulse_frequency, self._thickness, tutorial_text=self._tutorial_text))
        if self.highlighted_object_vfx is not None:
            object_vfx = self.highlighted_object_vfx(script_object)
            object_vfx.start()
            self._object_vfx_handlers.append(object_vfx)
        self._num_highlighted_objects += 1

    def _object_location_changed(self, script_object, old_loc, new_loc):
        script_object.unregister_on_location_changed(self._object_location_changed)
        if script_object.is_sim:
            self._sim_ids.append(script_object.sim_info.sim_id)
        if self.reached_max_highlighted_objects():
            return
        self._turn_on_object(script_object)

    def turn_off_object_on_remove(self, script_object):
        if self._max_highlighted_objects == 0:
            return
        is_matching_object = False
        if script_object.definition.has_build_buy_tag(*self._tags):
            is_matching_object = True
        elif script_object.is_sim and script_object.sim_info.sim_id in self._sim_ids:
            is_matching_object = True
        if is_matching_object and self._num_highlighted_objects > 0:
            self._num_highlighted_objects -= 1
            if self._num_highlighted_objects == self._max_highlighted_objects - 1:
                self._num_highlighted_objects = 0
                self.turn_on(self._owner)

