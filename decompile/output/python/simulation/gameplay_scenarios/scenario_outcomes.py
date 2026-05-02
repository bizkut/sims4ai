# Decompiled with unpyc3
from filters.tunable import TunableSimFilter
from gameplay_scenarios.scenario_tests_set import ScenarioTestSet
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableList, TunableTuple, Tunable, TunableReference, TunableResourceKey
import services
import sims4
from sims4.tuning.tunable_base import GroupNames, ExportModes

class ScenarioPhaseLoot(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'loots': TunableList(description="""
            A list of loots to apply as a scenario outcome.
            """, tunable=TunableTuple(description='\n                ', scenario_loot=TunableTuple(description="""
                    A loot action and a list of targets.
                    """, loot_action=TunableReference(description="""
                        An action that will be applied to everyone in the list of targets.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), actor_role=TunableReference(description="""
                        The role of main targets for the loot.
                        Loot will be applied to every sim in the scenario with the specified role using that sim as the 
                        actor participant in the loot.
                        E.g. loot that is applied to \"Actor\" will be applied to the every sim in the specified role
                        E.g. loot that is applied to \"SignificantOtherActor\" will be applied to the significant others 
                        of every sim in the specified role.
                        Leave this empty if loot subject(s) are globally available participants that aren't related to 
                        sims in a role.  E.g. \"ActiveHousehold\", \"AllInstancedSims\".
                        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), secondary_actor_role=TunableReference(description="""
                        The role of secondary targets for the loot.
                        Fill secondary target only for loots requiring pair of sims. Like relationship loots.
                        Loot will be applied between every pair of sims in the scenario with (actor_role, secondary_actor_role)
                        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), actor_sim_filter=TunableReference(description="""
                        An alternative way(to actor_role) to access sim_info for the loots requiring \"Actor\". 
                        This will not create a new sim like in situations. 
                        It is just a reference for the sim filter in the scenario_npc_sims.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True), secondary_actor_sim_filter=TunableReference(description="""
                        An alternative way(to secondary_actor_role) to access sim_info for the loots requiring \"Actor\". 
                        This will not create a new sim like in situations. 
                        It is just a reference for the sim filter in the scenario_npc_sims.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True))))}

class ScenarioOutcome(metaclass=sims4.tuning.instances.HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET)):
    INSTANCE_TUNABLES = {'visible': Tunable(description="""
            If checked, the outcome text will be visible in the UI, such as in the scenario cards.
            """, tunable_type=bool, default=True, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'scenario_outcome_loot': ScenarioPhaseLoot.TunableFactory(description="""
            Loot Actions for the outcome of the scenario.
            """), 'outcome_title_text': TunableLocalizedString(description="""
            The text that will display as the player-facing for
            outcome title.
            """, allow_none=True, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'outcome_description_text': TunableLocalizedString(description="""
            The text that will display as the player-facing for
            outcome description.
            """, allow_none=True, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'outcome_next_steps_text': TunableLocalizedString(description="""
            The text that will display when this outcome is achieved to
            let the player know how they can continue with the household
            they played the scenario with.
            """, allow_none=True, tuning_group=GroupNames.UI), 'outcome_icon': TunableResourceKey(description=""",
            The icon to show next to this outcome's description
            in the outcome panel.
            """, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE, tuning_group=GroupNames.UI), 'outcome_reward_icon': TunableResourceKey(description=""",
            The icon to show under the reward section of the scenario
            outcome panel.
            """, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE, tuning_group=GroupNames.UI), 'outcome_reward_icon_tooltip': TunableLocalizedString(description="""
            Tooltip text for the reward icon.
            """, allow_none=True, tuning_group=GroupNames.UI), 'outcome_bonus_reward_icon': TunableResourceKey(description=""",
            If enabled, the icon to show under the bonus reward section
            of the scenario outcome panel.
            """, allow_none=True, resource_types=sims4.resources.CompoundTypes.IMAGE, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'outcome_bonus_reward_icon_tooltip': TunableLocalizedString(description="""
            Tooltip text for the bonus reward icon.
            """, allow_none=True, tuning_group=GroupNames.UI), 'tests': ScenarioTestSet.TunableFactory(description="""
            A set of tests that all of them should pass to reach this scenario outcome.
            """, tuning_group=GroupNames.TESTS)}

