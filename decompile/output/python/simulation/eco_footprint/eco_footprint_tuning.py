# Decompiled with unpyc3
import services
import sims4
from eco_footprint.eco_footprint_enums import EcoFootprintStateType, EcoFootprintDirection
from event_testing.resolver import StreetResolver
from interactions.utils.tunable_icon import TunableIconAllPacks
from sims4 import math
from sims4.localization import TunableLocalizedString
from sims4.tuning.geometric import TunableCurve
from sims4.tuning.tunable import TunableReference, TunableTuple, Tunable, TunableRange, TunableMapping, TunableEnumEntry, TunableColor, TunableEnumWithFilter
from sims4.tuning.tunable_base import ExportModes, GroupNames
from tag import Tag, TunableTag
from tunable_multiplier import TunableMultiplier, TestedSum
from tunable_time import TunableTimeSpan
logger = sims4.log.Logger('EcoFootprint', default_owner='bnguyen')

class EcoFootprintTunables:
    STREET_FOOTPRINT = TunableReference(description="""
        A reference to the commodity that will control the eco footprint
        state. The street footprint commodity converges toward the
        aggregate of the lot footprints. 
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True)
    LOT_FOOTPRINT = TunableReference(description="""
        A reference to the lot-level statistic. The aggregate of all lot 
        footprints on a street will determine the convergence point of
        the street's eco footprint. 
        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Commodity',), pack_safe=True)
    STREET_CONVERGENCE_UPDATE_TUNING = TunableTuple(description="""
        Tuning that determines how the street footprint convergence is
        calculated. 
        """, update_interval=TunableTimeSpan(description="""
            How often the street footprint's convergence is recalculated
            in sim hours.
            """, default_hours=1), tested_sums=TestedSum.TunableFactory(description="""
            Tested sums added to the convergence point of the street's eco
            footprint.
            
            These are added after the tested multipliers are applied to the
            convergence point. 
            """), played_lot_weight=TunableCurve(description="""
            A curve that defines the impact of a played lot on the street 
            footprint's convergence relative to unplayed lots.

            The way we define a played lot is any lot with a household
            that has been played. Unplayed lots are everything else.

            The input to the curve is the percentage of played lots on the
            street. The output should be a value between 0 and 1 that 
            weights the relative impact of played lots.
            """), convergence_rate_tuning=TunableMapping(description="""
            Mapping that maps the convergence direction to modifiers to apply
            to the rate of convergence when converging in that direction.
            """, key_type=TunableEnumEntry(description="""
                An EcoFootprintDirection.
                """, tunable_type=EcoFootprintDirection, default=EcoFootprintDirection.AT_CONVERGENCE, invalid_enums=(EcoFootprintDirection.AT_CONVERGENCE,)), value_type=TunableTuple(description="""
                Tuple for modifiers to apply.
                """, per_lot_modifiers=TunableMultiplier.TunableFactory(description="""
                    Tested multipliers applied on a per lot basis to the
                    convergence rate of the street's
                    eco footprint.  Picked Zone ID will be the zone_id of the
                    zone in question.
                    """)), minlength=2))
    ECO_FOOTPRINT_STATE_DATA = TunableTuple(description="""
        Tuning that defines the different Eco Footprint States,
        their effects, and the thresholds on the lot/street footprint
        statistics that determine when a street or lot is considered green,
        neutral, or industrial.
        """, eco_footprint_states=TunableMapping(description="""
            A mapping from EcoFootprintStateType to EcoFootprintState.
            """, key_type=TunableEnumEntry(description="""
                An EcoFootprintStateType.
                """, tunable_type=EcoFootprintStateType, default=EcoFootprintStateType.NEUTRAL), value_type=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('EcoFootprintState',), pack_safe=True), key_name='Eco Footprint State Type', value_name='Eco Footprint State'), green_threshold=Tunable(description="""
            The number at or below which a street or lot is considered
            green.
            """, tunable_type=int, default=-400), industrial_threshold=Tunable(description="""
            The number at or above which a street or lot is considered
            industrial.
            """, tunable_type=int, default=400), additional_footprint_change_on_state_change=TunableRange(description="""
            A value that is multiplied by the direction of the street 
            footprint's convergence and added to the street footprint
            whenever the state changes. The purpose of this value is to
            prevent rapid flickering between states when the street eco 
            footprint value is borderline by nudging the eco footprint further
            in its current direction.
            """, tunable_type=float, default=0, minimum=0, maximum=None))
    ECO_FOOTPRINT_UI_TUNABLES = TunableMapping(description="""
        Mapping of ECO_FOOTPRINT state to UI tunables.
        """, key_type=TunableEnumEntry(tunable_type=EcoFootprintStateType, default=EcoFootprintStateType.NEUTRAL), value_type=TunableTuple(street_descriptor_tuning=TunableTuple(description="""
                Tunables associated with eco footprint street descriptors.  Street Descriptors are displayed on the map
                when mousing over a street in the eco footprint toggle mode.
                """, name_text_color=TunableColor.TunableColorRGBA(description="""
                    Street descriptor name text color for this eco footprint state.
                    """), description_text=TunableLocalizedString(description="""
                    Street descriptor description text for this eco footprint state.  
                    """), description_text_color=TunableColor.TunableColorRGBA(description="""
                    Street descriptor description text color for this eco footprint state.
                    """), background_color=TunableColor.TunableColorRGBA(description="""
                    Street descriptor background color for this eco footprint state.
                    """), export_class_name='StreetDescriptorTuningTuple'), HUD_tooltip_description_text=TunableLocalizedString(description="""
                Tooltip description text for the eco footprint tooltip for this eco footprint state.  This tooltip is
                displayed when mousing over the TimeControls widget in live mode.
                """), street_highlight_color=TunableColor.TunableColorRGBA(description="""
                Street highlight color displayed in the eco footprint toggle mode on the map for this eco footprint state.
                """), icon=TunableIconAllPacks(description="""
                Icon associated with this eco footprint state.
                """, allow_none=False), name_text=TunableLocalizedString(description="""
                Name text for this eco footprint state.
                """), export_class_name='EcoFootprintStateTuningTuple'), tuning_group=GroupNames.UI, tuple_name='EcoFootprintUITuningMapping', export_modes=ExportModes.ClientBinary)
    SUN_RAY_TAG = TunableEnumWithFilter(description="""
        Tag that is used for sun ray object.
        """, tunable_type=Tag, filter_prefixes=['Func'], default=Tag.INVALID, pack_safe=True)

    @classmethod
    def _get_value_of_tested_sums(cls, street_resolver):
        return cls.STREET_CONVERGENCE_UPDATE_TUNING.tested_sums.get_modified_value(street_resolver)

    @classmethod
    def get_modified_convergence_value(cls, street_footprint_stat, unmodified_convergence_value, street):
        street_resolver = StreetResolver(street)
        modified_convergence_value = unmodified_convergence_value + EcoFootprintTunables._get_value_of_tested_sums(street_resolver)
        modified_convergence_value = math.clamp(street_footprint_stat.min_value, modified_convergence_value, street_footprint_stat.max_value)
        return modified_convergence_value

    @classmethod
    def get_state_of_type(cls, eco_footprint_state_type):
        return cls.ECO_FOOTPRINT_STATE_DATA.eco_footprint_states.get(eco_footprint_state_type, None)

    @classmethod
    def eco_footprint_value_to_state(cls, value):
        if value <= cls.ECO_FOOTPRINT_STATE_DATA.green_threshold:
            return EcoFootprintStateType.GREEN
        if value >= cls.ECO_FOOTPRINT_STATE_DATA.industrial_threshold:
            return EcoFootprintStateType.INDUSTRIAL
        else:
            return EcoFootprintStateType.NEUTRAL

