exec(open('rebase.py').read().split("\nif __name__=='__main__'")[0])
for order in (100,101,99):
 for method in (3,):
    for coefs in ((25,25,325),(75,-225,-225),(325,25,25),(-375,325,25),(-225,-225,75)):
        rec,acc=run3(order,method,coefs,"room.txt")
        if len(acc)==3 and min(acc)>round((depth(get("room.txt",order))+115)/2)+3:
            print('OK',order,method,coefs,rec,flush=True)
            break
