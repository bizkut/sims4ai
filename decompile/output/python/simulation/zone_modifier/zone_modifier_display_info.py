# Decompiled with unpyc3
from sims4.tuning.tunable import TunablePackSafeReference, TunableEnumEntry
from sims4.resources import Types
from sims4.tuning.tunable_base import ExportModes, GroupNames
from sims4.tuning.instances import HashedTunedInstanceMetaclass
import enum
import services
import sims4.resources
from sims4.localization import TunableLocalizedString
from interactions.utils.tunable_icon import TunableIcon

class ZoneModifierType(enum.Int):
    LOT_TRAIT = 0
    LOT_CHALLENGE = 1

class ZoneModifierDisplayInfo(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.USER_INTERFACE_INFO)):
    base_game_only = True
    INSTANCE_TUNABLES = {'zone_modifier_icon': TunableIcon(description="""
            The zone modifier's icon.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'zone_modifier_name': TunableLocalizedString(description="""
            The zone modifier's name.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'zone_modifier_description': TunableLocalizedString(description="""
            The zone modifier's description.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'zone_modifier_reference': TunablePackSafeReference(description="""
            The zone modifier gameplay tuning reference ID.
            
            This ID will be what is persisted in save data and used
            for any lookups.
            """, manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'modifier_type': TunableEnumEntry(description="""
            The type of modifier that this zone modifier represents. For example, is this a lot trait or 
            a lot challenge.
            """, tunable_type=ZoneModifierType, default=ZoneModifierType.LOT_TRAIT, export_modes=ExportModes.All, tuning_group=GroupNames.UI)}

