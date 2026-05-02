# Decompiled with unpyc3
from objects.components import Component
from objects.components.state_references import TunableStateValueReference
from objects.components.types import SEASON_AWARE_COMPONENT
from seasons.seasons_enums import SeasonType
from sims4.common import Pack
from sims4.tuning.tunable import HasTunableFactory, AutoFactoryInit, TunableMapping, TunableEnumEntry, TunableList
from sims4.utils import classproperty
import services

class SeasonAwareComponent(Component, HasTunableFactory, AutoFactoryInit, component_name=SEASON_AWARE_COMPONENT):
    FACTORY_TUNABLES = {'seasonal_state_mapping': TunableMapping(description="""
            A tunable mapping linking a season to the state the component
            owner should have.
            """, key_type=TunableEnumEntry(description="""
                The season we are interested in.
                """, tunable_type=SeasonType, default=None), value_type=TunableList(description="""
                A tunable list of states to apply to the owning object of
                this component when it transitions to this season.
                """, tunable=TunableStateValueReference(pack_safe=True)))}

    @classproperty
    def required_packs(cls):
        return (Pack.EP05,)

    def on_add(self):
        self.on_season_set(services.season_service().season)

    def on_finalize_load(self):
        self.on_season_set(services.season_service().season)

    def on_season_set(self, season_type):
        if season_type in self.seasonal_state_mapping:
            for state_value in self.seasonal_state_mapping[season_type]:
                self.owner.set_state(state_value.state, state_value)

