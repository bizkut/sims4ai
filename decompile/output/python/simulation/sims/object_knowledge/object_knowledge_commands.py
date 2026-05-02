# Decompiled with unpyc3
from server_commands.argument_helpers import RequiredTargetParam
from sims4.commands import CommandType
import build_buy
import services
import sims4
import tag
logger = sims4.log.Logger('Global Object Relationship Commands', default_owner='mmikolajczyk')

def _get_global_sim_object_relationship_service(_connection:int=None):
    object_relationship_service = services.get_global_sim_object_relationship_service()
    if object_relationship_service is None:
        sims4.commands.output('Global Object Relationship service not loaded.', _connection)
    return object_relationship_service

@sims4.commands.Command('object_relationship.learn_all_object_with_tag', command_type=CommandType.Live)
def learn_all_object_with_tag(actor_param:RequiredTargetParam, tag:tag.Tag, in_zone:bool, _connection:int=None):
    actor_info = actor_param.get_target(manager=services.sim_info_manager())
    if actor_info is None or actor_info.is_npc:
        sims4.commands.output('Not a valid SimID or is NPC.', _connection)
        return
    object_relationship_service = _get_global_sim_object_relationship_service(_connection)
    if object_relationship_service is None:
        return
    if in_zone:
        objects = services.object_manager().get_objects_matching_tags([tag])
        for obj in objects:
            object_relationship_service.add_object_in_current_zone(obj, actor_info.id, tag)
    else:
        all_cached_object_data = build_buy.get_zones_cached_objects(tag)
        for obj_data in all_cached_object_data:
            object_relationship_service.add_object_data(obj_data[1], obj_data[0], actor_info.id, tag, obj_data[5])

@sims4.commands.Command('object_relationship.remove_knowledge_of_object', command_type=CommandType.Live)
def remove_knowledge_of_object(target_param:RequiredTargetParam, _connection:int=None):
    target = target_param.get_target()
    if target is None:
        sims4.commands.output('No target object.', _connection)
    object_relationship_service = _get_global_sim_object_relationship_service(_connection)
    if object_relationship_service is None:
        return
    object_relationship_service.remove_object(target)

