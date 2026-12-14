import sys
sys.path.insert(0, '/Users/gaoch/GitHub/blender-3D/tools')
import importlib, labkit
importlib.reload(labkit)
from labkit import *

# ---- remove inaccurate parts ----
delete_names('Fridge_TopSoffit', 'KneeBack_Right', 'Counter_FrontRight')
delete_prefix('Upper_Back_', 'Upper_Left_', 'Upper_Right_')

L = Wall('left', 0.0)
B = Wall('back', 3.6)
R = Wall('right', 3.6)
F = Wall('front', 0.0)

# ---- wall cabinets matching the video (door counts: left 7, back 6, right 8) ----
run_row(L, upper, 'Upper_Left', 0.923, 3.588, [(0.8, 2), (0.72, 2), (0.62, 2), (0.5, 1)])
run_row(B, upper, 'Upper_Back', 0.355, 3.245, [(0.8, 2), (0.8, 2), (0.65, 1), (0.65, 1)])
run_row(R, upper, 'Upper_Right', 0.763, 3.548, [(0.63, 2), (0.63, 2), (0.63, 2), (0.45, 1), (0.45, 1)])

# ---- missing base cabinets ----
base(R, 'Base_Right', 2, 2.20, 2.88, doors=1)          # back-right corner single
R.box('KneeBack_Right', 1.80, 2.20, 0.15, 0.17, 0.0, 0.815, 'Stainless_Steel')
base(F, 'Base_Front', 1, 2.75, 3.43, doors=2, off=0.02)   # under front-right window
# counter trimmed to the column
F.box('Counter_FrontRight', 2.04, 3.43, 0.0, 0.72, 0.815, 0.85, 'Countertop_BlackPhenolic')

brighten_cabinet_blue()
bpy.ops.wm.save_mainfile()
print('C401 DONE objects:', len(bpy.data.objects))
