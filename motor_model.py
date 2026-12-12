"""Two speed control methods for a DC series motor in steady state."""

from dataclasses import dataclass, replace
from math import isfinite, pi


@dataclass(frozen=True)
class Parameters:
    supply_voltage: float = 400.0
    load_torque: float = 200.0
    motor_resistance: float = 0.75
    duty_cycle: float = 0.5
    armature_current: float = 40.0
    rotational_loss: float = 0.0


@dataclass(frozen=True)
class MethodResult:
    motor_voltage: float
    back_emf: float
    motor_current: float
    supply_current: float
    speed_rpm: float
    angular_speed: float
    load_torque: float
    external_resistance: float
    input_power: float
    developed_power: float
    output_power: float
    horsepower: float
    copper_loss: float
    rotational_loss: float
    external_loss: float
    total_loss: float
    efficiency: float


@dataclass(frozen=True)
class Analysis:
    chopper: MethodResult
    resistance: MethodResult
    savings_w: float
    savings_percent: float
    efficiency_gain: float


def analyze(parameters: Parameters) -> Analysis:
    """Compare both methods at the same motor current, load torque, and speed.

    The report assumes zero rotational loss. A nonzero value is treated as
    a constant loss and subtracted from the developed mechanical power.
    """
    voltage = parameters.supply_voltage
    torque = parameters.load_torque
    resistance = parameters.motor_resistance
    duty = parameters.duty_cycle
    current = parameters.armature_current
    rotational_loss = parameters.rotational_loss

    for label, value in (
        ("DC supply voltage", voltage),
        ("Load torque", torque),
        ("Motor resistance", resistance),
        ("Duty cycle", duty),
        ("Armature current", current),
        ("Rotational loss", rotational_loss),
    ):
        if not isfinite(value):
            raise ValueError(f"{label} must be a finite number.")
    for label, value in (
        ("DC supply voltage", voltage),
        ("Load torque", torque),
        ("Armature current", current),
    ):
        if value <= 0.0:
            raise ValueError(f"{label} must be greater than zero.")
    if not 0.0 < duty <= 1.0:
        raise ValueError("Duty cycle must be greater than 0 and at most 1. Enter 0.5 for 50%.")
    if resistance < 0.0:
        raise ValueError("Motor resistance must be zero or positive.")
    if rotational_loss < 0.0:
        raise ValueError("Rotational loss must be zero or positive.")

    motor_voltage = duty * voltage
    winding_drop = current * resistance
    back_emf = motor_voltage - winding_drop
    if back_emf <= 0.0:
        raise ValueError(
            "For forward motoring, the motor terminal voltage must exceed "
            "the winding voltage drop (Iₐ × Rₘ)."
        )

    # The optional constant rotational loss reduces the shaft power.
    developed_power = back_emf * current
    output_power = developed_power - rotational_loss
    if output_power <= 0.0:
        raise ValueError("Developed mechanical power must exceed rotational loss.")

    # At steady state, shaft power equals load torque times angular speed.
    angular_speed = output_power / torque
    speed_rpm = angular_speed * (30.0 / pi)
    copper_loss = winding_drop * current
    chopper_total_loss = copper_loss + rotational_loss

    # An ideal chopper draws armature current from the source only during its on-time.
    chopper_supply_current = duty * current
    chopper_input = motor_voltage * current

    # The external resistor drops V_DC - V_m to reproduce the same motor voltage.
    # Its heat loss equals the input power saved by using the ideal chopper.
    savings_fraction = 1.0 - duty
    external_drop = savings_fraction * voltage
    external_resistance = external_drop / current
    external_loss = external_drop * current
    resistance_total_loss = chopper_total_loss + external_loss
    resistance_input = voltage * current

    if not all(isfinite(value) for value in (
        output_power,
        speed_rpm,
        chopper_input,
        resistance_input,
        external_resistance,
        resistance_total_loss,
    )) or min(chopper_supply_current, chopper_input, angular_speed) <= 0.0:
        raise ValueError("These values put the results outside the calculation range.")

    chopper = MethodResult(
        motor_voltage=motor_voltage,
        back_emf=back_emf,
        motor_current=current,
        supply_current=chopper_supply_current,
        speed_rpm=speed_rpm,
        angular_speed=angular_speed,
        load_torque=torque,
        external_resistance=0.0,
        input_power=chopper_input,
        developed_power=developed_power,
        output_power=output_power,
        horsepower=output_power / 746.0,
        copper_loss=copper_loss,
        rotational_loss=rotational_loss,
        external_loss=0.0,
        total_loss=chopper_total_loss,
        efficiency=100.0 * (output_power / chopper_input),
    )
    # The matched motor operating point keeps speed, shaft power, and copper loss equal.
    series_resistance = replace(
        chopper,
        supply_current=current,
        external_resistance=external_resistance,
        input_power=resistance_input,
        external_loss=external_loss,
        total_loss=resistance_total_loss,
        efficiency=100.0 * (output_power / resistance_input),
    )
    return Analysis(
        chopper=chopper,
        resistance=series_resistance,
        savings_w=external_loss,
        savings_percent=100.0 * savings_fraction,
        efficiency_gain=chopper.efficiency * savings_fraction,
    )
