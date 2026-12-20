"""Finite homogeneous-node planning scenario, not a Kubernetes controller."""
from dataclasses import dataclass
from kube_cost import whole

@dataclass(frozen=True)
class Tick:
    demand: int
    desired: int
    ready_nodes: int
    starting_nodes: int
    ready_pods: int
    pending_pods: int
    unmet: int
    cost_minor: int

def simulate(demand, *, minimum_nodes, maximum_nodes, slots_per_node,
             work_per_pod, node_delay, pod_delay, hold, node_price):
    for n in (minimum_nodes,maximum_nodes,slots_per_node,work_per_pod,node_delay,pod_delay,hold):
        whole(n,positive=True)
    whole(node_price)
    if maximum_nodes<minimum_nodes:
        raise ValueError("invalid bounds")
    demand=tuple(demand)
    if not demand:
        raise ValueError("empty trace")
    for x in demand: whole(x)
    nodes=minimum_nodes
    ready=minimum_nodes*slots_per_node
    node_due=[]
    pod_due=[]
    low=0
    rows=[]
    for t,x in enumerate(demand):
        nodes+=sum(d<=t for d in node_due)
        node_due=[d for d in node_due if d>t]
        ready+=sum(d<=t for d in pod_due)
        pod_due=[d for d in pod_due if d>t]
        desired=(x+work_per_pod-1)//work_per_pod
        target=max(minimum_nodes,min(maximum_nodes,(desired+slots_per_node-1)//slots_per_node))
        if target>nodes+len(node_due):
            node_due.extend([t+node_delay]*(target-nodes-len(node_due)))
        needed=max(0,min(desired,nodes*slots_per_node)-ready-len(pod_due))
        pod_due.extend([t+pod_delay]*needed)
        if not node_due and not pod_due and desired<=target*slots_per_node and target<nodes:
            low+=1
            if low>=hold:
                nodes=target
                ready=min(ready,nodes*slots_per_node)
                low=0
        else:
            low=0
        rows.append(Tick(x,desired,nodes,len(node_due),ready,max(0,desired-ready),
                         max(0,x-ready*work_per_pod),(nodes+len(node_due))*node_price))
    return tuple(rows)
