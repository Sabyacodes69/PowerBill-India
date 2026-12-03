
"""
PowerBill India - Electricity Tariff Calculation Engine

Features:
    1. Progressive electricity tariff slab calculation
    2. Flat-rate tariff support
    3. Fixed charges
    4. Demand charges
    5. Electricity duty
    6. Fuel adjustment charges
    7. Optional ToD consumption rates
    8. Optional custom charges
    9. Decimal-based financial calculations

IMPORTANT:
    Only use tariffs that have been verified, approved and are effective
    for the selected billing date.

    This engine does not invent tariff rates.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Any


# ---------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")
PAISE = Decimal("0.01")


# ---------------------------------------------------------
# DECIMAL HELPERS
# ---------------------------------------------------------

def to_decimal(value: Any, default: Decimal = ZERO) -> Decimal:
    """Safely convert a value into Decimal."""

    if value is None:
        return default

    try:
        return Decimal(str(value))
    except Exception:
        raise ValueError(f"Invalid numeric value: {value}")


def money(value: Decimal) -> Decimal:
    """Round money to two decimal places."""

    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def get_value(obj: Any, key: str, default: Any = None) -> Any:
    """Read values from dictionaries, Pydantic models or ORM objects."""

    if obj is None:
        return default

    if isinstance(obj, dict):
        return obj.get(key, default)

    return getattr(obj, key, default)


# ---------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------

def validate_readings(
    previous_reading: Any,
    current_reading: Any
) -> tuple[Decimal, Decimal, Decimal]:

    previous = to_decimal(previous_reading)
    current = to_decimal(current_reading)

    if previous < ZERO or current < ZERO:
        raise ValueError("Meter readings cannot be negative.")

    if current < previous:
        raise ValueError(
            "Current meter reading cannot be lower than previous reading. "
            "Meter rollover must be handled separately."
        )

    consumption = current - previous

    return previous, current, consumption


# ---------------------------------------------------------
# PROGRESSIVE SLAB CALCULATION
# ---------------------------------------------------------

def calculate_progressive_slab(
    consumption: Decimal,
    slabs: list
) -> tuple[Decimal, list]:

    if consumption < ZERO:
        raise ValueError("Consumption cannot be negative.")

    if not slabs:
        raise ValueError("No tariff slabs are configured.")

    normalized_slabs = []

    for slab in slabs:

        minimum = to_decimal(get_value(slab, "min_units"))
        maximum_value = get_value(slab, "max_units")
        maximum = (
            None if maximum_value is None
            else to_decimal(maximum_value)
        )

        rate = to_decimal(get_value(slab, "rate_per_unit"))

        if minimum < ZERO or rate < ZERO:
            raise ValueError("Invalid tariff slab configuration.")

        if maximum is not None and maximum <= minimum:
            raise ValueError("Tariff slab maximum must exceed minimum.")

        normalized_slabs.append({
            "min_units": minimum,
            "max_units": maximum,
            "rate": rate
        })

    normalized_slabs.sort(key=lambda item: item["min_units"])

    # Validate slab coverage and continuity.
    if normalized_slabs[0]["min_units"] != ZERO:
        raise ValueError("Tariff slabs must start at zero units.")

    for index, slab in enumerate(normalized_slabs):

        if index == len(normalized_slabs) - 1:
            if slab["max_units"] is not None:
                raise ValueError(
                    "The final tariff slab must have no upper limit."
                )
        else:
            next_slab = normalized_slabs[index + 1]

            if slab["max_units"] != next_slab["min_units"]:
                raise ValueError(
                    "Tariff slabs contain a gap or overlap."
                )

    remaining = consumption
    energy_charge = ZERO
    breakdown = []

    for slab in normalized_slabs:

        if remaining <= ZERO:
            break

        lower = slab["min_units"]
        upper = slab["max_units"]
        rate = slab["rate"]

        slab_capacity = (
            remaining
            if upper is None
            else upper - lower
        )

        units = min(remaining, slab_capacity)

        if units <= ZERO:
            continue

        charge = units * rate

        energy_charge += charge
        remaining -= units

        breakdown.append({
            "from_units": str(lower),
            "to_units": (
                str(upper) if upper is not None else "Unlimited"
            ),
            "units_consumed": money(units),
            "rate_per_unit": money(rate),
            "charge": money(charge)
        })

    if remaining > ZERO:
        raise ValueError(
            "Configured tariff slabs do not cover the full consumption."
        )

    return money(energy_charge), breakdown


# ---------------------------------------------------------
# FLAT RATE CALCULATION
# ---------------------------------------------------------

def calculate_flat_rate(
    consumption: Decimal,
    rate_per_unit: Any
) -> tuple[Decimal, list]:

    rate = to_decimal(rate_per_unit)

    if rate < ZERO:
        raise ValueError("Rate per unit cannot be negative.")

    charge = consumption * rate

    breakdown = [{
        "units_consumed": money(consumption),
        "rate_per_unit": money(rate),
        "charge": money(charge)
    }]

    return money(charge), breakdown


# ---------------------------------------------------------
# TIME OF DAY (TOD) CALCULATION
# ---------------------------------------------------------

def calculate_tod_charge(
    tod_consumption: Optional[dict],
    tod_rates: Optional[dict]
) -> tuple[Decimal, list]:

    if not tod_consumption:
        return ZERO, []

    if not tod_rates:
        raise ValueError(
            "ToD consumption was supplied, but this tariff has no "
            "verified ToD rates configured."
        )

    total_charge = ZERO
    breakdown = []

    for period, units_value in tod_consumption.items():

        units = to_decimal(units_value)

        if units < ZERO:
            raise ValueError("ToD consumption cannot be negative.")

        if period not in tod_rates:
            raise ValueError(
                f"No tariff rate configured for ToD period: {period}"
            )

        rate = to_decimal(tod_rates[period])

        if rate < ZERO:
            raise ValueError("ToD rate cannot be negative.")

        charge = units * rate
        total_charge += charge

        breakdown.append({
            "period": period,
            "units": money(units),
            "rate_per_unit": money(rate),
            "charge": money(charge)
        })

    return money(total_charge), breakdown


# ---------------------------------------------------------
# CUSTOM CHARGES
# ---------------------------------------------------------

def calculate_custom_charges(
    custom_charges: Optional[Any],
    energy_charge: Decimal
) -> dict:

    result = {
        "enabled": False,
        "meter_rent": ZERO,
        "additional_charge": ZERO,
        "fixed_percentage": ZERO,
        "percentage_charge": ZERO,
        "total": ZERO
    }

    if not custom_charges:
        return result

    enabled = get_value(custom_charges, "enabled", False)

    if not enabled:
        return result

    meter_rent = to_decimal(
        get_value(custom_charges, "meter_rent", ZERO)
    )

    additional_charge = to_decimal(
        get_value(custom_charges, "additional_charge", ZERO)
    )

    fixed_percentage = to_decimal(
        get_value(custom_charges, "fixed_percentage", ZERO)
    )

    if min(meter_rent, additional_charge, fixed_percentage) < ZERO:
        raise ValueError("Custom charges cannot be negative.")

    if fixed_percentage > HUNDRED:
        raise ValueError("Custom percentage cannot exceed 100%.")

    percentage_charge = (
        energy_charge * fixed_percentage / HUNDRED
    )

    total = (
        meter_rent
        + additional_charge
        + percentage_charge
    )

    result.update({
        "enabled": True,
        "meter_rent": money(meter_rent),
        "additional_charge": money(additional_charge),
        "fixed_percentage": fixed_percentage,
        "percentage_charge": money(percentage_charge),
        "total": money(total)
    })

    return result


# ---------------------------------------------------------
# MAIN ELECTRICITY BILL CALCULATION
# ---------------------------------------------------------

def calculate_electricity_bill(
    tariff: Any,
    previous_reading: Any,
    current_reading: Any,
    tod_consumption: Optional[dict] = None,
    custom_charges: Optional[Any] = None,
    sanctioned_load: Optional[Any] = None,
    contract_demand: Optional[Any] = None,
    power_factor: Optional[Any] = None
) -> dict:

    """
    Calculate an estimated electricity bill.

    Parameters:
        tariff:
            Approved tariff ORM object.

        previous_reading:
            Previous meter reading.

        current_reading:
            Current meter reading.

        tod_consumption:
            Optional dictionary, e.g.
            {
                "normal": 100,
                "peak": 20,
                "off_peak": 30
            }

        custom_charges:
            Optional dictionary or schema object:
            {
                "enabled": True,
                "meter_rent": 20,
                "additional_charge": 100,
                "fixed_percentage": 5
            }

        sanctioned_load:
            Optional sanctioned load in kW.

        contract_demand:
            Optional contract demand in kVA.

        power_factor:
            Optional power factor.

    Returns:
        Detailed estimated bill breakdown.
    """

    # -----------------------------------------------------
    # 1. VALIDATE METER READINGS
    # -----------------------------------------------------

    previous, current, consumption = validate_readings(
        previous_reading,
        current_reading
    )

    # -----------------------------------------------------
    # 2. ENERGY CHARGE
    # -----------------------------------------------------

    slabs = get_value(tariff, "slabs", [])

    flat_rate = get_value(tariff, "rate_per_unit")

    if slabs:
        energy_charge, slab_breakdown = calculate_progressive_slab(
            consumption,
            slabs
        )

    elif flat_rate is not None:
        energy_charge, slab_breakdown = calculate_flat_rate(
            consumption,
            flat_rate
        )

    else:
        raise ValueError(
            "Tariff has neither configured slabs nor a flat rate."
        )

    # -----------------------------------------------------
    # 3. TOD CHARGE
    # -----------------------------------------------------

    metadata = get_value(tariff, "tariff_metadata", {}) or {}

    tod_rates = metadata.get("tod_rates", {})

    tod_charge, tod_breakdown = calculate_tod_charge(
        tod_consumption,
        tod_rates
    )

    if tod_consumption:

        tod_total_units = sum(
            to_decimal(value)
            for value in tod_consumption.values()
        )

        if tod_total_units != consumption:
            raise ValueError(
                "Total ToD consumption must equal meter consumption."
            )

        # ToD rates replace the standard energy charge.
        energy_charge = tod_charge
        slab_breakdown = []

    # -----------------------------------------------------
    # 4. FIXED CHARGE
    # -----------------------------------------------------

    fixed_charge = to_decimal(
        get_value(tariff, "fixed_charge", ZERO)
    )

    # -----------------------------------------------------
    # 5. DEMAND CHARGE
    # -----------------------------------------------------

    demand_rate = to_decimal(
        get_value(tariff, "demand_charge", ZERO)
    )

    demand_charge = ZERO

    if contract_demand is not None:
        demand_charge = (
            to_decimal(contract_demand) * demand_rate
        )

    elif sanctioned_load is not None:
        demand_charge = (
            to_decimal(sanctioned_load) * demand_rate
        )

    # -----------------------------------------------------
    # 6. FUEL ADJUSTMENT CHARGE
    # -----------------------------------------------------

    fuel_adjustment_rate = to_decimal(
        get_value(tariff, "fuel_adjustment_charge", ZERO)
    )

    fuel_adjustment_charge = (
        consumption * fuel_adjustment_rate
    )

    # -----------------------------------------------------
    # 7. ELECTRICITY DUTY
    # -----------------------------------------------------

    electricity_duty_percent = to_decimal(
        get_value(tariff, "electricity_duty_percent", ZERO)
    )

    if electricity_duty_percent < ZERO:
        raise ValueError("Electricity duty cannot be negative.")

    duty_base = (
        energy_charge
        + fixed_charge
        + demand_charge
        + fuel_adjustment_charge
    )

    electricity_duty = (
        duty_base * electricity_duty_percent / HUNDRED
    )

    # -----------------------------------------------------
    # 8. POWER FACTOR VALIDATION
    # -----------------------------------------------------

    pf_minimum = get_value(tariff, "pf_minimum")

    pf_adjustment = ZERO

    if power_factor is not None and pf_minimum is not None:

        actual_pf = to_decimal(power_factor)
        minimum_pf = to_decimal(pf_minimum)

        if actual_pf <= ZERO or actual_pf > ONE:
            raise ValueError(
                "Power factor must be greater than 0 and at most 1."
            )

        if actual_pf < minimum_pf:
            pf_config = metadata.get("power_factor", {})

            penalty_rate = to_decimal(
                pf_config.get("penalty_percentage", ZERO)
            )

            if penalty_rate > ZERO:
                pf_adjustment = (
                    duty_base * penalty_rate / HUNDRED
                )

    # -----------------------------------------------------
    # 9. CUSTOM CHARGES
    # -----------------------------------------------------

    custom = calculate_custom_charges(
        custom_charges,
        energy_charge
    )

    # -----------------------------------------------------
    # 10. SUBSIDY / REBATE
    # -----------------------------------------------------

    # No subsidy or rebate is assumed automatically.
    # Add it only when the verified tariff configuration
    # explicitly provides the applicable calculation rules.

    subsidy = ZERO
    rebate = ZERO

    # -----------------------------------------------------
    # 11. FINAL BILL
    # -----------------------------------------------------

    official_subtotal = (
        energy_charge
        + fixed_charge
        + demand_charge
        + fuel_adjustment_charge
        + electricity_duty
        + pf_adjustment
    )

    total_custom_charges = to_decimal(custom["total"])

    gross_bill = (
        official_subtotal
        + total_custom_charges
    )

    net_bill = gross_bill - subsidy - rebate

    if net_bill < ZERO:
        net_bill = ZERO

    # -----------------------------------------------------
    # 12. RESPONSE
    # -----------------------------------------------------

    return {
        "calculation_status": "SUCCESS",

        "meter_readings": {
            "previous_reading": money(previous),
            "current_reading": money(current),
            "total_consumption": money(consumption),
            "unit": "kWh"
        },

        "energy_charges": {
            "energy_charge": money(energy_charge),
            "slab_breakdown": slab_breakdown,
            "tod_breakdown": tod_breakdown
        },

        "official_charges": {
            "fixed_charge": money(fixed_charge),
            "demand_charge": money(demand_charge),
            "fuel_adjustment_charge": money(
                fuel_adjustment_charge
            ),
            "electricity_duty_percent": money(
                electricity_duty_percent
            ),
            "electricity_duty": money(electricity_duty),
            "power_factor_adjustment": money(pf_adjustment)
        },

        "custom_charges": custom,

        "discounts": {
            "subsidy": money(subsidy),
            "rebate": money(rebate)
        },

        "bill_summary": {
            "official_subtotal": money(official_subtotal),
            "custom_charges_total": money(total_custom_charges),
            "gross_bill": money(gross_bill),
            "total_discount": money(subsidy + rebate),
            "estimated_bill_amount": money(net_bill),
            "currency": "INR"
        },

        "disclaimer": (
            "This is an estimated bill based on the configured tariff. "
            "The final payable amount may differ from the actual "
            "electricity provider bill."
        )
    }
