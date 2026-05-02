# Decompiled with unpyc3
import services
import sims4
from interactions import ParticipantTypeSingle
from interactions.interaction_finisher import FinishingType
from interactions.utils.interaction_elements import XevtTriggeredElement
from sims4.tuning.tunable import TunableEnumEntry, TunableList, OptionalTunable, TunableReference

class RoutingFormationElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'master': TunableEnumEntry(description="""
            The Sim that is going to be followed.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'slave': TunableEnumEntry(description="""
            The Sim that will be doing the follow.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.TargetSim), 'routing_formations': TunableList(description="""
            The routing formations we want to use. We will test them in order
            until the tests pass.
            
            Use this list to do things like minimize interactions based on
            which hand you want to leash a dog with.
            """, tunable=TunableReference(description="""
                The routing formation to use.
                """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('RoutingFormation',)), minlength=1)}

    def _do_behavior(self, *args, **kwargs):
        master = self.interaction.get_participant(self.master)
        if master is None:
            return False
        slave = self.interaction.get_participant(self.slave)
        if slave is None:
            return False
        if slave is master:
            logger.error('Master and slave are the same: ({}); routing formation is not valid. Interaction: ({})', master, self.interaction)
            return False
        else:
            for formation in self.routing_formations:
                if formation.test_formation(master, slave):
                    formation(master, slave, interaction=self.interaction)
                    break
            else:
                return False
        return True

class ReleaseRoutingFormationElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            The Sim/object whose routing formation is gonna be released.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'target': OptionalTunable(tunable=TunableEnumEntry(description="""
                If enabled, the subject will only release the routing formation with this target.
                If disabled, the subject will release all routing formations.
                """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.TargetSim))}

    def _do_behavior(self, *args, **kwargs):
        subject = self.interaction.get_participant(self.subject)
        if subject is None:
            return False
        target = self.interaction.get_participant(self.target) if self.target else None
        for slave_data in subject.routing_component.get_routing_slave_data():
            if target is None or slave_data.master == target or slave_data.slave == target:
                slave_data.release_formation_data()
                slave_data.interaction.cancel(FinishingType.USER_CANCEL, 'ReleaseRoutingFormationElement: Releasing routing formation.')
        return True

