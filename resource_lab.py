from storage_cost import Segment,Transfer,storage_cost
from managed_cost import invocation_cost,fleet_cost,linear_crossover

def main():
    hot=Segment("hot",1000,30,0,".001",operations=40000,operation_rate=".00001")
    early=Segment("hot",1000,10,0,".001",operations=40000,operation_rate=".00001")
    cold=Segment("cold",1000,20,30,".0004",retrieval_gb=400,retrieval_rate=".012",
                 operations=100000,operation_rate=".00001")
    edge=Transfer("store","consumer",200,".03")
    print("hot",storage_cost([hot],[edge]))
    print("tiered",storage_cost([early,cold],[edge]))
    for n in (1000000,2000000,3000000,4000000):
        a=invocation_cost(outcomes=n,attempts_per_outcome="1.25",duration_seconds=".4",
                          quantum_seconds=".1",memory_gb=1,per_request=".000002",per_gb_second=".00002")
        b=fleet_cost(outcomes=n,block_capacity=3000000,block_cost=20,per_outcome=".0000025",minimum_blocks=1)
        print(n,"invocation",a,"fleet",b)
    print("one-block crossover",linear_crossover(0,".0000125",20,".0000025"))

if __name__=="__main__":
    main()
