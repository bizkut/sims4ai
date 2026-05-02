# Decompiled with unpyc3
from seasons.seasonal_parameters_mixin import SeasonalParametersMixin
from sims4.math import Vector2
from sims4.tuning.geometric import TunableVector3, TunableVector2
from sims4.tuning.instances import HashedTunedInstanceMetaclass
from sims4.tuning.tunable import TunableMapping, TunableWorldDescription, TunableReference, TunableList, TunableTuple, TunableRange, TunablePackSafeReference, OptionalTunable, TunableEnumEntry, TunableLotDescription, Tunable
import sims4.log
import sims4.resources
import world
from civic_policies.street_civic_policy_provider import StreetProvider
from filters.tunable import FilterTermVariant
from sims.sim_spawner_enums import SimNameType
import services
from weather.weather_tuning_mixin import WeatherTuningMixin
logger = sims4.log.Logger('Street', default_owner='rmccord')

class Street(WeatherTuningMixin, SeasonalParametersMixin, metaclass=HashedTunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.STREET)):
    WORLD_DESCRIPTION_TUNING_MAP = TunableMapping(description="""
        A mapping between Catalog world description and street tuning instance.
        This way we can find out what world description the current zone
        belongs to at runtime then grab its street tuning instance.
        """, key_type=TunableWorldDescription(description="""
            Catalog-side World Description.
            """, pack_safe=True), value_type=TunableReference(description="""
            Street Tuning instance. This is retrieved at runtime based on what
            the active zone's world description is.
            """, pack_safe=True, manager=services.get_instance_manager(sims4.resources.Types.STREET)), key_name='WorldDescription', value_name='Street')
    INSTANCE_TUNABLES = {'open_street_director': TunablePackSafeReference(description="""
            The Scheduling Open Street Director to use for this world file.
            This open street director will be able to load object layers and
            spin up situations.
            """, manager=services.get_instance_manager(sims4.resources.Types.OPEN_STREET_DIRECTOR)), 'travel_lot': OptionalTunable(description="""
            If enabled then this street will have a specific lot that it will
            want to travel to when we travel to this \"street.\"
            """, tunable=TunableLotDescription(description="""
                The specific lot that we will travel to when asked to travel to
                this street.
                """)), 'vacation_lot': OptionalTunable(description="""
            If enabled then when a vacation is requested targeting a zone on this street,
            override it with a zone that is associated with the given lot instead.
            """, tunable=TunableLotDescription(description="""
                The specific lot that will host the vacation group.
                """)), 'townie_demographics': TunableTuple(description="""
            Townie population demographics for the street.
            """, target_population=OptionalTunable(description="""
                If enabled, Sims created for other purposes will passively be
                assigned to live on this street, gaining the filter features.
                Sims are assigned out in round robin fashion up until all
                streets have reached their target, after which those streets
                will be assigned Sims in round robin fashion past their target.
                
                If disabled, this street will not passively be assigned townies
                unless the Lives On Street filter explicitly requires the
                Sim to be on the street.
                """, tunable=TunableRange(description="""
                    The ideal number of townies that live on the street.
                    
                    0 is valid if you don't want Sims to live on this street
                    while other streets haven't met their target population.
                    """, tunable_type=int, default=1, minimum=0)), filter_features=TunableList(description="""
                Sims created as townies living on this street, they will gain
                one set of features in this list. Features are applied as
                Sim creation tags and additional filter terms to use.
                """, tunable=TunableTuple(description="""
                    """, filter_terms=TunableList(description="""
                        Filter terms to inject into the filter.
                        """, tunable=FilterTermVariant(conform_optional=True)), sim_creator_tags=TunableReference(description="""
                        Tags to inject into the filter's Sim template.
                        """, manager=services.get_instance_manager(sims4.resources.Types.TAG_SET), allow_none=True, class_restrictions=('TunableTagSet',)), sim_name_type=TunableEnumEntry(description="""
                        What type of name the sim should have.
                        """, tunable_type=SimNameType, default=SimNameType.DEFAULT), weight=TunableRange(description="""
                        Weighted chance.
                        """, tunable_type=float, default=1, minimum=0)))), 'beaches': TunableList(description="""
            List of locations to place beaches.
            """, tunable=TunableTuple(description="""
                Beach creation data.
                """, position=TunableVector3(description="""
                    The position to create the beach at.
                    """, default=TunableVector3.DEFAULT_ZERO), forward=TunableVector2(description="""
                    The forward vector of the beach object.
                    """, default=Vector2.Y_AXIS())), unique_entries=True), 'civic_policy': StreetProvider.TunableFactory(description="""
            Tuning to control the civic policy voting and enactment process for
            a street.
            """), 'initial_street_eco_footprint_override': OptionalTunable(description="""
            If enabled, overrides the initial value of the street eco footprint
            statistic.
            """, tunable=Tunable(description="""
                The initial value of the street eco footprint statistic.
                """, tunable_type=float, default=0))}
    ZONE_IDS_BY_STREET = None
    street_to_lot_id_to_zone_ids = {}

    @classmethod
    def _cls_repr(cls):
        return "Street: <class '{}.{}'>".format(cls.__module__, cls.__name__)

    @classmethod
    def get_lot_to_travel_to(cls):
        if cls is services.current_street():
            return
        return world.get_lot_id_from_instance_id(cls.travel_lot)

    @classmethod
    def clear_caches(cls):
        Street.street_to_lot_id_to_zone_ids.clear()
        Street.ZONE_IDS_BY_STREET = None

def get_street_instance_from_zone_id(zone_id):
    world_description_id = get_world_description_id_from_zone_id(zone_id)
    if world_description_id is None:
        return
    return Street.WORLD_DESCRIPTION_TUNING_MAP.get(world_description_id)

def get_street_instance_from_world_id(world_id):
    world_description_id = services.get_world_description_id(world_id)
    return Street.WORLD_DESCRIPTION_TUNING_MAP.get(world_description_id, None)

def get_world_description_id_from_zone_id(zone_id):
    zone_data = services.get_persistence_service().get_zone_proto_buff(zone_id)
    if zone_data is None:
        return
    return services.get_world_description_id(zone_data.world_id)

def get_world_description_id_from_street(street):
    for (world_description_id, street_instance) in Street.WORLD_DESCRIPTION_TUNING_MAP.items():
        if street_instance is street:
            return world_description_id

def get_zone_ids_from_street(street):
    if Street.ZONE_IDS_BY_STREET is None:
        Street.ZONE_IDS_BY_STREET = {}
        for zone_data in services.get_persistence_service().zone_proto_buffs_gen():
            zone_id = zone_data.zone_id
            _street = get_street_instance_from_zone_id(zone_id)
            if _street is None:
                continue
            if _street not in Street.ZONE_IDS_BY_STREET:
                Street.ZONE_IDS_BY_STREET[_street] = []
            Street.ZONE_IDS_BY_STREET[_street].append(zone_id)
    return Street.ZONE_IDS_BY_STREET.get(street, None)

def get_lot_id_to_zone_ids_dict(street):
    if street in Street.street_to_lot_id_to_zone_ids:
        return Street.street_to_lot_id_to_zone_ids[street]
    else:
        lot_id_to_zone_ids_dict = Street.street_to_lot_id_to_zone_ids[street] = {}
        zone_ids = get_zone_ids_from_street(street)
        if zone_ids is not None:
            persistence_service = services.get_persistence_service()
            for zone_id in zone_ids:
                lot_id = persistence_service.get_lot_id_from_zone_id(zone_id)
                zone_ids = lot_id_to_zone_ids_dict.get(lot_id, [])
                zone_ids.append(zone_id)
                lot_id_to_zone_ids_dict[lot_id] = zone_ids
            return lot_id_to_zone_ids_dict
        else:
            return {}

def get_vacation_zone_id(zone_id):
    street = get_street_instance_from_zone_id(zone_id)
    if street is None or street.vacation_lot is None:
        return zone_id
    lot_id = world.get_lot_id_from_instance_id(street.vacation_lot)
    if lot_id is None:
        return zone_id
    else:
        persistence_service = services.get_persistence_service()
        vacation_zone_id = persistence_service.resolve_lot_id_into_zone_id(lot_id, ignore_neighborhood_id=True)
        if vacation_zone_id is None:
            return zone_id
    return vacation_zone_id

