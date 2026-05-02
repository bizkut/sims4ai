# Decompiled with unpyc3
from build_buy import get_pond_id
from event_testing.results import TestResult
from event_testing.test_base import BaseTest
from event_testing.test_events import TestEvent
from caches import cached_test
from event_testing.test_variants import UseDefaultOfflotToleranceFactory
from interactions import ParticipantType, ParticipantTypeActorTargetSim, ParticipantTypeSingle
from objects import ALL_HIDDEN_REASONS
from routing import SurfaceType
from sims4.geometry import test_point_in_polygon
from sims4.tuning.tunable import HasTunableSingletonFactory, TunableEnumEntry, TunableFactory, TunableTuple, OptionalTunable, Tunable, TunableReference, TunablePackSafeReference, TunableVariant, AutoFactoryInit, TunableThreshold, TunableRange, TunableList, TunableEnumSet
from tag import TunableTags
from tunable_utils.tunable_white_black_list import TunableWhiteBlackList
from world.terrain_enums import TerrainTag
import services
import sims
import sims4
import terrain
logger = sims4.log.Logger('World Tests')

class LocationTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    test_events = (TestEvent.SimTravel, TestEvent.SimActiveLotStatusChanged)
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            Who or what to apply this 
            test to.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor)}

    @TunableFactory.factory_option
    def location_tests(is_outside=True, is_inside_building=True, is_natural_ground=True, is_in_slot=True, is_venue_type=True, is_on_active_lot=True, in_common_area=True, is_fire_allowed=True, is_on_level=True, has_terrain_tag=True, valid_surface_types=True, is_in_pond=True):
        locked_args = {}
        if not is_outside:
            locked_args['is_outside'] = None
        if not is_inside_building:
            locked_args['is_inside_building'] = None
        if not is_natural_ground:
            locked_args['is_natural_ground'] = None
        if not is_in_slot:
            locked_args['is_in_slot'] = None
        if not is_venue_type:
            locked_args['is_venue_type'] = None
        if not is_on_active_lot:
            locked_args['is_on_active_lot'] = None
        if not in_common_area:
            locked_args['in_common_area'] = None
        if not is_fire_allowed:
            locked_args['is_fire_allowed'] = None
        if not is_on_level:
            locked_args['is_on_level'] = None
        if not has_terrain_tag:
            locked_args['has_terrain_tag'] = None
        if not valid_surface_types:
            locked_args['valid_surface_types'] = None
        if not is_in_pond:
            locked_args['is_in_pond'] = None
        return TunableTuple(is_outside=OptionalTunable(description="""
                PLEASE BE AWARE. If checked, will verify if the subject of the
                test does not have a roof over their head. If unchecked, will 
                test if the subject has a roof over their head. If the 
                intention is to determine if a subject is in/not in a building, 
                this test is deprecated in favor of is_inside_building. If you 
                would like to test if a subject is inside a building, but also 
                need to test if they have a roof over their head, please use 
                both options.
                """, disabled_name="Don't_Test", tunable=Tunable(bool, True)), is_inside_building=OptionalTunable(description="""
                If checked, will verify if the subject of the test is inside a
                building. This uses a client function that checks if the block
                the sim is mostly enclosed by walls or if not, if the adjoining
                blocks are themselves enclosed. This should be used when we
                want to test if a subject is inside a normally constructed 
                building. If we simply want to test whether the subject is 
                covered / has a roof over them, use is_outside. See comment on
                is_outside for more details. If unchecked, will negate this 
                test.
                """, disabled_name="Don't_Test", tunable=Tunable(bool, True)), has_terrain_tag=OptionalTunable(description="""
                If checked, will verify the subject of the test is currently on
                the tuned terrain tag.
                """, disabled_name="Don't_Test", tunable=TunableTuple(description=""",
                    A set of terrain tags required for this test to pass.
                    """, terrain_tags=TunableEnumSet(description="""
                        A set of terrain tags. Only one of these tags needs to be
                        present at this location. Although it is not tunable, there
                        is a threshold weight underneath which a terrain tag will
                        not appear to be present.
                        """, enum_type=TerrainTag, enum_default=TerrainTag.INVALID), test_floor_tiles=Tunable(description="""
                        If checked, floor tiles will be tested. Otherwise, 
                        it'll only check the terrain and will ignore the 
                        floor tiles on the terrain.
                        """, tunable_type=bool, default=False), negate=Tunable(description="""
                        If checked, the test will be inverted. In other words,
                        the test will fail if at least one tag is detected at
                        this location.
                        """, tunable_type=bool, default=False))), is_natural_ground=OptionalTunable(description="""
                If checked, will verify the subject of the test is on natural 
                ground (no floor tiles are under him).
                Otherwise, will verify the subject of the test is not on 
                natural ground.
                """, disabled_name="Don't_Test", tunable=Tunable(bool, True)), is_in_slot=OptionalTunable(description="""
                If enabled will test if the object is attacked/deattached to
                any of possible tuned slots.
                If you tune a slot type set the test will test if the object 
                is slotted or not slotted into into any of those types. 
                """, disabled_name="Don't_Test", tunable=TunableTuple(description="""
                    Test if an object is current slotted in any of a possible
                    list of slot types.
                    Empty slot type set is allowed for testing for slotted or
                    not slotted only.
                    """, slot_test_type=TunableVariant(description="""
                        Strategy to test the slots:
                        Any Slot - is the object in any slot
                        Surface Slot - is object is in a surface slot
                        Specific Slot - is the object in specific list of slots
                        """, any_slot=SlotTestType.TunableFactory(), surface_slot=SurfaceSlotTest.TunableFactory(), specific_slot=SpecificSlotTest.TunableFactory(), default='any_slot'))), is_venue_type=OptionalTunable(description="""
                If checked, will verify if the subject is at a venue of the
                specified type.
                """, disabled_name="Don't_Test", tunable=TunableTuple(description="""
                    Venue type required for this test to pass.
                    """, venue_type=TunablePackSafeReference(description="""
                        Venue type to test against.
                        """, manager=services.get_instance_manager(sims4.resources.Types.VENUE)), use_source_venue=Tunable(description="""
                        If enabled, the test will test the source venue instead of the active
                        venue.  For example, the Community Lot instead of the active Marketplace.
                        Testing the active venue is the default.
                        """, tunable_type=bool, default=False), negate=Tunable(description="""
                        If enabled, the test will return true if the subject
                        IS NOT at a venue of the specified type.
                        """, tunable_type=bool, default=False))), is_on_active_lot=OptionalTunable(description="""
                If disabled the test will not be used.
                If enabled and checked, the test will pass if the subject is
                on the active lot. (their center is within the lot bounds)
                If enabled and not checked, the test will pass if the subject is 
                outside of the active lot.
                
                For example, Ask To Leave is tuned with this enabled and checked
                for the TargetSim. You can only ask someone to leave if they
                are actually on the active lot, but not if they are wandering
                around in the open streets.
                """, disabled_name="Don't_Test", enabled_name='Is_or_is_not_on_active_lot', tunable=TunableTuple(is_or_is_not_on_active_lot=Tunable(description="""
                        If checked then the test will pass if the subject is on
                        the active lot.
                        """, tunable_type=bool, default=True), tolerance=TunableVariant(explicit=Tunable(description="""
                            The tolerance from the edge of the lot that the
                            location test will use in order to determine if the
                            test target is considered on lot or not.
                            """, tunable_type=int, default=0), use_default_tolerance=UseDefaultOfflotToleranceFactory(description="""
                            Use the default tuned global offlot tolerance tuned
                            in objects.components.statistic_component.Default Off Lot.
                            """), default='explicit'), include_spawn_point=Tunable(description="""
                        If set to true, we will consider the lot's spawn point as part of the active lot.
                        """, tunable_type=bool, default=False))), in_common_area=OptionalTunable(description="""
                If checked, will verify the subject is in the common area
                of an apartment.  If unchecked will verify the subject is not.
                """, disabled_name="Don't_Test", tunable=Tunable(tunable_type=bool, default=True)), is_fire_allowed=OptionalTunable(description="""
                If checked, will verify if fire is possible at the subject's position. 
                If unchecked, will pass if fire is not possible.
                If not enabled, doesn't care either way.
                """, disabled_name="Don't_Test", tunable=Tunable(tunable_type=bool, default=True)), is_on_level=OptionalTunable(description="""
                If enabled, we check the participant's current level against
                the tuned threshold.  In the case of sims in pools, the effective
                level will be that of the surface of the pool, not the bottom.
                """, disabled_name="Don't_Test", tunable=TunableThreshold(value=Tunable(int, 0))), valid_surface_types=OptionalTunable(description="""
                If enabled, we will test the surface type of the subject
                against prohibited or required surface types.
                """, disabled_name="Don't_Test", enabled_name='Test_Surface_Types', tunable=TunableWhiteBlackList(description="""    
                    Required and Prohibited Surface Types. 
                    """, tunable=TunableEnumEntry(description="""
                        Surface Type the object is placed on.
                        """, tunable_type=SurfaceType, default=SurfaceType.SURFACETYPE_WORLD, invalid_enums=(SurfaceType.SURFACETYPE_UNKNOWN,)))), is_in_pond=OptionalTunable(description="""
                If checked, test if the subject is inside a pond.
                If unchecked, test if the subject is not inside a pond.
                If disabled, don't care either way.
                """, disabled_name="Don't_Test", tunable=Tunable(tunable_type=bool, default=True)), locked_args=locked_args)

    def get_expected_args(self):
        return {'test_target': self.subject}

    @staticmethod
    def test_is_on_active_lot(test_data, target_pos):
        success = False
        current_zone = services.current_zone()
        if current_zone is None:
            return success
        want_target_on_lot = test_data.is_or_is_not_on_active_lot
        is_target_on_lot = current_zone.lot.is_position_on_lot(target_pos, test_data.tolerance)
        if test_data.include_spawn_point:
            arrival_spawn_point = current_zone.active_lot_arrival_spawn_point
            if arrival_spawn_point is not None:
                is_target_on_spawn_point = test_point_in_polygon(target_pos, arrival_spawn_point.get_footprint_polygon())
                is_target_on_lot |= is_target_on_spawn_point
        if want_target_on_lot == is_target_on_lot:
            success = True
        return success

    @cached_test
    def __call__(self, test_target=None):
        for target in test_target:
            if isinstance(target, sims.sim_info.SimInfo):
                target = target.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
                if target is None:
                    return TestResult(False, 'Testing Location an uninstantiated Sim.', tooltip=self.tooltip)
            if self.location_tests.is_outside is not None:
                is_outside = not target.is_hidden() and target.is_outside
                if self.location_tests.is_outside != is_outside:
                    return TestResult(False, 'Object failed outside location test', tooltip=self.tooltip)
            if self.location_tests.is_inside_building is not None:
                is_inside_building = not target.is_hidden() and target.is_inside_building
                if self.location_tests.is_inside_building != is_inside_building:
                    return TestResult(False, 'Object failed in-building location test', tooltip=self.tooltip)
            if self.location_tests.is_natural_ground is not None and self.location_tests.is_natural_ground != target.is_on_natural_ground():
                return TestResult(False, 'Object failed natural ground location test.', tooltip=self.tooltip)
            if self.location_tests.is_in_slot is not None:
                (slot_test_passed, slot_test_reason) = self.location_tests.is_in_slot.slot_test_type.run_slot_test(target)
                if not slot_test_passed:
                    return TestResult(False, slot_test_reason, tooltip=self.tooltip)
            if self.location_tests.is_venue_type is not None:
                required_venue_tuning = self.location_tests.is_venue_type.venue_type
                venue_zone = services.get_zone(target.zone_id)
                if venue_zone is None:
                    return TestResult(False, 'Object is not in an active zone', tooltip=self.tooltip)
                if self.location_tests.is_venue_type.use_source_venue:
                    venue = venue_zone.venue_service.source_venue
                else:
                    venue = venue_zone.venue_service.active_venue
                if self.location_tests.is_venue_type.negate:
                    if required_venue_tuning is not None and isinstance(venue, required_venue_tuning):
                        return TestResult(False, 'Object failed venue type test.', tooltip=self.tooltip)
                elif required_venue_tuning is None or not isinstance(venue, self.location_tests.is_venue_type.venue_type):
                    return TestResult(False, 'Object failed venue type test.', tooltip=self.tooltip)
            if self.location_tests.is_on_active_lot is not None and not self.test_is_on_active_lot(self.location_tests.is_on_active_lot, target.position):
                return TestResult(False, 'Object failed on active lot test', tooltip=self.tooltip)
            if self.location_tests.is_fire_allowed is not None:
                fire_service = services.get_fire_service()
                allowed = fire_service.is_fire_allowed(target.transform, target.routing_surface)
                if self.location_tests.is_fire_allowed != allowed:
                    return TestResult(False, 'Object failed is_fire_allowed test', tooltip=self.tooltip)
            if self.location_tests.in_common_area is not None:
                plex_service = services.get_plex_service()
                if self.location_tests.in_common_area != (plex_service.is_active_zone_a_plex() and plex_service.get_plex_zone_at_position(target.position, target.level) is None):
                    return TestResult(False, 'Object failed in common area test.', tooltip=self.tooltip)
            if self.location_tests.is_on_level is not None:
                level = target.level
                if target.is_sim and target.in_pool:
                    level += 1
                if not self.location_tests.is_on_level.compare(level):
                    return TestResult(False, 'Object not on required level.', tooltip=self.tooltip)
            if self.location_tests.has_terrain_tag is not None:
                position = target.position
                is_terrain_tag_at_position = terrain.is_terrain_tag_at_position(position.x, position.z, self.location_tests.has_terrain_tag.terrain_tags, level=target.routing_surface.secondary_id, test_floor_tiles=self.location_tests.has_terrain_tag.test_floor_tiles)
                if self.location_tests.has_terrain_tag.negate:
                    if is_terrain_tag_at_position:
                        return TestResult(False, 'Object on required terrain tag, but negate is checked', tooltip=self.tooltip)
                elif not is_terrain_tag_at_position:
                    return TestResult(False, 'Object not on required terrain tag.', tooltip=self.tooltip)
            if self.location_tests.valid_surface_types is not None and not (target.routing_surface is None or not self.location_tests.valid_surface_types.test_item(target.routing_surface.type)):
                return TestResult(False, 'Object routing surface is incorrect.', tooltip=self.tooltip)
            if self.location_tests.is_in_pond is not None:
                is_in_pond = bool(get_pond_id(target.position))
                if self.location_tests.is_in_pond != is_in_pond:
                    return TestResult(False, 'Object failed in pond test', tooltip=self.tooltip)
        return TestResult.TRUE

class SlotTestType(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'require_slotted': Tunable(description="""
            If checked, return success if the object is slotted
            If unchecked, test the absense of slotting.
            """, tunable_type=bool, default=True)}

    def run_slot_test(self, target):
        if target.parent is not None:
            return (self.require_slotted, 'Object failed slot test. Is in a slot.')
        return (not self.require_slotted, 'Object failed slot test. Is not in a slot.')

class SurfaceSlotTest(SlotTestType):

    def run_slot_test(self, target):
        if target.parent is not None:
            for slot in target.parent_slot.slot_types:
                if slot.implies_owner_object_is_surface:
                    return (self.require_slotted, 'Object failed surface slot test. Slot is a surface.')
        return (not self.require_slotted, 'Object failed surface slot test. Surface slot not found.')

class SpecificSlotTest(SlotTestType):
    FACTORY_TUNABLES = {'specific_slot_set': TunableReference(description="""
            Set of slots the object may be attached to.
            """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE_SET))}

    def run_slot_test(self, target):
        if target.parent is not None:
            for specified_slot in self.specific_slot_set.slot_types:
                for parent_slot in target.parent_slot.slot_types:
                    if parent_slot is specified_slot:
                        return (self.require_slotted, 'Object failed specified slot test. Specified slot was found.')
        return (not self.require_slotted, 'Object failed specified slot test. Specified slot was not found.')

class DistanceTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    TYPE_PARTICIPANT = 0
    TYPE_TAGS = 1
    FACTORY_TUNABLES = {'distance_threshold': TunableThreshold(description="""
            The distance threshold for this test. The distance between the
            subject and the target must satisfy this condition in order of the
            test to pass.
            """), 'level_modifier': TunableVariant(description="""
            Determine how difference in levels affects distance. A modifier of
            10, for example, would mean that the distance between two objects is
            increased by 10 meters for every floor between them.
            """, specific=TunableRange(description="""
                A meter modifier to add to the distance multiplied by the number
                of floors between subject and target.
                """, tunable_type=float, minimum=0, default=8), locked_args={'no_modifier': 0, 'infinite': None}, default='no_modifier'), 'subject': TunableEnumEntry(description="""
            The subject of the test.
            """, tunable_type=ParticipantType, default=ParticipantType.Actor), 'target': TunableVariant(description="""
            The object to find the distance to. 
            
            participant_type: Allows you to specify the participant you want to check the distance to.
            object_tags: Allows you to specify a list of tags to use to find objects to test the distance to.
            """, participant_type=TunableTuple(participant=TunableEnumEntry(description="""
                    Supplies the target(s) of the test using the tuned ParticipantType.
                    """, tunable_type=ParticipantType, default=ParticipantType.Object), locked_args={'test_type': TYPE_PARTICIPANT}), object_tags=TunableTuple(tags=TunableTags(description="""
                    Supplies the target(s) of the test using any object that matches the tuned tags.
                    """), locked_args={'test_type': TYPE_TAGS}), default='participant_type'), 'object_count_threshold': OptionalTunable(description="""
            The number of objects that must pass the distance test for the overall test to succeed. 
            
            If enabled then the tuned number of objects must pass the distance test for the test to succeed.
            If disabled then ALL of the objects must pass the distance test for the test to succeed.
            """, tunable=TunableThreshold(description="""
                The number of objects that must pass the distance test in order for the test to succeed.
                """))}

    def get_expected_args(self):
        expected_args = {'subjects': self.subject}
        if self.target.test_type == DistanceTest.TYPE_PARTICIPANT:
            expected_args['targets'] = self.target.participant
        return expected_args

    def get_matching_objects_gen(self):
        for obj in services.object_manager().get_objects_with_tags_gen(*self.target.tags):
            yield obj

    @cached_test
    def __call__(self, subjects=(), targets=()):
        match_count = 0
        for subject in subjects:
            if subject.is_sim:
                subject = subject.get_sim_instance()
            for target in self.get_matching_objects_gen() if self.target.test_type == DistanceTest.TYPE_TAGS else targets:
                if target.is_sim:
                    target = target.get_sim_instance()
                if subject is None or target is None:
                    distance = sims4.math.MAX_INT32
                else:
                    inventory_owner = None
                    if target.inventoryitem_component is not None:
                        inventory_owner = target.inventoryitem_component.inventory_owner
                    if inventory_owner is not None:
                        if subject is inventory_owner:
                            distance = 0
                        else:
                            distance = sims4.math.MAX_INT32
                    else:
                        distance = (target.position - subject.position).magnitude()
                        level_difference = abs(subject.routing_surface.secondary_id - target.routing_surface.secondary_id)
                        if level_difference:
                            if self.level_modifier is None:
                                distance = sims4.math.MAX_INT32
                            else:
                                distance += level_difference*self.level_modifier
                if self.distance_threshold.compare(distance):
                    match_count += 1
                    if self.object_count_threshold is not None and self.object_count_threshold.compare(match_count):
                        return TestResult.TRUE
                        if self.object_count_threshold is None:
                            return TestResult(False, 'Distance test failed, all objects did not pass.', tooltip=self.tooltip)
                elif self.object_count_threshold is None:
                    return TestResult(False, 'Distance test failed, all objects did not pass.', tooltip=self.tooltip)
        if self.object_count_threshold is not None:
            return TestResult(False, 'Distance test failed. The required number of matches was not met.')
        return TestResult.TRUE

    def validate_tuning_for_objective(self, objective):
        if self.distance_threshold.value == 0:
            logger.error('Error in objective {} in DistanceTest. Distance Threshold has value of 0.', objective)
        if self.object_count_threshold is not None and self.object_count_threshold.value == 0:
            logger.error('Error in objective {} in DistanceTest. Object Count Threshold has a value of 0', objective)

class VenueAvailabilityTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    TEST_ANY_OWNERSHIP = 0
    TEST_SUBJECT_OWNERSHIP = 1
    FACTORY_TUNABLES = {'subject': TunableEnumEntry(description="""
            Who cares about the venues in the region. This paricipant will be
            used to test for Region Compatibility if checked.
            """, tunable_type=ParticipantTypeActorTargetSim, default=ParticipantType.Actor), 'venues': TunableList(description="""
            A list of venues that we want to be available. If there are no
            venues in the world that match the types in this list, then this
            test will Fail.
            """, tunable=TunableReference(description="""
                A venue that we want to be available/unavailable.
                """, manager=services.get_instance_manager(sims4.resources.Types.VENUE), pack_safe=True)), 'test_region_compatibility': Tunable(description="""
            If checked, venues in incompatible regions from the subjects'
            region will be excluded and considered unavailable.
            """, tunable_type=bool, default=False), 'ownership_test': OptionalTunable(description="""
            If enabled then when testing venue availability it will test the
            ownership of the venue as tuned within.
            
            If disabled then no ownership test will be applied to the venue.
            """, tunable=TunableVariant(description="""
                How to test the venue for ownership.
                
                If fail if owned by anyone is chosen then any lot owner will 
                cause that venue to be unavailable.
                
                If fail if owned by subject is chosen then any venue owned
                by the subject will be considered unavailable.
                """, fail_if_owned_by_anyone=TunableTuple(description="""
                    venues that are owned/lived-in by anyone will be excluded 
                    and considered unavailable.
                    """, locked_args={'test_type': TEST_ANY_OWNERSHIP}), fail_if_owned_by_subject=TunableTuple(description="""
                    venues that are owned/lived in by the tuned subject will be 
                    excluded and considered unavailable.
                    """, locked_args={'test_type': TEST_SUBJECT_OWNERSHIP}), default='fail_if_owned_by_anyone'), enabled_by_default=True)}

    def get_expected_args(self):
        return {'subjects': self.subject}

    @cached_test
    def __call__(self, subjects):
        import world
        current_region = world.region.get_region_instance_from_zone_id(subjects[0].zone_id)
        if self.test_region_compatibility and current_region is None:
            logger.error('VenueAvailabilityTest: Participant Type {} is not in a zone. Do you actually want to test region compatibility?', self.subject, owner='rmccord')
            return TestResult(False, 'Could not test for Region Compatibility.')
        venue_service = services.current_zone().venue_service
        persistence_service = services.get_persistence_service()
        travel_group_manager = services.travel_group_manager()
        subject_household_ids = set(subject.household_id for subject in subjects)
        for zone_id in venue_service.get_zones_for_venue_type_gen(*self.venues):
            zone_data = persistence_service.get_zone_proto_buff(zone_id)
            if zone_data is None:
                continue
            neighborhood_data = persistence_service.get_neighborhood_proto_buff(zone_data.neighborhood_id)
            if neighborhood_data is None:
                continue
            region_description_id = neighborhood_data.region_id
            region_instance = world.region.Region.REGION_DESCRIPTION_TUNING_MAP.get(region_description_id)
            if self.test_region_compatibility and not current_region.is_region_compatible(region_instance):
                continue
            if self.ownership_test:
                travel_group = travel_group_manager.get_travel_group_by_zone_id(zone_id)
                if not (travel_group is not None and travel_group.played and self.ownership_test.test_type is self.TEST_ANY_OWNERSHIP):
                    if set(subjects).intersection(set(travel_group.sim_info_gen())):
                        continue
                    lot_data = None
                    for lot_owner_data in neighborhood_data.lots:
                        if zone_id == lot_owner_data.zone_instance_id:
                            if self.ownership_test.test_type is self.TEST_SUBJECT_OWNERSHIP:
                                owner_household_ids = set(x.household_id for x in lot_owner_data.lot_owner)
                                if owner_household_ids.intersection(subject_household_ids):
                                    continue
                            else:
                                lot_data = lot_owner_data
                                break
                    if lot_data is not None and lot_data.lot_owner:
                        pass
                    else:
                        return TestResult.TRUE
            else:
                return TestResult.TRUE
        return TestResult(False, 'VenueAvailabilityTest: Venues are not available.', tooltip=self.tooltip)

class InHomeNeighborhoodTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant against which to run the HomeNeighborhood test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeActorTargetSim.Actor), 'negate': Tunable(description="""
            If checked, negate the result of the test.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets):
        world_id = services.current_zone().open_street_id
        for participant in test_targets:
            home_world_id = participant.household.get_home_world_id()
            if home_world_id != world_id:
                if self.negate:
                    return TestResult.TRUE
                return TestResult(False, 'Home world does not match the current world.', tooltip=self.tooltip)
        if self.negate:
            return TestResult(False, 'Home world matches the current world.', tooltip=self.tooltip)
        return TestResult.TRUE

class InHomeRegionTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant against which to run the InHomeRegion test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeActorTargetSim.Actor), 'negate': Tunable(description="""
            If checked, negate the result of the test.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets):
        current_region = services.current_region()
        for participant in test_targets:
            home_region = participant.household.get_home_region()
            if home_region is not current_region:
                if self.negate:
                    return TestResult.TRUE
                return TestResult(False, 'Home region does not match the current region.', tooltip=self.tooltip)
        if self.negate:
            return TestResult(False, 'Home region matches the current region.', tooltip=self.tooltip)
        return TestResult.TRUE

class HomeRegionTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
            The participant against which to run the HomeRegion test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeActorTargetSim.Actor), 'region': TunablePackSafeReference(description="""
            The region that is being tested against the sim's home region.
            """, manager=services.get_instance_manager(sims4.resources.Types.REGION)), 'negate': Tunable(description="""
            If checked, negate the result of the test.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'test_targets': self.participant}

    @cached_test
    def __call__(self, test_targets):
        if self.region is None:
            return TestResult(False, 'No region was found to compare against.', tooltip=self.tooltip)
        for participant in test_targets:
            household = participant.household
            if not household:
                return TestResult(False, 'No household found.', tooltip=self.tooltip)
            home_region = household.get_home_region()
            if home_region is not self.region:
                if self.negate:
                    return TestResult.TRUE
                return TestResult(False, 'Region does not matches home region.', tooltip=self.tooltip)
            if self.negate:
                return TestResult(False, 'Region matches home region.', tooltip=self.tooltip)
        return TestResult.TRUE

class SameHomeRegionTest(HasTunableSingletonFactory, AutoFactoryInit, BaseTest):
    FACTORY_TUNABLES = {'participant_a': TunableEnumEntry(description="""
            The participant against which to run the HomeRegion test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeActorTargetSim.Actor), 'participant_b': TunableEnumEntry(description="""
            The participant against which to run the HomeRegion test.
            """, tunable_type=ParticipantTypeSingle, default=ParticipantTypeActorTargetSim.Actor), 'negate': Tunable(description="""
            If checked, negate the result of the test.
            """, tunable_type=bool, default=False)}

    def get_expected_args(self):
        return {'participant_a': self.participant_a, 'participant_b': self.participant_b}

    @cached_test
    def __call__(self, participant_a, participant_b):
        if not participant_a:
            return TestResult(False, 'Participant A is empty.', tooltip=self.tooltip)
        if not participant_b:
            return TestResult(False, 'Participant B is empty.', tooltip=self.tooltip)
        participant_a_home_region = None
        participant_b_home_region = None
        for participant in participant_a:
            if participant.household is None:
                return TestResult(False, 'Participant A {} has no household.', participant, tooltip=self.tooltip)
            household = participant.household
            participant_a_home_region = household.get_home_region()
        for participant in participant_b:
            if participant.household is None:
                return TestResult(False, 'Participant B {} has no household.', participant, tooltip=self.tooltip)
            household = participant.household
            participant_b_home_region = household.get_home_region()
        if participant_a_home_region != participant_b_home_region:
            if self.negate:
                return TestResult.TRUE
            return TestResult(False, 'Participants do not share the same home region.', tooltip=self.tooltip)
        if self.negate:
            return TestResult(False, 'Participants live in the same region but test is negated.', tooltip=self.tooltip)
        return TestResult.TRUE

