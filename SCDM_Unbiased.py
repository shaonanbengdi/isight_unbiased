# Python Script, API Version = V242
# -*- coding: utf-8 -*-
import os
import sys
import math

# ================= 0. 全局参数与路径配置 =================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARAM_FILE = os.path.join(SCRIPT_DIR, "params.inp")

def read_params(path):
    params = {}
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            key, val = line.split('=', 1)
            params[key.strip()] = val.strip()
    return params

params = read_params(PARAM_FILE)
number = int(params.get('number', 1))
a_val = float(params.get('a_val', 8.0))
lam = float(params.get('lam', 0.5))
pitch = float(params.get('pitch', 50.0))
pitch1_val = pitch
pitch2_val = pitch

k_sp = float(params.get('k_sp', 0.0))
k_st = float(params.get('k_st', 0.0))
k_v = float(params.get('k_v', 0.0))

# 文件路径统一管理
BASE_DIR = SCRIPT_DIR
MIRA_PATH = os.path.join(BASE_DIR, "Dependencies", "Geom", "MIRA_NOTCGHBACK.scdoc")
BOI_PATH = os.path.join(BASE_DIR, "Dependencies", "Geom", "boi.scdoc")
EXPORT_PATH = os.path.join(BASE_DIR, "Dependencies", "Geom.scdoc")
# =========================================================

try:
    part = GetRootPart()

    # ================= 1. 环境清理 =================
    items_to_delete = list(part.Bodies) + list(part.Curves) + list(part.Components)
    if hasattr(part, 'Patterns'):
        items_to_delete += list(part.Patterns)

    if items_to_delete:
        Delete.Execute(Selection.Create(items_to_delete))

    # ================= 2. 建立仿生非光滑单体参数 =================
    c_val = a_val * lam          

    # ================= 3. 区域参数自动化 =================
    L, W = 0.0, 0.0

    if number == 1:   # 区域1：发动机盖 Hood
        L, W = 921.39, 660.5
    elif number == 2: # 区域2：车顶 Roof
        L, W = 1156.1, 457.25
    elif number == 3: # 区域3：后备箱盖 Trunk Lid
        L, W = 834.0, 581.44
    elif number == 4: # 区域4：尾部端面板 Rear End Panel
        L, W = 515.8, 660.5
    elif number == 5: # 区域5：车身侧面 Body Side
        L, W = 2015.4, 404.0
    elif number == 6: # 区域6：后底部扩散段 Rear Underbody Diffuser
        L, W = 1106.8, 543.0
    else:
        raise Exception("未知的区域序号 number: " + str(number))

    # 计算阵列数量: floor(L/pitch) - 1
    num1 = int(math.floor(L / pitch1_val)) - 1
    num2 = int(math.floor(W / pitch2_val)) - 1

    # 计算两端边距
    margin_L = (L - pitch1_val * (num1 - 1)) / 2.0
    margin_W = (W - pitch2_val * (num2 - 1)) / 2.0

    # 角度常量 (10度投影)
    cos_10 = math.cos(math.radians(10))
    sin_10 = math.sin(math.radians(10))

    # 根据 number 赋值坐标和方向
    if number == 1:
        Xc_val = margin_L * cos_10 - 1478.4
        Yc_val = margin_L * sin_10 - 668.0
        Zc_val = -1.0 * margin_W
        dx1, dy1, dz1 = cos_10, sin_10, 0
        dx2, dy2, dz2 = 0, 0, -1
    elif number == 2:
        Xc_val = margin_L
        Yc_val = 0.0
        Zc_val = -1.0 * margin_W
        dx1, dy1, dz1 = 1, 0, 0
        dx2, dy2, dz2 = 0, 0, -1
    elif number == 3:
        Xc_val = margin_L + 1727.0
        Yc_val = -508.0
        Zc_val = -1.0 * margin_W
        dx1, dy1, dz1 = 1, 0, 0
        dx2, dy2, dz2 = 0, 0, -1
    elif number == 4:
        Xc_val = 2561.0
        Yc_val = -margin_L - 508.0
        Zc_val = -1.0 * margin_W
        dx1, dy1, dz1 = 0, -1, 0
        dx2, dy2, dz2 = 0, 0, -1
    elif number == 5:
        Xc_val = margin_L - 557.66
        Yc_val = -margin_W - 660.0
        Zc_val = -812.5
        dx1, dy1, dz1 = 1, 0, 0
        dx2, dy2, dz2 = 0, -1, 0
    elif number == 6:
        Xc_val = margin_L * cos_10 + 1471.0
        Yc_val = margin_L * sin_10 - 1216.0
        Zc_val = -1.0 * margin_W
        dx1, dy1, dz1 = cos_10, sin_10, 0
        dx2, dy2, dz2 = 0, 0, -1

    # ================= 4. 截面遍历与实体化 =================
    curves = []
    for i in range(61):
        v = (1.0 - math.cos(math.pi * i / 60.0)) / 2.0
        y_s_val = c_val * (2.0 * v - 1)
        y_s = -c_val + 1e-4 if i == 0 else (c_val - 1e-4 if i == 60 else y_s_val)
        r_val = a_val * (1.0 + k_v * abs(y_s)) * math.sqrt(max(0, 1.0 - (y_s/c_val)**2))
    
        center_pt = Point.Create(MM(Xc_val + k_st * y_s), MM(Yc_val + y_s), MM(Zc_val + k_sp * y_s))
        f = Frame.Create(center_pt, Direction.DirY)
        curves.append(DesignCurve.Create(part, CurveSegment.Create(Circle.Create(f, MM(r_val)))))

    bodies_before_loft = set(part.Bodies)
    Loft.Create(Selection.Create(curves), None, LoftOptions(), None)
    Delete.Execute(Selection.Create(curves))

    new_bodies = [b for b in part.Bodies if b not in bodies_before_loft]
    if not new_bodies:
        raise Exception("放样操作未能生成实体。")

    for b in new_bodies:
        free_edges = [e for e in b.Edges if len(e.Faces) == 1]
        if free_edges:
            Fill.Execute(Selection.Create(free_edges))

    # ================= 5. 自动对齐阵列平面 =================
    def magnitude(v): return math.sqrt(v[0]**2 + v[1]**2 + v[2]**2)
    def normalize(v):
        m = magnitude(v)
        return (v[0]/m, v[1]/m, v[2]/m) if m > 1e-6 else (1, 0, 0)
    def cross(v_a, v_b):
        return (v_a[1]*v_b[2] - v_a[2]*v_b[1], v_a[2]*v_b[0] - v_a[0]*v_b[2], v_a[0]*v_b[1] - v_a[1]*v_b[0])
    def dot(v_a, v_b):
        return v_a[0]*v_b[0] + v_a[1]*v_b[1] + v_a[2]*v_b[2]

    v1 = normalize((dx1, dy1, dz1)) 
    v2 = normalize((dx2, dy2, dz2)) 
    v_cross = cross(v1, v2)
    tgt_y = normalize(v_cross) if magnitude(v_cross) > 1e-6 else (0, 1, 0) 

    rot_center = Point.Create(MM(Xc_val), MM(Yc_val), MM(Zc_val))
    options = MoveOptions()
    selection_to_rotate = Selection.Create(new_bodies)

    orig_x = (1, 0, 0)
    cross_x = cross(orig_x, v1)
    mag_cross_x = magnitude(cross_x)
    if mag_cross_x > 1e-6:
        axis1 = normalize(cross_x)
        angle1 = math.acos(max(-1.0, min(1.0, dot(orig_x, v1))))
        Move.Rotate(selection_to_rotate, Line.Create(rot_center, Direction.Create(axis1[0], axis1[1], axis1[2])), angle1, options)
    elif dot(orig_x, v1) < 0:
        Move.Rotate(selection_to_rotate, Line.Create(rot_center, Direction.DirY), math.pi, options)

    def rotate_vector(v, k, theta):
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        cross_kv = cross(k, v)
        dot_kv = dot(k, v)
        return (v[0]*cos_t + cross_kv[0]*sin_t + k[0]*dot_kv*(1-cos_t),
                v[1]*cos_t + cross_kv[1]*sin_t + k[1]*dot_kv*(1-cos_t),
                v[2]*cos_t + cross_kv[2]*sin_t + k[2]*dot_kv*(1-cos_t))

    orig_y = (0, 1, 0)
    if mag_cross_x > 1e-6:
        cur_y = rotate_vector(orig_y, axis1, angle1)
    elif dot(orig_x, v1) < 0:
        cur_y = rotate_vector(orig_y, (0, 1, 0), math.pi)
    else:
        cur_y = orig_y

    cross_y = cross(cur_y, tgt_y)
    mag_cross_y = magnitude(cross_y)
    if mag_cross_y > 1e-6:
        angle2 = math.acos(max(-1.0, min(1.0, dot(cur_y, tgt_y))))
        if dot(cross_y, v1) > 0:
            angle2 = -angle2
        Move.Rotate(selection_to_rotate, Line.Create(rot_center, Direction.Create(v1[0], v1[1], v1[2])), angle2, options)
    elif dot(cur_y, tgt_y) < 0:
        Move.Rotate(selection_to_rotate, Line.Create(rot_center, Direction.Create(v1[0], v1[1], v1[2])), math.pi, options)

    # ================= 6. 执行阵列分解 =================
    temp_line1 = DesignCurve.Create(part, CurveSegment.Create(
        Point.Create(0, 0, 0), 
        Point.Create(MM(dx1), MM(dy1), MM(dz1))
    ))

    data1 = LinearPatternData()
    data1.LinearDirection = Selection.Create(temp_line1)
    data1.CountX = int(num1)
    data1.PitchX = MM(pitch1_val) 

    comps_before = set(part.Components)
    bodies_before = set(part.Bodies)

    Pattern.CreateLinear(Selection.Create(new_bodies), data1, None)
    Delete.Execute(Selection.Create(temp_line1))

    comps_after = set(part.Components)
    bodies_after = set(part.Bodies)

    new_comps = list(comps_after - comps_before)
    new_top_bodies = list(bodies_after - bodies_before)

    # 回退到最初状态：不强行加入 new_bodies，避免指针报错
    if new_comps:
        selection_for_pattern2 = Selection.Create(new_comps)
    elif new_top_bodies:
        selection_for_pattern2 = Selection.Create(new_top_bodies)
    else:
        raise Exception("捕获失败：阵列执行后，未能识别到新生成的组件或实体。")

    temp_line2 = DesignCurve.Create(part, CurveSegment.Create(
        Point.Create(0, 0, 0), 
        Point.Create(MM(dx2), MM(dy2), MM(dz2))
    ))

    data2 = LinearPatternData()
    data2.LinearDirection = Selection.Create(temp_line2)
    data2.CountX = int(num2)
    data2.PitchX = MM(pitch2_val)

    Pattern.CreateLinear(selection_for_pattern2, data2, None)
    Delete.Execute(Selection.Create(temp_line2))

    # ================= 7. 外部导入与布尔运算 =================
    comps_before_mira = set(part.Components)
    DocumentInsert.Execute(MIRA_PATH)

    new_mira_comps = set(part.Components) - comps_before_mira
    for comp in new_mira_comps:
        ComponentHelper.InternalizeAll(Selection.Create(comp), True, None)

    all_bodies = list(part.GetAllBodies())
    if len(all_bodies) > 1:
        try:
            Combine.Merge(BodySelection.Create(all_bodies))
        except Exception as e:
            print("布尔合并异常：" + str(e))

    comps_before_boi = set(part.Components)
    DocumentInsert.Execute(BOI_PATH)

    new_boi_comps = set(part.Components) - comps_before_boi
    for comp in new_boi_comps:
        ComponentHelper.InternalizeAll(Selection.Create(comp), True, None)
    
    ComponentHelper.DeleteEmptyComponents(Selection.Create(part), None)


    # ==========================================
    # 8. 自动化创建命名选择 (Named Selections)
    # ==========================================
    MM_TO_M = 1e-3
    MM2_TO_M2 = 1e-6
    MM3_TO_M3 = 1e-9

    def get_center(face):
        return face.Shape.GetBoundingBox(Matrix.Identity, True).Center

    def is_close(val, target, tol=1e-4):
        return abs(val - target) < tol

    def create_ns(name, entities):
        if entities:
            primary_sel = Selection.Create(entities)
            secondary_sel = Selection.Empty()
            ns = NamedSelection.Create(primary_sel, secondary_sel)
            ns.CreatedNamedSelection.SetName(name)

    all_bodies = list(part.GetAllBodies())
    all_faces = []
    for b in all_bodies:
        all_faces.extend(list(b.Faces))

    fluid_bodies, boi1_bodies, boi2_bodies, boi3_bodies = [], [], [], []

    for b in all_bodies:
        vol_mm3 = b.Shape.Volume / MM3_TO_M3 
        if 2.3765e12 <= vol_mm3 <= 2.3785e12: fluid_bodies.append(b)
        elif 9.7358e10 <= vol_mm3 <= 9.7378e10: boi1_bodies.append(b)
        elif 4.0063e11 <= vol_mm3 <= 4.0083e11: boi2_bodies.append(b)
        elif 1.3652e12 <= vol_mm3 <= 1.3672e12: boi3_bodies.append(b)

    create_ns("fluid", fluid_bodies)
    create_ns("BOI1", boi1_bodies)
    create_ns("BOI2", boi2_bodies)
    create_ns("BOI3", boi3_bodies)

    boi_faces_set = set()
    for boi_list in [boi1_bodies, boi2_bodies, boi3_bodies]:
        for b in boi_list:
            boi_faces_set.update(list(b.Faces))
    
    inlet_faces, outlet_faces, sym_faces = [], [], []
    ground_faces, top_faces, side_faces = [], [], []
    wall_tire1, wall_tire2, wall_tiresupport1, wall_tiresupport2 = [], [], [], []
    wall_roof, wall_bumper, wall_hood, wall_windshield = [], [], [], []
    wall_rearwindow, wall_trunklid, wall_rearendpanel, wall_sidewindow = [], [], [], []
    wall_bodyside, wall_underbody, wall_rearunderbodydiffuser = [], [], []
    wall_vehicleothers = []

    for f in all_faces:
        if f in boi_faces_set:
            continue
        center = get_center(f)
        cx, cy, cz = center.X / MM_TO_M, center.Y / MM_TO_M, center.Z / MM_TO_M
        area_mm2 = f.Area / MM2_TO_M2
    
        if (-14023 <= cx <= -14003): inlet_faces.append(f)
        elif (31791 <= cx <= 31811): outlet_faces.append(f)
        elif is_close(cz, 0) and (1.5e7 <= area_mm2 <= 3.3e8): sym_faces.append(f)
        elif is_close(cy, -1421) and (1.e7 <= area_mm2 <= 3.5e8): ground_faces.append(f)
        elif is_close(cy, 5684) and (3.e8 <= area_mm2 <= 3.5e8): top_faces.append(f)
        elif is_close(cz, -7312.5) and (3.e8 <= area_mm2 <= 3.5e8): side_faces.append(f)
    
        elif (-1400 <= cy <= -1200) and (area_mm2 < 1.2e5) and (cx < 0) and (-724 <= cz <= -540): wall_tire1.append(f)
        elif (-1400 <= cy <= -1150) and (area_mm2 < 1.3e5) and (cx > 0) and (-724 <= cz <= -540): wall_tire2.append(f)
        elif is_close(cy, -1416) and (area_mm2 < 1.2e5) and (cx < 0): wall_tiresupport1.append(f)
        elif is_close(cy, -1416) and (area_mm2 < 1.3e5) and (cx > 0): wall_tiresupport2.append(f)
        elif (-19 <= cy <= 19) and (area_mm2 < 9e5) and (-10 <= cx <= 1200) and (-450 <= cz <= 10): wall_roof.append(f)
        elif (area_mm2 < 1.7e5) and (-1654 <= cx <= -1550) and (-1070 <= cy <= -800) and (-665 <= cz <= 10): wall_bumper.append(f)
        elif (area_mm2 < 6.1858e5) and (-1478.4 <= cx <= -570.96) and (-687 <= cy <= -489) and (-660.5 <= cz <= 10): wall_hood.append(f)
        elif (area_mm2 < 3.40418e5) and (area_mm2 > 3.40398e5) and (-571.9605 <= cx <= -106.4802): wall_windshield.append(f)
        elif (area_mm2 < 3.40418e5) and (area_mm2 > 3.40398e5) and (1262.5593 <= cx <= 1728.0395): wall_rearwindow.append(f)
        elif (area_mm2 < 5.6171e5) and (1682.9 <= cx <= 2571) and (-527 <= cy <= -489) and (-670.5 <= cz <= 10): wall_trunklid.append(f)
        elif (area_mm2 < 4.1891e5) and (2542 <= cx <= 2580) and (-1023.8 <= cy <= -508) and (-812.5 <= cz <= 10): wall_rearendpanel.append(f)
        elif (area_mm2 < 6.6351e5) and (area_mm2 > 6.4351e5): wall_sidewindow.append(f)
        elif (area_mm2 < 1.5434e6) and (-1432 <= cx <= 2541) and (-1064 <= cy <= -660) and (-831.5 <= cz <= -793.5):
            if not (2.4439e5 <= area_mm2 <= 2.4639e5):
                wall_bodyside.append(f)
        elif (area_mm2 < 1.9291e6) and (-1452 <= cx <= 1471) and is_close(cy, -1216) and (-660.5 <= cz <= 10):
            wall_underbody.append(f)
        elif (area_mm2 < 7.0509e5) and (1471 <= cx <= 2542) and (-1235 <= cy <= -1004.8) and (-660.5 <= cz <= 10):
            wall_rearunderbodydiffuser.append(f)
        else:
            is_cylinder_radius_match = False
            try:
                if hasattr(f.Shape.Geometry, 'Radius') and is_close(f.Shape.Geometry.Radius, 152 * MM_TO_M):
                    is_cylinder_radius_match = True
            except:
                pass
            
            if is_cylinder_radius_match or is_close(area_mm2, 840.7882) or is_close(area_mm2, 14090) or is_close(area_mm2, 31928) or is_close(area_mm2, 35918):
                wall_vehicleothers.append(f)

    all_tire_faces_set = set(wall_tire1 + wall_tire2 + wall_tiresupport1 + wall_tiresupport2)
    wall_underbody = [f for f in wall_underbody if f not in all_tire_faces_set]
    wall_rearunderbodydiffuser = [f for f in wall_rearunderbodydiffuser if f not in all_tire_faces_set]

    create_ns("inlet", inlet_faces)
    create_ns("outlet", outlet_faces)
    create_ns("symmetry", sym_faces)
    create_ns("ground", ground_faces)
    create_ns("top", top_faces)
    create_ns("side", side_faces)

    create_ns("wall_tire1", wall_tire1)
    create_ns("wall_tire2", wall_tire2)
    create_ns("wall_tiresupport1", wall_tiresupport1)
    create_ns("wall_tiresupport2", wall_tiresupport2)
    create_ns("wall_roof", wall_roof)
    create_ns("wall_bumper", wall_bumper)
    create_ns("wall_hood", wall_hood)
    create_ns("wall_windshield", wall_windshield)
    create_ns("wall_rearwindow", wall_rearwindow)
    create_ns("wall_trunklid", wall_trunklid)
    create_ns("wall_rearendpanel", wall_rearendpanel)
    create_ns("wall_sidewindow", wall_sidewindow)
    create_ns("wall_bodyside", wall_bodyside)
    create_ns("wall_underbody", wall_underbody)
    create_ns("wall_rearunderbodydiffuser", wall_rearunderbodydiffuser)
    create_ns("wall_vehicleothers", wall_vehicleothers)

    # ==========================================
    # 9. 导出模型
    # ==========================================

    # 执行保存
    DocumentSave.Execute(EXPORT_PATH)


except Exception as e:
    print("[SCDM] Error: " + str(e))
    sys.exit(1)

print("[SCDM] Geometry export successful.")
sys.exit(0)
