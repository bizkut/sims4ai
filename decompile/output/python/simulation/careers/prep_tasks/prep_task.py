# Decompiled with unpyc3
from interactions.utils.tunable_icon import TunableIcon
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString, LocalizationHelperTuning
from sims4.resources import Types
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableReference, TunableList, TunableTuple, TunableRange, Tunable, OptionalTunable
import services
import sims4.log
logger = sims4.log.Logger('Prep Tasks', default_owner='jdimailig')

class PrepTask(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'statistic': TunableReference(description="""
            Statistic that is tracked by this prep task.
            """, manager=services.get_instance_manager(Types.STATISTIC)), 'linked_statistics': TunableList(description="""
            If specified, these are statistics whose value updates
            are linked to the specified statistic.
            
            Value changes to the linked statistic are applied with
            the tuned multiplier to the statistic.
            """, tunable=TunableTuple(stat_type=TunableReference(manager=services.get_instance_manager(Types.STATISTIC)), multiplier=TunableRange(tunable_type=float, minimum=0.0, default=1.0))), 'task_icon': TunableIcon(description="""
            The icon to use in displaying the prep task.
            """), 'task_description': TunableLocalizedStringFactory(description="""
            A description of the prep task. {0.String}
            is the thresholded description.
            """), 'task_tooltip': OptionalTunable(description="""
            If enabled, tooltip will show up on the preptask.
            """, tunable=TunableLocalizedStringFactory(description="""
                A tooltip of the prep task. 
                """)), 'thresholded_descriptions': TunableList(description="""
            A list of thresholds and the text describing it. The
            thresholded description will be largest threshold
            value in this list that the commodity is >= to.
            """, tunable=TunableTuple(threshold=Tunable(description="""
                    Threshold that the commodity must >= to.
                    """, tunable_type=float, default=0.0), text=TunableLocalizedString(description="""
                    Description for meeting this threshold.
                    """)))}

    def get_prep_task_progress_thresholds(self, sim_info):
        lower_threshold = None
        upper_threshold = None
        stat = sim_info.get_statistic(self.statistic)
        value = stat.get_value()
        for threshold in self.thresholded_descriptions:
            if value >= threshold.threshold and (lower_threshold is None or threshold.threshold > lower_threshold.threshold):
                lower_threshold = threshold
            if value < threshold.threshold and (upper_threshold is None or threshold.threshold < upper_threshold.threshold):
                upper_threshold = threshold
        return (lower_threshold, upper_threshold)

    def get_prep_task_display_name(self, sim_info):
        loc_strings = []
        lower_threshold = None
        stat = sim_info.get_statistic(self.statistic)
        if stat is not None:
            (lower_threshold, _) = self.get_prep_task_progress_thresholds(sim_info)
        if lower_threshold:
            description = self.task_description(lower_threshold.text)
        else:
            description = self.task_description()
        loc_strings.append(description)
        if loc_strings:
            return LocalizationHelperTuning.get_new_line_separated_strings(*loc_strings)

    def is_completed(self, sim_info):
        stat = sim_info.get_statistic(self.statistic)
        if stat is None:
            return False
        return stat.get_value() >= stat.max_value

