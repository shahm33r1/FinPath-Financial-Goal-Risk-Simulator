#FinPath Tkinter interface. Reads the inputs, calls the calculation
#modules, and shows the numbers and charts. No financial math happens here.
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from finance import checkInputs, calculateGoal, calculateGrowthPath
from simulation import runSimulation, summarizeResults, runStressTest
from strategies import compareStrategies, calculateMinVariance, analyzeDiversification
from reports import money, saveScenario, loadScenario, exportComparison, createReport
from visualizations import (createGrowthGraph, createHistogram, createComparisonGraph,
                            createStressGraph, createDiversificationGraph)

#(key, label, default value, type) "percent" values are divided by 100
inputSections = {
    "Savings Plan": [
        ("currentSavings", "Current savings ($)", "10000", "money"),
        ("monthlyContribution", "Monthly contribution ($)", "500", "money"),
        ("goalAmount", "Goal amount ($)", "100000", "money"),
        ("annualReturn", "Expected annual return (%)", "7", "percent"),
        ("inflationRate", "Annual inflation rate (%)", "3", "percent"),
        ("years", "Number of years", "10", "whole"),
    ],
    "Risk Assumptions": [
        ("annualVolatility", "Annual volatility (%)", "15", "percent"),
        ("numSimulations", "Number of simulations", "1000", "whole"),
    ],
    "Strategy Comparison": [
        ("cashRate", "Cash interest rate (%)", "4", "percent"),
        ("asset2Return", "Second asset return (%)", "4", "percent"),
        ("asset2Volatility", "Second asset volatility (%)", "6", "percent"),
        ("riskyWeight", "Weight in risky asset (%)", "60", "percent"),
        ("correlation", "Correlation (-1 to 1)", "0.2", "number"),
    ],
}

entries = {}
tabs = {}
lastResults = {}
notebook = None
statusLabel = None
monoFont = ("Courier", 12)


def getInputs():
    #Reads every entry box, converts it to the right type and validates it
    inputs = {}
    for fields in inputSections.values():
        for key, label, default, valueType in fields:
            text = entries[key].get().strip().replace(",", "").replace("$", "").replace("%", "")
            try:
                value = float(text)
            except ValueError:
                raise ValueError(f"Please enter a number for \"{label}\".")
            if valueType == "whole":
                if value != int(value):
                    raise ValueError(f"\"{label}\" must be a whole number.")
                value = int(value)
            elif valueType == "percent":
                value = value / 100
            inputs[key] = value

    checkInputs(inputs)
    if not 100 <= inputs["numSimulations"] <= 10000:
        raise ValueError("Number of simulations should be between 100 and 10,000.")
    if not 0 <= inputs["annualVolatility"] <= 1 or not 0 <= inputs["asset2Volatility"] <= 1:
        raise ValueError("Volatility should be between 0% and 100%.")
    if not -0.5 < inputs["cashRate"] < 1 or not -0.5 < inputs["asset2Return"] < 1:
        raise ValueError("Returns should be between -50% and 100%.")
    if not 0 <= inputs["riskyWeight"] <= 1:
        raise ValueError("Weight in risky asset should be between 0% and 100%.")
    if not -1 <= inputs["correlation"] <= 1:
        raise ValueError("Correlation must be between -1 and 1.")
    return inputs


def showResults(tabName, lines):
    textBox = tabs[tabName]["text"]
    textBox.config(state="normal")
    textBox.delete("1.0", tk.END)
    textBox.insert(tk.END, "\n".join(lines))
    textBox.config(state="disabled")
    if "canvas" in tabs[tabName]:
        tabs[tabName]["canvas"].draw()
    notebook.select(list(tabs).index(tabName))


def setStatus(message):
    statusLabel.config(text=message)


def readInputs():
    #Same as getInputs but shows a popup instead of crashing on bad input
    try:
        return getInputs()
    except ValueError as error:
        messagebox.showerror("Invalid input", str(error))
        return None


def onCalculateGoal():
    inputs = readInputs()
    if inputs is None:
        return
    results = calculateGoal(inputs)
    status = "Goal reached!" if results["goalReached"] else f"Short by {money(results['amountRemaining'])}"
    balances, contributions = calculateGrowthPath(inputs["currentSavings"], inputs["monthlyContribution"],
                                                  inputs["annualReturn"], inputs["years"])
    createGrowthGraph(tabs["goal"]["figure"], balances, contributions, inputs["goalAmount"])
    showResults("goal", [
        f"Deterministic projection: fixed {inputs['annualReturn']:.2%} annual return, compounded monthly",
        "",
        f"Future value of savings:          {money(results['futureValue']):>16}   ({status})",
        f"Total amount contributed:         {money(results['totalContributed']):>16}",
        f"Investment growth earned:         {money(results['interestEarned']):>16}",
        f"Amount remaining to reach goal:   {money(results['amountRemaining']):>16}",
        f"Required monthly contribution:    {money(results['requiredMonthly']):>16}",
        f"Inflation-adjusted future value:  {money(results['realFutureValue']):>16}   (today's dollars)",
        f"Real annual return (Fisher):      {results['realReturn']:>16.2%}",
    ])


def onRunSimulation():
    inputs = readInputs()
    if inputs is None:
        return
    simResults = runSimulation(inputs["currentSavings"], inputs["monthlyContribution"], inputs["annualReturn"],
                               inputs["annualVolatility"], inputs["years"], inputs["numSimulations"])
    summary = summarizeResults(simResults, inputs["goalAmount"])
    createHistogram(tabs["simulation"]["figure"], simResults["balances"][:, -1], inputs["goalAmount"], summary)
    showResults("simulation", [
        f"Monte Carlo: {inputs['numSimulations']:,} simulated paths, {inputs['annualReturn']:.2%} expected "
        f"return, {inputs['annualVolatility']:.2%} volatility",
        "",
        f"Probability of reaching goal:   {summary['probability']:>14.1%}",
        f"Average ending balance:         {money(summary['average']):>14}",
        f"Median ending balance:          {money(summary['median']):>14}",
        f"10th percentile (bad case):     {money(summary['percentile10']):>14}",
        f"90th percentile (good case):    {money(summary['percentile90']):>14}",
        f"Std. dev. of ending balances:   {money(summary['stdDev']):>14}",
        f"Avg arithmetic annual return:   {summary['arithmeticReturn']:>14.2%}",
        f"Avg geometric annual return:    {summary['geometricReturn']:>14.2%}   (volatility drag)",
        "",
        "These are hypothetical outcomes based on your assumptions, not predictions.",
    ])


def onCompareStrategies():
    inputs = readInputs()
    if inputs is None:
        return
    #inputs also holds the strategy settings, so it's passed for both
    results, portfolioRisk = compareStrategies(inputs, inputs)
    lastResults["compare"] = results
    lines = [
        f"{'Strategy':<22}{'Return':>8}{'Risk':>8}{'Projected*':>14}{'Median':>14}"
        f"{'10th pct':>14}{'Worst':>14}{'P(goal)':>9}",
        "-" * 103,
    ]
    for result in results:
        lines.append(f"{result['name']:<22}{result['expectedReturn']:>8.2%}{result['volatility']:>8.2%}"
                     f"{money(result['projectedBalance']):>14}{money(result['median']):>14}"
                     f"{money(result['percentile10']):>14}{money(result['worst']):>14}"
                     f"{result['probability']:>9.1%}")
    lines += [
        "",
        f"Diversified portfolio: {inputs['riskyWeight']:.0%} risky asset / {1 - inputs['riskyWeight']:.0%} "
        f"second asset, covariance = {portfolioRisk['covariance']:.5f}, variance = {portfolioRisk['variance']:.5f}",
        "*Projected = deterministic balance at the expected return. Median, 10th pct, worst case and",
        " P(goal) come from the Monte Carlo simulation (same random draws for each strategy).",
    ]
    createComparisonGraph(tabs["compare"]["figure"], results, inputs["goalAmount"])
    showResults("compare", lines)


def onAnalyzeDiversification():
    inputs = readInputs()
    if inputs is None:
        return
    assets = (inputs["annualReturn"], inputs["annualVolatility"], inputs["asset2Return"], inputs["asset2Volatility"])
    curves = {}
    for correlation in sorted({-0.5, 0.0, 0.5, 1.0, inputs["correlation"]}):
        curves[correlation] = analyzeDiversification(*assets, correlation, inputs["cashRate"])
    rows = curves[inputs["correlation"]]

    #Exact rows for the user's weight and the lowest-risk weight
    minVarianceWeight = calculateMinVariance(assets[1], assets[3], inputs["correlation"])
    currentRow, minVarianceRow = analyzeDiversification(*assets, inputs["correlation"], inputs["cashRate"],
                                                        [inputs["riskyWeight"], minVarianceWeight])
    bestSharpe = max(rows, key=lambda row: row["sharpe"])
    averageRisk = inputs["riskyWeight"] * assets[1] + (1 - inputs["riskyWeight"]) * assets[3]

    lines = [f"{'Risky asset weight':<20}{'Return':>10}{'Risk':>10}{'Sharpe':>10}", "-" * 50]
    for row in rows[::4]:
        lines.append(f"{row['weight']:<20.0%}{row['return']:>10.2%}{row['risk']:>10.2%}{row['sharpe']:>10.2f}")
    lines += [
        "",
        f"Lowest-risk mix: {minVarianceRow['weight']:.1%} risky asset, risk {minVarianceRow['risk']:.2%}",
        f"Best Sharpe ratio (vs {inputs['cashRate']:.1%} cash): {bestSharpe['weight']:.0%} risky asset, "
        f"Sharpe {bestSharpe['sharpe']:.2f}",
        f"Your {inputs['riskyWeight']:.0%} mix: risk {currentRow['risk']:.2%} vs {averageRisk:.2%} weighted average "
        f"-> diversification removes {averageRisk - currentRow['risk']:.2%} of risk",
    ]
    createDiversificationGraph(tabs["diversify"]["figure"], curves, inputs["correlation"], currentRow, minVarianceRow)
    showResults("diversify", lines)


def onRunStressTest():
    inputs = readInputs()
    if inputs is None:
        return
    results = runStressTest(inputs, inputs["annualVolatility"], inputs["numSimulations"])
    lines = [f"{'Scenario':<30}{'Goal':>14}{'Median':>14}{'10th pct':>14}{'Median today $':>16}{'P(goal)':>9}",
             "-" * 97]
    for result in results:
        lines.append(f"{result['name']:<30}{money(result['goal']):>14}{money(result['median']):>14}"
                     f"{money(result['percentile10']):>14}{money(result['realMedian']):>16}"
                     f"{result['probability']:>9.1%}")
    lines += ["",
              "Crash scenarios force a -30% month into every simulation. A crash near the end hurts more",
              "because more money is invested by then (sequence-of-returns risk). In the high-inflation",
              "case the goal grows with the extra inflation, since things cost more."]
    createStressGraph(tabs["stress"]["figure"], results)
    showResults("stress", lines)


def onCreateReport():
    inputs = readInputs()
    if inputs is None:
        return
    simSummary = summarizeResults(runSimulation(inputs["currentSavings"], inputs["monthlyContribution"],
                                                inputs["annualReturn"], inputs["annualVolatility"],
                                                inputs["years"], inputs["numSimulations"]), inputs["goalAmount"])
    strategyResults, portfolioRisk = compareStrategies(inputs, inputs)
    stressResults = runStressTest(inputs, inputs["annualVolatility"], inputs["numSimulations"])
    lastResults["report"] = createReport(inputs, calculateGoal(inputs), simSummary, strategyResults, stressResults)
    showResults("report", lastResults["report"])


def onSaveScenario():
    if readInputs() is None:
        return
    filePath = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("FinPath scenario", "*.json")])
    if not filePath:
        return
    try:
        saveScenario(filePath, {key: entry.get() for key, entry in entries.items()})
        setStatus(f"Saved scenario to {filePath}")
    except OSError as error:
        messagebox.showerror("Could not save", str(error))


def fillEntries(values):
    for key, entry in entries.items():
        entry.delete(0, tk.END)
        entry.insert(0, str(values[key]))


def onLoadScenario():
    filePath = filedialog.askopenfilename(filetypes=[("FinPath scenario", "*.json")])
    if not filePath:
        return
    try:
        fillEntries(loadScenario(filePath, list(entries)))
    except (OSError, ValueError) as error:
        messagebox.showerror("Could not load scenario", str(error))
        return
    setStatus(f"Loaded scenario from {filePath}")
    onCalculateGoal()


def onResetDefaults():
    fillEntries({key: default for fields in inputSections.values() for key, label, default, valueType in fields})
    setStatus("Inputs reset to the default example")
    onCalculateGoal()


def saveTextFile(resultName, extension, writeFunction, missingMessage):
    #Shared steps for exporting the comparison CSV and the report
    if resultName not in lastResults:
        messagebox.showinfo("Nothing to save yet", missingMessage)
        return
    filePath = filedialog.asksaveasfilename(defaultextension=extension)
    if not filePath:
        return
    try:
        writeFunction(filePath, lastResults[resultName])
        setStatus(f"Saved {filePath}")
    except OSError as error:
        messagebox.showerror("Could not save", str(error))


def writeReport(filePath, lines):
    with open(filePath, "w") as file:
        file.write("\n".join(lines) + "\n")


def onSaveChart():
    tabName = list(tabs)[notebook.index("current")]
    if "figure" not in tabs[tabName]:
        messagebox.showinfo("No chart", "This tab doesn't have a chart. Pick a tab with a graph first.")
        return
    filePath = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")])
    if filePath:
        tabs[tabName]["figure"].savefig(filePath, dpi=150)
        setStatus(f"Saved chart to {filePath}")


def createTab(name, title, hasGraph=True):
    frame = ttk.Frame(notebook, padding=8)
    notebook.add(frame, text=title)
    textBox = tk.Text(frame, height=12, font=monoFont, relief="flat", background="#f4f6f7",
                      foreground="#1c2833", wrap="none")  #fixed colors so it's readable in dark mode too
    textBox.pack(fill="x" if hasGraph else "both", expand=not hasGraph)
    textBox.config(state="disabled")
    tabs[name] = {"text": textBox}
    if hasGraph:
        figure = Figure(figsize=(8, 4.5), dpi=100)
        canvas = FigureCanvasTkAgg(figure, master=frame)
        canvas.get_tk_widget().pack(fill="both", expand=True, pady=(8, 0))
        tabs[name]["figure"] = figure
        tabs[name]["canvas"] = canvas


def createMenu(root):
    menuBar = tk.Menu(root)
    fileMenu = tk.Menu(menuBar, tearoff=0)
    fileMenu.add_command(label="Load Scenario...", command=onLoadScenario)
    fileMenu.add_command(label="Save Scenario...", command=onSaveScenario)
    fileMenu.add_separator()
    fileMenu.add_command(label="Export Comparison (CSV)...", command=lambda: saveTextFile(
        "compare", ".csv", exportComparison, "Click Compare Strategies first."))
    fileMenu.add_command(label="Save Report...", command=lambda: saveTextFile(
        "report", ".txt", writeReport, "Click Create Report first."))
    fileMenu.add_command(label="Save Current Chart...", command=onSaveChart)
    fileMenu.add_separator()
    fileMenu.add_command(label="Reset to Defaults", command=onResetDefaults)
    menuBar.add_cascade(label="File", menu=fileMenu)
    root.config(menu=menuBar)


def startApp():
    global notebook, statusLabel
    root = tk.Tk()
    root.title("FinPath - Financial Goal & Risk Simulator")
    root.geometry("1300x840")
    createMenu(root)

    statusLabel = ttk.Label(root, text="Ready", foreground="gray", padding=(10, 2))
    statusLabel.pack(side="bottom", fill="x")
    leftPanel = ttk.Frame(root, padding=10)
    leftPanel.pack(side="left", fill="y")
    ttk.Label(leftPanel, text="FinPath", font=("Helvetica", 20, "bold")).pack(anchor="w")
    ttk.Label(leftPanel, text="Financial Goal & Risk Simulator").pack(anchor="w", pady=(0, 8))

    for sectionName, fields in inputSections.items():
        section = ttk.LabelFrame(leftPanel, text=sectionName, padding=8)
        section.pack(fill="x", pady=4)
        for row, (key, label, default, valueType) in enumerate(fields):
            ttk.Label(section, text=label).grid(row=row, column=0, sticky="w", pady=2)
            entry = ttk.Entry(section, width=12, justify="right")
            entry.insert(0, default)
            entry.grid(row=row, column=1, padx=(8, 0), pady=2)
            entries[key] = entry

    #Two columns of buttons so everything fits on a laptop screen
    buttonFrame = ttk.Frame(leftPanel)
    buttonFrame.pack(fill="x", pady=(10, 0))
    buttons = [("Calculate Goal", onCalculateGoal), ("Run Simulation", onRunSimulation),
               ("Compare Strategies", onCompareStrategies), ("Diversification", onAnalyzeDiversification),
               ("Stress Test", onRunStressTest), ("Create Report", onCreateReport)]
    for index, (text, command) in enumerate(buttons):
        ttk.Button(buttonFrame, text=text, command=command).grid(row=index // 2, column=index % 2,
                                                                 sticky="ew", padx=2, pady=2)
    buttonFrame.columnconfigure((0, 1), weight=1)
    ttk.Label(leftPanel, text="Results are based on hypothetical assumptions\nand are not financial advice.",
              foreground="gray").pack(anchor="w", pady=(10, 0))

    notebook = ttk.Notebook(root)
    notebook.pack(side="right", fill="both", expand=True, padx=(0, 10), pady=10)
    createTab("goal", "Goal Calculator")
    createTab("simulation", "Monte Carlo")
    createTab("compare", "Strategies")
    createTab("diversify", "Diversification")
    createTab("stress", "Stress Test")
    createTab("report", "Report", hasGraph=False)

    onCalculateGoal()  #show the default example right away
    root.mainloop()
