# Decompiled with unpyc3
from interactions.utils.interaction_elements import XevtTriggeredElement
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, OptionalTunable, TunableEnumEntry
from ui.notebook_tuning import NotebookCategories, NotebookSubCategories
import sims4.log
logger = sims4.log.Logger('Notebook')

class NotebookDisplayElement(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'initial_selected_category': OptionalTunable(description="""
            If enabled, this tuned category will be opened/selected initially 
            in the notebook. Otherwise, as default, leftmost category will be 
            selected.
            """, tunable=TunableEnumEntry(description="""
                Initial notebook categories.
                """, tunable_type=NotebookCategories, default=NotebookCategories.INVALID, invalid_enums=(NotebookCategories.INVALID,), pack_safe=True)), 'initial_selected_subcategory': OptionalTunable(description="""
            If enabled, this tuned subcategory will be opened/selected initially 
            in the notebook. Otherwise, as default, leftmost subcategory will be 
            selected.
            """, tunable=TunableEnumEntry(description="""
                Initial notebook subcategories.
                """, tunable_type=NotebookSubCategories, default=NotebookSubCategories.INVALID, invalid_enums=(NotebookSubCategories.INVALID,), pack_safe=True))}

    def _do_behavior(self):
        if self.interaction.sim.sim_info.notebook_tracker is None:
            logger.error("Trying to display a notebook on {} but that Sim doesn't have a notebook tracker. LOD issue?", self.interaction.sim)
            return False
        self.interaction.sim.sim_info.notebook_tracker.generate_notebook_information(initial_selected_category=self.initial_selected_category, initial_selected_subcategory=self.initial_selected_subcategory)
        return True

