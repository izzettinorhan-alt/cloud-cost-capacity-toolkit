from forecast import forecast, rolling_score, workload_cost, cost_bridge

def main():
    values = [90,94,98,102,104,106,110,114,116,120]
    for method in ("last", "mean", "seasonal"):
        s = rolling_score(values,start=4,method=method,window=3)
        print(method, "n",s.count,"MAE",f"{s.mae:.4f}","bias",f"{s.bias:.4f}",
              "WAPE",f"{100*s.wape:.2f}%","next",forecast(values,method=method,window=3)[0])
    old = dict(outcomes=100000, attempts_per_outcome="1.08",
            cpu_seconds_per_attempt=18, hourly_rate=".10",gb_per_outcome=".004",
            gb_rate=".08",fixed=180)
    for n in (120000,150000,180000):
        new = old | dict(outcomes=n, attempts_per_outcome="1.04", cpu_seconds_per_attempt=15)
        result=workload_cost(**new)
        print(n,"hours",result.compute_hours,"compute",result.compute,"transfer",result.transfer,"total",result.total)
    for key, delta in cost_bridge(old,old | dict(outcomes=150000,attempts_per_outcome="1.04",cpu_seconds_per_attempt=15)):
        print(key,delta)

if __name__ == "__main__":
    main()
