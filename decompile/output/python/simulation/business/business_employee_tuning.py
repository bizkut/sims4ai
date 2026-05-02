# Decompiled with unpyc3
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunablePackSafeReference, TunableMapping, TunablePercent, TunableRange, TunablePackSafeResourceKey, TunableReference, TunableResourceKey, TunableTuple
from sims4.tuning.tunable_base import GroupNames
from snippets import define_snippet
import services
import sims4.resources

class BusinessEmployeeData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'career': TunableReference(description="""
            The Career that employees of this type will have applied to them.
            """, manager=services.get_instance_manager(sims4.resources.Types.CAREER)), 'employee_count_default': TunableRange(description="""
            The number of this type of employee the player will be able to hire by default
            """, tunable_type=int, default=1, minimum=0), 'employee_count_max': TunableRange(description="""
            The maximum number of employees allowed to be hired. This assumes
            all perks have been unlocked.
            """, tunable_type=int, default=3, minimum=0), 'employee_skills': TunableMapping(description="""
            A mapping of employee skills to their data.
            """, key_type=TunableReference(description="""
                A skill on the employee. The Sim Filter that generates this
                employee should also apply this skill.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Skill',), pack_safe=True), value_type=TunableTuple(description="""
                The data associated with the tuned employee skill.
                """, weight=TunablePercent(description="""
                    The weight of this skill's completion level. This is used to
                    compute a weighted average of skill completion.
                    
                    e.g. If all skills are maxed out, and their weights are all
                    100%, the average completion is 100%.
                    
                    If there are two skills, both maxed out, one of which has a 50%
                    weight while the other has a 100% weight, the average completion
                    is 75%.
                    """, default=100), business_summary_description=TunableLocalizedString(description="""
                    The description displayed in the business summary UI for
                    this skill.
                    """))), 'weighted_skill_to_career_level_ratio': TunableRange(description="""
            The ratio between the computed weighted average of the employee skills
            and the desired career level within the retail career.
            
            e.g. All skills are equally weighted, and the average skill level is 50%
            completion.
            
            If this value is 100%, then the employee will start in (and desire to
            be), at 50% progression within the career.
            
            If this value is 50%, then the employee will start in (and desire to
            be), at 25% progression within the career.
            """, tunable_type=float, default=1, minimum=0), 'career_level_delta_buffs': TunableMapping(description="""
            A dictionary mapping the delta in career level and desired
            career level to a buff that is applied when employee matches the delta.
            
            e.g. A Sim is hired at their desired career level. They would be
            awarded the buff corresponding to entry '0'.
            
            e.g. A Sim is hired at a level 2 employee but desires to be level 5.
            They would be awarded the buff corresponding to '-3'.
            """, key_type=int, value_type=TunablePackSafeReference(description="""
                The buff to be awarded when the specified difference between
                career level and desired career level matches.
                """, manager=services.get_instance_manager(sims4.resources.Types.BUFF))), 'satisfaction_commodity': TunablePackSafeReference(description="""
            The commodity representing this employee type's satisfaction. Its
            states are used to populate the UI for the business.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',)), 'potential_employee_pool_filter': TunablePackSafeReference(description="""
            The filter to use when looking at Sims to hire this employee type.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER)), 'potential_employee_pool_size': TunableRange(description="""
            The number of Sims shown in the hire picker. If you want the cap
            raised, you'll need to chat with a GPE. There are performance
            concerns with generating too many SimInfos.
            """, tunable_type=int, default=6, minimum=1, maximum=9), 'uniform_pose': TunablePackSafeReference(description="""
            The post that mannequins in CAS are in when designing the uniform
            for this employee type.
            """, manager=services.get_instance_manager(sims4.resources.Types.ANIMATION), class_restrictions=('ObjectPose',)), 'uniform_male': TunablePackSafeResourceKey(description="""
            The SimInfo file to use when editing male uniforms for this employee type.
            """, default=None, resource_types=(sims4.resources.Types.SIMINFO,)), 'uniform_female': TunablePackSafeResourceKey(description='\n            ', default=None, resource_types=(sims4.resources.Types.SIMINFO,)), 'interaction_hire': TunablePackSafeReference(description="""
            The interaction to run when hiring this type of employee via the UI.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'interaction_fire': TunablePackSafeReference(description="""
            The interaction to run when firing this type of employee via the UI.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'interaction_promote': TunablePackSafeReference(description="""
            The interaction to run when promoting this type of employee via the UI.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'interaction_demote': TunablePackSafeReference(description="""
            The interaction to run when demoting this type of employee via the UI.
            """, manager=services.get_instance_manager(sims4.resources.Types.INTERACTION)), 'job_name': TunableLocalizedString(description="""
            The name of this business job.
            """, tuning_group=GroupNames.UI), 'job_icon': TunableResourceKey(description="""
            The icon for this business job.
            """, resource_types=sims4.resources.CompoundTypes.IMAGE, tuning_group=GroupNames.UI)}

(_, TunableBusinessEmployeeDataSnippet) = define_snippet('BusinessEmployeeData', BusinessEmployeeData.TunableFactory())
