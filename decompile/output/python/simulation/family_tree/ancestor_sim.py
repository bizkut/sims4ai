# Decompiled with unpyc3
import sims4
import services
from filters.sim_template import SimTemplateType
from interactions.utils.tunable_icon import TunableIcon
from sims.sim_info_types import Gender
from sims4.localization import TunableLocalizedString
from sims4.tuning.instances import TunedInstanceMetaclass
from sims4.tuning.tunable import OptionalTunable, TunablePackSafeReference, TunableEnumEntry, HasTunableSingletonFactory, AutoFactoryInit, Tunable, TunableRange
from sims4.utils import classproperty

class TunablePremadeAncestorKingdomData(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'localized_title': TunableLocalizedString(description="""
            The localized title of the Ancestor in the Kingdoms
            """), 'region_name': TunableLocalizedString(description="""
            The localized region name associated with the Ancestor in the Kingdoms
            """), 'level': TunableRange(description="""
            The level of the Ancestor in the Kingdoms
            """, tunable_type=int, default=1, minimum=1, maximum=10)}

class TunablePremadeAncestor(metaclass=TunedInstanceMetaclass, manager=services.get_instance_manager(sims4.resources.Types.SIM_TEMPLATE)):
    INSTANCE_TUNABLES = {'full_name': OptionalTunable(description="""
            Full localized name of the sim: first name + last name
            """, tunable=TunableLocalizedString()), 'thumbnail': OptionalTunable(description="""
            Thumbnail of the sim that will be used in the Family Tree
            """, tunable=TunableIcon(description="""
                Thumbnail texture
                """)), 'death_trait': OptionalTunable(description="""
            Death trait that will show the death reason of the sim in the Family Tree
            """, tunable=TunablePackSafeReference(description="""
                Death trait
                """, manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',))), 'gender': TunableEnumEntry(description="""
            The gender of the Ancestor
            """, tunable_type=Gender, default=Gender.MALE), 'kingdom_data': OptionalTunable(description="""
            If enabled, the data related to the Kingdoms for this Ancestor
            """, tunable=TunablePremadeAncestorKingdomData.TunableFactory())}

    @classproperty
    def template_type(cls):
        return SimTemplateType.PREMADE_ANCESTOR

