from governance import Policy,Change,ExceptionGrant,evaluate
from savings import bridge,Claim,total_disjoint

policy=Policy("p1",10000,("search","extract"),("finance",))
change=Change("c7","search","prod",13000,True)
grant=ExceptionGrant("e1","c7","prod","p1","finance",2,5,15000)
case=dict(prior_units=1000,post_units=1500,old_rate=8,old_fixed=2000,
          actual_recurring=11000,transition=1000,complete=True,quality_ok=True,scope_ok=True)
if __name__=="__main__":
    for t in (1,2,4,5):
        print(t,evaluate(policy,change,[grant],now=t))
    print("missing evidence",evaluate(policy,Change("c7","search","prod",13000,False),[grant],now=3))
    print("bridge",bridge(**case))
    print("quality failure",bridge(**(case|{"quality_ok":False})))
    print("disjoint",total_disjoint([Claim("a","compute",0,1,2000),Claim("b","compute",1,2,-300)]))
    try:
        total_disjoint([Claim("a","compute",0,2,2000),Claim("b","compute",1,3,300)])
    except ValueError as e:
        print("rejected",e)
