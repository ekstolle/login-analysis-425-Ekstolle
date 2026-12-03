# Findings and Interpretation

**Course/NetID:** ACC 425, ekstolle

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

The pattern makes sense for an office workforce: weekdays are steady at roughly 230,000–250,000 attempts each, while Saturday drops to about 60,000 and Sunday to about 22,000. That fits a normal Monday–Friday schedule with some weekend work, and Saturday being nearly three times Sunday suggests some staff work Saturdays. The chart makes the weekday/weekend cliff obvious at a glance and shows the five weekdays are about level. In the table, small differences like Tuesday vs. Thursday look more meaningful than they are.

## Part 3 — The failure-rate list

The top username is `Admin`, which failed on every one of its 1,277 attempts and doesn't belong to any employee. Admin is a generic, high-privilege account name that attackers guess first, and the attempts came from dozens of countries, which looks like an outside password-guessing attack rather than a forgetful employee. Second is `EJeanneau51` at 82% failures over more than 10,000 attempts, far above the 19% median, which suggests someone repeatedly guessing that employee's password.

**Post-termination logins:** 4,595 logins came from 5 people after their termination dates, most of them successful. Kameko Mathwen was terminated in 2013 but logged in 3,255 times in 2022. The other four left between late September and November 2022 and kept logging in afterwards.

**Inactive accounts (30+ days, not terminated):** Two current employees haven't logged in for 30+ days as of December 1, 2022: AFilon70 (107 days, last login 2022-08-16) and EJeanneau51 (45 days, last login 2022-10-17).

**Non-employee logins:** 1,277 attempts used a username not in the employee file. All were by `Admin`, none succeeded, and they came from 42 countries, led by China (220), Canada (168), Germany (159) and the United Kingdom (96).

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

**Candidate:** ABovaird72 (Alena Bovaird) — she is the only one of 472 usernames active on all 13 dates with missing records, she logged in successfully within 30 minutes before the first gap on every one of those dates, and on the quiet May 30 holiday her single login came 28 minutes before that day's only missing record.

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I expected far fewer logins than a normal working day because the company is closed. My baseline is the average number of attempts on the same weekday in the 4 weeks before and 4 weeks after each holiday (Thanksgiving only has the 4 weeks before, because the log ends November 30), which controls for the weekday/weekend pattern from Part 2. Memorial Day (164 attempts vs. a baseline of 8,222), Labor Day (169 vs. 7,943) and Thanksgiving (180 vs. 8,453) each came in at about 2% of the baseline, from roughly 115–125 US users with normal failure rates. Independence Day did not: it had 8,533 attempts, 104% of its 8,218 baseline, with a 99% failure rate. 8,445 of those attempts were against the single username EJeanneau51 and 8,444 came from North Korea; only 89 came from the United States, in line with the other holidays. That looks like a password-guessing attack on one account, timed for a day when no one was working, and it explains EJeanneau51's 82% failure rate in Part 3.

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
