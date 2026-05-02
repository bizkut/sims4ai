# Decompiled with unpyc3
import services
import sims4
from filters.tunable import TunableSimFilter
from interactions.utils.tunable_icon import TunableIcon
from sims4.tuning.tunable import TunableTuple, TunableEnumEntry, Tunable, HasTunableFactory, AutoFactoryInit, TunableReference, TunableList
from sims4.tuning.tunable_base import GroupNames, ExportModes

class ScenarioPhaseGoal(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'goal': TunableTuple(description="""
            Data containing the SituationGoal and any additional data about that goal specific to the scenario.
            """, situation_goal=TunableReference(description="""
                A SituationGoal.
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL), export_modes=ExportModes.ServerXML), outcome_header_icon=TunableIcon(description="""
                The icon that sits next to the header text for each goal
                in the ScenarioLivePanel.
                """, export_modes=ExportModes.ServerXML, allow_none=True, tuning_group=GroupNames.UI), required_pack=TunableEnumEntry(description="""
                The pack that the goal may require.
                """, tunable_type=sims4.common.Pack, default=sims4.common.Pack.BASE_GAME), mandatory=Tunable(description="""
                If checked, the goal must be completed in order to complete the phase.
                """, tunable_type=bool, default=True, export_modes=ExportModes.ServerXML), hidden=Tunable(description="""
                If checked, this goal will not appear until it has been completed. The
                goal must still be marked as visible to appear once it has been completed.
                """, tunable_type=bool, default=False, export_modes=ExportModes.ServerXML), goal_loot=TunableList(description="""
                A list of loots to apply as a scenario outcome.
                """, tunable=TunableTuple(description="""
                A collection of loot actions. Use loot_with_scenario_role for actions requiring actor as subject.
                    """, scenario_loot=TunableTuple(description="""
                        A loot action and a list of targets.              
                        """, loot_action=TunableReference(description="""
                            An action that will be applied to everyone in the list of targets.
                            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), actor_role=TunableReference(description="""
                            The role of main targets for the loot.
                            Leave this empty when loot subject is something other than Actor.
                            Loot will be applied to every sim in the scenario with specified role.
                            Useful for applying loot to the household as a whole by applying it to a role that only one sim 
                            in the household has.
                            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), secondary_actor_role=TunableReference(description="""
                            The role of secondary targets for the loot.
                            Fill secondary target only for loots requiring pair of sims. Like relationship loots.
                            Loot will be applied between every pair of sims in the scenario with (actor_role, secondary_actor_role)
                            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), actor_sim_filter=TunableReference(description="""
                            An alternative way(to actor_role) to access sim_info for the tests requiring \"Actor\". 
                            This will not create a new sim like in situations. 
                            It is just a reference for the sim filter in the scenario_npc_sims.           
                            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True), secondary_actor_sim_filter=TunableReference(description="""
                            An alternative way(to secondary_actor_role) to access sim_info for the loots requiring \"Actor\". 
                            This will not create a new sim like in situations. 
                            It is just a reference for the sim filter in the scenario_npc_sims.           
                            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True), export_class_name='LootWithScenarioRole'), export_class_name='ScenarioPhaseGoalLoot')), loot_on_instantiate=TunableList(description="""
                A list of loots to apply as when goal is activated for the first time and on game load.
                Be careful using this loot, since it is applied in every load it might result in applying the loot multiple times.
                """, tunable=TunableTuple(description="""
                    A collection of loot actions. Use loot_with_scenario_role for actions requiring actor as subject.
                    """, scenario_loot=TunableTuple(description="""
                        A loot action and a list of targets.              
                        """, loot_action=TunableReference(description="""
                            An action that will be applied to everyone in the list of targets.
                            """, manager=services.get_instance_manager(sims4.resources.Types.ACTION), class_restrictions=('LootActions',), pack_safe=True), actor_role=TunableReference(description="""
                            The role of main targets for the loot.
                            Leave this empty when loot subject is something other than Actor.
                            Loot will be applied to every sim in the scenario with specified role.
                            Useful for applying loot to the household as a whole by applying it to a role that only one sim 
                            in the household has.
                            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), secondary_actor_role=TunableReference(description="""
                            The role of secondary targets for the loot.
                            Fill secondary target only for loots requiring pair of sims. Like relationship loots.
                            Loot will be applied between every pair of sims in the scenario with (actor_role, secondary_actor_role)
                            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('ScenarioRole',), allow_none=True), actor_sim_filter=TunableReference(description="""
                            An alternative way(to actor_role) to access sim_info for the tests requiring \"Actor\". 
                            This will not create a new sim like in situations. 
                            It is just a reference for the sim filter in the scenario_npc_sims.           
                            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True), secondary_actor_sim_filter=TunableReference(description="""
                            An alternative way(to secondary_actor_role) to access sim_info for the loots requiring \"Actor\". 
                            This will not create a new sim like in situations. 
                            It is just a reference for the sim filter in the scenario_npc_sims.           
                            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=TunableSimFilter, tuning_group=GroupNames.SIM_FILTER, allow_none=True), export_class_name='LootWithScenarioRoleOnInstantiate'), export_class_name='ScenarioPhaseGoalLootOnInstantiate')), export_class_name='TunableScenarioPhaseGoalData')}

