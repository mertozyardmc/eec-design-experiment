# DC Series Motor Speed Control

A Python desktop application that compares two ways to control the speed of a DC series motor driving an elevator. It calculates the operating point for an ideal DC chopper, then sizes the external series resistor needed to reach the same speed at the same load torque. The comparison shows how each method divides its electrical input power between shaft output and losses.

Developed for **EEE 3003 — Electromechanical Energy Conversion**.

## Run locally

Use Python 3.10 or newer with Tkinter available. The application uses the Python standard library, so it requires no pip packages. Run this command from the project folder.

```sh
python app.py
```

On Windows, use `py app.py` if your installation uses the Python launcher. On macOS or Linux, use `python3 app.py` if that is your Python command. To check whether Tkinter is available, run `python -m tkinter` with the same interpreter. A small Tk demo window should open.

## Use the application

1. Enter the operating-point parameters. The application starts with the report values shown below.
2. Select **Calculate** or press Enter. Select **Load Report Values** to restore the default operating point.
3. Use the **Overview** for the common motor speed, shaft output, required resistance, and both power and efficiency charts. The **Results Table** lists numerical results for both methods. **Calculation Steps** shows the formulas with the calculated values.

| Input | Symbol | Report value | Accepted range |
| --- | --- | ---: | --- |
| DC supply voltage | $V_{DC}$ | 400 V | Greater than 0 |
| Load torque | $T_L$ | 200 N·m | Greater than 0 |
| Combined armature and series-field winding resistance | $R_m$ | 0.75 Ω | 0 or greater |
| Chopper duty cycle | $\alpha$ | 0.50 | Greater than 0 and at most 1. Enter 0.50 for 50%. |
| Armature current | $I_a$ | 40 A | Greater than 0 |
| Rotational loss | $P_{rot}$ | 0 W | 0 or greater |

Choose a load torque and armature current that correspond to the same operating point of the motor. The model takes both as inputs. Forward motoring requires positive back EMF and positive shaft output.

## Report operating point

| Output | Ideal chopper | Series resistance |
| --- | ---: | ---: |
| Motor terminal voltage | 200 V | 200 V |
| Back EMF | 170 V | 170 V |
| Average supply current | 20 A | 40 A |
| Motor speed | 324.68 rpm | 324.68 rpm |
| Required external series resistance | 0 Ω | 5 Ω |
| Electrical input power | 8.00 kW | 16.00 kW |
| Mechanical shaft output | 6.80 kW (9.12 hp) | 6.80 kW (9.12 hp) |
| Winding copper loss | 1.20 kW | 1.20 kW |
| External resistor loss | 0 kW | 8.00 kW |
| Total power loss | 1.20 kW | 9.20 kW |
| System efficiency | 85.0% | 42.5% |

At this operating point, the ideal chopper requires **50% less electrical input power** for the same shaft output. The efficiency difference is **42.5 percentage points**.

## Calculation model

The model uses steady-state operation, an ideal chopper, negligible motor current ripple, and negligible armature reaction. The report sets rotational loss to zero. When a positive rotational loss is entered, the app subtracts it as a constant power loss for both methods.

**Ideal chopper.** The duty cycle sets the average motor voltage $V_m = \alpha V_{DC}$. Back EMF is $E_a = V_m - I_aR_m$. The ideal chopper draws an average supply current of $\alpha I_a$, giving input power $P_{in,A} = \alpha V_{DC}I_a$.

**Series resistance.** At the same motor speed and load torque, the model uses the same armature current and back EMF. The external resistor drops the difference between the supply voltage and motor terminal voltage.

$$
R_{ext} = \frac{V_{DC}-E_a}{I_a} - R_m
        = \frac{(1-\alpha)V_{DC}}{I_a}
$$

The supply current is $I_a$, so input power is $P_{in,B}=V_{DC}I_a$. The resistor dissipates $P_{ext}=I_a^2R_{ext}$ as heat. At full duty cycle ($\alpha=1$), the required external resistance is zero and both methods have the same input power and efficiency.

**Mechanical output and efficiency.** For both methods, winding copper loss is $P_{cu} = I_a^2R_m$. The shaft power, speed, and efficiency follow from the power balance.

$$
\begin{aligned}
P_{out} &= E_a I_a - P_{rot} \\
\omega_m &= \frac{P_{out}}{T_L} \\
n &= \frac{60\omega_m}{2\pi} \\
\eta &= 100\frac{P_{out}}{P_{in}}\%
\end{aligned}
$$

The horsepower conversion uses 746 W per hp. The model covers steady-state forward motoring. Startup, acceleration, braking, and switching transients are outside its scope.

## Project files

| File | Role |
| --- | --- |
| `app.py` | Tkinter interface, input controls, charts, and result views |
| `motor_model.py` | Input validation, operating-point calculations, and result data |
| `.gitignore` | Excludes Python bytecode and local virtual environments |

## References

The [design report](EEC_Design_Experiment_Solution.pdf) contains the original problem setup and calculations.

P. C. Sen, *Principles of Electric Machines and Power Electronics*, 3rd ed., Chapter 4, “DC Machines,” Problem 4.47, p. 199.
Burak Şen-220702022
Mert Özyardımcı-220702043
