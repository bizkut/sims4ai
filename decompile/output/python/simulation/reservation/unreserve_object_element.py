# Decompiled with unpyc3
from element_utils import CleanupType
from interactions.utils.interaction_elements import XevtTriggeredElement
from interactions.utils.interaction_liabilities import RESERVATION_LIABILITY
from interactions.utils.line_utils import WaitingLineInteractionChainLiability
from sims4.tuning.tunable import TunableTuple, OptionalTunable, TunableSimMinute

class UnreserveObjectElement(XevtTriggeredElement):
    FACTORY_TUNABLES = {'timing': TunableTuple(description="""
            The behavior should occur at the very beginning of the
            interaction.  It will not be tightly synchronized visually with
            animation.  This isn't a very common use case and would most
            likely be used in an immediate interaction or to change hidden
            state that is used for bookkeeping rather than visual
            appearance.
            """, offset_time=OptionalTunable(description="""
                If enabled, the interaction will wait this amount of time
                after the beginning before running the element.

                Only use this if absolutely necessary. Better alternatives
                include using xevts, time based conditional action with
                loot ops, and using outcomes.
                """, tunable=TunableSimMinute(description='The interaction will wait this amount of time after the beginning before running the element', default=2), enabled_by_default=True), locked_args={'timing': XevtTriggeredElement.AT_BEGINNING, 'criticality': CleanupType.NotCritical, 'xevt_id': None, 'supports_failsafe': None})}

    def _do_behavior(self):
        self.interaction.remove_liability(RESERVATION_LIABILITY)
        self.interaction.remove_liability(WaitingLineInteractionChainLiability.LIABILITY_TOKEN)
        return True

