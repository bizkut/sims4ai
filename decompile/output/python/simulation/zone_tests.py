# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from event_testing.results import TestResult
    from interactions.context import InteractionContext
    from typing import *
    from sims.sim_info import SimInfo
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from event_testing.test_events import TestEvent
from interactions import ParticipantTypeSim, ParticipantType
from plex.plex_enums import PlexBuildingType
from sims4.tuning.tunable import TunableVariant, TunableTuple, TunableEnumEntry, OptionalTunable, Tunable, TunableReference, HasTunableSingletonFactory, AutoFactoryInit, TunableWorldDescription, TunableRange
from tunable_utils.tunable_white_black_list import TunableWhiteBlackList
import build_buy
import services
import sims4.log
import sims4.resources
logger = sims4.log.Logger('ZoneTests', default_owner='rmccord')

class ActiveZone(HasTunableSingletonFactory, AutoFactoryInit):

    def get_expected_args(self):
        return {}

    def get_zone_id(self, **kwargs) -> 'Optional[int]':
        return services.current_zone_id()

class ParticipantHomeZone(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            Test against the participant's home zone. Townies' home zone will
            be None.
            """, tunable_type=ParticipantTypeSim, default=ParticipantTypeSim.Actor)}

    def get_expected_args(self):
        return {'subjects': self.participant}

    def get_zone_id(self, *, subjects, **kwargs) -> 'int':
        if not subjects:
            logger.error('Failed to resolve participant {}.', self.participant)
            return
        else:
            participant = subjects[0]
            if participant.household:
                return participant.household.home_zone_id

class PickInfoZone(HasTunableSingletonFactory, AutoFactoryInit):

    def get_expected_args(self):
        return {'context': ParticipantType.InteractionContext}

    def get_zone_id(self, *, context, **kwargs) -> 'int':
        if context is None or context.pick is None:
            logger.error('Zone Test failed to get interaction pick info.')
            return
        return context.pick.get_zone_id_from_pick_location()

class PickedZoneIds(HasTunableSingletonFactory, AutoFactoryInit):

    def get_expected_args(self):
        return {'picked_zone_ids': ParticipantType.PickedZoneId}

    def get_zone_id(self, *, picked_zone_ids, **kwargs) -> 'int':
        if not picked_zone_ids:
            logger.error('Zone Test could not find a picked zone id.')
            return
        return picked_zone_ids[0]

class _IsBusinessTest(HasTunableSingletonFactory):

    def __call__(self, zone_id):
        business_manager = services.business_service().get_business_manager_for_zone(zone_id=zone_id)
        if business_manager is not None:
            return TestResult.TRUE
        else:
            return TestResult(False, 'Zone ID {} is not a business zone.', zone_id)

class _IsBusinessOpenTest(HasTunableSingletonFactory):

    def __call__(self, zone_id):
        business_manager = services.business_service().get_business_manager_for_zone(zone_id=zone_id)
        is_open_business = business_manager.is_open if business_manager is not None else False
        if is_open_business:
            return TestResult.TRUE
        else:
            return TestResult(False, 'Zone ID {} is not an open business zone.', zone_id)

class _IsBusinessNPCOwned(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'is_npc_owned': Tunable(description="""
            If checked, test will pass if the zone is npc-owned.
            If unchecked, test passes if the zone is NOT npc-owned.
            """, tunable_type=bool, default=True), 'fail_if_not_a_business': Tunable(description="""
            If checked, fail if the zone is not a business.
            If unchecked, pass if the zone is not a business.
            """, tunable_type=bool, default=False)}

    def __call__(self, zone_id:'int') -> 'TestResult':
        business_manager = services.business_service().get_business_manager_for_zone(zone_id=zone_id)
        if business_manager is not None:
            if business_manager.is_npc_owned != self.is_npc_owned:
                return TestResult(False, 'Zone ID {} does not pass the npc-owned business requirement.', zone_id)
        elif not self.fail_if_not_a_business:
            return TestResult(False, 'Zone ID {} is not a business zone.', zone_id)
        return TestResult.TRUE

class ZoneTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    test_events = (TestEvent.SimTravel,)
    FACTORY_TUNABLES = {'zone_source': TunableVariant(description="""
            Which zone we want to test.
            """, use_current_zone=ActiveZone.TunableFactory(), use_pick_info=PickInfoZone.TunableFactory(), use_picked_zone_ids=PickedZoneIds.TunableFactory(), use_participant_home_zone=ParticipantHomeZone.TunableFactory(), default='use_current_zone'), 'zone_source_invalid_fallback': Tunable(description="""
            If the zone source is invalid, specify the return value of the test.
            By default, if the zone source is invalid, the test will return False.
            """, tunable_type=bool, default=False), 'zone_tests': TunableTuple(description="""
            The tests we wish to run on the zone in question.
            """, venue_type=OptionalTunable(description="""
                If checked, will verify the zone's venue type is allowed or
                disallowed.
                """, disabled_name="Don't_Test", tunable=TunableWhiteBlackList(description="""
                    The zone's venue type must pass the whitelist and blacklist
                    to pass the test.
                    """, tunable=TunableReference(description="""
                        Allowed and disallowed venue types.
                        """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True))), use_source_venue=Tunable(description="""
                If enabled, the test will test the source venue instead of the active
                venue.  For example, the Community Lot instead of the active Marketplace.
                Testing the active venue is the default.
                """, tunable_type=bool, default=False), venue_tier=OptionalTunable(description="""
                If checked, will verify that the zone's venue is at the tuned 
                tier. If \"no valid tier\" is selected, this test will be True
                if either the current venue doesn't have tiers or if it does but
                it doesn't currently meet any of their requirements.
                """, tunable=TunableVariant(description="""
                    """, tier_number=TunableRange(description="""
                        The index of the tier to test. This test will return
                        true if this tier is active and false otherwise. This
                        should be the index of the tier in the tier list and not
                        any player-facing index. For instance, if a tier list
                        had a single tier, that tier would be 0, and if a second
                        tier were added, that second tier would be 1.
                        """, tunable_type=int, minimum=0, default=0), locked_args={'no_valid_tier': -1})), is_apartment=OptionalTunable(description="""
                If checked, test will pass if the zone is an apartment. If
                unchecked, test passes if the zone is NOT an apartment. Useful
                 in aspiration tuning, to discriminate between property
                types in tests of lot value. Allows \"Own a House worth X\" and
                \"Own an Apartment worth X\"
                """, disabled_name="Don't_Test", enabled_name='Is_or_is_not_apartment_zone', tunable=TunableTuple(description="""
                    Test whether the zone is an apartment or not.
                    """, is_apartment=Tunable(description="""
                        If checked, test will pass if the zone is an apartment.
                        If unchecked, test passes if the zone is NOT an
                        apartment.
                        """, tunable_type=bool, default=True), consider_penthouse_an_apartment=Tunable(description="""
                        If enabled, we will consider penthouses to be
                        apartments when testing them against the apartment
                        check.
                        """, tunable_type=bool, default=True), consider_multi_unit_an_apartment=Tunable(description="""
                        If enabled, we will consider multi unit(for residential rental) to be
                        apartments when testing them against the apartment
                        check.
                        """, tunable_type=bool, default=False))), is_penthouse=OptionalTunable(description="""
                If enabled, test whether or not the current zone is a penthouse.
                """, tunable=Tunable(description="""
                    If checked, the zone must be a penthouse. If unchecked, the
                    zone cannot be a penthouse.
                    """, tunable_type=bool, default=True)), zone_modifiers=OptionalTunable(description="""
                if enabled, we test the zone modifiers allowed or disallowed.
                """, disabled_name="Don't_Test", tunable=TunableWhiteBlackList(description="""
                    The zone's modifiers must pass this whitelist and blacklist for the
                    test to pass.
                    """, tunable=TunableReference(description="""
                        Allowed and disallowed zone modifiers.
                        """, manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), pack_safe=True))), world_tests=OptionalTunable(description="""
                If enabled, we test if specified zone is or is not in the specified world(s)
                """, tunable=TunableWhiteBlackList(description="""
                    Pass if zone is in one of the worlds in the whitelist,
                    or fail if it is any of the worlds in the blacklist.
                    """, tunable=TunableWorldDescription(description="""
                        World to check against.
                        """, pack_safe=True))), business_tests=OptionalTunable(description="""
                If enabled, test if the specified zone is a business or not.
                """, disabled_name="Don't_Test", tunable=TunableVariant(description="""
                    Test if the zone is a business, an open business, or a
                    closed business.
                    """, is_business=_IsBusinessTest.TunableFactory(), is_business_open=_IsBusinessOpenTest.TunableFactory(), is_business_npc_owned=_IsBusinessNPCOwned.TunableFactory(), default='is_business')), was_owner_household_changed=OptionalTunable(description="""
                If enabled, test if the lot owner household for the specified zone 
                was changed between when the zone was saved and when it was loaded.
                """, disabled_name="Don't_Test", tunable=Tunable(description="""
                    If checked,  test will pass if the zone's owner household was changed 
                    between when the zone was saved and when it was loaded. 
                    If unchecked, test will pass if the zone's owner household was NOT changed 
                    between when the zone was saved and when it was loaded. 
                    """, tunable_type=bool, default=True)), is_reserved=OptionalTunable(description="""
                If enabled, test if the specified zone is reserved by the zone
                reservation system. This usually indicates a system is using
                that zone in such a way that it should not be available for
                most other purposes.
                """, disabled_name="Don't_Test", tunable=Tunable(description="""If checked, this zone must be 
                    reserved. If not checked, it must be unreserved.
                    """, tunable_type=bool, default=True)))}

    def get_expected_args(self):
        return self.zone_source.get_expected_args()

    def __call__(self, *args, **kwargs):
        zone_id = self.zone_source.get_zone_id(**kwargs)
        if not zone_id:
            if self.zone_source_invalid_fallback:
                return TestResult.TRUE
            return TestResult(False, "ZoneTest couldn't find a zone to test.", tooltip=self.tooltip)
        if self.zone_tests.venue_type is not None:
            venue_service = services.venue_service()
            if zone_id != services.current_zone_id():
                venue_tuning = venue_service.get_venue_tuning(zone_id)
            elif self.zone_tests.use_source_venue:
                venue_tuning = type(venue_service.source_venue)
            else:
                venue_tuning = type(venue_service.active_venue)
            venue_tunings = (venue_tuning,) if venue_tuning is not None else ()
            if not self.zone_tests.venue_type.test_collection(venue_tunings):
                return TestResult(False, 'Zone failed venue white or black list {}', venue_tuning, tooltip=self.tooltip)
        if self.zone_tests.venue_tier is not None:
            venue_tier_index = build_buy.get_venue_tier(zone_id)
            if self.zone_tests.venue_tier != venue_tier_index:
                return TestResult(False, 'Zone has tier {} but {} was required', venue_tier_index, self.zone_tests.venue_tier, tooltip=self.tooltip)
        if self.zone_tests.is_apartment is not None:
            plex_service = services.get_plex_service()
            is_zone_apartment = plex_service.is_zone_an_apartment(zone_id, consider_penthouse_an_apartment=self.zone_tests.is_apartment.consider_penthouse_an_apartment, consider_multi_unit_an_apartment=self.zone_tests.is_apartment.consider_multi_unit_an_apartment)
            if self.zone_tests.is_apartment.is_apartment != is_zone_apartment:
                return TestResult(False, 'Zone failed apartment test', tooltip=self.tooltip)
        if self.zone_tests.is_penthouse is not None:
            plex_service = services.get_plex_service()
            is_penthouse = plex_service.get_plex_building_type(zone_id) == PlexBuildingType.PENTHOUSE_PLEX or plex_service.get_plex_building_type(zone_id) == PlexBuildingType.BT_PENTHOUSE_RENTAL
            if is_penthouse != self.zone_tests.is_penthouse:
                return TestResult(False, 'Zone failed penthouse test', tooltip=self.tooltip)
        if self.zone_tests.zone_modifiers is not None:
            zone_modifier_service = services.get_zone_modifier_service()
            zone_modifiers = zone_modifier_service.get_zone_modifiers(zone_id)
            if not self.zone_tests.zone_modifiers.test_collection(zone_modifiers):
                return TestResult(False, 'Zone failed to meet whitelist/blacklist for zone modifiers. ZoneId: {}, Mods: {}', zone_id, zone_modifiers, tooltip=self.tooltip)
        if self.zone_tests.world_tests is not None:
            world_id = services.get_persistence_service().get_world_id_from_zone(zone_id)
            world_desc_id = services.get_world_description_id(world_id)
            if world_desc_id == 0:
                return TestResult(False, 'Unable to determine world for Zone {}', zone_id)
            if not self.zone_tests.world_tests.test_item(world_desc_id):
                return TestResult(False, 'Zone {} failed to meet world requirements, is in {}, fails tests for {}', zone_id, world_desc_id, self.zone_tests.world_tests, tooltip=self.tooltip)
        if self.zone_tests.business_tests is not None:
            return self.zone_tests.business_tests(zone_id)
        if self.zone_tests.was_owner_household_changed is not None:
            zone = services.get_zone(zone_id)
            was_owner_household_changed = zone.lot_owner_household_changed_between_save_and_load()
            if was_owner_household_changed != self.zone_tests.was_owner_household_changed:
                return TestResult(False, 'Zone failed Was Owner Household Changed test', tooltip=self.tooltip)
        if self.zone_tests.is_reserved is not None:
            is_reserved = services.get_zone_reservation_service().is_reserved(zone_id)
            if is_reserved != self.zone_tests.is_reserved:
                return TestResult(False, 'Zone failed reservation test', tooltip=self.tooltip)
        return TestResult.TRUE

