# Decompiled with unpyc3
from interactions import ParticipantTypeSingleSim, ParticipantTypeSituationSims
from sims4.resources import Types
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableReference, TunableEnumEntry, TunableList, HasTunableFactory, TunableMapping, TunablePackSafeReference, TunableVariant
from situations.situation_by_definition_or_tags import SituationSearchByDefinitionOrTagsVariant
import services

class SituationSimProvider(HasTunableSingletonFactory, AutoFactoryInit):
    INSTANCED_SIMS = 0
    FROM_GUEST_LIST = 1
    FACTORY_TUNABLES = {'situations': SituationSearchByDefinitionOrTagsVariant(description="""
            The situations to look for.
            """), 'job': TunablePackSafeReference(description="""
            The Job from which we will find Sims.
            """, manager=services.get_instance_manager(Types.SITUATION_JOB)), 'situation_participant': TunableEnumEntry(description="""
            Participant used to determine which situations are searched.
            
            The situations found will be once the situation_participant is in
            that match the criteria that is specified in 'situations'
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim), 'sim_info_source': TunableVariant(description="""
            The way we find the sim in question. 'Instanced Sims' looks for
            sims actively in the job. 'From Guest List' will search for sims
            from the Guest List who may have been marked 'Do Not Spawn'.
            """, locked_args={'instanced_sims': INSTANCED_SIMS, 'from_guest_list': FROM_GUEST_LIST}, default='instanced_sims')}

    def get_participants(self, resolver):
        if self.job is None:
            return ()
        situation_participant = resolver.get_participant(self.situation_participant)
        if situation_participant is None:
            return ()
        situation_sims = set()
        sim_info_manager = services.sim_info_manager()
        for situation in self.situations.get_situations_for_sim_info(situation_participant):
            if self.sim_info_source == self.INSTANCED_SIMS:
                for situation_sim in situation.all_sims_in_job_gen(self.job):
                    situation_sims.add(situation_sim.sim_info)
            elif self.sim_info_source == self.FROM_GUEST_LIST:
                for guest_info in situation.guest_list.get_guest_infos_for_job(self.job):
                    situation_sims.add(sim_info_manager.get(guest_info.sim_id))
        return tuple(situation_sims)

class SituationSimParticipantProviderMixin(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'provided_participant_type_to_job_map': TunableMapping(description="""
            Mapping from the liability provided type to the jobs it will search
            for the participants in.
            """, key_type=TunableEnumEntry(description="""
                Participant type that will be populated with the found Sims
                """, tunable_type=ParticipantTypeSituationSims, default=ParticipantTypeSituationSims.SituationParticipants1), value_type=TunableList(description="""
                Situation sim providers allow the ability to search for Sims with specific
                jobs that share a situation with the provided participant.
                """, tunable=SituationSimProvider.TunableFactory()))}

    def get_participants(self, participant_type, resolver):
        if participant_type in self.provided_participant_type_to_job_map:
            participants = set()
            for provider in self.provided_participant_type_to_job_map[participant_type]:
                participants.update(provider.get_participants(resolver))
            return tuple(participants)
        return ()

