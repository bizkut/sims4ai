# Decompiled with unpyc3
from __future__ import annotations
from protocolbuffers import SimObjectAttributes_pb2 as protocols
from event_testing.tests import TunableTestSet
from objects.components import componentmethod_with_fallback, types
from objects.gardening.gardening_component import _GardeningComponent
from objects.gardening.gardening_tuning import GardeningTuning
from objects.hovertip import TooltipFields
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableReference
import objects.components.types
import services
import sims4.log
import sims4.math
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
logger = sims4.log.Logger('Gardening', default_owner='swhitehurst')

class _GardeningBaseFruitComponent(_GardeningComponent, component_name=objects.components.types.GARDENING_COMPONENT, persistence_key=protocols.PersistenceMaster.PersistableData.GardeningComponent):
    FACTORY_TUNABLES = {'plant': TunableReference(description="""
            The plant that this fruit will grow into if planted or if it
            spontaneously germinates.
            """, manager=services.definition_manager()), 'fruit_name': TunableLocalizedString(description="""
            Fruit name that will be used on the spliced plant description.
            """, allow_catalog_name=True), 'tests': TunableTestSet(description="""
            Conditional tests to determine if spawning occurs.
            """)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    @property
    def is_fruit_seed(self):
        return True

    def on_add(self, *args, **kwargs):
        return super().on_add(*args, **kwargs)

    def on_state_changed(self, state, old_value, new_value, from_init):
        self.update_hovertip()

    def on_added_to_inventory(self):
        for (on_state_value, to_state_value) in GardeningTuning.PICKUP_STATE_MAPPING.items():
            if self.owner.has_state(on_state_value):
                self.owner.set_state(to_state_value)

    @componentmethod_with_fallback(lambda : None)
    def get_notebook_information(self, reference_notebook_entry, notebook_sub_entries):
        notebook_entry = reference_notebook_entry(self.owner.definition.id)
        return (notebook_entry,)

    def _ui_metadata_gen(self) -> 'Generator[str, Any]':
        yield from super()._ui_metadata_gen()
        season_service = services.season_service()
        if season_service is not None:
            active_seasons_text = GardeningTuning.get_active_seasons_text_from_plant(self.plant)
            if active_seasons_text:
                yield (TooltipFields.active_seasons_text.name, active_seasons_text)

