# Decompiled with unpyc3
from event_testing.resolver import SingleSimResolver
from sims4.tuning.tunable import TunableTuple, TunableReference
from sims4.tuning.tunable_base import GroupNames
from situations.bouncer.bouncer_types import RequestSpawningOption, BouncerRequestPriority
from situations.situation_complex import CommonSituationState, SituationComplexCommon, SituationStateData
from situations.situation_guest_list import SituationGuestInfo
import event_testing
import services
import sims4
logger = sims4.log.Logger('IslandSpiritsVisitSituation', default_owner='bnguyen')

class VisitState(CommonSituationState):
    pass

class IslandSpiritsVisitSituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'visit_state': VisitState.TunableFactory(description="""
            The state in which spirits will perform a set tuned of interactions.
            """, display_name='01_visit_state', tuning_group=SituationComplexCommon.SITUATION_STATE_GROUP), 'island_spirit': TunableTuple(situation_job=TunableReference(description="""
                Island spirit's job during the visit.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), situation_role_state=TunableReference(description="""
                Island spirit's role state during the visit.
                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES), 'island_elemental': TunableTuple(situation_job=TunableReference(description="""
                Island elemental's job during the visit.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), situation_role_state=TunableReference(description="""
                Island elemental's role state during the visit.
                """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), spawn_tests=event_testing.tests.TunableTestSet(description="""
                Tests that must be passed for the island elemental to be spawned.
                """), tuning_group=GroupNames.ROLES)}

    def start_situation(self):
        super().start_situation()
        self._change_state(self.visit_state())

    @classmethod
    def _states(cls):
        return (SituationStateData.from_auto_factory(1, cls.visit_state),)

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls):
        return [(cls.island_elemental.situation_job, cls.island_elemental.situation_role_state), (cls.island_spirit.situation_job, cls.island_spirit.situation_role_state)]

    @classmethod
    def default_job(cls):
        pass

    def _expand_guest_list_based_on_tuning(self):
        super()._expand_guest_list_based_on_tuning()
        sim_info_manager = services.sim_info_manager()
        sim_info = sim_info_manager.get(self._guest_list.host_sim_id)
        if sim_info == None:
            logger.error('Host sim id {} is invalid while creating the island spirit visit situation', self._guest_list.host_sim_id)
        resolver = SingleSimResolver(sim_info)
        if not self.island_elemental.spawn_tests.run_tests(resolver):
            return
        guest_info = SituationGuestInfo(0, self.island_elemental.situation_job, spawning_option=RequestSpawningOption.DONT_CARE, request_priority=BouncerRequestPriority.EVENT_VIP, expectation_preference=True, accept_alternate_sim=True)
        self._guest_list.add_guest_info(guest_info)

