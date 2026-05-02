# Decompiled with unpyc3
from autonomy.autonomy_modes import FullAutonomy
from autonomy.autonomy_request import AutonomyRequest, AutonomyDistanceEstimationBehavior
from interactions.context import InteractionContext, InteractionSource
from interactions.priority import Priority
from sims4.tuning.tunable import HasTunableFactory, TunableEnumEntry, AutoFactoryInit, Tunable
from sims4.tuning.tunable_base import FilterTag
from snippets import TunableAffordanceFilterSnippet
import services

class ServicePrerollAutonomy(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
        A tunable to specify tests/settings for how to post process a
        manual autonomy request on a sim. EX: preroll autonomy for the maid
        when she first gets onto the lot has an affordance link that
        blacklists her from doing the serviceNpc_noMoreWork
        interaction.""", 'super_affordance_compatibility': TunableAffordanceFilterSnippet(), 'preroll_source': TunableEnumEntry(description="""
            The source of the context of the autonomy roll.
            Whether you want the autonomy roll to pretend like it was autonomy
            that did the tests for available interactions or have the interaction
            be tested and run as if it was user directed.
            """, tunable_type=InteractionSource, default=InteractionSource.AUTONOMY, tuning_filter=FilterTag.EXPERT_MODE), 'preroll_priority': TunableEnumEntry(description="""
            The priority of the context of the autonomy roll.
            Use this if you want the preroll's priority to either be higher or
            lower because the sim could be running another interaction at
            the time preroll autonomy ping is run.
            """, tunable_type=Priority, default=Priority.Low, tuning_filter=FilterTag.EXPERT_MODE), 'allow_unreachable_destinations': Tunable(description="""
            If checked, autonomy will allow interactions that WILL fail when
            run because the objects are unreachable. If not checked, autonomy
            won't even return interactions that have unreachable destinations.
            Interactions with unreachable destinations will just score really
            high instead of be tested out.
            
            This is checked to true for things like the mailman where we want
            him to do a failure transition when delivering mail to an unreachable
            mailbox so it's visible to the player that the mailbox is unroutable.
            """, tunable_type=bool, default=False)}

    def run_preroll(self, sim):
        autonomy_service = services.autonomy_service()
        context = InteractionContext(sim, self.preroll_source, self.preroll_priority, client=None, pick=None)
        autonomy_distance_estimation_behavior = AutonomyDistanceEstimationBehavior.ALLOW_UNREACHABLE_LOCATIONS if self.allow_unreachable_destinations else AutonomyDistanceEstimationBehavior.FULL
        autonomy_request = AutonomyRequest(sim, autonomy_mode=FullAutonomy, skipped_static_commodities=sim.autonomy_component.standard_static_commodity_skip_set, limited_autonomy_allowed=False, context=context, distance_estimation_behavior=autonomy_distance_estimation_behavior, autonomy_mode_label_override='NPCPrerollAutonomy')
        scored_interactions = autonomy_service.score_all_interactions(autonomy_request)
        compatible_scored_interactions = tuple([scored_interaction_data for scored_interaction_data in scored_interactions if self.super_affordance_compatibility(scored_interaction_data.interaction.affordance)])
        chosen_interaction = autonomy_service.choose_best_interaction(compatible_scored_interactions, autonomy_request)
        autonomy_request.invalidate_created_interactions(excluded_si=chosen_interaction)
        return chosen_interaction

