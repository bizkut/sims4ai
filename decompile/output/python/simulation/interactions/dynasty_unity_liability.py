# Decompiled with unpyc3
from dynasty import dynasty_tunings
from date_and_time import create_time_span
from interactions.liability import Liability
import alarms
import services

class DynastyPrestigeLiability(Liability):
    LIABILITY_TOKEN = 'DynastyPrestigeLiability'

    def __init__(self, interaction, dynasty_id, dynasty_value, **kwargs):
        super().__init__(**kwargs)
        self._timer = None
        self._interaction = interaction
        self._dynasty_id = dynasty_id
        self._dynasty_value = dynasty_value

    def on_run(self):
        if self._timer is not None:
            return
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        dynasty = dynasty_service.get_dynasty(self._dynasty_id)
        if dynasty is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        if not dynasty.has_active_household_members:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        start_duration = create_time_span(minutes=dynasty_tunings.DynastyTunables.DYNASTY_PRESTIGE_ENCOURAGED_REWARDS_TIMER_START)
        repeat_duration = create_time_span(minutes=dynasty_tunings.DynastyTunables.DYNASTY_PRESTIGE_ENCOURAGED_REWARDS_TIMER_REPEATING)
        self._timer = alarms.add_alarm(self, start_duration, self._award_prestige, repeating=True, repeating_time_span=repeat_duration)

    def release(self):
        if self._timer is None:
            return
        self._timer.cancel()
        self._timer = None

    def _award_prestige(self, handle):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        dynasty = dynasty_service.get_dynasty(self._dynasty_id)
        if dynasty is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        prestige_reward_amount = dynasty.get_interaction_prestige_reward(self._dynasty_value, self._interaction)
        if prestige_reward_amount != 0:
            dynasty.update_individual_prestige(self._interaction.sim.sim_info, prestige_reward_amount, dynasty_value=self._dynasty_value, update_total_prestige=True)

    def should_transfer(self, continuation):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return False
        dynasty = dynasty_service.get_dynasty(self._dynasty_id)
        if dynasty is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        elif not dynasty.is_member(self._interaction.sim.id):
            return False
        return True

    def transfer(self, continuation):
        dynasty_service = services.dynasty_service()
        if dynasty_service is None:
            return
        dynasty = dynasty_service.get_dynasty(self._dynasty_id)
        if dynasty is None:
            self._interaction.remove_liability(self.LIABILITY_TOKEN)
            return
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        self._interaction = continuation

