# Decompiled with unpyc3
from event_testing.tests_object import NumberTaggedObjectsOwnedFactory
from sims4.localization import TunableLocalizedString
from sims4.math import MAX_INT32
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import TunableTuple, TunableRange, TunableList, TunableEnumEntry, Tunable
from sims4.tuning.tunable_base import ExportModes
import enum

class TunableVenueObjectTags(NumberTaggedObjectsOwnedFactory):

    def __init__(self, **kwargs):
        (super().__init__(locked_args={'desired_state': None}, **kwargs),)

class TunableVenueObject(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(object=TunableVenueObjectTags(description="""
                Specify object tag(s) that must be on this venue. Allows you to
                group objects, i.e. weight bench, treadmill, and basketball
                goals are tagged as
                'exercise objects.'
                """, export_modes=ExportModes.All), number=TunableRange(description="""
                Number of the tuned object that have to be on the venue. Ex
                Barstools 4 means you have to have at least 4 barstools before
                it can be this venue.
                """, tunable_type=int, default=1, minimum=1, export_modes=ExportModes.All), object_display_name=TunableLocalizedString(description="""
                Name that will be displayed for the object(s)
                """, allow_catalog_name=True, export_modes=ExportModes.All), **kwargs)

class VenueObjectTestTag(DynamicEnum):
    INVALID = 0

class VenueObjectTestType(enum.Int):
    INVALID = 0
    OBJECT = 1
    POOL = 2
    TILE = 3

class VenueObjectFlag(enum.IntFlags):
    NO_FLAG = 0
    SMALL_BUSINESS = 1

class TunableVenueObjectWithPair(TunableTuple):

    def __init__(self, **kwargs):
        super().__init__(object=TunableVenueObjectTags(description="""
                Specify object tag(s) that must be on this venue. Allows you to
                group objects, i.e. weight bench, treadmill, and basketball
                goals are tagged as
                'exercise objects.'
                """, export_modes=ExportModes.All), object_parent_pair_tests=TunableList(description="""
                Specify object tag(s) and/or parent attachment tags that
                requires to be on this venue. Allows you to group objects, i.e.
                weight bench, treadmill, and basketball goals are tagged as
                'exercise objects.'
                """, tunable=TunableTuple(object_tags=TunableVenueObjectTags(description="""
                        The objects (tag) that would count for the required items.
                        """, export_modes=ExportModes.All), parent_tags=TunableVenueObjectTags(description="""
                        If set, the object tuned in object_tags would required
                        to be slotted to the parent object tuned in
                        parent_tags. 
                        
                        E.g. in restaurant, a chair (with restaurant_chair tag)
                        would need to slot to a table (with
                        restaurant_table_tag) to count as a dining slot. But
                        since bar will not has the restaurant_table_tag, so a
                        high chair that slots to the bar will not count as
                        dining spot.
                        """, export_modes=ExportModes.All), count=TunableRange(description="""
                        How many required objects will be satisfied with this
                        object(and/or with parent pair).
                        
                        E.g. a chair that slots to table will count as one
                        dining spot, but booth slot to table will count as 2.
                        """, tunable_type=int, default=1, minimum=1), required_object_test_tag=TunableEnumEntry(tunable_type=VenueObjectTestTag, default=VenueObjectTestTag.INVALID), export_class_name='VenueObjectParentPairTuple', export_modes=ExportModes.All)), min_number=TunableRange(description="""
                The lower bound above which the number of objects of this type on
                the lot must be.
                """, tunable_type=int, default=0, minimum=0, export_modes=ExportModes.All), max_number=TunableRange(description="""
                The upper bound below which the number of objects of this type on
                the lot must be.
                """, tunable_type=int, default=MAX_INT32, minimum=0, export_modes=ExportModes.All), object_display_name=TunableLocalizedString(description="""
                Name that will be displayed for the object(s)
                """, allow_catalog_name=True, export_modes=ExportModes.All), tooltip_override=TunableLocalizedString(description="""
                If tuned, the tooltip that will be shown when this requirement
                is moused over in the venue configuration requirements UI.
                """, export_modes=ExportModes.All, allow_none=True), is_optional=Tunable(description="""
                If True, this object requirement will be optional to this venue.
                
                E.g. Waiter station and host station for restaurant should set
                this entry to True.
                """, tunable_type=bool, default=False, export_modes=ExportModes.All), is_unit_specific=Tunable(description="""
                If True, this object requirement will be specific to individual units
                of a multi unit venue.
                """, tunable_type=bool, default=False, export_modes=ExportModes.All), object_test_type=TunableEnumEntry(description="""
                This option determines what test will be applied. To test the
                number of objects of a certain type, select OBJECT. To test for
                a pool, select pool. To test the number of tiles used by the
                home, select tile (tiny home venues do this).
                """, tunable_type=VenueObjectTestType, default=VenueObjectTestType.OBJECT), object_flags=TunableEnumEntry(description="""
                Optional flags for this venue object.
                
                E.g. When there is a small business registered in that lot.
                """, tunable_type=VenueObjectFlag, export_modes=ExportModes.All, default=VenueObjectFlag.NO_FLAG), **kwargs)

