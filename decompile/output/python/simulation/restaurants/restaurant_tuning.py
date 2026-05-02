# Decompiled with unpyc3
from autonomy.autonomy_preference import TunableAutonomyPreference
from business.business_enums import BusinessAdvertisingType
from business.business_funds import BusinessFundsCategory
from crafting.recipe_enums import RecipeDifficulty
from sims.outfits.outfit_enums import OutfitCategory
from sims4.localization import TunableLocalizedString
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableSet, TunableReference, TunableList, TunablePackSafeResourceKey, TunableEnumWithFilter, TunableTuple, TunableResourceKey, TunablePackSafeReference, TunablePercent, Tunable, TunableRange
from sims4.tuning.tunable_base import ExportModes, EnumBinaryExportType
from tag import Tag
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
import enum
import services
import sims4

def get_restaurant_zone_director():
    venue_service = services.venue_service()
    if venue_service is None or not venue_service.venue_is_type(RestaurantTuning.RESTAURANT_VENUE):
        return
    return venue_service.get_zone_director()

class MenuPresets(DynamicEnum):
    CUSTOMIZE = 0

class RestaurantOutfitType(enum.Int, export=False):
    MALE_CHEF = 0
    FEMALE_CHEF = 1
    MALE_WAITSTAFF = 2
    FEMALE_WAITSTAFF = 3
    MALE_HOST = 4
    FEMALE_HOST = 5

class RestaurantIngredientQualityType(DynamicEnum):
    INVALID = 0

class RestaurantTuning:
    MENU_PRESETS = TunableMapping(description="""
        The map to tune preset of menus that player to select to use in
        restaurant customization.
        """, key_type=TunableEnumEntry(tunable_type=MenuPresets, default=MenuPresets.CUSTOMIZE, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableTuple(description="""
            Menu preset contents.
            """, preset_name=TunableLocalizedString(description="""
                Menu preset name that appear in both menu customize UI and in
                game menu UI.
                """), recipe_map=TunableMapping(description="""
                The map that represent a menu preset. It's organized with courses
                like drink, appetizer, entree etc, and in each course there are
                options of recipes.
                """, key_type=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['recipe_course'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableSet(tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('Recipe',), pack_safe=True)), key_name='course_tags', value_name='recipes', tuple_name='MenuCourseMappingTuple'), show_in_restaurant_menu=Tunable(description="""
                If this is enabled, this menu preset will show up on restaurant
                menus. If not, it won't. Currently, only home-chef menus
                shouldn't show up on restaurant menus.
                """, tunable_type=bool, default=True), export_class_name='MenuPresetContentTuple'), key_name='preset_enum', value_name='preset_contents', tuple_name='MenuPresetMappingTuple', export_modes=ExportModes.All)
    MENU_TAG_DISPLAY_CONTENTS = TunableMapping(description="""
        The map to tune menu tags to display contents.
        """, key_type=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['recipe'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableTuple(description="""
            menu tag display contents.
            """, menu_tag_name=TunableLocalizedString(), menu_tag_icon=TunableResourceKey(description="""
                This will display as the filter icon in the course recipe picker UI.
                """, resource_types=sims4.resources.CompoundTypes.IMAGE), export_class_name='MenuTagDisplayTuple'), key_name='menu_tags', value_name='menu_tag_display_contents', tuple_name='MenuTagDisplayMappingTuple', export_modes=ExportModes.ClientBinary)
    COURSE_SORTING_SEQUENCE = TunableSet(description="""
        This set determines the sorting sequence for courses in both menu
        customize UI and in game menu UI.
        """, tunable=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['recipe_course'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32), export_modes=ExportModes.ClientBinary)
    DAILY_SPECIAL_DISCOUNT = TunablePercent(description="""
        The percentage of the base price when an item is the daily special.
        For example, if the base price is $10 and this is tuned to 80%, the
        discounted price will be $10 x 80% = $8
        """, default=80)
    INVALID_DAILY_SPECIAL_RECIPES = TunableList(description="""
        A list of recipes that should not be considered for daily specials.
        i.e. Glass of water.
        """, tunable=TunableReference(description="""
            The recipe to disallow from being a daily special.
            """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), class_restrictions=('Recipe',), pack_safe=True))
    COURSE_TO_FILTER_TAGS_MAPPING = TunableMapping(description="""
        Mapping from course to filter tags for food picker UI.
        """, key_type=TunableEnumWithFilter(description="""
            The course associated with the list of filters.
            """, tunable_type=Tag, filter_prefixes=['recipe_course'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableList(description="""
            This list of filter tags for the food picker UI for the course
            specified.
            """, tunable=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['recipe_category'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32)), key_name='course_key', value_name='course_filter_tags', tuple_name='CourseToFilterTuple', export_modes=ExportModes.ClientBinary)
    CUSTOMER_QUALITY_STAT = TunablePackSafeReference(description="""
        The Customer Quality stat applied to food/drink the restaurant customer
        eats/drinks. This is how we apply buffs to the Sim at the time they
        consume the food/drink.
        
        The Customer Quality value is determined by multiplying the Final
        Quality To Customer Quality Multiplier (found in Final Quality State
        Data Mapping) by the Food Difficulty To Customer Quality Multiplier
        (found in the Ingredient Quality State Data Mapping).
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    CUSTOMER_VALUE_STAT = TunablePackSafeReference(description="""
        The Customer Value stat applied to food/drink the restaurant customer
        eats/drinks. This is how we apply buffs to the Sim at the time they
        consume the food/drink.
        
        The Customer Value value is determined by multiplying the Final Quality
        To Customer Value Multiplier (found in Final Quality State Data Mapping)
        by the Markup To Customer Value Multiplier (found in the Markup Data
        Mapping).
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))
    RECIPE_DIFFICULTY_DATA_MAPPING = TunableMapping(description="""
        A mapping of the recipe difficulty for restaurants to the appropriate
        data.
        """, key_name='recipe_difficulty', key_type=TunableEnumEntry(description="""
            The recipe difficulty for chef's at a restaurant.
            """, tunable_type=RecipeDifficulty, default=RecipeDifficulty.NORMAL), value_name='recipe_difficulty_data', value_type=TunableTuple(description="""
            The tuning associated with the provided recipe difficulty.
            """, recipe_difficulty_to_final_quality_adder=Tunable(description="""
                This value is added to the Ingredient Quality To Final Quality Adder
                and the Cooking Speed To Final Quality Adder to determine the player-
                facing recipe quality.
                """, tunable_type=float, default=0), recipe_difficulty_to_customer_quality_multiplier=Tunable(description="""
                This value is multiplied by the Final Quality To Customer
                Quality Multiplier to determine the customer's perceived quality
                of the recipe.
                """, tunable_type=float, default=1)))
    DEFAULT_INGREDIENT_QUALITY = TunableEnumEntry(description="""
        The default ingredient quality for a restaurant.
        """, tunable_type=RestaurantIngredientQualityType, default=RestaurantIngredientQualityType.INVALID, invalid_enums=(RestaurantIngredientQualityType.INVALID,))
    INGREDIENT_QUALITY_DATA_MAPPING = TunableMapping(description="""
        The mapping between ingredient enum and the ingredient data for
        that type.
        """, key_type=TunableEnumEntry(description="""
            The ingredient type. Organic, normal, lousy, etc...
            """, tunable_type=RestaurantIngredientQualityType, default=RestaurantIngredientQualityType.INVALID, invalid_enums=(RestaurantIngredientQualityType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), value_type=TunableTuple(description="""
            Data associated with this type of ingredient.
            """, ingredient_quality_type_name=TunableLocalizedString(description="""
                The localized name of this ingredient used in various places in
                the UI.
                """), ingredient_quality_to_final_quality_adder=Tunable(description="""
                This value is added to the Recipe Difficulty To Final Quality
                Adder and the Cooking Speed To Final Quality Adder to determine
                the player-facing recipe quality.
                """, tunable_type=float, default=0), ingredient_quality_to_restaurant_expense_multiplier=TunableRange(description="""
                This value is multiplied by the Base Restaurant Price (found in
                the Recipe tuning) for each recipe served to determine what the
                cost is to the restaurant for preparing that recipe.
                """, tunable_type=float, default=0.5, minimum=0), export_class_name='IngredientDataTuple'), key_name='ingredient_enum', value_name='ingredient_data', tuple_name='IngredientEnumDataMappingTuple', export_modes=ExportModes.All)
    COOKING_SPEED_DATA_MAPPING = TunableMapping(description="""
        A mapping from chef cooking speed to the data associated with that
        cooking speed.
        """, key_name='cooking_speed_buff', key_type=TunableReference(description="""
            The cooking speed buff that is applied to the chef.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUFF), pack_safe=True), value_name='cooking_speed_data', value_type=TunableTuple(description="""
            The data associated with the tuned cooking speed.
            """, cooking_speed_to_final_quality_adder=Tunable(description="""
                This value is added to the Recipe Difficulty To Final Quality
                Adder and the Ingredient Quality To Final Quality Adder to
                determine the player-facing recipe quality.
                """, tunable_type=float, default=0), active_cooking_states_delta=Tunable(description="""
                The amount by which to adjust the number of active cooking
                states the chef must complete before completing the order. For
                instance, if a -1 is tuned here, the chef will have to complete
                one less state than normal. Regardless of how the buffs are
                tuned, the chef will always run at least one state before
                completing the order.
                """, tunable_type=int, default=-1)))
    CHEF_SKILL_TO_FOOD_FINAL_QUALITY_ADDER_DATA = TunableTuple(description="""
        Pairs a skill with a curve to determine the additional value to add to
        the final quality of a food made at an owned restaurant.
        """, skill=TunablePackSafeReference(description="""
            The skill used to determine the adder for the final quality of food.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',)), final_quality_adder_curve=TunableCurve(description="""
            Maps the chef's current level of the tuned skill to a value that
            will be added to the final quality statistic for food recipes cooked
            at an owned restaurant.
            """, x_axis_name='Skill Level', y_axis_name='Food Final Quality Adder'))
    CHEF_SKILL_TO_DRINK_FINAL_QUALITY_ADDER_DATA = TunableTuple(description="""
        Pairs a skill with a curve to determine the additional value to add to
        the final quality of a drink made at an owned restaurant.
        """, skill=TunablePackSafeReference(description="""
            The skill used to determine the adder for the final quality of drinks.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',)), final_quality_adder_curve=TunableCurve(description="""
            Maps the chef's current level of the tuned skill to a value that
            will be added to the final quality statistic for drink recipes
            cooked at an owned restaurant.
            """, x_axis_name='Skill Level', y_axis_name='Food Final Quality Adder'))
    FINAL_QUALITY_STATE_DATA_MAPPING = TunableMapping(description="""
        A mapping of final quality recipe states (Poor, Normal, Outstanding) to
        the data associated with that recipe quality.
        """, key_name='recipe_quality_state', key_type=TunableReference(description="""
            The recipe quality state value.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue', pack_safe=True), value_name='recipe_quality_state_value_data', value_type=TunableTuple(description="""
            The data associated with the tuned recipe quality state value.
            """, final_quality_to_customer_quality_multiplier=Tunable(description="""
                This value is multiplied by the Recipe Difficulty To Customer
                Quality Multiplier to determine the Customer Quality State value
                of the recipe.
                """, tunable_type=float, default=1), final_quality_to_customer_value_multiplier=Tunable(description="""
                This value is multiplied by the Markup To Customer Value
                Multiplier to determine the value of the Customer Value Stat
                value of the recipe.
                """, tunable_type=float, default=1)))
    PRICE_MARKUP_DATA_MAPPING = TunableMapping(description="""
        A mapping of the current price markup of the restaurant to the data
        associated with that markup.
        """, key_name='markup_multiplier', key_type=Tunable(description="""
            The markup multiplier. this needs to be in line with the available
            markups tuned on the restaurant business.
            """, tunable_type=float, default=1.5), value_name='markup_multiplier_data', value_type=TunableTuple(description="""
            The data associated with the tuned markup multiplier.
            """, markup_to_customer_value_multiplier=Tunable(description='\n                ', tunable_type=float, default=1)))
    BUSINESS_FUNDS_CATEGORY_FOR_COST_OF_INGREDIENTS = TunableEnumEntry(description="""
        When a Chef cooks an order, the restaurant has to pay for the
        ingredients. This is the category for those expenses.
        """, tunable_type=BusinessFundsCategory, default=BusinessFundsCategory.NONE, invalid_enums=(BusinessFundsCategory.NONE,))
    ATTIRE = TunableList(description="""
        List of attires player can select to apply to the restaurant.
        """, tunable=TunableEnumEntry(tunable_type=OutfitCategory, default=OutfitCategory.EVERYDAY, binary_type=EnumBinaryExportType.EnumUint32), export_modes=ExportModes.All)
    UNIFORM_CHEF_MALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit male chef uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_CHEF_FEMALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit female chef uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_WAITSTAFF_MALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit waiter uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_WAITSTAFF_FEMALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit waitress uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_HOST_MALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit male host uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    UNIFORM_HOST_FEMALE = TunablePackSafeResourceKey(description="""
        The SimInfo file to use to edit female host uniforms.
        """, default=None, resource_types=(sims4.resources.Types.SIMINFO,), export_modes=ExportModes.All)
    RESTAURANT_VENUE = TunablePackSafeReference(description="""
        This is a tunable reference to the type of Venue that will describe
        a Restaurant. To be used for code references to restaurant venue types
        in code.
        """, manager=services.get_instance_manager(sims4.resources.Types.VENUE))
    HOST_SITUATION = TunablePackSafeReference(description="""
        The situation that Sims working as a Host will have.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION))
    WAITSTAFF_SITUATION = TunablePackSafeReference(description="""
        The situation that Sims working as a Waiter will have.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION))
    CHEF_SITUATION = TunablePackSafeReference(description="""
        The situation that Sims working as a Chef will have.
        """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION))
    HOME_CHEF_SITUATION_TAG = TunableEnumWithFilter(description="""
        Tag that we use on all the home chef situations.
        """, tunable_type=Tag, filter_prefixes=['situation'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True)
    DINING_SITUATION_TAG = TunableEnumWithFilter(description="""
        The tag used to find dining situations. 
        
        This shouldn't need to be re-tuned after being set initially. If you
        need to re-tune this you should probably talk to a GPE first.
        """, tunable_type=Tag, filter_prefixes=['situation'], default=Tag.INVALID, pack_safe=True)
    TABLE_FOOD_SLOT_TYPE = TunableReference(description="""
        The slot type of the food slot on the dining table.
        """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))
    TABLE_DRINK_SLOT_TYPE = TunableReference(description="""
        The slot type of the drink slot on the dining table.
        """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE))
    FOOD_AUTONOMY_PREFERENCE = TunableAutonomyPreference(description="""
        The Autonomy Preference for the delivered food items.
        """, is_scoring=False)
    DRINK_AUTONOMY_PREFERENCE = TunableAutonomyPreference(description="""
        The Autonomy Preference for the delivered drink items.
        """, is_scoring=False)
    CONSUMABLE_FULL_STATE_VALUE = TunableReference(description="""
        The Consumable_Full state value. Food in restaurants will be set to
        this value instead of defaulting to Consumable_Untouched to avoid other
        Sims from eating your own food.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))
    CONSUMABLE_EMPTY_STATE_VALUE = TunableReference(description="""
        The Consumable_Empty state value. This is the state we'll use to
        determine if food/drink is empty or not.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',))
    FOOD_DELIVERED_TO_TABLE_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification shown when the food is delivered to the player's table.
        """)
    FOOD_STILL_ON_TABLE_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification that the player will see if the waitstaff try and
        deliver food but there's still food on the table.
        """)
    STAND_UP_INTERACTION = TunableReference(description="""
        A reference to sim-stand so that sim-stand can be pushed on every sim
        that is sitting at a table that is abandoned.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    DEFAULT_MENU = TunableEnumEntry(description="""
        The default menu setting for a brand new restaurant.
        """, tunable_type=MenuPresets, default=MenuPresets.CUSTOMIZE, export_modes=ExportModes.All, binary_type=EnumBinaryExportType.EnumUint32)
    SWITCH_SEAT_INTERACTION = TunableReference(description="""
        This is a reference to the interaction that gets pushed on whichever Sim
        is sitting in the seat that the Actor is switching to. The interaction 
        will be pushed onto the sseated Sim and will target the Actor Sims 
        current seat before the switch.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION))
    RECOMMENDED_ORDER_INTERACTION = TunableReference(description="""
        This is a reference to the interaction that will get pushed on the active Sim
        to recommend orders to the Sim AFTER the having gone through the Menu UI.
        
        It will continue to retain the previous target.
        """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)
    INGREDIENT_PRICE_PERK_MAP = TunableMapping(description="""
        Maps the various ingredient price perks with their corresponding
        discount.
        """, key_name='Ingredient Price Perk', key_type=TunableReference(description="""
            A perk that gives a tunable multiplier to the price of ingredients
            for restaurants.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK), pack_safe=True), value_name='Ingredient Price Multiplier', value_type=TunableRange(description="""
            If the household has the corresponding perk, this value will be
            multiplied by the final cost of each recipe to the restaurant.
            """, tunable_type=float, default=1, minimum=0))
    CUSTOMERS_ORDER_EXPENSIVE_FOOD_PERK_DATA = TunableTuple(description="""
        The perk that makes customers order more expensive food, and the off-lot
        multiplier for that perk.
        """, perk=TunablePackSafeReference(description="""
            If the owning household has this perk, customers will pick two dishes to
            order and then pick the most expensive of the two.
            """, manager=services.get_instance_manager(sims4.resources.Types.BUCKS_PERK)), off_lot_multiplier=TunableRange(description="""
            When calculating off-lot profits, this is applied if the household
            has this perk.
            """, tunable_type=float, default=1.1, minimum=1))
    UNOWNED_RESTAURANT_PRICE_MULTIPLIER = TunableRange(description="""
        The amount each item in the menu will be multiplied by on unowned
        restaurant lots.
        """, tunable_type=float, default=1.2, minimum=0, export_modes=ExportModes.All)
    CHEF_NOT_SKILLED_ENOUGH_THRESHOLD = Tunable(description="""
        This is the value that a chef must reach when preparing a meal for a
        customer without displaying the \"Chef isn't skilled enough to make 
        receiver X\" 
        
        The number that must reach this value is the skill adder
        of the chef and recipe difficulty adder.
        """, tunable_type=int, default=-30)
    CHEF_NOT_SKILLED_ENOUGH_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification shown when the chef is working on a recipe that is 
        too difficult for their skill.
        """)
    DEFAULT_PROFIT_PER_MEAL_FOR_OFF_LOT_SIMULATION = TunableRange(description="""
        This is used as the default profit for a meal for off-lot simulation. Once
        enough actual meals have been sold, this value becomes irrelevant and
        the MEAL_COUNT_FOR_OFF_LOT_PROFIT_PER_MEAL tunable comes into use.
        """, tunable_type=int, default=20, minimum=1)
    MEAL_COUNT_FOR_OFF_LOT_PROFIT_PER_MEAL = TunableRange(description="""
        The number of meals to keep a running average of for the profit per meal
        calculations during off lot simulations.
        """, tunable_type=int, default=10, minimum=2)
    ADVERTISING_DATA_MAP = TunableMapping(description="""
        The mapping between advertising type and the data for that type.
        """, key_name='Advertising_Type', key_type=TunableEnumEntry(description="""
            The Advertising Type .
            """, tunable_type=BusinessAdvertisingType, default=BusinessAdvertisingType.INVALID, invalid_enums=(BusinessAdvertisingType.INVALID,), binary_type=EnumBinaryExportType.EnumUint32), value_name='Advertising_Data', value_type=TunableTuple(description="""
            Data associated with this advertising type.
            """, cost_per_hour=TunableRange(description="""
                How much, per hour, it costs to use this advertising type.
                """, tunable_type=int, default=10, minimum=0), customer_count_multiplier=TunableRange(description="""
                This amount is multiplied by the ideal customer count for owned
                restaurants.
                """, tunable_type=float, default=0.8, minimum=0), ui_sort_order=TunableRange(description="""
                Value representing how map entries will be sorted in the UI.
                1 represents the first entry.  Avoid duplicate values
                within the map.
                """, tunable_type=int, minimum=1, default=1), export_class_name='RestaurantAdvertisingData'), tuple_name='RestaurantAdvertisingDataMapping', export_modes=ExportModes.All)
    SENT_TO_DAYCARE_FOR_RESTAURANTS_NOTIFICATION = TunableUiDialogNotificationSnippet(description="""
        The notification shown when an infant or toddler is sent to daycare upon traveling
        to a restaurant venue.
        """)
    TIME_OF_DAY_TO_CUSTOMER_COUNT_MULTIPLIER_CURVE = TunableCurve(description="""
        A curve that lets you tune a specific customer count multiplier
        based on the time of day. Time of day should range between 0 and 23,
        0 being midnight.
        """, x_axis_name='time_of_day', y_axis_name='customer_count_multiplier')

