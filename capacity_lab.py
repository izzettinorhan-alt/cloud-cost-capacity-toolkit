from capacity import Stage, worksheet

def main():
    stages=(Stage("extract","1.2",24,4,".12"),Stage("index",1,35,2,".15"))
    print("baseline",worksheet(stages,75))
    upgraded=(stages[0],Stage("index",1,35,3,".15"))
    print("index expansion",worksheet(upgraded,75))
    print("expansion at 85",worksheet(upgraded,85))

if __name__=="__main__":
    main()
