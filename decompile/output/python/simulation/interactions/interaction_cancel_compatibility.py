# Decompiled with unpyc3
from interactions.context import InteractionSource
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry
from snippets import TunableAffordanceFilterSnippet
import enum
import sims4
logger = sims4.log.Logger('InteractionCancelCompatibility', default_owner='jjacobson')

class InteractionCancelReason(enum.Int):
    DEATH = ...
    FIRE = ...
    WEDDING = ...
    BALLROOM = ...

    @classmethod
    def get_next_reason(cls:type, reason):
        if reason == cls.DEATH:
            return
        val = reason - 1
        return InteractionCancelReason(val)

class InteractionCancelCompatibility:
    INTERACTION_CANCEL_COMPATIBILITY = TunableMapping(description="""
        A mapping between cancel reasons and affordance filters.  When a reason
        is requested it runs the interaction though the affordance filter that
        is requested along with all affordance filters in the hierarchy above
        it.
        
        For example, the wedding will ensure the the interaction matches the
        wedding, fire, and death reasons.
        
        The hierarchy of reasons is defined within python.  GPE support will be
        needed to change or add new values to the hierarchy of reasons.
        """, key_type=TunableEnumEntry(description="""
            An interaction canceling reason.
            """, tunable_type=InteractionCancelReason, default=InteractionCancelReason.DEATH), value_type=TunableAffordanceFilterSnippet(description="""
            An affordance filter that defines which interactions are able to
            be canceled.  If the interaction is not compatible with the
            affordance filter then it will be canceled.
            """))

    @classmethod
    def can_cancel_interaction_for_reason(cls, interaction, reason):
        while reason is not None:
            interaction_compatibility_filter = cls.INTERACTION_CANCEL_COMPATIBILITY.get(reason)
            if interaction_compatibility_filter is None:
                logger.warn('InteractionCancelReason {} not found within the INTERACTION_CANCEL_HIARCHY tuning skipping to next reason.', reason)
            elif interaction_compatibility_filter(interaction):
                return False
            reason = InteractionCancelReason.get_next_reason(reason)
        return True

    @classmethod
    def cancel_interactions_for_reason(cls, sim, reason, finishing_type, cancel_reason_msg, additional_cancel_sources=None):
        sim_interactions = sim.get_all_running_and_queued_interactions()
        for interaction in sim_interactions:
            if cls.check_if_source_should_be_canceled(interaction.context, additional_cancel_sources) and cls.can_cancel_interaction_for_reason(interaction.affordance, reason):
                interaction.cancel(finishing_type, cancel_reason_msg=cancel_reason_msg)

    @classmethod
    def check_if_source_should_be_canceled(cls, context, additional_cancel_sources=None):
        if additional_cancel_sources is not None and context.source in additional_cancel_sources:
            return True
        elif context.source is not InteractionSource.PIE_MENU and context.source is not InteractionSource.AUTONOMY and context.source is not InteractionSource.SCRIPT_WITH_USER_INTENT:
            return False
        return True

