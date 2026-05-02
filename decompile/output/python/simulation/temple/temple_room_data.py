# Decompiled with unpyc3
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableMapping, TunableReference, TunableSet
from snippets import define_snippet
import services
import sims4.resources

class TempleRoomData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'gate': TunableSet(description="""
            A set of states in which the gate in this room can potentially
            start.
            """, tunable=TunableReference(description="""
                A potential starting state for the gate in this room.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))), 'traps': TunableMapping(description="""
            A mapping of trap objects to the interactions that can be used in
            the pool potential of \"trigger\" interaction. A trap object will be
            chosen at random from this mapping and placed at each placeholder
            trap in this room. Once all trap objects have been chosen and placed
            for a room, all of the mapped interactions will be collected and one
            random interaction will be chosen as the \"trigger\" interaction.
            """, key_name='Trap', key_type=TunableReference(description="""
                A reference to the trap object.
                """, manager=services.definition_manager()), value_name='Potential Trigger Interactions', value_type=TunableSet(description="""
                A set of interactions that, if successfully completed on the
                chosen trap object, will trigger the loot for the gate in this
                room.
                """, tunable=TunableReference(description="""
                    One of the potential trigger interactions. This interaction
                    also needs to be tuned on the object chosen for this trap.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',))))}

(TunableTempleRoomData, _) = define_snippet('TempleRoomData', TempleRoomData.TunableFactory())
