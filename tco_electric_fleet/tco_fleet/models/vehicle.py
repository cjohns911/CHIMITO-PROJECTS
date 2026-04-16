"""Vehicle specification models."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class VehicleType(str, Enum):
    SEDAN = "sedan"
    SUV = "suv"
    PICKUP = "pickup"
    VAN = "van"
    CARGO_VAN = "cargo_van"
    TRANSIT_BUS = "transit_bus"


class DrivetrainType(str, Enum):
    BEV = "bev"               # battery electric
    PHEV = "phev"             # plug-in hybrid
    HEV = "hev"               # conventional hybrid
    ICE_GASOLINE = "ice_gasoline"
    ICE_DIESEL = "ice_diesel"
    CNG = "cng"


@dataclass
class VehicleSpec:
    vehicle_id: str
    display_name: str
    vehicle_type: VehicleType
    drivetrain: DrivetrainType
    msrp_usd: float

    # EV-specific
    battery_capacity_kwh: Optional[float] = None
    epa_range_miles: Optional[float] = None
    efficiency_mpkwh: Optional[float] = None      # miles per kWh

    # ICE / PHEV
    efficiency_mpg: Optional[float] = None        # miles per gallon

    # Fraction of miles driven on electricity (1.0 = pure BEV, 0.0 = pure ICE)
    electric_fraction: float = 1.0

    # Physical specs
    gvwr_lbs: float = 5000.0
    payload_lbs: float = 1000.0
    cargo_volume_cuft: Optional[float] = None
    passenger_capacity: Optional[int] = None

    # Warranty
    warranty_battery_years: int = 0
    warranty_battery_miles: int = 0
    warranty_powertrain_years: int = 3
    warranty_powertrain_miles: int = 36000

    # Charging
    charger_level_max: Optional[str] = None       # "L2" or "DCFC"
    onboard_charger_kw: Optional[float] = None

    @property
    def is_electric(self) -> bool:
        return self.drivetrain in (DrivetrainType.BEV, DrivetrainType.PHEV, DrivetrainType.HEV)

    @property
    def is_bev(self) -> bool:
        return self.drivetrain == DrivetrainType.BEV

    @classmethod
    def from_dict(cls, data: dict) -> "VehicleSpec":
        data = dict(data)
        if "vehicle_type" in data:
            data["vehicle_type"] = VehicleType(data["vehicle_type"])
        if "drivetrain" in data:
            data["drivetrain"] = DrivetrainType(data["drivetrain"])
        return cls(**data)
