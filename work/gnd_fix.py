#!/usr/bin/env python3
import sys, json, math
sys.path.insert(0,'work')
from grid_router3 import GridRouter
GEO=sys.argv[1]; OUT=sys.argv[2]
r=GridRouter(GEO)
anch=json.load(open('work/gnd_anchor.json'))['anchors']
items=[]; fails=[]
def route(label,a,b,tl=10.0):
    res,err=r.route_pair('/GND',a,b,kind='signal',width=0.25,via_cost=0.5,b_penalty=1.5,time_limit=tl,start_layers=(0,),goal_layers=(0,))
    if res is None:
        print('FAIL',label,a,b,err,flush=True); fails.append(label); return False
    r.commit_items(res); items.extend(res)
    L=sum(((it['b'][0]-it['a'][0])**2+(it['b'][1]-it['a'][1])**2)**0.5 for it in res if it['type']=='track')
    nv=sum(1 for it in res if it['type']=='via')
    print(f'OK {label}: len {L:.1f} vias {nv}',flush=True)
    for it in res: print('   ',it['type'],it.get('layer',''),it.get('a'),it.get('b'),it.get('p'))
    return True
route('G1 C_IN1.2->via98.8',(129.1272,100.2128),(129.2,98.8))
route('G2 C_RETRY1.2->C_IPV1.2',(129.2,102.8),(129.1272,105.2328))
route('G3 CIN_C2->via166',(163.45,85.25),(166.0,87.75))
route('G4 R_BAT2->via133,117.8',(141.2072,117.7828),(133.0,117.8))
route('G5 R_EF2->R_IMON2.2',(145.4,111.4),(149.2272,100.2128))
route('G6 R_PV2->via158.8,101.2',(154.4,107.6),(158.8,101.2))
route('G7 C_VDD2.2->via146.8,133.0',(150.25,132.0),(146.8,133.0))
json.dump({'new_items':items,'failures':fails}, open(OUT,'w'), indent=1)
print('wrote',OUT,'items',len(items),'fails',fails)
