# Decompiled with unpyc3
from interactions import ParticipantType
from objects.components.stored_object_info_tuning import _ObjectGeneratorFromStoredObjectComponent
from objects.gardening.gardening_object_generator import _ObjectGeneratorFromGardening
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableFactory, TunableVariant, Tunable, TunableReference, TunableSet
import services
import sims4

class _ObjectGeneratorFromParticipant(HasTunableSingletonFactory, AutoFactoryInit):

    @TunableFactory.factory_option
    def participant_type_data(*, participant_type, participant_default):
        return {'participant': TunableEnumEntry(description="""
                The participant determining which objects are to be generated.
                """, tunable_type=participant_type, default=participant_default), 'in_slot': TunableVariant(description="""
                slots of the participant object from which the target objects should be pulled.
                """, by_name=Tunable(description="""
                    The exact name of a slot on the parent object in which the object should be.  
                    """, tunable_type=str, default='_ctnm_'), by_reference=TunableReference(description="""
                    A particular slot type in which the object should be.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE)), by_set_of_references=TunableSet(description="""
                    A set of references that the objects should be in.
                    """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))), locked_args={'use_participant': None}, default='use_participant')}

    def get_objects(self, resolver, *args, **kwargs):
        participants = resolver.get_participants(self.participant, *args, **kwargs)
        if self.in_slot is None:
            return participants
        slotted_objects = set()
        bone_name_hash = None
        slot_types = None
        if isinstance(self.in_slot, str):
            bone_name_hash = sims4.hash_util.hash32(self.in_slot)
        elif isinstance(self.in_slot, frozenset):
            slot_types = self.in_slot
        else:
            slot_types = {self.in_slot}
        for participant in participants:
            for runtime_slot in participant.get_runtime_slots_gen(slot_types=slot_types, bone_name_hash=bone_name_hash):
                slotted_objects.update(runtime_slot.children)
        return slotted_objects

class TunableObjectGeneratorVariant(TunableVariant):

    def __init__(self, *args, participant_type=ParticipantType, participant_default=ParticipantType.Actor, **kwargs):
        super().__init__(*args, from_participant=_ObjectGeneratorFromParticipant.TunableFactory(participant_type_data={'participant_type': participant_type, 'participant_default': participant_default}), from_gardening=_ObjectGeneratorFromGardening.TunableFactory(), from_stored_object_component=_ObjectGeneratorFromStoredObjectComponent.TunableFactory(), default='from_participant', **kwargs)

