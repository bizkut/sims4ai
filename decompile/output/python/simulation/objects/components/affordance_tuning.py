# Decompiled with unpyc3
from interactions.base.basic import TunableBasicContentSet, TunableBasicExtras
from interactions.utils.outcome import TunableOutcome, TunableOutcomeActions
from interactions.utils.tunable import TunableStatisticAdvertisements
from objects.components import Component, types, componentmethod_with_fallback
from sims4.tuning.tunable import TunableList, TunableReference, HasTunableFactory, TunableMapping, TunableTuple
from statistics.skill_loot_data import TunableSkillLootData
import event_testing.tests
import services
import sims4.log
logger = sims4.log.Logger(types.AFFORDANCE_TUNING_COMPONENT.class_attr)

class AffordanceTuningComponent(Component, HasTunableFactory, component_name=types.AFFORDANCE_TUNING_COMPONENT):
    FACTORY_TUNABLES = {'affordance_map': TunableMapping(key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True, description='Affordance with additional tuning.'), value_type=TunableTuple(tests=event_testing.tests.TunableTestSetWithTooltip(description="""
                    Additive: These test will be used in addition to any tests
                    tuned on the affordance.
                    """), skill_loot_data=TunableSkillLootData(description="""
                    Override: This will be used instead of any skill loot data
                    tuned on the affordance.
                    """), false_ads=TunableStatisticAdvertisements(description="""
                    Additive: These will be used in addition to any false
                    advertisements tuned on the affordance.
                    """), outcome=TunableOutcome(description="""
                    Additive: This will be used in addition to Outcome tuned
                    on the affordance.
                    """, outcome_locked_args={'cancel_si': None, TunableOutcomeActions.ADD_TARGET_AFFORDANCE_LOOT_KEY: False}, animation_callback=None), basic_content=TunableBasicContentSet(description="""
                    Additive: This will be used in addition to any Basic
                    Content tuned on the affordance.
                    """, animation_callback=None, one_shot=True, flexible_length=True, no_content=True, default='no_content'), basic_extras=TunableBasicExtras(description="""
                    Additive: This will be used in addition to any Basic
                    Extras tuned on the affordance.
                    """), loot_list=TunableList(TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions='LootActions'), description="""
                        Additive: This will be used in addition to any Loot
                        Lists tuned on the affordance.
                        """)), description="""
                Affordance->Additional Tuning map.  Look at individual fields
                to see if the tuning is an override or additive.
                """)}

    def __init__(self, owner, affordance_map=None):
        super().__init__(owner)
        self._affordance_map = affordance_map

    def _create_tuning_accessor(name, fallback):

        @componentmethod_with_fallback(fallback)
        def tuning_accessor(self, interaction):
            tuning = self._affordance_map.get(interaction.get_interaction_type())
            if tuning is None:
                return fallback(interaction)
            return getattr(tuning, name)

        tuning_accessor.__name__ = 'get_affordance_' + name
        return tuning_accessor

    get_affordance_tests = _create_tuning_accessor('tests', lambda interaction: None)
    get_affordance_loot_list = _create_tuning_accessor('loot_list', lambda interaction: [])
    get_affordance_skill_loot_data = _create_tuning_accessor('skill_loot_data', lambda interaction: None)
    get_affordance_false_ads = _create_tuning_accessor('false_ads', lambda interaction: ())
    get_affordance_outcome = _create_tuning_accessor('outcome', lambda interaction: None)
    get_affordance_basic_content = _create_tuning_accessor('basic_content', lambda interaction: None)
    get_affordance_basic_extras = _create_tuning_accessor('basic_extras', lambda interaction: ())
    del _create_tuning_accessor

