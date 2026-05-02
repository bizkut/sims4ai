# Decompiled with unpyc3
import services
import sims4
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableEnumEntry, AutoFactoryInit, TunableVariant, TunableTuple
logger = sims4.log.Logger('HighSchoolGraduation', default_owner='rfleig')

class GraduationUpdateSims(BaseLootOperation):
    ADD = 0
    REMOVE = 1
    VALEDICTORIAN = 2
    FACTORY_TUNABLES = {'action': TunableVariant(description="""
            The action to be applied to the specified target.
            """, add=TunableTuple(description="""
                Add a Sim as a graduating student.
                """, locked_args={'action': ADD}), remove=TunableTuple(description="""
                Remove a Sim from being considered for graduation.
                """, locked_args={'action': REMOVE}), add_valedictorian=TunableTuple(description="""
                Mark a Sim as being the valedictorian for the appropriate graduation ceremony.
                """, locked_args={'action': VALEDICTORIAN}), default='add')}

    def __init__(self, action=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._action = action

    def _apply_to_subject_and_target(self, subject, target, resolver):
        graduation_service = services.get_graduation_service()
        if not graduation_service:
            logger.error('Trying to add a Sim to graduation when there is no graduation service.')
        if self._action.action == GraduationUpdateSims.ADD:
            graduation_service.add_sim_info_as_graduating(subject)
        elif self._action.action == GraduationUpdateSims.REMOVE:
            graduation_service.remove_sim_info_as_graduating(subject)
        elif self._action.action == GraduationUpdateSims.VALEDICTORIAN and not graduation_service.add_sim_as_valedictorian(subject):
            logger.error('Unable to mark the Sim ({}) as valedictorian. This would only happen if there is already a valedictorian or the Sim is not currently graduating.', subject)

