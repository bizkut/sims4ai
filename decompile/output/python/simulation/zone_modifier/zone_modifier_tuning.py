# Decompiled with unpyc3
import services
import sims4
from sims4.tuning.tunable import TunableMapping, TunableHouseDescription, TunableList, TunableReference
from sims4.tuning.tunable_base import ExportModes
from zone_modifier.zone_modifier import ZoneModifier

class ZoneModifierTuning:
    INITIAL_ZONE_MODIFIERS = TunableMapping(description="""
        A mapping of HouseDescription to zone modifiers the lot with that
        HouseDescription should have.
        """, key_type=TunableHouseDescription(description="""
            The lot with this HouseDescription will have the tuned ZoneModifiers.
            """, pack_safe=True), value_type=TunableList(description="""
            The list of ZoneModifiers to give to the lot with the corresponding
            HouseDescription.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), class_restrictions=('ZoneModifier',), pack_safe=True)), tuple_name='InitialZoneModifiersMapping', export_modes=ExportModes.All)

