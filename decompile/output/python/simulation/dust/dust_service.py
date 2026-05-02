# Decompiled with unpyc3
import build_buy
import services
import sims4
from event_testing.resolver import GlobalResolver
from interactions.utils.tested_variant import TunableGlobalTestList
from objects.components.types import STATISTIC_COMPONENT
from plex.plex_enums import INVALID_PLEX_ID
from sims4.common import Pack
from sims4.geometry import Polygon
from sims4.service_manager import Service
from sims4.tuning.tunable import TunableReference, TunableSet, TunableRange, TunableList, TunablePackSafeReference
from sims4.utils import classproperty
from statistics.commodity import Commodity
from tag import TunableTags
logger = sims4.log.Logger('DustService', default_owner='jmorrow')

class DustService(Service):
    DUST_COMMODITIES_TO_REMOVE = TunableList(description="""
        Commodities that should be removed from the lot when the dust system is not running on the lot.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True))
    DUST_STATE_COMMODITY = TunablePackSafeReference(description="""
        The lot-level commodity that controls dust state.
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',))
    TESTS_TO_ENABLE = TunableGlobalTestList(description="""
        Tests that must pass for the dust system to become active on a zone.
        """)
    OBJECT_TAGS_TO_RECLAIM = TunableTags(description="""
        Tags of dust-related objects that need to be reclaimed by the dust
        service or else they will be destroyed. This helps ensure that
        dust-related objects are destroyed when loading a save after the dust
        system game option has been disabled.
        """, filter_prefixes=('Func',))
    ZONE_MODIFIERS = TunableSet(description="""
        A set of default zone modifiers to apply when the Dust System is enabled. These zone 
        modifiers will be \"hidden\" from the UI and will not appear as lot traits in the 
        lot trait molecule or manage worlds.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), pack_safe=True))
    ZONE_MODIFIERS_WHEN_DISABLED = TunableSet(description="""
        A set of default zone modifiers to apply when the Dust System is disabled. These zone 
        modifiers will be \"hidden\" from the UI and will not appear as lot traits in the 
        lot trait molecule or manage worlds.
        """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.ZONE_MODIFIER), pack_safe=True))
    MIN_AREA_REQUIRED_TO_ADD_DUST_COMMODITY = TunableRange(description="""
        The minimum area required to add a dust commodity on a level. If the
        level has a dust commodity and becomes smaller than the minimum
        area, then the dust commodity will be culled.
        """, tunable_type=float, default=0.0, minimum=0.0)

    @classproperty
    def required_packs(cls):
        return (Pack.SP22,)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._active_on_zone = False
        self._game_option_enabled = False

    def on_zone_load(self):
        self._active_on_zone = self._test_zone()
        if self._active_on_zone:
            self._enable(from_load=True)
        else:
            self._disable(from_load=True)

    def _remove_dust_commodities(self, lot_level):
        for commodity in self.DUST_COMMODITIES_TO_REMOVE:
            if lot_level.commodity_tracker.has_statistic(commodity):
                lot_level.commodity_tracker.remove_statistic(commodity)

    def _enable(self, from_load):
        zone_modifier_service = services.get_zone_modifier_service()
        zone_modifier_service.check_for_and_apply_new_zone_modifiers(services.current_zone_id())
        self._setup_lot_levels()
        if not from_load:
            return
        obj_man = services.object_manager()
        for obj in obj_man.get_objects_with_tags_gen(*self.OBJECT_TAGS_TO_RECLAIM):
            obj.claim()

    def _disable(self, from_load):
        self._active_on_zone = False
        lot = services.active_lot()
        for lot_level in lot.lot_levels.values():
            if not lot_level.has_component(STATISTIC_COMPONENT):
                continue
            self._remove_dust_commodities(lot_level)
        if from_load:
            return
        zone_modifier_service = services.get_zone_modifier_service()
        zone_modifier_service.check_for_and_apply_new_zone_modifiers(services.current_zone_id())
        obj_man = services.object_manager()
        for obj in obj_man.get_objects_with_tags_gen(*self.OBJECT_TAGS_TO_RECLAIM):
            obj.destroy()

    def on_zone_unload(self):
        if not self._active_on_zone:
            return
        self._active_on_zone = False

    def on_build_buy_exit(self):
        if not self._active_on_zone:
            return
        self._setup_lot_levels()

    def _setup_lot_levels(self):
        if self.DUST_STATE_COMMODITY is None:
            logger.error('dust.dust_service.Dust State Commodity is unexpectedly None. This can happen if the tuning instance is in a pack other than SP22.')
            return
        plex_service = services.get_plex_service()
        plex_id = plex_service.get_active_zone_plex_id() or INVALID_PLEX_ID
        block_polys = build_buy.get_all_block_polygons(plex_id).values()

        def _get_level_area(level_index):
            area = 0
            for (poly_data, block_level_index) in block_polys:
                if block_level_index != level_index:
                    continue
                for p in poly_data:
                    polygon = Polygon(list(reversed(p)))
                    polygon.normalize()
                    area += polygon.area()
            return area

        lot = services.active_lot()
        for lot_level in lot.lot_levels.values():
            should_have_dust_statistic = _get_level_area(lot_level.level_index) > self.MIN_AREA_REQUIRED_TO_ADD_DUST_COMMODITY
            if lot_level.commodity_tracker.has_statistic(self.DUST_STATE_COMMODITY):
                if not should_have_dust_statistic:
                    self._remove_dust_commodities(lot_level)
                    if not should_have_dust_statistic:
                        continue
                    lot_level.commodity_tracker.add_statistic(self.DUST_STATE_COMMODITY)
            else:
                if not should_have_dust_statistic:
                    continue
                lot_level.commodity_tracker.add_statistic(self.DUST_STATE_COMMODITY)

    def _test_zone(self, allow_disabled=False):
        if not self._game_option_enabled and not allow_disabled:
            return False
        household = services.owning_household_of_active_lot()
        if household is None:
            return False
        if not household.is_played_household:
            return False
        return self.TESTS_TO_ENABLE.run_tests(GlobalResolver())

    def get_zone_modifiers(self):
        if self._test_zone(allow_disabled=True):
            if self._game_option_enabled:
                return DustService.ZONE_MODIFIERS
            else:
                return DustService.ZONE_MODIFIERS_WHEN_DISABLED
        return ()

    def save_options(self, options_proto):
        options_proto.dust_system_enabled = self._game_option_enabled

    def load_options(self, options_proto):
        self._game_option_enabled = options_proto.dust_system_enabled

    @property
    def game_option_enabled(self):
        return self._game_option_enabled

    def set_enabled(self, value):
        self._game_option_enabled = value
        self._active_on_zone = self._test_zone()
        if self._active_on_zone:
            self._enable(from_load=False)
        else:
            self._disable(from_load=False)

