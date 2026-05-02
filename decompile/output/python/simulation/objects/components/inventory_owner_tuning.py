# Decompiled with unpyc3
from objects.components.state_references import TunableStateValueReference
from sims4.tuning.tunable import TunableList

class InventoryTuning:
    INVALID_ACCESS_STATES = TunableList(TunableStateValueReference(description="""
        If an inventory owner is in any of the states tuned here, it will not
        be available to grab objects out of.
        """, pack_safe=True))

