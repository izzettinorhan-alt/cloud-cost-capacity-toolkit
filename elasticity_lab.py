from elasticity import scale
from resilience import Domain,single_domain_cases,scoped_cost

def main():
    demand=[10,10,40,40,40,10,10,10,10,10]
    params=dict(initial=1,minimum=1,maximum=5,work_per_replica=10,
                target_fraction=1,lag=1,startup=2,down_hold=2,price_per_slot=".02")
    elastic=scale(demand,**params)
    for r in elastic.slots:
        print(r.tick,r.arrivals,r.observed,r.ready,r.starting,r.served,r.backlog,r.cost)
    for name,run in (("elastic",elastic),("fixed",scale(demand,**(params|dict(initial=4,minimum=4,maximum=4))))):
        print(name,"arrivals",run.total_arrivals,"served",run.total_served,"ending",run.ending_backlog,
              "peak",run.peak_backlog,"cost",run.cost,"starts",run.starts,"stops",run.stops)
    for name,ds in (
        ("baseline",(Domain("A",2,2,25,".12"),Domain("B",2,2,25,".12"),Domain("C",0,2,25,".12"))),
        ("spread",(Domain("A",2,2,25,".12"),Domain("B",2,2,25,".12"),Domain("C",2,2,25,".12"))),
        ("lean",(Domain("A",2,0,25,".12"),Domain("B",2,0,25,".12"),Domain("C",0,0,25,".12")))):
        print(name,"720h cost",scoped_cost(ds,720))
        for r in single_domain_cases(ds,75):
            print(r.unavailable,r.surviving_capacity,r.shortfall,r.feasible_in_model)
if __name__=="__main__":
    main()
