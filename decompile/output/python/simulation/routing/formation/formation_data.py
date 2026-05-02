# Decompiled with unpyc3
from distributor.rollback import ProtocolBufferRollback
from event_testing.resolver import DoubleObjectResolver
from event_testing.test_events import TestEvent
from event_testing.tests import TunableTestSet
from interactions.context import InteractionContext, QueueInsertStrategy
from interactions.priority import Priority
from objects.components.types import IDLE_COMPONENT
from routing.formation.formation_behavior import RoutingFormationBehavior
from routing.formation.formation_liability import RoutingFormationLiability
from routing.formation.formation_type_follow import FormationTypeFollow
from routing.formation.formation_type_paired import FormationTypePaired, FormationTypePairedHorse
from routing.route_enums import RoutingStageEvent
from routing.walkstyle.walkstyle_request import WalkStyleRequest
from routing.walkstyle.walkstyle_tuning import TunableWalkstyle
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, TunableMapping, Tunable, TunableVariant, TunableList, HasTunableSingletonFactory, AutoFactoryInit, OptionalTunable, TunableTuple, TunableSet
from sims4.utils import classproperty
from snippets import define_snippet, ROUTING_FORMATION_LIST
from tunable_utils.tunable_white_black_list import TunableWhiteBlackList
import services
import sims4.log
import snippets
logger = sims4.log.Logger('RoutingFormations', default_owner='rmccord')

class RoutingFormation(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'formation_behavior': RoutingFormationBehavior.TunableFactory(), 'formation_routing_type': TunableVariant(description="""
            The purpose of the routing formation which governs how the slave
            behaves on routes.
            """, follow=FormationTypeFollow.TunableFactory(), paired=FormationTypePaired.TunableFactory(), paired_horse=FormationTypePairedHorse.TunableFactory(), default='follow'), 'formation_compatibility': TunableWhiteBlackList(description="""
            This routing formation is able to coexist with any other formation
            listed here. For example, \"Walk Dog\" on the right side of a Sim is
            compatible with \"Walk Dog\" on their left side (and vice-versa).
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('RoutingFormation',), pack_safe=True)), 'formation_tests': TunableTestSet(description="""
            A test set to determine whether or not the master and slave can be
            in a formation together.
            
            Master: Participant Actor
            Slave: Participant Slave
            """), 'walkstyle_mapping': TunableMapping(description="""
            Mapping of Master walkstyles to Slave walkstyles. This is how we
            ensure that slaves use a walkstyle to keep pace with their masters.
            
            Note you do not need to worry about combo replacement walkstyles
            like GhostRun or GhostWalk. We get the first non-combo from the
            master and apply the walkstyle to get any combos from the slave.
            """, key_type=TunableWalkstyle(description="""
                The walkstyle that the master must be in to apply the value
                walkstyle to the slave.
                """, pack_safe=True), value_type=WalkStyleRequest.TunableFactory(), key_name='Master Walkstyle', value_name='Slave Walkstyle Request'), 'follower_affordance_on_leader_walkstyle': TunableList(description="""
            Push specific affordance on follower when the leader is using a walkstyle
            """, tunable=TunableTuple(affordance=TunableReference(services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), walkstyles=TunableList(description="""
                    The exhaustive list of leader walkstyles that will trigger the interaction on the follower
                    """, tunable=TunableWalkstyle(pack_safe=True)))), 'should_increase_master_agent_radius': Tunable(description="""
            If enabled, we combine the slave's agent radius with the master's.
            """, tunable_type=bool, default=True), 'allow_slave_to_teleport_with_master': Tunable(description="""
            If enabled, when the master teleports using a teleport style, the 
            slave will also be teleported nearby.  If this is false, the master
            cannot use teleport styles at all while they have a routing slave
            using this data.
            """, tunable_type=bool, default=False), 'require_interaction_compatibility': Tunable(description="""
            If enabled, an interaction will always require compatibility with 
            the owning interaction to run while the master is routing, even if
            the owning interaction is no longer in the sims SI_State.
            """, tunable_type=bool, default=True), 'affordances_pause_slave_routing': OptionalTunable(description="""
            Master sim queued/running these affordances on the slave will temporarily pause slave routing.
            
            One use case is we can tune Droids social interactions here so when Sims have a Droid following them,
            they can run these social interactions without triggering Droid's routing, otherwise the Droid will
            constantly route to the back of the master and the master Sim can never social with them. 
            """, tunable=TunableTuple(affordances=TunableSet(tunable=TunableReference(services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)), affordance_lists=TunableSet(tunable=snippets.TunableAffordanceListReference())))}

    def __init__(self, master, slave, *args, interaction=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._master = master
        self._slave = slave
        self._interaction = interaction
        self._routing_type = self.formation_routing_type(self._master, self._slave, self.formation_type)
        self._formation_behavior = self.formation_behavior(master, slave)
        self._all_affordances_pause_slave_routing = None
        self._leader_walkstyle = None
        if interaction is not None:
            formation_liability = RoutingFormationLiability(self)
            interaction.add_liability(formation_liability.LIABILITY_TOKEN, formation_liability)
            master.routing_component.add_routing_slave(self)
        else:
            logger.callstack('Routing Formation created without an interaction, this should not happen. Slave: {} Master: {} Formation: {}', slave, master, self)
            self.release_formation_data()

    @classmethod
    def test_formation(cls, master, slave):
        resolver = DoubleObjectResolver(master, slave)
        return cls.formation_tests.run_tests(resolver)

    @classproperty
    def formation_type(cls):
        return cls

    @property
    def routing_type(self):
        return self._routing_type

    @property
    def interaction(self):
        return self._interaction

    @property
    def required_interaction(self):
        if self.require_interaction_compatibility and self.master is not None and self.master.routing_component.is_moving:
            return self._interaction

    @property
    def master(self):
        return self._master

    @property
    def slave(self):
        return self._slave

    @classproperty
    def max_slave_count(cls):
        return cls.formation_routing_type.factory.get_max_slave_count(cls.formation_routing_type)

    @property
    def offset(self):
        return self._routing_type.offset

    @property
    def route_length_minimum(self):
        return self._routing_type.route_length_minimum

    @property
    def all_affordances_pause_slave_routing(self):
        if self._all_affordances_pause_slave_routing is None:
            if self.affordances_pause_slave_routing:
                self._all_affordances_pause_slave_routing = set([affordance for affordance in self.affordances_pause_slave_routing.affordances])
                for affordance_list in self.affordances_pause_slave_routing.affordance_lists:
                    self._all_affordances_pause_slave_routing.update([affordance for affordance in affordance_list])
            else:
                self._all_affordances_pause_slave_routing = set()
        return self._all_affordances_pause_slave_routing

    def on_add(self):
        self.master.register_routing_stage_event(RoutingStageEvent.ROUTE_START, self._on_master_route_start)
        self.master.register_routing_stage_event(RoutingStageEvent.ROUTE_END, self._on_master_route_end)
        self._formation_behavior.on_add()
        services.get_event_manager().process_event(TestEvent.RoutingFormationStarted, slave=self.slave, master=self.master)

    def on_release(self):
        self._routing_type.on_release(self.interaction.sim)
        self._formation_behavior.on_release()
        self.master.unregister_routing_stage_event(RoutingStageEvent.ROUTE_START, self._on_master_route_start)
        self.master.unregister_routing_stage_event(RoutingStageEvent.ROUTE_END, self._on_master_route_end)

    def attachment_info_gen(self):
        yield from self._routing_type.attachment_info_gen()

    def _on_master_route_start(self, *_, **__):
        self._routing_type.on_master_route_start()

    def _on_master_route_end(self, *_, **__):
        self._routing_type.on_master_route_end()
        slave_idle_component = self.slave.get_component(IDLE_COMPONENT)
        if slave_idle_component is not None:
            slave_idle_component.reapply_idle_state()

    def get_routing_slave_constraint(self):
        return self._routing_type.get_routing_slave_constraint()

    def get_walkstyle_override(self):
        walkstyle_request = self.walkstyle_mapping.get(self.master.get_walkstyle())
        slaved_walkstyle = self._slave.get_walkstyle()
        if walkstyle_request is not None:
            with self._slave.routing_component.temporary_walkstyle_request(walkstyle_request):
                slaved_walkstyle = self._slave.get_walkstyle()
        return slaved_walkstyle

    def find_good_location_for_slave(self, master_location):
        return self._routing_type.find_good_location_for_slave(master_location)

    def add_routing_slave_to_pb(self, route_pb, path=None):
        slave_pb = route_pb.slaves.add()
        slave_pb.id = self._slave.id
        slave_pb.type = self._routing_type.slave_attachment_type
        walkstyle_override_msg = slave_pb.walkstyle_overrides.add()
        walkstyle_override_msg.from_walkstyle = 0
        walkstyle_override_msg.to_walkstyle = self.get_walkstyle_override()
        for (from_walkstyle, to_walkstyle_request) in self.walkstyle_mapping.items():
            walkstyle_override_msg = slave_pb.walkstyle_overrides.add()
            walkstyle_override_msg.from_walkstyle = from_walkstyle
            with self._slave.routing_component.temporary_walkstyle_request(to_walkstyle_request):
                walkstyle_override_msg.to_walkstyle = self._slave.get_walkstyle()
        for attachment_node in self.attachment_info_gen():
            with ProtocolBufferRollback(slave_pb.offset) as attachment_pb:
                attachment_node.populate_attachment_pb(attachment_pb)
        self._routing_type.build_routing_slave_pb(slave_pb, path=path)
        return (self._slave, slave_pb)

    def release_formation_data(self):
        self._routing_type.on_release(self.interaction.sim)
        if self._master.routing_component is not None:
            self._master.routing_component.clear_slave(self._slave)

    def should_slave_for_path(self, path):
        return self._routing_type.should_slave_for_path(path)

    def has_affordance_pause_slave_routing(self):
        if self.all_affordances_pause_slave_routing:
            for interaction in self.master.running_interactions_with_target_gen(self.slave):
                if interaction.affordance in self.all_affordances_pause_slave_routing:
                    return True
        return False

    def update_slave_position(self, master_transform, master_orientation, routing_surface, distribute=True, path=None, canceled=False):
        self._routing_type.update_slave_position(master_transform, master_orientation, routing_surface, distribute=distribute, path=path, canceled=canceled)

    def set_formation_offset_index(self, index):
        self._routing_type.set_formation_offset_index(index)

    def on_leader_using_specific_walkstyle(self) -> bool:
        if self.follower_affordance_on_leader_walkstyle is None:
            return False
        leader_walkstyle = self.master.get_walkstyle()
        if self.master.routing_component is not None:
            leader_walkstyle = self.master.routing_component.get_walkstyle_for_current_path()
        walkstyle_change = False
        if self._leader_walkstyle != leader_walkstyle:
            self._leader_walkstyle = leader_walkstyle
            walkstyle_change = True
        for affordance_from_walkstyles in self.follower_affordance_on_leader_walkstyle:
            if leader_walkstyle in affordance_from_walkstyles.walkstyles:
                if walkstyle_change:
                    context = InteractionContext(self.slave, InteractionContext.SOURCE_SCRIPT, Priority.High, insert_strategy=QueueInsertStrategy.NEXT)
                    self.slave.push_super_affordance(affordance_from_walkstyles.affordance, self.slave, context)
                return True
        return False

class RoutingFormationList(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'formations': TunableList(description="""
            A list of routing formations. One will be chosen based on the number of members of the group.
            It will use the closest match based on the number of offsets in the formation.
            Note that you will generally always want to use the 'follow' formation type here.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('RoutingFormation',)), minlength=1)}

    def choose_formation_based_on_group_size(self, desired_size):
        closest_formation = None
        closest_size_delta = None
        for formation in self.formations:
            formation_size = formation.max_slave_count
            if formation_size == desired_size:
                return formation
            size_delta = formation_size - desired_size
            if size_delta >= 0 and (closest_size_delta is None or size_delta < closest_size_delta):
                closest_formation = formation
                closest_size_delta = size_delta
        return closest_formation

(TunableRoutingFormationListReference, TunableRoutingFormationListSnippet) = define_snippet(ROUTING_FORMATION_LIST, RoutingFormationList.TunableFactory())
