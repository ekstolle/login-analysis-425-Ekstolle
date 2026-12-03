COURSE = "425"       # or "625" — your actual course number
NETID = "ekstolle"   # your actual NetID

# Login analysis audit bot.
#
# Reads the authentication log and employee list, runs rule-based tests,
# and regenerates FACTS.md from scratch on every run. Never hand-edit FACTS.md.

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write image files only; no screen needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FACTS = ROOT / "FACTS.md"
CHARTS = ROOT / "charts"

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Chart styling: one blue for data, gray text and gridlines.
CHART_BLUE = "#257de0"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID_GRAY = "#e5e5e5"

# Per the policy document: treat today as December 1, 2022.
TODAY = pd.Timestamp("2022-12-01")


def load_logins() -> pd.DataFrame:
    """Load the gzip-compressed login log and parse its date and time."""
    logins = pd.read_csv(DATA / "login_log.csv.gz")
    logins["Date"] = pd.to_datetime(logins["Date"], format="%Y-%m-%d")
    logins["Timestamp"] = pd.to_datetime(
        logins["Date"].dt.strftime("%Y-%m-%d") + " " + logins["LoginTime"],
        format="%Y-%m-%d %H:%M:%S",
    )
    return logins


def load_employees() -> pd.DataFrame:
    """Load the employee list. Dates are M/D/YYYY; a blank EndDate stays null (NaT)."""
    employees = pd.read_csv(DATA / "employee_data.csv")
    for col in ("StartDate", "EndDate"):
        employees[col] = pd.to_datetime(employees[col], format="%m/%d/%Y")
    return employees


def section_data_overview(logins: pd.DataFrame, employees: pd.DataFrame) -> list[str]:
    """Basic checks that the data loaded as expected."""
    outcome_counts = logins["LoginSuccess"].value_counts()
    terminated = employees["EndDate"].notna().sum()
    return [
        "## Data overview",
        "",
        "### Login log (`data/login_log.csv.gz`)",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Login attempts (rows) | {len(logins):,} |",
        f"| First date | {logins['Date'].min():%Y-%m-%d} |",
        f"| Last date | {logins['Date'].max():%Y-%m-%d} |",
        f"| Lowest LogEntry | {logins['LogEntry'].min():,} |",
        f"| Highest LogEntry | {logins['LogEntry'].max():,} |",
        f"| Distinct usernames | {logins['UserName'].nunique():,} |",
        f"| Successful attempts | {outcome_counts.get('Success', 0):,} |",
        f"| Failed attempts | {outcome_counts.get('Failure', 0):,} |",
        "",
        "### Employee list (`data/employee_data.csv`)",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Employees (rows) | {len(employees):,} |",
        f"| Distinct usernames | {employees['UserName'].nunique():,} |",
        f"| Earliest start date | {employees['StartDate'].min():%Y-%m-%d} |",
        f"| Latest start date | {employees['StartDate'].max():%Y-%m-%d} |",
        f"| Terminated (EndDate filled in) | {terminated:,} |",
        f"| Still employed (EndDate blank) | {len(employees) - terminated:,} |",
        "",
    ]


def chart_logins_by_day_of_week(by_day: pd.Series) -> str:
    """Bar chart of login attempts by day of week. Returns the path relative to FACTS.md."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "logins_by_day_of_week.png"

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.bar(by_day.index, by_day.values, color=CHART_BLUE, width=0.6, zorder=2)
    ax.set_title("Login attempts by day of week", loc="left",
                 color=TEXT_PRIMARY, fontsize=13, pad=12)
    ax.set_ylabel("Login attempts", color=TEXT_SECONDARY)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="y", color=GRID_GRAY, linewidth=0.8, zorder=0)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def section_login_summary(logins: pd.DataFrame, employees: pd.DataFrame) -> list[str]:
    """Part 2: totals, failure rate, day-of-week pattern, attempts per active day."""
    # a. Total login attempts
    total = len(logins)

    # b. Percentage of all attempts that failed
    failures = (logins["LoginSuccess"] == "Failure").sum()
    failure_pct = round(failures / total * 100, 2)

    # c. Attempts by day of week, Monday first
    by_day = (
        logins["Date"].dt.day_name().value_counts().reindex(DAY_ORDER, fill_value=0)
    )
    chart = chart_logins_by_day_of_week(by_day)

    # d. Average attempts per employee per day they were active.
    #    Inner join: only usernames that are on the employee list count as employees.
    #    "Active day" = a date on which that employee made at least one attempt.
    emp_logins = logins.merge(employees[["UserName"]], on="UserName", how="inner")
    per_emp_day = emp_logins.groupby(["UserName", "Date"]).size()
    avg_per_active_day = round(per_emp_day.mean(), 2)

    lines = [
        "## Part 2 — Login summary",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| a. Total login attempts | {total:,} |",
        f"| b. Failed attempts, % of all attempts | {failure_pct:.2f}% ({failures:,} failures) |",
        f"| d. Average attempts per employee per active day | {avg_per_active_day:.2f} |",
        "",
        "For d: only usernames found in `employee_data.csv` are counted (inner join). "
        f"Those employees made {len(emp_logins):,} attempts across "
        f"{per_emp_day.size:,} employee-days with at least one attempt; "
        f"{per_emp_day.index.get_level_values('UserName').nunique():,} employees appear in the log.",
        "",
        "### c. Login attempts by day of week",
        "",
        "| Day | Attempts | % of all attempts |",
        "|---|---|---|",
    ]
    for day, count in by_day.items():
        lines.append(f"| {day} | {count:,} | {count / total * 100:.2f}% |")
    lines += [
        "",
        f"![Login attempts by day of week]({chart})",
        "",
    ]
    return lines


def main() -> None:
    logins = load_logins()
    employees = load_employees()

    lines = [
        "# Facts",
        "",
        "_Generated by `bot.py`. Do not edit by hand; rerun `python bot.py` instead._",
        "",
        f"Analysis date (\"today\"): {TODAY:%Y-%m-%d}",
        "",
    ]
    lines += section_data_overview(logins, employees)
    lines += section_login_summary(logins, employees)

    FACTS.write_text("\n".join(lines))
    print(f"Wrote {FACTS}")


if __name__ == "__main__":
    main()
