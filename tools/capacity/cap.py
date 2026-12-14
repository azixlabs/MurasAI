"""Capacity model for MurasAI ENGP (docs/PERFORMANCE.md §3).

These are ASSUMPTION-DRIVEN ESTIMATES, not benchmark results.
Change the assumptions below and re-run: python3 tools/capacity/cap.py
"""

A = dict(
    dau=0.55,             # daily active / registered
    conc=0.15,            # peak-hour concurrent / DAU
    rpm=4,                # API requests per minute per active user
    burst=2.0,            # peak burst multiplier
    read=0.9,             # share of reads
    dbq_read=2.5,         # SQL queries per read request
    dbq_write=4,          # SQL queries per write request
    cache_hit=0.6,        # cache hit ratio for reads
    resp_kb=12,           # average gzip response size, KB
    pg_mb_user_yr=1.5,    # PostgreSQL growth per user per year, MB
    obj_mb_user_yr=25,    # object storage growth per user per year, MB
    ai_users=0.2,         # share of DAU using AI per day
    ai_req=5,             # AI requests per AI user per day
    ai_tok=1800,          # tokens per AI request (in + out)
    ai_seconds=8,         # average streaming duration, s
    ai_peak=3,            # AI peak factor within an 8h school day
    rps_per_vcpu=120,     # HYPOTHESIS, to be validated by k6 in Phase 11
    vcpu_per_inst=2,
)

print("| Registered | DAU | Concurrent | Peak RPS | SQL/s read / write | DB growth/yr "
      "| Files growth/yr | Egress peak | AI req/day (tokens) | AI concurrent | JUPITER |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for reg in [1_000, 10_000, 100_000, 1_000_000, 3_000_000]:
    dau = reg * A["dau"]
    conc = dau * A["conc"]
    peak = conc * A["rpm"] / 60 * A["burst"]
    reads = peak * A["read"]
    writes = peak - reads
    db_r = reads * A["dbq_read"] * (1 - A["cache_hit"])
    db_w = writes * A["dbq_write"]
    pg_gb = reg * A["pg_mb_user_yr"] / 1024
    obj_tb = reg * A["obj_mb_user_yr"] / 1024 / 1024
    egress_mbit = peak * A["resp_kb"] * 8 / 1024
    ai_day = dau * A["ai_users"] * A["ai_req"]
    ai_tok_m = ai_day * A["ai_tok"] / 1e6
    ai_conc = ai_day / (8 * 3600) * A["ai_seconds"] * A["ai_peak"]
    vcpu = max(2, peak / A["rps_per_vcpu"])
    inst = max(1 if reg <= 10_000 else 2, -(-vcpu // A["vcpu_per_inst"]))
    print(f"| {reg:,} | {dau:,.0f} | {conc:,.0f} | {peak:,.0f} | {db_r:,.0f} / {db_w:,.0f} "
          f"| {pg_gb:,.1f} GB | {obj_tb:,.2f} TB | {egress_mbit:,.0f} Mbit/s "
          f"| {ai_day:,.0f} ({ai_tok_m:,.1f}M) | {ai_conc:,.0f} | {vcpu:,.0f} vCPU -> {inst:.0f} inst |")
