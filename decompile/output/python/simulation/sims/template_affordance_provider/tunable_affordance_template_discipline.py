# Decompiled with unpyc3
from interactions.utils.loot_element import LootElement
from sims.template_affordance_provider.tunable_affordance_template_base import TunableAffordanceTemplateBase
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableReference, TunableList, TunableVariant
import services
import sims4.resources

class TunableDisciplineBasicExtras(TunableList):

    def __init__(self, **kwargs):
        super().__init__(description="""
            Basic Extras to run at the outcome of this template interaction.
            """, tunable=TunableVariant(loot=LootElement.TunableFactory()), **kwargs)

class TunableAffordanceTemplateDiscipline(HasTunableSingletonFactory, AutoFactoryInit, TunableAffordanceTemplateBase):
    FACTORY_TUNABLES = {'template_affordance': TunableReference(description="""
            The affordance to use as a template.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), class_restrictions=('DisciplineTemplateSuperInteraction', 'DisciplineTemplateSocialSuperInteraction'), pack_safe=True), 'display_name_override': TunableLocalizedStringFactory(description="""
            The name to use for this template interaction.
            """), 'outcome_basic_extras': TunableDisciplineBasicExtras()}

    def get_template_affordance(self):
        return self.template_affordance

    def get_template_kwargs(self):
        return {'template_display_name': self.display_name_override, 'template_outcome_basic_extras': self.outcome_basic_extras}

