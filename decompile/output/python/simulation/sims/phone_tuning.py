# Decompiled with unpyc3
from event_testing.tests import TunableTestVariantFrag
from interactions.utils.tunable_icon import TunableIcon
from sims4.common import Pack
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import Tunable, TunableTuple, TunableList, TunableReference, TunableEnumSet
from sims4.tuning.tunable_base import ExportModes
import services
import sims4.resources

class PhoneTuning:
    DISABLE_PHONE_TESTS = TunableList(description="""
        List of tests and tooltip that when passed will disable opening the
        phone.
        """, tunable=TunableTuple(description="""
            Test that should pass for the phone to be disabled and its tooltip
            to display to the player when he clicks on the phone.
            """, test=TunableTestVariantFrag(), tooltip=TunableLocalizedStringFactory()))

    class TunablePhoneBackgroundColorTuple(TunableTuple):

        def __init__(self, *args, **kwargs):
            super().__init__(*args, bg_image=TunableIcon(description="""
                    Image resource to display as UI phone panel background.
                    """, pack_safe=True), icon=TunableIcon(description="""
                    Icon to display for phone color selector swatch.
                    """), required_packs=TunableEnumSet(description="""
                    If any packs are tuned here, at least one of them must
                    be present for this option to appear in the selector.
                    If none are tuned, it will always appear.
                    """, enum_type=Pack, enum_default=Pack.BASE_GAME), **kwargs)

    class TunablePhoneCaseTuple(TunableTuple):

        def __init__(self, *args, **kwargs):
            super().__init__(*args, icon=TunableIcon(description="""
                    Icon to display for phone color selector swatch.
                    """), trait=TunableReference(description="""
                    Trait associated with cell phone color.
                    """, allow_none=True, pack_safe=True, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)), required_packs=TunableEnumSet(description="""
                    If any packs are tuned here, at least one of them must
                    be present for this option to appear in the selector.
                    If none are tuned, it will always appear.
                    """, enum_type=Pack, enum_default=Pack.BASE_GAME), **kwargs)

    PHONE_BACKGROUND_COLOR_VARIATION_TUNING = TunableList(description="""
        A list of all of the different colors you can set the cell phone background to be.
        """, tunable=TunablePhoneBackgroundColorTuple(), export_modes=(ExportModes.ClientBinary,))
    PHONE_CASE_VARIATION_TUNING = TunableList(description="""
        A list of all of the different cases you can set the cell phone cover to be.
        """, tunable=TunablePhoneCaseTuple(), export_modes=(ExportModes.ClientBinary,))

