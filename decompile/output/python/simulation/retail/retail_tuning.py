# Decompiled with unpyc3
from business.business_enums import BusinessAdvertisingType
from sims4.tuning.tunable import TunableMapping, TunableEnumEntry, TunableReference
import services
import sims4.resources

class RetailTuning:
    ADVERTISING_COMMODITY_MAP = TunableMapping(description="""
        The mapping between advertising enum and the advertising data for
        that type.
        """, key_name='advertising_enum', key_type=TunableEnumEntry(description="""
            The Advertising Type .
            """, tunable_type=BusinessAdvertisingType, default=BusinessAdvertisingType.INVALID, invalid_enums=(BusinessAdvertisingType.INVALID,)), value_name='advertising_commodity', value_type=TunableReference(description="""
            The commodity that will be added to the lot when this
            advertising type is chosen. This commodity is applied via
            the Advertising Interaction. This makes it easier for design
            to tune differences in how each business handles
            advertising. i.e. Retail allows advertising on multiple
            channels at the same time while restaurants only allow one
            advertisement at a time.
            """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True))

