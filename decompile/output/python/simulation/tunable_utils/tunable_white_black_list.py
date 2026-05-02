# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
from sims4.tuning.tunable import OptionalTunable, TunableSingletonFactory
from tunable_utils.tunable_blacklist import TunableBlacklist
from tunable_utils.tunable_whitelist import TunableWhitelist

class WhiteBlackList:
    __slots__ = ('_whitelist', '_blacklist')

    def __init__(self, whitelist=None, blacklist=None):
        self._whitelist = whitelist
        self._blacklist = blacklist

    def get_items(self):
        items = set()
        if self._whitelist:
            for item in self._whitelist.get_items():
                items.add(item)
        if self._blacklist:
            for item in self._blacklist.get_items():
                items.add(item)
        return items

    def test_collection(self, items):
        if self._whitelist is not None and not self._whitelist.test_collection(items):
            return False
        elif self._blacklist is not None and not self._blacklist.test_collection(items):
            return False
        return True

    def test_item(self, item):
        if self._whitelist is not None and not self._whitelist.test_item(item):
            return False
        elif self._blacklist is not None and not self._blacklist.test_item(item):
            return False
        return True

    @property
    def whitelist_item_required(self) -> 'bool':
        if self._whitelist is not None:
            return bool(self._whitelist.get_items())
        return False

class TunableWhiteBlackList(TunableSingletonFactory):
    __slots__ = ()

    @staticmethod
    def _factory(whitelist, blacklist):
        return WhiteBlackList(whitelist, blacklist)

    FACTORY_TYPE = _factory

    def __init__(self, tunable, description='A tunable whitelist and blacklist.', **kwargs):
        super().__init__(whitelist=OptionalTunable(description="""
                When an item is tested against this white/black list, it is
                only allowed if it is in the whitelist. If no whitelist is
                specified, all items are allowed.
                """, tunable=TunableWhitelist(tunable=tunable), disabled_name='everything', enabled_name='specify'), blacklist=OptionalTunable(description="""
                When an item is tested against this white/black list, it is
                only allowed if it is not in the blacklist. If no blacklist is
                specified, no items are disallowed.
                """, tunable=TunableBlacklist(tunable=tunable), disabled_name='nothing', enabled_name='specify'), description=description, **kwargs)

