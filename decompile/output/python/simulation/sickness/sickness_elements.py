# Decompiled with unpyc3
from interactions.utils.interaction_elements import XevtTriggeredElement
from sickness.sickness_enums import SicknessDiagnosticActionType, DiagnosticActionResultType
from sims4.tuning.tunable import TunableEnumEntry

class TrackDiagnosticAction(XevtTriggeredElement):
    FACTORY_TUNABLES = {'action_type': TunableEnumEntry(description="""
            Type of the action being tracked.
            
            The affordance of the interaction running this element
            will be tracked in the target's sickness tracker.
            """, tunable_type=SicknessDiagnosticActionType, default=SicknessDiagnosticActionType.EXAM), 'result_type': TunableEnumEntry(description="""
            Result of the interaction.
            
            This will trigger loots as applicable in sickness tuning
            if the target is sick.
            """, tunable_type=DiagnosticActionResultType, default=DiagnosticActionResultType.DEFAULT)}

    def _do_behavior(self):
        interaction = self.interaction
        target = interaction.target.sim_info
        if self.result_type != DiagnosticActionResultType.FAILED_TOO_STRESSED:
            if self.action_type == SicknessDiagnosticActionType.EXAM:
                target.track_examination(interaction.affordance)
            elif self.action_type == SicknessDiagnosticActionType.TREATMENT:
                target.track_treatment(interaction.affordance)
        if target.has_sickness_tracking():
            target.current_sickness.apply_loots_for_action(self.action_type, self.result_type, interaction)

