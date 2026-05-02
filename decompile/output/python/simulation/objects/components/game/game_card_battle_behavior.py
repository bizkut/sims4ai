# Decompiled with unpyc3
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from typing import *
    from objects.components.game_component import GameTeam
    from objects.game_object import GameObject
    from sims.sim import Sim
    from objects.slots import RuntimeSlot
    from sims4.collections import frozendict
from animation.animation_utils import AnimationOverrides
from buffs.tunable import TunableBuffReference
from objects.collection_manager import CollectionIdentifier, ObjectCollectionData
from objects.components.game.game_behavior_base import GameBehaviorBase
from objects.persistence_groups import PersistenceGroups
from objects.system import create_object
from sims4.tuning.tunable import TunableEnumEntry, TunableReference, TunableTuple, Tunable, TunableEnumWithFilter, TunableList, TunableMapping, TunableRange
import random
import services
import sims4
import tag
logger = sims4.log.Logger('GameCardBattle', default_owner='camilogarcia')

class CardBattleBehavior(GameBehaviorBase):
    FACTORY_TUNABLES = {'collectable_type': TunableEnumEntry(description="""
            Id for the card battle collection where the collectible items
            will be read when a new card needs to be created.
            """, tunable_type=CollectionIdentifier, default=CollectionIdentifier.Unindentified, invalid_enums=(CollectionIdentifier.Unindentified,)), 'card_slot_type': TunableReference(description="""
            Slot type where player card should appear.
            """, manager=services.get_instance_manager(sims4.resources.Types.SLOT_TYPE)), 'practice_card': TunableReference(description="""
            Object reference to use as the default definition as the opponent
            card.  This is to have the same dummy as the opponent when game is
            only played by one player.
            """, manager=services.definition_manager()), 'challenger_buff': TunableBuffReference(description="""
            The buff to apply to the Sim that started the game.  This is used
            to be able to guarantee we maintain the challenger Sim consistent
            since the setup mixers and turns can be run by other Sims
            depending on route time and other aspects.
            """), 'card_information': TunableTuple(description="""
            Challenger and defender information that will be used to identify
            specific behavior of the cards depending on their placement.
            """, challenge_state_value=TunableReference(description="""
                The state value cards will have when they are selected for 
                a game challenge.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',)), default_state_value=TunableReference(description="""
                Default state value of cards after a challenge is done.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',)), level_state=TunableReference(description="""
                Level states defining the state values that the card has
                representing its experience level.
                """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectState',)), challenger_prop_override=Tunable(description="""
                Prop override name for the card placed on the challenger slot.
                Name for prop should match prop name on swing. 
                """, tunable_type=str, default=''), defender_prop_override=Tunable(description="""
                Prop override name for the card placed on the defender slot.
                Name for prop should match prop name on swing.
                """, tunable_type=str, default='')), 'card_scoring': TunableTuple(description="""
            Scoring tunables to apply to a card when the game ends.
            """, level_statistic=TunableReference(description="""
                This statistic is used as the level statistic value to be
                increased when the card has won a game.
                """, manager=services.get_instance_manager(sims4.resources.Types.STATISTIC), class_restrictions=('Statistic',)), game_won_statistic_increase=TunableRange(description="""
                Statistic value to increase if the game is won.
                Final score increase is affected by the state to stat
                multiplier.
                """, tunable_type=int, default=1, minimum=0), game_lost_statistic_increase=TunableRange(description="""
                Statistic value to increase if the game is lost.
                Final score increase is affected by the state to stat
                multiplier.
                """, tunable_type=int, default=1, minimum=0), state_to_stat_multiplier=TunableMapping(description="""
                Mapping of card state value to stat multiplier when a game is 
                finished.
                This value will be multiplied by the 
                game_won_statistic_increase or game_lost_statistic_increase
                depending if it's a win or a loss.
                e.g. If card has LEVEL_TWO state value, experience per win is 
                game_won_statistic_increase * multiplier corresponding to the
                LEVEL_TWO state value.
                """, key_type=TunableReference(description="""
                    State value the card should have to apply this multiplier
                    to the statistic increase.
                    """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',)), value_type=TunableRange(description="""
                    Multiplier that affects the game won statistic increase 
                    on the card.
                    """, tunable_type=float, default=1, minimum=0))), 'placement_state_buff': TunableList(description="""
            List of states and buffs to be applied to the Sim when a card
            with active state value.
            """, tunable=TunableTuple(description="""
                Tuple of state and buff that will be added to the Sim when
                a card with that specific state value is played.
                """, state_value=TunableReference(description="""
                    Object state value card needs to have to add the buff
                    into the Sim.
                    """, manager=services.get_instance_manager(sims4.resources.Types.OBJECT_STATE), class_restrictions=('ObjectStateValue',), pack_safe=True), buff=TunableBuffReference(description="""
                    The buff to apply to the Sim when a card with this state
                    is played.
                    """, pack_safe=True))), 'card_tag': TunableEnumWithFilter(description="""
            Tag to look for when iterating through objects to know if they
            are of the card type.
            """, tunable_type=tag.Tag, filter_prefixes=['object', 'func'], default=tag.Tag.INVALID, invalid_enums=(tag.Tag.INVALID,))}

    def __init__(self, *args, **kwargs) -> 'None':
        super().__init__(*args, **kwargs)
        self._players_cards = {}
        self.challenger_definition = None
        self.defender_definition = None
        self._arena_obj = None

    def on_player_added(self, sim:'Sim', target:'GameObject') -> 'None':
        self._arena_obj = target.part_owner
        candidate_cards = []
        player_card = None
        sim_inventory = sim.inventory_component
        from_inventory = True
        player_slot = self._get_slot_for_sim_position(target, sim.position)
        slotted_objects = player_slot.children
        if slotted_objects:
            player_card = player_slot.children[0]
            if sim.is_npc:
                from_inventory = False
        else:
            for obj in sim_inventory:
                if obj.definition.has_build_buy_tag(self.card_tag):
                    if obj.state_value_active(self.card_information.challenge_state_value):
                        player_card = obj
                        player_card.set_state(self.card_information.default_state_value.state, self.card_information.default_state_value)
                        break
                    candidate_cards.append(obj)
            if player_card is None:
                if candidate_cards:
                    player_card = random.choice(candidate_cards)
                else:
                    from_inventory = False
                    card_options = ObjectCollectionData.get_collection_data(self.collectable_type).object_list
                    if not card_options:
                        logger.error('Collection {} is an invalid id', self.collectable_type)
                        return
                    card_definition = random.choice(card_options).collectable_item
                    player_card = create_object(card_definition)
                    card_level_state_value = random.choice(self.card_information.level_state.values)
                    player_card.set_state(card_level_state_value.state, card_level_state_value)
                    player_card.persistence_group = PersistenceGroups.NONE
        if player_card is None:
            logger.error('Failed to create card for player {} for card candidates {}', sim, candidate_cards)
        card_definition = player_card.get_game_animation_definition()
        if card_definition is None:
            logger.error('Card {} has no game animation definition tuned and will not be displayed on the card battle object', player_card)
            return
        if self.challenger_definition is None:
            self.challenger_definition = card_definition
            sim.add_buff_from_op(buff_type=self.challenger_buff.buff_type, buff_reason=self.challenger_buff.buff_reason)
        else:
            self.defender_definition = card_definition
        self._create_card_on_slot(player_card, player_slot)
        self._apply_card_placement_bonus(sim, player_card)
        reservation_handler = player_card.get_reservation_handler(sim)
        reservation_handler.begin_reservation()
        self._players_cards[sim] = (player_card, from_inventory, reservation_handler)

    def on_player_removed(self, sim:'Sim', from_game_ended:'bool'=False) -> 'None':
        if sim not in self._players_cards:
            return
        if not from_game_ended:
            self._update_card_scoring(sim, self.card_scoring.game_lost_statistic_increase)
        (card, from_inventory, reservation_handler) = self._players_cards[sim]
        reservation_handler.end_reservation()
        if from_inventory:
            sim.inventory_component.player_try_add_object(card)
        else:
            card.set_parent(None)
            card.destroy(source=self, cause='GameComponent: Placeholder game card removed.')
        del self._players_cards[sim]
        if sim.has_buff(self.challenger_buff.buff_type):
            sim.remove_buff_by_type(self.challenger_buff.buff_type)

    def on_game_ended(self, winning_team:'GameTeam', game_object:'GameObject') -> 'None':
        for sim in list(self._players_cards):
            if winning_team is not None:
                if sim in winning_team.players:
                    self._update_card_scoring(sim, self.card_scoring.game_won_statistic_increase)
                else:
                    self._update_card_scoring(sim, self.card_scoring.game_lost_statistic_increase)
            self.on_player_removed(sim, from_game_ended=True)
        self.challenger_definition = None
        self.defender_definition = None
        self._arena_obj = None

    def _update_card_scoring(self, sim:'Sim', win_loss_score:'int') -> 'None':
        (card, from_inventory, _) = self._players_cards[sim]
        if card is None:
            logger.error('Game ended but Sim {} was removed earlier, this will cause cards to not be updated', sim)
            return
        if not from_inventory:
            return
        level_state_value = card.get_state(self.card_information.level_state)
        if level_state_value is None:
            logger.error("Card {} doesn't support the state {} used for card scoring", card, self.card_information.level_state)
            return
        score_multiplier = self.card_scoring.state_to_stat_multiplier.get(level_state_value)
        if score_multiplier is None:
            logger.error('Card scoring tuning error, state value {} is not tuned inside the multiplier range of the game', level_state_value)
            return
        level_statistic = card.get_stat_instance(self.card_scoring.level_statistic, add=True)
        if level_statistic is not None:
            level_statistic.tracker.add_value(self.card_scoring.level_statistic, win_loss_score*score_multiplier)

    def _apply_card_placement_bonus(self, sim:'Sim', card:'GameObject') -> 'None':
        for placement_modifier in self.placement_state_buff:
            if card.state_value_active(placement_modifier.state_value):
                sim.add_buff_from_op(buff_type=placement_modifier.buff.buff_type, buff_reason=placement_modifier.buff.buff_reason)

    def _create_card_on_slot(self, card:'GameObject', slot:'RuntimeSlot') -> 'None':
        if slot is not None and slot.empty:
            slot.add_child(card)

    def _get_slot_for_sim_position(self, target:'GameObject', sim_position:'sims4.math.Vector3') -> 'RuntimeSlot':
        max_magnitude = None
        closest_slot = None
        for runtime_slot in target.part_owner.get_runtime_slots_gen(slot_types={self.card_slot_type}):
            difference_vector = runtime_slot.position - sim_position
            difference_magnitude = difference_vector.magnitude()
            if max_magnitude is None or difference_magnitude < max_magnitude:
                closest_slot = runtime_slot
                max_magnitude = difference_magnitude
        return closest_slot

    def additional_anim_overrides_gen(self) -> 'Iterator[AnimationOverrides]':
        prop_overrides = {}
        if self.challenger_definition is not None:
            self._set_prop_override(prop_overrides, self.card_information.challenger_prop_override, self.challenger_definition)
            if self.defender_definition is None:
                self._set_prop_override(prop_overrides, self.card_information.defender_prop_override, self.practice_card)
        if self.defender_definition is not None:
            self._set_prop_override(prop_overrides, self.card_information.defender_prop_override, self.defender_definition)
            if self.challenger_definition is None:
                self._set_prop_override(prop_overrides, self.card_information.challenger_prop_override, self.practice_card)
        yield AnimationOverrides(props=prop_overrides)

    def _set_prop_override(self, prop_overrides:'Dict[str, frozendict]', override_name:'str', card_definition) -> 'None':
        prop_overrides[override_name] = sims4.collections.FrozenAttributeDict({'states_to_override': (), 'special_cases': None, 'from_actor': None, 'definition': card_definition, 'sharing': None, 'set_as_actor': None, 'from_participant': None})

