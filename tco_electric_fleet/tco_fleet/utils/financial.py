"""Financial math helpers: NPV, IRR, loan amortization, annuity."""

from typing import List, Tuple


def npv(cash_flows: List[float], rate: float) -> float:
    """Net present value of cash flows, discounted at `rate` per period.

    cash_flows[0] is the Year-1 outflow (end-of-period convention).
    """
    if rate <= -1:
        raise ValueError("Discount rate must be > -1")
    return sum(cf / (1 + rate) ** (t + 1) for t, cf in enumerate(cash_flows))


def irr(cash_flows: List[float], guess: float = 0.10, tol: float = 1e-8, max_iter: int = 1000) -> float:
    """Internal rate of return using Newton-Raphson.

    Returns the rate r such that NPV(cash_flows, r) == 0.
    Raises ValueError if convergence fails.
    """
    rate = guess
    for _ in range(max_iter):
        f = sum(cf / (1 + rate) ** (t + 1) for t, cf in enumerate(cash_flows))
        df = sum(-(t + 1) * cf / (1 + rate) ** (t + 2) for t, cf in enumerate(cash_flows))
        if df == 0:
            break
        new_rate = rate - f / df
        if abs(new_rate - rate) < tol:
            return new_rate
        rate = new_rate
    raise ValueError("IRR did not converge")


def annuity_pv(payment: float, rate: float, periods: int) -> float:
    """Present value of an annuity of `payment` per period."""
    if rate == 0:
        return payment * periods
    return payment * (1 - (1 + rate) ** -periods) / rate


def loan_schedule(
    principal: float,
    annual_rate: float,
    term_months: int,
) -> List[Tuple[float, float, float, float]]:
    """Full amortization schedule.

    Returns a list of (payment, principal_portion, interest_portion, remaining_balance)
    for each month from 1 to term_months.
    """
    if term_months == 0 or principal == 0:
        return []

    monthly_rate = annual_rate / 12

    if monthly_rate == 0:
        monthly_payment = principal / term_months
    else:
        monthly_payment = principal * monthly_rate / (1 - (1 + monthly_rate) ** -term_months)

    schedule = []
    balance = principal
    for _ in range(term_months):
        interest = balance * monthly_rate
        principal_portion = monthly_payment - interest
        balance -= principal_portion
        balance = max(balance, 0.0)  # avoid floating-point negative at final period
        schedule.append((monthly_payment, principal_portion, interest, balance))

    return schedule


def yearly_loan_summary(
    schedule: List[Tuple[float, float, float, float]],
    year: int,
) -> Tuple[float, float, float, float]:
    """Aggregate monthly schedule entries for a given year (1-indexed).

    Returns (total_payment, total_principal, total_interest, end_of_year_balance).
    """
    start = (year - 1) * 12
    end = year * 12
    year_rows = schedule[start:end]
    if not year_rows:
        return 0.0, 0.0, 0.0, 0.0
    total_payment = sum(r[0] for r in year_rows)
    total_principal = sum(r[1] for r in year_rows)
    total_interest = sum(r[2] for r in year_rows)
    end_balance = year_rows[-1][3]
    return total_payment, total_principal, total_interest, end_balance
