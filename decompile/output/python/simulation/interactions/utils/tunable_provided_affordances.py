# Decompiled with unpyc3
from interactions import ParticipantType
from sims4.tuning.tunable import TunableList, TunableTuple, TunableReference, TunableEnumEntry, Tunable
from tunable_utils.tunable_object_filter import TunableObjectFilterVariant
import services
import sims4.resources

class TunableProvidedAffordances(TunableList):

    def __init__(self, target_default=ParticipantType.Object, carry_target_default=ParticipantType.Object, locked_args=None, class_restrictions=(), **kwargs):
        super().__init__(tunable=TunableTuple(description="""
                Tunables related to a specific affordance we are providing,
                with the ability to override specifics about targets,
                restrictions, and dependencies.
                """, affordance=TunableReference(description="""
                    An affordance we make available. Pay attention to who this
                    affordance is provided on. See the provided affordances
                    description for more info.
                    """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=class_restrictions, pack_safe=True), target=TunableEnumEntry(description="""
                    The participant the affordance will target. See the
                    provided affordances description for more info.
                    """, tunable_type=ParticipantType, default=target_default), carry_target=TunableEnumEntry(description="""
                    The participant the affordance will set as a carry target.
                    """, tunable_type=ParticipantType, default=carry_target_default), allow_self=Tunable(description="""
                    If set, the Sim running the providing interaction is
                    allowed to also run the provided interaction.
                    """, tunable_type=bool, default=False), is_linked=Tunable(description="""
                    When set to True if the original affordance is canceled,
                    the provided affordance will be as well. 
                    
                    If set to False then canceling the original affordance 
                    will not affect the provided affordance.
                    """, tunable_type=bool, default=True), unlink_if_running=Tunable(description="""
                    If checked, the provided interaction is not canceled if the
                    interaction it depends on is canceled after the provided
                    interaction has already started transitioning.
                    
                    This is useful if it is expected for the provided
                    interaction to cancel the providing one (but we want to
                    preserve the linked cancelation behavior in the queue.)
                    
                    e.g.: Sit on Toddler Bed provides Tuck In. Tuck In
                    transitions the toddler from Sit to Relax (canceling Sit).
                    We want the Tuck In to complete once the transition has
                    started.
                    """, tunable_type=bool, default=False), object_filter=TunableObjectFilterVariant(description="""
                    Define the type of objects this affordance is provided on.
                    """), locked_args=locked_args if locked_args is not None else {}), **kwargs)

