# Decompiled with unpyc3
from __future__ import annotations
from business.business_enums import BusinessType
from objects import ALL_HIDDEN_REASONS
from objects.components import types
from sims.secrets.sim_secret_enums import SecretCostType
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from sims.sim_info import SimInfo
    from event_testing.resolver import Resolver
import build_buy
import collections
import date_and_time
import itertools
import math
import operator
import random
from bucks.bucks_enums import BucksType
from bucks.bucks_utils import BucksUtils
from careers.career_enums import GigResult
from objects.components.types import OBJECT_MARKETPLACE_COMPONENT, OBJECT_FASHION_MARKETPLACE_COMPONENT
from protocolbuffers.Localization_pb2 import LocalizedStringToken
from civic_policies.street_civic_policy_tuning import StreetCivicPolicySelectorMixin
from global_policies.global_policy_enums import GlobalPolicyTokenType
from interactions import ParticipantType, ParticipantTypeHousehold, ParticipantTypeSingle, ParticipantTypeSingleSim, ParticipantTypeObject, ParticipantTypeZoneId
from objects.game_object_properties import GameObjectProperty
from sims4.localization import TunableLocalizedString, TunableLocalizedStringFactory, LocalizationHelperTuning, _create_localized_string
from sims4.resources import Types
from sims4.tuning.tunable import AutoFactoryInit, HasTunableSingletonFactory, TunableList, TunableVariant, TunableTuple, TunableEnumEntry, TunableReference, OptionalTunable, Tunable
from tunable_utils.tunable_object_generator import TunableObjectGeneratorVariant
import services
import sims4
import sims4.log
logger = sims4.log.Logger('LocalizationTokens', default_owner='nabaker')

class _TunableObjectLocalizationTokenFormatterSingle(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'mismatch_name': OptionalTunable(description="""
            If enabled, this is the object name to use when using a multi-
            object participant yielding definitions with different names.
            """, tunable=TunableLocalizedString(allow_catalog_name=True))}

    def __call__(self, objs):
        if self.mismatch_name is not None and not (objs and all(obj.definition is objs[0].definition for obj in objs)):
            mismatch_name = self.mismatch_name

            class _MismatchDefinition:

                def populate_localization_token(self, token):
                    token.type = LocalizedStringToken.OBJECT
                    token.catalog_name_key = mismatch_name.hash

            return _MismatchDefinition()
        elif objs:
            return objs[0]

class _TunableObjectLocalizationTokenFormatterBulletList(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'bullet_text': TunableLocalizedStringFactory(description="""
            The text for the bullet entry. The string is provided the
            following tokens, in this order:
             0 An object representitive of the group
             1 The number of objects in the group
            """)}

    def __call__(self, objs):
        key_fn = operator.attrgetter('definition')
        return LocalizationHelperTuning.get_bulleted_list(None, *tuple(self.bullet_text(definition, len(tuple(group))) for (definition, group) in itertools.groupby(sorted(objs, key=key_fn), key=key_fn)))

class TunableObjectLocalizationTokenFormatterVariant(TunableVariant):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, single=_TunableObjectLocalizationTokenFormatterSingle.TunableFactory(), bullet_list=_TunableObjectLocalizationTokenFormatterBulletList.TunableFactory(), default='single', **kwargs)

class _SpecialParticipantTokenVariant(TunableVariant):

    class _FromHouseholdParticipant(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
                Participant that resolves to a household.
                """, tunable_type=ParticipantTypeHousehold, default=ParticipantTypeHousehold.TargetHousehold), 'attribute': TunableVariant(description="""
                Which string we are interested in.
                """, default='name', locked_args={'name': 'name', 'description': 'description'})}

        def get_string(self, resolver:'Resolver') -> 'str':
            participants = resolver.get_participants(self.participant)
            if not participants:
                logger.error('No participant {} in From Participant Special token using Household variant.', self.participant)
                return ''
            return getattr(participants[0], self.attribute)

    class _FromZone(HasTunableSingletonFactory, AutoFactoryInit):
        FACTORY_TUNABLES = {'participant': TunableEnumEntry(description="""
                Participant that resolves to zone id of a multi unit business.
                """, tunable_type=ParticipantTypeZoneId, default=ParticipantTypeZoneId.PickedZoneId, invalid_enums=(ParticipantTypeZoneId.AllUnitZoneIds,)), 'attribute': TunableVariant(description="""
                Which string we are interested in.
                """, default='zone_name', locked_args={'zone_name': (False, 'name'), 'zone_description': (False, 'description'), 'occupant_household_name': (True, 'name'), 'occupant_household_description': (True, 'description')})}

        def get_string(self, resolver:'Resolver') -> 'str':
            participants = resolver.get_participants(self.participant)
            if not participants:
                logger.error('No participant {} in From Participant Special token using Zone variant.', self.participant)
                return ''
            zone_data = services.get_persistence_service().get_zone_proto_buff(participants[0])
            if zone_data is None:
                logger.error('Unable to find zone data for ID:{} from participant {} in From Participant Special token using Zone variant.', participants[0], self.participant)
                return ''
            if self.attribute[0]:
                household = services.household_manager().get(zone_data.household_id)
                if not household:
                    logger.error('Unexpected lack of occupant household ID: {} from participant {} in From Participant Special token using Zone variant.', zone_data.household_id, self.participant)
                    return ''
                return getattr(household, self.attribute[1])
            return getattr(zone_data, self.attribute[1])

    __slots__ = ()

    def __init__(self, **kwargs):
        super().__init__(zone=_SpecialParticipantTokenVariant._FromZone.TunableFactory(), household=_SpecialParticipantTokenVariant._FromHouseholdParticipant.TunableFactory(), default='household', **kwargs)

class TunableLocalizationStreetSelector(StreetCivicPolicySelectorMixin):

    def get_street_provider(self):
        if self.street is None or hasattr(self.street, 'civic_policy'):
            kwargs = dict()
        else:
            kwargs = self.street.get_expected_args()
            if 'subjects' in kwargs:
                kwargs['subjects'] = (services.active_sim_info(),)
            if 'picked_zone_ids' in kwargs:
                kwargs['picked_zone_ids'] = (services.current_zone_id(),)
        return self._get_civic_policy_provider(**kwargs)

class LocalizationTokens(HasTunableSingletonFactory, AutoFactoryInit):
    TOKEN_PARTICIPANT = 0
    TOKEN_MONEY = 1
    TOKEN_STATISTIC = 2
    TOKEN_OBJECT_PROPERTY = 3
    TOKEN_INTERACTION_COST = 4
    TOKEN_DEFINITION = 5
    TOKEN_CAREER_DATA = 6
    TOKEN_ASSOCIATED_CLUB = 7
    TOKEN_GAME_COMPONENT = 8
    TOKEN_SICKNESS = 9
    TOKEN_PARTICIPANT_COUNT = 10
    TOKEN_INTERACTION_PAYOUT = 11
    TOKEN_HOLIDAY = 12
    TOKEN_CURRENT_TRENDS = 13
    TOKEN_LIFESTYLE_BRAND = 14
    TOKEN_GLOBAL_POLICY = 15
    TOKEN_PICKED_PART = 16
    TOKEN_SCHOLARSHIP_LETTER = 17
    TOKEN_BUCK = 18
    TOKEN_CIVIC_POLICY = 19
    TOKEN_STREET = 20
    TOKEN_VENUE = 21
    TOKEN_OBJECT_MARKETPLACE = 22
    TOKEN_GIG_HISTORY = 23
    TOKEN_OBJECT_STATE_VALUE = 24
    TOKEN_ANIMAL_HOME = 25
    TOKEN_OBJECT_FASHION_MARKETPLACE = 26
    TOKEN_BUFF_DURATION_REMAINING = 27
    TOKEN_PARTICIPANT_SPECIAL = 28
    TOKEN_SMALL_BUSINESS = 29
    TOKEN_LUCK = 30
    TOKEN_CUSTOM_SCHEDULE_ASSIGNMENT = 31
    TOKEN_STATISTIC_RANK = 32
    TOKEN_SCANDAL_SECRET_DATA = 33
    TOKEN_DYNASTY = 34
    TOKEN_CAREER_DATA_CURRENT_LEVEL_NAME = 1
    TOKEN_CAREER_DATA_CURRENT_LEVEL_SALARY = 2
    TOKEN_CAREER_DATA_NEXT_LEVEL_NAME = 3
    TOKEN_CAREER_DATA_NEXT_LEVEL_SALARY = 4
    TOKEN_CAREER_DATA_PREVIOUS_LEVEL_NAME = 5
    TOKEN_CAREER_DATA_PREVIOUS_LEVEL_SALARY = 6
    TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE = 1
    TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE_SIM = 2
    TOKEN_SCHOLARSHIP_LETTER_APPLICANT_NAME = 1
    TOKEN_SCHOLARSHIP_LETTER_DATA_AMOUNT = 2
    TOKEN_SCHOLARSHIP_LETTER_DATA_NAME = 3
    TOKEN_SCHOLARSHIP_LETTER_DATA_DESCRIPTION = 4
    TOKEN_CIVIC_POLICY_VOTING_START_TIME = 1
    TOKEN_CIVIC_POLICY_VOTING_END_TIME = 2
    TOKEN_STREET_POLICY_NAME_UP_FOR_REPEAL = 1
    TOKEN_STREET_POLICY_NAME_BALLOTED_RANDOM_LOSING = 2
    TOKEN_STREET_POLICY_NAME_BALLOTED_WINNING = 3
    TOKEN_VENUE_ACTIVE_VENUE_NAME = 1
    TOKEN_VENUE_SOURCE_VENUE_NAME = 2
    TOKEN_OBJECT_MARKETPLACE_EXPIRATION_TIME = 1
    TOKEN_OBJECT_MARKETPLACE_SALE_PRICE = 2
    TOKEN_OBJECT_MARKETPLACE_BUYER_NAME = 3
    TOKEN_OBJECT_FASHION_MARKETPLACE_EXPIRATION_TIME = 1
    TOKEN_OBJECT_FASHION_MARKETPLACE_SALE_PRICE = 2
    TOKEN_OBJECT_FASHION_MARKETPLACE_BUYER_NAME = 3
    TOKEN_OBJECT_FASHION_MARKETPLACE_SUGGESTED_SALE_PRICE = 4
    TOKEN_GIG_HISTORY_CUSTOMER_NAME = 1
    TOKEN_GIG_HISTORY_PROJECT_TITLE = 2
    TOKEN_ANIMAL_HOME_CURRENT_OCCUPANCY = 1
    TOKEN_ANIMAL_HOME_MAX_CAPACITY = 2
    TOKEN_SCANDAL_SECRET_DATA_COST = 1
    TOKEN_SCANDAL_SECRET_DATA_NAME = 2
    TOKEN_SCANDAL_SECRET_DATA_DESCRIPTION = 3
    TOKEN_SCANDAL_SECRET_DATA_CREATE_WARNING = 4
    _DatalessToken = collections.namedtuple('_DatalessToken', 'token_type')
    FACTORY_TUNABLES = {'tokens': TunableList(description="""
            A list of tokens that will be returned by this factory. Any string
            that uses this token will have token '0' be set to the first
            element, '1' to the second element, and so on. Do not let the list
            inheritance values confuse you; regardless of what the list element
            index is, the first element will always be 0, the second element 1,
            and so on.
            """, tunable=TunableVariant(description="""
                Define what the token at the specified index is.
                """, participant_type=TunableTuple(description="""
                    The token is a Sim or object participant from the
                    interaction.
                    """, locked_args={'token_type': TOKEN_PARTICIPANT}, objects=TunableObjectGeneratorVariant(participant_default=ParticipantType.Actor), formatter=TunableObjectLocalizationTokenFormatterVariant(description="""
                        Define the format for this token.
                        """)), participant_type_special=TunableTuple(description="""
                    The token is a specified string grabbed from a supported participant type that 
                    requires special handling. Currently supported are:
                    I. Participants that resolve into households
                        1. Household Name
                        2. Household Description
                    2. Participants that resolve into zone ids
                        1. Lot Name
                        2. Lot Description
                        3. Name of household that lives there
                        4. Description of household that lives there.
                    """, locked_args={'token_type': TOKEN_PARTICIPANT_SPECIAL}, participant_type=_SpecialParticipantTokenVariant()), participant_count=TunableTuple(description="""
                    The number of participants of the specified type.
                    """, locked_args={'token_type': TOKEN_PARTICIPANT_COUNT}, objects=TunableObjectGeneratorVariant(participant_default=ParticipantType.ObjectChildren)), definition=TunableTuple(description="""
                    A catalog definition to use as a token. This is useful if
                    you want to properly localize an object's name or
                    description.
                    """, locked_args={'token_type': TOKEN_DEFINITION}, definition=TunableReference(manager=services.definition_manager())), money_amount=TunableTuple(description="""
                    The token is a number representing the amount of Simoleons
                    that were awarded in loot to the specified participant.
                    """, locked_args={'token_type': TOKEN_MONEY}, participant=TunableEnumEntry(description="""
                        The participant for whom we fetch the earned amount of
                        money.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor)), buck_amount=TunableTuple(description="""
                    The token is a number repesenting the amount of the 
                    specified buck type the specified participant has.
                    """, locked_args={'token_type': TOKEN_BUCK}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch the specified
                        statistic's value.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), bucks_type=TunableEnumEntry(tunable_type=BucksType, default=BucksType.INVALID, invalid_enums=BucksType.INVALID)), statistic_value=TunableTuple(description="""
                    The token is a number representing the value of a specific
                    statistic from the selected participant.
                    """, locked_args={'token_type': TOKEN_STATISTIC}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch the specified
                        statistic's value.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), statistic=TunableReference(description="""
                        The statistic's whose value we want to fetch.
                        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC)), clamp_value_to_floor=Tunable(bool, default=False, description="""
                        If True, the value will be clamped to its floor.
                        """), use_statistic_name=Tunable(bool, default=False, description="""
                        If True, the value will be the name of the statistic.
                        """)), statistic_rank_name=TunableTuple(description="""
                    The token is a name of the current statistic rank.
                    """, locked_args={'token_type': TOKEN_STATISTIC_RANK}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch the specified
                        statistic's rank.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), statistic=TunableReference(description="""
                        The statistic's whose rank we want to fetch.
                        """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC))), object_property=TunableTuple(description="""
                    The token is a property of a game object.  This could be 
                    catalog properties like its price or its rarity which is a 
                    property given by a component.
                    """, locked_args={'token_type': TOKEN_OBJECT_PROPERTY}, obj_property=TunableEnumEntry(description="""
                        The property of the object that we will request.
                        """, tunable_type=GameObjectProperty, default=GameObjectProperty.CATALOG_PRICE)), career_data=TunableTuple(description="""
                    The token is a localized string, number, or Sim,
                    representing the specified career data for the specified
                    participant.
                    """, locked_args={'token_type': TOKEN_CAREER_DATA}, participant=TunableEnumEntry(description="""
                        The participant's whose career data we care about.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), career_type=TunableReference(description="""
                        The career we care about.
                        """, manager=services.get_instance_manager(Types.CAREER)), career_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'current_level_name': TOKEN_CAREER_DATA_CURRENT_LEVEL_NAME, 'current_level_salary': TOKEN_CAREER_DATA_CURRENT_LEVEL_SALARY, 'next_level_name': TOKEN_CAREER_DATA_NEXT_LEVEL_NAME, 'next_level_salary': TOKEN_CAREER_DATA_NEXT_LEVEL_SALARY, 'previous_level_name': TOKEN_CAREER_DATA_PREVIOUS_LEVEL_NAME, 'previous_level_salary': TOKEN_CAREER_DATA_PREVIOUS_LEVEL_SALARY}, default='current_level_name')), associated_club=TunableTuple(description="""
                    The token is a stored \"associated_club\" on this
                    interaction. Only works with ClubMixerInteractions or
                    ClubSuperInteractions.
                    """, locked_args={'token_type': TOKEN_ASSOCIATED_CLUB}), game_component_data=TunableTuple(description="""
                    The token is a localized number or Sim representing 
                    the specified game component data from game component.
                    """, locked_args={'token_type': TOKEN_GAME_COMPONENT}, participant=TunableEnumEntry(description="""
                        The participant's from whom the game component data 
                        we want to fetch.
                        """, tunable_type=ParticipantType, default=ParticipantType.Object), game_component_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'high_score': TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE, 'high_score_sim': TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE_SIM}, default='high_score')), scandal_secret_data=TunableTuple(description="""
                    The token is data from a specified secret or scandal.
                    """, locked_args={'token_type': TOKEN_SCANDAL_SECRET_DATA}, scandal_secret_type=OptionalTunable(description="""
                        If set, it will take the secret type selected to display the data.
                        """, tunable=TunableReference(description="""
                            The scandal secret from which data is displayed.
                            """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('SimSecret',), pack_safe=True)), participant_type=OptionalTunable(description="""
                        If set it will take the selected participant type to retrieve the secret data.
                        """, tunable=TunableEnumEntry(description="""
                            The participant's from whom the game component data 
                            we want to fetch.
                            """, tunable_type=ParticipantType, default=ParticipantType.PickedSecret)), cost_type=OptionalTunable(description="""
                        If this is set and the scandal_secret_data is set to 'secret_cost' it will take the cost type
                        and return the value. 
                        """, tunable=TunableEnumEntry(description="""
                            The participant's from whom the game component data 
                            we want to fetch.
                            """, tunable_type=SecretCostType, default=SecretCostType.INVALID, invalid_enums=(SecretCostType.INVALID,))), scandal_secret_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'secret_cost': TOKEN_SCANDAL_SECRET_DATA_COST, 'secret_name': TOKEN_SCANDAL_SECRET_DATA_NAME, 'secret_description': TOKEN_SCANDAL_SECRET_DATA_DESCRIPTION, 'create_warning': TOKEN_SCANDAL_SECRET_DATA_CREATE_WARNING}, default='secret_cost')), scholarship_letter_component_data=TunableTuple(description="""
                    The token can be used to get strings representing scholarship
                    information from the scholarship letter component of an object.
                    """, locked_args={'token_type': TOKEN_SCHOLARSHIP_LETTER}, participant=TunableEnumEntry(description="""
                        The participant from whom to get the scholarship letter
                        component data.
                        """, tunable_type=ParticipantTypeObject, default=ParticipantTypeObject.Object), scholarship_letter_component_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'applicant_name': TOKEN_SCHOLARSHIP_LETTER_APPLICANT_NAME, 'scholarship_amount': TOKEN_SCHOLARSHIP_LETTER_DATA_AMOUNT, 'scholarship_name': TOKEN_SCHOLARSHIP_LETTER_DATA_NAME, 'scholarship_description': TOKEN_SCHOLARSHIP_LETTER_DATA_DESCRIPTION}, default='applicant_name')), sickness=TunableTuple(description="""
                    The token is the name of the sickness on the specified Sim.
                    """, locked_args={'token_type': TOKEN_SICKNESS}, participant=TunableEnumEntry(description="""
                        The participant who is sick.
                        """, tunable_type=ParticipantType, default=ParticipantType.TargetSim)), small_business=TunableTuple(description="""
                    The token is the name of the small business owned by specified Sim.
                    """, locked_args={'token_type': TOKEN_SMALL_BUSINESS}, participant=TunableEnumEntry(description="""
                        The participant who has small business.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor)), dynasty=TunableTuple(description="""
                    The token is the name of the dynasty in which sim has joined/founded.
                    """, locked_args={'token_type': TOKEN_DYNASTY}, participant=TunableEnumEntry(description="""
                        The participant who is in a dynasty.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor)), lifestyle_brand=TunableTuple(description="""
                    The token used to display the name of a Lifestyle Brand 
                    owned by a Sim.
                    """, locked_args={'token_type': TOKEN_LIFESTYLE_BRAND}, participant=TunableEnumEntry(description="""
                        The participant who owns the lifestyle brand.
                        """, tunable_type=ParticipantTypeSingle, default=ParticipantType.TargetSim)), global_policy=TunableTuple(description="""
                    The token used to display data from the tuned global policy.
                    """, locked_args={'token_type': TOKEN_GLOBAL_POLICY}, global_policy=TunableReference(description="""
                        The global policy from which data is displayed.
                        """, manager=services.get_instance_manager(sims4.resources.Types.SNIPPET), class_restrictions=('GlobalPolicy',)), token_property=TunableEnumEntry(description="""
                        Which property from the Global Policy Token to use. NAME
                        will use the policy's display name, PROGRESS will use
                        the progress made over the max progress value. 
                        """, tunable_type=GlobalPolicyTokenType, default=GlobalPolicyTokenType.NAME)), object_marketplace=TunableTuple(description="""
                    Tokens for the object marketplace component and marketplace
                    system.
                    """, locked_args={'token_type': TOKEN_OBJECT_MARKETPLACE}, object_marketplace_data=TunableVariant(description="""
                        Please select what value you would like to use.
                        """, locked_args={'expiration_time': TOKEN_OBJECT_MARKETPLACE_EXPIRATION_TIME, 'sale_price': TOKEN_OBJECT_MARKETPLACE_SALE_PRICE, 'buyer_name': TOKEN_OBJECT_MARKETPLACE_BUYER_NAME}, default='expiration_time')), object_fashion_marketplace=TunableTuple(description="""
                    Tokens for the object fashion marketplace component and 
                    fashion marketplace system.
                    """, locked_args={'token_type': TOKEN_OBJECT_FASHION_MARKETPLACE}, object_fashion_marketplace_data=TunableVariant(description="""
                        Please select what value you would like to use.
                        """, locked_args={'expiration_time': TOKEN_OBJECT_FASHION_MARKETPLACE_EXPIRATION_TIME, 'sale_price': TOKEN_OBJECT_FASHION_MARKETPLACE_SALE_PRICE, 'buyer_name': TOKEN_OBJECT_FASHION_MARKETPLACE_BUYER_NAME, 'suggested_sale_price': TOKEN_OBJECT_FASHION_MARKETPLACE_SUGGESTED_SALE_PRICE}, default='expiration_time')), buff_duration_remaining=TunableTuple(description="""
                    Tokens for the remaining duration of a buff
                    """, locked_args={'token_type': TOKEN_BUFF_DURATION_REMAINING}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch the specified
                        buff duration.
                        """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.Actor), buff=TunableReference(description="""
                        The buff whose duration we want to fetch.
                        """, manager=services.get_instance_manager(sims4.resources.Types.BUFF))), picked_part=TunableTuple(description="""
                    The token used to display the name of a picked part.
                    """, locked_args={'token_type': TOKEN_PICKED_PART}), civic_policy=TunableTuple(description="""
                    Tokens for the Civic Policy system.
                    """, locked_args={'token_type': TOKEN_CIVIC_POLICY}, civic_policy_data=TunableVariant(description="""
                        The specific value to display.
                        """, locked_args={'voting_start_time': TOKEN_CIVIC_POLICY_VOTING_START_TIME, 'voting_end_time': TOKEN_CIVIC_POLICY_VOTING_END_TIME}, default='voting_start_time')), street=TunableTuple(description="""
                    """, locked_args={'token_type': TOKEN_STREET}, street=TunableLocalizationStreetSelector.TunableFactory(), street_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'policy_up_for_repeal': TOKEN_STREET_POLICY_NAME_UP_FOR_REPEAL, 'random_losing_balloted_policy': TOKEN_STREET_POLICY_NAME_BALLOTED_RANDOM_LOSING, 'winning_balloted_policy': TOKEN_STREET_POLICY_NAME_BALLOTED_WINNING}, default='policy_up_for_repeal')), venue=TunableTuple(description="""
                    """, locked_args={'token_type': TOKEN_VENUE}, venue_data=TunableVariant(description="""
                        """, locked_args={'active_venue': TOKEN_VENUE_ACTIVE_VENUE_NAME, 'source_venue': TOKEN_VENUE_SOURCE_VENUE_NAME}, default='active_venue')), gig_history=TunableTuple(description="""
                    The token used to display data from gig history.
                    """, locked_args={'token_type': TOKEN_GIG_HISTORY}, participant=TunableEnumEntry(description="""
                        The participant whose gig history we will search.
                        """, tunable_type=ParticipantType, default=ParticipantType.Actor), customer_participant=OptionalTunable(description="""
                        If enabled, this is the participant representing the customer in gig history.
                        If disabled, falls back to searching for any valid gig in history.
                        """, tunable=TunableEnumEntry(description="""
                            TargetSim searches for provided customer sim. Lot will search for the current lot.
                            """, tunable_type=ParticipantType, default=ParticipantType.TargetSim)), min_gig_result=TunableEnumEntry(description="""
                        The worst acceptable gig result to find.
                        """, tunable_type=GigResult, default=GigResult.CRITICAL_FAILURE), max_gig_result=TunableEnumEntry(description="""
                        The worst acceptable gig result to find.
                        """, tunable_type=GigResult, default=GigResult.GREAT_SUCCESS), gig_history_data=TunableVariant(description="""
                        The piece of data to fetch.
                        """, locked_args={'gig_customer_name': TOKEN_GIG_HISTORY_CUSTOMER_NAME, 'gig_project_title': TOKEN_GIG_HISTORY_PROJECT_TITLE}, default='gig_customer_name')), object_state_value=TunableTuple(description="""
                    The token is a string representing the value of a specific
                    state from the selected participant.
                    """, locked_args={'token_type': TOKEN_OBJECT_STATE_VALUE}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch the specified
                        state's value.
                        """, tunable_type=ParticipantType, default=ParticipantType.Object), state=TunableReference(description="""
                        The state's whose value we want to fetch.
                        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions='ObjectState')), animal_home=TunableTuple(description="""
                    Tokens for the animal home.
                    """, locked_args={'token_type': TOKEN_ANIMAL_HOME}, participant=TunableEnumEntry(description="""
                        The participant from whom we will fetch specified data.
                        This is expected to resolve to an Animal Home.
                        """, tunable_type=ParticipantTypeSingle, default=ParticipantType.Object), animal_home_data=TunableVariant(description="""
                        Data you'd like to fetch about the animal home.
                        """, locked_args={'current_occupancy': TOKEN_ANIMAL_HOME_CURRENT_OCCUPANCY, 'max_capacity': TOKEN_ANIMAL_HOME_MAX_CAPACITY}, default='max_capacity')), luck=TunableTuple(description="""
                    Token for a sim's Luck level.
                    """, locked_args={'token_type': TOKEN_LUCK}, participant=TunableEnumEntry(description="""
                        The participant who's luck level we want to display.
                        """, tunable_type=ParticipantTypeSingle, default=ParticipantType.Actor)), custom_schedule_assignment=TunableTuple(description="""
                    Token for a sim's assignment preset display name.
                    """, locked_args={'token_type': TOKEN_CUSTOM_SCHEDULE_ASSIGNMENT}, participant=TunableEnumEntry(description=""",
                        The participant who's assignment name we want to display.
                        """, tunable_type=ParticipantTypeSingle, default=ParticipantType.Actor)), locked_args={'interaction_cost': _DatalessToken(token_type=TOKEN_INTERACTION_COST), 'interaction_payout': _DatalessToken(token_type=TOKEN_INTERACTION_PAYOUT), 'active_holiday': _DatalessToken(token_type=TOKEN_HOLIDAY), 'current_trends': _DatalessToken(token_type=TOKEN_CURRENT_TRENDS)}, default='participant_type'))}

    def _get_token(self, resolver, token_data):
        if token_data.token_type == self.TOKEN_PARTICIPANT:
            participants = token_data.objects.get_objects(resolver)
            return token_data.formatter(participants)
        if token_data.token_type == self.TOKEN_PARTICIPANT_COUNT:
            participants = token_data.objects.get_objects(resolver)
            if not participants:
                return 0
            return len(participants)
        if token_data.token_type == self.TOKEN_PARTICIPANT_SPECIAL:
            return token_data.participant_type.get_string(resolver)
        if token_data.token_type == self.TOKEN_DEFINITION:
            return token_data.definition
        elif token_data.token_type == self.TOKEN_MONEY:
            interaction = getattr(resolver, 'interaction', None)
            if interaction is not None:
                from interactions.money_payout import MoneyLiability
                money_liability = interaction.get_liability(MoneyLiability.LIABILITY_TOKEN)
                if money_liability is not None:
                    return money_liability.amounts[token_data.participant]
                return 0
        return 0
        if token_data.token_type == self.TOKEN_BUCK:
            participant = resolver.get_participant(participant_type=token_data.participant)
            tracker = BucksUtils.get_tracker_for_bucks_type(token_data.bucks_type, owner_id=participant.id)
            if not tracker:
                return 0
            return tracker.get_bucks_amount_for_type(token_data.bucks_type)
        if token_data.token_type == self.TOKEN_STATISTIC:
            if token_data.use_statistic_name:
                return token_data.statistic.stat_name
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None:
                tracker = participant.get_tracker(token_data.statistic)
                if tracker is not None:
                    ret_value = tracker.get_value(token_data.statistic)
                    if token_data.clamp_value_to_floor:
                        ret_value = math.floor(ret_value)
                    return ret_value
        if token_data.token_type == self.TOKEN_STATISTIC_RANK:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None:
                return
            statistic = participant.sim_info.get_statistic(token_data.statistic)
            if statistic is not None:
                current_rank = statistic.get_user_value()
                if current_rank < len(statistic.rank_tuning):
                    rank = _create_localized_string(statistic.rank_tuning[current_rank].rank_name.hash, participant)
                    return rank
        if token_data.token_type == self.TOKEN_OBJECT_PROPERTY:
            participant = resolver.get_participant(ParticipantType.Object)
            if participant is None:
                return
            return participant.get_object_property(token_data.obj_property)
        if token_data.token_type == self.TOKEN_INTERACTION_COST:
            interaction = getattr(resolver, 'interaction', None)
            if interaction is not None:
                return interaction.get_simoleon_cost()
            affordance = getattr(resolver, 'affordance', None)
            if affordance is not None:
                return affordance.get_simoleon_cost(target=resolver.target, context=resolver.context)
        if token_data.token_type == self.TOKEN_INTERACTION_PAYOUT:
            interaction = getattr(resolver, 'interaction', None)
            if interaction is not None:
                return interaction.get_simoleon_payout()
            affordance = getattr(resolver, 'affordance', None)
            if affordance is not None:
                return affordance.get_simoleon_payout(target=resolver.target, context=resolver.context)
        if token_data.token_type == self.TOKEN_ASSOCIATED_CLUB:
            if resolver.interaction is not None:
                club = getattr(resolver.interaction, 'associated_club')
            else:
                club = resolver.interaction_parameters.get('associated_club')
            if club is not None:
                return club.name
        if token_data.token_type == self.TOKEN_CAREER_DATA:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None:
                if participant.career_tracker is None:
                    return
                career = participant.career_tracker.get_career_by_uid(token_data.career_type.guid64)
                if career is not None:
                    if token_data.career_data == self.TOKEN_CAREER_DATA_CURRENT_LEVEL_NAME:
                        current_level = career.current_level_tuning
                        return current_level.get_title(participant)
                    if token_data.career_data == self.TOKEN_CAREER_DATA_CURRENT_LEVEL_SALARY:
                        current_level = career.current_level_tuning
                        return current_level.simoleons_per_hour
                    if token_data.career_data == self.TOKEN_CAREER_DATA_NEXT_LEVEL_NAME:
                        next_level = career.next_level_tuning
                        if next_level is not None:
                            return next_level.get_title(participant)
                    elif token_data.career_data == self.TOKEN_CAREER_DATA_NEXT_LEVEL_SALARY:
                        next_level = career.next_level_tuning
                        if next_level is not None:
                            return next_level.simoleons_per_hour
                    elif token_data.career_data == self.TOKEN_CAREER_DATA_PREVIOUS_LEVEL_NAME:
                        previous_level = career.previous_level_tuning
                        if previous_level is not None:
                            return previous_level.get_title(participant)
                    elif token_data.career_data == self.TOKEN_CAREER_DATA_PREVIOUS_LEVEL_SALARY:
                        previous_level = career.previous_level_tuning
                        if previous_level is not None:
                            return previous_level.simoleons_per_hour
        if token_data.token_type == self.TOKEN_GAME_COMPONENT:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None:
                game = participant.game_component
                if game is None:
                    return
                if token_data.game_component_data == self.TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE and game.high_score is not None:
                    return game.high_score
                if token_data.game_component_data == self.TOKEN_GAME_COMPONENT_DATA_HIGH_SCORE_SIM and game.high_score_sim_ids:
                    high_score_sim_id = game.high_score_sim_ids[0]
                    return services.sim_info_manager().get(high_score_sim_id)
        if token_data.token_type == self.TOKEN_SCHOLARSHIP_LETTER:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None:
                scholarship_letter_component = participant.scholarship_letter_component
                if scholarship_letter_component is None:
                    return
                if token_data.scholarship_letter_component_data == self.TOKEN_SCHOLARSHIP_LETTER_APPLICANT_NAME:
                    return scholarship_letter_component.get_applicant_name()
                if token_data.scholarship_letter_component_data == self.TOKEN_SCHOLARSHIP_LETTER_DATA_AMOUNT:
                    return scholarship_letter_component.get_scholarship_amount()
                if token_data.scholarship_letter_component_data == self.TOKEN_SCHOLARSHIP_LETTER_DATA_NAME:
                    return scholarship_letter_component.get_scholarship_name()
                if token_data.scholarship_letter_component_data == self.TOKEN_SCHOLARSHIP_LETTER_DATA_DESCRIPTION:
                    return scholarship_letter_component.get_scholarship_description()
        if token_data.token_type == self.TOKEN_SICKNESS:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None or not participant.is_sim:
                return
            current_sickness = participant.current_sickness
            if current_sickness is None:
                return
            return current_sickness.display_name(participant)
        if token_data.token_type == self.TOKEN_SMALL_BUSINESS:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None or not participant.is_sim:
                return
            current_small_business = services.business_service().get_business_manager_for_sim(sim_id=participant.sim_id)
            if current_small_business is None or current_small_business.business_type != BusinessType.SMALL_BUSINESS:
                return
            return current_small_business.name
        if token_data.token_type == self.TOKEN_DYNASTY:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None or not participant.is_sim:
                return
            else:
                dynasty_service = services.dynasty_service()
                if dynasty_service is not None:
                    current_dynasty = services.dynasty_service().get_sim_dynasty(sim_id=participant.sim_id)
                    if current_dynasty:
                        return current_dynasty.name
            return
        if token_data.token_type == self.TOKEN_SCANDAL_SECRET_DATA:
            secret = None
            if token_data.scandal_secret_type is not None:
                secret = token_data.scandal_secret_type
            elif token_data.participant_type is not None:
                secret = resolver.get_participant(participant_type=token_data.participant_type)
            if secret is None or not hasattr(secret, 'secret_id'):
                return
            if token_data.scandal_secret_data == self.TOKEN_SCANDAL_SECRET_DATA_NAME:
                return secret.display_name()
            if token_data.scandal_secret_data == self.TOKEN_SCANDAL_SECRET_DATA_DESCRIPTION:
                return secret.display_description()
            if token_data.scandal_secret_data == self.TOKEN_SCANDAL_SECRET_DATA_COST:
                if token_data.cost_type is None:
                    return
                secret_costs = secret.secret_costs
                if token_data.cost_type == SecretCostType.BROKER_BUY:
                    return secret_costs.info_broker_buy_cost
                if token_data.cost_type == SecretCostType.BROKER_SELL:
                    return secret_costs.info_broker_sell_cost
                if token_data.cost_type == SecretCostType.BROKER_BURY:
                    return secret_costs.info_broker_bury_cost
                elif token_data.cost_type == SecretCostType.BLACKMAIL_EXTORTION:
                    return secret_costs.blackmail_extortion_amount
                return
            if token_data.scandal_secret_data == self.TOKEN_SCANDAL_SECRET_DATA_CREATE_WARNING:
                if len(secret.text_tokens.tokens) > 0:

                    def _get_stored_sim_info(participant_type:'ParticipantType') -> 'Optional[SimInfo]':
                        participant_sims = resolver.get_participants(participant_type)
                        participant_sim = participant_sims[0] if participant_sims else None
                        if participant_sim:
                            sim_inst = participant_sim.get_sim_instance(allow_hidden_flags=ALL_HIDDEN_REASONS)
                            if sim_inst and sim_inst.has_component(types.STORED_SIM_INFO_COMPONENT):
                                stored_sim_info_component = sim_inst.get_component(types.STORED_SIM_INFO_COMPONENT)
                                return stored_sim_info_component.get_stored_sim_info()

                    stored_sim_info = _get_stored_sim_info(ParticipantType.Actor)
                    if stored_sim_info is None:
                        stored_sim_info = _get_stored_sim_info(ParticipantType.TargetSim)
                    if stored_sim_info:
                        resolver.set_additional_participant(ParticipantType.StoredSimOnActor, (stored_sim_info,))
                    tokens = secret.text_tokens.get_tokens(resolver)
                else:
                    tokens = resolver.get_localization_tokens()
                return secret.creating_secret_warning_text(*tokens)
        if token_data.token_type == self.TOKEN_GLOBAL_POLICY:
            global_policy = services.global_policy_service().get_global_policy(token_data.global_policy, create=False)
            if global_policy is None:
                return token_data.global_policy.get_non_active_display(token_data)
            return global_policy.get_active_policy_display(token_data)
        if token_data.token_type == self.TOKEN_HOLIDAY:
            active_household = services.active_household()
            if active_household.holiday_tracker is None:
                return
            holiday_id = active_household.holiday_tracker.get_active_or_upcoming_holiday()
            if holiday_id is None:
                return
            return services.holiday_service().get_holiday_display_name(holiday_id)
        if token_data.token_type == self.TOKEN_CURRENT_TRENDS:
            trend_service = services.trend_service()
            if trend_service is None:
                return
            return trend_service.get_current_trends_loc_string()
        if token_data.token_type == self.TOKEN_LIFESTYLE_BRAND:
            participant = resolver.get_participant(participant_type=token_data.participant)
            lifestyle_brand_tracker = participant.lifestyle_brand_tracker
            if lifestyle_brand_tracker is None:
                return
            return lifestyle_brand_tracker.brand_name
        if token_data.token_type == self.TOKEN_PICKED_PART:
            participant = resolver.get_participant(ParticipantType.Object)
            if participant is None:
                return
            context = getattr(resolver, 'context', None)
            if context is not None and context.pick is not None:
                target_objects = participant.get_closest_parts_to_position(context.pick.location, has_name=True)
                if target_objects:
                    part = target_objects.pop()
                    return part.part_name
        if token_data.token_type == self.TOKEN_OBJECT_MARKETPLACE:
            participant = resolver.get_participant(ParticipantType.Object)
            if participant is None:
                return
            marketplace_component = participant.get_component(OBJECT_MARKETPLACE_COMPONENT)
            if token_data.object_marketplace_data == self.TOKEN_OBJECT_MARKETPLACE_EXPIRATION_TIME:
                return marketplace_component.get_expiration_time()
            if token_data.object_marketplace_data == self.TOKEN_OBJECT_MARKETPLACE_SALE_PRICE:
                return marketplace_component.get_sale_price()
            if token_data.object_marketplace_data == self.TOKEN_OBJECT_MARKETPLACE_BUYER_NAME:
                return marketplace_component.get_buyer_screen_name()
        if token_data.token_type == self.TOKEN_OBJECT_FASHION_MARKETPLACE:
            participant = resolver.get_participant(ParticipantType.Object)
            if participant is None:
                return
            fashion_marketplace_component = participant.get_component(OBJECT_FASHION_MARKETPLACE_COMPONENT)
            if token_data.object_fashion_marketplace_data == self.TOKEN_OBJECT_FASHION_MARKETPLACE_EXPIRATION_TIME:
                return fashion_marketplace_component.get_expiration_time()
            if token_data.object_fashion_marketplace_data == self.TOKEN_OBJECT_FASHION_MARKETPLACE_SALE_PRICE:
                return fashion_marketplace_component.get_sale_price()
            if token_data.object_fashion_marketplace_data == self.TOKEN_OBJECT_FASHION_MARKETPLACE_SUGGESTED_SALE_PRICE:
                return fashion_marketplace_component.get_suggested_sale_price(participant)
            if token_data.object_fashion_marketplace_data == self.TOKEN_OBJECT_FASHION_MARKETPLACE_BUYER_NAME:
                return fashion_marketplace_component.get_buyer_screen_name()
            elif token_data.token_type == self.TOKEN_BUFF_DURATION_REMAINING:
                participant = resolver.get_participant(participant_type=token_data.participant)
                if participant is not None and participant.is_sim and participant.has_buff(token_data.buff.buff_type):
                    buff = participant.get_buff_by_type(token_data.buff.buff_type)
                    if buff is not None:
                        (ticks, rate) = buff.get_timeout_time()
                        if ticks != 0 and rate != 0:
                            return (date_and_time.DateAndTime(ticks) - services.time_service().sim_now)/rate
                return
        elif token_data.token_type == self.TOKEN_BUFF_DURATION_REMAINING:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None and participant.is_sim and participant.has_buff(token_data.buff.buff_type):
                buff = participant.get_buff_by_type(token_data.buff.buff_type)
                if buff is not None:
                    (ticks, rate) = buff.get_timeout_time()
                    if ticks != 0 and rate != 0:
                        return (date_and_time.DateAndTime(ticks) - services.time_service().sim_now)/rate
            return
        return
        if token_data.token_type == self.TOKEN_CIVIC_POLICY:
            if token_data.civic_policy_data == self.TOKEN_CIVIC_POLICY_VOTING_START_TIME:
                return services.street_service().voting_open_time
            if token_data.civic_policy_data == self.TOKEN_CIVIC_POLICY_VOTING_END_TIME:
                return services.street_service().voting_close_time
        if token_data.token_type == self.TOKEN_STREET:
            if token_data.street_data == self.TOKEN_STREET_POLICY_NAME_UP_FOR_REPEAL:
                provider = token_data.street.get_street_provider()
                if provider is not None:
                    policies = provider.get_up_for_repeal_policies()
                    if policies:
                        return list(policies)[0].display_name()
            if token_data.street_data == self.TOKEN_STREET_POLICY_NAME_BALLOTED_RANDOM_LOSING:
                provider = token_data.street.get_street_provider()
                if provider is None:
                    return
                policies = list(provider.get_balloted_policies())
                if policies and len(policies) > 1:
                    winning_policy = max(policies, key=lambda policy: provider.get_stat_value(policy.vote_count_statistic))
                    policies.remove(winning_policy)
                    random_losing_policy = random.choice(policies)
                    return random_losing_policy.display_name()
            if token_data.street_data == self.TOKEN_STREET_POLICY_NAME_BALLOTED_WINNING:
                provider = token_data.street.get_street_provider()
                if provider is None:
                    return
                policies = list(provider.get_balloted_policies())
                if policies:
                    winning_policy = max(policies, key=lambda policy: provider.get_stat_value(policy.vote_count_statistic))
                    return winning_policy.display_name()
        if token_data.token_type == self.TOKEN_VENUE:
            if token_data.venue_data == self.TOKEN_VENUE_ACTIVE_VENUE_NAME:
                raw_active_venue_tuning_id = build_buy.get_current_venue(services.current_zone_id(), allow_ineligible=True)
                raw_active_venue_tuning = services.get_instance_manager(sims4.resources.Types.VENUE).get(raw_active_venue_tuning_id)
                if raw_active_venue_tuning is None:
                    return
                source_venue_tuning = type(services.venue_service().source_venue)
                if source_venue_tuning is raw_active_venue_tuning and source_venue_tuning.variable_venues is not None:
                    return raw_active_venue_tuning.variable_venues.variable_venue_display_name()
                return raw_active_venue_tuning.display_name
            elif token_data.venue_data == self.TOKEN_VENUE_SOURCE_VENUE_NAME:
                source_venue_tuning = type(services.venue_service().source_venue)
                if source_venue_tuning is not None:
                    return source_venue_tuning.display_name
        if token_data.token_type == self.TOKEN_GIG_HISTORY:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None:
                career_tracker = participant.career_tracker
                if career_tracker is None:
                    return
                if token_data.customer_participant is None:
                    valid_gigs = career_tracker.get_gig_histories_with_result(token_data.min_gig_result, token_data.max_gig_result)
                    gig_history = random.choice(valid_gigs)
                elif token_data.customer_participant == ParticipantType.Lot:
                    gig_lot_id = services.current_zone_id()
                    gig_history = career_tracker.get_gig_history_by_venue(gig_lot_id)
                    if gig_history is None:
                        gig_history = career_tracker.get_any_gig_history_for_lot(gig_lot_id)
                else:
                    customer_participant = resolver.get_participant(participant_type=token_data.customer_participant)
                    if customer_participant is not None:
                        gig_history = career_tracker.get_gig_history_by_customer(customer_participant.id)
                if gig_history is not None:
                    if token_data.gig_history_data == self.TOKEN_GIG_HISTORY_CUSTOMER_NAME:
                        return gig_history.customer_name
                    if token_data.gig_history_data == self.TOKEN_GIG_HISTORY_PROJECT_TITLE:
                        return gig_history.project_title
        if token_data.token_type == self.TOKEN_OBJECT_STATE_VALUE:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is not None and participant.has_state(token_data.state):
                state_value = participant.get_state(token_data.state)
                if state_value is not None:
                    return state_value.display_name
        if token_data.token_type == self.TOKEN_ANIMAL_HOME:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None or participant.animalhome_component is None:
                return
            animal_service = services.animal_service()
            if animal_service is None:
                return
            if token_data.animal_home_data == self.TOKEN_ANIMAL_HOME_CURRENT_OCCUPANCY:
                return animal_service.get_current_occupancy(participant.id)
            if token_data.animal_home_data == self.TOKEN_ANIMAL_HOME_MAX_CAPACITY:
                return participant.animalhome_component.get_max_capacity()
        if token_data.token_type == self.TOKEN_LUCK:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None or participant.luck_tracker is None:
                return
            else:
                luck_level = participant.luck_tracker.try_get_luck_level()
                if luck_level is not None:
                    return luck_level.name(participant)
            return
        if token_data.token_type == self.TOKEN_CUSTOM_SCHEDULE_ASSIGNMENT:
            participant = resolver.get_participant(participant_type=token_data.participant)
            if participant is None:
                return ''
            custom_schedule_service = services.custom_schedule_service()
            if custom_schedule_service is None:
                return ''
            schedule = custom_schedule_service.active_schedule
            if schedule is None:
                return ''
            assignment = schedule.get_sim_assignment_from_time_slot(participant.id)
            if assignment is None:
                return ''
            assignment_preset = schedule.assignment_presets[assignment.id]
            if assignment_preset.display_name_lockey is not None:
                return _create_localized_string(assignment_preset.display_name_lockey)
            else:
                return assignment_preset.display_name

    def get_tokens(self, resolver):
        return tuple(self._get_token(resolver, token_data) for token_data in self.tokens)

