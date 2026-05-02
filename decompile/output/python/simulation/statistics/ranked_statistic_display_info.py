# Decompiled with unpyc3
import services
import sims4
from bucks.bucks_enums import BucksType
from sims4.localization import TunableLocalizedString
from sims4.resources import Types
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableReference, TunableMapping, TunableEnumEntry, TunableTuple, OptionalTunable, TunableResourceKey
from sims4.tuning.tunable_base import ExportModes, GroupNames

class RankedStatisticPanelIconInfo(TunableTuple):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, default_icon=TunableResourceKey(description="""
                The icon to use on the Sim Info panel when there are changes 
                to this Ranked Statistic.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), over_icon=TunableResourceKey(description="""
                The icon to use on the Sim Info panel when there are changes
                to this Ranked Statistic and the mouse is over the button.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), export_class_name='SimInfoPanelIconsTuple', **kwargs)

class RankedStatisticDisplayInfo(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(Types.USER_INTERFACE_INFO)):
    INSTANCE_TUNABLES = {'perks_panel_bucks_perk_info': TunableMapping(description="""
            A mapping of bucks type to info for that bucks type.
            """, key_type=TunableEnumEntry(description="""
                The buck type this data corresponds to.
                """, tunable_type=BucksType, default=BucksType.INVALID), value_type=TunableTuple(description="""
                Info used to display Bucks and BucksPerks in the Perks Panel.
                """, bucks_text=OptionalTunable(TunableLocalizedString(description="""
                    Text containing a currency type token, to display the 
                    bucks balance in the Perks Panel.
                    If not present, the points balance for this buck type 
                    won't be shown in the Perks Panel.
                    """)), bucks_tooltip=OptionalTunable(TunableLocalizedString(description="""
                    Tooltip on the \"Help\" icon related for this buck type 
                    in the Perks Panel. Explains how this currency works.
                    Can be none if no additional information is needed for
                    this buck type.  
                    """)), perk_currency_label=OptionalTunable(TunableLocalizedString(description="""
                    Title text to display currency type on the Motive Panel.
                    Such as \"Power Points:\" in \"Power Points: 10\"
                    Can be none if we don't need to show this buck's balance on the Motive Panel.
                    """)), perk_remove_tooltip=OptionalTunable(TunableLocalizedString(description="""
                    Tooltip on the removal button on the perk cell in the Perks Panel.
                    Can be none if perks don't need a special removal tooltip.
                    """)), export_class_name='TunableRankedStatBucksInfoTuple'), tuple_name='RankedStatBucksToBucksInfoTuple', export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'perks_panel_revert_tooltip': OptionalTunable(TunableLocalizedString(description="""
            Tooltip shown on the revert button in the Perks Panel.
            If not present, the revert button is unused and hidden.
            """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'perks_panel_disabled_confirm_tooltip': OptionalTunable(description="""
            If enabled, allows tuning the tooltip shown on the confirm button in 
            the perks panel when it is disabled.
            """, tunable=TunableLocalizedString(description="""
                The tooltip shown on the confirm button in the perks panel when 
                it is disabled.
                """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'perks_panel_title': OptionalTunable(description="""
            If enabled, allows tuning the title shown in the Perks Panel for 
            this statistic.
            """, tunable=TunableLocalizedString(description="""
                The title shown in the Perks Panel for this statistic. 
                """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'perks_panel_subtitle': OptionalTunable(description="""
            If enabled, allows tuning the subtitle shown in the Perks Panel for 
            this statistic.
            """, tunable=TunableLocalizedString(description="""
                The subtitle shown in the Perks Panel for this statistic.
                """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'sim_info_panel_icons': OptionalTunable(description="""
            If enabled, allows tuning icons that will show on the Sim Info panel
            when there are changes in rank for this Ranked Statistic.
            """, tunable=RankedStatisticPanelIconInfo(description="""
                The icons that will show on the Sim Info panel when there are
                changes in rank for this Ranked Statistic.
                """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'sim_info_panel_icons_negative': OptionalTunable(description="""
            If enabled, allows tuning icons that will show on the Sim Info panel
            when there are negatives changes in rank for this Ranked Statistic.
            If there are positive changes in rank while this is enabled, Sim
            Info Panel Icons will be used.
            If this is disabled, Sim Info Panel Icons will be used for both positive
            and negative changes.
            """, tunable=RankedStatisticPanelIconInfo(description="""
                The icons that will show on the Sim Info panel when there are
                negative changes in rank for this Ranked Statistic.
                """), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'ranked_statistic_reference': TunableReference(description="""
            The ranked statistic gameplay tuning reference ID.
            """, manager=services.get_instance_manager(Types.STATISTIC), class_restrictions=('RankedStatistic',), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI)}

