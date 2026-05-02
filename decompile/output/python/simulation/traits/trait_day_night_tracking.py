# Decompiled with unpyc3
from buffs.tunable import TunableBuffReference
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableSet

class DayNightTracking(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'sunlight_buffs': TunableSet(description="""
            Allows a list of buffs to be added to the owning Sim when they're in
            the sunlight.
            
            These buffs are also guaranteed to be removed from the Sim when
            they're no longer in sunlight, regardless of where the buff was
            applied. For instance, if an interaction has a basic extra that also
            applied a buff in this list, but the Sim is given this trait and
            they're not in the sunlight. That buff will be removed.
            
            Do not rely on Sunlight Buffs and Shade Buffs to be perfectly
            mutually exclusive. It's possible, due to timing issues, that both
            buffs in Sunlight Buffs and buffs in Shade buffs can be on the sim
            at the same time, or neither on the sim, for a brief amount of time.
            If you need buff exclusivity, use the tuning on buffs.
            """, tunable=TunableBuffReference(description="""
                The buff to be added to the owning Sim when they're in the
                sunlight.
                """, pack_safe=True)), 'shade_buffs': TunableSet(description="""
            Allows a list of buffs to be added to the owning Sim when they're
            not in the sunlight.
            
            These buffs are also guaranteed to be removed from the Sim when
            they're no longer in the shade, regardless of where the buff was
            applied. For instance, if an interaction has a basic extra that also
            applied a buff in this list, but the Sim is given this trait and
            they're not in the shade. That buff will be removed.
            
            Do not rely on Sunlight Buffs and Shade Buffs to be perfectly
            mutually exclusive. It's possible, due to timing issues, that both
            Sunlight Buffs and Shade Buffs can be on the Sim at the same time,
            or neither on the Sim, for a brief amount of time. If you need buff
            exclusivity, use the tuning on buffs.
            """, tunable=TunableBuffReference(description="""
                The buff to be added to the owning Sim when they're not in the
                sunlight.
                """, pack_safe=True)), 'day_buffs': TunableSet(description="""
            Allows a list of buffs to be added to the owning Sim when it's
            currently day time in the region (based on Sunrise and Sunset time
            tuning for the Region).
            
            These buffs are also guaranteed to be removed from the Sim when it's
            no longer day time, regardless of where the buff was applied. For
            instance, if an interaction has a basic extra that also applied a
            buff in this list, but the Sim is given this trait and it's not day
            time. That buff will be removed.
            
            Do not rely on Day Buffs and Night Buffs to be perfectly
            mutually exclusive. It's possible, due to timing issues, that both
            Day Buffs and Night Buffs can be on the Sim at the same time,
            or neither on the Sim, for a brief amount of time. If you need buff
            exclusivity, use the tuning on buffs.
            """, tunable=TunableBuffReference(description="""
                The buff to be added to the owning Sim when it's day time.
                """, pack_safe=True)), 'night_buffs': TunableSet(description="""
            Allows a list of buffs to be added to the owning Sim when it's
            currently night time in the region (based on Sunrise and Sunset time
            tuning for the Region).
            
            These buffs are also guaranteed to be removed from the Sim when it's
            no longer night time, regardless of where the buff was applied. For
            instance, if an interaction has a basic extra that also applied a
            buff in this list, but the Sim is given this trait and it's not
            night time. That buff will be removed.
            
            Do not rely on Day Buffs and Night Buffs to be perfectly
            mutually exclusive. It's possible, due to timing issues, that both
            Day Buffs and Night Buffs can be on the Sim at the same time,
            or neither on the Sim, for a brief amount of time. If you need buff
            exclusivity, use the tuning on buffs.
            """, tunable=TunableBuffReference(description="""
                The buff to be added to the owning Sim when it's night time.
                """, pack_safe=True)), 'force_refresh_buffs': TunableSet(description="""
            This is the list of buffs, which upon removal, refreshes the status 
            of day-night-sunlight buffs. This is needed because when the vampire 
            resistance cocktail buff expires, we have no good way of adding the 
            burnt-by-sun buff automatically. Any buff which should refresh the 
            day-night-sunlight buff should be added to this list.
            """, tunable=TunableBuffReference(description="""
                The buff that upon removal will force a refresh on the 
                """, pack_safe=True))}

class DayNightTrackingState:

    def __init__(self, is_day, in_sunlight):
        self.is_day = is_day
        self.in_sunlight = in_sunlight

