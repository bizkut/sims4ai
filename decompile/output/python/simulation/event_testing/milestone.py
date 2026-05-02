# Decompiled with unpyc3
from event_testing.milestone_enums import MilestoneExclusivityEnum
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit
from sims4.tuning.tunable_base import GroupNames
import services
import sims4.tuning.tunable

class AllCompletionType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            All of the Objectives as part of this Milestone must be completed
            in order for this Milestone to be considered complete.
            """}

    def completion_requirement(self):
        pass

class SubsetCompletionType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            A numerical subset of the total Objectives need to be complete for
            this Milestone to be considered complete.
            """, 'number_required': sims4.tuning.tunable.TunableRange(description="""
            The number of objectives as part of this Milestone that must be
            completed until this Milestone is considered complete.
            """, tunable_type=int, default=1, minimum=1)}

    def completion_requirement(self):
        return self.number_required

class Milestone:
    INSTANCE_TUNABLES = {'objectives': sims4.tuning.tunable.TunableList(description="""
            A list of all of the Objectives that will be tracked in order for
            this Milestone to be completed.  Using the Objective Completion Type
            we will determine the action number of Objectives that need to be
            completed.
            """, tunable=sims4.tuning.tunable.TunableReference(description="""
                An Objective that is one of the requirements for this Milestone
                to be completed.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECTIVE), pack_safe=True), export_modes=sims4.tuning.tunable_base.ExportModes.All, tuning_group=GroupNames.CORE), 'objective_completion_type': sims4.tuning.tunable.TunableVariant(description="""
            A requirement of what objectives need to be completed.                          
            """, complete_all=AllCompletionType.TunableFactory(), complete_subset=SubsetCompletionType.TunableFactory(), default='complete_all', tuning_group=GroupNames.CORE), 'track_completion_count': sims4.tuning.tunable.Tunable(description="""
            If checked, this Milestone will track how many times it's been
            completed, even through resets. For instance, GP09 Missions reuse the 
            same Aspiration but still need to track how many times the Aspiration
            has been completed.
            """, tunable_type=bool, default=False), 'can_complete_without_objectives': sims4.tuning.tunable.Tunable(description="""
            If checked, this Milestone can have 0 objectives and be completed.
            If unchecked, having zero objectives won't complete this Milestone. 
            This can be used for Milestones like Missions that have dynamically-
            added Objectives that might not be available when the Milestone is 
            tested for completion.
            """, tunable_type=bool, default=True), 'exclusivity_type': sims4.tuning.tunable.TunableEnumEntry(description="""
            An enum representing the exclusivity type of this Milestone.
            When generating the list of possible milestones to offer, exclusivity
            types will be used to prevent milestones with the same exclusivity type
            from being offered together.
            Note: Only works for career assignments at the moment.
            """, tunable_type=MilestoneExclusivityEnum, default=MilestoneExclusivityEnum.NO_EXCLUSIVITY)}

    @classmethod
    def objective_completion_count(cls):
        return cls.objective_completion_type.completion_requirement()

