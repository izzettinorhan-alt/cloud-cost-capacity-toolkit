from telemetry import Reading,snapshot
cost=[Reading("a",1,2,1200,True),Reading("b",1,2,800,False),Reading("b",2,4,900,True)]
work=[Reading("a",1,1,100,True),Reading("b",1,3,200,True)]
if __name__=="__main__":
    for t in (2,3,4):
        print(t,snapshot(cost,work,("a","b"),cutoff=t))
