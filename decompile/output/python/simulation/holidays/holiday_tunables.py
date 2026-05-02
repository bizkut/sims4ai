# Decompiled with unpyc3
from sims4.resources import Types
from sims4.tuning.tunable import TunableVariant, TunableFactory, TunableReferenceFactory
import services

class TunableActiveHoliday(TunableFactory):

    @staticmethod
    def _get_active_holiday():
        active_household = services.active_household()
        if active_household is None:
            return
        return active_household.holiday_tracker.active_holiday_id

    FACTORY_TYPE = _get_active_holiday

class TunableUpcomingHoliday(TunableFactory):

    @staticmethod
    def _get_upcoming_holiday():
        active_household = services.active_household()
        if active_household is None:
            return
        return active_household.holiday_tracker.upcoming_holiday_id

    FACTORY_TYPE = _get_upcoming_holiday

class TunableActiveOrUpcomingHoliday(TunableFactory):

    @staticmethod
    def _get_active_or_upcoming_holiday():
        active_household = services.active_household()
        if active_household is None:
            return
        return active_household.holiday_tracker.get_active_or_upcoming_holiday()

    FACTORY_TYPE = _get_active_or_upcoming_holiday

class TunableHolidayVariant(TunableVariant):

    def __init__(self, *args, default='specific_holiday', **kwargs):
        super().__init__(*args, active_holiday=TunableActiveHoliday(description="""
                The current holiday in pre-holiday state.
                
                Can return no holiday if there is no holiday in pre-holiday
                state.
                """), upcoming_holiday=TunableUpcomingHoliday(description="""
                The active holiday.
                
                Can return no holiday if there is no holiday running.
                """), active_or_upcoming=TunableActiveOrUpcomingHoliday(description="""
                The active or upcoming holiday.
                
                First checks for an active holiday.
                If there is no active holiday, falls back to a holiday that
                is in pre-holiday state.
                
                Can return no holiday if there is no holiday in either state.
                
                """), specific_holiday=TunableReferenceFactory(description="""
                The holiday definition.
                """, manager=services.get_instance_manager(Types.HOLIDAY_DEFINITION)), default=default, **kwargs)

