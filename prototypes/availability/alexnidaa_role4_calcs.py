"""AlexNidaa Role 4 - availability calculations (evidence for Deliverable D.9.1).
Pure Python, no external packages. Reproduce: python3 alexnidaa_role4_calcs.py"""

# D-E01 / SR-16: SLA downtime  T_down = (1 - A) * T_total
def downtime_min(a, hours=720):
    return (1 - a) * hours * 60

print("===== D-E01  SR-16 SLA downtime (30-day month = 720 h) =====")
for a in (0.999, 0.9995):
    print(f"A = {a*100:.2f}% -> max downtime = {downtime_min(a):.1f} min")
assert round(downtime_min(0.9995), 1) == 21.6

# D.3: RTO <= MTD per critical function
print("\n===== D.3  RTO <= MTD check =====")
for name, rto, mtd in [("CBF-01", 5, 15), ("CBF-02 triage", 5, 15),
                       ("CBF-02 other files", 5, 15), ("CBF-03", 5, 15)]:
    print(f"{name:20s} RTO {rto} <= MTD {mtd} -> {rto <= mtd} (margin {mtd-rto} min)")

# D.7.1: RPO-driven snapshot frequency
print("\n===== D.7.1  RPO-driven recovery-point frequency =====")
rpo = 5
per_hour = 60 // rpo
print(f"RPO {rpo} min -> interval <= {rpo} min -> {per_hour}/hour -> {per_hour*24}/day")
print("RPO 0 -> no backup interval can satisfy it -> synchronous commit required")

# D-E02 / D-E03 / D.6: capacity
print("\n===== D.6  Capacity (SR-17) =====")
users, rps = 2200, 150
print(f"peak {users} users x1.5 = {int(users*1.5)}; {rps} RPS x1.5 = {rps*1.5:.0f} RPS burst target")
print(f"traffic mix at {rps} RPS: mobile {rps*0.7:.0f} RPS, desktop {rps*0.3:.0f} RPS")
per_inst = 30  # hypothesis, to be validated by load test D-E02
for per_az in (3, 4):
    total = per_az * 3
    after = per_az * 2
    print(f"{per_az}/AZ = {total} instances: nominal {total*per_inst} RPS; "
          f"after one AZ lost {after} instances = {after*per_inst} RPS | "
          f">=150: {after*per_inst >= 150} | >=225 burst: {after*per_inst >= 225}")
print("Decision: 4 instances per AZ (12 total) so burst target survives a zone loss.")

# D-E05: recovery timeline check against the runbook targets
print("\n===== D.8  Runbook timeline (targets from detection) =====")
steps = [("1 Detection", 1), ("2 Assessment", 2), ("3 Failover", 3),
         ("4 Data recovery", 4), ("5 Service restoration", 5)]
for s, t in steps:
    print(f"{s:24s} by minute {t}")
print(f"Restoration at minute 5 <= RTO 5 <= MTD 15 -> margin {15-5} min")
