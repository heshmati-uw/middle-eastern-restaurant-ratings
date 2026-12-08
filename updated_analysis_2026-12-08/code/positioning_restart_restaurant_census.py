"""Bounded-memory restaurant census directly from all raw state metadata."""
from pathlib import Path
import json,gzip,csv,collections,hashlib
from positioning_restart_labels import classify
from positioning_restart_food import is_food
H=Path(__file__).resolve().parent;O=H/'positioning_restart'
src=Path(json.loads((H/'config.json').read_text())['source_root'])/'analysis/2025-08-18-rohan/inputs'
seen=set();source_counts=[];labels=collections.Counter()
fields=['gmap_id','name','primary_category','all_categories','latitude','longitude','explicit_category','explicit_name','mediterranean_category','positioning_provisional','source']
tmp=O/'metadata_restaurants.tmp'
with tmp.open('w',newline='',encoding='utf-8') as dst:
 w=csv.DictWriter(dst,fieldnames=fields);w.writeheader()
 for p in sorted(src.glob('meta-*.json.gz')):
  n=0
  for line in gzip.open(p,'rt',encoding='utf-8'):
   n+=1;r=json.loads(line);gid=r.get('gmap_id');cats=r.get('category') or [];primary=cats[0] if cats else '';name=r.get('name') or ''
   if not gid or gid in seen or not is_food(primary,cats,name):continue
   mecat,mename,med,group=classify(cats,name)
   seen.add(gid);labels[group]+=1
   w.writerow(dict(gmap_id=gid,name=name,primary_category=primary,all_categories=json.dumps(cats),latitude=r.get('latitude'),longitude=r.get('longitude'),explicit_category=mecat,explicit_name=mename,mediterranean_category=med,positioning_provisional=group,source=p.name))
  source_counts.append(dict(file=p.name,metadata_rows=n));print(p.name,n,flush=True)
tmp.replace(O/'metadata_food_businesses.csv')
with (O/'metadata_source_counts.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=['file','metadata_rows']);w.writeheader();w.writerows(source_counts)
summary=dict(metadata_rows=sum(x['metadata_rows'] for x in source_counts),food_businesses=len(seen),restaurant_businesses=len(seen),restaurants_only=True,provisional_label_counts=dict(labels),
 restaurant_gate_code_sha256=hashlib.sha256((H/'positioning_restart_food.py').read_bytes()).hexdigest(),
 note='Direct raw metadata census; first restaurant-qualifying record per gmap_id. Restaurant primary category and explicit diner/bistro/steak-house/grill/kebab-shop equivalents; lodging/equipment/supply categories excluded. Standalone cafes, bakeries, groceries and food retail excluded. These are metadata restaurants before cuisine verification and outcome eligibility. Labels remain undated.')
(O/'metadata_audit.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
