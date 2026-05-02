# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from Localization_pb2 import LocalizedString
import sims4
from collections import namedtuple
from crafting.crafting_tunable import CraftingTuning
from objects.gardening.gardening_tuning import GardeningTuning
from sims4.localization import TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.tuning.tunable import TunableMapping, TunableTuple, Tunable, TunableList, TunableEnumEntry, TunableReference, TunableRange, HasTunableFactory, TunableFactory
import enum
import services
import tag
logger = sims4.log.Logger('CraftingIngredients', default_owner='nabaker')

class IngredientTooltipStyle(enum.Int):
    DEFAULT_MISSING_INGREDIENTS = 0
    DISPLAY_RECIPE_DESCRIPTION = 1

class IngredientTuning:
    INGREDIENT_QUALITY_MAPPING = TunableMapping(description="""
        Mapping of all possible ingredient quality states to what possible
        states will the ingredients have.
        e.g. High quality ingredients need to be mapped to gardening high 
        quality, fish high quality or any state that will indicate what 
        high quality means on a different system.
        """, key_type=TunableReference(description="""
            The states that will define the ingredient quality.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), value_type=TunableTuple(description="""
            Definition of the ingredient quality state.  This will define
            the quality boost on the recipe and the possible states an 
            ingredient can have to have this state.
            """, quality_boost=Tunable(description="""
                Value that will be added to the quality commodity whenever
                this state is added.
                """, tunable_type=int, default=1), state_value_list=TunableList(description="""
                List of ingredient states that will give this level of 
                ingredient quality.
                """, tunable=TunableReference(description="""
                The states that will define the ingredient quality.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'))))
    INGREDIENT_TAG_DISPLAY_MAPPING = TunableMapping(description="""
        Mapping of all object tags to their localized string that will display
        on the ingredient list.
        This will be used for displaying on the recipe's when an ingredient is 
        tuned by tag instead of object definition.
        Example: Display objects of rag FISH as string \"Any Fish\"
        """, key_type=TunableEnumEntry(description="""
            Tag corresponding at an ingredient type that can be used in a
            recipe.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), value_type=TunableLocalizedStringFactory())
    INGREDIENT_TAG = TunableEnumEntry(description="""
        Tag to look for when iterating through objects to know if they are 
        ingredients.
        All ingredients should be tuned with this tag.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID)
    PREPPED_INGREDIENT_TAG = TunableEnumEntry(description="""\"
        Tag to look for when iterating through objects to know if they are 
        prepped ingredients.
        All prepped ingredients should be tuned with this tag.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True)
    SINGLE_INGREDIENT_TYPE_STRING = TunableLocalizedStringFactory(description="""
        The string that contains an ingredient and how much of it the sim has
        access to. This will be shown in tooltips for pie menu recipe
        interactions. 
        Example: \"{0.String} - ({1.Number}/{2.Number})\"
        Tokens: 
        0 - ingredient string 
        1 - number owned 
        2 - number needed
        """)
    RECIPE_COMPLETE_INGREDIENT_STRING = TunableLocalizedStringFactory(description="""
        The string for having all of one ingredient type needed for a recipe.
        This will be shown on tooltips of pie menu recipe interactions.
        Example: \"<span class=\"hasIngredients\">{0.String}</span>\" 
        Tokens: 
        0 - String containing an ingredient and how many you own/need.
        """)
    RECIPE_INCOMPLETE_INGREDIENT_STRING = TunableLocalizedStringFactory(description="""
        The string for not having all of one ingredient type needed for a recipe.
        This will be shown on tooltips of pie menu recipe interactions.
        Example: \"<span class=\"noIngredients\">{0.String}</span>\" 
        Tokens: 
        0 - String containing an ingredient and how many you own/need.
        """)
    REQUIRED_INGREDIENT_LIST_STRING = TunableLocalizedStringFactory(description="""
        The string for requiring a list of ingredients.
        This will be shown on tooltips of pie menu recipe interactions.
        Example: \"Required: {0.String}\" 
        Tokens: 
        0 - String containing a list of ingredients.
        """)
    OPTIONAL_INGREDIENT_LIST_STRING = TunableLocalizedStringFactory(description="""
        The string for having an optional list of ingredients.
        This will be shown on tooltips of pie menu recipe interactions.
        Example: \"Optional: {0.String}\" 
        Tokens: 
        0 - String containing a list of ingredients.
        """)
    INGREDIENT_TAG_SORT_MODIFIERS = TunableMapping(description="""
        Mapping of object tags to the value that will be added together with ingredient quality to determine
        sort order when considering which ingredients to use use in a recipe first. Lower numbers will be considered
        first when taking required ingredients.
        """, key_type=TunableEnumEntry(description="""
            Tag corresponding at an ingredient type that can be used in a
            recipe.
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True), value_type=int)
    INGREDIENT_STATE_SORT_MODIFIERS = TunableMapping(description="""
        List of ingredient states and the sort value to add to that ingredient.
        The larger the number, the further down the list the ingredient will be sorted.
        """, key_type=TunableReference(description="""
            The states that will define the ingredient quality.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), value_type=int)

    @classmethod
    def get_quality_bonus(cls, ingredient):
        for quality_details in IngredientTuning.INGREDIENT_QUALITY_MAPPING.values():
            for state_value in quality_details.state_value_list:
                if ingredient.has_state(state_value.state) and ingredient.state_value_active(state_value):
                    return quality_details.quality_boost
        return 0

    @classmethod
    def get_ingredient_sort_value(cls, ingredient):
        total_bonus = 0
        for (state_value, modifier) in IngredientTuning.INGREDIENT_STATE_SORT_MODIFIERS.items():
            if ingredient.has_state(state_value.state) and ingredient.state_value_active(state_value):
                total_bonus += modifier
        for (tag, bonus) in IngredientTuning.INGREDIENT_TAG_SORT_MODIFIERS.items():
            if ingredient.has_tag(tag):
                total_bonus = total_bonus + bonus
        return total_bonus

    @classmethod
    def get_ingredient_quality_state(cls, quality_bonus):
        state_to_add = None
        bonus_selected = None
        for (quality_state_value, quality_details) in IngredientTuning.INGREDIENT_QUALITY_MAPPING.items():
            if bonus_selected is None or quality_details.quality_boost <= bonus_selected and bonus_selected >= quality_bonus:
                bonus_selected = quality_details.quality_boost
                state_to_add = quality_state_value
        return state_to_add

    @classmethod
    def get_ingredient_string_for_tag(cls, tag):
        string_factory = IngredientTuning.INGREDIENT_TAG_DISPLAY_MAPPING.get(tag)
        if string_factory:
            return string_factory()
        else:
            logger.error("""Ingredient tag '{}' missing display string in:
Tuning
 crafting.crafting_ingredients
  IngredientTuning
   Ingredient Tag Display Mapping""", tag)
            return

IngredientDisplayData = namedtuple('IngredientDisplayData', ('ingredient_name', 'is_in_inventory'))

class IngredientProcessOrder(enum.Int, export=False):
    NONE = 0
    DEFINITION = 1
    TAG = 2

class Ingredient:

    def __init__(self, obj, count):
        self.obj_ref = obj.ref()
        self.count = count

    @property
    def ingredient_object(self):
        if self.obj_ref is not None:
            return self.obj_ref()

    @ingredient_object.setter
    def ingredient_object(self, obj):
        self.obj_ref = obj.ref()

    def get_cumulative_quality(self, ingredient_logger):
        quality_level = self.get_quality_level()
        ingredient_logger.append({'ingredient': str(self.ingredient_object) if self.obj_ref is not None else '', 'quality': str(quality_level), 'count': str(self.count)})
        return quality_level*self.count

    def get_quality_level(self):
        obj = self.ingredient_object
        if obj is not None:
            return IngredientTuning.get_quality_bonus(obj)
        return 0

class IngredientRequirement(HasTunableFactory):
    FACTORY_TUNABLES = {'count': TunableRange(description="""
            The number of this ingredient allowed/required.
            """, tunable_type=int, minimum=1, default=1)}

    def __init__(self, *args, count=1, **kwargs):
        super().__init__(*args, **kwargs)
        self._count_required = count
        self._count_using = 0
        self._ingredients = []
        self._display_name = None

    @property
    def count_required(self):
        return self._count_required

    @property
    def count_satisfied(self):
        return self._count_using

    @property
    def count_unsatisfied(self):
        return self.count_required - self.count_satisfied

    @property
    def satisfied(self):
        return not self.count_unsatisfied

    @classmethod
    def get_sort_index(cls):
        return IngredientProcessOrder.NONE

    @property
    def display_name(self) -> 'LocalizedString':
        return self._display_name

    def get_display_info(self) -> 'LocalizedString':
        display_info = IngredientTuning.SINGLE_INGREDIENT_TYPE_STRING(self._display_name, self._count_using, self._count_required)
        if self.satisfied:
            return IngredientTuning.RECIPE_COMPLETE_INGREDIENT_STRING(display_info)
        else:
            return IngredientTuning.RECIPE_INCOMPLETE_INGREDIENT_STRING(display_info)

    def get_display_data(self):
        return IngredientDisplayData(self.get_display_info(), self.satisfied)

    def get_definition(self):
        pass

    def _is_valid_ingredient(self, ingredient_obj):
        return self.is_possibly_valid_ingredient(ingredient_obj)

    def _is_matching_ingredient(self, ingredient_definition):
        return False

    def get_cumulative_quality(self, ingredient_logger):
        return sum(ingredient.get_cumulative_quality(ingredient_logger) for ingredient in self._ingredients)

    def check_ingredients_used(self, ingredients_used):
        valid_ingredients = []
        for ingredient in self._ingredients:
            ingredient_obj = ingredient.ingredient_object
            if ingredient_obj is not None:
                current_count = ingredients_used.get(ingredient_obj, 0)
                count_using = ingredient.count + current_count
                ingredients_used[ingredient_obj] = count_using
                valid_ingredients.append(ingredient)
            else:
                self._count_using -= ingredient.count
        self._ingredients = valid_ingredients

    def _attempt_use_ingredient(self, ingredient_obj, ingredients_used):
        count_using = ingredients_used.get(ingredient_obj, 0)
        count_leftover = ingredient_obj.stack_count() - count_using
        tracker = None if not hasattr(ingredient_obj, 'get_tracker') else ingredient_obj.get_tracker(CraftingTuning.SERVINGS_STATISTIC)
        if tracker is not None and tracker.has_statistic(CraftingTuning.SERVINGS_STATISTIC):
            count_leftover = tracker.get_value(CraftingTuning.SERVINGS_STATISTIC) - count_using
        if self.count_unsatisfied and count_leftover:
            count_usable = count_leftover if self.count_unsatisfied >= count_leftover else self.count_unsatisfied
            ingredient_instance = Ingredient(ingredient_obj, count_usable)
            self._ingredients.append(ingredient_instance)
            self._count_using += ingredient_instance.count
            ingredients_used[ingredient_obj] = count_using + count_usable

    def is_valid_ingredient(self, ingredient_obj):
        return self._is_valid_ingredient(ingredient_obj)

    def is_matching_ingredient(self, ingredient_definition):
        return self._is_matching_ingredient(ingredient_definition)

    @classmethod
    def is_equal(cls, owner_factory, ingredient_requirement):
        return cls._is_equal(owner_factory, ingredient_requirement)

    def has_tag(self, tag):
        return False

    @classmethod
    def is_possibly_valid_ingredient(cls, ingredient_obj):
        return not GardeningTuning.is_unidentified(ingredient_obj)

    def attempt_satisfy_ingredients(self, candidate_ingredients, ingredients_used):
        for ingredient_obj in candidate_ingredients:
            if self._is_valid_ingredient(ingredient_obj):
                self._attempt_use_ingredient(ingredient_obj, ingredients_used)
            if self.satisfied:
                break

class IngredientRequirementByDef(IngredientRequirement):

    @TunableFactory.factory_option
    def ingredient_override(pack_safe=False):
        return {'ingredient_ref': TunableReference(description="""
                Reference to ingredient object definition.
                Example: gardenFruitGENOnion_01
                """, manager=services.definition_manager(), pack_safe=pack_safe)}

    def __init__(self, *args, ingredient_ref=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._definition = ingredient_ref
        self._display_name = LocalizationHelperTuning.get_object_name(self._definition)

    def _is_valid_ingredient(self, ingredient_obj):
        if not super()._is_valid_ingredient(ingredient_obj):
            return False
        return ingredient_obj.definition is self._definition

    def _is_matching_ingredient(self, ingredient_definition):
        return ingredient_definition is self._definition

    def get_definition(self):
        return self._definition

    @classmethod
    def get_sort_index(cls):
        return IngredientProcessOrder.DEFINITION

    def get_ingredient_count_in_inventory(self, inventory_owner):
        return inventory_owner.get_count(self._definition)

    @classmethod
    def _is_equal(cls, owner_factory, ingredient_requirement):
        try:
            return ingredient_requirement._definition == owner_factory.ingredient_ref
        except AttributeError:
            return False

    def has_tag(self, tag):
        return self._definition.has_build_buy_tag(tag)

class IngredientRequirementByTag(IngredientRequirement):
    FACTORY_TUNABLES = {'ingredient_tag': TunableEnumEntry(description="""
            Tag that ingredient object should have.
            Example: Func_Ingredient_Fruit
            """, tunable_type=tag.Tag, default=tag.Tag.INVALID, validate_pack_availability=True, pack_safe=True)}

    def __init__(self, *args, ingredient_tag=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._tag = ingredient_tag
        self._display_name = IngredientTuning.get_ingredient_string_for_tag(self._tag)

    def _is_valid_ingredient(self, ingredient_obj):
        if not super()._is_valid_ingredient(ingredient_obj):
            return False
        return ingredient_obj.definition.has_build_buy_tag(self._tag)

    def _is_matching_ingredient(self, ingredient_definition):
        return ingredient_definition.has_build_buy_tag(self._tag)

    def get_definition(self):
        pass

    @classmethod
    def get_sort_index(cls):
        return IngredientProcessOrder.TAG

    def get_ingredient_count_in_inventory(self, inventory_owner):
        return inventory_owner.get_count_by_tag(self._tag)

    @classmethod
    def _is_equal(cls, owner_factory, ingredient_requirement):
        try:
            return ingredient_requirement._tag == owner_factory.ingredient_tag
        except AttributeError:
            pass
        try:
            return ingredient_requirement._definition.has_build_buy_tag(owner_factory.ingredient_tag)
        except AttributeError:
            return False
        return False

    def has_tag(self, tag):
        return tag == self._tag

