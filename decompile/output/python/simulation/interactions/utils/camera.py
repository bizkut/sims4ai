# Decompiled with unpyc3
from camera import focus_on_sim, focus_on_object, shake_camera, focus_on_object_from_position, focus_on_lot, walls_up_override, focus_on_position
from interactions import ParticipantType
from interactions.utils.interaction_elements import XevtTriggeredElement
from objects.components.types import CAMERA_VIEW_COMPONENT
from sims4.tuning.tunable import TunableEnumEntry, Tunable, AutoFactoryInit, HasTunableFactory, HasTunableSingletonFactory, OptionalTunable, TunableRange, TunableRealSecond, TunablePackSafeReference
import services
import sims4

class CameraFocusElement(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'description': """
            Focus the camera on the specified participant.
            """, 'participant': TunableEnumEntry(description="""
            The participant of this interaction to focus the camera on.
            
            Should be some kind of object or Sim.  Can also be set to Lot
            to do a thumbnail-style view of the lot.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'follow': Tunable(description="""
            Whether or not the camera should stick to the focused participant.
            """, tunable_type=bool, default=False), 'time_to_position': TunableRealSecond(description="""
            The amount of time given for the camera to move into position.
            
            Only applicable when participant type is Lot
            """, default=1.0), 'sim_filter': OptionalTunable(description="""
            If enabled, this sim filter will be used as the camera subject 
            instead of the participant.
            """, tunable=TunablePackSafeReference(description="""
                The filter used to find the desired Sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.SIM_FILTER)))}

    def _do_behavior(self):
        subject = None
        if self.sim_filter is not None:
            for sim in services.sim_info_manager().instanced_sims_gen():
                matched = services.sim_filter_service().does_sim_match_filter(sim.id, sim_filter=self.sim_filter, gsi_source_fn=lambda : 'CameraFocusElement: Looking for sim')
                if matched:
                    subject = sim
                    break
        else:
            subject = self.interaction.get_participant(self.participant)
            if subject is None:
                return
        if self.participant == ParticipantType.Lot:
            focus_on_lot(lerp_time=self.time_to_position)
            return
        if subject.has_component(CAMERA_VIEW_COMPONENT):
            focus_on_object_from_position(obj_position=subject.position, camera_position=subject.get_camera_position())
            return
        if subject.is_sim:
            focus_on_sim(sim=subject, follow=self.follow, client=subject.client)
        elif subject.is_in_inventory():
            inventory_owner = subject.inventoryitem_component.last_inventory_owner
            focus_on_object(object=inventory_owner, follow=self.follow)
        else:
            focus_on_object(object=subject, follow=self.follow)

class SetWallsUpOverrideElement(XevtTriggeredElement, HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'enable': Tunable(description="""
            Set to True to enable the override.  False to disable it.
            
            A user moving the camera manually will also cancel the override.
            """, tunable_type=bool, default=True)}

    def _do_behavior(self):
        walls_up_override(walls_up=self.enable)

class TunableCameraShake(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'duration': TunableRange(description="""
            Length of time this effect should occur, in seconds.
            """, tunable_type=float, default=1.0, minimum=0.0), 'frequency': OptionalTunable(description="""
            The times per second that the effect should occur.
            
            Default value is 1.0
            """, tunable=TunableRange(float, 1.0, minimum=0.0), disabled_name='use_default', enabled_name='specify'), 'amplitude': OptionalTunable(description="""
            Strength of the shake, in Sim meters.
            
            Default value is 1.0
            """, tunable=TunableRange(float, 1.0, minimum=0.0), disabled_name='use_default', enabled_name='specify'), 'octaves': OptionalTunable(description="""
            Number of octaves for the shake.

            Default value is 1
            """, tunable=TunableRange(int, 1, minimum=0), disabled_name='use_default', enabled_name='specify'), 'fade_multiplier': OptionalTunable(description="""
            Adjusts the wave function, this can be set above 1.0 to introduce
            a plateau for the shake effect.

            Default value is 1.0
            """, tunable=TunableRange(float, 1.0, minimum=1.0), disabled_name='use_default', enabled_name='specify')}

    def shake_camera(self):
        shake_camera(self.duration, frequency=self.frequency, amplitude=self.amplitude, octaves=self.octaves, fade_multiplier=self.fade_multiplier)

