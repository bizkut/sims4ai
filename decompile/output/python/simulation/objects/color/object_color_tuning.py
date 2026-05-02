# Decompiled with unpyc3
from objects.color.object_color_enums import ObjectColorPickerPalette
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableTuple, TunableColor, TunableList, OptionalTunable, TunableMapping, TunableEnumEntry
from sims4.tuning.tunable_base import ExportModes

class TunableObjectColorTuple(TunableTuple):

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(color=TunableList(description="""
                The list of colors associated with this selectable item.
                It requires at least one color, but some use cases may
                use multiple colors. 
                """, tunable=TunableColor.TunableColorRGBA(description="""
                    Tunable RGBA values used to set the color. Tuning the
                    A value will not do anything as it is not used.
                    """), minlength=1), name=TunableLocalizedString(description=""" 
                The name of the color that appears when you mouse over it.
                """))

class TunablePaletteEntryTuple(TunableTuple):

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(colors=TunableList(description="""
                A list of all the different colors you can set the object to be.
                """, tunable=TunableObjectColorTuple(), export_modes=ExportModes.ClientBinary), use_default=OptionalTunable(description="""
                An optional label that if provided will cause the dialog to display
                an additional checkbox to allow the player to select the default
                color.
                """, tunable=TunableLocalizedString(), export_modes=ExportModes.All))

class ObjectColorTuning:
    OBJECT_COLOR_PALETTE = TunableMapping(description="""
        The dictionary of object color palette information.
        """, key_type=TunableEnumEntry(description="""
            The key for the palette entry.
            """, tunable_type=ObjectColorPickerPalette, default=ObjectColorPickerPalette.INVALID, invalid_enums=(ObjectColorPickerPalette.INVALID, ObjectColorPickerPalette.LIGHTING)), value_type=TunablePaletteEntryTuple(), export_modes=ExportModes.All, tuple_name='ObjectColorPaletteTuple')

    @classmethod
    def get_color_item(cls, palette:ObjectColorPickerPalette, color:int) -> TunablePaletteEntryTuple:
        if palette not in ObjectColorTuning.OBJECT_COLOR_PALETTE:
            return
        entry = ObjectColorTuning.OBJECT_COLOR_PALETTE[palette]
        for item in entry.colors:
            if item.color[0] == color:
                return item

