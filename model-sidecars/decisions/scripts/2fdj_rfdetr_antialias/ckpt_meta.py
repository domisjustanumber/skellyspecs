"""Print the training args that each RF-DETR checkpoint in model_cache/ holds. Run it in the export environment of Roboflow-Exporter."""
import torch
from pathlib import Path
for p in sorted(Path("model_cache").glob("*.pth")):
    c=torch.load(p,map_location="cpu",weights_only=False)
    print("=====",p.name,{k:type(v).__name__ for k,v in c.items()})
    for k,v in c.items():
        if k not in("model","args","optimizer","ema_model","lr_scheduler"): print("  ",k,str(v)[:200])
    a=c.get("args"); a=vars(a) if hasattr(a,"__dict__") else a
    if a: print("  args:",{k:v for k,v in sorted(a.items()) if len(str(v))<90 and "secret" not in k and "key" not in k})
