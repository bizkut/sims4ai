# Decompiled with unpyc3
from filters.sim_template import TunableSimTemplate, SimTemplateType
from sims.occult.occult_enums import OccultType
from sims.pregnancy.pregnancy_enums import PregnancyOrigin
from sims4.localization import TunableLocalizedString
from sims4.tuning.tunable import TunableFactory, TunableResourceKey, OptionalTunable, TunablePackSafeReference, TunableReference, Tunable, TunableTuple, TunableList, TunableEnumEntry, TunablePercent, TunableLotDescription, TunableVariant
from sims4.tuning.tunable_base import ExportModes
from sims4.utils import classproperty
from singletons import UNSET
import services
import sims.sim_spawner
import sims4.log
import sims4.resources
from world.premade_sim_client_fixups import KingdomSimClientFixup
logger = sims4.log.Logger('PremadeSimTemplate', default_owner='tingyul')

class PremadeSimCreator(TunableFactory):

    @staticmethod
    def factory(*, first_name, last_name, breed_name, resource_key):
        first_name_key = first_name.hash
        last_name_key = last_name.hash if last_name else UNSET
        breed_name_key = breed_name.hash if breed_name is not None else 0
        return sims.sim_spawner.SimCreator(first_name_key=first_name_key, last_name_key=last_name_key, breed_name_key=breed_name_key, resource_key=resource_key, load_from_sim_info=True)

    FACTORY_TYPE = factory

    def __init__(self, **kwargs):
        super().__init__(first_name=TunableLocalizedString(description="""
                The Sim's first name.
                """), last_name=OptionalTunable(description="""
                The Sim's last name.
                """, tunable=TunableLocalizedString(), enabled_by_default=True, enabled_name='specify_last_name', disabled_name='no_last_name', disabled_value=UNSET), breed_name=OptionalTunable(description="""
                The Sim's breed name.
                """, tunable=TunableLocalizedString(), enabled_name='specify_breed_name', disabled_name='no_breed_name'), resource_key=TunableResourceKey(description="""
                The SimInfo file to use.
                """, default=None, resource_types=(sims4.resources.Types.SIMINFO,)), **kwargs)

class PremadeSimTemplate(TunableSimTemplate):
    INSTANCE_TUNABLES = {'_sim_creation_info': PremadeSimCreator(description="""
            Sim creation info for the premade Sim.
            """), 'clan_info': OptionalTunable(description="""
            If enabled, the premade Sim will be assigned to a clan.
            """, tunable=TunableTuple(clan=TunableReference(description="""
                    The clan this premade Sim should be assigned to.
                    """, manager=services.get_instance_manager(sims4.resources.Types.CLAN)), leader=Tunable(description="""
                    If enabled, this premade Sim will be assigned as the leader of the specified clan.
                    """, tunable_type=bool, default=False))), 'clubs': TunableList(description="""
            Clubs this premade Sim is part of.
            """, tunable=TunableTuple(seed=TunableReference(description="""
                    The club seed for the premade Sim to be in.
                    """, manager=services.get_instance_manager(sims4.resources.Types.CLUB_SEED)), leader=Tunable(description="""
                    If enabled, this Sim will be the leader of the club.
                    """, tunable_type=bool, default=False))), 'career_level': OptionalTunable(description="""
            If specified, the premade Sim will be in the career at this career
            level.
            """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.CAREER_LEVEL))), 'career_lot': OptionalTunable(description="""
            If specified and Sim is initialized with a career, the premade Sim's career location will be initially set 
            to the zone associated with the provided premade lot description.
            """, tunable=TunableLotDescription(description="""
                The lot to be initially associated with the Sim's career
                """)), 'dynasty': OptionalTunable(description="""
            Dynasty of the sim.
            """, tunable=TunableTuple(seed=TunablePackSafeReference(description="""
                    The dynasty seed for the premade Sim to be in.
                    """, manager=services.get_instance_manager(sims4.resources.Types.DYNASTY_SEED)), is_head=Tunable(description="""
                    If enabled, this Sim will be the head of the dynasty.
                    """, tunable_type=bool, default=False), is_heir=Tunable(description="""
                    If enabled, this Sim will be the heir of the dynasty.
                    """, tunable_type=bool, default=False), is_black_sheep=Tunable(description="""
                    If enabled, this Sim will be a black sheep in the dynasty.
                    """, tunable_type=bool, default=False))), 'pregnancy': OptionalTunable(description="""
            Whether or not the sim will be pregnant.
            """, tunable=TunableTuple(other_parent=TunableReference(description="""
                    The other sim whose traits will be passed on to the offspring.
                    """, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE), class_restrictions='PremadeSimTemplate'), origin=TunableEnumEntry(description="""
                    Define the origin of this pregnancy. This value is used to determine
                    some of the random elements at birth.
                    """, tunable_type=PregnancyOrigin, default=PregnancyOrigin.DEFAULT), progress=TunablePercent(description="""
                    Progress into the pregnancy, where 0% is recently conceived
                    to 100% where labor can happen at any second.
                    """, default=25))), 'occult': OptionalTunable(description="""
            Whether or not the Sim will have an occult.
            """, tunable=TunableTuple(occult_type=TunableEnumEntry(description="""
                    The occult type this sim info represents. You do not need to tune
                    the occult traits on the Sim Template. The traits will be added as
                    a result of this tuning being set.
                    """, tunable_type=OccultType, default=OccultType.HUMAN, invalid_enums=(OccultType.HUMAN,)), occult_sim_info=TunableResourceKey(description="""
                    The SimInfo file to use for the occult form of this Sim. It
                    is assumed that the sim info provided with the Sim Creation
                    Info is the base/non-occult form.
                    """, default=None, resource_types=(sims4.resources.Types.SIMINFO,)))), 'primary_aspiration': OptionalTunable(description="""
            Specify the Sims primary aspiration.
            """, tunable=TunablePackSafeReference(description="""
                The track to give the sim.
                """, manager=services.get_instance_manager(sims4.resources.Types.ASPIRATION_TRACK))), 'packed_pronouns': OptionalTunable(description="""
            The Sim's customized pronouns.  Comma delimited string of:
            subjective
            objective
            possessive dependent
            possessive independent
            reflexive
            
            e.g. 'He,him,his,his,himself'
            """, tunable=TunableLocalizedString()), 'small_business_seed': OptionalTunable(tunable=TunablePackSafeReference(manager=services.get_instance_manager(sims4.resources.Types.SMALL_BUSINESS_SEED))), 'client_fixups': TunableList(description="""
            A list of client fixups that will be applied to the SimInfo
            """, tunable=TunableVariant(kingdom_sim_client_fixup=KingdomSimClientFixup.TunableFactory()), export_modes=ExportModes.ClientBinary)}
    household_template = None

    @classproperty
    def template_type(cls):
        return SimTemplateType.PREMADE_SIM

    @classmethod
    def _get_sim_info_creation_data(cls):
        return cls._get_sim_info_resource_data(cls._sim_creation_info.resource_key)

    @classmethod
    def add_template_data_to_sim(cls, sim_info, sim_creator=None):
        super().add_template_data_to_sim(sim_info, sim_creator=sim_creator)
        sim_info.premade_sim_fixup_completed = False
        sim_info.sim_template_id = cls.guid64

