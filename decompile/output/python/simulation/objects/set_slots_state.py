# Decompiled with unpyc3
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableSet
from sims4.tuning.tunable_hash import TunableStringHash32

class SetSlotsState(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'enabled_slot_hashes': TunableSet(description="""
            The names of the slots to enable. These slots will be disabled 
            when the state is removed.
            """, tunable=TunableStringHash32(description="""
                The name of the slot to enable.
                """, default='_ctnm_')), 'disabled_slot_hashes': TunableSet(description="""
            The names of the slots to disable. These slots will be enabled 
            when the state is removed.
            """, tunable=TunableStringHash32(description="""
                The name of the slot to disable.
                """, default='_ctnm_'))}

    def __init__(self, target, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._target = target

    def start(self, *args, **kwargs):
        self._target.enable_slots(self.enabled_slot_hashes)
        self._target.disable_slots(self.disabled_slot_hashes)

    def stop(self, *args, **kwargs):
        self._target.enable_slots(self.disabled_slot_hashes)
        self._target.disable_slots(self.enabled_slot_hashes)

