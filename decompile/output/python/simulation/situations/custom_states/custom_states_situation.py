# Decompiled with unpyc3
import services
import sims4
from date_and_time import create_time_span
from sims4.resources import Types
from sims4.tuning.tunable import TunableMapping, Tunable, TunableReference, TunableVariant, TunableEnumEntry, TunableRange, OptionalTunable, TunableTuple, TunableList
from sims4.tuning.tunable_base import GroupNames
from sims4.utils import classproperty
from situations.custom_states.custom_states_common_tuning import RandomWeightedSituationStateKey, TimeBasedSituationStateKey
from situations.custom_states.custom_states_situation_states import TunableCustomStatesSituationStateSnippet
from situations.situation_complex import SituationComplexCommon
from situations.situation_types import SituationSerializationOption

class BaseCustomStatesSituation(SituationComplexCommon):
    INSTANCE_TUNABLES = {'default_situation_job': OptionalTunable(TunableReference(description="""
                Optionally tune a default situation job.
                This is needed when using Zone directors etc,
                which automatically assume a default job is present.
                """, manager=services.get_instance_manager(Types.SITUATION_JOB), allow_none=True)), 'default_job_and_roles': TunableMapping(description="""
            A mapping between the default situation jobs and role states.
            """, key_type=TunableReference(description="""
                A reference to a default Situation Job.
                """, manager=services.get_instance_manager(Types.SITUATION_JOB)), key_name='Situation Job', value_type=TunableReference(description="""
                A reference to a default Role State for this Situation Job.
                """, manager=services.get_instance_manager(Types.ROLE_STATE)), value_name='Role State', tuning_group=GroupNames.CORE), 'persistence_option': TunableEnumEntry(description="""
            How this situation save/loads.  Each option saves the situation into a different place
            within the save game.  The situation may still fail to load if the Sims no longer match
            their filters, time has passed, or the zone director just says no at the end of it.
            
            DONT: This situation will never save load.
            
            LOT: This situation will be saved on the lot.  This means that it will only be loaded upon
            returning to this lot.
            
            STREET: This situation will be saved on the street.  This means that if you travel between different
            lots on the same street that it will be loaded.
            """, tunable_type=SituationSerializationOption, default=SituationSerializationOption.LOT, invalid_enums=(SituationSerializationOption.HOLIDAY,)), 'sims_expected_to_be_in_situation': TunableRange(description="""
            The number of Sims expected to be in the situation for the zone director to calculate over.
            """, tunable_type=int, default=1, minimum=0, tuning_group=GroupNames.WALKBY), 'should_cancel_leave_interaction_on_premature_removal': Tunable(description="""
            If Checked any leave interaction running or queued on the sim
            should be canceled if they are removed prematurely from the situation.
            
            Any situation that can cause a sim to leave the lot (but not leave lot
            must run) should have this checked so that the leave interaction can be canceled
            if the sim is pulled from this situation to be in another situation.
            
            My dinner party ends and the guest are leaving. I decide to throw an
            after hours affair inviting several of the guests who are leaving. I need
            to cancel their leave interaction so that they will stay.
            """, tunable_type=bool, default=False), 'pre_populate_jobs': TunableMapping(description="""
            A mapping of Job Types to data that will prepopulate that Job with Sims in the Situation Creation UI.
            """, key_name='job', key_type=TunableReference(description="""
                The job to prepopulate.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_JOB), class_restrictions=('SituationJob',)), value_name='pre_population_data', value_type=TunableTuple(description="""
                Data used to prepopulate the tuned Job. These tunables are all relative to the Sim that scheduled the
                event.
                """, include_owner_sim=Tunable(description="""
                    If checked, the Sim that scheduled this event will be prepopulated for the tuned Job.
                    """, tunable_type=bool, default=True), included_relbits=TunableList(description="""
                    Any Sim that shares one of these RelBits with the owner Sim will be prepopulated in the tuned Job.
                    """, tunable=TunableReference(description="""
                        Any Sim that shares this RelBit with the Sim that scheduled this event will be prepopulated into
                        the tuned Job.
                        """, manager=services.get_instance_manager(sims4.resources.Types.RELATIONSHIP_BIT), class_restrictions=('RelationshipBit',)))))}
    INSTANCE_SUBCLASSES_ONLY = True

    @classmethod
    def default_job(cls):
        return cls.default_situation_job

    @classmethod
    def _get_tuned_job_and_default_role_state_tuples(cls):
        return list(cls.default_job_and_roles.items())

    @classproperty
    def situation_states(cls):
        raise NotImplementedError

    @classmethod
    def get_starting_situation_state(cls):
        raise NotImplementedError

    @classmethod
    def _state_to_uid(cls, state_to_find):
        return 0

    @classproperty
    def situation_serialization_option(cls):
        return cls.persistence_option

    @classmethod
    def get_sims_expected_to_be_in_situation(cls):
        return cls.sims_expected_to_be_in_situation

    @classmethod
    def _can_start_walkby(cls, lot_id:int):
        return True

    @property
    def _should_cancel_leave_interaction_on_premature_removal(self):
        return self.should_cancel_leave_interaction_on_premature_removal

    @classmethod
    def get_sim_ids_with_relbit(cls, sim, relbit):
        sim_ids = []
        for relationship in sim.relationship_tracker:
            if relationship.has_bit(sim.sim_id, relbit):
                sim_ids.append(relationship.get_other_sim_id(sim.sim_id))
        return sim_ids

    @classmethod
    def get_prepopulated_job_for_sims(cls, sim, target_sim_id=None):
        prepopulated_sims = []
        if cls.pre_populate_jobs:
            for (job, data) in cls.pre_populate_jobs.items():
                if data.include_owner_sim:
                    prepopulated_sims.append((sim.id, job.guid64))
                for relbit in data.included_relbits:
                    for sim_id in cls.get_sim_ids_with_relbit(sim, relbit):
                        prepopulated_sims.append((sim_id, job.guid64))
        super_sims = super().get_prepopulated_job_for_sims(sim, target_sim_id)
        if super_sims:
            prepopulated_sims.extend(super_sims)
        if prepopulated_sims:
            return prepopulated_sims

    @classmethod
    def should_load_after_time_jump(cls, seed):
        elapsed_time = create_time_span(minutes=services.current_zone().time_elapsed_since_last_save().in_minutes())
        if seed.duration_override is None:
            return True
        if elapsed_time > seed.duration_override:
            return False
        seed.duration_override -= elapsed_time
        return True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._current_state_key = None

    def get_phase_state_name_for_gsi(self):
        if self._current_state_key is None:
            return 'Invalid State'
        return self._current_state_key

    def start_situation(self):
        super().start_situation()
        self.change_state_by_key(self.get_starting_situation_state())

    def change_state_by_key(self, situation_key, reader=None):
        next_state = self.situation_states.get(situation_key)
        if next_state is None:
            raise KeyError('Unable to change state for situation {}, no state matching situation key = {}'.format(self, situation_key))
        self._current_state_key = situation_key
        self._change_state(next_state(), reader=reader)

    def _save_custom_state(self, writer):
        assert self._current_state_key is None, 'Attempting to save Situation {} with no situation state.'.format(self)
        writer.write_string16(SituationComplexCommon.STATE_ID_KEY, self._current_state_key)
        self._cur_state.save_state(writer)

    def _load_custom_state(self, reader):
        situation_key = reader.read_string16(SituationComplexCommon.STATE_ID_KEY, None)
        if situation_key is None:
            raise KeyError
        self.change_state_by_key(situation_key, reader=reader)

class CustomStatesSituation(BaseCustomStatesSituation):
    INSTANCE_TUNABLES = {'_situation_states': TunableMapping(description="""
            A tunable mapping between situation state keys and situation states.
            """, key_name='Situation State Key', key_type=Tunable(description="""
                The key of this situation state.  This key will be used when attempting to transition between different
                situation states.
                """, tunable_type=str, default=None), value_name='Situation State', value_type=TunableCustomStatesSituationStateSnippet(description="""
                The situation state that is tied to this key.
                """), tuning_group=GroupNames.CORE), '_starting_state': TunableVariant(description="""
            The starting state of this situation.
            """, random_starting_state=RandomWeightedSituationStateKey.TunableFactory(), time_based=TimeBasedSituationStateKey.TunableFactory(), default='random_starting_state', tuning_group=GroupNames.CORE)}

    @classproperty
    def situation_states(cls):
        return cls._situation_states

    @classmethod
    def get_starting_situation_state(cls):
        return cls._starting_state()

