from kube_scale import simulate

TRACE=(70,70,240,240,240,240,70,70,70,70)
def evaluate(trace=TRACE):
    cases={}
    for name,minimum,maximum in (("fixed",3,3),("lean",1,3),("warm",2,3)):
        rows=simulate(trace,minimum_nodes=minimum,maximum_nodes=maximum,
            slots_per_node=2,work_per_pod=40,node_delay=2,pod_delay=1,hold=2,node_price=10)
        cost=sum(r.cost_minor for r in rows)
        unmet=sum(r.unmet for r in rows)
        peak=max(r.unmet for r in rows)
        cases[name]=(cost,unmet,peak,unmet<=100 and peak<=100)
    return cases

if __name__=="__main__":
    for name,r in evaluate().items(): print(name, r)
    for name,minimum in (("lean",1),("warm",2)):
        print(name)
        for i,r in enumerate(simulate(TRACE,minimum_nodes=minimum,maximum_nodes=3,slots_per_node=2,
            work_per_pod=40,node_delay=2,pod_delay=1,hold=2,node_price=10)):
            print(i,r)
