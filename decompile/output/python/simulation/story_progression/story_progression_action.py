# Decompiled with unpyc3
import sims4
from objects import ALL_HIDDEN_REASONS
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableReference
import services

class _StoryProgressionAction(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            An action defines behavior that is to occur on a certain
            subset of Sims affected by Story Progression.
            """}

    def save(self, data):
        pass

    def load(self, data):
        pass

    def should_process(self, options):
        return True

    def process_action(self, story_progression_flags):
        raise NotImplementedError

class _StoryProgressionFilterAction(_StoryProgressionAction):
    FACTORY_TUNABLES = {'sim_filter': TunableReference(description="""
            The subset of Sims this action can operate on.
            """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER), class_restrictions=('TunableSimFilter',))}

    def _get_filter(self):
        return self.sim_filter()

    def _apply_action(self, sim_info):
        raise NotImplementedError

    def _pre_apply_action(self):
        pass

    def _post_apply_action(self):
        pass

    def _allow_instanced_sims(self):
        return False

    def get_sim_filter_gsi_name(self):
        return str(self)

    def process_action(self, story_progression_flags):

        def _on_filter_request_complete(results, *_, **__):
            if results is None:
                return
            self._pre_apply_action()
            for result in results:
                sim_info = result.sim_info
                if sim_info is None:
                    continue
                if self._allow_instanced_sims() or sim_info.is_instanced(allow_hidden_flags=ALL_HIDDEN_REASONS):
                    self._apply_action(sim_info)
            self._post_apply_action()

        services.sim_filter_service().submit_filter(self._get_filter(), _on_filter_request_complete, household_id=services.active_household_id(), gsi_source_fn=self.get_sim_filter_gsi_name)

