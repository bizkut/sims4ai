# Decompiled with unpyc3
from collections import Counter
import os
import re
import time
from server_commands.argument_helpers import get_tunable_instance
from sims4 import resources
from sims4.common import Pack, remove_unloaded_packs
from sims4.resources import INSTANCE_TUNING_DEFINITIONS
from sims4.tuning import tunable
from sims4.tuning.instance_manager import GET_TUNING_SUGGESTIONS, TuningInstanceManager
from sims4.tuning.merged_tuning_manager import get_manager
from sims4.tuning.tuning_dependencies_cache import read_td_cache_from_resource
import date_and_time
import paths
import services
import sims4.commands
import sims4.log
import sims4.tuning.merged_tuning_manager
logger = sims4.log.Logger('Tuning', default_owner='manus')

def get_managers():
    managers = {}
    for definition in INSTANCE_TUNING_DEFINITIONS:
        label = definition.TypeNames.lower()
        instance_type = definition.TYPE_ENUM_VALUE
        if instance_type == sims4.resources.Types.TUNING:
            label = 'module_tuning'
        managers[label] = services.get_instance_manager(instance_type)
    return managers

@sims4.commands.Command('tuning.inspect')
def inspect_tuning(name_or_id=None, verbose:bool=True, _connection=None):
    instances = []
    for definition in INSTANCE_TUNING_DEFINITIONS:
        instance_type = definition.TYPE_ENUM_VALUE
        try:
            new_instances = get_tunable_instance(instance_type, name_or_id, multiple_support=True)
            if new_instances:
                instances.extend(new_instances)
        except:
            pass
    for tuned_class in services.definition_manager()._tuned_classes.values():
        if name_or_id in str(tuned_class) or str(tuned_class.guid64) == name_or_id:
            instances.append(tuned_class)
    if not instances:
        sims4.commands.output('Could not find any instances', _connection)
        return
    sims4.commands.output("""The following list of suggestions highlight areas of tuning that *may* be risky or incorrect.
No suggestions are appropriate in all cases.
Please use them as a starting point when debugging tuning.
For more information about any suggestion, please consult gameplay engineering.""", _connection)
    current_suggestions = []

    def print_suggestion(msg, *args, owner=None):
        current_suggestions.append((msg, args, owner))

    for instance in instances:
        if hasattr(instance, GET_TUNING_SUGGESTIONS):
            get_tuning_suggestions = getattr(instance, GET_TUNING_SUGGESTIONS)
            get_tuning_suggestions(print_suggestion)
            if not verbose and not current_suggestions:
                continue
            sims4.commands.output('[Suggestions] {} Suggestions for {}:'.format(len(current_suggestions), instance), _connection)
            for (msg, args, owner) in current_suggestions:
                if owner is not None:
                    msg = '[' + owner + '] ' + msg
                msg = '    - ' + msg
                sims4.commands.output(msg.format(*args), _connection)
            current_suggestions.clear()
        elif verbose:
            sims4.commands.output('Instance {} does not currently support suggestions.'.format(instance), _connection)
    return True

@sims4.commands.Command('tuning.import')
def tuning_import(instance_type=None, name=None, _connection=None):
    try:
        instance_manager_type = sims4.resources.Types(str(instance_type).upper())
    except:
        sims4.commands.output('Valid instance types:', _connection)
        for resource_name in sorted(sims4.resources.Types.names):
            sims4.commands.output('   {}'.format(resource_name.lower()), _connection)
        return
    if name is None:
        sims4.commands.output('Valid {} instance names:'.format(instance_type), _connection)
        instance_manager = services.get_instance_manager(instance_manager_type)
        sorted_instances = sorted(instance_manager.types.values(), key=lambda x: x.__name__)
        for tuning_instance in sorted_instances:
            sims4.commands.output('   {}'.format(tuning_instance.__name__), _connection)
        sims4.commands.output('-----------------------------------------------------', _connection)
        return
    instance = get_tunable_instance(instance_manager_type, name)
    sims4.commands.output(repr(instance), _connection)
    if hasattr(instance, 'debug_dump'):
        instance.debug_dump(dump=lambda s: sims4.commands.output(s, _connection))
    return True

@sims4.commands.Command('tuning.print_debug_statistics')
def print_debug_statistics(instance_type=None, _connection=None):
    instance_mgr = get_managers().get(instance_type)
    if instance_mgr is None:
        sims4.commands.output('Usage: tuning.print_debug_statistics instance_type', _connection)
        return
    for (name, value) in instance_mgr.get_debug_statistics():
        sims4.commands.output('{:30}{:20}'.format(name, value), _connection)

@sims4.commands.Command('tuning.reload')
def tuning_reload(_connection=None):
    if not paths.SUPPORT_RELOADING_RESOURCES:
        sims4.commands.output('Tuning reloading requires the --enable_tuning_reload flag.', _connection)
        return False
    if not paths.LOCAL_WORK_ENABLED:
        logger.warn("Attempting to reload tuning with 'ignore local work'. This is probably incorrect.")
    sims4.callback_utils.invoke_callbacks(sims4.callback_utils.CallbackEvent.TUNING_CODE_RELOAD)
    done = set()
    dependents = set()
    for manager in get_managers().values():
        for changed in manager.get_changed_files():
            done.add(changed)
            new_dependents = manager.reload_by_key(changed)
            if new_dependents is not None:
                dependents.update(new_dependents)
    dependents.difference_update(done)
    while dependents:
        next_dependent = dependents.pop()
        done.add(next_dependent)
        next_type = next_dependent.type
        manager = services.get_instance_manager(next_type)
        new_dependents = manager.reload_by_key(next_dependent)
        if new_dependents is not None:
            new_dependents.difference_update(done)
            dependents.update(new_dependents)
    sims4.commands.output('Reloading definitions tags: Begin.', _connection)
    services.definition_manager().refresh_build_buy_tag_cache()
    sims4.commands.output('Reloading definitions tags: End.', _connection)
    sims4.commands.output('Refreshing cached localwork.', _connection)
    sims4.resources.cache_localwork()
    sims4.commands.output('Reload done', _connection)
    return True

@sims4.commands.Command('tuning.localwork.refresh_cache')
def localwork_refresh_cache(_connection=None):
    sims4.resources.cache_localwork()

@sims4.commands.Command('tuning.localwork.analyze')
def localwork_analyze(_connection=None):
    output = sims4.commands.Output(_connection)
    output('localwork size: {}'.format(len(sims4.resources.localwork)))
    output('localwork_no_groupid size: {}'.format(len(sims4.resources.localwork_no_groupid)))

@sims4.commands.Command('tuning.resend_clock_tuning')
def tuning_resend_clock_tuning():
    date_and_time.send_clock_tuning()
    return True

@sims4.commands.Command('tuning.print_load_cache_info')
def show_load_cache_info(_connection=None):
    mtg = get_manager()
    ref_dict = mtg.index_ref_record
    c = Counter({k: len(v) for (k, v) in ref_dict.items()})
    if not c:
        return False
    output = sims4.commands.Output(_connection)
    output('Cache size: {}'.format(len(c)))
    output('Average cache size: {}'.format(sum(c.values())/len(c)))
    output('Most common keys:')
    for (key, count) in c.most_common(32):
        output('\t{}: {}'.format(key, count))
    return True

NAME_PATTERN = re.compile('.*\\((.*?)\\)')

@sims4.commands.Command('tuning.dump_load_cache')
def dump_load_cache(_connection=None):
    sims4.commands.output('Enable DEBUG_MERGED_TUNING_DATA to run this command', _connection)
    return False

@sims4.commands.Command('tuning.dump_tuning_dependencies_cache')
def dump_tuning_dependencies_cache(_connection=None):
    td_cache = {}
    td_cache.update(read_td_cache_from_resource())
    file_name = 'tuning_dependencies_cache_{}.txt'.format(time.strftime('%y%m%d_%H_%M_%S'))
    with open(file_name, 'w') as fd:
        for (dest, sources) in td_cache.items():
            (dest_instance, dest_type) = dest
            for source in sources:
                (source_instance, source_type) = source
                fd.write('({},{})\t<-\t({},{})\n'.format(dest_instance, dest_type, source_instance, source_type))
    output_str = "Dumped tuning dependencies info to: '{}'".format(file_name)
    sims4.commands.output(output_str, _connection)
    return True

@sims4.commands.Command('tuning.load_pack', command_type=sims4.commands.CommandType.Automation)
def load_pack(pack:Pack=None, _connection:int=None) -> bool:

    def _log_output(message):
        sims4.commands.output(message, _connection)

    from services.tuning_managers import InstanceTuningManagers
    result = InstanceTuningManagers.hot_load_packs((pack,), log_fn=_log_output)
    return result

@sims4.commands.Command('tuning.unload_pack', command_type=sims4.commands.CommandType.Automation)
def unload_pack(pack:Pack=None, _connection:int=None) -> bool:
    from services.tuning_managers import InstanceTuningManagers
    result = InstanceTuningManagers.hot_unload_packs((pack,))
    return result

