# Decompiled with unpyc3
import sims4
from filters.tunable import FilterTermVariant
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableList, OptionalTunable, TunableMapping, TunableReference
from snippets import define_snippet
from world.region import Region
import services

class LocationBasedFilterTerms(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'default_filter_terms': OptionalTunable(description="""
            Default filter terms to use if the current region is not specified.
            """, tunable=TunableList(tunable=FilterTermVariant()), disabled_value=()), 'region_to_filter_terms': TunableMapping(description="""
            A mapping of region to filter terms.
            """, key_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.REGION), class_restrictions=('Region',), pack_safe=True), value_type=TunableList(tunable=FilterTermVariant()))}

    def get_filter_terms(self):
        region = services.current_region()
        if region in self.region_to_filter_terms:
            return self.region_to_filter_terms[region]
        return self.default_filter_terms

(_, TunableLocationBasedFilterTermsSnippet) = define_snippet('location_based_filter_terms', LocationBasedFilterTerms.TunableFactory())
