# Decompiled with unpyc3
from sims4.tuning.tunable import HasTunableSingletonFactory, AutoFactoryInit, TunableVariant
import sims4.log
from interactions.payment.payment_cost import PaymentAmount, PaymentAmountUpTo, PaymentBills, PaymentCatalogValue, PaymentCurrentValue, PaymentBaseRetailValue, PaymentBaseDiningBill, PaymentBusinessAmount, PaymentDialog, PaymentFromLiability, PaymentUtility, PaymentMarketplaceListing, PaymentFashionMarketplaceListing, PaymentStatisticOnSim, PaymentMultiServing, PaymentNonHousingCosts, PaymentHousingCosts, PaymentSmallBusinessFee, ScandalSecretCosts
from interactions.payment.payment_source import get_tunable_payment_source_variant
from snippets import define_snippet
from tunable_multiplier import TunableMultiplier
logger = sims4.log.Logger('Payment', default_owner='rmccord')

class Payment(HasTunableSingletonFactory, AutoFactoryInit):
    FACTORY_TUNABLES = {'payment_cost': TunableVariant(description="""
            The type of payment, which defines the payment amount.
            """, amount=PaymentAmount.TunableFactory(), amount_up_to=PaymentAmountUpTo.TunableFactory(), bills=PaymentBills.TunableFactory(), catalog_value=PaymentCatalogValue.TunableFactory(), current_value=PaymentCurrentValue.TunableFactory(), base_retail_value=PaymentBaseRetailValue.TunableFactory(), dining_meal_cost=PaymentBaseDiningBill.TunableFactory(), business_amount=PaymentBusinessAmount.TunableFactory(), input_dialog=PaymentDialog.TunableFactory(), liability=PaymentFromLiability.TunableFactory(), housing_costs=PaymentHousingCosts.TunableFactory(), non_housing_costs=PaymentNonHousingCosts.TunableFactory(), object_marketplace_listing=PaymentMarketplaceListing.TunableFactory(), object_fashion_marketplace_listing=PaymentFashionMarketplaceListing.TunableFactory(), statistic_on_sim=PaymentStatisticOnSim.TunableFactory(), utility=PaymentUtility.TunableFactory(), multi_serving=PaymentMultiServing.TunableFactory(), small_business_fee=PaymentSmallBusinessFee.TunableFactory(), scandal_secrets_cost=ScandalSecretCosts.TunableFactory(), default='amount'), 'payment_source': get_tunable_payment_source_variant(description="""
            The source of the funds.
            """), 'cost_modifiers': TunableMultiplier.TunableFactory(description="""
            A tunable list of test sets and associated multipliers to apply to
            the total cost of this payment.
            """)}

    def get_simoleon_delta(self, resolver, override_amount=None):
        (amount, fund_source) = self.payment_cost.get_simoleon_delta(resolver, self.payment_source, self.cost_modifiers)
        if self.payment_source.require_full_amount or self.payment_source.advertise_simoleon_delta:
            return (amount, fund_source)
        else:
            return (0, fund_source)

    def try_deduct_payment(self, resolver, sim, fail_callback=None):
        success = self.payment_cost.try_deduct_payment(resolver, sim, fail_callback, self.payment_source, self.cost_modifiers)
        if not success and fail_callback:
            fail_callback()
        return success

    def get_cost_string(self):
        return self.payment_source.get_cost_string()

    def get_gain_string(self):
        return self.payment_source.get_gain_string()

(TunablePaymentReference, TunablePaymentSnippet) = define_snippet('payment', Payment.TunableFactory())
