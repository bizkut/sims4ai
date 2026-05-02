# Decompiled with unpyc3
from interactions import ParticipantTypeSingleSim
from interactions.utils.interaction_elements import XevtTriggeredElement
from retail.retail_utils import RetailUtils
from sims4.tuning.tunable import TunableEnumEntry, AutoFactoryInit, TunableVariant, TunableRange, TunableList, HasTunableSingletonFactory
import sims4.log
logger = sims4.log.Logger('Retail', default_owner='trevor')

class RetailCustomerAdjustBrowseTime(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'time_multiplier': TunableRange(description="""
            The remaining time the customer has to browse will be multiplied by
            this number. A value of 2.0 will double the remaining time, causing
            the customer to spend more time browsing. A value of 0.5 will cut
            the remaining browse time in half, causing the customer to move on
            to the next state sooner. A value of 0 will instantly push the
            customer to go to the next state. If the customer is not currently
            in the browse state, this element will do nothing.
            """, tunable_type=float, default=1, minimum=0)}

    def apply_action(self, sim, situation):
        situation.adjust_browse_time(self.time_multiplier)

class RetailCustomerAdjustTotalShopTime(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'time_multiplier': TunableRange(description="""
            The remaining time the customer has to shop will be multiplied by
            this number. A value of 2.0 will double the remaining time, causing
            the customer to shop more. A value of 0.5 will cut the remaining
            browse time in half, causing the customer to shop less. A value of
            0 will cause the customer to leave.
            """, tunable_type=float, default=1, minimum=0)}

    def apply_action(self, sim, situation):
        situation.adjust_total_shop_time(self.time_multiplier)

class RetailCustomerAdjustPriceRange(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'min_price_adjustment_multiplier': TunableRange(description="""
            The amount to multiply the minimum price range for this customer.
            """, tunable_type=float, default=1, minimum=0), 'max_price_adjustment_multiplier': TunableRange(description="""
            The amount to multiply the maximum price range for this customer.
            """, tunable_type=float, default=1, minimum=0)}

    def apply_action(self, sim, situation):
        situation.adjust_price_range(min_multiplier=self.min_price_adjustment_multiplier, max_multiplier=self.max_price_adjustment_multiplier)

class RetailCustomerAction(XevtTriggeredElement):
    FACTORY_TUNABLES = {'customer': TunableEnumEntry(description="""
            The customer participant to which the action is applied.
            """, tunable_type=ParticipantTypeSingleSim, default=ParticipantTypeSingleSim.TargetSim), 'actions': TunableList(description="""
            The actions to apply to the customer.
            """, tunable=TunableVariant(description="""
                The action to apply to the customer.
                """, adjust_browse_time=RetailCustomerAdjustBrowseTime.TunableFactory(description="""
                    Change the browse time of the customer by some multiple of the
                    remaining browse time. This does nothing if the customer isn't
                    already browsing. (i.e. loitering customers won't be affected)
                    """), adjust_total_shop_time=RetailCustomerAdjustTotalShopTime.TunableFactory(description="""
                    Change the total shop time of the customer by some multiple of
                    the remaining shop time.
                    """), adjust_min_max_price_range=RetailCustomerAdjustPriceRange.TunableFactory(description="""
                    Change the min and/or max price range of this customer.
                    """)))}

    def _do_behavior(self):
        customer = self.interaction.get_participant(self.customer)
        if customer is None:
            logger.error('Got a None customer trying to run a RetailCustomerAction element.')
            return False
        situation = RetailUtils.get_retail_customer_situation_from_sim(customer)
        if situation is None:
            logger.warn("Trying to run a customer action on a sim that isn't running a retail situation.")
            return False
        for action in self.actions:
            action.apply_action(customer, situation)

