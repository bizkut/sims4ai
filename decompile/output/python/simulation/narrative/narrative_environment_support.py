# Decompiled with unpyc3
from event_testing.test_variants import RegionTest
from narrative.narrative_enums import NarrativeEnvironmentParams
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, OptionalTunable, TunableMapping, TunableEnumEntry, TunableTuple, TunableSimMinute, Tunable
from weather.weather_loot_ops import WeatherSetOverrideForecastLootOp

class NarrativeEnvironmentOverride(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'supported_regions': OptionalTunable(description="""
            If set, this override is only applicable in the specified regions.
            """, tunable=RegionTest.TunableFactory(locked_args={'tooltip': None, 'subject': None})), 'weather_forecast_override': WeatherSetOverrideForecastLootOp.TunableFactory(description="""
            If Seasons pack is installed, this forecast is used to override 
            the affected region's weather.
            """), 'narrative_environment_params': TunableMapping(description="""
            The various parameters to set when the narrative is enabled.
            """, key_type=TunableEnumEntry(description="""
                The parameter that we wish to change.
                """, tunable_type=NarrativeEnvironmentParams, default=None), value_type=TunableTuple(interpolation_time=TunableSimMinute(description="""
                    The time over which to transition to the new value,
                    if this occurs during simulation.
                    """, minimum=0.0, default=15.0), value=Tunable(description="""
                    The value that we will set this parameter to.
                    """, tunable_type=float, default=1.0)))}

    def should_apply(self):
        if self.supported_regions is not None:
            return self.supported_regions()
        return True

