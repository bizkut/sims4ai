# Decompiled with unpyc3
from buffs.tunable import TunableBuffReference
from sims.outfits.outfit_enums import BodyType
from sims4.localization import TunableLocalizedStringFactory
from sims4.tuning.dynamic_enum import DynamicEnum
from sims4.tuning.tunable import Tunable, TunableTuple, OptionalTunable, TunableEnumEntry, TunableMapping, HasTunableSingletonFactory, AutoFactoryInit
from tag import TunableTags
from ui.ui_dialog_notification import UiDialogNotification

class TattooQuality(DynamicEnum):
    NONE = 0

class TattooSentimentType(DynamicEnum):
    NONE = 0

class CheckTattooDataNotification(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'notification': UiDialogNotification.TunableFactory(description="""
            The notification displayed.
            """, locked_args={'text': None}), 'non_sentimental': TunableLocalizedStringFactory(description="""
            TNS entries for non sentimental tattoos: {0.String}: {1.String} 
            e.g. Chest: Poor Quality
            """), 'sentimental_entry': TunableLocalizedStringFactory(description="""
            TNS entries for sentimental tattoos: {0.String}: {1.String} dedicated to {2.SimName} ({3.String))
            e.g. Stomach: Normal Quality, dedicated to Eliza Pancakes (lover) 
            """), 'sentimental_no_sim_entry': TunableLocalizedStringFactory(description="""
            TNS entries for sentimental tattoos when sim has been wiped: {0.String}: {1.String} dedicated to and unknown sim 
            Stomach: Normal Quality, dedicated to someone unknown (lover)
            """), 'quality_strings': TunableMapping(description="""
            String to show according to the tattoo's quality
            Key: tattoo_quality
            Value: string
            """, key_name='tattoo_quality', value_name='string', key_type=TunableEnumEntry(description="""
                Tattoo Quality
                """, tunable_type=TattooQuality, default=TattooQuality.NONE), value_type=TunableLocalizedStringFactory()), 'sentiment_type_strings': TunableMapping(description="""
            String to show according to the tattoo's sentimental type
            Key: TattooSentimentType
            Value: string
            """, key_name='tattoo_sentiment_type', value_name='string', key_type=TunableEnumEntry(description="""
                Tattoo Sentiment Type
                """, tunable_type=TattooSentimentType, default=TattooSentimentType.NONE), value_type=TunableLocalizedStringFactory()), 'body_type_strings': TunableMapping(description="""
            String to show according to the body type
            Key: BodyType
            Value: string
            """, key_name='body_type', value_name='string', key_type=TunableEnumEntry(description="""
                Body Type
                """, tunable_type=BodyType, default=BodyType.NONE), value_type=TunableLocalizedStringFactory())}

class TattooTuning:
    TATTOO_MAX_LAYERS = Tunable(description="""
        Number of maximum layers 
        """, tunable_type=int, default=5)
    TATTOO_BODY_TYPES = [BodyType.TATTOO_ARM_LOWER_LEFT, BodyType.TATTOO_ARM_UPPER_LEFT, BodyType.TATTOO_ARM_LOWER_RIGHT, BodyType.TATTOO_ARM_UPPER_RIGHT, BodyType.TATTOO_LEG_LEFT, BodyType.TATTOO_LEG_RIGHT, BodyType.TATTOO_TORSO_BACK_LOWER, BodyType.TATTOO_TORSO_BACK_UPPER, BodyType.TATTOO_TORSO_FRONT_LOWER, BodyType.TATTOO_TORSO_FRONT_UPPER, BodyType.TATTOO_HEAD]
    TATTOOING_PROCESS_BUFFS = OptionalTunable(description="""
        If set, buffs that will be given while custom tattooing to inform the sim if tattoos has been applied or not when
        coming back from cas 
        """, tunable=TunableTuple(waiting_for_result=TunableBuffReference(description="""
                This will be used to tell the sim we are waiting to return from CAS
                """, pack_safe=True), finished=TunableBuffReference(description="""
                This will be used to tell the sim we returned from CAS and there's been modifications
                """, pack_safe=True), cancelled=TunableBuffReference(description="""
                This will be used to tell the sim we returned from CAS and there's been no modifications
                """, pack_safe=True)))
    TATTOO_DEFAULT_QUALITY = TunableEnumEntry(description="""
        Default tattoo quality
        """, tunable_type=TattooQuality, default=TattooQuality.NONE)
    TATTOO_DEFAULT_SENTIMENTAL_TYPE_VALUE = TunableEnumEntry(description="""
        Default tattoo sentimental type
        """, tunable_type=TattooSentimentType, default=TattooSentimentType.NONE)
    CHECK_TATTOO_NOTIFICATION = CheckTattooDataNotification.TunableFactory(description="""
        Check tattoo in mirror TNS configuration
        """)
    IGNORE_TAGS = TunableTags(description="""
        CASParts with this tags won't be treated as tattoos
        e.g. Medical wearables use the tattoos slots but are not tattoos
        """)

