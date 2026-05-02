# Decompiled with unpyc3
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableRange, TunableTuple
from bucks.bucks_enums import BucksType

class BucksRecycling:
    RECYCLING_VALUE = TunableMapping(description="""
        Maps a buck type the parameters controlling object recycling value.
        Recycling Formula:
        Total = Base Value * Price Response Curve (Object Current Simoleon Value) * 
            Object Recycle Value (Buck Type)
        """, key_type=TunableEnumEntry(tunable_type=BucksType, default=BucksType.INVALID, invalid_enums=BucksType.INVALID, pack_safe=True), key_name='Bucks Type', value_type=TunableTuple(description="""
            Recycling parameters for this buck type.
            """, base_value=TunableRange(description="""
                Base multiplier for this buck type
                """, tunable_type=float, default=1.0, minimum=0.0), price_response_curve=TunableCurve(description="""
                Modulate the base value by the objects Simoleon value.
                """, x_axis_name='Object Price', y_axis_name='Base Multiplier')), value_name='Recycled Value')

    @classmethod
    def get_recycling_value_for_object(cls, bucks, obj):
        if obj is None or (obj.is_sim or bucks not in obj.recycling_data.recycling_values) or bucks not in BucksRecycling.RECYCLING_VALUE:
            return 0
        object_recycle_value = obj.recycling_data.recycling_values[bucks]
        object_value = obj.current_value
        params = BucksRecycling.RECYCLING_VALUE[bucks]
        recycle_curve_value = params.price_response_curve.get(object_value)
        return int(params.base_value*recycle_curve_value*object_recycle_value*object_value)

