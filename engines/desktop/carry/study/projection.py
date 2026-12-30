"""Metered projection of five integer columns with directed radii."""
def projection(grab,q,d,columns,radii,active):
    coeff,unit=grab('poly',q,d)
    box=[]
    for col,f,z in zip(columns,radii,active,strict=True):
        if z==0:
            box.append((0,0))
        else:
            v=0
            for a,b in zip(col,coeff,strict=True):v=v+a*b
            radius=unit*f
            box.append((v-radius,v+radius))
    return box
