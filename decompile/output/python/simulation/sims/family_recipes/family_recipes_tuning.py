# Decompiled with unpyc3
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4.tuning.tunable import TunableTuple, TunableList, TunablePackSafeReference, TunableVariant, Tunable, OptionalTunable, TunableMapping, TunableReference
from sims4.localization import TunableLocalizedStringFactory, TunableLocalizedString
from buffs.tunable import TunableBuffReference
from crafting.crafting_ingredients import IngredientRequirementByDef, IngredientRequirementByTag
import services
from sims4.resources import Types
from ui.ui_dialog import UiDialogOkCancel
from vfx import PlayEffect

class FamilyRecipesTuning:
    FAMILY_RECIPE_DATA = TunableTuple(description="""
        Family recipes config data
        """, ingredients=TunableList(description="""
            List of ingredient requirements.
            Test will succeed if all listed ingredient were used in the crafting process.
            """, tunable=TunableVariant(description="""
                Possible ingredient mapping by object definition of by 
                catalog object Tag.
                """, ingredient_by_definition=IngredientRequirementByDef.TunableFactory(ingredient_override=(True,)), ingredient_by_tag=IngredientRequirementByTag.TunableFactory())), buffs=TunableList(description="""
            The buffs to display in the family recipe creation picker dialog.
            """, tunable=TunableTuple(buff_reference=TunableBuffReference(description="""
                    Buff reference to add to the family recipe.
                    """, pack_safe=True), locked=Tunable(description="""
                    If checked, the buff have to be unlocked.
                    """, tunable_type=bool, default=False), locked_tooltip=OptionalTunable(description="""
                    If defined, tooltip to be shown when buff is locked
                    """, tunable=TunableLocalizedString()), buff_description=TunableLocalizedString(description="""
                    Description for family recipe buffs within the buff picker.
                    """), icon=TunableIconAllPacks(description="""
                    Icon to be displayed for buff
                    """))), family_recipe_text=TunableTuple(description="""
            Values to use when setting up the tooltips for family recipe.
            """, buff_already_in_use_text=TunableLocalizedStringFactory(description='{0.String} currently uses this buff'), locked_buff=TunableLocalizedString(description='This buff is locked. Live experiences to unlock it.'), family_recipe_name_text=TunableLocalizedStringFactory(description='{0.String}')), cost_modifier_based_on_size=TunableMapping(description="""
            Adjust buff costs based on serving sizes
            """, key_type=TunableReference(description="""
                The recipe quality state value.
                """, manager=services.get_instance_manager(Types.OBJECT_STATE), class_restrictions='ObjectStateValue'), value_type=Tunable(description="""
                Modifier by which the price of recipes will be multiplied.
                """, tunable_type=float, default=1)), family_recipe_vfx=PlayEffect.TunableFactory(description="""
            The effect to play on the crafted family recipe.
            """), retroactive_buff_unlocks=TunableList(description="""
            A list of loots to apply to the sim. The loot list will be applied
            to the Sim when the Sim is first initialized and the EP18 content is available.
            """, tunable=TunableReference(description="""
                Loot applied to the sim to grant initial buff unlocks.
                """, manager=services.get_instance_manager(Types.ACTION), class_restrictions=('LootActions',), pack_safe=True)))
    FAMILY_RECIPE_NOTEBOOK_DATA = TunableTuple(description="""
        Values to use when setting up the tooltips for family.
        """, reference_notebook_entry=TunablePackSafeReference(description="""
           Reference to a notebook entry where we will get the core notebook
           data (category, subcategory).   
           """, manager=services.get_instance_manager(Types.NOTEBOOK_ENTRY)), family_recipe_notebook_text=TunableTuple(description="""
           Values to use when setting up the text tooltips for family recipe.
           """, buff_notebook_text=TunableLocalizedStringFactory(description='Grants:'), extra_ingredient_notebook_text=TunableLocalizedStringFactory(description='Extra ingredient:'), base_recipe_notebook_text=TunableLocalizedStringFactory(description='Base recipe:'), original_creator_notebook_text=TunableLocalizedStringFactory(description='Original Creator: {0.String}')))
    FAMILY_RECIPE_REPLACE_DIALOG = UiDialogOkCancel.TunableFactory(description="""
        A dialog that is shown when a Sim is going to learn a family recipe 
        with a buff it already has in another family recipe.
        """)

