# Decompiled with unpyc3
import objects
import services
import sims4.resources
from drama_scheduler.drama_node_types import DramaNodeType
from interactions import ParticipantType
from interactions.utils.loot_basic_op import BaseLootOperation
from sims4.tuning.tunable import TunableReference, TunableList
from tag import TunableTag

class SetSituationSpecialObjectLootOp(BaseLootOperation):
    FACTORY_TUNABLES = {'situation': TunableReference(description="""
            The Situation to which the target object is added. If the subject Sim is not in this situation,
            nothing will happen.
            """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION))}

    def __init__(self, situation, **kwargs):
        super().__init__(target_participant_type=ParticipantType.Object, **kwargs)
        self._situation = situation

    def _apply_to_subject_and_target(self, subject, target, resolver):
        drama_scheduler = services.drama_scheduler_service()
        for drama_node in drama_scheduler.get_scheduled_nodes_by_drama_node_type(DramaNodeType.PLAYER_PLANNED):
            situation_seed = drama_node.get_situation_seed()
            if situation_seed.situation_type.guid64 == self._situation.guid64 and situation_seed.host_sim_id == subject.id:
                situation_seed.special_object_definition_id = target.definition.id
                crafting_component = target.get_component(objects.components.types.CRAFTING_COMPONENT)
                if crafting_component is not None:
                    recipe_name = crafting_component.get_recipe().get_recipe_name()
                    situation_seed.special_object_name = recipe_name
                return

class CancelSituationGoal(BaseLootOperation):
    FACTORY_TUNABLES = {'situation_tag': TunableTag(description="""
            The Situation tag to which we will cancel one or multiple situation goals
            """, filter_prefixes=('Situation',)), 'situation_goals': TunableList(description="""
            List of every goals that will be cancelled
            """, tunable=TunableReference(description="""
                Situation goal that will be cancelled
                """, manager=services.get_instance_manager(sims4.resources.Types.SITUATION_GOAL), pack_safe=True))}

    def __init__(self, situation_tag, situation_goals, **kwargs):
        super().__init__(target_participant_type=ParticipantType.Object, **kwargs)
        self._situation_tag = situation_tag
        self._situation_goals = situation_goals

    def _apply_to_subject_and_target(self, subject, target, resolver):
        situation = services.get_zone_situation_manager().get_situation_by_tag(frozenset([self._situation_tag]))
        if situation is not None:
            for goal in situation.get_active_goals():
                if goal.tuning_blueprint in self._situation_goals:
                    goal.force_complete(score_override=0, consider_cancel=True)

