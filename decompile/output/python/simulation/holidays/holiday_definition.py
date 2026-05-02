# Decompiled with unpyc3
from audio.primitive import TunablePlayAudio
from interactions.utils.display_mixin import get_display_mixin
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4.localization import TunableLocalizedStringFactory
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import Tunable, TunableList, TunableReference, OptionalTunable, TunableResourceKey
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import classproperty
import services
import sims4.resources
logger = sims4.log.Logger('Holiday')
HolidayDefinitionDisplayMixin = get_display_mixin(has_icon=True)

class HolidayDefinition(HolidayDefinitionDisplayMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_DEFINITION)):
    POSSIBLE_ICONS = TunableList(description="""
        A list of tunable icons that can be selected for a holiday.
        """, tunable=TunableIconAllPacks(description="""
            An icon that can be selected for a holiday.
            """, export_modes=ExportModes.All), export_modes=ExportModes.All)
    INSTANCE_TUNABLES = {'traditions': TunableList(description="""
            List of default traditions for this holiday.
            """, tunable=TunableReference(description="""
                A default tradition for this holiday.
                """, manager=services.get_instance_manager(sims4.resources.Types.HOLIDAY_TRADITION)), unique_entries=True, maxlength=5), 'time_off_work': Tunable(description="""
            If checked, Sims will have the day off from work, both part time
            and full time.
            """, tunable_type=bool, default=False), 'time_off_school': Tunable(description="""
            If checked, Sims will have the day off from school for the holiday.
            """, tunable_type=bool, default=False), 'can_be_modified': Tunable(description="""
            If checked, this holiday can be modified by the player.
            """, tunable_type=bool, default=False), 'decoration_preset': OptionalTunable(description="""
            The decoration preset that this holiday is set to by default.
            
            If disabled, this holiday does not do decorations.
            """, tunable=TunableReference(manager=services.get_instance_manager(Types.LOT_DECORATION_PRESET))), 'calendar_alert_description': OptionalTunable(description="""
            If tuned, there will be a calendar alert description.
            """, tunable=TunableLocalizedStringFactory(description="""
                Description that shows up in the calendar alert.
                0 - Holiday Name
                """)), 'audio_sting': TunableResourceKey(description="""
            The sound to play.
            """, default=None, resource_types=(sims4.resources.Types.PROPX,))}

    @classproperty
    def display_name(cls):
        return cls._display_data.instance_display_name

    @classproperty
    def display_icon(cls):
        return cls._display_data.instance_display_icon

