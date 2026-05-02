# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
import enum
import services
import sims4
import random
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunablePackSafeReference, TunableVariant, HasTunableSingletonFactory, AutoFactoryInit, Tunable, TunableList, TunableReference, TunableRange, TunableEnumEntry
from protocolbuffers import Sims_pb2
logger = sims4.log.Logger('Aspirations', default_owner='yecao')

class AddObjectiveActionType(enum.Int):
    INITIAL_ADD = 0
    OBJECTIVE_UPDATE = 1

class _AddObjectiveList(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'objectives': TunableList(description="""
            A list of objectives that can be added to the Timed Aspiration.
            """, tunable=TunableReference(description="""
                    An objective to add.
                    """, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE), pack_safe=True)), 'number_to_add': TunableRange(description="""
            Number of objectives that will be added to Timed Aspiration, 
            objectives will be selected randomly from the list.
            """, tunable_type=int, default=1, minimum=1), 'add_objective_action_type': TunableEnumEntry(description="""
            Action type for the add operation. 
            Choose InitialAdd if we want the objectives to be added to the TimedAspiration immediately 
            at the start of the timed aspiration.
            Choose ObjectiveUpdate if the objective is added from completion loot of the previous objective 
            and needed to wait for the completion animation to be finished.
            """, tunable_type=AddObjectiveActionType, default=AddObjectiveActionType.OBJECTIVE_UPDATE)}

    def __call__(self, subject, target, source_op):
        if not self.objectives:
            return
        timed_aspiration_data = subject.aspiration_tracker.get_timed_aspiration_data(source_op.aspiration)
        if timed_aspiration_data is None:
            logger.error('{} does not have timed aspiration: {}. Sim should have the timed aspiration first to add more objectives on that aspiration.', subject, source_op.aspiration)
            return
        current_objectives = subject.aspiration_tracker.get_objectives(source_op.aspiration)
        new_objectives_list = list(self.objectives)
        random.shuffle(new_objectives_list)
        objectives_to_add = []
        while len(objectives_to_add) < self.number_to_add:
            if new_objectives_list[-1] not in current_objectives:
                objectives_to_add.append(new_objectives_list[-1])
            new_objectives_list.pop()
            if not new_objectives_list:
                break
        new_objectives = subject.aspiration_tracker.register_additional_objectives(source_op.aspiration, objectives_to_add)
        tests = [objective.objective_test for objective in new_objectives]
        services.get_event_manager().register_tests(source_op.aspiration, tests)
        subject.aspiration_tracker.process_test_events_for_aspiration(source_op.aspiration)
        if self.add_objective_action_type == AddObjectiveActionType.INITIAL_ADD:
            timed_aspiration_data.send_timed_aspiration_to_client(Sims_pb2.TimedAspirationUpdate.ADD)
        else:
            timed_aspiration_data.send_timed_aspiration_to_client(Sims_pb2.TimedAspirationUpdate.OBJECTIVE_UPDATE)

class _TimedAspirationActivate(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, subject, target, source_op):
        subject.aspiration_tracker.activate_timed_aspiration(source_op.aspiration)

class _TimedAspirationDeactivate(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, subject, target, source_op):
        subject.aspiration_tracker.deactivate_timed_aspiration(source_op.aspiration)

class _AddTimedAspirationToSuggestedAspirations(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, subject, target, source_op):
        aspiration_tracker = subject.aspiration_tracker
        aspiration_tracker.add_aspiration_to_suggested_aspiration(source_op.aspiration)

class _RemoveTimedAspirationFromSuggestedAspirations(HasTunableSingletonFactory, AutoFactoryInit):

    def __call__(self, subject, target, source_op):
        childhood_inspiration_suggested_aspirations = subject.aspiration_tracker.get_childhood_inspiration_suggested_aspirations()
        if childhood_inspiration_suggested_aspirations is None:
            logger.error('Try to remove a suggested aspiration while no suggested aspiration in tracker.')
            return
        childhood_inspiration_suggested_aspirations.remove_suggested_aspiration(source_op.aspiration)

class TimedAspirationLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'aspiration': TunablePackSafeReference(description="""
            The timed aspiration we will do the loot op on. Only sim with active LOD will be able to
            do the operations.
            """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION), class_restrictions='TimedAspiration'), 'operation': TunableVariant(description="""
            Timed aspiration related operations to perform.
            """, timed_aspiration_activate=_TimedAspirationActivate.TunableFactory(), timed_aspiration_deactivate=_TimedAspirationDeactivate.TunableFactory(), add_objective_list=_AddObjectiveList.TunableFactory(), add_timed_aspiration_to_suggested_aspirations=_AddTimedAspirationToSuggestedAspirations.TunableFactory(), remove_timed_aspiration_from_suggested_aspirations=_RemoveTimedAspirationFromSuggestedAspirations.TunableFactory(), default='timed_aspiration_activate')}

    def __init__(self, operation, aspiration, **kwargs):
        super().__init__(**kwargs)
        self.aspiration = aspiration
        self.operation = operation

    def _apply_to_subject_and_target(self, subject, target, resolver):
        if self.aspiration is None:
            logger.error('Aspiration is not specified in TimedAspirationLootOp.')
            return
        if subject is None:
            logger.error('Timed Aspiration loot found None owner sim. subject {}. Loot: {}', self.subject, self, owner='yecao')
            return
        if subject.aspiration_tracker is None:
            logger.error('Aspiration tracker is not found for subject {}, aspiration tracker is only on sim with active LOD', subject, owner='yecao')
            return
        self.operation(subject, target, source_op=self)

class ChangeChildhoodInspirationCompletedStateLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'complete_state': Tunable(description="""
            If checked, childhood inspiration is complete and we will update UI to show complete state.
            """, tunable_type=bool, default=False)}

    def __init__(self, complete_state:'bool', **kwargs) -> 'None':
        super().__init__(**kwargs)
        self.complete_state = complete_state

    def _apply_to_subject_and_target(self, subject:'SimInfo', target:'SimInfo', resolver:'None') -> 'None':
        if subject is None:
            logger.error('Attempting to activate childhood inspiration completed state on a None subject for participant {}. Loot: {}', self.subject, self)
            return
        if not subject.is_sim:
            logger.error('Attempting to reincarnate subject {} that is not a Sim. Loot: {}', self.subject, self)
            return
        aspiration_tracker = subject.aspiration_tracker
        if aspiration_tracker is None:
            logger.error('Aspiration tracker is not found for subject {}, aspiration tracker is only on sim with active LOD', subject, owner='yecao')
            return
        aspiration_tracker.set_childhood_inspiration_completed_state(self.complete_state)

