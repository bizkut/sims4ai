# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from cheat_sheet.cheat_sheet_enums import CheatSheetElementType, CheatSheetMode
from sims4.common import Pack
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, Tunable, TunableList, TunableTuple, TunableReference, TunableResourceKey, TunableRange, TunableVariant, TunableMTXBundle, OptionalTunable, TunableRegionDescription, TunableLotDescription, TunableSet
from sims4.tuning.tunable_base import ExportModes
from sims4.tuning.tunable_hash import TunableStringHash64
from tag import TunableTag
from world.region import RegionType, Region
import enum
import sims4.resources
from interactions.utils.tunable_icon import TunableIcon
from objects.collection_manager import CollectionIdentifier
import services

class PackTypes(enum.Int):
    BASE = 0
    EXPANSION_PACK = 1
    GAME_PACK = 2
    STUFF_PACK = 3
    FREE_PACK = 4

class PackSubTypes(enum.Int):
    FULL = 0
    KIT = 1
    KIT_CAS = 2
    KIT_BB = 3

class Platform(enum.Int):
    DESKTOP = 0
    CONSOLE = 1
    PS4 = 2
    XB1 = 3

class InputMethod(enum.Int):
    ANY = 0
    KBM = 1
    CONTROLLER = 2

class BrandedLogoBackground(enum.Int):
    LIGHT = 0
    DARK = 1

class BrandedStyle(enum.Int):
    TOP_WIDE = 0
    TOP_LEFT_ICON = 1

class MultiPickerStyle(enum.Int):
    DEFAULT = 0
    PHOTOPAIR_ORGANIZE_DELETE = 1
    PHOTO_PAIR_SELECT = 2

class MultiPickerFilterType(enum.Int):
    NO_FILTER = 0
    RELBIT_FILTER = 1
    TOPIC_FILTER = 2

class MapOverlayEnum(DynamicEnum, export_modes=(ExportModes.ClientBinary, ExportModes.ServerXML)):
    NONE = 0

class PromoCycleImagesTuning(TunableTuple):

    def __init__(self, description='', **kwargs):
        super().__init__(image_large=TunableResourceKey(description="""
                The large version of the screenshot displayed in the Pack
                Preview Panel.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), image_small=TunableResourceKey(description="""
                The small version of the screenshot displayed in the Pack 
                Detail Panel.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), title=TunableLocalizedString(description="""
                The title displayed over the screenshot in both the Pack
                Detail Panel and Pack Preview Panel.
                """), description=description, **kwargs)

class TunableUiValue(TunableVariant):

    def __init__(self, description='Represents a value that can be provided to the UI.', **kwargs):
        super().__init__(raw_int=Tunable(description="""
                Provide an integer value.
                """, tunable_type=int, default=0), raw_float=Tunable(description="""
                Provide a floating-point value.
                """, tunable_type=float, default=0), raw_string=Tunable(description="""
                Provide a non-localized string.
                """, tunable_type=str, default=''), raw_bool=Tunable(description="""
                Provide a boolean value.
                """, tunable_type=bool, default=False), resource_key=TunableResourceKey(description="""
                Provide a resource key.
                This is provided to the UI in the same format as
                the ResourceKey AS3 class.
                """), locked_args={'null': None}, default='null', description=description, **kwargs)

class TunableUiMessage(TunableTuple):

    def __init__(self, description='Represents a message to be sent to the UI.', **kwargs):
        super().__init__(message_name=Tunable(description="""
                Name of the UI message.
                e.g. 'ShowEscapeMenu'
                """, tunable_type=str, default=''), parameters=TunableMapping(description="""
                Any parameters to send with the message.
                Consult your UI engineering partner to determine what
                parameters, if any, should be specified.
                """, key_type=str, value_type=TunableUiValue(description="""
                    Value to associate with this parameter.
                    """), tuple_name='TunableUiMessageParameter'), description=description, **kwargs)

class UiTuning:
    DLC_TRIALS_EXPIRATION_DIALOG_DURATION_IN_DAYS = TunableRange(description="""
        Duration in number of days after trial expiration in which it's still
        valid to show the Trial Expired dialog to the player.

        This value also doubles as the number of days after conversion in which
        it's still valid to show the Welcome to Pack dialog.

        After this period of time, these dialogs will not be able to show when
        the player returns to the game.
        """, tunable_type=int, default=14, minimum=1, export_modes=(ExportModes.ClientBinary,))
    LOADING_SCREEN_STRINGS = TunableMapping(description="""
        Mapping from the Pack to its associated loading strings.
        """, key_type=TunableEnumEntry(description="""
            The pack containing the strings.
            """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableList(description="""
            The list of loading screen strings which belongs to the pack.
            We always display the strings from base game AND from the latest
            pack which the player is entitled to and has installed. 
            """, tunable=TunableLocalizedString()), export_modes=(ExportModes.ClientBinary,), tuple_name='LoadingScreenStringsTuple')
    GO_HOME_INTERACTION = TunableReference(description="""
        The interaction to push a Sim to go home.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), export_modes=(ExportModes.ClientBinary,))
    COME_NEAR_ACTIVE_SIM = TunableReference(description="""
        An affordance to push on a Sim so they come near the active Sim.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    BRING_HERE_INTERACTION = TunableReference(description="""
        An affordance to push on household members to summon them to the
        current lot if they are not instanced.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    NEW_CONTENT_ALERT_TUNING = TunableMapping(description="""
        Mapping from Pack to its associated new content alert tuning
        """, key_type=TunableEnumEntry(description="""
            The pack containing the new content tuning. NOTE: this should never
            be tuned to BASE_GAME. That would trigger for all users.
            """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableTuple(description="""
            Each pack will have a set of tuning of images and text to display
            to inform the user what new features have been introduced in the 
            pack.
            """, export_class_name='TunablePackContentTuple', title=TunableLocalizedString(description="""
                The title to be displayed at the top of the New Content Alert
                UI for this pack.
                """), cycle_images=TunableList(description="""
                A list of images (screenshots) that the UI cycles through to
                show off some of the new features.
                """, tunable=TunableResourceKey(resource_types=sims4.resources.CompoundTypes.IMAGE)), feature_list=TunableList(description="""
                A list of tuples that describe each new feature in the New
                Content Alert UI. NOTE: This should NEVER have more than 4
                elements in it.
                """, maxlength=4, tunable=TunableTuple(description="""
                    A tuple that contains title text, description, an icon,
                    and a reference to the matching lesson for this new 
                    feature.
                    """, export_class_name='TunableFeatureTuple', title_text=TunableLocalizedString(description="""
                        A title to be displayed in bold for the feature.
                        """), description_text=TunableLocalizedString(description="""
                        A short description of the new feature.
                        """), icon=TunableResourceKey(description="""
                        An icon that represents the feature.
                        """, resource_types=sims4.resources.CompoundTypes.IMAGE), lesson=TunableReference(description="""
                        A reference to the lesson that the user can go look at
                        for this new feature.
                        """, manager=services.get_instance_manager(sims4.resources.Types.TUTORIAL), allow_none=True, pack_safe=True)))), export_modes=(ExportModes.ClientBinary,), tuple_name='NewContentAlertTuple')
    EARLY_PURCHASE_INCENTIVE_ALERT_TUNING = TunableMapping(description="""
        Mapping of Pack to Early Purchase Incentive data to be displayed
        when the user pre-orders the product.
        """, key_type=TunableEnumEntry(description="""
            The pack associated with the EPI. This should really only have entries for
            EP14 or later as that was when this system was implemented.
            """, tunable_type=Pack, default=Pack.BASE_GAME), value_type=TunableTuple(description="""
            Each EPI will have a set of tuning of images and text to display
            to inform the user what new features have been introduced in the 
            pack.
            """, export_class_name='TunableEPITuple', title=TunableLocalizedString(description="""
                The title to be displayed at the top of the EPI alert
                UI for this pack.
                """), cycle_images=TunableList(description="""
                A list of images (screenshots) that the UI cycles through to
                show off the items/assets that are part of the EPI.
                """, tunable=TunableResourceKey(resource_types=sims4.resources.CompoundTypes.IMAGE)), feature_list=TunableList(description="""
                A list of tuples that describe each object/asset in the
                EPI Alert UI. NOTE: This should NEVER have more than 4
                elements in it.
                """, maxlength=4, tunable=TunableTuple(description="""
                    A tuple that contains title text, description, an icon,
                    and a reference to the matching lesson for this new 
                    object/asset.
                    """, export_class_name='TunableEPIAssetTuple', title_text=TunableLocalizedString(description="""
                        A title to be displayed in bold for the object/asset.
                        """), description_text=TunableLocalizedString(description="""
                        A short description of the new object/asset.
                        """), icon=TunableResourceKey(description="""
                        An icon that represents the object/asset.
                        """, resource_types=sims4.resources.CompoundTypes.IMAGE)))), export_modes=(ExportModes.ClientBinary,), tuple_name='EarlyPurchaseIncentiveTuple')
    REGION_TYPE_HEADING_TUNING = TunableMapping(description="""
        Mapping from region type to Heading information for world select
        screen
        """, key_type=TunableEnumEntry(description="""
            The regiontype that should get this heading data
            """, tunable_type=RegionType, default=RegionType.REGIONTYPE_RESIDENTIAL), value_type=TunableTuple(description="""
            Each region will have a set of tuning of icons and text to display
            in the heading.
            """, export_class_name='TunableRegionHeadingTuple', heading=TunableLocalizedString(description="""
                The text to be displayed at the top.
                """), vacation_subheading=OptionalTunable(description="""
                The sub heading to be displayed below the heading when
                selecting a lot for a vacation.
                """, tunable=TunableLocalizedString()), icon=TunableIcon(description="""
                Icon to be displayed next to the heading.
                """)), export_modes=(ExportModes.ClientBinary,), tuple_name='RegionTypeHeadingTuple')
    PACK_SPECIFIC_DATA = TunableMapping(description="""
        Mapping from a Pack to its associated data.  This includes pack icons,
        filter strings, and the credits file.
        """, key_name='packId', key_type=TunableEnumEntry(description="""
            The pack id for the associated data.
            """, tunable_type=Pack, default=Pack.BASE_GAME), value_name='packData', value_type=TunableTuple(description="""
            Each pack will have a set icons and can have an optional filter 
            string for use in Build/CAS and an optional Credits Title
            """, export_class_name='TunablePackDataTuple', credits_title=TunableLocalizedString(description="""
                The title used in the credits dropdown to select this packs credits.
                If set, there must be a creditsxml file for this pack
                in Assets/InGame/UI/Flash/data/
                """, allow_none=True), filter_name=TunableLocalizedString(description="""
                The name to used to describe the pack in CAS and BuildBuy filters.
                If set, this pack will appear in the filter list.
                """, allow_none=True), pack_type=TunableEnumEntry(description="""
                Which type of pack is this.
                """, tunable_type=PackTypes, default=PackTypes.BASE), pack_sub_type=TunableEnumEntry(description="""
                Which sub type of pack is this.
                """, tunable_type=PackSubTypes, default=PackSubTypes.FULL), icon_32=TunableResourceKey(description="""
                Pack icon. 32x32.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), icon_64=TunableResourceKey(description="""
                Pack icon. 64x64.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), icon_128=TunableResourceKey(description="""
                Pack icon. 128x128.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), icon_owned=TunableIcon(description="""
                Pack icon that is displayed in the main menu
                pack display when the player owns that pack.
                """, allow_none=True), icon_unowned=TunableIcon(description="""
                Pack icon that is displayed in the main menu
                pack display when the player does not own that pack.
                """, allow_none=True), webstore_id=Tunable(description="""
                web store pack specific url identifier
                """, tunable_type=str, default=None), region_list=TunableList(description="""
                A list of tuples that describe each new region in the pack.
                """, tunable=TunableTuple(description="""
                    A tuple that contains metadata for a world select region.
                    """, export_class_name='TunablePackRegionTuple', region_resource=TunableRegionDescription(description="""
                            Reference to the region description catalog resource associated with this region
                        """, pack_safe=True), is_player_facing=Tunable(description="""
                            Whether to display this region in world select when the user does not own the associated pack
                        """, tunable_type=bool, default=False), region_name=TunableLocalizedString(description="""
                        Localized name of region.
                        """, allow_none=True), region_description=TunableLocalizedString(description="""
                        Localized description of region.
                        """, allow_none=True), region_tooltip_override=TunableLocalizedString(description="""
                        Tooltip on the world select. If none is set, will use region_description.
                        """, allow_none=True), overlay_layer=TunableResourceKey(description="""
                        Hero image displayed on mouse over of region in
                        world selection UI.
                        """, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True), parallax_layers=TunableList(description="""
                        Images used for scrolling parallax layers for region
                        in world selection UI. Max number of images = 5.
                        """, maxlength=5, tunable=TunableResourceKey(resource_types=sims4.resources.CompoundTypes.IMAGE)), tourist_highlights=TunableList(description="""
                        Icon, heading, and description used to list points of
                        interest when selecting world for vacations.
                        """, tunable=TunableTuple(description="""
                            Each highlight will have a set of tuning of icons,
                            heading, and description.
                            """, export_class_name='TunableTouristHighlightTuple', heading=TunableLocalizedString(description="""
                                The heading text.
                                """), description_text=TunableLocalizedString(description="""
                                The description.
                                """), icon=TunableIcon(description="""
                                Icon to be displayed .
                                """))), is_destination_region=Tunable(description="""
                        Whether this region is a destination world.
                        """, tunable_type=bool, default=False), disable_view_lot_types=Tunable(description="""
                        When tuned, this disables the view lot types button in the World Info Description panel.    
                        """, tunable_type=bool, default=False), travel_only_lots=TunableMapping(description="""
                        Any lots tuned here are unselectable outside of gameplay travel/vacation flows,
                        with text describing why this is the case.
                        """, key_name='lot', key_type=TunableLotDescription(description="""
                            The lot that is unselectable in manage worlds.
                            """, pack_safe=True), value_name='unselectable_text', value_type=TunableLocalizedString(description="""
                            Localized text describing why the lot is unselectable.
                            """), tuple_name='ManageWorldsUnselectableLotsTuple'), region_type=TunableEnumEntry(description="""
                        The region type for this region.  Keep in sync 
                        with gameplay tuning at region->region type
                        """, tunable_type=RegionType, default=RegionType.REGIONTYPE_RESIDENTIAL), is_summit_weather_enabled=Tunable(description="""
                        Whether this region has summit (EP10) weather enabled.
                        """, tunable_type=bool, default=False))), promo_cycle_images=TunableList(description="""
                A list of promo screenshots and titles to display in the 
                Pack Detail panel.
                """, tunable=PromoCycleImagesTuning(description="""
                    Screenshots and label displayed in the Pack Detail Panel
                    and Pack Preview Panel.
                    """)), short_description=TunableLocalizedString(description="""
                Short description of the pack meant to be displayed in 
                a tooltip.
                """, allow_none=True), community_creator_name=TunableLocalizedString(description="""
               The name of the community creator who helped create this pack,
               to be displayed in the Pack Detail Panel
                """, allow_none=True), dlc_trial_title=TunableLocalizedString(description="""
                The title to display in the \"Trial Goals\" dialog in manage worlds
                when the player runs a trial of this pack.
                """, allow_none=True), dlc_trial_pack_goals_description=TunableLocalizedString(description="""
                A description of the goals associated with this pack. This
                is displayed in the \"Trial Goals\" dialog in manage worlds when
                the player runs a trial of this pack.
                """, allow_none=True), dlc_trial_image=TunableIcon(description="""
                Image displayed in the \"Trial Goals\" dialog in manage worlds
                when the player runs a trial of this pack.
                """, allow_none=True), dlc_trial_region=OptionalTunable(description="""
                Reference to the region description catalog resource that will
                be shown in the \"Trial Goals\" dialog in manage worlds when the
                player runs a trial of this pack.
                """, tunable=TunableRegionDescription(pack_safe=True))), export_modes=(ExportModes.ClientBinary,), tuple_name='PackSpecificDataTuple')
    BUNDLE_SPECIFIC_DATA = TunableMapping(description="""
        Mapping from an MTX Bundle to its associated data. This is for bundles that
        should appear in the ui, but are not packs. This includes main menu icons,
        description, and the action associated with that bundle.
        """, key_type=TunableMTXBundle(description="""
            The MTX bundle id for the associated data.
            """, pack_safe=True), value_type=TunableTuple(description="""
            Each bundle has icons and a description, as well as an
            data for the action performed when the bundle is interacted 
            with either the PromotionDialog or the PackDisplayPanel.
            """, bundle_name=TunableLocalizedString(description="""
                Name used in pack detail panel and main menu. If empty,
                we fall back to using the MTX product name.
                """, allow_none=True), icon_owned=TunableIcon(description="""
                Bundle icon that is displayed in the main menu
                pack display when the player is entitled to that bundle.
                """), icon_unowned=TunableIcon(description="""
                Bundle icon that is displayed in the main menu
                pack display when the player is not entitled to that bundle.
                """), short_description=TunableLocalizedString(description="""
                Short description of the bundle meant to be displayed in 
                a tooltip.
                """), action=TunableVariant(description="""
                The action that should be performed when this bundle is interacted with
                in either the PromotionDialog or the PackDisplayPanel.
                """, url=Tunable(description="""
                    External url to open from PackDisplayPanel.
                    """, tunable_type=str, default=None), promo_data=TunableTuple(description="""
                    Data that populates PromotionDialog.
                    """, title=TunableLocalizedString(description="""
                        Title of the promotion.
                        """), text=TunableLocalizedString(description="""
                        Text describing the promotion.
                        """), image=TunableIcon(description="""
                        Image displayed in the promotion dialog.
                        """), legal_text=TunableLocalizedString(description="""
                        Legal text required for this promotion.
                        """, allow_none=True), export_class_name='TunablePromoDataTuple'), default='url'), export_class_name='TunableBundleDataTuple'), export_modes=(ExportModes.ClientBinary,), tuple_name='BundleSpecificDataTuple')
    PACK_RELEASE_ORDER = TunableList(description="""
        List of Pack Ids in release order.
        """, tunable=TunableEnumEntry(description="""
            A pack Id.
            """, tunable_type=Pack, default=Pack.BASE_GAME), export_modes=(ExportModes.ClientBinary,))
    CHALLENGE_DATA = TunableList(description="""
        List of challenge event data for engagement challenge notification UI.
        """, tunable=TunableTuple(description="""
            Data for each engagement challenge event.
            """, export_class_name='TunableChallengeNotificationTuple', challenge_list=TunableList(description="""
                A list of tuples that describe each challenge.
                """, tunable=TunableTuple(description="""
                    A tuple that contains data for a challenge.
                    """, export_class_name='TunableChallengeDataTuple', challenge_description=TunableLocalizedString(description="""
                        The description of the challenge.
                        """, allow_none=True), challenge_name=TunableLocalizedString(description="""
                        The name of the challenge.
                        """, allow_none=True), image=TunableResourceKey(description="""
                        The main image displayed for challenge info.
                        """, resource_types=sims4.resources.CompoundTypes.IMAGE), info_link=Tunable(description="""
                        The url link to page for more info on a challenge.
                        """, tunable_type=str, default='', allow_empty=True), event_display=TunableTuple(description="""
                        Display data for a challenge event.
                        """, export_class_name='TunableChallengeEventDisplayTuple', event_icon=TunableIcon(description="""
                            An icon to use for the challenge event.
                            """, allow_none=True), event_title=TunableLocalizedString(description="""
                            Title to display.  If not provided, challenge name will be used.
                            """, allow_none=True), end_time=TunableTuple(description="""
                            Date and time (UTC) for when the challenge event is expected to end.
                            This is currently used to compute the time remaining in the UI.
                            """, display_name='End Time (UTC)', export_class_name='TunableChallengeDateTuple', year=TunableRange(description="""
                                Year
                                """, tunable_type=int, default=2016, minimum=2014), month=TunableRange(description="""
                                Month
                                """, tunable_type=int, default=1, minimum=1, maximum=12), day=TunableRange(description="""
                                Day
                                """, tunable_type=int, default=1, minimum=1, maximum=31), hour=TunableRange(description="""
                                Hour (24-hour)
                                """, tunable_type=int, default=0, minimum=0, maximum=23), minute=TunableRange(description="""
                                Minute
                                """, tunable_type=int, default=0, minimum=0, maximum=59)), activity_icon=TunableIcon(description="""
                            Icon to display beside the activity progress bar.
                            """, allow_none=True), activity_progress_text=TunableLocalizedString(description="""
                            Status text for when the player is still making progress towards
                            the challenge goal.  This is currently displayed on a tooltip.
                            A CSS class of 'timeremaining' will have its color changed
                            when the event is close to ending.
                            The following tokens are available:
                            0 - Number: Current collection progress, if available.
                            1 - Number: Collection goal, if available.
                            2 - Number: Hours remaining.
                            3 - Number: Days remaining.
                            """, allow_none=True), activity_progress_icon=TunableIcon(description="""
                            Icon to be paired with the progress text.
                            """, allow_none=True), activity_complete_text=TunableLocalizedString(description="""
                            Status text for when the player has met the challenge goal.
                            This is currently displayed on a tooltip.
                            If not specified, the in-progress text will be used.
                            A CSS class of 'timeremaining' will have its color changed
                            when the event is close to ending.
                            The following tokens are available (same as the in-progress text):
                            0 - Number: Current collection progress, if available.
                            1 - Number: Collection goal, if available.
                            2 - Number: Hours remaining.
                            3 - Number: Days remaining.
                            """, allow_none=True), activity_complete_icon=TunableIcon(description="""
                            Icon to be paired with the challenge complete text.
                            If not specified, the in-progress icon will be used.
                            """, allow_none=True), community_progress_text=TunableLocalizedString(description="""
                            Status text describing the community's progress.
                            This is currently displayed on a tooltip.
                            This text is displayed even when challenges do not have
                            community goals.
                            Two Number tokens are available:
                            0 - Current community collection progress.
                            1 - Community collection goal, if any.
                            """, allow_none=True), community_progress_icon=TunableIcon(description="""
                            Icon to be paired with the community status text.
                            """, allow_none=True), community_complete_text=TunableLocalizedString(description="""
                            Status text for when the community has met the challenge goal.
                            This text is only used when a goal is defined.
                            If not specified, the in-progress status text will be used.
                            Two Number tokens are available:
                            0 - Current community collection progress.
                            1 - Community collection goal, if any.
                            """, allow_none=True), community_complete_icon=TunableIcon(description="""
                            Icon to be paired with the community challenge complete text.
                            """, allow_none=True), community_goal_amount=Tunable(description="""
                            Optional collection goal for the community to reach.
                            """, tunable_type=int, default=0)), collection_id=TunableEnumEntry(description="""
                        A CollectionIdentifier that is associated with this
                        challenge. This is used by the UI to tie a collectible 
                        with this challenge.
                        
                        Use the default of Unindentified for challenges that
                        aren't associated with a particular collection.
                        """, tunable_type=CollectionIdentifier, default=CollectionIdentifier.Unindentified, export_modes=ExportModes.All), reward_items=TunableList(description="""
                        A list of tuples that describe rewards for challenge.
                        """, tunable=TunableTuple(description="""
                            A tuple that contains data for a challenge reward item.
                            """, export_class_name='TunableChallengeRewardTuple', reward_icon=TunableResourceKey(description="""
                                The icon of reward item.
                                """, resource_types=sims4.resources.CompoundTypes.IMAGE), reward_name=TunableLocalizedString(description="""
                                The name of reward item.
                                """, allow_none=True))))), challenge_subtitle=TunableLocalizedString(description="""
                The subtitle text to be displayed in notification UI.
                """, allow_none=True), challenge_title=TunableLocalizedString(description="""
                The title text to be displayed in notification UI.
                """, allow_none=True), switch_name=Tunable(description="""
                Server switch name to check whether challenge is active.
                """, tunable_type=str, default='', allow_empty=True)), export_modes=(ExportModes.ClientBinary,))
    PLATFORM_STRING_REPLACEMENTS = TunableList(description="""
        A list of strings that will be swapped out when in use on different 
        platforms. Each entry contains the original and replacement LocKey, the platforms
        to perform the swap on, and the input method that is in use when the
        LocKey is used.
        """, tunable=TunableTuple(original_string=TunableLocalizedString(description="""
                The string that will be replaced or ignored.
                """), replacement_string=OptionalTunable(description="""
                The string that will be used in place of original_string. If
                omitted, original_string will simply be ignored entirely.
                """, tunable=TunableLocalizedString()), platform=TunableEnumEntry(description="""
                The platforms on which the string will be replaced.
                """, tunable_type=Platform, default=Platform.CONSOLE), input_method=TunableEnumEntry(description="""
                The input method that should be in use when attempting to replace
                the original_string.
                """, tunable_type=InputMethod, default=InputMethod.ANY), export_modes=ExportModes.ClientBinary, export_class_name='PlatformStringReplacementTuple'))
    SCALING = TunableList(description="""
        Defines a min/max ui scaling value for a screen resolution.
        """, tunable=TunableTuple(screen_width=Tunable(description="""
                Provide an integer value.
                """, tunable_type=int, default=0), screen_height=Tunable(description="""
                Provide an integer value.
                """, tunable_type=int, default=0), scale_max=Tunable(description="""
                Provide a float value.
                """, tunable_type=float, default=1), scale_min=Tunable(description="""
                Provide a float value.
                """, tunable_type=float, default=1), export_modes=ExportModes.ClientBinary, export_class_name='UIScaleTuple'))
    MAIN_MENU_PLAY_TEXT = TunableMapping(description="""
        Defines text strings which can be shown under the play/new game button on the main menu.
        A message will be randomly selected from a named group.
        """, key_type=Tunable(description="""
            Name of the group these messages are assigned to.
            """, tunable_type=str, default=''), value_type=TunableList(description="""
            List of main menu play texts.
            """, tunable=TunableTuple(description="""
                Defines a main menu play button message.
                """, text=TunableLocalizedString(description="""
                    String to display.
                    """, allow_none=False), export_modes=ExportModes.ClientBinary, export_class_name='MainMenuPlayText')), export_modes=ExportModes.ClientBinary, tuple_name='MainMenuPlayTextMap')
    ENGAGEMENT_MESSAGES = TunableMapping(description="""
        Defines offline engagement messages on the main menu, keyed by destination name.
        Maps as a subset of values for the UMMainMenuTemplateData class in as3.un
        """, key_type=Tunable(description="""
            Name of the destination these messages are assigned to.
            """, tunable_type=str, default=''), value_type=TunableList(description="""
            List of engagement messages for a destination.
            """, tunable=TunableTuple(description="""
                Defines an engagement message.
                """, layout=Tunable(description="""
                    Layout id, integer value.
                    """, tunable_type=int, default=1), layout_position=TunableRange(description="""
                    0 = single large, 1 = left, 2 = right, 3 = middle
                    """, tunable_type=int, default=0, minimum=0, maximum=3), layout_size=TunableRange(description="""
                    0 = large, 1 = medium, 2 = small
                    """, tunable_type=int, default=0, minimum=0, maximum=2), message_type=Tunable(description="""
                    Message type.
                    """, tunable_type=str, default='Message', allow_empty=True), image=TunableResourceKey(description="""
                    The main image displayed on the message
                    """, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=True), title_text=TunableLocalizedString(description="""
                    String to display for the title of the message
                    """, allow_none=True), description_text=TunableLocalizedString(description="""
                    String to display for the description of the message
                    """, allow_none=True), button_text=TunableLocalizedString(description="""
                    Optional string to display on the cta button
                    """, allow_none=True), button_cta_url=Tunable(description="""
                    Url for when cta button is pressed. If button_text is defined
                    this should also be defined.
                    """, tunable_type=str, default='', allow_empty=True), link_cta_url=Tunable(description="""
                    Optional url for when a link in the description is pressed
                    """, tunable_type=str, default='', allow_empty=True), video_url=Tunable(description="""
                    Optional url for when video button is pressed
                    """, tunable_type=str, default='', allow_empty=True), child_friendly=Tunable(description="""
                    When true this message can be shown to children
                    """, tunable_type=bool, default=False), export_modes=ExportModes.ClientBinary, export_class_name='UIEngagementMessage')), export_modes=ExportModes.ClientBinary, tuple_name='UIEngagementMessageMap')
    CG_CHALLENGE_DATAS = TunableList(description="""
        A list of a challenge's data.
        """, tunable=TunableTuple(cg_challenge_hashtag=TunableLocalizedString(description="""
                Hashtag of this challenge
                """), cg_challenge_name=TunableLocalizedString(description="""
                Name of this challenge
                """), export_modes=ExportModes.ClientBinary, export_class_name='CGChallengeTuning'))
    DEFAULT_OVERLAY_MAP = TunableMapping(description="""
        This is a mapping of MapOverlayEnum -> List of MapOverlayEnums. The key
        is used as the layer to be shown when no other overlays are present.
        The value is a list of overlay types that would result in the default
        layer being turned off if both are active.
        """, key_type=TunableEnumEntry(description="""
            This is the OverlayType that acts as the default for the grouping
            of OverlayTypes.
            """, tunable_type=MapOverlayEnum, default=MapOverlayEnum.NONE), value_type=TunableList(description="""
            A list of OverlayTypes, that if turned on would result in the
            default OverlayType being shut off.
            """, tunable=TunableEnumEntry(description="""
                The OverlayType that causes the default value to turn off.
                """, tunable_type=MapOverlayEnum, default=MapOverlayEnum.NONE)), export_modes=ExportModes.All, tuple_name='OverlayDefaultData')
    BRANDED_TAG_DATA = TunableList(description="""
        A list of tag to data used to show a branded logo on the item
        """, tunable=TunableTuple(description="""
            Tuning for branded logo to use.
            """, tag=TunableTag(description="""
                Tag to use for the brand to be displayed
                """), icon=TunableIcon(description="""
                Icon to be displayed on the item
                """), background_type=TunableEnumEntry(description="""
                Background to be used for it
                """, tunable_type=BrandedLogoBackground, default=BrandedLogoBackground.LIGHT), style=TunableEnumEntry(description="""
                The style that defines where in the thumbnail we place this branding.
                """, tunable_type=BrandedStyle, default=BrandedStyle.TOP_WIDE), tooltip_title=OptionalTunable(TunableLocalizedString(description="""
                Title for the tooltip shown when hovering the brand icon.
                """)), tooltip_text=OptionalTunable(TunableLocalizedString(description="""
                Text for the tooltip shown when hovering the brand icon.
                """)), export_class_name='BrandedTagEntry'), export_modes=ExportModes.ClientBinary)
    OFFLINE_IMAGE_LOADING_SCREENS = TunableList(description="""
        List of offline image loading screen data
        """, tunable=TunableTuple(description="""
            Defines an image loading screen
            """, image=TunableResourceKey(description="""
                The main image displayed on the message
                """, resource_types=sims4.resources.CompoundTypes.IMAGE, allow_none=False), packId=TunableEnumEntry(description="""
                Which Pack Id this image references to. Base Game if it is not from a DLC.
                """, tunable_type=Pack, default=Pack.BASE_GAME), export_modes=ExportModes.ClientBinary, export_class_name='UIImageLoadingScreen'))
    CHEAT_SHEET_TUNING = TunableList(description="""
        The entire set of cheat sheet hints. We iterate over this, checking each item
        against its tests to determine which should be visible.
        """, tunable=TunableTuple(control_elements=TunableList(description="""
                List of elements that define this control item, which may be either names of Keyframes, 
                or strings to display in this line item on the Cheat Sheet
                """, tunable=TunableVariant(description="""
                    Either a string that defines a keyframe, or a localized string to display
                    """, keyframe_icon=TunableTuple(description="""
                        """, keyframe_string=Tunable(description="""
                            When variant is this type, defines the keyframe in CheatSheetIcon in GuiComponentLibrary.fla
                            to display                  
                            """, tunable_type=str, default=None), locked_args={'cheat_sheet_element_type': CheatSheetElementType.KEYFRAME}, export_modes=ExportModes.ClientBinary, export_class_name='CheatSheetElementKeyframeTuning'), string_control=TunableTuple(description="""
                    
                        """, localized_string=TunableLocalizedStringFactory(description="""
                            When variant is this type, specifies the localized string to display in this element
                            """), locked_args={'cheat_sheet_element_type': CheatSheetElementType.LOCALIZED_STRING}, export_modes=ExportModes.ClientBinary, export_class_name='CheatSheetElementControlStringTuning')), export_modes=ExportModes.ClientBinary), item_description=TunableLocalizedStringFactory(description="""
                Localized text to display next to to the icon
                """), conditions=TunableList(tunable=TunableEnumEntry(description="""
                    Set of conditions that, when true, activate this item in the list.
                    EG, TS3_CAMERA_ACTIVE + IN_LIVE_MODE will be visible when the TS3 camera
                    is active and the user is in Live Mode, and invisible if either of those aren't true                                
                    """, default=CheatSheetMode.INVALID, invalid_enums=(CheatSheetMode.INVALID,), tunable_type=CheatSheetMode)), export_modes=ExportModes.ClientBinary, export_class_name='CheatSheetItemTuning'))
    REGION_TUNING_NAME_MAP = None
    __annotations__['REGION_TUNING_NAME_MAP'] = 'dict[Region, TunableLocalizedString]'

    @classmethod
    def get_region_name_from_region(cls, region:'Region') -> 'Optional[TunableLocalizedString]':
        if not cls.REGION_TUNING_NAME_MAP:
            cls.REGION_TUNING_NAME_MAP = {}
            for pack_specific_data in cls.PACK_SPECIFIC_DATA.values():
                for region_data in pack_specific_data.region_list:
                    region_instance = Region.REGION_DESCRIPTION_TUNING_MAP.get(region_data.region_resource)
                    if region_instance is not None:
                        cls.REGION_TUNING_NAME_MAP[region_instance] = region_data.region_name
        return cls.REGION_TUNING_NAME_MAP.get(region)

