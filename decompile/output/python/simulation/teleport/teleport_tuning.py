# Decompiled with unpyc3
from interactions.utils.animation_reference import TunableAnimationReference
from sims4.tuning.geometric import TunableDistanceSquared
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableTuple, Tunable, TunableReference, TunableRange, OptionalTunable, TunableSimMinute, TunableList
from teleport.teleport_enums import TeleportStyle
from tunable_multiplier import TunableMultiplier
from tunable_utils.tested_list import TunableTestedList
from vfx import PlayEffect
import services
import sims4

class TeleportTuning:
    TELEPORT_DATA_MAPPING = TunableMapping(description="""
        A mapping from a a teleport style to the animation, xevt and vfx data
        that the Sim will use when a teleport is triggered.
        """, key_type=TunableEnumEntry(description="""
            Teleport style.
            """, tunable_type=TeleportStyle, default=TeleportStyle.NONE, pack_safe=True, invalid_enums=(TeleportStyle.NONE,)), value_type=TunableTuple(description="""
            Animation and vfx data data to be used when the teleport is 
            triggered.
            """, animation_outcomes=TunableList(description="""
                One of these animations will be played when the teleport
                happens, and weights + modifiers can be used to determine
                exactly which animation is played based on tests.
                """, tunable=TunableTuple(description="""
                    A pairing of animation and weights that determine which
                    animation is played when using this teleport style.  Any
                    tests in the multipliers will be using the context from
                    the interaction that plays the teleportStyle.
                    """, animation=TunableAnimationReference(description="""
                        Reference of the animation to be played when the teleport is
                        triggered.
                        """, pack_safe=True, callback=None), weight=TunableMultiplier.TunableFactory(description="""
                        A tunable list of tests and multipliers to apply to the 
                        weight of the animation that is selected for the teleport.
                        """))), start_teleport_vfx_xevt=Tunable(description="""
                Xevent when the Sim starts teleporting to play the fade out
                VFX.
                """, tunable_type=int, default=100), start_teleport_fade_sim_xevt=Tunable(description="""
                Xevent when the sim starts teleporting to start the fading
                of the Sim.
                """, tunable_type=int, default=100), fade_out_effect=OptionalTunable(description="""
                If enabled, play an additional VFX on the specified 
                fade_out_xevt when fading out the Sim.
                """, tunable=PlayEffect.TunableFactory(description="""
                    The effect to play when the Sim fades out before actual
                    changing its position.
                    This effect will not be parented to the Sim, but instead will
                    play on the bone position without attachment.  This will
                    guarantee the VFX will not become invisible as the Sim 
                    disappears.
                    i.e. Vampire bat teleport spawns VFX on the Sims position
                    """), enabled_name='play_effect', disabled_name='no_effect'), tested_fade_out_effect=TunableTestedList(description="""
                A list of possible fade out effects to play tested against
                the Sim that is teleporting.
                """, tunable_type=PlayEffect.TunableFactory(description="""
                    The effect to play when the Sim fades out before actual
                    changing its position.
                    This effect will not be parented to the Sim, but instead will
                    play on the bone position without attachment.  This will
                    guarantee the VFX will not become invisible as the Sim 
                    disappears.
                    i.e. Vampire bat teleport spawns VFX on the Sims position
                    """)), teleport_xevt=Tunable(description="""
                Xevent where the teleport should happen.
                """, tunable_type=int, default=100), teleport_effect=OptionalTunable(description="""
                If enabled, play an additional VFX on the specified 
                teleport_xevt when the teleport (actual movement of the 
                position of the Sim) happens.
                """, tunable=PlayEffect.TunableFactory(description="""
                    The effect to play when the Sim is teleported.
                    """), enabled_name='play_effect', disabled_name='no_effect'), teleport_min_distance=TunableDistanceSquared(description="""
                Minimum distance between the Sim and its target to trigger
                a teleport.  If the distance is lower than this value, the
                Sim will run a normal route.
                """, default=5.0), teleport_min_allowable_distance=TunableDistanceSquared(description="""
                Minimum distance between the Sim and its target possible for
                a teleport.  If the distance is lower than this value, the
                Sim cannot run a teleport.
                """, default=2.0), teleport_cost=OptionalTunable(description="""
                If enabled, the teleport will have an statistic cost every
                time its triggered. 
                """, tunable=TunableTuple(description="""
                    Cost and statistic to charge for a teleport event.
                    """, teleport_statistic=TunableReference(description="""
                        The statistic we are operating on when a teleport 
                        happens.
                        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), pack_safe=True), cost=TunableRange(description="""
                        On teleport, subtract the teleport_statistic by this
                        amount. 
                        """, tunable_type=int, default=1, minimum=0), cost_is_additive=Tunable(description="""
                        If checked, the cost is additive.  Rather than deducting the cost, it will be added to
                        the specified teleport statistic.  Additionally, cost will be checked against the max value
                        of the statistic rather than the minimum value when determining if the cost is affordable
                        """, tunable_type=bool, default=False)), disabled_name='no_teleport_cost', enabled_name='specify_cost'), fade_duration=TunableSimMinute(description="""
                Default fade time (in sim minutes) for the fading of the Sim
                to happen.""", default=0.5)))

    @classmethod
    def get_teleport_data(cls, teleport_type):
        return cls.TELEPORT_DATA_MAPPING.get(teleport_type)

