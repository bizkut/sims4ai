# Decompiled with unpyc3
import services
from role.role_state import RoleState
from sims4.tuning.tunable_base import GroupNames
from situations.situation_complex import SituationComplexCommon, SituationState, SituationStateData
from situations.situation_job import SituationJob
import sims4.tuning.tunable

class LampoonPartySituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'bartender': sims4.tuning.tunable.TunableTuple(situation_job=sims4.tuning.tunable.TunableReference(description="""
                        The SituationJob for the Bartender.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), bartender_party_role_state=sims4.tuning.tunable.TunableReference(description="""
                        Bartender's role state to prepare drinks, socialize, etc. during the party.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES), 'host': sims4.tuning.tunable.TunableTuple(situation_job=sims4.tuning.tunable.TunableReference(description="""
                        The SituationJob for the host.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), host_party_role_state=sims4.tuning.tunable.TunableReference(description="""
                        The host's role state during the party.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES), 'entertainer': sims4.tuning.tunable.TunableTuple(situation_job=sims4.tuning.tunable.TunableReference(description="""
                        The SituationJob for the entertainer.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), entertainer_party_role_state=sims4.tuning.tunable.TunableReference(description="""
                        Entertainer's role state during the party.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES), 'guest': sims4.tuning.tunable.TunableTuple(situation_job=sims4.tuning.tunable.TunableReference(description="""
                        The SituationJob for the Guests.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), guest_party_role_state=sims4.tuning.tunable.TunableReference(description="""
                        Guest's role state during the party.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES), 'guest_of_honor': sims4.tuning.tunable.TunableTuple(situation_job=sims4.tuning.tunable.TunableReference(description="""
                        The SituationJob for the Guest of Honor.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), guest_of_honor_party_role_state=sims4.tuning.tunable.TunableReference(description="""
                        Guest of Honor's role state during the party.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ROLE_STATE), class_restrictions=('RoleState',)), tuning_group=GroupNames.ROLES)}
    REMOVE_INSTANCE_TUNABLES = ('venue_invitation_message', 'venue_situation_player_job')

    @classmethod
    def _states(cls):
        return (SituationStateData(1, _RoastState),)

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls):
        return [(cls.bartender.situation_job, cls.bartender.bartender_party_role_state), (cls.host.situation_job, cls.host.host_party_role_state), (cls.entertainer.situation_job, cls.entertainer.entertainer_party_role_state), (cls.guest.situation_job, cls.guest.guest_party_role_state), (cls.guest_of_honor.situation_job, cls.guest_of_honor.guest_of_honor_party_role_state)]

    @classmethod
    def default_job(cls):
        return cls.guest.situation_job

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def start_situation(self):
        super().start_situation()
        self._change_state(_RoastState())

class _RoastState(SituationState):

    def on_activate(self, reader=None):
        super().on_activate(reader)
        self.owner._set_job_role_state(self.owner.bartender.situation_job, self.owner.bartender.bartender_party_role_state)
        self.owner._set_job_role_state(self.owner.host.situation_job, self.owner.host.host_party_role_state)
        self.owner._set_job_role_state(self.owner.entertainer.situation_job, self.owner.entertainer.entertainer_party_role_state)
        self.owner._set_job_role_state(self.owner.guest.situation_job, self.owner.guest.guest_party_role_state)
        self.owner._set_job_role_state(self.owner.guest_of_honor.situation_job, self.owner.guest_of_honor.guest_of_honor_party_role_state)

