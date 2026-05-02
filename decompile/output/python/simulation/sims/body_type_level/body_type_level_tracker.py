# Decompiled with unpyc3
from __future__ import annotations
import alarms
import services
import sims4
from cas.cas import change_bodytype_level
from date_and_time import create_time_span
from sims.body_type_level.body_type_level_commodity import BODY_TYPE_TO_LEVEL_COMMODITY, BodyTypeLevelCommodity
from sims.body_type_level.hair_growth_flags import HairGrowthFlags, HAIR_GROWTH_TO_BODY_TYPE
from sims.outfits.outfit_enums import BodyType
from sims.sim_info_lod import SimInfoLODLevel
from sims.sim_info_tracker import SimInfoTracker
from sims.sim_info_types import Age
from sims4.common import Pack
from sims4.tuning.tunable import Tunable
from sims4.utils import classproperty
from statistics.statistic_enums import StatisticLockAction
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
logger = sims4.log.Logger('BodyTypeLevelTracker', default_owner='skorman')

class BodyTypeLevelTracker(SimInfoTracker):
    COLLECT_REQUESTS_MINUTES = Tunable(description="""
        The number of in-game minutes to wait before sending pending body type 
        level change requests after receiving the first one. This is a 
        performance optimization so client can process multiple requests at the 
        same time.
        """, tunable_type=float, default=0.5)

    def __init__(self, sim_info):
        self._sim_info = sim_info
        self._pending_requests = None
        self._send_pending_requests_alarm_handle = None

    @classproperty
    def required_packs(cls):
        return (Pack.EP12,)

    def request_client_level_change(self, body_type, new_level):
        request = {body_type: new_level}
        if self._pending_requests is None:
            self._pending_requests = request
            self._send_pending_requests_alarm_handle = alarms.add_alarm(self, create_time_span(minutes=self.COLLECT_REQUESTS_MINUTES), lambda _: self._send_body_type_level_update(), cross_zone=True)
        else:
            self._pending_requests.update(request)

    def _send_body_type_level_update(self):
        change_bodytype_level(self._sim_info._base, self._pending_requests)
        self._sim_info.resend_current_occult_types()
        self._sim_info.resend_physical_attributes()
        self._pending_requests = None
        self._send_pending_requests_alarm_handle = None

    @classproperty
    def _tracker_lod_threshold(cls):
        return SimInfoLODLevel.ACTIVE

    def on_lod_update(self, old_lod, new_lod):
        if new_lod < self._tracker_lod_threshold:
            for (body_type, level_commodity_type) in BODY_TYPE_TO_LEVEL_COMMODITY.items():
                if self._sim_info.extended_species not in level_commodity_type.eligible_species:
                    self._sim_info.remove_statistic(level_commodity_type)
                else:
                    reason = 'locked in body_type_level_tracker.py:on_lod_update at {}'.format(services.time_service().sim_now)
                    self._sim_info.lock_statistic(level_commodity_type, StatisticLockAction.DO_NOT_CHANGE_VALUE, reason)
        elif old_lod < self._tracker_lod_threshold:
            self.refresh_hair_growth_commodities()
            acne_stat_type = BODY_TYPE_TO_LEVEL_COMMODITY.get(BodyType.SKINDETAIL_ACNE_PUBERTY)
            if acne_stat_type is not None and self._sim_info.extended_species not in acne_stat_type.eligible_species:
                self._sim_info.remove_statistic(acne_stat_type)
                return
            acne_stat = self._sim_info.get_statistic(acne_stat_type)
            if self._sim_info.is_in_locked_commodities(acne_stat):
                reason = 'unlocked in body_type_level_tracker.py:on_lod_update at {}'.format(services.time_service().sim_now)
                self._sim_info.unlock_statistic(acne_stat_type, reason)

    def set_acne_enabled(self, is_enabled):
        acne_stat_type = BODY_TYPE_TO_LEVEL_COMMODITY.get(BodyType.SKINDETAIL_ACNE_PUBERTY)
        if acne_stat_type is None:
            logger.error('Failed to set acne enabled. No matching BodyTypeLevelCommodity found.')
        if self._sim_info.extended_species not in acne_stat_type.eligible_species:
            self._sim_info.remove_statistic(acne_stat_type)
            return
        acne_stat = self._sim_info.get_statistic(acne_stat_type)
        if is_enabled:
            if self._sim_info.is_in_locked_commodities(acne_stat):
                reason = f'unlocked in body_type_level_tracker.py:set_acne_enabled at {services.time_service().sim_now}'
                self._sim_info.unlock_statistic(acne_stat_type, reason)
        else:
            reason = f'locked in body_type_level_tracker.py:set_acne_enabled at {services.time_service().sim_now}'
            self._sim_info.lock_statistic(acne_stat_type, StatisticLockAction.USE_MIN_VALUE_TUNING, reason)

    def refresh_hair_growth_commodities(self, stat_cache:'Dict[Type, BodyTypeLevelCommodity]'=None) -> 'None':
        use_cache = stat_cache is not None
        active_growth_flags = HairGrowthFlags.ALL & self._sim_info.flags
        growth_enabled_body_types = [body_type for (growth_flag, body_type) in HAIR_GROWTH_TO_BODY_TYPE.items() if active_growth_flags & growth_flag]
        potential_hair_growth_body_types = HAIR_GROWTH_TO_BODY_TYPE.values()
        for (body_type, level_commodity_type) in BODY_TYPE_TO_LEVEL_COMMODITY.items():
            if body_type not in potential_hair_growth_body_types:
                continue
            if self._sim_info.extended_species not in level_commodity_type.eligible_species:
                continue
            stat = None
            if use_cache and level_commodity_type in stat_cache:
                stat = stat_cache[level_commodity_type]
            else:
                stat = self._sim_info.get_statistic(level_commodity_type)
            if body_type in growth_enabled_body_types:
                if self._sim_info.is_in_locked_commodities(stat):
                    reason = f'unlocked by body_type_level_tracker.py: refresh_hair_growth_commodities at {services.time_service().sim_now}'
                    self._sim_info.unlock_statistic(level_commodity_type, reason)
            else:
                reason = f'locked by body_type_level_tracker.py: refresh_hair_growth_commodities at {services.time_service().sim_now}'
                self._sim_info.lock_statistic(level_commodity_type, StatisticLockAction.DO_NOT_CHANGE_VALUE, reason)
            level = self._sim_info._base.get_current_growth_level(body_type)
            stat.set_level(level)

    def remove_commodities_out_of_age(self) -> 'Dict[Type, BodyTypeLevelCommodity]':
        stat_cache = {}
        for (body_type, level_commodity_type) in BODY_TYPE_TO_LEVEL_COMMODITY.items():
            stat = self._sim_info.get_statistic(level_commodity_type)
            if stat is not None:
                if not stat.is_valid_for_age(self._sim_info.age):
                    self._sim_info.remove_statistic(level_commodity_type)
                else:
                    stat_cache[level_commodity_type] = stat
        return stat_cache

    def on_zone_load(self):
        cache = self.remove_commodities_out_of_age()
        self.refresh_hair_growth_commodities(cache)

    def on_zone_unload(self):
        if self._pending_requests is not None:
            self._send_body_type_level_update()

    def send_pending_update_request_immediate(self) -> 'None':
        if self._send_pending_requests_alarm_handle is not None:
            self._send_pending_requests_alarm_handle.cancel()
            self._send_pending_requests_alarm_handle = None
            self._send_body_type_level_update()

