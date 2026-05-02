# Decompiled with unpyc3
from interactions.utils.display_mixin import get_display_mixin
from lot_decoration.lot_decoration_enums import DecorationLocation
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableDecoTrim, Tunable
from sims4.tuning.tunable_base import ExportModes
import services
import sims4

class LotDecorationPreset(get_display_mixin(has_icon=True, has_description=True, has_tooltip=True, has_secondary_icon=True, export_modes=ExportModes.All), metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.LOT_DECORATION_PRESET)):
    INSTANCE_TUNABLES = {'location_content': TunableMapping(description="""
            A mapping of location to the content available for that location.
            """, key_type=TunableEnumEntry(description="""
                Location with available content.
                """, tunable_type=DecorationLocation, default=DecorationLocation.FOUNDATIONS), value_type=TunableMapping(description="""
                A mapping of decoration trim to the weight of that trim
                versus other trims available for this location.
                """, key_type=TunableDecoTrim(), value_type=Tunable(description="""
                    The weight of the respective trim versus other trims
                    in the same location.
                    """, default=1.0, tunable_type=float), tuple_name='TrimWeightKeyValue'), tuple_name='LocationContentKeyValue', export_modes=ExportModes.All)}

