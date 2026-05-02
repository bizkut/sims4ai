# Decompiled with unpyc3
from interactions.utils.loot_ops import LockDoor, UnlockDoor
from sims4.tuning.tunable import TunableMapping, TunableTuple, TunableHouseDescription, TunablePackSafeReference, TunablePackSafeLotDescription, TunableSet, TunableReference
from situations.situation_complex import TunableInteractionOfInterest
from tag import TunableTag
from temple.temple_room_data import TunableTempleRoomData
import services
import sims4.resources

class TempleTuning:
    TEMPLES = TunableMapping(description="""
        A Mapping of Temple Templates (house descriptions) and the data
        associated with each temple.
        """, key_name='Template House Description', key_type=TunableHouseDescription(pack_safe=True), value_name='Temple Data', value_type=TunableTuple(description="""
            The data associated with the mapped temple template.
            """, rooms=TunableMapping(description="""
                A mapping of room number to the room data. Room number 0 will be
                the entrance room to the temple, room 1 will be the first room
                that needs to be unlocked, and so on.
                """, key_name='Room Number', key_type=int, value_name='Room Data', value_type=TunableTempleRoomData(pack_safe=True)), enter_lot_loot=TunableSet(description="""
                Loot applied to Sims when they enter or spawn in to this Temple.
                
                NOTE: Exit Lot Loot is not guaranteed to be given. For example,
                if the Sim walks onto the lot, player switches to a different
                zone, then summons that Sim, that Sim will bypass getting the
                exit loot.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), exit_lot_loot=TunableSet(description="""
                Loot applied to Sims when they exit or spawn out of this Temple.
                
                NOTE: This loot is not guaranteed to be given after Enter Lot
                Loot. For example, if the Sim walks onto the lot, player
                switches to a different zone, then summons that Sim, that Sim
                will bypass getting the exit loot.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True))))
    GATE_TAG = TunableTag(description="""
        The tag used to find the gate objects inside Temples.
        """, filter_prefixes=('func_temple',))
    TRAP_TAG = TunableTag(description="""
        The tag used to identify traps inside temples. This will be used to find
        placeholder traps as well.
        """, filter_prefixes=('func_temple',))
    CHEST_TAG = TunableTag(description="""
        The tag used to identify the final chest of a temple. If it's in the
        open state, the temple will be considered solved.
        """, filter_prefixes=('func_temple',))
    CHEST_OPEN_STATE = TunablePackSafeReference(description="""
        The state that indicates the chest is open.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    GATE_STATE = TunablePackSafeReference(description="""
        The state for temple gates. Used for easy look up.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')
    GATE_UNLOCK_STATE = TunablePackSafeReference(description="""
        The unlock state for temple gates.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue')
    TEMPLE_LOT_DESCRIPTION = TunablePackSafeLotDescription(description="""
        A reference to the lot description file for the temple lot. This is used
        for easier zone ID lookups.
        """)
    GATE_LOCK_LOOT = LockDoor.TunableFactory(description="""
        The LockDoor loot to run on the gates in the temple on load when they
        should be locked.
        """)
    GATE_UNLOCK_LOOT = UnlockDoor.TunableFactory(description="""
        The UnlockDoor loot to run on the gates when they should be unlocked.
        """)
    CHEST_OPEN_INTEARCTION = TunableInteractionOfInterest(description="""
        A reference to the open interaction for chests. This interaction will be
        listened for to determine temple completion.
        """)

