# Decompiled with unpyc3
import random
import sims4
from sims.occult.occult_enums import OccultType
from sims.sim_info_types import Gender
from sims4.tuning.tunable import TunableReference, TunableMapping, TunableList, TunableTuple, Tunable
from sims4.tuning.tunable_base import ExportModes
import services

class BabyTuning:
    BABY_THUMBNAIL_DEFINITION = TunableReference(description="""
        The thumbnail definition for client use only.
        """, manager=services.definition_manager(), export_modes=(ExportModes.ClientBinary,))
    BABY_BASSINET_DEFINITION_MAP = TunableMapping(description="""
        The corresponding mapping for each definition pair of empty bassinet and
        bassinet with baby inside. The reason we need to have two of definitions
        is one is deletable and the other one is not.
        """, key_name='Baby', key_type=TunableReference(description="""
            The definition of an object that is a bassinet containing a fully
            functioning baby.
            """, manager=services.definition_manager(), pack_safe=True), value_name='EmptyBassinet', value_type=TunableReference(description="""
            The definition of an object that is an empty bassinet.
            """, manager=services.definition_manager(), pack_safe=True))
    BABY_DEFAULT_BASSINETS = TunableList(description="""
        A list of trait to default bassinet definitions. This is used when
        generating default bassinets for specific babies. The list is evaluated
        in order. Should no element be selected, an entry from
        BABY_BASSINET_DEFINITION_MAP is selected instead.
        """, tunable=TunableTuple(description="""
            Should the baby have any of the specified traits, select a bassinet
            from the list of bassinets.
            """, traits=TunableList(description="""
                This entry is selected should the Sim have any of these traits.
                """, tunable=TunableReference(manager=services.get_instance_manager(sims4.resources.Types.TRAIT), class_restrictions=('Trait',), pack_safe=True)), bassinets=TunableList(description="""
                Should this entry be selected, a random bassinet from this list
                is chosen.
                """, tunable=TunableReference(manager=services.definition_manager(), pack_safe=True))))
    BABY_CLOTH_STATE = TunableReference(description="""
        The object state that determines baby cloth value.
        """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectState',))
    BABY_CLOTH_STATE_MAP = TunableMapping(description="""
        A mapping from current BABY_CLOTH_STATE value to cloth string.
        """, key_type=TunableReference(description="""
            The state value that will be looked for on the baby.
            """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',), pack_safe=True), value_type=Tunable(description="""
            The cloth that will be used if the state value key is present.
            """, tunable_type=str, default=''))
    BABY_DEFAULT_CLOTH = TunableTuple(description="""
        Tuning for the default cloth value for different babies.
        """, boy=Tunable(description="""
            The cloth that will be used by default for a boy baby.
            """, tunable_type=str, default=''), girl=Tunable(description="""
            The cloth that will be used by default for a girl baby.
            """, tunable_type=str, default=''), alien=Tunable(description="""
            The cloth that will be used by default for an alien baby.
            """, tunable_type=str, default=''))

    @staticmethod
    def get_tuned_default_bassinet(sim_info):
        for entry in BabyTuning.BABY_DEFAULT_BASSINETS:
            if not entry.bassinets:
                continue
            if not entry.traits or any(sim_info.has_trait(trait) for trait in entry.traits):
                return random.choice(entry.bassinets)
        return next(iter(BabyTuning.BABY_BASSINET_DEFINITION_MAP), None)

    @staticmethod
    def get_corresponding_definition(definition):
        if definition in BabyTuning.BABY_BASSINET_DEFINITION_MAP:
            return BabyTuning.BABY_BASSINET_DEFINITION_MAP[definition]
        for (baby_def, bassinet_def) in BabyTuning.BABY_BASSINET_DEFINITION_MAP.items():
            if bassinet_def is definition:
                return baby_def

    @staticmethod
    def get_baby_cloth_info(sim_info):
        if sim_info.is_baby:
            cloth = None
            baby = services.object_manager().get(sim_info.sim_id)
            if baby is not None:
                cloth_state_value = baby.get_state(BabyTuning.BABY_CLOTH_STATE)
                cloth = BabyTuning.BABY_CLOTH_STATE_MAP.get(cloth_state_value, None)
            if cloth is None:
                if hasattr(sim_info, 'occult_tracker') and sim_info.occult_tracker is not None and sim_info.occult_tracker.has_occult_type(OccultType.ALIEN):
                    cloth = BabyTuning.BABY_DEFAULT_CLOTH.alien
                elif sim_info.gender == Gender.FEMALE:
                    cloth = BabyTuning.BABY_DEFAULT_CLOTH.girl
                elif sim_info.gender == Gender.MALE:
                    cloth = BabyTuning.BABY_DEFAULT_CLOTH.boy
            return cloth
        else:
            return BabyTuning.BABY_DEFAULT_CLOTH.girl

