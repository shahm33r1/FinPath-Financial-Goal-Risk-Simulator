# FinPath Matplotlib charts. Each function draws onto a Figure that the
# interface passes in, so the charts don't depend on Tkinter.
import numpy as np

strategyColors = ["#7f8c8d", "#c0392b", "#2471a3"]


def formatDollars(value, position=None):
    return f"${value:,.0f}"


def createGrowthGraph(figure, balances, contributions, goalAmount):
    figure.clear()
    ax = figure.add_subplot(111)
    years = range(len(balances))
    ax.plot(years, balances, marker="o", color="#2471a3", label="Projected balance")
    ax.plot(years, contributions, linestyle="--", color="#7f8c8d", label="Total contributed")
    ax.fill_between(years, contributions, balances, color="#2471a3", alpha=0.15, label="Investment growth")
    ax.axhline(goalAmount, color="#27ae60", linewidth=1.5, label="Goal")
    ax.set_title("Savings Growth Over Time")
    ax.set_xlabel("Year")
    ax.set_ylabel("Balance")
    ax.yaxis.set_major_formatter(formatDollars)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    figure.tight_layout()


def createHistogram(figure, endingBalances, goalAmount, summary):
    figure.clear()
    ax = figure.add_subplot(111)
    ax.hist(endingBalances, bins=40, color="#2471a3", alpha=0.75, edgecolor="white")
    ax.axvline(goalAmount, color="#27ae60", linewidth=2, label="Goal")
    ax.axvline(summary["median"], color="black", linestyle="--", label="Median")
    ax.axvline(summary["percentile10"], color="#c0392b", linestyle=":", label="10th percentile")
    ax.axvline(summary["percentile90"], color="#8e44ad", linestyle=":", label="90th percentile")
    ax.set_title(f"Simulated Ending Balances ({len(endingBalances):,} runs)")
    ax.set_xlabel("Ending balance")
    ax.set_ylabel("Number of simulations")
    ax.xaxis.set_major_formatter(formatDollars)
    ax.tick_params(axis="x", labelrotation=20)
    ax.grid(alpha=0.3)
    ax.legend()
    figure.tight_layout()


def createComparisonGraph(figure, strategyResults, goalAmount):
    figure.clear()
    leftAx = figure.add_subplot(121)
    rightAx = figure.add_subplot(122)

    #Left: median path with a shaded 10th-90th percentile band for each strategy
    for result, color in zip(strategyResults, strategyColors):
        balances = result["balances"]
        years = np.arange(balances.shape[1]) / 12
        low, median, high = np.percentile(balances, [10, 50, 90], axis=0)
        leftAx.plot(years, median, color=color, label=result["name"])
        leftAx.fill_between(years, low, high, color=color, alpha=0.15)
    leftAx.axhline(goalAmount, color="#27ae60", linewidth=1.5, label="Goal")
    leftAx.set_title("Median Balance (10th-90th band)")
    leftAx.set_xlabel("Year")
    leftAx.yaxis.set_major_formatter(formatDollars)
    leftAx.grid(alpha=0.3)
    leftAx.legend(fontsize=8, loc="upper left")

    #Right: chance of reaching the goal
    names = [result["name"].replace(" ", "\n", 1) for result in strategyResults]
    probabilities = [result["probability"] * 100 for result in strategyResults]
    bars = rightAx.bar(names, probabilities, color=strategyColors)
    rightAx.bar_label(bars, fmt="%.1f%%")
    rightAx.set_ylim(0, 110)
    rightAx.set_title("Probability of Reaching Goal")
    rightAx.set_ylabel("Percent of simulations")
    rightAx.tick_params(axis="x", labelsize=8)
    figure.tight_layout()

def createStressGraph(figure, stressResults):
    figure.clear()
    ax = figure.add_subplot(111)
    names = [result["name"].replace(" (", "\n(") for result in stressResults]
    medians = [result["median"] for result in stressResults]
    badCases = [result["percentile10"] for result in stressResults]
    positions = np.arange(len(names))
    ax.bar(positions - 0.2, medians, width=0.4, color="#2471a3", label="Median")
    ax.bar(positions + 0.2, badCases, width=0.4, color="#c0392b", label="10th percentile")
    #Goal for each scenario (it's higher in the high-inflation case)
    ax.scatter(positions, [result["goal"] for result in stressResults], marker="_", s=900,
               color="#27ae60", linewidths=3, label="Goal", zorder=3)
    for position, result in zip(positions, stressResults):
        ax.text(position, max(result["median"], result["goal"]) * 1.03,
                f"{result['probability']:.0%} chance", ha="center", fontsize=9)
    ax.set_xticks(positions, names, fontsize=8)
    ax.set_title("Stress Test: Ending Balance Under Bad Markets")
    ax.yaxis.set_major_formatter(formatDollars)
    ax.grid(axis="y", alpha=0.3)
    ax.set_ylim(0, max(max(medians), max(result["goal"] for result in stressResults)) * 1.25)
    ax.legend(loc="upper left", ncol=3, fontsize=8, markerscale=0.4)
    figure.tight_layout()


def createDiversificationGraph(figure, curves, userCorrelation, currentRow, minVarianceRow):
    #curves: {correlation: rows from analyzeDiversification}
    figure.clear()
    ax = figure.add_subplot(111)
    for correlation, rows in curves.items():
        isUser = correlation == userCorrelation
        ax.plot([row["risk"] * 100 for row in rows], [row["return"] * 100 for row in rows],
                linewidth=2.5 if isUser else 1, alpha=1 if isUser else 0.5,
                label=f"Correlation {correlation:+.1f}" + (" (yours)" if isUser else ""))
    ax.scatter(currentRow["risk"] * 100, currentRow["return"] * 100, color="black", zorder=3,
               label="Your current mix")
    ax.scatter(minVarianceRow["risk"] * 100, minVarianceRow["return"] * 100, color="gold", edgecolor="black",
               marker="*", s=250, zorder=3, label="Lowest-risk mix")
    ax.set_title("Diversification: Risk vs Return for Every Mix")
    ax.set_xlabel("Portfolio risk / standard deviation (%)")
    ax.set_ylabel("Expected return (%)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    figure.tight_layout()
