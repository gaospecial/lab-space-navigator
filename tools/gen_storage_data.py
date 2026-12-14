import json

scratch = '/Users/gaoch/.gemini/antigravity/brain/bf85ec09-3cca-4fb3-bf45-c765e0110853/scratch'

# Existing C401 items lookup by meshName
c401_known = {
    'Fridge_Door_0_1': ('F-01', '冰箱区', '冷藏上左门', ['常规抗体', 'PBS缓冲液', 'PCR试剂盒']),
    'Fridge_Door_0_0': ('F-02', '冰箱区', '冷藏上右门', ['酶标试剂', '细胞培养基', '标准品']),
    'Fridge_Door_1_1': ('F-03', '冰箱区', '冷冻下左门', ['-20℃ 酶制剂', '引物干粉', '甘油菌种']),
    'Fridge_Door_1_0': ('F-04', '冰箱区', '冷冻下右门', ['冻存样本盒', '冰袋', '备用血清']),
    'Base_Left_1_Drawer': ('L-D1', '左侧实验台', '抽屉', ['单道移液器', '10uL/200uL 枪头盒', '记号笔']),
    'Base_Left_1_Door': ('L-C1', '左侧实验台', '底柜', ['500mL 烧杯', '三角瓶', '量筒套装']),
    'Base_Left_2_Drawer': ('L-D2', '左侧实验台', '抽屉', ['一次性丁腈手套', '封口膜', '称量纸']),
    'Base_Left_2_Door': ('L-C2', '左侧实验台', '底柜', ['废液收集桶', '洗瓶', '备用管架']),
    'Base_Back_1_Drawer_-1': ('B-D1', '后侧主台', '抽屉', ['多道移液器', '剪刀/镊子工具组']),
    'Base_Back_1_Drawer_1': ('B-D2', '后侧主台', '抽屉', ['PCR八连管', '光学封板膜']),
    'Base_Back_1_Door_-1': ('B-C1', '后侧主台', '底柜', ['微型离心机', '涡旋振荡器']),
    'Base_Back_1_Door_1': ('B-C2', '后侧主台', '底柜', ['磁力搅拌器', '磁子盒']),
    'Base_Back_2_Drawer_-1': ('B-D3', '后侧主台', '抽屉', ['pH 试纸', '电导率校准液']),
    'Base_Back_2_Drawer_1': ('B-D4', '后侧主台', '抽屉', ['擦镜纸', '无尘布', '酒精棉片']),
    'Base_Back_2_Door_-1': ('B-C3', '后侧主台', '底柜', ['超声清洗机配件', '备用电源线']),
    'Base_Back_2_Door_1': ('B-C4', '后侧主台', '底柜', ['高压灭菌袋', '耐高温手套']),
    'Base_Right_1_Drawer_1': ('R-D1', '右侧实验台', '抽屉', ['载玻片', '盖玻片', '油镜纸']),
    'Base_Right_1_Drawer_-1': ('R-D2', '右侧实验台', '抽屉', ['铝箔纸', '硅胶塞', '橡皮管']),
    'Base_Right_1_Door_1': ('R-C1', '右侧实验台', '底柜', ['真空泵油', '干燥塔']),
    'Base_Right_1_Door_-1': ('R-C2', '右侧实验台', '底柜', ['蒸馏水桶', '去离子水壶']),
}

def infer_zone_type(nm):
    if 'Fridge' in nm or 'GrayCab' in nm:
        return '冰箱区', '冰箱门'
    if 'ULT' in nm:
        return '超低温冰箱', '主门'
    if 'Climate' in nm:
        return '气候箱', '双开门'
    if 'ChestFreezer' in nm:
        return '卧式冰柜', '顶盖'
    if 'FumeHood' in nm:
        return '通风橱', '底柜门'
    if 'Shaker' in nm:
        return '恒温摇床', '摇床门'
    if 'Bookshelf_Entry' in nm:
        return '门口矮架', '开放层架'
    if 'Bookshelf' in nm:
        return '左侧书架', '开放层架'
    z = '储物区'
    if 'Left' in nm or '_L' in nm:
        z = '左侧吊柜' if nm.startswith('Upper') else '左侧实验台'
    elif 'Right' in nm or '_R' in nm:
        z = '右侧吊柜' if nm.startswith('Upper') else '右侧实验台'
    elif 'Back' in nm:
        z = '后侧吊柜' if nm.startswith('Upper') else '后侧实验台'
    elif 'FrontAppliance' in nm:
        z = '前排设备吊柜'
    elif 'Front' in nm:
        z = '前窗实验台'
    elif 'Isl1L' in nm:
        z = '西岛台左侧'
    elif 'Isl1R' in nm:
        z = '西岛台右侧'
    elif 'Isl2L' in nm:
        z = '东半岛台左侧'
    elif 'Isl2R' in nm:
        z = '东半岛台右侧'
    t = '抽屉' if 'Drawer' in nm else ('吊柜门' if nm.startswith('Upper') else '底柜门')
    return z, t

out = {}
for room in ['C401', 'D409', 'D406']:
    with open(f'{scratch}/{room}_units.json') as f:
        raw = json.load(f)
    arr = []
    for idx, item in enumerate(raw, start=1):
        nm = item['meshName']
        if room == 'C401' and nm in c401_known:
            uid, zone, typ, items = c401_known[nm]
        else:
            uid = f'{room}-LOC-{idx:03d}'
            zone, typ = infer_zone_type(nm)
            items = ['待补充物品清单']
        arr.append({
            'id': uid,
            'meshName': nm,
            'zone': zone,
            'type': typ,
            'items': items,
            'viewOffset': item['viewOffset'],
        })
    out[room] = arr

with open('/Users/gaoch/GitHub/blender-3D/web-tour/src/storageData.js', 'w') as f:
    f.write('// Auto-synced 1-to-1 mesh mappings for C401, D409, and D406\n')
    f.write('export const STORAGE_BY_ROOM = ')
    f.write(json.dumps(out, ensure_ascii=False, indent=2))
    f.write(';\n')
print('Wrote storageData.js:', {k: len(v) for k, v in out.items()})
