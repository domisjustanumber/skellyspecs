"""fp16 rows against fp32 rows of the stored parity arrays of YOLO26 and YOLOX (ADR-NHS9). numpy only.

The fp32 file stands for the original: its error is less than 0.002 px and 0.0001. Run it in the folder that holds the clones of
Ultralytics-Exporter (`Ultralytics-Exporter-v2`) and OpenMMLab-Exporter. The pairs need an IoU above 0.5.
"""
import sys
import numpy as np
def iou(a,b):
    b=b[:,:4]
    lt=np.maximum(a[:2],b[:,:2]); rb=np.minimum(a[2:],b[:,2:]); wh=np.clip(rb-lt,0,None); i=wh.prod(1)
    return i/(np.prod(a[2:]-a[:2])+np.prod(b[:,2:]-b[:,:2],axis=1)-i+1e-9)
def nms(b,s,t):
    keep=[]; o=list(np.argsort(-s,kind='stable'))
    while o:
        i=o.pop(0); keep.append(i)
        if o: v=iou(b[i],b[o]); o=[k for k,x in zip(o,v) if x<=t]
    return keep
def stats(v): v=np.asarray(v).ravel(); return f"n{len(v)} {np.median(v):.4g} / {np.sort(v)[-(-95*len(v)//100)-1]:.4g} / {v.max():.4g}"
def load(path,key,yolox):
    z=path
    if yolox: return np.c_[z[key+'__raw_boxes'],z[key+'__raw_scores'],np.zeros(len(z[key+'__raw_scores']))]
    return z[key+'__raw_output0']
def run(folder,size,thr,yolox=False,pose=False):
    a=np.load(f"{folder}/{size}.fp32.npz"); b=np.load(f"{folder}/{size}.fp16.npz")
    box=[];score=[];kp=[];ks=[];sides=[];n=0;bad=0;kbad=0;kn=0
    for f in a.files:
        if not (f.endswith('__raw_rows') and (f.startswith('coco_') or 'all' in sys.argv)): continue  # the dataset images, or all images with the argument `all`
        key=f[:-10]; p=load(a,key,yolox); q=load(b,key,yolox)
        pk=[i for i in range(len(p)) if p[i,4]>=thr]; qk=[i for i in range(len(q)) if q[i,4]>=thr]
        if yolox:
            pk=[pk[i] for i in nms(p[pk,:4],p[pk,4],.65)] if pk else []; qk=[qk[i] for i in nms(q[qk,:4],q[qk,4],.65)] if qk else []
        n+=len(pk); used=set(); 
        cand=[(iou(p[i,:4],q[[j]])[0],i,j) for i in pk for j in qk if p[i,5]==q[j,5]]
        pairs=[]; ui=set()
        for v,i,j in sorted(cand,reverse=True):
            if v>.5 and i not in ui and j not in used: ui.add(i);used.add(j);pairs.append((i,j))
        sides+=[round(float(p[i,4]),4) for i in pk if i not in ui]+[-round(float(q[j,4]),4) for j in qk if j not in used]
        for i,j in pairs:
            box.append(np.abs(p[i,:4]-q[j,:4]).max()); bad+=box[-1]>1 and iou(p[i,:4],q[[j]])[0]<.9; score.append(abs(p[i,4]-q[j,4]))
            if pose:
                P=p[i,6:].reshape(-1,3);Q=q[j,6:].reshape(-1,3); kp.append(np.abs(P[:,:2]-Q[:,:2]).max(1)); ks.append(np.abs(P[:,2]-Q[:,2])); dist=np.linalg.norm(P[:,:2]-Q[:,:2],axis=1); kbad+=(dist>max(1,.01*np.linalg.norm(p[i,2:4]-p[i,:2]))).sum(); kn+=len(dist)
    inf=[np.inf]*len(sides); box+=inf; score+=inf
    print(size,n,'clear: boxes',bad+len(sides),'of',len(box),'kp',kbad,'of',kn,'mean score %.4f'%np.mean(score[:len(score)-len(sides)]),'one-side',sides,'| box',stats(box),'| score',stats(score),*(('| kp',stats(kp),'| kps',stats(ks)) if pose else ()))
U="Ultralytics-Exporter-v2/payloads/"
print('yolo26 median/p95/max');[run(U+'yolo26/parity',s,.25) for s in 'nsmlx']
print('pose');[run(U+'yolo26-coco17/parity',s,.25,pose=True) for s in 'nsmlx']
print('yolox');[run("OpenMMLab-Exporter/handover/model-yolox-person@openmmlab-exporter/parity",s,.7,yolox=True) for s in ('nano','tiny','s','m','l','x')]
