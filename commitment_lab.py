from commitments import compare_portfolios
from pricing import evaluate_commitment
from decimal import Decimal as D

def main():
    pools={"general":(".07",".10"),"accelerated":(".15",".20")}
    scenarios={
        "low":{"general":[30,20,30,20],"accelerated":[5,0,5,0]},
        "plan":{"general":[50,60,40,50],"accelerated":[10,15,10,5]},
        "high":{"general":[80,70,90,60],"accelerated":[20,20,25,15]}}
    portfolios={"flexible":{"general":0,"accelerated":0},
                "conservative":{"general":20,"accelerated":0},
                "balanced":{"general":40,"accelerated":5},
                "aggressive":{"general":60,"accelerated":15}}
    for p in compare_portfolios(portfolios,scenarios,pools):
        print(p)
    r=evaluate_commitment(tuple(map(D,[50,60,40,50])),D(40),D(".07"),D(".10"))
    print("balanced general plan detail",r)
if __name__=="__main__":
    main()
