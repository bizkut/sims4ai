# Decompiled with unpyc3
from interactions import ParticipantTypeSingle
from interactions.utils.interaction_elements import XevtTriggeredElement
from sims.occult.occult_enums import OccultType
from sims4.tuning.tunable import TunableEnumEntry, Tunable

class SwitchOccultElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The Sim whose occult type should be switched.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'occult_type': TunableEnumEntry(description="""
            The occult type that this element affects
            """, tunable_type=OccultType, default=OccultType.HUMAN), 'associate_occult_with_current_posture': Tunable(description="""
            If checked, the sim's current posture will *own* this occult. This
            means that the occult will switch if the current posture is reset 
            or ended. This option is only compatible with postures which have
            switch occult tuning to pull the new posture from. Please consult a
            GPE about whether this option is appropriate before using it.
            """, tunable_type=bool, default=False)}

    def _do_behavior(self):
        sim_info = self.interaction.get_participant(self.participant).sim_info
        occult_tracker = sim_info.occult_tracker
        if occult_tracker.has_occult_type(self.occult_type):
            occult_tracker.switch_to_occult_type(self.occult_type)
            if self.associate_occult_with_current_posture:
                sim_info.get_sim_instance().posture.pretend_entry_occult_switch_processed()

