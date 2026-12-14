#FinPath saving/loading scenarios, CSV export and the decision report
import csv
import json
from datetime import date


def money(value):
    return f"${value:,.2f}"


def saveScenario(filePath, scenario):
    #scenario is a dictionary of input name -> value as typed in the app
    with open(filePath, "w") as file:
        json.dump(scenario, file, indent=2)


def loadScenario(filePath, expectedKeys):
    with open(filePath) as file:
        scenario = json.load(file)
    if not isinstance(scenario, dict):
        raise ValueError("This file is not a FinPath scenario.")
    missing = [key for key in expectedKeys if key not in scenario]
    if missing:
        raise ValueError("This scenario file is missing: " + ", ".join(missing))
    return scenario


def exportComparison(filePath, strategyResults):
    columns = ["name", "expectedReturn", "volatility", "projectedBalance", "average", "median",
               "percentile10", "percentile90", "worst", "probability"]
    with open(filePath, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        for result in strategyResults:
            writer.writerow([result["name"]] + [round(result[column], 4) for column in columns[1:]])


def createReport(inputs, goalResults, simSummary, strategyResults, stressResults):
    lines = [
        "FINPATH FINANCIAL DECISION REPORT",
        f"Created {date.today():%B %d, %Y}",
        "",
        "1. YOUR PLAN",
        f"   Start with {money(inputs['currentSavings'])}, save {money(inputs['monthlyContribution'])} a month "
        f"for {inputs['years']} years, goal of {money(inputs['goalAmount'])}.",
        f"   Assumptions: {inputs['annualReturn']:.1%} return, {inputs['annualVolatility']:.1%} volatility, "
        f"{inputs['inflationRate']:.1%} inflation.",
        "",
        "2. PROJECTION (fixed return every year)",
        f"   Projected balance: {money(goalResults['futureValue'])}  "
        f"({money(goalResults['realFutureValue'])} in today's dollars)",
        f"   Monthly saving needed for the goal: {money(goalResults['requiredMonthly'])}",
        "",
        "3. MONTE CARLO SIMULATION",
        f"   Chance of reaching the goal: {simSummary['probability']:.1%}",
        f"   Median {money(simSummary['median'])}, bad case (10th pct) {money(simSummary['percentile10'])}, "
        f"good case (90th pct) {money(simSummary['percentile90'])}",
        "",
        "4. STRATEGY COMPARISON",
    ]
    for result in strategyResults:
        lines.append(f"   {result['name']:<22} median {money(result['median']):>14}   "
                     f"bad case {money(result['percentile10']):>14}   chance {result['probability']:.1%}")

    lines += ["", "5. STRESS TEST"]
    for result in stressResults:
        lines.append(f"   {result['name']:<28} median {money(result['median']):>14}   "
                     f"chance {result['probability']:.1%}")

    #Recommendation: highest chance of success, but also point out the safest choice
    best = max(strategyResults, key=lambda result: result["probability"])
    #Only strategies with some chance of success count as the "safe" option
    possible = [result for result in strategyResults if result["probability"] > 0] or strategyResults
    safest = max(possible, key=lambda result: result["percentile10"])
    worstStress = min(stressResults, key=lambda result: result["probability"])
    lines += ["", "6. RECOMMENDATION",
              f"   {best['name']} gives the best chance of reaching your goal ({best['probability']:.1%})."]
    if safest["name"] != best["name"]:
        lines.append(f"   {safest['name']} has the best bad-case outcome ({money(safest['percentile10'])}) "
                     "if protecting against losses matters more to you.")
    if best["probability"] < 0.5:
        lines.append(f"   Your chance is below 50%. Saving about {money(goalResults['requiredMonthly'])} a month "
                     "or giving yourself more years would help.")
    lines.append(f"   The biggest risk to your plan is: {worstStress['name']} "
                 f"(chance drops to {worstStress['probability']:.1%}).")
    lines += ["", "These results are based on hypothetical assumptions and are not financial advice."]
    return lines
