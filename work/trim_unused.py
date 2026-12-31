#!/usr/bin/env python3
"""Identify dangling stubs that are unused (net already connected) and write geo without them."""
import json, re, math, sys

geo=json.load(open('work/geo_cur.json'))
drc=json.load(open('work/refill_drc.json'))
# nets that are unconnected in DRC -> their dangling stubs are needed
un_nets=set()
for u in drc['unconnected_items']:
    for it in u['items']:
        if '[/' in it['description']:
            un_nets.add('/'+it['description'].split('[/')[1].split(']')[0])
un_nets.discard('/GND')
print('unconnected nets:', sorted(un_nets))

# parse dangling tracks from DRC violations
dang=[]
for v in drc['violations']:
    if v['type']!='track_dangling': continue
    it=v['items'][0]
    desc=it['description']; x=it['pos']['x']; y=it['pos']['y']
    m=re.search(r'\[(/[^\]]+)\]',desc); net=m.group(1)
    m2=re.search(r'length ([\d.]+) mm',desc); L=float(m2.group(1))
    m3=re.search(r'on ([FB])\.Cu',desc); layer=0 if m3.group(1)=='F' else 2
    best=None
    for t in geo['tracks']:
        if t['net']!=net or t['layer']!=layer: continue
        l=math.hypot(t['b'][0]-t['a'][0],t['b'][1]-t['a'][1])
        if abs(l-L)>0.005: continue
        dd=min(math.hypot(t['a'][0]-x,t['a'][1]-y),math.hypot(t['b'][0]-x,t['b'][1]-y))
        if best is None or dd<best[0]: best=(dd,t)
    dang.append((net,best[1],desc))

unused=[]; needed=[]
for net,t,desc in dang:
    if net in un_nets:
        needed.append((net,t))
    else:
        unused.append((net,t))
print('dangling total', len(dang), 'needed', len(needed), 'unused', len(unused))
for net,t in unused:
    print('  UNUSED', net, t['a'], t['b'], 'len', round(math.hypot(t['b'][0]-t['a'][0],t['b'][1]-t['a'][1]),3), t['uuid'])
# sanity: check each unused stub's pad still has another same-net track touching it
def seg_pt_dist(ax,ay,bx,by,px,py):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-ax,py-ay)
    tt=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(ax+tt*dx-px, ay+tt*dy-py)
unused_uuids={t['uuid'] for _,t in unused}
ok=True
for net,t in unused:
    # find pad at one end
    for p in geo['pads']:
        if p['net']!=net: continue
        if math.hypot(p['x']-t['a'][0],p['y']-t['a'][1])<0.05 or math.hypot(p['x']-t['b'][0],p['y']-t['b'][1])<0.05:
            # check other tracks/vias of same net touching pad
            alt=False
            for tt in geo['tracks']:
                if tt['net']!=net or tt['uuid']==t['uuid']: continue
                if seg_pt_dist(tt['a'][0],tt['a'][1],tt['b'][0],tt['b'][1],p['x'],p['y'])<0.05:
                    alt=True; break
            if not alt:
                for v in geo['vias']:
                    if v['net']==net and math.hypot(v['p'][0]-p['x'],v['p'][1]-p['y'])<0.05:
                        alt=True; break
            if not alt:
                print('  WARNING unused stub has no alternate pad connection:', net, p['ref'], p['pin'], t['a'], t['b'])
                ok=False
json.dump({'unused':[{'net':n,'uuid':t['uuid'],'a':t['a'],'b':t['b']} for n,t in unused],
           'needed':[{'net':n,'uuid':t['uuid'],'a':t['a'],'b':t['b']} for n,t in needed]},
          open('work/trim_list.json','w'), indent=1)
geo2=dict(geo)
geo2['tracks']=[t for t in geo['tracks'] if t['uuid'] not in unused_uuids]
json.dump(geo2, open('work/geo_trim.json','w'))
print('wrote geo_trim.json tracks', len(geo2['tracks']), 'ok', ok)
