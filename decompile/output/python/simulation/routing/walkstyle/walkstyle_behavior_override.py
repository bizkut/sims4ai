# Decompiled with unpyc3
from routing.walkstyle.walkstyle_enums import WalkStyleRunAllowedFlags, WalkstyleBehaviorOverridePriority
from routing.walkstyle.walkstyle_tuning import TunableWalkstyle
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, OptionalTunable, TunableRange, TunableEnumFlags, TunableEnumEntry

def _get_tunable_override(tunable):
    return OptionalTunable(description="""
        If enabled, override this property: {}
        
        NOTE: This override is not additive. The only value that is considered
        is the one associated with the walkstyle override with the highest
        priority.
        """.format(getattr(tunable, 'description', '')), tunable=tunable, enabled_name='Override', disabled_name='Leave_Unchanged')

class WalkstyleBehaviorOverride(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'walkstyle_behavior_priority': TunableEnumEntry(description="""
            Define the priority of this override relative to other overrides.
            This is meaningful for the non-additive properties of this override.
            """, tunable_type=WalkstyleBehaviorOverridePriority, default=WalkstyleBehaviorOverridePriority.DEFAULT), 'run_required_total_distance': _get_tunable_override(tunable=TunableRange(description="""
                For an entire route, the minimum distance required for Sim to
                run.
                """, tunable_type=float, minimum=0, default=20)), 'run_required_segment_distance': _get_tunable_override(tunable=TunableRange(description="""
                For a specific route segment, the minimum distance required for
                the Sim to run.
                """, tunable_type=float, minimum=0, default=10)), 'run_walkstyle': _get_tunable_override(tunable=TunableWalkstyle(description="""
                Override the walkstyle to use when this Sim is supposed to be running.
                """)), 'short_walkstyle': _get_tunable_override(tunable=TunableWalkstyle(description="""
                Override walkstyle used when Sims are routing over a short distance.
                """)), 'wading_walkstyle': _get_tunable_override(tunable=TunableWalkstyle(description="""
                Override walkstyle used when Sims are walking through the water.
                """)), 'additional_run_flags': TunableEnumFlags(description="""
            Define where the Sim is allowed to run.
            
            NOTE: This is *additive*, meaning the resulting run flags for a Sim
            are defined by the default tuning plus all overrides. However,
            removed_run_flags is applied last.
            """, enum_type=WalkStyleRunAllowedFlags, allow_no_flags=True), 'removed_run_flags': TunableEnumFlags(description="""
            Modify a Sim's ability to run.
            
            NOTE: This is *additive* with respect to all overrides, and is
            applied to the combination of the default tuning plus
            additional_run_flags from all overrides.
            
            e.g.: The default behavior for a human is to exclusively run
            outdoors. A hypothetical \"excitable\" trait might add the ability to
            run indoors (meaning the total result is indoors+outdoors). However,
            the \"pregnant\" trait might remove the ability to run (both outdoors
            and indoors), effectively preventing the Sim from running at all.
            """, enum_type=WalkStyleRunAllowedFlags, allow_no_flags=True)}

