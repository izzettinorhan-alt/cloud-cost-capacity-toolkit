from kube_cost import NodeCost,Workload,allocate_node
from placement import Node,Pod,place

def main():
    node=NodeCost(4000,8192,80,40,10)
    workloads=[Workload("search","search",1000,1500,2048,1024),
               Workload("extract","extract",1000,500,2048,3072),
               Workload("system","shared",500,250,1024,512)]
    for basis in ("max","request"):
        print(basis,allocate_node(node,workloads,basis=basis))
    nodes=[Node("n1","A",4000,8192,100),Node("n2","B",4000,8192,100),Node("n3","C",4000,8192,100)]
    pods=[Pod("a",2000,2048),Pod("b",2000,2048),Pod("c",2000,6144),Pod("d",2000,6144)]
    for order in ("input","dominant"):
        print(order,place(nodes,pods,order=order))
    restricted=pods[:2]+[Pod("c",2000,6144,("A",)),Pod("d",2000,6144,("A",))]
    print("zone-restricted",place(nodes,restricted,order="dominant"))

if __name__=="__main__":
    main()
