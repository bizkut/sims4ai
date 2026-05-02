# Decompiled with unpyc3
from distributor.ops import DisplayHeadline
from distributor.system import Distributor
from interactions.utils.tunable_icon import TunableIcon
from objects import ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable_base import GroupNames
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunableTuple, Tunable, TunableEnumEntry, TunableMapping, TunableColor
from sims4.tuning.tunable_base import ExportModes
import enum
import services
import sims4.resources

class FXType(enum.Int):
    NO_EFFECT = 0
    INCREASE = 1
    DECREASE = 2

class HeadlineUpdateData(TunableTuple):

    def __init__(self, description='A grouping of headline update data.', **kwargs):
        super().__init__(description=description, icon=TunableIcon(description="""
                The icon that we will use for this update.
                """), minimum_value=Tunable(description="""
                The minimum value that this update level will be used.
                """, tunable_type=float, default=0.0), maximum_value=Tunable(description="""
                The maximum value that this update level will be used.
                """, tunable_type=float, default=1.0), fx=TunableEnumEntry(description="""
                The fx on the flash timeline that should be used.
                """, tunable_type=FXType, default=FXType.NO_EFFECT), color=TunableColor.TunableColorRGBA(description="""
                The color of the headline.
                """, tuning_group=GroupNames.UI), **kwargs)

class Headline(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.HEADLINE)):
    INSTANCE_TUNABLES = {'text': OptionalTunable(description="""
            If enabled then this headline will have text displayed along the
            icon.
            """, tunable=TunableLocalizedString(description="""
                The text to display along the icon on this headline.
                """), export_modes=ExportModes.All, export_class_name='HeadlineTextOptionalTunable'), 'levels': TunableMapping(description="""
            Different Headline update levels.
            """, key_type=Tunable(description="""
                The level key.
                """, tunable_type=int, default=1), value_type=HeadlineUpdateData(description="""
                Level data.
                """), tuple_name='HeadlineLevelMapping', export_modes=ExportModes.All), 'priority': Tunable(description="""
            The display priority of this headline so that if multiple headlines
            are triggered at the same time, this value will be used to
            determine which one has priority of another.  Lower values indicate
            a higher priority.
            """, tunable_type=int, default=0, export_modes=ExportModes.All), 'show_during_sim_info_creation': Tunable(description="""
            If true, this headline will be shown on sims when they are first 
            created. One case in which this will occur is if a SimFilter had to
            create a new sim for a situation. If false, will not show the
            headline.
            """, tunable_type=bool, default=True)}

    @classmethod
    def send_headline_message(cls, sim_info, value, icon_modifier=None):
        if not cls.show_during_sim_info_creation and not sim_info.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS_EXCEPT_UNINITIALIZED):
            return
        headline_op = DisplayHeadline(sim_info, cls, value, icon_modifier)
        Distributor.instance().add_op(sim_info, headline_op)

