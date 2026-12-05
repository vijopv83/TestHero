"""Policy-specific decimal examples. All inputs must come from approved independent fixtures."""
from decimal import Decimal, localcontext, ROUND_HALF_UP

def compute(kind, inputs, decimal):
    d=lambda k:decimal(inputs[k],True)
    with localcontext() as ctx:
        ctx.prec=64
        def money(v): return format(v.quantize(Decimal('0.01'),rounding=ROUND_HALF_UP),'f')
        if kind=='net_weight':
            gross,deduction=d('gross'),d('deduction')
            if deduction>gross: raise ValueError('Deduction exceeds gross weight')
            return format(gross-deduction,'f')
        if kind=='remaining_commitment':
            commitment,called=d('commitment'),d('called')
            if called>commitment: raise ValueError('Called exceeds commitment')
            return format(commitment-called,'f')
        if kind=='percentage_allocation':
            rate=d('percentage')
            if rate>100: raise ValueError('Percentage exceeds 100')
            return money(d('base')*rate/100)
        if kind=='simple_interest_actual_365':
            days=d('days')
            if days!=days.to_integral_value(): raise ValueError('Whole days required')
            return money(d('principal')*d('annual_percent')/100*days/365)
        if kind=='gold_ltv_limit':
            gross,deduction,purity,ltv=d('gross'),d('deduction'),d('purity_percent'),d('ltv_percent')
            if deduction>gross or purity>100 or ltv>100: raise ValueError('Invalid gold inputs')
            return money((gross-deduction)*purity/100*d('pure_gold_rate')*ltv/100)
        if kind=='nav_per_unit':
            units=d('units')
            if not units: raise ValueError('Positive units required')
            return money((d('assets')-d('liabilities'))/units)
        if kind=='reconciliation_difference':
            return format(d('ledger')-d('external'),'f')
        if kind=='catchup_principal_percentage':
            pct=d('historical_called_percent')
            if pct>100: raise ValueError('Called percent exceeds 100')
            return money(d('new_commitment')*pct/100)
        if kind=='catchup_interest_actual_365':
            days=d('days')
            if days!=days.to_integral_value(): raise ValueError('Whole days required')
            return money(d('catchup_principal')*d('annual_percent')/100*days/365)
        if kind=='reducing_balance_period_interest':
            days=d('days'); basis=d('day_basis')
            if days!=days.to_integral_value() or basis not in (360,365,366): raise ValueError('Invalid day-count policy')
            return money(d('opening_principal')*d('annual_percent')/100*days/basis)
        if kind=='loan_payment_principal_component':
            payment,interest,fees=d('payment'),d('interest'),d('fees')
            if payment<interest+fees: raise ValueError('Payment does not cover interest and fees under this policy')
            return money(payment-interest-fees)
        if kind=='pro_rata_distribution':
            eligible,total=d('eligible_units'),d('total_eligible_units')
            if not total or eligible>total: raise ValueError('Invalid distribution units')
            return money(d('distributable_amount')*eligible/total)
        if kind=='journal_imbalance':
            return format(d('debits')-d('credits'),'f')
        if kind=='fixed_monthly_installment':
            principal,annual,months=d('principal'),d('annual_percent'),d('months')
            if months!=months.to_integral_value() or not 1<=months<=600 or annual>100: raise ValueError('Invalid fixed monthly loan policy')
            rate=annual/1200
            return money(principal/months if not rate else principal*rate/(1-(1+rate)**(-int(months))))
        if kind=='equalization_principal_share':
            contribution,commitment,total=d('historical_contribution'),d('new_commitment'),d('post_close_total_commitment')
            if not total or commitment>total: raise ValueError('Invalid post-close commitment')
            return money(contribution*commitment/total)
        if kind=='simple_residual_carry':
            residual,carry=d('residual_after_priority_distributions'),d('carry_percent')
            if carry>100:raise ValueError('Invalid carry rate')
            return money(residual*carry/100)
        raise ValueError('Unknown oracle')
