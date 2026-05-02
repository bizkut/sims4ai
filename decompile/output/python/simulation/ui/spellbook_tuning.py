# Decompiled with unpyc3
import services
from audio.tunable_audio import TunableAudioAllPacks
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory
from sims4.resources import Types
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableTuple, OptionalTunable, TunableRange, TunableVariant, TunableList, TunableReference, TunableEnumEntry, TunableMapping
from sims4.tuning.tunable_base import GroupNames
from ui.book_tuning import BookCategoryDisplayType

class SpellbookCategoryData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'content_list': TunableTuple(description="""
            Tuning used for the content list.
            """, icon=TunableIconAllPacks(description="""
                Icon used to display this category in the content list.
                """), tooltip=OptionalTunable(description="""
                Tooltip used in the spellbook for this category.
                If unset, no tooltip is shown.
                """, tunable=TunableLocalizedString())), 'front_page': TunableTuple(description="""
            Tuning used for the first page of the category.
            """, category_description=OptionalTunable(description="""
                Description used in the spellbook.
                If unset, description is not shown.
                """, tunable=TunableLocalizedString()), icon=TunableIconAllPacks(description="""
                Icon used to display this category in first page.
                """)), 'page': TunableTuple(description="""
            Tuning used for pages other than the front page of the category.
            """, icon=OptionalTunable(description="""
                Icon shown on each page of this category.
                """, tunable=TunableIconAllPacks())), 'tab': TunableTuple(description="""
            Tuning used to display the category on the tabs at the
            top of the book.
            """, icon=TunableIconAllPacks(description="""
                Icon used to display the category on a tab.
                """), tooltip=OptionalTunable(description="""
                Tooltip used in the spellbook on the the tab for this category.
                If unset, Category Name is used.
                """, tunable=TunableLocalizedString())), 'category_name': TunableLocalizedString(description='Name of this category'), 'content': TunableVariant(spells=TunableTuple(entries=TunableList(description="""
                    List of spells in this category.
                    """, tunable=TunableReference(description='The spell.', manager=services.get_instance_manager(Types.SPELL), pack_safe=True)), category_type=TunableEnumEntry(description="""
                    The category this corresponds to.
                    """, tunable_type=BookCategoryDisplayType, default=BookCategoryDisplayType.WITCH_PRACTICAL_SPELL, invalid_enums=(BookCategoryDisplayType.WITCH_POTION,))), potions=TunableTuple(entries=TunableList(description="""
                    List of potions in this category.
                    """, tunable=TunableReference(description="The potion's recipe.", manager=services.get_instance_manager(Types.RECIPE), class_restrictions=('Recipe',), pack_safe=True)), locked_args={'category_type': BookCategoryDisplayType.WITCH_POTION}), default='spells')}

class SpellbookRecipeData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'potion_description': OptionalTunable(description="""
            Description used in the spellbook.
            If unset, uses the recipe description.
            """, tunable=TunableLocalizedString()), 'locked_description': OptionalTunable(description="""
            Description used in the spellbook if potion is not yet unlocked.
            If unset, uses potion_description.
            """, tunable=TunableLocalizedString()), 'icon': TunableIconAllPacks(description="""
            Icon used to display this recipe in the spellbook.
            """), 'tooltip': OptionalTunable(description="""
            Tooltip used in the spellbook.
            If unset, no tooltip is shown.
            """, tunable=TunableLocalizedString())}

class SpellbookTuning:
    FRONT_PAGE_DATA = TunableTuple(description="""
        UI-specific data used to display front page.
        """, title=TunableLocalizedStringFactory(description="""
            The title to use on the front page of the spellbook.
            """), icon=OptionalTunable(description="""
            Image displayed on front page of spellbook.
            If unset, image is not shown.
            """, tunable=TunableIconAllPacks()), page_description=OptionalTunable(description="""
            Description used for this page in the spellbook.
            If unset, description is not shown.
            """, tunable=TunableLocalizedString()))
    CATEGORY_LIST_DATA = TunableTuple(description="""
        UI-specific data used to display second page of the spellbook.
        """, title=TunableLocalizedStringFactory(description="""
            The title to use on the category list of the spellbook.
            """), icon=OptionalTunable(description="""
            Icon used on the category list page of the spellbook.
            """, tunable=TunableIconAllPacks()), page_description=OptionalTunable(description="""
            Description used for this page in the spellbook.
            If unset, description is not shown.
            """, tunable=TunableLocalizedString()))
    CATEGORY_DATAS = TunableList(description="""
        A list of a spellbook category data.
        """, tunable=SpellbookCategoryData.TunableFactory(), tuning_group=GroupNames.UI)
    POTION_DISPLAY_DATA = TunableMapping(description="""
        A mapping of a potion's recipe to it's spellbook display data. 
        """, key_type=TunableReference(description="""
            The potion's recipe.
            """, manager=services.get_instance_manager(Types.RECIPE), class_restrictions=('Recipe',), pack_safe=True), value_type=SpellbookRecipeData.TunableFactory(), tuning_group=GroupNames.UI)
    INGREDIENTS_LABEL = TunableLocalizedString(description="""
        Text used to display ingredients label for a spell or potion.
        
        e.g. \"Ingredients:\"
        """, tuning_group=GroupNames.UI)
    PROGRESS_LABEL = TunableLocalizedString(description="""
        Text used to display field name for progress into a specific
        category.
        
        e.g. \"Learned:\"
        """, tuning_group=GroupNames.UI)
    PROGRESS_TEXT_FORMAT = TunableLocalizedStringFactory(description="""
        Text used to display the progress towards completing a specific
        category.  Takes current items learned and and total available.

        e.g. \"{0.Number}/{1.Number}\"
        """, tuning_group=GroupNames.UI)
    CATEGORY_FRONT_PAGE_ENTRY_COUNT = TunableRange(description=""",
        Number of entries allotted for the front page of a category section.
        """, tunable_type=int, minimum=0, tuning_group=GroupNames.UI, default=2)
    CATEGORY_ENTRY_COUNT = TunableRange(description=""",
        Number of entries allotted for the subsequent pages of a category section.
        """, tunable_type=int, minimum=1, tuning_group=GroupNames.UI, default=4)
    INGREDIENT_FORMAT = TunableLocalizedStringFactory(description="""
        The format used for ingredients in the spellbook.
        First parameter will be name of ingredient, second will be quantity required.
        e.g. {0.String}({1.Number}) = \"Frog(1)\"
        """, tuning_group=GroupNames.UI)

