"""Demo escrow accounting in integer kopecks, with no transfer of money."""

PLATFORM_FEE_PERCENT = 5
DEFAULT_MENTOR_PERCENT = 20


def money(kopecks):
    rubles, remainder = divmod(kopecks, 100)
    number = f"{rubles:,}".replace(",", " ")
    return f"{number},{remainder:02d} ₽" if remainder else f"{number} ₽"


def estimate(budget, mentor_percent):
    principal = budget * 100
    fee = principal * PLATFORM_FEE_PERCENT // 100
    mentor = principal * mentor_percent // 100
    return {
        "reserved": principal + fee,
        "fee": fee,
        "mentor": mentor,
        "contractor": principal - mentor,
    }


def demo_refund(escrow):
    return {"refunded": escrow["reserved"]}


def demo_release(escrow):
    return {key: escrow[key] for key in ("contractor", "mentor", "fee")}
