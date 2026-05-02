# Decompiled with unpyc3
from animation.animation_constants import ProceduralControlType
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, Tunable, OptionalTunable
from sims4.tuning.tunable_hash import TunableStringHash32
from sims4.tuning.geometric import TunableVector2
import sims4.math

class ProceduralControlBase(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {}

    def build_control_msg(self, msg):
        pass

class TerrainAlignmentMixin(HasTunableFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'terrain_alignment': Tunable(description="""
            If enabled, we will attempt to use this control as a terrain
            alignment support. Each control type implements terrain alignment
            differently.
            """, tunable_type=bool, default=False), 'bump_sound': OptionalTunable(description="""
            If enabled, this is the name of the sound to play when the control
            hits a 'bump' in the terrain.
            """, tunable=Tunable(description="""
                The name of the sound to play when the control hits a bump in
                the terrain. We use a string here instead of a hash so that we
                can modify the sound name based on the terrain and other
                factors from locomotion.
                """, tunable_type=str, default=''))}

    def build_terrain_alignment_msg(self, msg):
        msg.enable_terrain_alignment = self.terrain_alignment
        if self.bump_sound:
            msg.bump_sound_name = self.bump_sound

class ProceduralControlWheel(ProceduralControlBase, TerrainAlignmentMixin):
    FACTORY_TUNABLES = {'reference_joint': TunableStringHash32(description="""
            The joint we use to determine where the wheel is on the bike.
            """), 'control_joint': TunableStringHash32(description="""
            The joint that is controlled and rotates with the actor's velocity.
            """), 'start_vfx': Tunable(description="""
            The VFX to start when the locomotion begins.
            """, tunable_type=str, default='', allow_empty=True), 'stop_vfx': Tunable(description="""
            The VFX to start when the locomotion ends.
            """, tunable_type=str, default='', allow_empty=True), 'vfx_joint': TunableStringHash32(description="""
            The joint that is used to control the transform of the vfx.
            """, allow_empty=True), 'start_sound': Tunable(description="""
            The sound to start when the locomotion begins.
            """, tunable_type=str, default='', allow_empty=True), 'loop_sound': Tunable(description="""
            The sound to start when the locomotion loops.
            """, tunable_type=str, default='', allow_empty=True), 'stop_sound': Tunable(description="""
            The sound to start when the locomotion ends.
            """, tunable_type=str, default='', allow_empty=True), 'effect_speed_threshold': Tunable(description="""
            The speed at which to start or stop all effects.
            """, tunable_type=float, default=0.0, allow_empty=True)}

    def build_control_msg(self, msg):
        super().build_control_msg(msg)
        self.build_terrain_alignment_msg(msg)
        msg.control_type = ProceduralControlType.WHEEL
        msg.joint_name_hash = self.control_joint
        msg.reference_joint_name_hash = self.reference_joint
        msg.start_vfx = self.start_vfx
        msg.stop_vfx = self.stop_vfx
        msg.start_sound = self.start_sound
        msg.loop_sound = self.loop_sound
        msg.stop_sound = self.stop_sound
        msg.effect_speed_threshold = self.effect_speed_threshold
        if self.vfx_joint is not None:
            msg.vfx_joint_name_hash = self.vfx_joint
        else:
            msg.vfx_joint_name_hash = self.reference_joint

class ProceduralControlSphereWheel(ProceduralControlWheel):
    FACTORY_TUNABLES = {}

    def build_control_msg(self, msg):
        super().build_control_msg(msg)
        msg.control_type = ProceduralControlType.SPHERE_WHEEL

class ProceduralControlSkate(ProceduralControlBase, TerrainAlignmentMixin):
    FACTORY_TUNABLES = {'control_joint': TunableStringHash32(description="""
            The joint that we use for terrain alignment.
            """), 'half_dimensions': TunableVector2(description="""
            The half dimensions in the X-Z direction that we use to determine
            the size of the skate for terrain alignment.
            """, default=sims4.math.Vector2(0.1, 0.1), x_axis_name='X Half', y_axis_name='Z Half')}

    def build_control_msg(self, msg):
        super().build_control_msg(msg)
        self.build_terrain_alignment_msg(msg)
        msg.control_type = ProceduralControlType.SKATE
        msg.joint_name_hash = self.control_joint
        (msg.dimensions.x, msg.dimensions.y, msg.dimensions.z) = sims4.math.Vector3(self.half_dimensions.x, 0.0, self.half_dimensions.y)

class ProceduralControlLipSync(ProceduralControlBase):
    FACTORY_TUNABLES = {'control_joint': TunableStringHash32(description="""
            The joint that we animate for speech control as the amplitude
            changes from vox sounds.
            """, default='b__Jaw__'), 'jaw_flap_override': TunableStringHash32(description="""
            The animal/creature jaw flap override to be used
            """, default='', allow_empty=True)}

    def build_control_msg(self, msg):
        super().build_control_msg(msg)
        msg.control_type = ProceduralControlType.LIP_SYNC
        msg.joint_name_hash = self.control_joint
        msg.jaw_flap_override = self.jaw_flap_override

