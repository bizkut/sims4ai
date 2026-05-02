# Decompiled with unpyc3
from objects.components import Component
from objects.components.state_references import TunableStateValueReference
from objects.components.types import NARRATIVE_AWARE_COMPONENT
from sims4.resources import Types
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableMapping, TunableReference, TunableList
import services

class NarrativeAwareComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=NARRATIVE_AWARE_COMPONENT):
    FACTORY_TUNABLES = {'narrative_state_mapping': TunableMapping(description="""
            A tunable mapping linking a narrative to the states the component
            owner should have.
            """, key_type=TunableReference(description="""
                The narrative we are interested in.
                """, manager=services.get_instance_manager(Types.NARRATIVE)), value_type=TunableList(description="""
                A tunable list of states to apply to the owning object of
                this component when this narrative is active.
                """, tunable=TunableStateValueReference(pack_safe=True)))}

    def on_add(self):
        self.on_narratives_set(services.narrative_service().active_narratives)

    def on_finalize_load(self):
        self.on_narratives_set(services.narrative_service().active_narratives)

    def on_narratives_set(self, narratives):
        for narrative in narratives:
            if narrative in self.narrative_state_mapping:
                for state_value in self.narrative_state_mapping[narrative]:
                    self.owner.set_state(state_value.state, state_value)

