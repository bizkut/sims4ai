# Decompiled with unpyc3
from audio.primitive import TunablePlayAudioAllPacks
from bucks.bucks_enums import BucksType
from business.advertising_configuration import AdvertisingConfiguration
from business.business_employee_tuning import TunableBusinessEmployeeDataSnippet
from business.business_enums import BusinessEmployeeType, BusinessCustomerStarRatingBuffBuckets, BusinessAdvertisingType, BusinessQualityType, FirstTimeMessageType
from business.business_funds import BusinessFundsCategory
from business.business_tuning import TunableStarRatingVfxMapping
from guidance.guidance_tip_enums import GuidancePack
from interactions.utils.tunable_icon import TunableIconAllPacks, TunableIcon
from objects.lighting.lighting_utils import LightingHelper
from sims4 import math
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactoryVariant, TunableLocalizedStringFactory
from sims4.resources import Types
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableRange, TunableResourceKey, TunableList, TunableTuple, OptionalTunable, TunableReference, TunableSet, Tunable, TunablePackSafeReference, TunableInterval, TunableEnumWithFilter, TunableSimMinute
from sims4.tuning.tunable_base import GroupNames, ExportModes, EnumBinaryExportType
from tunable_time import TunableTimeSpan
from tutorials.tutorial_tip_enums import TutorialTipUiElement
from ui.screen_slam import TunableScreenSlamSnippet
from ui.ui_dialog import UiDialogOkCancel
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
from vfx import PlayEffect
import services
import sims4.resources
import tag
logger = sims4.log.Logger('Business', default_owner='trevor')

class Business(metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.BUSINESS)):
    INSTANCE_TUNABLES = {'employee_data_map': TunableMapping(description="""
            The mapping between Business Employee Type and the Employee Data for
            that type.
            """, key_type=TunableEnumEntry(description="""
                The Business Employee Type that should get the specified Career.
                """, tunable_type=BusinessEmployeeType, default=BusinessEmployeeType.INVALID, invalid_enums=(BusinessEmployeeType.INVALID,)), value_type=TunableBusinessEmployeeDataSnippet(description="""
                The Employee Data for the given Business Employee Type.
                """), tuning_group=GroupNames.EMPLOYEES), 'npc_starting_funds': TunableRange(description="""
            The amount of money an npc-owned store will start with in their
            funds. Typically should be set to the same cost as the interaction
            to buy the business.
            """, tunable_type=int, default=0, minimum=0, tuning_group=GroupNames.CURRENCY), 'registration_fee': Tunable(description="""
            The Fee to purchase a brand new business.
            """, tunable_type=int, default=0, tuning_group=GroupNames.CURRENCY, export_modes=ExportModes.ClientBinary), 'opening_fee': Tunable(description="""
            Opening a business costs a tunable amount of Simoleons, 
            which is fictionally paying for a daily operating permit.
            """, tunable_type=int, default=0, tuning_group=GroupNames.CURRENCY, export_modes=ExportModes.All), 'funds_category_data': TunableMapping(description="""
            Data associated with specific business funds categories.
            """, key_type=TunableEnumEntry(description="""
                The funds category.
                """, tunable_type=BusinessFundsCategory, default=BusinessFundsCategory.NONE, invalid_enums=(BusinessFundsCategory.NONE,)), value_type=TunableTuple(description="""
                The data associated with this retail funds category.
                """, summary_dialog_entry=OptionalTunable(description="""
                    If enabled, an entry for this category is displayed in the
                    business' summary dialog.
                    """, tunable=TunableLocalizedString(description="""
                        The dialog entry for this retail funds category. This
                        string takes no tokens.
                        """))), tuning_group=GroupNames.CURRENCY), 'default_markup_multiplier': TunableRange(description="""
            The default markup multiplier for a new business. This must match a
            multiplier that's in the Markup Multiplier Data tunable. It's also
            possible for this to be less than 1, meaning the default \"markup\"
            will actually cause prices to be lower than normal.
            """, tunable_type=float, default=1.25, minimum=math.EPSILON, tuning_group=GroupNames.CURRENCY), 'advertising_name_map': TunableMapping(description="""
            The mapping between advertising enum and the name used in the UI for
            that type.
            """, key_name='advertising_enum', key_type=TunableEnumEntry(description="""
                The Advertising Type.
                """, tunable_type=BusinessAdvertisingType, default=BusinessAdvertisingType.INVALID, invalid_enums=(BusinessAdvertisingType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), value_name='advertising_name', value_type=TunableLocalizedString(description="""
                The name of the advertising type used in the UI.
                """), tuple_name='AdvertisingEnumDataMappingTuple', tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'advertising_type_sort_order': TunableList(description="""
            Sort order for the advertising types in the UI
            """, tunable=TunableEnumEntry(description="""
                The Advertising Type.
                """, tunable_type=BusinessAdvertisingType, default=BusinessAdvertisingType.INVALID, invalid_enums=(BusinessAdvertisingType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), unique_entries=True, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'quality_settings': TunableList(description="""
            Tunable Business quality settings.  
            
            Quality type can be interpreted in different ways 
            by specific businesses, and can be used for tests.
            
            These are quality settings that are exported to the client.
            
            The order in this list should be the order we want them displayed
            in the UI.
            """, tunable=TunableTuple(quality_type=TunableEnumEntry(description="""
                    The quality Type.
                    """, tunable_type=BusinessQualityType, default=BusinessQualityType.INVALID, invalid_enums=(BusinessQualityType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), quality_name=TunableLocalizedString(description="""
                    The name of the quality type used in the UI.
                    """), export_class_name='QualitySettingsData'), tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'show_settings_button': OptionalTunable(description="""
            If enabled, this business type will show the settings button with 
            the tuned tooltip text. If disabled, this business type won't show
            the settings button.
            """, tunable=TunableLocalizedString(description="""
                The tooltip to show on the settings button when it is shown
                for this business type.
                """), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'business_summary_tooltip': OptionalTunable(description="""
            If enabled, allows tuning a business summary tooltip. If disabled, no
            tooltip will be used or displayed by the UI.
            """, tunable=TunableLocalizedString(description="""
                The tooltip to show on the business panel.
                """), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'show_sell_button': Tunable(description="""
            If checked, the sell button will be shown in the business panel if
            the business is on the active lot. If left unchecked, the sell button
            won't be shown on the business panel at all.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'show_employee_button': Tunable(description='\n            ', tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'tab_button_icon': TunableResourceKey(description="""
            Tab icon for HouseholdInfoVenuePanel (A.k.a. Business Panel).
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'alert_enabled': Tunable(description="""
            Whether the alert icon is enabled for the button in the business panel
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'associated_guidance': OptionalTunable(description="""
            If enabled, exposes business to Guidance system.
            """, tunable=TunableEnumEntry(description="""
                The type of guidance associated with this business in the business panel.
                """, tunable_type=GuidancePack, default=GuidancePack.BASE_GAME), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'buy_business_dropdown_data': OptionalTunable(description="""
            Tuning for buying a new business of this type in the single venue dropdown.
            """, tunable=TunableTuple(description="""
                The type of guidance associated with this business in the business panel.
                """, icon=TunableResourceKey(description="""
                    Tab icon for the entry in the dropdown.
                    """, resource_types=sims4.resources.CompoundTypes.IMAGE), text=TunableLocalizedString(description="""
                    The text to show for the entry in the drop down.
                    """), export_class_name='BuyBusinessDropdownData', export_modes=ExportModes.ClientBinary), tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'tutorial_panel_element': TunableEnumEntry(description="""
            The tutorial element for this business's panel in the business panel.
            """, tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'tutorial_button_element': TunableEnumEntry(description="""
            The tutorial element for this businesses button in the business panel.
            """, tunable_type=TutorialTipUiElement, default=TutorialTipUiElement.UI_INVALID, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'default_quality': OptionalTunable(description="""
            The default quality type for the business.""", tunable=TunableEnumEntry(tunable_type=BusinessQualityType, default=BusinessQualityType.INVALID, invalid_enums=(BusinessQualityType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), disabled_value=BusinessQualityType.INVALID, tuning_group=GroupNames.BUSINESS), 'quality_unlock_perk': OptionalTunable(description="""
            Reference to a perk that, if unlocked, allow the player to adjust
            the quality type specific to this business.
            """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)), tuning_group=GroupNames.BUSINESS), 'advertising_configuration': AdvertisingConfiguration.TunableFactory(description="""
            Tunable Business advertising configuration.
            """, tuning_group=GroupNames.BUSINESS), 'markup_multiplier_data': TunableList(description="""
            A list of markup multiplier display names and the actual multiplier
            associated with that name. This is used for sending the markup
            information to the UI.
            """, tunable=TunableTuple(description="""
               A tuple of the markup multiplier display name and the actual
               multiplier associated with that display name.
               """, name=TunableLocalizedString(description="""
                   The display name for this markup multiplier. e.g. a
                   multiplier of 1.2 will have \"20 %\" tuned here.
                   """), markup_multiplier=TunableRange(description="""
                    The multiplier associated with this display name.
                    """, tunable_type=float, default=1, minimum=math.EPSILON), export_class_name='MarkupMultiplierData'), tuning_group=GroupNames.CURRENCY, export_modes=ExportModes.All), 'star_rating_to_screen_slam_map': TunableMapping(description="""
            A mapping of star ratings to screen slams.
            Screen slams will be triggered when the rating increases to a new
            whole value.
            """, key_type=int, value_type=TunableScreenSlamSnippet(), key_name='star_rating', value_name='screen_slam', tuning_group=GroupNames.BUSINESS), 'star_rating_screen_slam_cooldown': TunableTimeSpan(description="""
            Duration of the cooldown between screen slams for the same star rating.
            """, tuning_group=GroupNames.BUSINESS), 'star_rating_to_notification_map': TunableMapping(description="""
            A mapping of star ratings to notification.
            Notification will be triggered when the rating changes to a new
            whole value.
            
            For standard businesses uses a SingleSimResolver where:
            Actor participant is active sim.
            Actor Household (Additional participant) is Household that owns the business.
            PickedZoneId (additional participant) is zone ID of the businesses zone.
            
            For Rental Unit Businesses uses a SingleSimAndHouseholdResolver where:
            Actor participant is active sim.
            Actor Household (Additional participant) is Household that owns the business.
            Target Household is tenant household.
            PickedZoneId (additional participant) is zone ID of the businesses zone.
            """, key_type=int, value_type=TunableUiDialogNotificationSnippet(), key_name='star_rating', value_name='notification', tuning_group=GroupNames.BUSINESS), 'star_rating_notification_cooldown': TunableTimeSpan(description="""
            Duration of the cooldown between notifications for the same star rating.
            """, tuning_group=GroupNames.BUSINESS), 'first_time_notifications': TunableMapping(description="""
            Notifications that are only sent the first time the trigger occurs in a save.
            
            For standard businesses uses a SingleSimResolver where:
            Actor participant is active sim.
            Actor Household (Additional participant) is Household that owns the business.
            PickedZoneId (additional participant) is zone ID of the businesses zone.
            
            For Rental Unit Businesses uses a SingleSimAndHouseholdResolver where:
            Actor participant is active sim.
            Actor Household (Additional participant) is Household that owns the business.
            Target Household is tenant household.
            PickedZoneId (additional participant) is zone ID of the businesses zone.
            """, key_type=TunableEnumEntry(description="""
                The type of first time notification.
                """, tunable_type=FirstTimeMessageType, default=FirstTimeMessageType.INVALID, invalid_enums=(FirstTimeMessageType.INVALID,)), value_type=TunableUiDialogNotificationSnippet(), key_name='message_type', value_name='notification', tuning_group=GroupNames.BUSINESS), 'show_empolyee_skill_level_up_notification': Tunable(description="""
            If true, skill level up notifications will be shown for employees.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.EMPLOYEES), 'bucks': TunableEnumEntry(description="""
            The Bucks Type this business will use for Perk unlocks.
            """, tunable_type=BucksType, default=BucksType.INVALID, invalid_enums=(BucksType.INVALID,), tuning_group=GroupNames.CURRENCY, export_modes=ExportModes.All), 'vfx_buff_bucket_cooldown': TunableSimMinute(description="""
            Duration of the cooldown between two vfx related to buff buckets.
            """, default=0, minimum=0, tuning_group=GroupNames.BUSINESS), 'off_lot_star_rating_decay_multiplier_perk': OptionalTunable(description="""
            If enabled, allows the tuning of a perk which can adjust the off-lot star rating decay.
            """, tunable=TunableTuple(description="""
                The off lot star rating decay multiplier tuning.
                """, perk=TunableReference(description="""
                    The perk that will cause the multiplier to be applied to the
                    star rating decay during off-lot simulations.
                    """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)), decay_multiplier=TunableRange(description="""
                    If the household has the specified perk, the off-lot star
                    rating decay rate will be multiplied by this value.
                    """, tunable_type=float, default=1.1, minimum=0)), tuning_group=GroupNames.OFF_LOT), 'manage_outfit_affordances': TunableSet(description="""
            A list of affordances that are shown when the player clicks on the
            Manage Outfits button.
            """, tunable=TunableReference(description="""
                An affordance shown when the player clicks on the Manage Outfits
                button.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True), tuning_group=GroupNames.EMPLOYEES), 'employee_training_buff_tag': TunableEnumWithFilter(description="""
            A tag to indicate a buff is used for employee training.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,), filter_prefixes=('buff',), pack_safe=True, tuning_group=GroupNames.EMPLOYEES), 'customer_buffs_to_save_tag': TunableEnumWithFilter(description="""
            All buffs with this tag will be saved and reapplied to customer sims
            on load.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,), filter_prefixes=('buff',), pack_safe=True, tuning_group=GroupNames.CUSTOMER), 'customer_buffs_to_remove_tags': TunableSet(description="""
            Tags that indicate which buffs should be removed from customers when
            they leave the business.
            """, tunable=TunableEnumWithFilter(description="""
                A tag that indicates a buff should be removed from the customer
                when they leave the business.
                """, tunable_type=tag.Tag, default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,), filter_prefixes=('buff',), pack_safe=True), tuning_group=GroupNames.CUSTOMER), 'current_business_lot_transfer_dialog_entry': TunableLocalizedString(description="""
            This is the text that will show in the funds transfer dialog drop
            down for the current lot if it's a business lot. Typically, the lot
            name would show but if the active lot is a business lot it makes
            more sense to say something along the lines of
            \"Current Retail Lot\" or \"Current Restaurant\" instead of the name of the lot.
            """, tuning_group=GroupNames.UI), 'open_business_notification': TunableUiDialogNotificationSnippet(description="""
            The notification that shows up when the player opens the business.
            We need to trigger this from code because we need the notification
            to show up when we open the store through the UI or through an
            Interaction.
            """, tuning_group=GroupNames.UI), 'no_way_to_make_money_notification': TunableUiDialogNotificationSnippet(description="""
            The notification that shows up when the player opens a store that has no
            way of currently making money (e.g. retail store having no items set for
            sale or restaurants having nothing on the menu). It will replace the
            Open Business Notification.
            """, tuning_group=GroupNames.UI), 'audio_sting_open': TunablePlayAudioAllPacks(description="""
            The audio sting to play when the store opens.
            """, tuning_group=GroupNames.UI), 'audio_sting_close': TunablePlayAudioAllPacks(description="""
            The audio sting to play when the store closes.
            """, tuning_group=GroupNames.UI), 'sell_store_dialog': UiDialogOkCancel.TunableFactory(description="""
            This dialog is to confirm the sale of the business.
            """, tuning_group=GroupNames.UI), 'sell_store_dialog_property_owner_tenant': UiDialogOkCancel.TunableFactory(description="""
            This dialog is to confirm the sale of a Residential Rental that is occupied
            by the property owner.
            """, tuning_group=GroupNames.UI), 'lighting_helper_open': LightingHelper.TunableFactory(description="""
            The lighting helper to execute when the store opens.
            e.g. Turn on all neon signs.
            """, tuning_group=GroupNames.TRIGGERS), 'lighting_helper_close': LightingHelper.TunableFactory(description="""
            The lighting helper to execute when the store closes.
            e.g. Turn off all neon signs.
            """, tuning_group=GroupNames.TRIGGERS), 'min_and_max_star_rating': TunableInterval(description="""
            The lower and upper bounds for a star rating. This affects both the
            customer star rating and the overall business star rating.
            """, tunable_type=float, default_lower=1, default_upper=5, tuning_group=GroupNames.BUSINESS), 'min_and_max_star_rating_value': TunableInterval(description="""
            The minimum and maximum star rating value for this business.
            """, tunable_type=float, default_lower=0, default_upper=100, tuning_group=GroupNames.BUSINESS), 'star_rating_value_to_user_facing_rating_curve': TunableCurve(description="""
           Curve that maps star rating values to the user-facing star rating.
           """, x_axis_name='Star Rating Value', y_axis_name='User-Facing Star Rating', tuning_group=GroupNames.BUSINESS), 'default_business_star_rating_value': TunableRange(description="""
            The star rating value a newly opened business will begin with. Keep in mind, this is not the actual star rating. This is the value which maps to a rating using 
            """, tunable_type=float, default=1, minimum=0, tuning_group=GroupNames.BUSINESS), 'customer_rating_delta_to_business_star_rating_value_change_curve': TunableCurve(description="""
            When a customer is done with their meal, we will take the delta
            between their rating and the business rating and map that to an
            amount it should change the star rating value for the restaurant.
            
            For instance, the business has a current rating of 3 stars and the
            customer is giving a rating of 4.5 stars. 4.5 - 3 = a delta of 1.5.
            That 1.5 will map, on this curve, to the amount we should adjust the
            star rating value for the business.
            """, x_axis_name='Customer Rating to Business Rating Delta (restaurant rating - customer rating)', y_axis_name='Business Star Rating Value Change', tuning_group=GroupNames.BUSINESS), 'default_customer_star_rating': TunableRange(description="""
            The star rating a new customer starts with.
            """, tunable_type=float, default=3, minimum=0, tuning_group=GroupNames.CUSTOMER), 'customer_always_get_starting_star_value': Tunable(description="""
            If enabled, the customer's total bucket value will add the starting star value corresponding to default_customer_star_rating
            """, tunable_type=bool, default=False, tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_buff_bucket_data': TunableMapping(description="""
            A mapping from Business Customer Star Rating Buff Bucket to the data
            associated with the buff bucker for this business.
            
            Each buff bucket has a minimum, median, and maximum value. For every
            buff a customer has that falls within a buff bucket, that buff's
            Buff Bucket Delta is added to that bucket's totals. The totals are
            clamped between -1 and 1 and interpolated against the
            minimum/medium/maximum value for their associated buckets. All of
            the final values of the buckets are added together and that value is
            used in the Customer Star Buff Bucket To Rating Curve to determine
            the customer's final star rating of this business.
            
            For instance, assume a buff bucket has a minimum value of -200, median of 0,
            and maximum of 100, and the buff bucket's clamped total is 0.5, the actual
            value of that bucket will be 50 (half way, or 0.5, between 0 and
            100). If, however, the bucket's total is -0.5, we'd interpolate
            between the bucket's minimum value, -200, and median value, 0, to arrive at a
            bucket value of -100.
            """, key_name='Star_Rating_Buff_Bucket', key_type=TunableEnumEntry(description="""
                The Business Customer Star Rating Buff Bucket enum.
                """, tunable_type=BusinessCustomerStarRatingBuffBuckets, default=BusinessCustomerStarRatingBuffBuckets.INVALID, invalid_enums=(BusinessCustomerStarRatingBuffBuckets.INVALID,)), value_name='Star_Rating_Buff_Bucket_Data', value_type=TunableTuple(description="""
                All of the data associated with a specific customer star rating
                buff bucket.
                """, bucket_value_minimum=Tunable(description="""
                    The minimum value for this bucket's values.
                    """, tunable_type=float, default=-100), positive_bucket_vfx=PlayEffect.TunableFactory(description="""
                    The vfx to play when positive change star value occurs. 
                    """), negative_bucket_vfx=PlayEffect.TunableFactory(description="""
                    The vfx to play when negative change star value occurs.
                    """), bucket_value_median=Tunable(description="""
                    The median/middle value for this bucket's values.
                    """, tunable_type=float, default=0), bucket_value_maximum=Tunable(description="""
                    The maximum value for this bucket's values.
                    """, tunable_type=float, default=100), bucket_icon=TunableIconAllPacks(description="""
                    The icon that represents this buff bucket.
                    """), bucket_positive_text=TunableLocalizedStringFactoryVariant(description="""
                    The possible text strings to show up when this bucket
                    results in a positive star rating.
                    """), bucket_negative_text=TunableLocalizedStringFactoryVariant(description="""
                    The possible text strings to show up when this bucket
                    results in a bad star rating.
                    """), bucket_excellence_text=TunableLocalizedStringFactoryVariant(description="""
                    The description text to use in the business summary panel if
                    this buff bucket is in the 'Excellence' section.
                    """), bucket_growth_opportunity_text=TunableLocalizedStringFactoryVariant(description="""
                    The description text to use in the business summary panel if
                    this buff bucket is in the 'Growth Opportunity' section.
                    """), bucket_growth_opportunity_threshold=TunableRange(description="""
                    The amount of score this bucket must be from the maximum to be
                    considered a growth opportunity. 
                    """, tunable_type=float, minimum=0, default=10), bucket_excellence_threshold=TunableRange(description="""
                    The amount of score this bucket must be before it is 
                    considered an excellent bucket
                    """, tunable_type=float, minimum=0, default=1), bucket_title=TunableLocalizedString(description="""
                    The name for this bucket.
                    """), bucket_hidden_review=Tunable(description="""
                    Review from this bucket will be hidden from end of day review report
                    """, tunable_type=bool, default=False)), tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_buff_data': TunableMapping(description="""
            A mapping of Buff to the buff data associated with that buff.
            
            Refer to the description on Customer Star Rating Buff Bucket Data
            for a detailed explanation of how this tuning works.
            """, key_name='Buff', key_type=TunableReference(description="""
                A buff meant to drive a customer's star rating for a business.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), class_restrictions=('Buff',), pack_safe=True), value_name='Buff Data', value_type=TunableTuple(description="""
                The customer star rating for this buff.
                """, buff_bucket=TunableEnumEntry(description="""
                    The customer star rating buff bucket associated with this buff.
                    """, tunable_type=BusinessCustomerStarRatingBuffBuckets, default=BusinessCustomerStarRatingBuffBuckets.INVALID, invalid_enums=(BusinessCustomerStarRatingBuffBuckets.INVALID,)), buff_bucket_delta=Tunable(description="""
                    The amount of change this buff should contribute to its bucket.
                    """, tunable_type=float, default=0), update_star_rating_on_add=Tunable(description="""
                    If enabled, the customer's star rating will be re-
                    calculated when this buff is added.
                    """, tunable_type=bool, default=True), update_star_rating_on_remove=Tunable(description="""
                    If enabled, the customer's star rating will be re-
                    calculated when this buff is removed.
                    """, tunable_type=bool, default=False), update_star_rating_on_customer_enter=Tunable(description="""
                    If enabled, the sim will check if the buff is present when he start being a customer
                    and adjust star rating
                    """, tunable_type=bool, default=False), ignore_remove=Tunable(description="""
                    If enabled, the buff won't decrease buff bucket value when it's remove from the sim
                    """, tunable_type=bool, default=False)), tuning_group=GroupNames.CUSTOMER), 'customer_star_buff_bucket_to_rating_curve': TunableCurve(description="""
            A mapping of the sum of all buff buckets for a single customer to
            the star rating for that customer.
            
            Refer to the description on Customer Star Rating Buff Bucket Data
            for a detailed explanation of how this tuning works.
            """, x_axis_name='Buff Bucket Total', y_axis_name='Star Rating', tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_vfx_increase_arrow': OptionalTunable(description="""
            The \"up arrow\" VFX to play when a customer's star rating goes up.
            These will play even if the customer's rating doesn't go up enough
            to trigger a star change.
            """, tunable=PlayEffect.TunableFactory(), tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_vfx_decrease_arrow': OptionalTunable(description="""
            The \"down arrow\" VFX to play when a customer's star rating goes
            down. These will play even if the customer's rating doesn't go down
            enough to trigger a star change.
            """, tunable=PlayEffect.TunableFactory(), tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_vfx_mapping': TunableStarRatingVfxMapping(description="""
            Maps the star rating for the customer to the persistent star effect
            that shows over their head.
            """, tuning_group=GroupNames.CUSTOMER), 'customer_final_star_rating_vfx': OptionalTunable(description="""
            The VFX to play when the customer is done and is submitting their
            final star rating to the business.
            """, tunable=PlayEffect.TunableFactory(), tuning_group=GroupNames.CUSTOMER), 'customer_final_vfx_satisfaction': TunableMapping(description="""
            The VFX to play when the customer is done and is submitting their
            final star rating to the business.
            Same thing than customer_final_star_rating_vfx but can choose a different VFX depending on the star ranking
            """, key_type=Tunable(description="""
                The current star rating for the customer.
                """, tunable_type=int, default=1), key_name='Star Rating', value_type=PlayEffect.TunableFactory(), value_name='Vfx', tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_leaving_loot_actions': TunableMapping(description="""
            The Loot actions that will be distribute when customer is leaving
            """, key_type=Tunable(description="""
                The current star rating for the customer.
                """, tunable_type=int, default=1), key_name='Star Rating', value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), value_name='Loot Actions', tuning_group=GroupNames.CUSTOMER), 'customer_max_star_rating_vfx': OptionalTunable(description="""
            The VFX to play when the customer hits the maximum star rating.
            """, tunable=PlayEffect.TunableFactory(), tuning_group=GroupNames.CUSTOMER), 'customer_star_rating_statistic': TunablePackSafeReference(description="""
            The statistic on a customer Sim that represents their current star
            rating.
            """, manager=services.get_instance_manager(Types.STATISTIC), allow_none=True, tuning_group=GroupNames.CUSTOMER), 'buy_business_lot_affordance': TunableReference(description="""
            The affordance to buy a lot for this type of business.
            """, manager=services.get_instance_manager(Types.INTERACTION), tuning_group=GroupNames.UI), 'initial_funds_transfer_amount': TunableRange(description="""
            The amount to default the funds transfer dialog when a player
            initially buys this business.
            """, tunable_type=int, minimum=0, default=2500, tuning_group=GroupNames.CURRENCY), 'register_business_affordance': TunableReference(description="""
        The affordance to register a business. Used for business not connected to a lot but a sim.
        """, manager=services.get_instance_manager(Types.INTERACTION), tuning_group=GroupNames.UI, allow_none=True), 'summary_dialog_icon': TunableIcon(description="""
            The Icon to show in the header of the dialog.
            """, tuning_group=GroupNames.UI), 'summary_dialog_subtitle': TunableLocalizedString(description="""
            The subtitle for the dialog. The main title will be the store's name.
            """, tuning_group=GroupNames.UI), 'summary_dialog_transactions_header': TunableLocalizedString(description="""
            The header for the 'Items Sold' line item. By design, this should say
            something along the lines of 'Items Sold:' or 'Transactions:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_transactions_text': TunableLocalizedStringFactory(description="""
            The text in the 'Items Sold' line item. By design, this should say
            the number of items sold.
            {0.Number} = number of items sold since the store was open
            i.e. {0.Number}
            """, tuning_group=GroupNames.UI), 'summary_dialog_cost_of_ingredients_header': TunableLocalizedString(description="""
            The header for the 'Cost of Ingredients' line item. By design, this
            should say something along the lines of 'Cost of Ingredients:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_cost_of_ingredients_text': TunableLocalizedStringFactory(description="""
            The text in the 'Cost of Ingredients' line item. {0.Number} = the
            amount of money spent on ingredients.
            """, tuning_group=GroupNames.UI), 'summary_dialog_food_profit_header': TunableLocalizedString(description="""
            The header for the 'Food Profits' line item. This line item is the
            total revenue minus the cost of ingredients. By design, this should
            say something along the lines of 'Food Profits:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_food_profit_text': TunableLocalizedStringFactory(description="""
            The text in the 'Food Profits' line item. {0.Number} = the amount of
            money made on food.
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_owed_header': TunableLocalizedString(description="""
            The header text for the 'Wages Owned' line item. By design, this
            should say 'Wages Owed:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_owed_text': TunableLocalizedStringFactory(description="""
            The text in the 'Wages Owed' line item. By design, this should say the
            number of hours worked and the price per hour.
            {0.Number} = number of hours worked by all employees
            {1.Money} = amount employees get paid per hour
            i.e. {0.Number} hours worked x {1.Money}/hr
            """, tuning_group=GroupNames.UI), 'summary_dialog_payroll_header': TunableLocalizedStringFactory(description="""
            The header text for each unique Sim on payroll. This is provided one
            token, the Sim.
            """, tuning_group=GroupNames.UI), 'summary_dialog_payroll_text': TunableLocalizedStringFactory(description="""
            The text for each job that the Sim on payroll has held today. This is
            provided three tokens: the career level name, the career level salary,
            and the total hours worked.
            
            e.g.
             {0.String} ({1.Money}/hr) * {2.Number} {S2.hour}{P2.hours}
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_advertising_header': TunableLocalizedString(description="""
            The header text for the 'Advertising' line item. By design, this
            should say 'Advertising Spent:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_advertising_text': TunableLocalizedStringFactory(description="""
            The text in the 'Advertising' line item. By design, this should say the
            amount spent on advertising
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_net_profit_header': TunableLocalizedString(description="""
            The header text for the 'Net Profit' line item. By design, this
            should say 'Net Profit:'
            """, tuning_group=GroupNames.UI), 'summary_dialog_wages_net_profit_text': TunableLocalizedStringFactory(description="""
            The text in the 'Net Profit' line item. By design, this should say the
            total amount earnt so far in this shift
            """, tuning_group=GroupNames.UI), 'grand_opening_notification': OptionalTunable(description="""
            If enabled, allows a notification to be tuned that will show only
            the first time you arrive on your business lot.
            """, tunable=TunableUiDialogNotificationSnippet(), tuning_group=GroupNames.UI), 'business_icon': TunableIcon(description="""
            The Icon to show in the header of the dialog.
            """, tuning_group=GroupNames.UI), 'star_rating_to_customer_count_curve': TunableCurve(description="""
            A curve mapping of current star rating of the restaurant to the base
            number of customers that should come per interval.
            """, x_axis_name='Star Rating', y_axis_name='Base Customer Count', tuning_group=GroupNames.CUSTOMER), 'time_of_day_to_customer_count_multiplier_curve': TunableCurve(description="""
            A curve that lets you tune a specific customer multiplier based on the 
            time of day. 
            
            Time of day should range between 0 and 23, 0 being midnight.
            """, tuning_group=GroupNames.CUSTOMER, x_axis_name='time_of_day', y_axis_name='customer_multiplier'), 'off_lot_customer_count_multiplier': TunableRange(description="""
            This value will be multiplied by the Base Customer Count (derived
            from the Star Rating To Customer Count Curve) to determine the base
            number of customers per hour during off-lot simulation.
            """, tunable_type=float, minimum=0, default=0.5, tuning_group=GroupNames.OFF_LOT), 'off_lot_customer_count_penalty_multiplier': TunableRange(description="""
            A penalty multiplier applied to the off-lot customer count. This is
            applied after the Off Lot Customer Count Multiplier is applied.
            """, tunable_type=float, default=0.2, minimum=0, tuning_group=GroupNames.OFF_LOT), 'off_lot_chance_of_star_rating_increase': TunableRange(description="""
            Every time we run offlot simulations, we'll use this as the chance
            to increase in star rating instead of decrease.
            """, tunable_type=float, default=0.1, minimum=0, tuning_group=GroupNames.OFF_LOT), 'off_lot_star_rating_decay_per_hour_curve': TunableCurve(description="""
            Maps the current star rating of the business to the decay per hour
            of star rating value. This value will be added to the current star
            rating value so use negative numbers to make the rating decay.
            """, x_axis_name='Business Star Rating', y_axis_name='Off-Lot Star Rating Value Decay Per Hour', tuning_group=GroupNames.OFF_LOT), 'off_lot_star_rating_increase_per_hour_curve': TunableCurve(description="""
            Maps the current star rating of the business to the increase per
            hour of the star rating value, assuming the Off Lot Chance Of Star
            Rating Increase passes.
            """, x_axis_name='Business Star Rating', y_axis_name='Off-Lot Star Rating Value Increase Per Hour', tuning_group=GroupNames.OFF_LOT), 'off_lot_profit_per_item_multiplier': TunableRange(description="""
            This is multiplied by the average cost of the business specific
            service that is the main source of profit, to determine how much 
            money the business makes per customer during off-lot simulation.
            """, tunable_type=float, default=0.3, minimum=0, tuning_group=GroupNames.OFF_LOT), 'off_lot_net_loss_notification': OptionalTunable(description="""
            If enabled, the notification that will show if a business turns a 
            negative net profit during off-lot simulation.
            """, tunable=TunableUiDialogNotificationSnippet(), tuning_group=GroupNames.OFF_LOT), 'critic': OptionalTunable(description="""
            If enabled, allows tuning a critic for this business type.
            """, tunable=TunableTuple(description="""
                Critic tuning for this business.
                """, critic_trait=TunableReference(description="""
                    The trait used to identify a critic of this business.
                    """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT)), critic_star_rating_application_count=TunableRange(description="""
                    The number of times a critics star rating should count towards the
                    business star rating.
                    """, tunable_type=int, default=10, minimum=1), critic_star_rating_vfx_mapping=TunableStarRatingVfxMapping(description="""
                    Maps the star rating for the critic to the persistent star effect
                    that shows over their head.
                    """), critic_banner_vfx=PlayEffect.TunableFactory(description="""
                    A persistent banner VFX that is started when the critic
                    arrives and stopped when they leave.
                    """)), tuning_group=GroupNames.CUSTOMER), 'available_rules': TunableList(description="""
            List of business rules that can be applied to the business. 
            """, tunable=TunableReference(description="""
                Tunable Reference to business rule.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUSINESS_RULE), pack_safe=True), tuning_group=GroupNames.BUSINESS, export_modes=ExportModes.All), 'no_business_text': TunableLocalizedString(description="""
            Text to show in the VenueInfo/Business panel if there are no businesses of this type owned. 
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'purchase_business_button_text': TunableLocalizedString(description="""
            Text to show in the VenueInfo/Business panel on purchase buttons. 
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'filter_button_tooltip': TunableLocalizedString(description="""
            Text to show in the tooltip of the button filter tab in the VenueInfo/Business panel.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'always_allow_super_speed_3': Tunable(description="""
            If checked, this business type will always allow super speed 3 in the business's zone.
            Super Speed 3 will disable systems like autonomy and some situations from occurring. For example: autonomy for customers. 
            Do not check this if the business's zone expects customers to do things regularly, eg: Restaurant, Retail, Vet
            Super speed 3 is always allowed in Rental Business.
            If uncheck, the default behavior is that super speed 3 is only allowed while the business is closed.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.GENERAL), 'loot_list_on_open': TunableList(description="""
            A list of pre-defined loot operations to apply when the business is opened to the business owner.
            These will be re-applied on load if the business was saved in open state.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True), tuning_group=GroupNames.BUSINESS), 'loot_list_on_close': TunableList(description="""
            A list of pre-defined loot operations to apply when the business is closed to the business owner.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions', 'RandomWeightedLoot'), pack_safe=True), tuning_group=GroupNames.BUSINESS)}

    @classmethod
    def _verify_tuning_callback(cls):
        advertising_data_types = frozenset(cls.advertising_configuration.advertising_data_map.keys())
        advertising_types_with_mapped_names = frozenset(cls.advertising_name_map.keys())
        advertising_sort_ordered_types = frozenset(cls.advertising_name_map.keys())
        if advertising_data_types:
            if advertising_data_types != advertising_types_with_mapped_names:
                logger.error('Advertising type list {} does not match list of mapped names: {}', advertising_data_types, advertising_types_with_mapped_names)
            if advertising_data_types != advertising_sort_ordered_types:
                logger.error('Advertising type list {} does not sorted UI list types: {}', advertising_data_types, advertising_sort_ordered_types)
        if cls.advertising_configuration.default_advertising_type is not None and cls.advertising_configuration.default_advertising_type not in advertising_types_with_mapped_names:
            logger.error('Default advertising type {} is not in advertising name map', cls.default_advertising_type)

