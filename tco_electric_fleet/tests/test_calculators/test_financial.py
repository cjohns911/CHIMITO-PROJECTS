"""Tests for financial utility functions."""

import pytest
from tco_fleet.utils.financial import npv, irr, annuity_pv, loan_schedule, yearly_loan_summary


class TestNPV:
    def test_zero_rate(self):
        flows = [100.0, 100.0, 100.0]
        assert npv(flows, 0.0) == pytest.approx(300.0)

    def test_positive_rate(self):
        flows = [100.0, 100.0]
        result = npv(flows, 0.10)
        expected = 100 / 1.1 + 100 / 1.21
        assert result == pytest.approx(expected, rel=1e-6)

    def test_invalid_rate(self):
        with pytest.raises(ValueError):
            npv([100], -1.0)

    def test_empty_flows(self):
        assert npv([], 0.05) == 0.0


class TestAnnuityPV:
    def test_zero_rate(self):
        assert annuity_pv(100.0, 0.0, 5) == pytest.approx(500.0)

    def test_standard(self):
        pv = annuity_pv(500.0, 0.06 / 12, 60)
        assert pv == pytest.approx(25862.78, abs=1.0)


class TestLoanSchedule:
    def test_zero_principal(self):
        assert loan_schedule(0.0, 0.05, 12) == []

    def test_total_payments(self):
        schedule = loan_schedule(20000.0, 0.06, 60)
        assert len(schedule) == 60
        # All payments should be roughly equal
        payments = [row[0] for row in schedule]
        assert max(payments) - min(payments) < 0.02

    def test_balance_zero_at_end(self):
        schedule = loan_schedule(10000.0, 0.05, 36)
        final_balance = schedule[-1][3]
        assert final_balance == pytest.approx(0.0, abs=0.01)

    def test_principal_plus_interest_equals_payment(self):
        schedule = loan_schedule(15000.0, 0.07, 48)
        for payment, principal, interest, _ in schedule:
            assert payment == pytest.approx(principal + interest, abs=0.01)


class TestYearlyLoanSummary:
    def test_year_1(self):
        schedule = loan_schedule(12000.0, 0.06, 36)
        pmt, prin, interest, balance = yearly_loan_summary(schedule, 1)
        assert pmt > 0
        assert interest > 0
        assert prin > 0
        assert balance < 12000.0

    def test_beyond_term(self):
        schedule = loan_schedule(12000.0, 0.06, 24)
        pmt, prin, interest, balance = yearly_loan_summary(schedule, 5)
        assert pmt == 0.0
        assert balance == 0.0


# fix typo in test
TestYearlyLoanSummary.test_year_1.__doc__ = "Test year 1 summary values"
