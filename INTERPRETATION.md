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
- Agent's answer: _(Answered by Claude Code acting as the agent in the same session that built `bot.py`, not in a separate claude.ai Chat.)_ **Justification:** Of the 472 usernames in the log, only ABovaird72 was active on all 13 dates on which LogEntry numbers are missing, and she had a successful login within 30 minutes before the first gap on every one of those dates — including Memorial Day, when the office was closed, she logged in only once, and the day's only missing record falls 28 minutes later. This establishes repeated opportunity that no other user matches (the closest, CLidbetter84, matches 12 of 13 days), but it is circumstantial: the login log cannot show who issued a delete. **Additional test:** Obtain the database or system audit trail and the access-rights listing for the authentication log, and confirm whether ABovaird72's account holds delete rights on that table and actually issued deletes at the times of the 418 gaps.
- Do you agree? Yes. The agent's justification rests on the same evidence I found and is careful to call it opportunity, not proof. I agree the audit-trail and access-rights check is needed before naming her, because CLidbetter84 comes within one day of the same pattern and the login log alone cannot show who removed the records.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I expected far fewer logins than a normal working day because the company is closed. My baseline is the average number of attempts on the same weekday in the 4 weeks before and 4 weeks after each holiday (Thanksgiving only has the 4 weeks before, because the log ends November 30), which controls for the weekday/weekend pattern from Part 2. Memorial Day (164 attempts vs. a baseline of 8,222), Labor Day (169 vs. 7,943) and Thanksgiving (180 vs. 8,453) each came in at about 2% of the baseline, from roughly 115–125 US users with normal failure rates. Independence Day did not: it had 8,533 attempts, 104% of its 8,218 baseline, with a 99% failure rate. 8,445 of those attempts were against the single username EJeanneau51 and 8,444 came from North Korea; only 89 came from the United States, in line with the other holidays. That looks like a password-guessing attack on one account, timed for a day when no one was working, and it explains EJeanneau51's 82% failure rate in Part 3.

The agent's take:
- Agent's answer: _(Answered by Claude Code acting as the agent in the same session that built `bot.py`, not in a separate claude.ai Chat.)_ Independence Day (July 4) doesn't match. It had 8,533 attempts, 104% of its same-weekday baseline, while the other three holidays were about 2%. Almost all of it is one username, EJeanneau51: 8,444 failed attempts from North Korea between 04:11 and 08:24, spread across 100 different IP addresses. The remaining 89 US attempts that day are in line with the other holidays, and EJeanneau51 never logged in from North Korea on any other day. This looks like an automated password-guessing (brute-force) attack timed for a day the office was closed. I would investigate: (1) whether any of those attempts eventually succeeded and what that session did; (2) why the account was not locked after repeated failures, i.e. whether a lockout control exists and fired; (3) the 100 IP addresses and whether they appear against other accounts; and (4) EJeanneau51's status with the employee and their manager, since the account has had no login since October 17 (Part 3).
- Do you agree? Yes. The agent picked out the same holiday, and the breakdown already in holiday_summary.csv (top username, top country, non-US attempts) supports its brute-force explanation. I especially agree with checking the account-lockout control: 8,444 failures in about four hours should have triggered a lockout, so its absence is itself a control finding for the SOC 2 report.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

I paired each U.S. login with the same username's previous U.S. login and measured the great-circle (haversine) distance between their coordinates and the hours between them. My expectation: a person covers at most about 60 mph door to door by car and about 500 mph by plane, and moves under 100 miles are normal because IP-based locations are approximate and people commute. A pair is flagged when the logins are at least 100 miles apart and the implied speed is over 60 mph, meaning the user would have had to fly. Of 1,281,988 consecutive U.S. pairs, 47 are flagged, and 0 of those are on the same day. No pair is physically impossible: the fastest is 219 mph. 46 of the 47 belong to MPiddlesden66 (Marney Piddlesden), who switches between Illinois and California, about 1,780 miles, overnight again and again from May to November. The other flag (DGrose49) involves the (38.0, −97.0) point that IP-location services use when they only know "somewhere in the U.S.", so it is a data artifact, not travel.

The agent's take:
- Agent's answer: _(Answered by Claude Code acting as the agent in the same session that built `bot.py`, not in a separate claude.ai Chat.)_ **Worth investigating vs. explainable:** a flagged pair is explainable when it is a one-off or occasional trip (a flight out, some days there, a flight back), when one end uses a coarse or default location such as (38.0, −97.0), or when the two locations are a known VPN exit and the office. It is worth investigating when the jumps repeat in a pattern no real traveler would keep up, when both locations are precise and stable (the same few IP addresses each time), when activity at the far end starts right when the office day starts, or when failures cluster at the new location. **Call 1 — DGrose49, 2022-11-15 23:50 (Champaign, IL coordinates) → 2022-11-16 07:57 (38.0, −97.0), 492 mi, 61 mph: explainable.** The second login uses the default U.S. point, so the distance is an artifact of imprecise location data, and 61 mph is right at the threshold. **Call 2 — MPiddlesden66, 2022-05-02 15:47 California → 2022-05-03 08:01 Illinois, 1,788 mi, 110 mph: worth investigating as part of the pattern.** One overnight flight is plausible on its own, but this user lands in a different one of the same two states 46 times in seven months: 75 Illinois days and 59 California days, each day entirely in one state, from a stable set of IP addresses at each end. **Call 3 — MPiddlesden66, 2022-06-16 23:46 Illinois → 2022-06-17 07:53 California, 1,782 mi, 219 mph, a failed login: worth investigating.** It is the fastest pair in the data. A red-eye flight leaving after midnight and logging in by 07:53 is barely possible, and both workdays begin at about the same clock time in each state, which suggests two people sharing one account or a remote-access setup rather than one commuter. Next step: confirm with HR and the manager whether Piddlesden works from two sites, and check the two IP ranges against the company's VPN and office network.
- Do you agree? Yes. The agent's rule of thumb (a one-off trip or coarse location data is explainable; a repeating, precise, two-site pattern is not) matches what the chart shows: one orange cluster at about 1,780 miles from a single user, and one point on the 60 mph line from the default location. I agree DGrose49 is a data artifact. I also agree MPiddlesden66 is the pair worth escalating. The individual flights are possible, but nobody commutes between Illinois and California 46 times in seven months, so the most likely explanation is shared credentials or an unapproved remote setup. That should be confirmed with HR and the network team before it is called a violation.

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
