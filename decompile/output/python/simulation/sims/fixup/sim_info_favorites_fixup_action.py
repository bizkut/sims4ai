# Decompiled with unpyc3
from sims.fixup.sim_info_fixup_action import _SimInfoFixupAction
from sims4.tuning.tunable import TunableList, TunableCasPart, TunableReference, TunableTuple, TunableRange
from tag import TunableTag
import services
import sims4.random

class _SimInfoFavoritesFixupAction(_SimInfoFixupAction):
    FACTORY_TUNABLES = {'favorite_info_list': TunableList(description="""
            A List of favorite categories to randomly set on new Sims.
            """, tunable=TunableTuple(description="""
                Tuple containing a tag to set the favorite of, and a list of object definitions
                and weights to choose for the favorite.
                """, favorite_tag=TunableTag(description="""
                    The tag to set the favorite of.
                    """, filter_prefixes=('Func',)), favorite_definition_ids=TunableList(description="""
                    A list of tuples of object definitions, and corresponding weights 
                    One definition is chosen by a weighted random and set as the favorite 
                    for the tag above. 
                    """, tunable=TunableTuple(weight=TunableRange(description="""
                            The weight to use for the choosing of this object. Any positive value works.
                            """, tunable_type=float, default=1.0, minimum=0), object=TunableReference(description="""
                            The definition of the object to choose as a favorite.
                            """, manager=services.definition_manager())))))}

    def __call__(self, sim_info):
        favorites_tracker = sim_info.favorites_tracker
        if favorites_tracker is None:
            return
        for favorite_info in self.favorite_info_list:
            favorite = sims4.random.weighted_random_item(favorite_info.favorite_definition_ids, flipped=True)
            favorites_tracker.set_favorite(favorite_info.favorite_tag, None, favorite.id)

