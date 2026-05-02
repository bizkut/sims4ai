# Decompiled with unpyc3
from account_rewards.account_reward_enums import AccountRewardType
from event_testing.resolver import SingleObjectResolver
from event_testing.tests import TunableTestSet
from objects.components import Component, types
from objects.components.state_references import TunableStateTypeReference, TunableStateValueReference
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableList, TunableReference, Tunable, TunableTuple, TunableSet
import services
import sims4.resources
from snippets import define_snippet

class StereoComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=types.STEREO_COMPONENT):
    FACTORY_TUNABLES = {'channel_state': TunableStateTypeReference(description="""
            The state used to populate the radio stations"""), 'off_state': TunableStateValueReference(description="""
            The channel that represents the off state."""), 'listen_affordances': TunableList(description="""
            An ordered list of affordances that define \"listening\" to this
            stereo. The first succeeding affordance is used.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.INTERACTION), pack_safe=True)), 'play_on_active_sim_only': Tunable(description="""
            If enabled, and audio target is Sim, the audio will only be 
            played on selected Sim. Otherwise it will be played regardless 
            Sim is selected or not.
            
            If audio target is Object, always set this to False. Otherwise
            the audio will never be played.
            
            ex. This will be useful for Earbuds where we want to hear the
            music only when the Sim is selected.
            
            This is passed down to the audio state when it is triggered, and thus
            will overwrite any tuning on the state value.
            """, tunable_type=bool, default=False), 'immediate': Tunable(description="""
            If checked, this audio will be triggered immediately, nothing
            will block.
            
            ex. Earbuds audio will be played immediately while 
            the Sim is routing or animating.
            
            This is passed down to the audio state when it is triggered, and thus
            will overwrite any tuning on the state value.
            """, tunable_type=bool, default=False), 'whitelist_channels': TunableList(description="""
            This acts like a filter. Items in this list who pass their test 
            will be combined together and become a whitelist. We will check 
            against this whitelist to generate available picker channel states.
            If this list is empty, the filter will be disabled.
            """, tunable=TunableTuple(channel_states=TunableSet(description="""
                    If the test passes, channel states in this list will be in 
                    the whitelist and become available.
                    """, tunable=TunableStateValueReference(pack_safe=True)), test=TunableTestSet(description="""
                    Tests for whitelist channel states. Note that we also have 
                    tests on listen affordances, please make sure they are not 
                    duplicated so to save performance.
                    """))), 'unavailable_channels': TunableList(description="""
            Items in this list that past tests will not be available, even if 
            the whitelist is empty. 
            """, tunable=TunableTuple(channel_states=TunableSet(description="""
                    If the test passes, channel states in this list will be not 
                    be available. 
                    """, tunable=TunableStateValueReference(pack_safe=True)), test=TunableTestSet(description="""
                    Tests for unavailable channel states. Note that we also have 
                    tests on listen affordances, please make sure they are not 
                    duplicated so to save performance.
                    """)))}

    def is_stereo_turned_on(self):
        current_channel = self.owner.get_state(self.channel_state)
        return current_channel != self.off_state

    def get_available_picker_channel_states(self, context):
        whitelist_channels = self._get_filtered_channels(self.whitelist_channels)
        unavailable_channels = self._get_filtered_channels(self.unavailable_channels)
        for client_state in self.owner.get_client_states(self.channel_state):
            client_state_locked = not services.is_granted_or_non_account_reward_item(client_state.guid64, AccountRewardType.RADIOSTATION)
            if not (not client_state_locked and not (not whitelist_channels is not None or client_state not in whitelist_channels)):
                if not unavailable_channels is not None and client_state in unavailable_channels:
                    continue
                if client_state.show_in_picker and client_state.test_channel(self.owner, context):
                    yield client_state

    def component_potential_interactions_gen(self, context, **kwargs):
        current_channel = self.owner.get_state(self.channel_state)
        if current_channel != self.off_state:
            for listen_affordance in self.listen_affordances:
                yield from listen_affordance.potential_interactions(self.owner, context, required_station=current_channel, off_state=self.off_state, **kwargs)

    def _get_filtered_channels(self, filter_list):
        if not filter_list:
            return
        resolver = SingleObjectResolver(self.owner)
        tested_channels_sets = []
        for channels_to_test in filter_list:
            if channels_to_test.test.run_tests(resolver):
                tested_channels_sets.append(channels_to_test.channel_states)
        if tested_channels_sets:
            return frozenset.union(*tested_channels_sets)
        return frozenset()

(_, TunableStereoComponentSnippet) = define_snippet('stereo_component', StereoComponent.TunableFactory())
