"""Tkinter dashboard for DC series motor operating-point analysis."""

import tkinter as tk
from tkinter import ttk

from motor_model import Parameters, analyze


BG = "#F1F5F9"
SURFACE = "#FFFFFF"
TEXT = "#17293A"
MUTED = "#536679"
BORDER = "#D8E2EC"
NAVY = "#102638"
TEAL = "#08775F"
TEAL_LIGHT = "#E7F5F0"
RED = "#A62D32"
AMBER = "#8A580C"
FONT = "Segoe UI"

# Each field links a model parameter to its label, unit and equation symbol.
FIELDS = (
    ("supply_voltage", "DC supply voltage", "V", "Vdc"),
    ("load_torque", "Load torque", "N·m", "Tₗ"),
    ("motor_resistance", "Total winding resistance", "Ω", "Rₘ"),
    ("duty_cycle", "Duty cycle", "0–1", "α"),
    ("armature_current", "Armature current", "A", "Iₐ"),
    ("rotational_loss", "Rotational loss", "W", "Pᵣₒₜ"),
)
POWER_SEGMENTS = (
    ("output_power", "Mechanical output", "#19846E"),
    ("copper_loss", "Copper loss", "#D39A4B"),
    ("external_loss", "Resistor loss", "#676DB2"),
    ("rotational_loss", "Rotational loss", "#9BAABA"),
)
RESULT_ROWS = (
    ("motor_voltage", "Motor terminal voltage", "V"),
    ("back_emf", "Back EMF", "V"),
    ("motor_current", "Motor current", "A"),
    ("supply_current", "Average supply current", "A"),
    ("load_torque", "Load torque", "N·m"),
    ("angular_speed", "Angular speed", "rad/s"),
    ("speed_rpm", "Motor speed", "rpm"),
    ("external_resistance", "Required external resistance", "Ω"),
    ("input_power", "Electrical input power", "kW"),
    ("developed_power", "Developed mechanical power", "kW"),
    ("output_power", "Mechanical output power", "kW"),
    ("horsepower", "Mechanical output power", "hp"),
    ("copper_loss", "Winding copper loss", "kW"),
    ("rotational_loss", "Rotational loss", "kW"),
    ("external_loss", "External resistor loss", "kW"),
    ("total_loss", "Total power loss", "kW"),
    ("efficiency", "System efficiency", "%"),
)


def number(value, decimals=2):
    """Format a result with English decimal and grouping separators."""
    if value and (abs(value) < 10 ** -decimals or abs(value) >= 1e9):
        return f"{value:.2e}"
    formatted = f"{value:,.{decimals}f}"
    if decimals:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted


def kw(value):
    return f"{number(value / 1000)} kW"


def label(parent, text="", size=14, color=TEXT, background=SURFACE, bold=False, **kwargs):
    weight = "bold" if bold else "normal"
    return tk.Label(
        parent, text=text, font=(FONT, -size, weight), fg=color, bg=background,
        anchor="w", justify="left", **kwargs,
    )


def panel(parent, **kwargs):
    return tk.Frame(
        parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, **kwargs,
    )


class MotorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("EEE 3003 · DC Series Motor Analysis")
        self.root.configure(bg=BG)
        self.root.geometry("1220x790")
        self.root.minsize(970, 710)
        self.values = {}
        self.entries = {}
        self.result = None
        self.calculated_inputs = ()
        self.loading_defaults = False
        self.setup_styles()
        self.build_interface()
        self.load_defaults()
        self.root.bind("<Return>", self.calculate)

    def setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Results.TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure(
            "Results.TNotebook.Tab", background="#E4ECF3", foreground=MUTED,
            font=(FONT, -13, "bold"), padding=(19, 9), borderwidth=0,
        )
        style.map(
            "Results.TNotebook.Tab",
            background=[("selected", TEAL), ("active", "#D7E6EE")],
            foreground=[("selected", SURFACE)],
        )
        style.configure(
            "Results.Treeview", background=SURFACE, fieldbackground=SURFACE,
            foreground=TEXT, rowheight=29, borderwidth=0, font=(FONT, -13),
        )
        style.configure(
            "Results.Treeview.Heading", background="#E8F0F6", foreground=TEXT,
            borderwidth=0, font=(FONT, -13, "bold"), padding=(8, 8),
        )
        style.map("Results.Treeview", background=[("selected", "#D8EEE8")], foreground=[("selected", TEXT)])
        style.configure(
            "Action.TButton", font=(FONT, -14, "bold"), background=TEAL,
            foreground=SURFACE, borderwidth=1, bordercolor=TEAL, padding=(10, 8),
        )
        style.map("Action.TButton", background=[("pressed", "#065340"), ("active", "#096651")])
        style.configure(
            "Reset.TButton", font=(FONT, -13), background=SURFACE,
            foreground=TEAL, borderwidth=1, bordercolor=BORDER, padding=(10, 6),
        )
        style.map("Reset.TButton", background=[("active", TEAL_LIGHT)])

    def build_interface(self):
        header = tk.Frame(self.root, bg=NAVY, padx=23, pady=15)
        header.pack(fill="x")
        symbol = tk.Canvas(header, width=50, height=50, bg=NAVY, bd=0, highlightthickness=0)
        symbol.pack(side="left", padx=(0, 14))
        symbol.create_rectangle(2, 2, 48, 48, fill="#18384A", outline="#345D6A")
        symbol.create_line(12, 31, 19, 31, 19, 19, 30, 19, 30, 31, 38, 31,
                           fill="#86E0C2", width=3, capstyle="round", joinstyle="round")
        title_group = tk.Frame(header, bg=NAVY)
        title_group.pack(side="left", fill="x", expand=True)
        label(
            title_group, "EEE 3003  /  Electromechanical Energy Conversion",
            size=12, color="#9CD7C8", background=NAVY, bold=True,
        ).pack(fill="x")
        label(
            title_group, "DC Series Motor Speed Control", size=26,
            color=SURFACE, background=NAVY, bold=True,
        ).pack(fill="x", pady=(2, 0))

        workspace = tk.Frame(self.root, bg=BG)
        workspace.pack(fill="both", expand=True, padx=20, pady=17)
        workspace.columnconfigure(1, weight=1)
        workspace.rowconfigure(0, weight=1)
        self.build_inputs(workspace)

        results = tk.Frame(workspace, bg=BG)
        results.grid(row=0, column=1, sticky="nsew", padx=(16, 0))
        heading = tk.Frame(results, bg=BG)
        heading.pack(fill="x", pady=(0, 11))
        label(
            heading, "Control Method Comparison", size=22, bold=True, background=BG,
        ).pack(side="left")
        self.status = label(heading, size=12, color=TEAL, background=BG, bold=True)
        self.status.pack(side="right")
        self.tabs = ttk.Notebook(results, style="Results.TNotebook")
        self.tabs.pack(fill="both", expand=True)
        self.tabs.enable_traversal()
        self.build_overview()
        self.build_results_table()
        self.build_equations()

    def build_inputs(self, parent):
        sidebar = panel(parent, padx=15, pady=13)
        sidebar.grid(row=0, column=0, sticky="ns")
        label(sidebar, "Operating Point", size=20, bold=True).pack(fill="x", pady=(0, 6))
        for field, title, unit, symbol in FIELDS:
            row = tk.Frame(sidebar, bg=SURFACE)
            row.pack(fill="x", pady=(0, 4))
            label(row, f"{title}  ({symbol})", size=13, bold=True).pack(fill="x", pady=(0, 1))
            value = tk.StringVar(self.root)
            value.trace_add("write", self.inputs_changed)
            self.values[field] = value
            control = tk.Frame(
                row, bg="#F8FAFC", highlightthickness=1, highlightbackground=BORDER,
            )
            control.pack(fill="x")
            entry = tk.Entry(
                control, textvariable=value, width=20, bg="#F8FAFC",
                fg=TEXT, insertbackground=TEXT, bd=0, relief="flat",
                font=(FONT, -15), highlightthickness=0,
            )
            entry.pack(side="left", ipady=2, padx=(8, 0))
            self.entries[field] = entry
            entry.bind("<FocusIn>", lambda event, frame=control: frame.configure(highlightbackground=TEAL))
            entry.bind("<FocusOut>", lambda event, frame=control: frame.configure(highlightbackground=BORDER))
            label(
                control, unit, size=12, color=MUTED, background="#F8FAFC",
                width=5,
            ).pack(side="right", padx=(4, 7))

        ttk.Button(
            sidebar, text="Calculate", style="Action.TButton", command=self.calculate,
        ).pack(fill="x", pady=(5, 5))
        ttk.Button(
            sidebar, text="Load Report Values", style="Reset.TButton", command=self.load_defaults,
        ).pack(fill="x")
        feedback = tk.Frame(sidebar, bg=SURFACE)
        feedback.pack(side="bottom", fill="x", pady=(10, 0))
        self.error = label(feedback, size=13, color=RED, background="#FFF2F1", wraplength=214, padx=8, pady=5)
        self.input_help = tk.Frame(feedback, bg=SURFACE)
        self.input_help.pack(fill="x")
        tk.Frame(self.input_help, bg=BORDER, height=1).pack(fill="x", pady=(0, 8))
        label(self.input_help, "Input Guide", size=12, bold=True).pack(fill="x")
        label(
            self.input_help, "Enter 0.5 for a 50% duty cycle.",
            size=12, color=MUTED, wraplength=238,
        ).pack(fill="x", pady=(2, 0))
        label(
            self.input_help, "Use torque and current from the same operating point.",
            size=12, color=MUTED, wraplength=238,
        ).pack(fill="x", pady=(2, 0))

    def build_overview(self):
        overview = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(overview, text="Overview")
        cards = tk.Frame(overview, bg=BG)
        cards.pack(fill="x", pady=(12, 11))
        self.kpi = {}
        for index, (key, heading) in enumerate((
            ("speed", "Matched Motor Speed"),
            ("output", "Mechanical Output"),
            ("resistance", "Required Series Resistance"),
        )):
            cards.columnconfigure(index, weight=1, uniform="cards")
            card = panel(cards, padx=13, pady=10)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 8 if index < 2 else 0))
            label(card, heading, size=13, color=MUTED, bold=True).pack(fill="x")
            self.kpi[key] = label(card, size=24, bold=True)
            self.kpi[key].pack(fill="x", pady=(2, 0))

        chart_panel = panel(overview, padx=14, pady=11)
        chart_panel.pack(fill="both", expand=True)
        label(chart_panel, "Input Power Breakdown", size=17, bold=True).pack(fill="x")
        self.chart = tk.Canvas(chart_panel, bg=SURFACE, bd=0, highlightthickness=0, height=98)
        self.chart.pack(fill="both", expand=True, pady=(4, 1))
        self.chart.bind("<Configure>", self.draw_power_chart)
        legend = tk.Frame(chart_panel, bg=SURFACE)
        legend.pack(fill="x")
        for _, title, color in POWER_SEGMENTS:
            swatch = tk.Frame(legend, bg=color, width=10, height=10)
            swatch.pack(side="left", padx=(0, 5))
            label(legend, title, size=12, color=MUTED).pack(side="left", padx=(0, 13))

        insight = panel(overview, padx=14, pady=12)
        insight.pack(side="bottom", before=chart_panel, fill="x", pady=(11, 0))
        label(insight, "Efficiency and Power Savings", size=17, bold=True).pack(fill="x")
        comparison = tk.Frame(insight, bg=SURFACE)
        comparison.pack(fill="x", pady=(8, 7))
        self.efficiency_chart = tk.Canvas(
            comparison, bg=SURFACE, bd=0, highlightthickness=0, width=1, height=70,
        )
        self.efficiency_chart.pack(side="left", fill="x", expand=True, padx=(0, 16))
        self.efficiency_chart.bind("<Configure>", self.draw_efficiency_chart)
        savings_card = tk.Frame(comparison, bg=TEAL_LIGHT, padx=13, pady=8)
        savings_card.pack(side="right", fill="y")
        self.savings_metric = label(savings_card, size=25, color=TEAL, background=TEAL_LIGHT, bold=True)
        self.savings_metric.pack(fill="x")
        self.savings_caption = label(savings_card, size=12, color=TEAL, background=TEAL_LIGHT)
        self.savings_caption.pack(fill="x")
        self.insight = label(insight, size=14)
        self.insight.pack(fill="x")
        insight.bind("<Configure>", lambda event: self.insight.configure(wraplength=max(1, event.width - 33)))

    def build_results_table(self):
        tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(tab, text="Results Table")
        table_panel = panel(tab)
        table_panel.pack(fill="both", expand=True, pady=(12, 0))
        self.table = ttk.Treeview(
            table_panel, columns=("name", "unit", "chopper", "resistance"),
            show="headings", style="Results.Treeview", selectmode="browse",
        )
        scrollbar = ttk.Scrollbar(table_panel, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        for key, title, width, minimum, anchor in (
            ("name", "Quantity", 248, 185, "w"),
            ("unit", "Unit", 62, 57, "center"),
            ("chopper", "Chopper", 130, 105, "center"),
            ("resistance", "Series Resistance", 130, 109, "center"),
        ):
            self.table.heading(key, text=title, anchor=anchor)
            self.table.column(key, width=width, minwidth=minimum, anchor=anchor, stretch=key != "unit")
        self.table.tag_configure("alternate", background="#F5F8FB")
        self.table.tag_configure("important", background=TEAL_LIGHT, font=(FONT, -13, "bold"))

    def build_equations(self):
        tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(tab, text="Calculation Steps")
        equations_panel = panel(tab)
        equations_panel.pack(fill="both", expand=True, pady=(12, 0))
        self.equations = tk.Text(
            equations_panel, bg=SURFACE, fg=TEXT, font=(FONT, -14),
            wrap="word", padx=16, pady=12, bd=0, highlightthickness=0,
        )
        scrollbar = ttk.Scrollbar(equations_panel, orient="vertical", command=self.equations.yview)
        self.equations.configure(yscrollcommand=scrollbar.set, state="disabled")
        scrollbar.pack(side="right", fill="y")
        self.equations.pack(fill="both", expand=True)
        self.equations.tag_configure("section", font=(FONT, -17, "bold"), foreground=TEAL, spacing3=5)
        self.equations.tag_configure("formula", spacing3=5)
        self.equations.tag_configure("note", foreground=MUTED, spacing3=8)

    def input_snapshot(self):
        return tuple(value.get() for value in self.values.values())

    def inputs_changed(self, *_):
        if self.loading_defaults or self.result is None:
            return
        self.clear_error()
        # Keep the last successful result visible while the user edits the inputs.
        if self.input_snapshot() != self.calculated_inputs:
            self.status.configure(text="Inputs changed · select Calculate", fg=AMBER)
        else:
            self.status.configure(text="Results up to date", fg=TEAL)

    def load_defaults(self):
        self.loading_defaults = True
        defaults = Parameters()
        for field, value in self.values.items():
            value.set(f"{getattr(defaults, field):g}")
        self.loading_defaults = False
        self.calculate()

    def calculate(self, _event=None):
        parsed = {}
        for field, title, _, _ in FIELDS:
            try:
                parsed[field] = float(self.values[field].get().strip().replace(",", "."))
            except ValueError:
                self.show_error(f"{title} must be a valid number.")
                self.entries[field].focus_set()
                return
        # Publish a new result only after all inputs pass the model validation.
        parameters = Parameters(**parsed)
        try:
            result = analyze(parameters)
        except ValueError as error:
            self.show_error(str(error))
            return

        self.result = result
        self.calculated_inputs = self.input_snapshot()
        self.clear_error()
        status = "Report Operating Point" if parameters == Parameters() else "Results up to date"
        self.status.configure(text=status, fg=TEAL)
        self.show_results(parameters)

    def show_error(self, message):
        self.input_help.pack_forget()
        self.error.configure(text=message)
        self.error.pack(fill="x")
        self.status.configure(text="Invalid input · showing last valid results", fg=RED)

    def clear_error(self):
        self.error.pack_forget()
        self.input_help.pack(fill="x")

    def show_results(self, parameters):
        result = self.result
        chopper, resistance = result.chopper, result.resistance
        self.kpi["speed"].configure(text=f"{number(chopper.speed_rpm)} rpm")
        self.kpi["output"].configure(text=kw(chopper.output_power))
        self.kpi["resistance"].configure(text=f"{number(resistance.external_resistance)} Ω")
        self.savings_metric.configure(text=f"{number(result.savings_percent)}%")
        if parameters.duty_cycle < 1:
            self.savings_caption.configure(text="Less Input Power")
            explanation = (
                f"At the same speed and load torque, the chopper draws {kw(result.savings_w)} less power. "
                f"Its efficiency is {number(result.efficiency_gain)} percentage points higher. "
                f"The series resistor dissipates {kw(resistance.external_loss)} as heat."
            )
        else:
            self.savings_caption.configure(text="Same Input Power")
            explanation = (
                "At 100% duty cycle, the chopper applies the full supply voltage and the required "
                "external resistance is zero. Both methods draw the same input power and have the same efficiency."
            )
        self.insight.configure(text=explanation)
        self.draw_power_chart()
        self.draw_efficiency_chart()
        self.fill_table(parameters)
        self.fill_equations(parameters)

    def draw_power_chart(self, _event=None):
        canvas = self.chart
        canvas.delete("all")
        if self.result is None or canvas.winfo_width() < 320:
            return
        chopper, resistance = self.result.chopper, self.result.resistance
        # Use one absolute scale so the bar lengths compare total input power directly.
        max_power = max(chopper.input_power, resistance.input_power)
        start, end = 130, canvas.winfo_width() - 95
        span = end - start
        axis_y = canvas.winfo_height() - 31
        for index in range(5):
            fraction = index / 4
            x = start + span * fraction
            canvas.create_line(x, 10, x, axis_y, fill=BORDER)
            canvas.create_text(
                x, axis_y + 8, text=number((max_power / 1000) * fraction),
                anchor="n", font=(FONT, -12), fill=MUTED,
            )
        canvas.create_text(end + 32, axis_y + 8, text="kW", anchor="n", font=(FONT, -12, "bold"), fill=MUTED)
        for title, method, position in (("Chopper", chopper, 0.31), ("Series Resistance", resistance, 0.72)):
            y = axis_y * position
            canvas.create_text(1, y, text=title, anchor="w", fill=TEXT, font=(FONT, -13, "bold"))
            x = start
            for attribute, _, color in POWER_SEGMENTS:
                segment_width = span * (getattr(method, attribute) / max_power)
                if segment_width > 0:
                    canvas.create_rectangle(x, y - 12, x + segment_width, y + 12, fill=color, outline="")
                x += segment_width
            canvas.create_text(
                x + 8, y, text=kw(method.input_power), anchor="w", fill=TEXT, font=(FONT, -13, "bold"),
            )

    def draw_efficiency_chart(self, _event=None):
        canvas = self.efficiency_chart
        canvas.delete("all")
        if self.result is None or canvas.winfo_width() < 180:
            return
        width = canvas.winfo_width()
        for title, method, color, top in (
            ("Chopper", self.result.chopper, TEAL, 1),
            ("Series Resistance", self.result.resistance, "#676DB2", 37),
        ):
            canvas.create_text(0, top, text=title, anchor="nw", fill=TEXT, font=(FONT, -13, "bold"))
            canvas.create_text(
                width, top, text=f"{number(method.efficiency)}%",
                anchor="ne", fill=color, font=(FONT, -13, "bold"),
            )
            canvas.create_rectangle(0, top + 21, width, top + 28, fill="#E8EEF4", outline="")
            bar_end = width * min(method.efficiency / 100, 1)
            canvas.create_rectangle(0, top + 21, bar_end, top + 28, fill=color, outline="")

    def fill_table(self, parameters):
        children = self.table.get_children()
        if children:
            self.table.delete(*children)
        voltage = number(parameters.supply_voltage)
        self.table.insert("", "end", values=("DC supply voltage", "V", voltage, voltage))
        for index, (attribute, title, unit) in enumerate(RESULT_ROWS):
            # Keep watts in the model and convert to kilowatts for display.
            scale = 1000 if unit == "kW" else 1
            chopper_value = getattr(self.result.chopper, attribute) / scale
            resistance_value = getattr(self.result.resistance, attribute) / scale
            tag = "alternate" if index % 2 == 0 else ""
            if attribute in ("input_power", "output_power", "efficiency"):
                tag = "important"
            self.table.insert(
                "", "end", values=(title, unit, number(chopper_value), number(resistance_value)), tags=(tag,),
            )

    def fill_equations(self, parameters):
        chopper, resistance = self.result.chopper, self.result.resistance
        text = self.equations
        text.configure(state="normal")
        text.delete("1.0", "end")
        text.insert(
            "end",
            "The model assumes an ideal chopper and steady-state operation with negligible current ripple and armature reaction.\n\n",
            "note",
        )
        sections = (
            ("A  ·  Ideal Chopper", (
                f"Vₘ = α × Vdc = {number(chopper.motor_voltage)} V",
                f"Eₐ = Vₘ − Iₐ × Rₘ = {number(chopper.back_emf)} V",
                f"I_dc,A = α × Iₐ = {number(chopper.supply_current)} A",
                f"P_in,A = Vdc × I_dc,A = {kw(chopper.input_power)}",
                f"η_A = 100 × P_out / P_in,A = {number(chopper.efficiency)}%",
            )),
            ("B  ·  Series Resistance at the Same Operating Point", (
                f"R_ext = (Vdc − Eₐ) / Iₐ − Rₘ = {number(resistance.external_resistance)} Ω",
                f"I_dc,B = Iₐ = {number(resistance.supply_current)} A",
                f"P_in,B = Vdc × Iₐ = {kw(resistance.input_power)}",
                f"P_ext = Iₐ² × R_ext = {kw(resistance.external_loss)}",
                f"η_B = 100 × P_out / P_in,B = {number(resistance.efficiency)}%",
            )),
            ("Mechanical Output and Winding Loss for Both Methods", (
                f"P_dev = Eₐ × Iₐ = {kw(chopper.developed_power)}",
                f"P_out = P_dev − P_rot = {kw(chopper.output_power)}",
                f"ω = P_out / Tₗ = {number(chopper.angular_speed)} rad/s",
                f"n = 60 × ω / (2π) = {number(chopper.speed_rpm)} rpm",
                f"HP = P_out (W) / 746 = {number(chopper.horsepower)} hp",
                f"P_cu = Iₐ² × Rₘ = {kw(chopper.copper_loss)}",
            )),
        )
        for index, (title, formulas) in enumerate(sections):
            if index:
                text.insert("end", "\n")
            text.insert("end", f"{title}\n", "section")
            for formula in formulas:
                text.insert("end", f"{formula}\n", "formula")
        note = "The report assumes zero rotational loss. A nonzero entry is treated as a constant power loss."
        if parameters.rotational_loss:
            note = f"Both methods include a constant rotational loss of {number(parameters.rotational_loss)} W."
        text.insert("end", f"\n{note}\n", "note")
        text.configure(state="disabled")


def main():
    root = tk.Tk()
    MotorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
