# Decompiled with unpyc3
from typing import Sequence, TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from sims4.tuning.tunable import Tunable
from sims4.tuning.tunable_base import GroupNames
from situations.complex.base_pose_state import BasePoseState
from situations.situation_complex import SituationComplexCommon
from situations.complex.instructed_class_situation_mixin import InstructedClassSituationMixin, _PreClassState, _PostClassState
from situations.situation import Situation
from situations.situation_complex import SituationStateData, SituationState

class _SpinClassState(BasePoseState):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def timer_expired(self):
        self.owner.advance_state()

class _SpinClassSmoothRidingState(_SpinClassState):
    pass

class _SpinClassIntenseRidingState(_SpinClassState):
    pass

class SpinClassSituation(InstructedClassSituationMixin, SituationComplexCommon):
    INSTANCE_TUNABLES = {'smooth_class_state': _SpinClassSmoothRidingState.TunableFactory(description="""
            Where the smooth riding portion of the class occurs.
            """, tuning_group=GroupNames.STATE), 'intense_class_state': _SpinClassIntenseRidingState.TunableFactory(description="""
            Where the intense riding portion of the class occurs.
            """, tuning_group=GroupNames.STATE), 'maximum_riding_state_swaps': Tunable(description="""
            How many times we want the class to swap between the riding states.
            """, tunable_type=int, default=5, tuning_group=GroupNames.STATE)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.riding_state_swaps = 0

    REMOVE_INSTANCE_TUNABLES = set(Situation.SITUATION_SCORING_REMOVE_INSTANCE_TUNABLES + Situation.SITUATION_START_FROM_UI_REMOVE_INSTANCE_TUNABLES + Situation.SITUATION_USER_FACING_REMOVE_INSTANCE_TUNABLES)

    @classmethod
    def _states(cls) -> Sequence[str]:
        return (SituationStateData(1, _PreClassState, factory=cls.pre_class_state.situation_state), SituationStateData(2, _SpinClassSmoothRidingState, factory=cls.smooth_class_state), SituationStateData(3, _SpinClassIntenseRidingState, factory=cls.intense_class_state), SituationStateData(4, _PostClassState, factory=cls.post_class_state.situation_state))

    def get_next_class_state(self) -> SituationState:
        current_state_type = type(self._cur_state)
        if self.riding_state_swaps < self.maximum_riding_state_swaps:
            if current_state_type is self.pre_class_state.situation_state.factory:
                next_state = self.smooth_class_state
            else:
                if current_state_type == self.intense_class_state.factory:
                    next_state = self.smooth_class_state
                else:
                    next_state = self.intense_class_state
                self.riding_state_swaps += 1
        else:
            next_state = self.post_class_state.situation_state
        return next_state

