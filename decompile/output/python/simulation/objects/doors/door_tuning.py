# Decompiled with unpyc3
from services import get_instance_manager
from sims4.tuning.tunable import TunableTuple, TunableReference
import sims4.resources

class DoorTuning:
    FRONT_DOOR_AVAILABILITY_STATE = TunableTuple(description="""
        State values for front door availability.
        """, enabled=TunableReference(description="""
            State value for door being available to be a front door.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), disabled=TunableReference(description="""
            State value for door being unavailable to be a front door.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    FRONT_DOOR_STATE = TunableTuple(description="""
        State values for a door is or isn't a front door.
        """, enabled=TunableReference(description="""
            State value for door is front door.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), disabled=TunableReference(description="""
            State value for door is not front door.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))
    INACTIVE_APARTMENT_DOOR_STATE = TunableTuple(description="""
        State values for a door is or isn't for an inactive apartment.
        """, enabled=TunableReference(description="""
            State value for door is for an inactive apartment.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), disabled=TunableReference(description="""
            State value for door is not for an inactive apartment.
            """, manager=get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))

