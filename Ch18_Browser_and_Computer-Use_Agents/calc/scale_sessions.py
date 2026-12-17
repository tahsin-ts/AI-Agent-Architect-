# Scenario 04 scaling: both designs at 1x, 3x and 10x the quote runs, with slots scaled too.
import sim_sessions as s

if __name__ == "__main__":
    print(f"{'scale':<6}{'runs':>6}{'slots':>6}  {'A logins':>9}{'A MFA':>7}{'A wrong':>8}  "
          f"{'B logins':>9}{'B MFA':>7}{'B wrong':>8}")
    for x in (1, 3, 10):
        s.RUNS_PER_DAY, s.SLOTS = 300 * x, 8 * x
        a, b = s.day("A"), s.day("B")
        print(f"{str(x) + 'x':<6}{300 * x:>6}{8 * x:>6}  {a['logins']:>9}{a['mfa']:>7}{a['wrong_account_reads']:>8}  "
              f"{b['logins']:>9}{b['mfa']:>7}{b['wrong_account_reads']:>8}")
