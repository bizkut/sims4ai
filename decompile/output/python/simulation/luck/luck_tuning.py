# Decompiled with unpyc3
import services
import sims4
from event_testing.tests import TunableTestSet
from scheduler import WeeklySchedule
from sims4.localization import TunableLocalizedStringFactory
from sims4.resources import CompoundTypes
from sims4.tuning.tunable import TunableInterval, TunableReference, HasTunableFactory, AutoFactoryInit, TunableList, Tunable, TunedInterval, TunableResourceKey
from sims4.tuning.tunable_base import ExportModes, GroupNames
from tunable_multiplier import TestedSum

class LuckLevel(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'interval': TunableInterval(description="""
            The interval that this level should be active for.
            Both ends of this interval are treated as inclusive.
            Uses the value from the luck stat.
            """, tunable_type=float, default_lower=-100, default_upper=100, export_modes=ExportModes.ServerXML), 'perceived_value_bias': Tunable(description="""
            When calculating the impact of luck, we will multiply
            the typical weight of each option with the perceived value
            to the player, and finally by this multiplier. We can use
            this multiplier to bias the options towards certain perceived
            values.
            
            For example, if we want this luck level to select options
            that are perceived as negative, we can tune this multiplier
            to -1 to 'flip' the weights.
            
            For another example, if we want this luck level to bias
            towards amazing outcomes rather than just okay outcomes,
            we can tune this multiplier to 5, to emphasize the magnitude
            of the various options.
            """, tunable_type=float, default=1, export_modes=ExportModes.ServerXML), 'impact_loot': TunableReference(description="""
            When this loot has an impact on a decision,
            apply this loot.
            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), pack_safe=True, export_modes=ExportModes.ServerXML), 'should_show_impacts': Tunable(description="""
            Should we show any impacts of luck if this is the sim's luck level?
            """, tunable_type=bool, default=True, export_modes=ExportModes.ServerXML), 'should_use_luck': Tunable(description="""
            Should we use Luck at all if this is the sim's luck level?
            """, tunable_type=bool, default=True, export_modes=ExportModes.ServerXML), 'loot_on_enter': TunableList(description="""
            Loot that will be applied when sim enters this luck level.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True), export_modes=ExportModes.ServerXML), 'icon': TunableResourceKey(description="""
            The icon image representing this level.
            """, default=None, tuning_group=GroupNames.UI, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.All), 'background': TunableResourceKey(description="""
            The background we should use in the UI for this level.
            """, default=None, tuning_group=GroupNames.UI, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.All), 'description_text': TunableLocalizedStringFactory(description="""
            The description of this level to show in UI.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'tooltip': TunableLocalizedStringFactory(description="""
            The tooltip associated with this level.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'name': TunableLocalizedStringFactory(description="""
            The name of this level.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ServerXML)}

class LuckTuning:
    PERCEPTION_RANGE = TunedInterval(-100, 100)
    NORMALIZED_LUCK_WEIGHT_RANGE = TunableInterval(description="""
        When we apply luck to weights, we want to do a
        variety of math operations to the passed in weight
        to scale it to luck, which can make those weights
        go wildly out of scale.
        This tuning brings those values back into a human
        readable range.
        
        Note that any weights <=0 are skipped, so keep both
        ends of this range above 0.
        """, tunable_type=float, default_lower=0.01, default_upper=1)
    LUCK_LEVELS = TunableList(description="""
        The levels of luck that an actor can have.
        If an actor's luck falls within multiple levels'
        intervals, the first interval in the list will be
        chosen.
        """, tunable=LuckLevel.TunableFactory(), export_modes=ExportModes.All)
    SIM_INFO_TRAY_ICON = TunableResourceKey(description="""
        The icon to show in the SimInfoTray when Luck Changes.
        """, default=None, tuning_group=GroupNames.UI, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.ClientBinary)
    SIM_INFO_TRAY_HOVER_ICON = TunableResourceKey(description="""
        The icon to show in the SimInfoTray when Luck Changes
        and the player hovers over the button.
        """, default=None, tuning_group=GroupNames.UI, resource_types=CompoundTypes.IMAGE, export_modes=ExportModes.ClientBinary)
    LUCK_STAT = TunableReference(description="""
        The statistic that tracks the current luck for a given actor.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True)
    SHOULD_HAVE_LUCK_TESTS = TunableTestSet(description="""
        Tests to verify if the given Actor should have Luck.
        Note: this should not include whether Luck is enabled or
        not. That is handled separately.
        """)
    LUCK_MODIFIERS = TestedSum.TunableFactory(description="""
        If we, for some reason, want to add modifiers to the luck stat,
        without actually modifying the luck stat itself, we can do so here.
        For example, if we want lucky charms that increase luck when nearby,
        we can put those proximity checks in here.
        """)
    LUCK_REFRESH_SCHEDULE = WeeklySchedule.TunableFactory(description="""
        The schedule on which to refresh an individual sim's luck.
        """)

