"""Physical constants, unit conversions, and IRS depreciation tables."""

# EPA CO2 emission factors
CO2_KG_PER_GALLON_GASOLINE = 8.887    # kg CO2 per gallon gasoline (EPA)
CO2_KG_PER_GALLON_DIESEL = 10.180     # kg CO2 per gallon diesel (EPA)
CO2_KG_PER_GGE_CNG = 6.294           # kg CO2 per gasoline-gallon-equivalent CNG

KG_PER_TONNE = 1000.0

# IRS MACRS half-year convention depreciation rates
# 5-year property (most passenger vehicles, light trucks)
MACRS_5_RATES = [0.2000, 0.3200, 0.1920, 0.1152, 0.1152, 0.0576]

# 7-year property (heavy vehicles, transit buses, some commercial trucks)
MACRS_7_RATES = [0.1429, 0.2449, 0.1749, 0.1249, 0.0893, 0.0892, 0.0893, 0.0445]

# Vehicle GVWR thresholds (lbs)
LIGHT_DUTY_GVWR_MAX = 8500
MEDIUM_DUTY_GVWR_MAX = 26000

# IRS §179 limits (2024)
SECTION_179_ANNUAL_LIMIT_USD = 1_160_000

# Luxury auto depreciation caps (annual, §280F — applies to passenger vehicles ≤ 6,000 lbs GVWR)
LUXURY_AUTO_CAP_YEAR1 = 20_200   # with bonus depreciation
LUXURY_AUTO_CAP_YEAR2 = 19_500
LUXURY_AUTO_CAP_YEAR3 = 11_700
LUXURY_AUTO_CAP_SUBSEQUENT = 6_960

# IRA §30D Commercial Clean Vehicle Credit caps
IRA_COMMERCIAL_CREDIT_LIGHT_DUTY = 7_500
IRA_COMMERCIAL_CREDIT_HEAVY_DUTY = 40_000  # vehicles ≥ 14,001 lbs GVWR

# §30C EVSE credit cap (per location)
EVSE_CREDIT_CAP_COMMERCIAL = 100_000
