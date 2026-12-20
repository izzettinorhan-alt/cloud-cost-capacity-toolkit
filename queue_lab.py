from queue_model import simulate
from rightsizing import Candidate,evaluate

def main():
    for a in ([0,1,2,3,4,5,6,7],[0,0,0,0,4,4,4,4]):
        for n in (1,2):
            r=simulate(a,[1]*8,workers=n,deadline=2)
            print(a,"workers",n,"wait",r.mean_wait,"p95",r.p95_latency,
                  "misses",r.deadline_misses,"drain",r.drain_time)
    candidates=[
        Candidate("current",2,".16",8),
        Candidate("small",2,".10",4),
        Candidate("small-more",3,".10",4),
        Candidate("large",2,".22",12),
        Candidate("tiny",3,".06",2)]
    scenarios={
        "steady":([0,1,2,3,4,5,6,7],
            {c.name:[{"current":"1","small":"1.5","small-more":"1.5","large":".8","tiny":"1"}[c.name]]*8 for c in candidates}),
        "burst":([0,0,0,0,4,4,4,4],
            {c.name:[{"current":"1","small":"1.5","small-more":"1.5","large":".8","tiny":"1"}[c.name]]*8 for c in candidates})}
    for r in evaluate(candidates,scenarios,hours=720,p95_limit=2,deadline=2,miss_limit="0",required_memory_gb=4):
        print(r)

if __name__=="__main__":
    main()
