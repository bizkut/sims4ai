# Decompiled with unpyc3
import random
import sims4
from interactions import ParticipantTypeSingle
from interactions.utils.death import get_death_interaction
from interactions.utils.interaction_elements import XevtTriggeredElement
from sims.pregnancy.pregnancy_enums import PregnancyOrigin
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableEnumEntry, TunableVariant, Tunable, TunableReference
import services

class PregnancyElement(XevtTriggeredElement):

    class _PregnancyParentParticipant(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
                The participant of the interaction that is to be the
                impregnator.
                """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.TargetSim), 'single_sim_is_allowed': Tunable(description="""
                The participant can be the same Sim as the Sim becoming
                pregnant. This allows single Sim pregnancy.
                """, tunable_type=bool, default=False)}

        def get_parent(self, interaction, pregnancy_subject_sim_info):
            parent = interaction.get_participant(self.subject)
            return (parent.sim_info, self.single_sim_is_allowed)

    class _PregnancyParentFilter(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'filter': TunableReference(description="""
                The filter to use to find a parent.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))}

        def get_sim_filter_gsi_name(self):
            return str(self)

        def get_parent(self, interaction, pregnancy_subject_sim_info):
            filter_results = services.sim_filter_service().submit_matching_filter(sim_filter=self.filter, allow_yielding=False, requesting_sim_info=pregnancy_subject_sim_info, gsi_source_fn=self.get_sim_filter_gsi_name)
            if filter_results:
                parent = random.choice([filter_result.sim_info for filter_result in filter_results])
                return (parent, False)
            return (None, False)

    FACTORY_TUNABLES = {'pregnancy_subject': TunableEnumEntry(description="""
            The participant of this interaction that is to be impregnated. There
            are no age or gender restrictions on this Sim, so ensure that you
            are tuning the appropriate tests to avoid unwanted pregnancies.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeSingle.Actor), 'pregnancy_parent': TunableVariant(description="""
            The participant of this interaction that is to be the impregnator.
            """, from_participant=_PregnancyParentParticipant.TunableFactory(), from_filter=_PregnancyParentFilter.TunableFactory(), default='from_participant'), 'pregnancy_origin': TunableEnumEntry(description="""
            Define the origin of this pregnancy. This value is used to determine
            some of the random elements at birth.
            """, tunable_type=PregnancyOrigin, default=PregnancyOrigin.DEFAULT)}

    def _do_behavior(self, *args, **kwargs):
        subject_sim = self.interaction.get_participant(self.pregnancy_subject)
        if subject_sim is None or not subject_sim.household.free_slot_count:
            return
        death_interaction = get_death_interaction(subject_sim)
        if death_interaction is not None:
            return
        subject_sim_info = subject_sim.sim_info
        (parent_sim_info, single_sim_is_allowed) = self.pregnancy_parent.get_parent(self.interaction, subject_sim_info)
        if parent_sim_info is None:
            return
        subject_sim_info.pregnancy_tracker.start_pregnancy(subject_sim_info, parent_sim_info, pregnancy_origin=self.pregnancy_origin, single_sim_is_allowed=single_sim_is_allowed)

