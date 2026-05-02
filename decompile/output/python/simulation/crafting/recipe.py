# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
import itertools
import sims
from animation.tunable_animation_overrides import TunableAnimationOverrides
from autonomy.content_sets import ContentSet
from balloon.tunable_balloon import TunableBalloon
from bucks.bucks_enums import BucksType
from buffs.tunable import TunableBuffReference
from crafting.crafting_ingredients import IngredientRequirementByTag, IngredientRequirementByDef, IngredientTooltipStyle
from crafting.crafting_ingredients_tests import CraftingConsumedIngredientsTest
from crafting.crafting_tests import CraftingRecipeTest
from crafting.crafting_tunable import CraftingTuning
from crafting.food_restrictions_utils import FoodRestrictionUtils
from crafting.genre import Genre
from crafting.recipe_enums import RecipeDifficulty
from crafting.recipe_helpers import RECIPE_TAG_TO_TUNING_ID_MAP
from event_testing.resolver import SingleObjectResolver
from event_testing.tests import TunableTestVariantFrag, TunableTestSet, TestList
from interactions import ParticipantType
from interactions.base.picker_tunables import TunableBuffWeightMultipliers
from interactions.utils.success_chance import SuccessChance
from objects.components.state import CommodityBasedObjectStateValue
from objects.components.state_references import TunableStateValueReference
from objects.hovertip import TooltipFields
from postures import PostureTrack
from sims.household_utilities.utility_types import Utilities, UtilityShutoffReasonPriority
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, LocalizationHelperTuning
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.instances import TunedInstanceMetaclass, HashedTunedInstanceMetaclass, TuningClassMixin
from sims4.tuning.tunable import TunableList, Tunable, TunableReference, TunableMapping, TunableVariant, TunableTuple, TunableEnumEntry, OptionalTunable, TunableResourceKey, HasTunableFactory, TunableInterval, TunableSet, TunableEntitlement, TunableThreshold, TunableEnumWithFilter, TunableOperator, TunableRange, TunableCasPart, AutoFactoryInit, TunableReferenceFactory, HasTunableReferenceFactory, TunablePackSafeReference
from sims4.tuning.tunable_base import ExportModes, GroupNames, EnumBinaryExportType
from sims4.utils import blueprintmethod, blueprintproperty
from singletons import DEFAULT
from statistics.skill_loot_data import TunableSkillLootData
from tag import Tag
from tunable_multiplier import TunableStatisticModifierCurve
from ui.ui_dialog_notification import TunableUiDialogNotificationSnippet
import event_testing.tests
import mtx
import objects.components
import services
import sims4.log
import sims4.resources
import statistics.skill_tests
import tag
logger = sims4.log.Logger('Recipe')
dump_logger = sims4.log.LoggerClass('Recipe')
debug_ingredient_requirements = True

class PhaseName(DynamicEnum):
    INVALID = 0
    START_PHASE = 1

class TunableQualityInfo(TunableTuple):

    def __init__(self, description='The quality adjustment info for final product.', **kwargs):
        super().__init__(base_quality=Tunable(description="""
                The base quality value for the final product.
                """, tunable_type=float, default=0.0), skill_adjustment=Tunable(description="""
                The quality value adjustment based on the effective skill
                level. If the skill level is higher than the recipe
                requirement, the adjustment value will be a bonus, otherwise it
                would apply to the final object quality negatively.
                """, tunable_type=float, default=0.0), description=description, **kwargs)

class TunableRecipeObjectInfo(TunableTuple):

    def __init__(self, optional_create=True, description='An object definition and states to apply.', class_restrictions=(), **kwargs):
        definition = TunableReference(description="""
                An object to create.""", manager=services.definition_manager(), class_restrictions=class_restrictions, pack_safe=True)
        if optional_create:
            definition = OptionalTunable(definition)
        super().__init__(definition=definition, carry_track=OptionalTunable(description="""
                Which hand to carry the object in.""", tunable=TunableEnumEntry(PostureTrack, default=PostureTrack.RIGHT)), initial_states=TunableList(description="""
                A list of states to apply to the finished object as soon as it is created.
                """, tunable=TunableStateValueReference(pack_safe=True)), apply_states=TunableList(description="""
                A list of states to apply to the finished object.
                """, tunable=TunableStateValueReference(pack_safe=True)), apply_tags=TunableSet(description="""
                A list of category tags to apply to the finished product.
                """, tunable=TunableEnumEntry(tag.Tag, tag.Tag.INVALID, description='What tag to test for')), conditional_apply_states=TunableList(description="""
                A list of states to apply to the finished object based on if the associated test passes.
                """, tunable=TunableTuple(description="""
                    The test to pass for the given state to be applied.""", test=TunableTestVariantFrag(), state=TunableStateValueReference())), super_affordances=TunableList(description="""
                Affordances available on the finished product.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True)), loot_list=TunableList(description="""
                A list of pre-defined loot operations to apply after crafting object creation.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), chef_loot_list=TunableList(description="""
                A list of pre-defined loot operations to apply after crafting
                object creation on a restaurant lot by a chef.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)), quality_adjustment=TunableQualityInfo(), simoleon_value_modifiers_map=TunableMapping(description="""
                    The mapping of state values to Simolean value modifiers.
                    The final value of a craftable is decided based on its
                    retail value multiplied by the sum of all modifiers for
                    states that apply to the final product. All modifiers are
                    added together first, then the sum will be multiplied by
                    the retail price.
                    """, key_type=TunableStateValueReference(description="""
                        The quality state values. If this item has this state,
                        then a random modifier between min_value and max_value
                        will be multiplied to the retail price."""), value_type=TunableInterval(description="""
                        The maximum modifier multiplied to the retail price based on the provided state value
                        """, tunable_type=float, default_lower=1, default_upper=1)), stored_cas_parts=TunableList(description="""
                If tuned, cas parts which will be stored on the object. This
                part can then be used later by systems like object rewards.
                """, tunable=TunableCasPart()), cas_unlock_check_sim_rewards=Tunable(description="""
                If checked, the CAS unlocks will check the crafter Sim's rewards inventory,.
                instead of the household reward inventory.
                """, tunable_type=bool, default=False), simoleon_value_skill_curve=OptionalTunable(description="""
                If enabled, specify a skill-driven multiplier to adjust the
                value of the final product.
                """, tunable=TunableStatisticModifierCurve.TunableFactory(description="""
                    Allows you to adjust the final value of the object based on
                    the Sim's level of a given skill.
                    """, axis_name_overrides=('Skill Level', 'Simoleon Multiplier'), locked_args={'subject': ParticipantType.Actor})), masterworks=OptionalTunable(TunableTuple(description="""
                    If the result of this recipe can be a masterwork (i.e. a
                    masterpiece for paintings), this should be enabled.
                    """, base_test=event_testing.tests.TunableTestSet(description="""
                        This is the initial gate for a recipe to result in a masterwork.
                        If this test doesn't pass, we don't even attempt to be a masterwork.
                        """), base_chance=Tunable(description="""
                        Once the Base Test passes, this will be the base chance
                        that this recipe will result in a masterwork.
                        0.0 is 0% chance
                        1.0 is 100% chance
                        """, tunable_type=float, default=0.25), multiplier_tests=TunableList(TunableTuple(description="""
                        When deciding if this recipe will result in a masterwork, we run through each test in this list. IF the test passes, its multiplier will be applied to the Base Chance.
                        """, multiplier=Tunable(description="""
                            This is the multiplier that will be applied to the Base Chance if these tests pass.
                            """, tunable_type=float, default=1), tests=event_testing.tests.TunableTestSet())), skill_adjustment=Tunable(description="""
                        The masterwork chance adjustment based on the effective skill
                        level. For each level higher than the requires skill of the recipe,
                        the masterwork chance will be increased by this.
                        There is no penalty if, somehow, the required skill is greater
                        than the effective skill of the Sim.
                        Example:
                        Assume you're level 10 writing skill and you're crafting a
                        book that requires level 4 writing skill. Also assume skill_adjustment
                        is tuned to 0.05 and the base_chance is set to 0.25.
                        The differences in skill is 10 (your skill) - 4 (required skill) = 6 
                        Then, take this difference, 6 * 0.05 (skill_adjustment) = 0.3
                        The base chance, 0.25 + 0.3 = 0.55. 55% chance of this being a masterwork.
                        """, tunable_type=float, default=0.0), simoleon_value_multiplier=TunableInterval(description="""
                        The amount by which the final simoleon value of the object will be multiplied if it is a masterwork.
                        The multiplier is a random number between the lower and upper bounds, inclusively.
                        """, tunable_type=float, default_lower=1, default_upper=1))), description=description, **kwargs)

class RecipeIngredients(TunableTuple):

    def __init__(self, description='Ingredients and how they are to be used in this recipe', **kwargs):
        super().__init__(all_ingredients_required=Tunable(description="""
                If checked recipe will not be available unless all 
                ingredients are found on the sim inventory or the fridge
                inventory.
                """, tunable_type=bool, default=False), ingredient_list=TunableList(description="""
                List of ingredients the recipe can use
                """, tunable=TunableVariant(description="""
                    Possible ingredient mapping by object definition of by 
                    catalog object Tag.
                    """, ingredient_by_definition=IngredientRequirementByDef.TunableFactory(ingredient_override=(True,)), ingredient_by_tag=IngredientRequirementByTag.TunableFactory())), missing_ingredient_tooltip_style=TunableEnumEntry(description="""
                Style of tooltip to display whenever the recipe its
                missing its ingredients on the recipe picker. 
                Default will show the ingredient list with its ingredient
                count.
                This will only override the recipe picker tooltip, the 
                pie menu picker will display the ingredients as its the
                only way to communicate the ingredient information.
                """, tunable_type=IngredientTooltipStyle, default=IngredientTooltipStyle.DEFAULT_MISSING_INGREDIENTS), ingredients_save=OptionalTunable(description="""
                If enabled, ingredients used in crafting will have chance to not be consumed.
                It will also test against certain conditions
                """, tunable=TunableTuple(save_chance=SuccessChance.TunableFactory(description="""
                        Percent chance that ALL ingredients will not be consumed.
                        """), tests=TunableTestSet(description="""
                        A set of tests that must pass for ingredients save to be applied.
                        """), notification=OptionalTunable(description="""
                        The notification to show when ingredients are not consumed.
                        """, tunable=TunableUiDialogNotificationSnippet()), balloon=OptionalTunable(description="""
                        The balloon to show when ingredients are not consumed.
                        """, tunable=TunableBalloon()))), return_on_cancel=Tunable(description="""
                If checked, a cancelled crafting process will attempt to
                return the ingredients back to the owner.  If the owner is
                not available, nothing will be done.
                """, tunable_type=bool, default=False), description=description, **kwargs)

class TunableRecipeTooltipTestSetVariant(TunableVariant):

    def __init__(self, *args, description='A single tunable test.', **kwargs):
        super().__init__(*args, state_white_black=event_testing.state_tests.WhiteBlackStateTest.TunableFactory(), description=description, **kwargs)

class TunableCraftingTestSetVariant(TunableVariant):

    def __init__(self, *args, description='A single tunable test.', **kwargs):
        super().__init__(*args, inventory=objects.object_tests.InventoryTest.TunableFactory(locked_args={'tooltip': None}), crafting_recipe=CraftingRecipeTest.TunableFactory(), crafting_ingredients=CraftingConsumedIngredientsTest.TunableFactory(), sim_info=sims.sim_info_tests.SimInfoTest.TunableFactory(locked_args={'who': ParticipantType.Actor, 'tooltip': None}), buff=sims.sim_info_tests.BuffTest.TunableFactory(locked_args={'subject': ParticipantType.Actor, 'tooltip': None}), description=description, **kwargs)

class CraftingTestSet(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'crafting_tests': TunableList(description="""
            List of tests that all needs to pass for success.
            Test can be selected from a set of tests that is tailored for crafting use.
            """, tunable=TunableCraftingTestSetVariant(description="""
                A test that can be used in various parts of the crafting.
                It can be selected from a pool of tests that are put together for crafting use.
                """))}

class Phase(HasTunableReferenceFactory, HasTunableFactory, TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    debug_name = 'uninitialized'
    TURN_BASED = 'turn_based'
    PROGRESS_BASED = 'progress_based'
    INSTANCE_SUBCLASSES_ONLY = True
    INSTANCE_TUNABLES = {'super_affordance': TunableReference(description="""
            Super-affordance that manages this phase of the recipe.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), allow_none=True, pack_safe=True), 'phase_interaction_name_override': OptionalTunable(description="""
            The localized name that will display in the UI instead of the
            recipe's Phase Interaction Name property.
            """, tunable=sims4.localization.TunableLocalizedStringFactory()), 'target_ico': Tunable(description="""
            This phase targets the last object created by the recipe, so don't
            run autonomy to find it.
            """, tunable_type=bool, default=False), '_object_info': TunableVariant(description="""
            If this phase creates an object, use this definition.
            """, locked_args={'none': None, 'use_final_product': DEFAULT}, literal=TunableRecipeObjectInfo(description="""
                If this phase creates an object, use this definition.
                """), default='none'), '_anim_overrides': OptionalTunable(description="""
            Animation overrides that get passed to the Super Affordance tied to
            this phase. Example: Each recipe may need to use a different prop
            in a generic SI, such as roasting food on the campfire. This allows
            us to tune the props, etc. on the recipe instead of the SI.
            """, tunable=TunableAnimationOverrides()), '_cancel_phase_name': TunableEnumEntry(description="""
            The name of the phase to run if the crafting process is canceled
            during this phase.  May be None.
            """, tunable_type=PhaseName, default=None), 'loop_by_orders': Tunable(description="""
            Should loop in the phase if multiple orders?
            """, tunable_type=bool, default=False), 'point_of_no_return': Tunable(description="""
            When crafting get to this phase, the final product will be created
            no matter cancel SI or not
            """, tunable_type=bool, default=False), 'phase_display_name': OptionalTunable(description="""
            If enabled, display the phase's name in the interaction queue.
            """, tunable=TunableLocalizedString(description="""
                The phase's display name in the interaction queue.
                """)), 'is_visible': Tunable(description="""
            If this phase will show on crafting quality UI
            """, tunable_type=bool, default=False), 'completion': TunableVariant(description="""
            Controls how the phase completes, either when turns have elapsed or
            based on the crafting progress statistic maxing out.  If the super
            interaction for the phase isn't looping or staging, this value is
            ignored.
            """, locked_args={TURN_BASED: TURN_BASED, PROGRESS_BASED: PROGRESS_BASED}, default=TURN_BASED)}
    FACTORY_TUNABLES = {'next_phases': TunableList(description="""
            The names of the phases that can come next.  If empty, this will be the
            final phase.
            """, tunable=TunableEnumEntry(PhaseName, None)), 'next_phases_alternative': TunableList(description="""
            Alternatives to the next_phases. If not empty this list will be considered before next_phases.
            A phase will be selected if all attached tests to it passes.
            """, tunable=TunableTuple(phase_name=TunableEnumEntry(PhaseName, None), tests=CraftingTestSet.TunableFactory(description="""
                    A set of tests that all of them should pass so the attached phase will be the chosen as next phase.
                    """))), 'alternative_phase_on_resume': TunableList(description="""
            Alternatives to this phase on resume. If not empty this list will be considered before this phase.
            A phase will be selected if all attached tests to it passes.
            """, tunable=TunableTuple(phase_name=TunableEnumEntry(PhaseName, None), tests=CraftingTestSet.TunableFactory(description="""
                    A set of tests that all of them should pass so the attached phase will be the chosen as first phase.
                    """)))}
    FACTORY_TUNABLES.update(INSTANCE_TUNABLES)

    def __init__(self, *, recipe, phase_id, **kwargs):
        super().__init__(**kwargs)
        self.recipe = recipe
        self.id = phase_id

    def recipe_tuning_loaded(self):
        recipe = self.recipe
        next_phases = []
        for name in self.next_phases:
            if name in recipe.phases:
                next_phases.append(recipe.phases[name])
            else:
                logger.error("Unknown phase '{}' specified in next_phase_names for phase '{}' in '{}'.", name, self.id, recipe)
        self.next_phases = next_phases
        if self._cancel_phase_name is None:
            self.cancel_phase = None
        elif self._cancel_phase_name in recipe.phases:
            self.cancel_phase = recipe.phases[self._cancel_phase_name]
        else:
            self.cancel_phase = None
            logger.error("Unknown phase '{}' specified for cancel_phase_name for phase '{}' in '{}'.", self._cancel_phase_name, self.id, recipe)

    @property
    def interaction_name(self):
        if self.phase_interaction_name_override is not None:
            return self.phase_interaction_name_override
        return self.recipe.phase_interaction_name

    @property
    def object_info(self):
        object_info = self._object_info
        if object_info is None:
            return
        elif object_info is DEFAULT:
            return self.recipe.final_product
        return object_info

    @property
    def anim_overrides(self):
        return self._anim_overrides

    @property
    def object_info_is_final_product(self):
        return self._object_info is DEFAULT

    @property
    def num_turns(self):
        return self._num_turns

    @property
    def one_shot(self) -> 'bool':
        if self.super_affordance:
            return self.super_affordance.one_shot
        return False

    @property
    def turn_based(self):
        if self.one_shot:
            return False
        return self.completion == self.TURN_BASED

    @property
    def progress_based(self):
        if self.one_shot:
            return False
        return self.completion == self.PROGRESS_BASED

    def __repr__(self):
        if self.is_blueprint:
            return '<{}>'.format(self.__name__)
        return '<{} {}>'.format(type(self).__name__, self.id)

    @property
    def allows_multiple_orders(self):
        return False

    @property
    def repeat_on_resume(self):
        from crafting.crafting_interactions import CraftingPhaseSuperInteractionMixin
        if self.super_affordance and issubclass(self.super_affordance, CraftingPhaseSuperInteractionMixin) and self.super_affordance.advance_phase_on_resume:
            return False
        return True

class SimplePhase(Phase):
    content_set = None
    _num_turns = 0
    INSTANCE_TUNABLES = {'multiple_order_tuning': Tunable(description="""
            Sets whether a stage is compatible with multiple orders
            """, tunable_type=bool, default=False)}
    FACTORY_TUNABLES = {}
    FACTORY_TUNABLES.update(INSTANCE_TUNABLES)

    @property
    def allows_multiple_orders(self):
        return self.multiple_order_tuning

class MultiStagePhase(Phase):
    INSTANCE_TUNABLES = {'multiple_order_tuning': OptionalTunable(TunableTuple(min_turns_required=Tunable(description="""
            Minimum pips needed for adding more orders.
            """, tunable_type=int, default=0)))}
    FACTORY_TUNABLES = {'content_set': ContentSet.TunableFactory(description="""
        A list of interactions available to the player as recipe actions,
        boosters, and flourishes.
        """, locked_args={'phase_tuning': None}), '_num_turns': Tunable(description="""
        Number of turns (number of mixer interactions that must be performed) for this phase. WARNING: this number will be overwritten
        by num of affordance under content set.
        """, tunable_type=int, default=3)}
    FACTORY_TUNABLES.update(INSTANCE_TUNABLES)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.content_set = self.content_set()
        num_phases = self.content_set.num_phases
        if num_phases > 0:
            self._num_turns = num_phases

    @property
    def turns(self):
        pass

    @property
    def allows_multiple_orders(self):
        return self.multiple_order_tuning is not None

class TunablePhaseVariant(TunableVariant):

    def __init__(self, description='The information for a single phase of a recipe.', **kwargs):
        super().__init__(description=description, simple_phase=SimplePhase.TunableFactory(), simple_phase_ref=SimplePhase.TunableReferenceFactory(reload_dependent=True, pack_safe=True), multi_stage_phase=MultiStagePhase.TunableFactory(), multi_stage_phase_ref=MultiStagePhase.TunableReferenceFactory(reload_dependent=True), **kwargs)

GROUP_RESTAURANT = 'Restaurant'
GROUP_PROCESS = 'Crafting Process'

class Recipe(TuningClassMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    RECIPE_FOOD_TAG = TunableEnumEntry(description="""\"
        Tag to look for when iterating through recipes to know if they are 
        food recipes.
        """, tunable_type=tag.Tag, default=tag.Tag.INVALID)
    INGREDIENT_REPLACEMENT_MAP = TunableList(description="""
        A mapping for replacement of a set of ingredients by another ingredient.
        For example A Prepped Ingredient -> Set of Fresh Ingredients.
        """, tunable=TunableTuple(replacement_ingredient=TunableVariant(description="""
                Ingredient if used that will replace all ingredients in ingredients_to_replace_list.
                """, ingredient_by_definition=IngredientRequirementByDef.TunableFactory(ingredient_override=(True,), locked_args={'count': 1}), ingredient_by_tag=IngredientRequirementByTag.TunableFactory(locked_args={'count': 1})), ingredients_to_replace_list=TunableList(description="""
                List of ingredients that will be replaced by replacement_ingredient.
                If a replacement_ingredient is used in a recipe, it will replace all equivalent ingredients on that recipe.
                """, tunable=TunableVariant(description="""
                    Possible ingredient mapping by object definition of by 
                    catalog object Tag.
                    """, ingredient_by_definition=IngredientRequirementByDef.TunableFactory(ingredient_override=(True,), locked_args={'count': 1}), ingredient_by_tag=IngredientRequirementByTag.TunableFactory(locked_args={'count': 1})))), unique_entries=True)
    cooking_time_reduced_text = TunableLocalizedStringFactory(description="""
        The text to show in recipe tooltip in recipe picker if cooking time is reduced.
        """, allow_none=True)
    cooking_time_reduced_inactive_text = TunableLocalizedStringFactory(description="""
        The text to show in recipe tooltip in recipe picker if cooking time is reduced.
        """, allow_none=True)
    TEST_APPLIANCE_DEFINITIONS_TAGS_PAIRS = TunableList(description="""
        A list of definitions of appliances that will be used for automatic testing of recipes.
        """, tunable=TunableTuple(appliance=TunableReference(description="""
                Reference to appliance object definition.
                """, manager=services.definition_manager(), pack_safe=True), super_affordance=TunableReference(description="""
                A super affordance on appliance object to test with.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('SuperInteraction',), pack_safe=True), tags=TunableList(description="""
                A set of recipe tag list that will be used for automatic testing of recipes.
                Every list is a another testing scenario.
                """, tunable=TunableList(description="""
                    A list of recipe tags that will be used for automatic testing of recipes.
                    """, tunable=TunableEnumEntry(description="""
                        Tag that ingredient recipe should have.
                        """, tunable_type=tag.Tag, default=tag.Tag.INVALID, pack_safe=True)))))
    INSTANCE_TUNABLES = {'name': TunableLocalizedStringFactory(description="""
            The name of this recipe.
            """, export_modes=ExportModes.All, tuning_group=GroupNames.CORE), 'recipe_description': TunableLocalizedStringFactory(description="""
            The recipe's description.
            """, allow_none=True, export_modes=ExportModes.All, tuning_group=GroupNames.CORE), 'final_product': TunableRecipeObjectInfo(description="""
            The final product of the crafting process.
            """, optional_create=False, tuning_group=GroupNames.CORE), 'base_recipe': OptionalTunable(description="""
            If set, the single serving counterpart for this recipe
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.RECIPE)), tuning_group=GroupNames.CORE), 'phase_interaction_name': TunableLocalizedStringFactory(description="""
            The name of each phase's interaction.
            """, tuning_group=GROUP_PROCESS), '_first_phases': TunableList(description="""
            The names of the phases that can be done first.  This cannot be empty.
            """, tunable=TunableEnumEntry(PhaseName, default=None), tuning_group=GROUP_PROCESS), '_first_phases_alternative': TunableList(description="""
            Alternatives to the _first_phases. If not empty this list will be considered before _first_phases.
            A phase will be selected if all attached tests to it passes.
            """, tunable=TunableTuple(phase_name=TunableEnumEntry(PhaseName, None), tests=CraftingTestSet.TunableFactory(description="""
                    A set of tests that all of them should pass so the attached phase will be the chosen as first phase.
                    """)), tuning_group=GROUP_PROCESS), '_phases': TunableMapping(description="""
            The phases that make up this recipe. The Key is the phase name which can be defined in Tuning|Crafting.recipe.tuning
            and the value can either be single stage phase or mult stage phase(phase that supports multiple interactions)
            """, key_type=TunableEnumEntry(PhaseName, None), value_type=TunablePhaseVariant(), tuning_group=GROUP_PROCESS), 'multiple_order_crafting_phase': OptionalTunable(description="""
            The phase to jump to if this recipe is ordered while the Sim is
            already crafting something. This phase needs to be the same phase
            that creates the final product or earlier.
            """, tunable=TunableEnumEntry(description="""
                The phase, or earlier, when the Sim creates the final product.
                """, tunable_type=PhaseName, default=None), tuning_group=GROUP_PROCESS), 'resume_affordance': OptionalTunable(description="""
            The interaction to use when resuming crafting this recipe.
            """, tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('CraftingResumeInteraction',)), tuning_group=GROUP_PROCESS), 'push_consume': Tunable(description="""
            Whether to push the consume after finish the recipe.
            """, tunable_type=bool, default=True, tuning_group=GROUP_PROCESS), 'push_consume_threshold': OptionalTunable(description="""
            If Push Consume is checked and this threshold is enabled, the consume affordance will
            only be pushed if the threshold is met.
            """, tunable=TunableTuple(description="""
                The commodity/threshold pair.
                """, commodity=TunableReference(description="""
                    The commodity to be tested.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions='Commodity'), threshold=TunableThreshold(description="""
                    The threshold at which to remove this bit.
                    """)), tuning_group=GROUP_PROCESS), 'resumable': Tunable(description="""
            If set to False, this recipe is not resumable, for example drinks made at bar.
            """, tunable_type=bool, default=True, tuning_group=GROUP_PROCESS), 'resumable_by_different_sim': Tunable(description="""
            If set, this recipe can be resumed by a sim other than the one that started it
            """, tunable_type=bool, default=False, tuning_group=GROUP_PROCESS), '_quality_control_stat': OptionalTunable(description="""
            When set, this is the statistic governing the quality of the crafted object when completed when
            skill adjustment is done on the final product.
            If unset, the statistic used is the skill specified in the skill test, if there is one set.
            """, tunable=TunableTuple(statistic=TunableReference(description="""
                    The statistic to use for quality control.
                    """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('RankedStatistic', 'Skill')), base_level=TunableRange(description="""
                    The base level to start skill adjustment at.
                    """, tunable_type=int, minimum=0, default=0))), 'use_ingredients': OptionalTunable(description="""
            If checked recipe will have the ability to use ingredients to 
            improve its quality when prepared.
            """, tunable=RecipeIngredients(description="""
                Ingredient data for a recipe.
                """), tuning_group=GROUP_PROCESS), 'ingredient_cost_only_ingredients': OptionalTunable(description="""
            If checked, and running a ingredient_cost_only interaction, this recipe will use
            this list of ingredients instead of 'use_ingredients'
            """, tunable=RecipeIngredients(description="""
                Ingredient data for a recipe.
                """), tuning_group=GROUP_PROCESS), 'skill_test': OptionalTunable(description="""
            The skill level required to use this recipe.
            """, tunable=statistics.skill_tests.SkillRangeTest.TunableFactory(), tuning_group=GroupNames.TESTS), 'additional_tests': event_testing.tests.TunableTestSetWithTooltip(tuning_group=GroupNames.TESTS), 'additional_tests_ignored_on_resume': Tunable(description="""
            If set, additional tests are ignored when testing to see if a recipe
            can be resumed.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.TESTS), 'utility_info': OptionalTunable(description="""
            Tuning that specifies which utilities this recipe requires to
            be made/cooked.
            """, tunable=TunableMapping(key_type=TunableEnumEntry(description="""
                    The utility which requires to be run.
                    """, tunable_type=Utilities, default=None), value_type=TunableTuple(description="""
                    Data associated with utility which requires to be run.
                    """, shutoff_tooltip_override=TunableMapping(description="""
                        Override tooltip to show when recipe cannot be made/cooked due to 
                        utility being shutoff. Otherwise, it'll show generic tooltip.
                        """, key_type=TunableEnumEntry(description="""
                            Utility shutoff reason which the tooltip will be overridden.
                            """, tunable_type=UtilityShutoffReasonPriority, default=UtilityShutoffReasonPriority.NO_REASON, invalid_enums=(UtilityShutoffReasonPriority.NO_REASON,)), value_type=TunableLocalizedStringFactory(description="""
                            An override tooltip to show.
                            """)))), tuning_group=GroupNames.TESTS), '_retail_price': Tunable(description="""
            Retail price of the recipe. 
            This is not the total price of the recipe.  The total price of the 
            recipe will be _retail_price+delta_ingredient_price
            """, tunable_type=int, default=0, export_modes=ExportModes.All, tuning_group=GroupNames.PRICE), 'restaurant_base_price': Tunable(description="""
            Restaurant base price of the recipe. If this recipe is chosen for
            the daily item the final price of this recipe is 
            final price = restaunt_base_price * RestaurantTuning.DAILY_SPECIAL_DISCOUNT
            """, tunable_type=int, default=1, export_modes=ExportModes.All, tuning_group=GroupNames.PRICE), 'crafting_cost': TunableVariant(description="""
            This determines the amount of money the Sim will have to pay in
            order to craft this recipe.
            
            Crafting Discount is multiplied by the Retail Price to determine the
            amount of money the Sim must pay to craft this.
            
            Flat Fee is just a flat fee the Sim must pay to craft this.
            """, discount=Tunable(description="""
                This number is multiplied by the Retail Price to to determine
                the amount of money the Sim will have to pay in order to craft this.
                """, tunable_type=float, default=0.8), flat_fee=Tunable(description="""
                This is a flat amount of simoleons that the Sim will have to pay
                in order to craft this.
                """, tunable_type=int, default=0), default='discount', tuning_group=GroupNames.PRICE), 'crafting_bucks_cost': TunableList(description="""
            This determines the amount of bucks the Sim will have to pay in
            order to craft this recipe.
            
            Crafting Discount is multiplied by the Retail Price to determine the
            amount of bucks the Sim must pay to craft this.
            
            Flat Fee is just a flat fee the Sim must pay to craft this.
            """, tunable=TunableTuple(description='\n                ', bucks_type=TunableEnumEntry(description="""
                    The type of Bucks to use.
                    """, tunable_type=BucksType, default=BucksType.INVALID), amount=TunableVariant(description="""
                    This determines the amount of bucks the Sim will have to pay in
                    order to craft this recipe.
                    
                    Crafting Discount is multiplied by the Retail Price to determine the
                    amount of money the Sim must pay to craft this.
                    
                    Flat Fee is just a flat fee the Sim must pay to craft this.
                    """, discount=Tunable(description="""
                        This number is multiplied by the Retail Price to to determine
                        the amount of bucks the Sim will have to pay in order to craft this.
                        """, tunable_type=float, default=0.8), flat_fee=Tunable(description="""
                        This is a flat amount of bucks that the Sim will have to pay
                        in order to craft this.
                        """, tunable_type=int, default=0), default='discount'), refund_on_cancel=Tunable(description="""
                    If checked, a cancelled crafting process will attempt to
                    return all buck costs back to the owner.  If the owner is
                    not available, nothing will be done.
                    """, tunable_type=bool, default=False)), tuning_group=GroupNames.PRICE), 'delta_ingredient_price': Tunable(description="""
            Delta price of a recipe will be a delta value that will increase
            or decrease depending on how many ingredients for the recipe the 
            sim has.
            e.g  For a 3 ingredient recipe:
            - If no ingredient is found,  price will be retail_price + delta
            - If 1 ingredient is found,  price will be retail_price + 2/3 of 
            delta
            - If 2 ingredient is found,  price will be retail_price + 1/3 of 
            delta
            - If 3 ingredient is found,  price will be retail_price
            """, tunable_type=int, default=0, tuning_group=GroupNames.PRICE), '_no_initial_charge': Tunable(description="""
            If set, there is no initial charge for making this recipe
            """, tunable_type=bool, default=False, tuning_group=GroupNames.PRICE), 'icon_override': TunableResourceKey(description="""
            This will override the default icon for this recipe.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, export_modes=ExportModes.All, allow_none=True, tuning_group=GroupNames.UI), 'apply_crafting_tooltip': Tunable(description="""
            Enables and applies the tooltip to the crafted object. 
            Disable when the crafting process tooltip is not required and the tooltip
            is applied by other means to the crafted object. (example: crafted gnomes)
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'thumbnail_geo_state': Tunable(description="""
            The geo state name override for recipe picker thumbnail generation.
            If empty, it will use default catalog thumbnail.
            """, tunable_type=str, default='', allow_empty=True, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'thumbnail_material_state': Tunable(description="""
            The material state name override for recipe picker thumbnail generation.
            If empty, it will use default catalog thumbnail.
            """, tunable_type=str, default='', allow_empty=True, export_modes=ExportModes.All, tuning_group=GroupNames.UI), 'visible_as_subrow': Tunable(description="""
            If this recipe has base recipe, this boolean will decide whether or
            not this recipe will show up in the subrow entry of the base
            recipe.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'linked_recipe_override': OptionalTunable(description="""
            If specified, overrides the linked recipe in the picker to use this
            recipe instead of the base_recipe. 
            
            Example: Wedding cakes have styles, where each style has variants. But the single serving
            versions (used as the base_recipe) of the cake styles are different depending on the variant.
            We still want to have all the cake variants to fall under one row vs having a row for each 
            single serving. 
            """, tunable=TunableReference(description="""
                Reference to the recipe you want to use as the linked recipe. 
                """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)), tuning_group=GroupNames.UI), 'multi_serving_name': OptionalTunable(description="""
            The string that shows up in the ObjectPicker when this recipe is a
            multi_serving. Please use 'use_recipe_name' when it's a single
            serving.
            """, tunable=TunableLocalizedStringFactory(description="""
                The name of multiple serving to show in the sub row of ObjectPicker.
                """), enabled_name='use_multi_serving_name', disabled_name='use_recipe_name', tuning_group=GroupNames.UI), 'masterwork_name': OptionalTunable(description="""
            If enabled, craftables of this type in the masterwork state will
            have this text treatment.
            """, tunable=TunableLocalizedString(description="""
                If this can be a masterwork, what should its masterwork state be
                called? Usually this is just Masterpiece.
                """), tuning_group=GroupNames.UI), 'hidden_until_unlock': Tunable(description="""
            If checked, this recipe will not show up in picker or piemenu if
            it's not unlocked, either by skill up, or unlock outcome, or
            entitlement.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'crafted_by_text': TunableLocalizedStringFactory(description="""
            Text that describes who made it, e.g. 'Made By: <Sim>'. Loc
            parameter 0 is the Sim crafter.
            """, tuning_group=GroupNames.UI), 'fallback_crafted_by_text': OptionalTunable(description="""
            If enabled when a recipe is downloaded from the gallery and a 
            profane name is found on its name this text will replace the
            crafted by text.
            If disabled no crafted by will be displayed on the tooltip.
            """, tunable=TunableLocalizedString(description="""
                Fallback text to describe who made this if a profanity is 
                found on the name.
                e.g. 'Made By: John Doe'
                """), tuning_group=GroupNames.UI), 'crafted_with_text': OptionalTunable(description="""
            If enabled  this text will be appended to the
            crafted by text to show ingredients list.
            If disabled no crafted with will be displayed on the tooltip.
            """, tunable=TunableLocalizedStringFactory(description="""
                Text that describes ingredients use to make it,
                e.g. 'Made with: <IngredientsList>'. Loc
                parameter 0 is the Ingredients List.
                """), tuning_group=GroupNames.UI), 'value_text': OptionalTunable(description="""
            If enabled, specify text for a tooltip line item for the item's
            value.
            """, tunable=TunableLocalizedStringFactory(description="""
                Text that describes the value in the tooltip. 
                e.g.
                Value: {0.Money}
                """), tuning_group=GroupNames.UI), 'time_until_spoiled_string_override': OptionalTunable(description="""
            If enabled, override the default until spoiled string
            with this string.
            """, tunable=TunableLocalizedString(), tuning_group=GroupNames.UI), 'show_spoiled_quality_description': Tunable(description="""
            Whether this item will display the quality description field in
            the tooltip when spoiled.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI), 'spoil_time_commodity_override_with_test': TunableTuple(description="""
            Override the commodity that is tracked for the spoil time in the tooltip instead of Freshness.
            It will be overridden if the test pass or if there is not test attached.
            """, spoil_time_commodity_override=OptionalTunable(description="""
                Override the commodity that is tracked for the spoil time in the tooltip instead of Freshness. Example, track
                time until ready on the bbq pit.
                """, tunable=TunableTuple(description="""
                        Override state to track for the spoil time instead of normal freshness
                        """, state_to_track=TunableStateValueReference(description="""
                            The object state used to track spoil time instead of
                            the state tuned in CraftingTuning.
                            """, class_restrictions=CommodityBasedObjectStateValue), commodity_check_operator=TunableOperator(description="""
                            The operator to use for comparing the tuned commodity to the state's bounds to form the 
                            time calculation. Ie. greater than if the time should be how long it takes the commodity to count up to
                            the state's bound.
                            """, default=sims4.math.Operator.LESS))), test=TunableRecipeTooltipTestSetVariant(description="""
                A test that is used for checking conditions of showing the recipe tooltip.
                """), tuning_group=GroupNames.UI), 'subrow_sort_id': Tunable(description="""
            Number to sort the row by in the list of subrows if other sort criteria is the same.
            """, tunable_type=int, default=0, tuning_group=GroupNames.UI), 'group_recipe_override': OptionalTunable(description="""
            Override the data for the RecipePicker that is displayed on the UI expandable button which displays linked recipes.
            Linked recipes are recipes that have a specified a base recipe. This should be used on the base recipe.
            """, tunable=TunableTuple(description="""
                Override details displayed on the button to expand to display more recipes
                """, group_name=TunableLocalizedStringFactory(description="""
                    The name to display on the group button.
                    """), group_skill_level=Tunable(description="""
                    Override to display a skill level on the group button.
                    """, tunable_type=int, default=0), group_tooltip=TunableLocalizedStringFactory(description="""
                    Override the tooltip to display on the group button.
                    """)), tuning_group=GroupNames.UI), 'available_in_restaurant': Tunable(description="""
            If checked, this recipe will show up in restaurant menu. 
            """, tunable_type=bool, default=True, export_modes=ExportModes.All, tuning_group=GROUP_RESTAURANT), 'restaurant_menu_icon_definition': TunableReference(description="""
            The object definition used to get thumbnail for menu icon. If
            recipe is used for restaurant, either this or icon_override need to
            be filled.
            """, manager=services.definition_manager(), export_modes=ExportModes.All, tuning_group=GROUP_RESTAURANT, allow_none=True), 'food_poisoning_chance': OptionalTunable(description="""
            If enabled, a tunable chance that food will be contaminated with
            food poisoning upon creation.
            """, tunable=SuccessChance.TunableFactory(description="""
                Chance that the created food will be contaminated with food
                poisoning.
                """), tuning_group=GROUP_RESTAURANT), 'photo_definition': OptionalTunable(description="""
            If enabled, the final product created from this recipe, will create
            the tuned catalog instance here while taken phote by special take
            photo interaction. This is currently used by experimental food take
            picture feature. 
            http://ears-simssql-vm.rws.ad.ea.com/Sims4/Design/DetailedView.aspx?designID=13389
            """, tunable=TunableReference(description="""
                The object definition to use taking picture of this recipe's
                final product
                """, manager=services.definition_manager()), tuning_group=GROUP_RESTAURANT), 'recipe_difficulty': TunableEnumEntry(description="""
            The difficulty of this recipe. This, along with the chef's skill level,
            affects how well the food turns out.
            """, tunable_type=RecipeDifficulty, default=RecipeDifficulty.NORMAL, binary_type=EnumBinaryExportType.EnumUint32, tuning_group=GROUP_RESTAURANT, export_modes=ExportModes.All), 'recipe_tags': TunableSet(description="""
            Tags for the recipe.
            """, tunable=TunableEnumWithFilter(tunable_type=Tag, filter_prefixes=['recipe'], default=Tag.INVALID, invalid_enums=(Tag.INVALID,), pack_safe=True, binary_type=EnumBinaryExportType.EnumUint32), export_modes=ExportModes.All, tuning_group=GroupNames.TAG), 'use_active_household_as_owner': Tunable(description="""
            If enabled the ownership of this object will be given to the active
            household instead of the crafter household.  This should be used
            in cases where npc's are creating craftables on a player household
            (like spooky party crafting), but the active househould should 
            still have all live drag and ownership restrictions over the 
            object.
            """, tunable_type=bool, default=False), 'anim_overrides': OptionalTunable(description="""
            If enabled, specify animation overrides for this recipe.
            """, tunable=TunableAnimationOverrides()), 'vfx_overrides': TunableMapping(description="""
            Mapping of VFX name-> VFX name to override the VFX played on a 
            craftable object by recipe.
            """, key_type=Tunable(description="""
                The name of the effect be overwritten.
                """, tunable_type=str, default=''), value_type=Tunable(description="""
                The name of the effect to play instead.
                """, tunable_type=str, default='')), 'autonomy_weight': Tunable(description="""
            The relative weight for autonomy to choose to make or order this recipe
            """, tunable_type=float, default=0), 'buff_weight_multipliers': TunableBuffWeightMultipliers(), 'base_recipe_category': OptionalTunable(description="""
            The pie menu category of the base recipe if the picker dialog to
            choose recipes is tuned to use pie menu formation.
            """, tunable=TunableReference(description="""
                Pie menu category for pie menu mixers.
                """, manager=services.get_instance_manager(sims4.resources.Types.PIE_MENU_CATEGORY))), 'skill_loot_data': TunableSkillLootData(description="""
            Loot Data for DynamicSkillLootOp. This will only be used if in the
            loot list of the outcome there is a dynamic loot op.
            """), 'entitlement': OptionalTunable(description="""
            If enabled, this recipe is locked by an entitlement. Otherwise, this
            recipe is available to all players.
            """, tunable=TunableEntitlement(description="""
                Entitlement required to use this recipe.
                """)), 'mood_list': TunableList(description="""
            A list of possible moods this Recipe may associate with. Note that
            this list is for coloring-purposes only. Interaction availability
            testing is relegated to the individual mood tests on the
            interaction. Future refactoring necessary.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.MOOD))), 'linked_recipes_map': TunableMapping(description="""
            Mapping of grab serving affordance to the recipes it can generate.
            If a multiserve recipe can create multiple recipes, the 
            affordances that generate those recipes need to be tuned here.
            This tunable should only be tuned on multiserve recipes.
            """, key_type=TunableReference(description="""
                The affordance that will trigger the linked recipe when
                selected.
                """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions='GrabServingSuperInteraction', pack_safe=True), value_type=TunableReference(description="""
                Recipe to be generated by the crafting process when linked
                affordance is selected.
                """, manager=services.get_instance_manager(sims4.resources.Types.RECIPE), pack_safe=True)), 'unlock_as_new': Tunable(description="""
            If set, this recipe gets marked as a new when unlocked.  This has very specific use cases and should only be
            used if there is a system in place to unmark it, since it has implications on save data persistence.
    
            e.g. This is used for potions, because the spellbook implementation can mark a 'new' potion as viewed when  
            the player opens the spellbook and views the new potion entry.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.SPECIAL_CASES), 'food_restriction_ingredients': TunableList(description="""
            The food restriction ingredients that this recipe is implied to use.
            
            Note that this is different from object based ingredients that are
            consumed as part of the creation process (which is tuned via 
            'Use Ingredients' on this recipe).
            """, tunable=TunableEnumEntry(tunable_type=FoodRestrictionUtils.FoodRestrictionEnum, default=FoodRestrictionUtils.FoodRestrictionEnum.INVALID, invalid_enums=(FoodRestrictionUtils.FoodRestrictionEnum.INVALID,))), 'crafting_buffs': TunableList(description="""
            A list of buffs that are applied during the crafting process. 
            Each list item has a test to determine whether it should be applied or not. 
            """, tunable=TunableTuple(description="""
                A tuple of list of buffs and tests.
                """, buffs=TunableList(description="""
                    List of buffs that will be applied to the crafting sim during crafting.
                    """, tunable=TunableBuffReference(description="""
                        The buff to add to the Sim during the crafting process.
                        """, pack_safe=True)), tests=CraftingTestSet.TunableFactory(description="""
                    A set of tests that all of them should pass to apply the buffs.
                    """)), tuning_group=GROUP_PROCESS), 'enable_speed_up_background': Tunable(description="""
            Should be true for recipes that skip phases and can be crafted faster than usual.
            """, tunable_type=bool, default=False, tuning_group=GroupNames.UI), 'state_to_track_for_automation_events': OptionalTunable(description="""
            If enabled, when crafter object(the object that is clicked to start the crafting interaction)
            is in this state a special automation event will be sent.
            Use case: sending events when resulting object is ready to pick up on unmanned appliances
            """, tunable=TunableStateValueReference(description="""
                State to track    
                """, class_restrictions=CommodityBasedObjectStateValue, tuning_group=GroupNames.SPECIAL_CASES))}

    @blueprintmethod
    def get_spoil_time_commodity_and_text_override(self, crafter_object):
        spoil_time_text_override = self.time_until_spoiled_string_override
        if self.spoil_time_commodity_override_with_test.test is not None:
            resolver = SingleObjectResolver(crafter_object)
            result = TestList([self.spoil_time_commodity_override_with_test.test]).run_tests(resolver)
            if result:
                return (self.spoil_time_commodity_override_with_test.spoil_time_commodity_override, spoil_time_text_override)
            if self.spoil_time_commodity_override_with_test.spoil_time_commodity_override is not None:
                spoil_time_text_override = None
            return (None, spoil_time_text_override)
        else:
            return (self.spoil_time_commodity_override_with_test.spoil_time_commodity_override, spoil_time_text_override)

    @blueprintmethod
    def _tuning_loaded_callback(self):
        self._visible_phase_sequence = []
        self.has_instanced_phases = False
        self._instanced_phases = {}
        self._first_phase_instances = []
        if self.use_ingredients:
            if not self.use_ingredients.ingredient_list:
                self.use_ingredients = None
        if self.use_ingredients:
            self.sorted_ingredient_requirements = sorted(self.use_ingredients.ingredient_list, key=lambda x: x.factory.get_sort_index())
        if self.ingredient_cost_only_ingredients:
            if not self.ingredient_cost_only_ingredients.ingredient_list:
                self.ingredient_cost_only_ingredients = None
        if self.ingredient_cost_only_ingredients:
            self.sorted_ingredients_only_requirements = sorted(self.ingredient_cost_only_ingredients.ingredient_list, key=lambda x: x.factory.get_sort_index())
        for tag in self.recipe_tags:
            RECIPE_TAG_TO_TUNING_ID_MAP[tag].add(self.guid64)

    @blueprintmethod
    def _verify_recipe_tuning_callback(self):
        if self.use_ingredients:
            for ingredient in self.use_ingredients.ingredient_list:
                if ingredient is None:
                    logger.error('Recipe {} has unset ingredients', self.__name__)
            if not self.use_ingredients.ingredient_list:
                logger.error('Recipe {} has an empty ingredient list and its tuned to use ingredients.', self.__name__)
        if not self.name:
            logger.error('Recipe {} does not have a name set', self.__name__)
        if not self.phase_interaction_name:
            logger.error('Recipe {} does not have a phase interaction name set', self.__name__)
        if self.available_in_restaurant and self.restaurant_menu_icon_definition is None and self.icon_override is None:
            logger.error('{} is available in restaurant, but has no restaurant_menu_icon_definition or icon_override set for menu display', self.__name__)
        self._validate_final_product()
        services.get_instance_manager(sims4.resources.Types.RECIPE).add_on_load_complete(self.validate_base_recipe)

    @blueprintmethod
    def _verify_tuning_callback(self):
        self._verify_recipe_tuning_callback()

    @blueprintmethod
    def _validate_final_product(self):
        if self.final_product_definition is None:
            return
        supported_states = objects.components.state.get_supported_state(self.final_product.definition)
        unsupported_values = []
        for state_value in itertools.chain(self.final_product.initial_states, self.final_product.apply_states):
            if supported_states is None or state_value.state not in supported_states:
                unsupported_values.append(state_value)
        if unsupported_values:
            if supported_states is None:
                error = """
    A recipe wants to set one or more state value on its final product, but that
    object doesn't have a StateComponent.  The recipe shouldn't be trying to set
    any state values, or the object's tuning should be updated to add these
    states."""
            else:
                error = """
    A recipe wants to set a state value on its final product, but that object's
    state component tuning doesn't have an entry for that state.  The recipe
    shouldn't be trying to set these state values, or the object's tuning should
    be updated to add these states."""
            logger.error("""Recipe tuning error:{}
        Recipe: {}
        Missing States: {}
        Final Product: {} ({})""".format(error, self.__name__, ', '.join(sorted({e.state.__name__ for e in unsupported_values})), self.final_product.definition.name, self.final_product.definition.cls.__name__))
        for sa in self.final_product.super_affordances:
            if sa.consumes_object() or sa.contains_stat(CraftingTuning.CONSUME_STATISTIC):
                logger.error('Recipe: Interaction {} on {} is consume affordance, should tune on ConsumableComponent of the object.', sa.__name__, self.__name__, owner='tastle/cjiang')

    @blueprintmethod
    def validate_for_start_crafting(self):
        if not self._first_phases:
            logger.error('Recipe is tuned to be craftable but has no first phases defined: {}', self)

    @blueprintmethod
    def validate_base_recipe(self, manager):
        base_recipe = self.base_recipe
        if base_recipe is not None and self.hidden_until_unlock != base_recipe.hidden_until_unlock:
            logger.error("Recipe({})'s hidden_until_unlock({}) != base_recipe({})'s hidden_until_unlock({})", self.__name__, self.hidden_until_unlock, base_recipe.__name__, base_recipe.hidden_until_unlock)

    @blueprintmethod
    def _build_visible_phase_sequence(self, phase):
        if phase.is_visible:
            self._visible_phase_sequence.append(phase)
        if phase.next_phases:
            next_phase = phase.next_phases[0]
            self._build_visible_phase_sequence(next_phase)

    @blueprintmethod
    def get_multiple_order_crafting_phase(self):
        if self.multiple_order_crafting_phase is not None:
            return self.phases.get(self.multiple_order_crafting_phase, None)

    @blueprintproperty
    def all_ingredients_required(self):
        if self.use_ingredients is None:
            return False
        return self.use_ingredients.all_ingredients_required and debug_ingredient_requirements

    @blueprintproperty
    def final_product_definition(self):
        return self.final_product.definition

    @blueprintproperty
    def final_product_definition_id(self):
        return self.final_product.definition.id

    @blueprintproperty
    def has_final_product_definition(self):
        return self.final_product.definition is not None

    @blueprintproperty
    def final_product_geo_hash(self):
        if self.thumbnail_geo_state:
            return sims4.hash_util.hash32(self.thumbnail_geo_state)
        return self.final_product_definition.thumbnail_geo_state_hash

    @blueprintproperty
    def final_product_material_hash(self):
        if self.thumbnail_material_state:
            return sims4.hash_util.hash32(self.thumbnail_material_state)
        return 0

    @blueprintproperty
    def final_product_type(self):
        return self.final_product.definition.cls

    @blueprintproperty
    def apply_tags(self):
        obj_info = self.final_product
        if obj_info is not None:
            return obj_info.apply_tags
        return set()

    @blueprintmethod
    def get_final_product_quality_adjustment(self, effective_skill):
        quality_adjustment = self.final_product.quality_adjustment
        skill_delta = effective_skill - self.base_quality_control_statistic_level
        quality_value = quality_adjustment.base_quality + skill_delta*quality_adjustment.skill_adjustment
        return quality_value

    @blueprintmethod
    def setup_crafted_object(self, crafted_object, crafter, is_final_product, random=None):
        self._setup_crafted_object(crafted_object, crafter, is_final_product, random=random)

    @blueprintmethod
    def _setup_crafted_object(self, crafted_object, crafter, is_final_product, random=None):
        pass

    @blueprintproperty
    def crafting_price(self):
        if self._no_initial_charge:
            return 0
        if isinstance(self.crafting_cost, int):
            return self.crafting_cost
        return int(self._retail_price*self.crafting_cost)

    @blueprintmethod
    def all_ingredients_available(self, candidate_ingredients, ingredient_cost_only=False):
        ingredients_requirements_to_use = None
        if ingredient_cost_only and self.ingredient_cost_only_ingredients is not None:
            ingredients_requirements_to_use = self.sorted_ingredients_only_requirements
        elif self.use_ingredients is not None:
            ingredients_requirements_to_use = self.sorted_ingredient_requirements
        else:
            return True
        ingredients_used = {}
        ingredients_found_count = 0
        ingredients_needed_count = 0
        for tuned_ingredient_factory in ingredients_requirements_to_use:
            ingredient_requirement = tuned_ingredient_factory()
            ingredient_requirement.attempt_satisfy_ingredients(candidate_ingredients, ingredients_used)
            ingredients_found_count += ingredient_requirement.count_satisfied
            ingredients_needed_count += ingredient_requirement.count_required
        return ingredients_found_count >= ingredients_needed_count

    @blueprintproperty
    def crafting_bucks_price(self):
        costs = {}
        for buck_cost in self.crafting_bucks_cost:
            amount = 0
            if isinstance(buck_cost.amount, int):
                amount = int(buck_cost.amount)
            else:
                amount = int(self._retail_price*buck_cost.amount)
            if amount == 0:
                continue
            if buck_cost.bucks_type in costs:
                costs[buck_cost.bucks_type] += amount
            else:
                costs[buck_cost.bucks_type] = amount
        return costs

    @blueprintproperty
    def crafting_bucks_refund_amounts(self):
        bucks = {}
        for buck_cost in self.crafting_bucks_cost:
            if buck_cost.amount > 0:
                bucks[buck_cost.bucks_type] = buck_cost.refund_on_cancel
        return bucks

    @blueprintproperty
    def retail_price(self):
        return self._retail_price

    @blueprintproperty
    def simoleon_value_modifiers(self):
        return self.final_product.simoleon_value_modifiers_map

    @blueprintproperty
    def simoleon_value_skill_curve(self):
        return self.final_product.simoleon_value_skill_curve

    @blueprintproperty
    def masterworks_data(self):
        return self.final_product.masterworks

    @blueprintproperty
    def quality_control_statistic(self):
        if self._quality_control_stat is not None:
            return self._quality_control_stat.statistic
        return self.required_skill

    @blueprintproperty
    def base_quality_control_statistic_level(self):
        if self._quality_control_stat is not None:
            return self._quality_control_stat.base_level
        return self.required_skill_level

    @blueprintproperty
    def required_skill_level(self):
        if self.skill_test is not None:
            return self.skill_test.skill_range_min
        return 0

    @blueprintproperty
    def required_skill(self):
        if self.skill_test is not None:
            return self.skill_test.skill

    @blueprintmethod
    def get_base_recipe(self):
        return self.base_recipe or self

    @blueprintmethod
    def get_linked_recipe(self, affordance):
        linked_recipe = self.linked_recipes_map.get(affordance)
        if linked_recipe is None:
            logger.error('Recipe {} is trying to be linked to affordance {}.  This is probably caused by the affordance not tuned on linked recipes mapping on the recipe', self, affordance, owner='camilogarcia')
            return self.base_recipe or self
        return linked_recipe

    @blueprintmethod
    def get_recipe_picker_name(self, *args):
        if self.multi_serving_name is not None:
            return self.multi_serving_name(*args)
        return self.name(*args)

    @blueprintmethod
    def get_recipe_name(self, *args):
        return self.name(*args)

    @blueprintmethod
    def get_display_name(self, *args):
        return self.name(*args)

    @blueprintmethod
    def get_price(self, is_retail=False, ingredient_modifier=1, multiplier=1, extra_cost=0):
        if is_retail:
            if self.retail_price != 0:
                original_price = self.retail_price
            else:
                original_price = self.crafting_price
            discounted_price = original_price*multiplier + extra_cost
            discounted_ingredients_price = discounted_price
        else:
            original_price = self.crafting_price + self.delta_ingredient_price
            discounted_price = (self.crafting_price + self.delta_ingredient_price)*multiplier + extra_cost
            discounted_ingredients_price = (self.crafting_price + int(self.delta_ingredient_price*ingredient_modifier))*multiplier + extra_cost
        return (original_price, int(discounted_price), int(discounted_ingredients_price))

    @blueprintmethod
    def get_bucks_prices(self, is_retail=False, multipliers={}, order_count=1):
        bucks_prices = self.crafting_bucks_price
        for (buck, buck_price) in bucks_prices.items():
            multiplier = multipliers.get(buck)
            if is_retail and self.retail_price != 0:
                original_price = self.retail_price
            else:
                original_price = bucks_prices[buck]
            if multiplier is not None:
                discounted_price = original_price*multiplier
                bucks_prices[buck] = int(discounted_price)
            if order_count is not None:
                bucks_prices[buck] *= order_count
        return bucks_prices

    @blueprintmethod
    def calculate_autonomy_weight(self, sim):
        total_weight = self.autonomy_weight
        for (buff, weight) in self.buff_weight_multipliers.items():
            if sim.has_buff(buff):
                total_weight *= weight
        return total_weight

    @blueprintproperty
    def total_visible_phases(self):
        return len(self._visible_phase_sequence)

    @blueprintmethod
    def get_visible_phase_index(self, phase):
        if phase in self._visible_phase_sequence:
            return self._visible_phase_sequence.index(phase) + 1
        return 0

    @blueprintproperty
    def is_single_phase_recipe(self):
        return len(self._phases) == 1

    @blueprintproperty
    def tuning_tags(self):
        return self.recipe_tags

    @blueprintmethod
    def update_hovertip(self, owner, crafter=None):
        description = self.recipe_description(crafter)
        genre = Genre.get_genre_localized_string(owner)
        if genre is not None:
            description = LocalizationHelperTuning.get_new_line_separated_strings(description, genre)
        if self.value_text is not None:
            localized_value = self.value_text(owner.current_value)
            description = LocalizationHelperTuning.get_new_line_separated_strings(description, localized_value)
        owner.update_tooltip_field(TooltipFields.recipe_description, description, should_update=True)

    @property
    def debug_name(self):
        return type(self).__name__

    if TYPE_CHECKING:
        QueryCallable = Callable([Phase], bool)

    @blueprintmethod
    def query_phases(self, query:'QueryCallable') -> 'bool':
        instanced_phases = self.phases if self.has_instanced_phases else self.create_instanced_phases()
        phases = instanced_phases.values()
        for phase in phases:
            if query(phase):
                return True
        return False

    @blueprintproperty
    def phases(self):
        if not self.has_instanced_phases:
            self.setup_instanced_phases()
        return self._instanced_phases

    @blueprintproperty
    def first_phases(self) -> 'List[Phase]':
        if not self.has_instanced_phases:
            self.setup_instanced_phases()
        return self._first_phase_instances

    total_time = 0

    @blueprintmethod
    def setup_instanced_phases(self) -> 'None':
        instanced_phases = self.create_instanced_phases()
        for phase in instanced_phases.values():
            if phase.id not in self._instanced_phases:
                self._instanced_phases[phase.id] = phase
            if phase.id in self._first_phases:
                self._first_phase_instances.append(phase)
        self.has_instanced_phases = True
        from crafting.serving_interactions import ChooseDeliverySuperInteraction
        self.serve_affordance = None
        for phase in self._instanced_phases.values():
            phase.recipe_tuning_loaded()
            if phase.super_affordance is not None and issubclass(phase.super_affordance, ChooseDeliverySuperInteraction):
                self.serve_affordance = phase.super_affordance
        if self._first_phase_instances:
            self._build_visible_phase_sequence(self._first_phase_instances[0])

    @blueprintmethod
    def create_instanced_phases(self) -> 'Dict[PhaseName, Phase]':
        return {phase_id: phase(recipe=self, phase_id=phase_id) for (phase_id, phase) in self._phases.items()}

    @blueprintmethod
    def debug_dump(self, dump=dump_logger.warn):
        dump('Recipe Name: {}'.format(type(self).__name__))
        dump('Phases: {}'.format(len(self._instanced_phases)))
        for phase in self._instanced_phases.values():
            dump('  Phase {}:'.format(phase.id))
            if phase.num_turns > 0:
                dump('    Turns: {}'.format(phase.turns))

class CraftingObjectType(TuningClassMixin, metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.RECIPE)):
    INSTANCE_TUNABLES = {'unavailable_tooltip': TunableLocalizedStringFactory(description='Tooltip displayed when there are no objects of this type and one is required.')}

def destroy_unentitled_craftables():
    entitlement_map = {}
    objects_to_destroy = list()
    for obj in itertools.chain(services.object_manager().values(), services.inventory_manager().values()):
        crafting_component = obj.crafting_component
        if crafting_component is not None:
            recipe = crafting_component.get_recipe()
            if recipe is None:
                objects_to_destroy.append(obj)
            elif recipe is not None and recipe.entitlement:
                if recipe.entitlement in entitlement_map:
                    entitled = entitlement_map[recipe.entitlement]
                else:
                    entitled = mtx.has_entitlement(recipe.entitlement)
                    entitlement_map[recipe.entitlement] = entitled
                if not entitled:
                    objects_to_destroy.append(obj)
    for obj in objects_to_destroy:
        obj.destroy(source=obj, cause='Destroying unentitled craftables.')

