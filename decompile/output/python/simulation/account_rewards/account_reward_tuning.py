# Decompiled with unpyc3
import sims4
import services
from sims4.localization import TunableLocalizedString
from sims4.resources import Types, CompoundTypes
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import AutoFactoryInit, HasTunableFactory, TunableList, TunableReference, TunableResourceKey, TunableVariant, TunableCasPart, TunableFloorPattern, TunableWallPattern, TunableEnumEntry
from sims4.tuning.tunable_base import ExportModes, GroupNames
from sims4.tuning.tunable_hash import TunableStringHash64

class AccountReward(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.ACCOUNT_REWARD)):

    class _BuildBuyAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference object definition for this item.
                """, manager=services.definition_manager(), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _CASAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableCasPart(description="""
                CAS Part resource for this item.
                """, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _TraitAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference trait for this item.
                """, manager=services.get_instance_manager(Types.TRAIT), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _LotTraitAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference lot trait for this item.
                """, manager=services.get_instance_manager(Types.ZONE_MODIFIER), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _ConsumableAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference consumable for this item.
                """, manager=services.get_instance_manager(Types.ACTION), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _RecipeAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference recipe for this item.
                """, manager=services.get_instance_manager(Types.RECIPE), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _AspirationTrackAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference aspiration track for this item.
                """, manager=services.get_instance_manager(Types.ASPIRATION_TRACK), allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _RadioSongAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableStringHash64(description="""
                Song ID for this item.
                """, default='', allow_empty=False, export_modes=ExportModes.ClientBinary, export_to_binary=True)}

    class _RadioStationAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableReference(description="""
                Reference to a Radio Station object state value for this item.
                """, manager=services.get_instance_manager(Types.OBJECT_STATE), class_restrictions='AudioChannel', allow_none=False, export_modes=ExportModes.ClientBinary, pack_safe=True), 'genre_id': TunableStringHash64(description="""
                Reference to Genre Identifier string used to identify a radio station.  This needs to correspond to
                the 'Genre' identifier used MusicData.trax data file.  Since there are multiple Stereo Channels per Genre, this only needs
                to be set in once place.
                """, default='', allow_empty=True, export_modes=ExportModes.ClientBinary, export_to_binary=True)}

    class _CatalogProductFloorPatternAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableFloorPattern(description="""
                Floor Pattern resource for this item.
                """, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    class _CatalogProductWallPatternAccountRewardItem(HasTunableFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'item_resource': TunableWallPattern(description="""
                Wall Pattern resource for this item.
                """, export_modes=ExportModes.ClientBinary, pack_safe=True)}

    INSTANCE_TUNABLES = {'reward_name': TunableLocalizedString(description="""
            Reward name.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'reward_description': TunableLocalizedString(description="""
            Reward description.
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'required_pack_id': TunableEnumEntry(description="""
            The pack that the reward may require.
            """, tunable_type=sims4.common.Pack, default=sims4.common.Pack.BASE_GAME, tuning_group=GroupNames.UI, export_modes=ExportModes.All), 'category': TunableLocalizedString(description="""
            Category associated with the reward item(s).
            e.g. Fridge, Hair, Table
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'location_tip': TunableLocalizedString(description="""
            Where you can find the reward item(s) in game.
            e.g. CAS Summer Outfits, BB under Tables
            """, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'image': TunableResourceKey(description="""
            Reward preview image.
            """, default=None, resource_types=CompoundTypes.IMAGE, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'small_image': TunableResourceKey(description="""
            Image to show in the cell on the Timeline (progression).
            """, default=None, resource_types=CompoundTypes.IMAGE, tuning_group=GroupNames.UI, deprecated=True), 'reward_timeline_image': TunableVariant(description="""
            Image to show in the cell on the Timeline (progression).
            """, small_image=TunableResourceKey(description="""
                Small image variant.
                """, default=None, resource_types=CompoundTypes.IMAGE), large_image=TunableResourceKey(description="""
                Large image variant.
                """, default=None, resource_types=CompoundTypes.IMAGE), export_modes=ExportModes.ClientBinary, tuning_group=GroupNames.UI), 'reward_thumbnail_image': TunableResourceKey(description="""
            Image to show in the thumbnail on the FSI.
            """, default=None, resource_types=CompoundTypes.IMAGE, tuning_group=GroupNames.UI, export_modes=ExportModes.ClientBinary), 'items': TunableList(description="""
            List of items that are claimed via this reward.
            """, tunable=TunableVariant(description="""
                The type of AccountRewardItem.
                """, build_buy_item=_BuildBuyAccountRewardItem.TunableFactory(), cas_item=_CASAccountRewardItem.TunableFactory(), trait_item=_TraitAccountRewardItem.TunableFactory(), lot_trait_item=_LotTraitAccountRewardItem.TunableFactory(), consumable_item=_ConsumableAccountRewardItem.TunableFactory(), recipe_item=_RecipeAccountRewardItem.TunableFactory(), aspiration_track_item=_AspirationTrackAccountRewardItem.TunableFactory(), radio_song_item=_RadioSongAccountRewardItem.TunableFactory(), radio_station_item=_RadioStationAccountRewardItem.TunableFactory(), catalog_product_floor_pattern_item=_CatalogProductFloorPatternAccountRewardItem.TunableFactory(), catalog_product_wall_pattern_item=_CatalogProductWallPatternAccountRewardItem.TunableFactory(), default='build_buy_item', export_modes=ExportModes.ClientBinary), export_modes=ExportModes.ClientBinary)}

