# Decompiled with unpyc3
from event_testing.results import TestResult
from interactions.base.immediate_interaction import ImmediateSuperInteraction
from objects.components.lighting_component import LightingComponent
from objects.color.object_color_dialog import UiDialogObjectColorPicker
from objects.color.object_color_enums import ObjectColorPickerPalette, ObjectColorPickerStyle
from objects.lighting.lighting_utils import LightingHelper, TunableLightTargetVariant
from sims4.localization import TunableLocalizedString
from sims4.math import almost_equal
from sims4.tuning.tunable import TunableTuple, TunableList, TunableColor, AutoFactoryInit, HasTunableSingletonFactory, TunableVariant
from sims4.tuning.tunable_base import ExportModes
import sims4.log
logger = sims4.log.Logger('Lighting')

class LightColorTuning:

    class TunableLightTuple(TunableTuple):

        def __init__(self, *args, **kwargs):
            super().__init__(color=TunableColor.TunableColorRGBA(description="""
                Tunable RGBA values used to set the color of a light. Tuning the
                A value will not do anything as it is not used.
                """), name=TunableLocalizedString(description=""" 
                The name of the color that appears when you mouse over it.
                """))

    LIGHT_COLOR_VARIATION_TUNING = TunableList(description="""
        A list of all of the different colors you can set the lights to be.
        """, tunable=TunableLightTuple(), maxlength=18, export_modes=(ExportModes.ClientBinary,))

class SwitchLightImmediateInteraction(ImmediateSuperInteraction):

    class _FromTuning(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'lighting_settings': LightingHelper.TunableFactory()}

        def test(self, target):
            if not self.lighting_settings.light_target.is_multi_light:
                dimmer_value = target.get_light_dimmer_value()
                lighting_settings_dimmer_value = self.lighting_settings.dimmer_value.get_dimmer_value(target)
                if lighting_settings_dimmer_value == LightingComponent.LIGHT_AUTOMATION_DIMMER_VALUE and dimmer_value < 0:
                    return TestResult(False, 'Light is already being automated')
                dimmer_equivalent_value = target.get_overridden_dimmer_value(lighting_settings_dimmer_value)
                lighting_settings_light_color = self.lighting_settings.light_color.get_light_color(target)
                if almost_equal(dimmer_equivalent_value, dimmer_value, epsilon=0.0001) and lighting_settings_light_color == target.get_light_color():
                    return TestResult(False, 'Light is already at the desired dimmer and color value.')
            return TestResult.TRUE

        def execute(self, interaction):
            self.lighting_settings.execute_lighting_helper(interaction.target)

    class _FromUi(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'light_target': TunableLightTargetVariant(description="""
                Define the set of lights this operation applies to (e.g. All
                Lights, This Room, All Candles, etc...)
                """)}

        def test(self, target):
            return TestResult.TRUE

        def execute(self, interaction):

            def _on_update(*, color, slider_value, **kwargs):
                for light_target in self.light_target.get_light_target_gen(interaction.target):
                    if not light_target.is_lighting_enabled():
                        continue
                    light_target.set_user_intensity_override(slider_value)
                    light_target.set_light_color(color)

            color = interaction.target.get_light_color()
            if color is not None:
                (r, g, b, _) = sims4.color.to_rgba_as_int(color)
            else:
                r = g = b = sims4.color.MAX_INT_COLOR_VALUE
            intensity = interaction.target.get_user_intensity_overrides()
            dialog = UiDialogObjectColorPicker(interaction.target, r, g, b, slider_value=intensity, on_update=_on_update, palette=ObjectColorPickerPalette.LIGHTING, style=ObjectColorPickerStyle.SLIDER)
            dialog.show_dialog()

    INSTANCE_TUNABLES = {'lighting_setting_operation': TunableVariant(description="""
            Define the operation we're going to execute. We can either apply
            settings from the tuning or display UI that allows the player to
            affect this light.
            """, from_tuning=_FromTuning.TunableFactory(), from_ui=_FromUi.TunableFactory(), default='from_tuning')}

    @classmethod
    def _test(cls, target, context, **kwargs):
        result = cls.lighting_setting_operation.test(target)
        if not result:
            return result
        return super()._test(target, context, **kwargs)

    def _run_interaction_gen(self, timeline):
        self.lighting_setting_operation.execute(self)

