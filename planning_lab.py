from planning import empirical_radius, error_band, evaluate_bands, budget_view, alert_keys

def main():
    errors = [-8,-4,0,3,5,7,9,12]
    radius = empirical_radius(errors,".75")
    points = [112,116,120,117]
    bands = [error_band(p,radius) for p in points]
    print("radius",radius,"bands",bands)
    print("evaluation",evaluate_bands([111,120,130,108],bands))
    plan = [10]*5 + [20]*5
    r = budget_view(daily_plan=plan,elapsed=4,actual=48,remaining_forecast=120)
    print("day 4",r)
    print("alerts",alert_keys(r,threshold=1,ready=True))
    r = budget_view(daily_plan=plan,elapsed=9,actual=150,remaining_forecast=20)
    print("day 9",r)
    print("new alerts",alert_keys(r,threshold=1,ready=True,previously_sent=("forecast",)))
    print("stale",alert_keys(r,threshold=1,ready=False))

if __name__ == "__main__":
    main()
