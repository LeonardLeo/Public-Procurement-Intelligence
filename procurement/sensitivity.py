"""Hypothetical attribution bounds, not measured market concentration."""
from decimal import Decimal
from math import isfinite

def concentration_sensitivity(observed,allocated,hhi,top):
    """Known contribution plus hypothetical allocation of the unassigned amount.

    Lower bound is an infimum with arbitrarily many new suppliers; upper
    bound allocates all unassigned value to the largest identified supplier.
    No assumption about actual ownership or joint-award shares.
    """
    total,known=Decimal(str(observed)),Decimal(str(allocated))
    if not total.is_finite() or not known.is_finite() or total<=0 or not 0<=known<=total:
        raise ValueError("Invalid financial denominator")
    share=float(known/total);unknown=1-share
    if known==0:
        if hhi is not None or top is not None:raise ValueError("No allocated concentration")
        return {"known_value_share":0.,"unassigned_share":1.,"lower_infimum":0.,"upper_scenario":1.,"identified_only_hhi":None}
    if not all(isinstance(x,(float,int)) and not isinstance(x,bool) and isfinite(x) for x in (hhi,top)) or not 0<top<=1 or not top*top-1e-12<=hhi<=top+1e-12:raise ValueError("Invalid concentration statistics")
    lower=share**2*hhi
    upper=lower+2*share*top*unknown+unknown**2
    return {"known_value_share":share,"unassigned_share":unknown,"lower_infimum":lower,"upper_scenario":min(1.,upper),"identified_only_hhi":hhi}

def frozen_scenarios(cohorts):
    out=[]
    for c in cohorts:
        g=c["network"]["network_by_currency"]["GBP"];b=c["network"]["baseline"]["currency_summary"]["GBP"]
        out.append({"day":c["day"],**concentration_sensitivity(g["observed_value"],g["supplier_allocated_value"],b["hhi_allocated_subset"],g["top_supplier_share_allocated"])})
    return out
