# Decompiled with unpyc3
from __future__ import annotations
import services
from objects.components import Component, types
from objects.object_enums import ItemLocation
from sims4.tuning.tunable import HasTunableFactory

class ImaginaryFriendComponent(Component, HasTunableFactory, component_name=types.IMAGINARY_FRIEND_COMPONENT):

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)

    def on_remove(self) -> 'None':
        imaginary_friend_service = services.get_imaginary_friend_service()
        if imaginary_friend_service is not None:
            doll_obj = self.owner
            if doll_obj is not None:
                ownable_component = doll_obj.get_component(types.OWNABLE_COMPONENT)
                if ownable_component is not None:
                    child_owner_id = ownable_component.get_sim_owner_id()
                    if child_owner_id is not None:
                        imaginary_friend_sim_info = doll_obj.get_stored_sim_info()
                        if imaginary_friend_sim_info is not None:
                            if imaginary_friend_sim_info.get_sim_instance() is not None:
                                imaginary_friend_service.dismiss_imaginary_friend(child_owner_id, immediate=True)
                            if doll_obj.item_location == ItemLocation.SIM_INVENTORY:
                                return
                            imaginary_friend_service.remove_imaginary_friend(imaginary_friend_sim_info.sim_id)

