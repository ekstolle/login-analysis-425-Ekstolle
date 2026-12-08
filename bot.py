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
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FACTS = ROOT / "FACTS.md"
CHARTS = ROOT / "charts"

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Chart styling: one blue for data, gray text and gridlines.
CHART_BLUE = "#257de0"
CHART_ORANGE = "#f47230"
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


def with_employee_name(employees: pd.DataFrame) -> pd.DataFrame:
    """Employee list plus an EmployeeName column ("First Last")."""
    out = employees.copy()
    out["EmployeeName"] = out["FirstName"] + " " + out["LastName"]
    return out


def md_table(df: pd.DataFrame) -> list[str]:
    """Render a small DataFrame as markdown table lines. Nulls show as blank, never 0."""
    def cell(v):
        if pd.isna(v):
            return ""
        if isinstance(v, pd.Timestamp):
            return f"{v:%Y-%m-%d}"
        if isinstance(v, float):
            return f"{v:,.2f}"
        if isinstance(v, int) or hasattr(v, "dtype"):
            return f"{v:,}"
        return str(v)

    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(cell(v) for v in row) + " |")
    return lines


def employee_login_counts(logins: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Every employee with successful and failed login counts.

    Left join from the employee list, so employees who never logged in stay in.
    Their counts are genuinely zero (no attempts happened), so 0 is correct here.
    """
    counts = (
        logins.groupby(["UserName", "LoginSuccess"]).size().unstack(fill_value=0)
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "SuccessfulLogins", "Failure": "FailedLogins"})
        .reset_index()
    )
    emp = with_employee_name(employees)[["UserName", "EmployeeName"]]
    out = emp.merge(counts, on="UserName", how="left")
    out[["SuccessfulLogins", "FailedLogins"]] = (
        out[["SuccessfulLogins", "FailedLogins"]].fillna(0).astype(int)
    )
    return out.sort_values(["SuccessfulLogins", "UserName"], ascending=[False, True])


def username_failure_rates(logins: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Failure rate for every username in the log, employee or not (log only, no join needed)."""
    rates = logins.groupby("UserName")["LoginSuccess"].agg(
        TotalAttempts="size", FailedAttempts=lambda s: (s == "Failure").sum()
    )
    rates["FailureRate"] = rates["FailedAttempts"] / rates["TotalAttempts"]
    rates["IsEmployee"] = rates.index.isin(employees["UserName"])
    return (
        rates.reset_index()
        .sort_values(["FailureRate", "UserName"], ascending=[False, True])
        .reset_index(drop=True)
    )


def chart_failure_rates(rates: pd.DataFrame, top_n: int = 15) -> str:
    """Horizontal bars of the highest failure rates, with the all-username median for reference."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "username_failure_rates.png"
    top = rates.head(top_n).iloc[::-1]  # highest at the top of the chart
    median = rates["FailureRate"].median()
    colors = [CHART_BLUE if emp else CHART_ORANGE for emp in top["IsEmployee"]]

    fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
    ax.barh(top["UserName"], top["FailureRate"] * 100, color=colors, height=0.65, zorder=2)
    for y, (rate, total) in enumerate(zip(top["FailureRate"], top["TotalAttempts"])):
        ax.text(rate * 100 + 1, y, f"{rate:.0%}  ({total:,} attempts)",
                va="center", fontsize=8, color=TEXT_SECONDARY)
    ax.axvline(median * 100, color=TEXT_SECONDARY, linestyle="--", linewidth=1, zorder=3)
    ax.text(median * 100 + 1, top_n - 0.4, f"median, all {len(rates)} usernames: {median:.0%}",
            fontsize=8, color=TEXT_SECONDARY, va="bottom")
    ax.set_xlim(0, 125)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.set_title(f"Top {top_n} usernames by login failure rate", loc="left",
                 color=TEXT_PRIMARY, fontsize=13, pad=12)
    ax.set_xlabel("Failed attempts as % of all attempts", color=TEXT_SECONDARY)
    ax.grid(axis="x", color=GRID_GRAY, linewidth=0.8, zorder=0)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(TEXT_SECONDARY)
    handles = [
        matplotlib.patches.Patch(color=CHART_BLUE, label="Employee username"),
        matplotlib.patches.Patch(color=CHART_ORANGE, label="Not in employee file"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8,
              labelcolor=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def post_termination_logins(logins: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Logins dated one or more days after the employee's EndDate.

    Inner join: needs both a login and an employee record. Employees with a blank
    EndDate (still employed) compare as null and are never flagged.
    """
    emp = with_employee_name(employees)[["UserName", "EmployeeName", "EndDate"]]
    joined = logins.merge(emp, on="UserName", how="inner")
    flagged = joined[(joined["Date"] - joined["EndDate"]).dt.days >= 1]
    return (
        flagged.rename(columns={"Date": "LoginDate"})
        [["LogEntry", "EmployeeName", "EndDate", "LoginDate", "LoginSuccess"]]
        .sort_values("LogEntry")
        .reset_index(drop=True)
    )


def inactive_accounts(logins: pd.DataFrame, employees: pd.DataFrame, days: int = 30) -> pd.DataFrame:
    """Not-terminated employees with at least one login whose last login is `days`+ before TODAY.

    Inner join: an employee must appear in the log to have a last login date.
    """
    current = employees[employees["EndDate"].isna()][["UserName"]]
    last = logins.groupby("UserName")["Date"].max().rename("LastLoginDate").reset_index()
    out = current.merge(last, on="UserName", how="inner")
    out["TimeToLogin"] = (TODAY - out["LastLoginDate"]).dt.days
    return (
        out[out["TimeToLogin"] >= days]
        .sort_values("TimeToLogin", ascending=False)
        .reset_index(drop=True)
    )


def non_employee_logins(logins: pd.DataFrame, employees: pd.DataFrame) -> pd.DataFrame:
    """Log rows whose username has no match in the employee file (left join, keep unmatched)."""
    joined = logins.merge(employees[["UserName"]], on="UserName", how="left", indicator=True)
    return joined[joined["_merge"] == "left_only"].drop(columns="_merge")


def section_part3(logins: pd.DataFrame, employees: pd.DataFrame) -> list[str]:
    """Part 3: per-employee counts, failure rates, terminated / inactive / non-employee logins."""
    lines = ["## Part 3 — Login exceptions", ""]

    # Per-employee successful / failed counts
    emp_counts = employee_login_counts(logins, employees)
    emp_counts.to_csv(ROOT / "employee_logins.csv", index=False)
    never = (emp_counts["SuccessfulLogins"] + emp_counts["FailedLogins"] == 0).sum()
    lines += [
        "### Logins per employee",
        "",
        f"`employee_logins.csv`: **{len(emp_counts):,} rows** (one per employee in "
        f"`employee_data.csv`; {never:,} of them have no login attempts at all, shown as 0).",
        "",
    ]

    # Username failure rates
    rates = username_failure_rates(logins, employees)
    chart = chart_failure_rates(rates)
    top15 = rates.head(15).copy()
    top15["FailureRate"] = (top15["FailureRate"] * 100).round(2).map(lambda v: f"{v:.2f}%")
    top15["IsEmployee"] = top15["IsEmployee"].map({True: "Yes", False: "No"})
    lines += [
        "### Failure rate by username (top 15)",
        "",
        f"Every username in the log ({len(rates):,}), employee or not. "
        f"Median failure rate across all usernames: {rates['FailureRate'].median():.2%}.",
        "",
        *md_table(top15),
        "",
        f"![Top 15 usernames by login failure rate]({chart})",
        "",
    ]

    # Logins after termination
    post = post_termination_logins(logins, employees)
    post.to_csv(ROOT / "post_termination_logins.csv", index=False)
    by_emp = (
        post.groupby(["EmployeeName", "EndDate"])
        .agg(Logins=("LogEntry", "size"),
             Successful=("LoginSuccess", lambda s: (s == "Success").sum()),
             FirstLogin=("LoginDate", "min"), LastLogin=("LoginDate", "max"))
        .reset_index()
        .sort_values("Logins", ascending=False)
    )
    lines += [
        "### Logins after termination (login Date at least 1 day after EndDate)",
        "",
        f"**{len(post):,} logins** by **{post['EmployeeName'].nunique()} former employees**. "
        "The full list (LogEntry, EmployeeName, EndDate, LoginDate, LoginSuccess, sorted by "
        "LogEntry) is in `post_termination_logins.csv`; summary by employee:",
        "",
        *md_table(by_emp),
        "",
        "First 10 rows of the full list:",
        "",
        *md_table(post.head(10).astype({"LogEntry": str})),  # IDs without thousands commas
        "",
    ]

    # Inactive accounts
    inactive = inactive_accounts(logins, employees)
    lines += [
        f"### Inactive accounts (not terminated, last login 30+ days before {TODAY:%Y-%m-%d})",
        "",
        f"**{len(inactive)} employees.**",
        "",
        *md_table(inactive),
        "",
    ]

    # Non-employee logins
    outsiders = non_employee_logins(logins, employees)
    outcome = outsiders["LoginSuccess"].value_counts()
    failed_by_country = (
        outsiders[outsiders["LoginSuccess"] == "Failure"]["Country"]
        .value_counts().rename_axis("Country").reset_index(name="FailedAttempts")
    )
    usernames = ", ".join(f"`{u}`" for u in sorted(outsiders["UserName"].unique()))
    lines += [
        "### Login attempts with no matching employee username",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Attempts | {len(outsiders):,} |",
        f"| Successful | {outcome.get('Success', 0):,} |",
        f"| Failed | {outcome.get('Failure', 0):,} |",
        f"| Usernames involved | {usernames} |",
        "",
        "Failed attempts by country:",
        "",
        *md_table(failed_by_country),
        "",
    ]
    return lines


def missing_log_entries(logins: pd.DataFrame) -> pd.DataFrame:
    """Every LogEntry number between the lowest and highest that is not in the log."""
    present = logins["LogEntry"]
    expected = pd.RangeIndex(present.min(), present.max() + 1)
    missing = expected.difference(pd.Index(present))
    return pd.DataFrame({"MissingLogEntry": missing}).sort_values("MissingLogEntry")


def deletion_gaps(logins: pd.DataFrame) -> pd.DataFrame:
    """One row per gap: the surviving records just before and just after it.

    Missing records have no date of their own, so a gap is dated by its neighbors.
    """
    ordered = logins.sort_values("LogEntry").reset_index(drop=True)
    step = ordered["LogEntry"].diff()
    after_idx = ordered.index[step > 1]
    before = ordered.loc[after_idx - 1].reset_index(drop=True)
    after = ordered.loc[after_idx].reset_index(drop=True)
    return pd.DataFrame({
        "Date": before["Date"],
        "BeforeTimestamp": before["Timestamp"],
        "AfterTimestamp": after["Timestamp"],
        "MissingCount": (after["LogEntry"] - before["LogEntry"] - 1).astype(int),
    })


def section_part4(logins: pd.DataFrame, employees: pd.DataFrame) -> list[str]:
    """Part 4: missing LogEntry numbers and who was active when records disappeared."""
    missing = missing_log_entries(logins)
    missing.to_csv(ROOT / "missing_log_entries.csv", index=False)
    gaps = deletion_gaps(logins)

    # When did the deletions happen?
    by_date = (
        gaps.groupby("Date")
        .agg(Gaps=("MissingCount", "size"), MissingEntries=("MissingCount", "sum"),
             FirstGapAfter=("BeforeTimestamp", "min"), LastGapBefore=("AfterTimestamp", "max"))
        .reset_index()
    )
    by_date["FirstGapAfter"] = by_date["FirstGapAfter"].dt.strftime("%H:%M:%S")
    # Show the date too when the last gap's next surviving record falls after midnight.
    by_date["LastGapBefore"] = [
        f"{ts:%H:%M:%S}" if ts.normalize() == d else f"{ts:%Y-%m-%d %H:%M:%S}"
        for ts, d in zip(by_date["LastGapBefore"], by_date["Date"])
    ]
    gap_dates = by_date["Date"]
    n_dates = len(gap_dates)

    # Test 1: who logged at least one attempt on every date that has a gap?
    on_gap_days = logins[logins["Date"].isin(gap_dates)]
    days_present = on_gap_days.groupby("UserName")["Date"].nunique().rename("GapDatesActive")

    # Test 2: who had a successful login in the 30 minutes before the first gap of each date?
    #   (Someone deleting records has to be logged in first.)
    first_gap = gaps.groupby("Date")["BeforeTimestamp"].min()
    window = pd.Timedelta(minutes=30)
    hits = {}
    for date, start in first_gap.items():
        in_window = logins[
            (logins["Timestamp"] >= start - window)
            & (logins["Timestamp"] <= start)
            & (logins["LoginSuccess"] == "Success")
        ]
        for user in in_window["UserName"].unique():
            hits[user] = hits.get(user, 0) + 1
    before_first_gap = pd.Series(hits, name="DatesLoggedInWithin30MinBeforeFirstGap", dtype=int)

    suspects = (
        pd.concat([days_present, before_first_gap], axis=1)
        .fillna(0).astype(int)
        .rename_axis("UserName").reset_index()
        .sort_values(["GapDatesActive", "DatesLoggedInWithin30MinBeforeFirstGap", "UserName"],
                     ascending=[False, False, True])
    )
    suspects = suspects.merge(
        with_employee_name(employees)[["UserName", "EmployeeName", "EndDate"]],
        on="UserName", how="left",  # keep non-employee usernames; their name stays blank
    )

    # Only one gap on May 30: who logged in just before it?
    single_gap_days = by_date[by_date["Gaps"] == 1]["Date"]

    lines = [
        "## Part 4 — Data integrity",
        "",
        f"**{len(missing):,} LogEntry numbers are missing** between "
        f"{logins['LogEntry'].min()} and {logins['LogEntry'].max()} "
        f"(full list in `missing_log_entries.csv`). They fall in {len(gaps):,} separate gaps, "
        f"all on {n_dates} dates.",
        "",
        "### When the records went missing",
        "",
        "Times are the surviving records on either side of the first and last gap that day.",
        "",
        *md_table(by_date),
        "",
        "### Who was active when records went missing",
        "",
        f"Usernames ranked by how many of the {n_dates} gap dates they made any login attempt on, "
        "then by how many of those dates they had a successful login in the 30 minutes before "
        "that day's first gap. Top 10:",
        "",
        *md_table(suspects.head(10)),
        "",
        f"Usernames active on all {n_dates} gap dates: "
        f"**{(suspects['GapDatesActive'] == n_dates).sum()}**.",
        "",
    ]
    for date in single_gap_days:
        gap = gaps[gaps["Date"] == date].iloc[0]
        nearby = logins[
            (logins["Timestamp"] >= gap["BeforeTimestamp"] - pd.Timedelta(hours=1))
            & (logins["Timestamp"] <= gap["AfterTimestamp"])
        ].sort_values("LogEntry")
        lines += [
            f"### The single gap on {date:%Y-%m-%d}",
            "",
            f"{len(logins[logins['Date'] == date]):,} attempts were logged that day. "
            "Attempts from one hour before the gap up to the record after it:",
            "",
            *md_table(nearby[["LogEntry", "UserName", "LoginTime", "LoginSuccess", "State"]]
                      .astype({"LogEntry": str})),
            "",
        ]
    return lines


HOLIDAYS = {
    "Memorial Day": pd.Timestamp("2022-05-30"),
    "Independence Day": pd.Timestamp("2022-07-04"),
    "Labor Day": pd.Timestamp("2022-09-05"),
    "Thanksgiving": pd.Timestamp("2022-11-24"),
}
BASELINE_WEEKS = 4  # same weekday, up to 4 weeks before and 4 weeks after


def holiday_summary(logins: pd.DataFrame) -> pd.DataFrame:
    """Holiday attempts vs. a baseline of the same weekday in nearby non-holiday weeks.

    Baseline = average attempts on the same weekday in the 4 weeks before and 4 weeks
    after, skipping other holidays and any dates outside the log's range. Using the same
    weekday controls for the weekday/weekend pattern seen in Part 2.
    """
    daily = logins.groupby("Date").size()
    first, last = daily.index.min(), daily.index.max()
    holiday_dates = set(HOLIDAYS.values())
    sundays = daily[daily.index.dayofweek == 6]

    rows = []
    for name, day in HOLIDAYS.items():
        comparison = [
            day + pd.Timedelta(weeks=k)
            for k in [*range(-BASELINE_WEEKS, 0), *range(1, BASELINE_WEEKS + 1)]
        ]
        comparison = [d for d in comparison if first <= d <= last and d not in holiday_dates]
        baseline = daily.reindex(comparison).mean()

        today = logins[logins["Date"] == day]
        actual = len(today)
        by_user = today["UserName"].value_counts()
        by_country = today["Country"].value_counts()
        top_user = by_user.index[0] if actual else None
        top_country = by_country.index[0] if actual else None
        rows.append({
            "Holiday": name,
            "Date": day.strftime("%Y-%m-%d"),
            "Weekday": day.day_name(),
            "ActualAttempts": actual,
            "BaselineAvgAttempts": round(baseline, 2),
            "BaselineDays": len(comparison),
            "BaselineDates": " ".join(d.strftime("%Y-%m-%d") for d in comparison),
            "ActualAsPctOfBaseline": round(actual / baseline * 100, 2),
            "MedianSundayAttempts": float(sundays.median()),
            "FailedAttempts": int((today["LoginSuccess"] == "Failure").sum()),
            "FailureRatePct": round((today["LoginSuccess"] == "Failure").mean() * 100, 2) if actual else None,
            "DistinctUsernames": today["UserName"].nunique(),
            "TopUserName": top_user,
            "TopUserAttempts": int(by_user.iloc[0]) if actual else None,
            "TopUserFailed": int((today[today["UserName"] == top_user]["LoginSuccess"] == "Failure").sum()) if actual else None,
            "TopCountry": top_country,
            "TopCountryAttempts": int(by_country.iloc[0]) if actual else None,
            "NonUSAttempts": int((today["Country"] != "United States").sum()),
        })
    return pd.DataFrame(rows)


def chart_holidays(summary: pd.DataFrame) -> str:
    """Grouped bars: actual holiday attempts next to the same-weekday baseline."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "holiday_logins_vs_baseline.png"
    x = range(len(summary))
    width = 0.36

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.bar([i - width / 2 - 0.01 for i in x], summary["BaselineAvgAttempts"], width,
           color=CHART_BLUE, label="Baseline: same weekday, nearby weeks (avg)", zorder=2)
    ax.bar([i + width / 2 + 0.01 for i in x], summary["ActualAttempts"], width,
           color=CHART_ORANGE, label="Actual on the holiday", zorder=2)
    for i, actual in zip(x, summary["ActualAttempts"]):
        ax.text(i + width / 2 + 0.01, actual + 120, f"{actual:,}", ha="center",
                fontsize=8, color=TEXT_SECONDARY)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{h}\n{d}" for h, d in zip(summary["Holiday"], summary["Date"])])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_ylabel("Login attempts", color=TEXT_SECONDARY)
    ax.set_title("Holiday login attempts vs. baseline", loc="left",
                 color=TEXT_PRIMARY, fontsize=13, pad=12)
    ax.grid(axis="y", color=GRID_GRAY, linewidth=0.8, zorder=0)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False,
              fontsize=8, labelcolor=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def section_part5(logins: pd.DataFrame) -> list[str]:
    """Part 5: holiday logins vs. expectation."""
    summary = holiday_summary(logins)
    summary.to_csv(ROOT / "holiday_summary.csv", index=False)
    chart = chart_holidays(summary)
    shown = summary[["Holiday", "Date", "Weekday", "ActualAttempts", "BaselineAvgAttempts",
                     "ActualAsPctOfBaseline", "FailureRatePct", "DistinctUsernames",
                     "TopUserName", "TopUserAttempts", "TopCountry", "NonUSAttempts"]]
    return [
        "## Part 5 — Holidays",
        "",
        "**Expectation:** the company is closed, so attempts should be far below a normal "
        "working day. **Baseline:** the average number of attempts on the same weekday in the "
        f"{BASELINE_WEEKS} weeks before and {BASELINE_WEEKS} weeks after each holiday (other "
        "holidays and dates outside the log are skipped; Thanksgiving has only the 4 weeks "
        "before, because the log ends 2022-11-30). For reference, the median Sunday has "
        f"{summary['MedianSundayAttempts'].iloc[0]:,.0f} attempts. Full detail, including the "
        "baseline dates used, is in `holiday_summary.csv`.",
        "",
        *md_table(shown),
        "",
        f"![Holiday login attempts vs. baseline]({chart})",
        "",
    ]


# Part 6 thresholds.
EARTH_RADIUS_MILES = 3958.8
MIN_FLAG_MILES = 100    # below this, IP-based location error and local commuting explain the move
MAX_DRIVE_MPH = 60      # faster than this, door to door, means the user could not have driven
FLIGHT_MPH = 500        # roughly airliner cruising speed; above this is physically impossible
# IP-geolocation "country-level only" default point (geographic center of the contiguous U.S.).
DEFAULT_US_POINT = (38.0, -97.0)


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance in miles between two latitude/longitude points (vectorized)."""
    lat1, lon1, lat2, lon2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a))


def consecutive_us_pairs(logins: pd.DataFrame) -> pd.DataFrame:
    """Each U.S. login paired with the same username's previous U.S. login."""
    us = logins[logins["Country"] == "United States"].sort_values(
        ["UserName", "Timestamp", "LogEntry"]
    )
    cols = ["LogEntry", "Timestamp", "LoginSuccess", "IPAddress", "Latitude", "Longitude", "State"]
    prev = us.groupby("UserName")[cols].shift()
    pairs = pd.concat(
        [us[["UserName"]],
         prev.add_prefix("Prev"),
         us[cols]],
        axis=1,
    ).dropna(subset=["PrevLogEntry"])
    pairs["PrevLogEntry"] = pairs["PrevLogEntry"].astype(int)
    pairs["DistanceMiles"] = haversine_miles(
        pairs["PrevLatitude"], pairs["PrevLongitude"], pairs["Latitude"], pairs["Longitude"]
    )
    pairs["HoursElapsed"] = (pairs["Timestamp"] - pairs["PrevTimestamp"]).dt.total_seconds() / 3600
    # Null, not infinity, when two logins share a timestamp; distance is what matters then.
    pairs["ImpliedMPH"] = pairs["DistanceMiles"] / pairs["HoursElapsed"].where(pairs["HoursElapsed"] > 0)
    pairs["SameDay"] = pairs["Timestamp"].dt.date == pairs["PrevTimestamp"].dt.date
    at_default = lambda lat, lon: (lat == DEFAULT_US_POINT[0]) & (lon == DEFAULT_US_POINT[1])
    pairs["UsesDefaultUSPoint"] = (
        at_default(pairs["PrevLatitude"], pairs["PrevLongitude"])
        | at_default(pairs["Latitude"], pairs["Longitude"])
    )
    return pairs


def distance_flags(pairs: pd.DataFrame) -> pd.DataFrame:
    """Pairs at least MIN_FLAG_MILES apart that would need more than MAX_DRIVE_MPH to cover."""
    flagged = pairs[
        (pairs["DistanceMiles"] >= MIN_FLAG_MILES)
        & ((pairs["ImpliedMPH"] > MAX_DRIVE_MPH) | pairs["ImpliedMPH"].isna())
    ].copy()
    flagged["FlagReason"] = np.where(
        flagged["ImpliedMPH"].isna() | (flagged["ImpliedMPH"] > FLIGHT_MPH),
        f"faster than {FLIGHT_MPH} mph: not physically possible",
        f"over {MAX_DRIVE_MPH} mph across {MIN_FLAG_MILES}+ miles: would require a flight",
    )
    out = flagged.rename(columns={
        "PrevTimestamp": "PrevLoginTime", "Timestamp": "LoginTime",
        "PrevLoginSuccess": "PrevLoginSuccess", "PrevState": "PrevState",
    })[[
        "UserName",
        "PrevLogEntry", "PrevLoginTime", "PrevState", "PrevLatitude", "PrevLongitude",
        "PrevIPAddress", "PrevLoginSuccess",
        "LogEntry", "LoginTime", "State", "Latitude", "Longitude", "IPAddress", "LoginSuccess",
        "DistanceMiles", "HoursElapsed", "ImpliedMPH", "SameDay", "UsesDefaultUSPoint",
        "FlagReason",
    ]]
    out[["DistanceMiles", "HoursElapsed", "ImpliedMPH"]] = (
        out[["DistanceMiles", "HoursElapsed", "ImpliedMPH"]].round(2)
    )
    return out.sort_values(["UserName", "LogEntry"]).reset_index(drop=True)


def chart_distance(pairs: pd.DataFrame, flags: pd.DataFrame) -> str:
    """Distance vs. hours elapsed for every 100+ mile pair, flagged pairs in orange,
    with lines showing what 60 mph (driving) and 500 mph (flying) would allow."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "distance_vs_time.png"
    long_moves = pairs[pairs["DistanceMiles"] >= MIN_FLAG_MILES]
    flagged_ids = set(flags["LogEntry"])
    ordinary = long_moves[~long_moves["LogEntry"].isin(flagged_ids)]
    x_max = 48

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.scatter(ordinary["HoursElapsed"].clip(upper=x_max), ordinary["DistanceMiles"],
               s=14, color="#b3b3b3", alpha=0.6, linewidths=0, zorder=2,
               label=f"Not flagged ({len(ordinary):,} pairs {MIN_FLAG_MILES}+ mi apart)")
    ax.scatter(flags["HoursElapsed"], flags["DistanceMiles"], s=28, color=CHART_ORANGE,
               edgecolors="white", linewidths=0.8, zorder=3,
               label=f"Flagged ({len(flags):,} pairs)")
    hours = np.linspace(0, x_max, 200)
    for mph, style in ((MAX_DRIVE_MPH, "--"), (FLIGHT_MPH, ":")):
        ax.plot(hours, hours * mph, style, color=TEXT_SECONDARY, linewidth=1, zorder=1)
    ax.text(30.5, 1560, f"{MAX_DRIVE_MPH} mph (driving limit)", fontsize=8, color=TEXT_SECONDARY)
    ax.text(4.2, 1950, f"{FLIGHT_MPH} mph (flying limit)", fontsize=8, color=TEXT_SECONDARY)
    ax.set_xlim(0, x_max)
    ax.set_ylim(0, 2100)
    ax.set_xticks(range(0, x_max + 1, 6))
    ax.set_xlabel(f"Hours since the user's previous U.S. login (pairs over {x_max} h shown at {x_max})",
                  color=TEXT_SECONDARY)
    ax.set_ylabel("Miles between the two logins", color=TEXT_SECONDARY)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title("Distance vs. time between consecutive U.S. logins", loc="left",
                 color=TEXT_PRIMARY, fontsize=13, pad=12)
    ax.grid(color=GRID_GRAY, linewidth=0.8, zorder=0)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(TEXT_SECONDARY)
    ax.legend(loc="center right", frameon=False, fontsize=8, labelcolor=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def section_part6(logins: pd.DataFrame) -> list[str]:
    """Part 6: consecutive U.S. logins too far apart for the time between them."""
    pairs = consecutive_us_pairs(logins)
    flags = distance_flags(pairs)
    flags.to_csv(ROOT / "distance_flags.csv", index=False)
    chart = chart_distance(pairs, flags)

    long_moves = pairs[pairs["DistanceMiles"] >= MIN_FLAG_MILES]
    by_user = (
        flags.groupby("UserName")
        .agg(FlaggedPairs=("LogEntry", "size"),
             States=("State", lambda s: ", ".join(sorted(set(s) | set(flags.loc[s.index, "PrevState"])))),
             MedianMiles=("DistanceMiles", "median"),
             MinHours=("HoursElapsed", "min"),
             MaxMPH=("ImpliedMPH", "max"),
             SameDayPairs=("SameDay", "sum"),
             UsesDefaultUSPoint=("UsesDefaultUSPoint", "sum"))
        .reset_index()
        .sort_values("FlaggedPairs", ascending=False)
    )
    by_user["SameDayPairs"] = by_user["SameDayPairs"].astype(int)
    by_user["UsesDefaultUSPoint"] = by_user["UsesDefaultUSPoint"].astype(int)
    fastest = pairs["ImpliedMPH"].max()
    default_long = long_moves["UsesDefaultUSPoint"].sum()

    return [
        "## Part 6 — Travel distance",
        "",
        "**Method:** U.S. logins only. Each login is paired with the same username's previous U.S. "
        "login (by timestamp). Distance is the great-circle (haversine) distance between the two "
        "latitude/longitude points, in miles; implied speed is distance ÷ hours elapsed.",
        "",
        f"**Expectation:** a person can drive about {MAX_DRIVE_MPH} mph door to door and fly about "
        f"{FLIGHT_MPH} mph. Moves under {MIN_FLAG_MILES} miles are expected: IP-based locations "
        "are approximate and people commute. **A pair is flagged** when the two logins are at least "
        f"{MIN_FLAG_MILES} miles apart **and** the implied speed is over {MAX_DRIVE_MPH} mph "
        "(the user would have had to fly), or over "
        f"{FLIGHT_MPH} mph / zero elapsed time (physically impossible).",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Consecutive U.S. login pairs examined | {len(pairs):,} |",
        f"| Pairs {MIN_FLAG_MILES}+ miles apart | {len(long_moves):,} |",
        f"| … of which involve the {DEFAULT_US_POINT} default U.S. point | {default_long:,} |",
        f"| Fastest implied speed of any pair | {fastest:,.2f} mph |",
        f"| **Flagged pairs** | **{len(flags):,}** |",
        f"| **Flagged pairs on the same day** | **{int(flags['SameDay'].sum()):,}** |",
        f"| Flagged as physically impossible (>{FLIGHT_MPH} mph) | "
        f"{(flags['FlagReason'].str.startswith('faster')).sum():,} |",
        "",
        "Flagged pairs by username (full detail in `distance_flags.csv`):",
        "",
        *md_table(by_user),
        "",
        f"![Distance vs. time between consecutive U.S. logins]({chart})",
        "",
    ]


# Part 7: a common lockout policy locks an account after 5 failed attempts within 15 minutes.
LOCKOUT_FAILURES = 5
LOCKOUT_WINDOW = pd.Timedelta(minutes=15)


def failure_streaks(logins: pd.DataFrame) -> pd.DataFrame:
    """Runs of consecutive failed attempts by the same username, in time order.

    For each run: its length, time span, IPs/countries used, whether the user's very
    next attempt succeeded, and whether LOCKOUT_FAILURES of its failures fell within
    LOCKOUT_WINDOW (i.e. a typical lockout policy would have fired).
    """
    ordered = logins.sort_values(["UserName", "Timestamp", "LogEntry"]).reset_index(drop=True)
    failed = ordered["LoginSuccess"].eq("Failure")
    new_user = ordered["UserName"].ne(ordered["UserName"].shift())
    run_id = (failed.ne(failed.shift()) | new_user).cumsum()
    ordered["RunId"] = run_id

    runs = (
        ordered[failed]
        .groupby("RunId")
        .agg(UserName=("UserName", "first"), Failures=("LogEntry", "size"),
             FirstFailure=("Timestamp", "min"), LastFailure=("Timestamp", "max"),
             DistinctIPs=("IPAddress", "nunique"),
             AnyNonUS=("Country", lambda c: bool((c != "United States").any())))
    )
    # The attempt right after a run (if the same user) is necessarily a success.
    first_of_next = ordered.groupby("RunId").head(1).set_index("RunId")
    nxt = first_of_next.reindex(runs.index + 1)
    runs["EndedInSuccess"] = nxt["UserName"].to_numpy() == runs["UserName"].to_numpy()
    runs["NextSuccessTime"] = nxt["Timestamp"].where(runs["EndedInSuccess"].to_numpy()).to_numpy()

    # Fastest LOCKOUT_FAILURES consecutive failures inside each run.
    k = LOCKOUT_FAILURES
    times = ordered.loc[failed, ["RunId", "Timestamp"]]
    span_k = times["Timestamp"] - times.groupby("RunId")["Timestamp"].shift(k - 1)
    runs["FastestSpanForLockoutCount"] = span_k.groupby(times["RunId"]).min()
    runs["WouldTriggerLockout"] = runs["FastestSpanForLockoutCount"] <= LOCKOUT_WINDOW
    return runs.reset_index(drop=True)


def chart_failure_streaks(runs: pd.DataFrame) -> str:
    """How often each streak length occurs, with the lockout threshold marked."""
    CHARTS.mkdir(exist_ok=True)
    path = CHARTS / "failure_streaks.png"
    cap = 20
    shown = runs[runs["Failures"] <= cap]
    counts = shown["Failures"].value_counts().reindex(range(1, cap + 1), fill_value=0)
    then_in = shown[shown["EndedInSuccess"] & shown["WouldTriggerLockout"]]["Failures"] \
        .value_counts().reindex(range(1, cap + 1), fill_value=0)
    outliers = runs[runs["Failures"] > cap].sort_values("Failures", ascending=False)

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.bar(counts.index, counts.values, color="#b3b3b3", width=0.7, zorder=2,
           label="All streaks of that length")
    ax.bar(then_in.index, then_in.values, color=CHART_ORANGE, width=0.7, zorder=3,
           label=f"…{LOCKOUT_FAILURES}+ failures within {LOCKOUT_WINDOW.seconds // 60} min, "
                 "then logged in anyway")
    ax.set_yscale("log")
    ax.axvline(LOCKOUT_FAILURES - 0.5, color=TEXT_SECONDARY, linestyle="--", linewidth=1, zorder=4)
    ax.text(LOCKOUT_FAILURES - 0.3, counts.max() * 0.6,
            f"typical lockout:\n{LOCKOUT_FAILURES} failures", fontsize=8, color=TEXT_SECONDARY, va="top")
    note = "Off the chart: " + "; ".join(
        f"{r.UserName} {r.Failures:,} in a row" for r in outliers.itertuples()
    )
    ax.text(cap, counts.max() * 0.6, note, ha="right", va="top", fontsize=8, color=TEXT_SECONDARY)
    ax.set_xticks(range(1, cap + 1))
    ax.set_xlim(0.4, cap + 0.6)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("Consecutive failed attempts by one username (streak length)",
                  color=TEXT_SECONDARY)
    ax.set_ylabel("Number of streaks (log scale)", color=TEXT_SECONDARY)
    ax.set_title("How many failures in a row users reach", loc="left",
                 color=TEXT_PRIMARY, fontsize=13, pad=12)
    ax.grid(axis="y", color=GRID_GRAY, linewidth=0.8, zorder=0)
    ax.tick_params(colors=TEXT_SECONDARY, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_SECONDARY)
    ax.legend(loc="center right", frameon=False, fontsize=8, labelcolor=TEXT_SECONDARY)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.relative_to(ROOT).as_posix()


def section_part7(logins: pd.DataFrame) -> list[str]:
    """Part 7: consecutive-failure streaks as a test of the account-lockout control,
    plus two other checks that came up clean."""
    runs = failure_streaks(logins)
    chart = chart_failure_streaks(runs)
    win = LOCKOUT_WINDOW.seconds // 60
    long_runs = runs[runs["Failures"] >= LOCKOUT_FAILURES]
    bypass = runs[runs["WouldTriggerLockout"] & runs["EndedInSuccess"]]
    bypass_out = bypass.assign(
        MinutesToSuccess=((bypass["NextSuccessTime"] - bypass["LastFailure"])
                          .dt.total_seconds() / 60).round(2)
    )
    bypass_out[["UserName", "Failures", "FirstFailure", "LastFailure", "NextSuccessTime",
                "MinutesToSuccess", "DistinctIPs", "AnyNonUS"]] \
        .sort_values(["UserName", "FirstFailure"]) \
        .to_csv(ROOT / "lockout_exceptions.csv", index=False)

    by_user = (
        bypass_out.groupby("UserName")
        .agg(Streaks=("Failures", "size"), LongestStreak=("Failures", "max"),
             MedianMinutesToSuccess=("MinutesToSuccess", "median"),
             MaxIPsInAStreak=("DistinctIPs", "max"))
        .reset_index()
        .sort_values(["Streaks", "UserName"], ascending=[False, True])
    )
    median_per_user = by_user["Streaks"].median()

    # Other checks that came up clean, kept so the reader can see they were done.
    us = logins[logins["Country"] == "United States"]
    overnight = (us["Timestamp"].dt.hour < 5).sum()
    users_per_ip = logins.groupby("IPAddress")["UserName"].nunique()
    shared_ips = (users_per_ip >= 40).sum()

    return [
        "## Part 7 — Found on our own: failed-login streaks and account lockout",
        "",
        "**What was checked:** for every username, runs of consecutive failed attempts with no "
        "success in between, in time order. A common lockout control locks an account after "
        f"{LOCKOUT_FAILURES} failures within {win} minutes; a streak that hits that and is followed "
        "by a successful login means either no lockout exists or it was reset very quickly. "
        f"Every such streak is listed in `lockout_exceptions.csv`.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Failure streaks (all lengths) | {len(runs):,} |",
        f"| Streaks of {LOCKOUT_FAILURES}+ failures | {len(long_runs):,} |",
        f"| Streaks with {LOCKOUT_FAILURES} failures inside {win} min **then a successful login** | "
        f"**{len(bypass):,}** |",
        f"| … usernames involved | {bypass['UserName'].nunique():,} |",
        f"| … median minutes from last failure to the success | "
        f"{bypass_out['MinutesToSuccess'].median():,.2f} |",
        f"| … streaks using a single IP address | {(bypass['DistinctIPs'] == 1).sum():,} |",
        f"| … streaks from outside the U.S. | "
        f"{bypass['AnyNonUS'].sum():,} |",
        f"| Median such streaks per username | {median_per_user:,.0f} |",
        "",
        "Usernames with the most lockout-level streaks followed by a success (top 10):",
        "",
        *md_table(by_user.head(10)),
        "",
        f"![How many failures in a row users reach]({chart})",
        "",
        "**Other checks that came up clean:**",
        "",
        f"- U.S. attempts between midnight and 5 a.m.: {overnight:,}. Nobody logs in overnight, "
        "so there is no after-hours pattern to chase (and also no night shift).",
        f"- IP addresses used by 40+ different usernames: {shared_ips:,}. These are shared office / "
        "VPN addresses, which is why most users show about 17 IPs each; not a sign of account sharing.",
        "",
    ]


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
    lines += section_part3(logins, employees)
    lines += section_part4(logins, employees)
    lines += section_part5(logins)
    lines += section_part6(logins)
    lines += section_part7(logins)

    FACTS.write_text("\n".join(lines))
    print(f"Wrote {FACTS}")


if __name__ == "__main__":
    main()
