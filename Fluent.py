# %%
import os
import sys
import math
import ansys.fluent.core as pyfluent

SCRIPT_DIR = os.getcwd()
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
number = int(params.get('number', '0'))
a_val = float(params.get('a_val', 8.0))
lam = float(params.get('lam', 0.5))
k_v = float(params.get('k_v', 0))
pitch = float(params.get('pitch', 50.0))

GEOM_PATH = os.path.join(SCRIPT_DIR, "Dependencies\\Geom\\Geom.scdoc")
RESULTS_PATH = os.path.join(SCRIPT_DIR, "results.out")

# %%
# =============================================================================
# 可调参数定义 (尺寸单位：米)
# =============================================================================
main_component_size = 0.02
other_component_size = main_component_size / 2
tire_size = main_component_size / 3
tire_support_size = 0.002
curvature_max_size = main_component_size
a_val_m = a_val * 1e-3
curvature_min_size = max(
    math.sqrt(a_val_m**2 + (a_val_m * lam)**2) / 5,
    0.0022 * a_val_m * (1.0 + k_v * a_val_m * lam) * math.sqrt(2 / (abs(a_val_m * lam) + 1e-9))
)
boi_1_size = 2 * main_component_size
boi_2_size = 2 * boi_1_size
boi_3_size = 2 * boi_2_size
global_max_size = 2 * boi_3_size
boundary_layer_layers = 15
boundary_layer_first_height = 1e-04

# %%
# =============================================================================
# 0. 启动 Fluent
# =============================================================================
meshing = pyfluent.launch_fluent(product_version="24.2.0", mode="meshing", 
                                 precision="double", processor_count=28 , ui_mode="gui",
                                 cleanup_on_exit=True , start_watchdog=False)
workflow = meshing.workflow

# 汽车表面边界列表
car_walls = [
    r'wall_bodyside', r'wall_bumper', r'wall_hood', r'wall_rearendpanel', 
    r'wall_rearunderbodydiffuser', r'wall_rearwindow', r'wall_roof', 
    r'wall_sidewindow', r'wall_trunklid', r'wall_underbody', r'wall_windshield',
    r'wall_vehicleothers', r'wall_tire1', r'wall_tire2', 
    r'wall_tiresupport1', r'wall_tiresupport2'
]


# %%
# =============================================================================
# 1. 几何导入与网格划分
# =============================================================================
workflow.InitializeWorkflow(WorkflowType=r'Watertight Geometry')
workflow.TaskObject['Import Geometry'].Arguments.set_state({
    r'FileName': GEOM_PATH,
    r'ImportCadPreferences': {r'MaxFacetLength': 0},
    r'LengthUnit': r'm'
})
workflow.TaskObject['Import Geometry'].Execute()


# %%
# --- 添加局部尺寸控制 ---
# 车身主要部件面网格
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': car_walls[:11], # 不含 others 和 tire
    r'BOIGrowthRate': 1.2,
    r'BOISize': main_component_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# 其他车身部件
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'wall_vehicleothers'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': other_component_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# 轮胎与支撑
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'wall_tire1', r'wall_tire2'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': tire_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'wall_tiresupport1', r'wall_tiresupport2'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': tire_support_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# 曲率控制
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_1',
    r'BOICurvatureNormalAngle': 2,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': car_walls[:11],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': curvature_max_size,
    r'BOIMinSize': curvature_min_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# BOI (Body of Influence) 加密区
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOIControlName': r'boi_1',
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi1'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': boi_1_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOIControlName': r'boi_2',
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi2'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': boi_2_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOIControlName': r'boi_3',
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi3'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': boi_3_size,
    r'BOIZoneorLabel': r'label'
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# 全局最大网格尺寸
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'bodysize_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Size',
    r'BOIFaceLabelList': [r'fluid'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': global_max_size,
    r'BOIZoneorLabel': r'label',
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# %%
# 生成并优化面网格
workflow.TaskObject['Generate the Surface Mesh'].Execute()
workflow.TaskObject['Generate the Surface Mesh'].InsertNextTask(CommandName=r'ImproveSurfaceMesh')
workflow.TaskObject['Improve Surface Mesh'].Arguments.set_state({
    r'FaceQualityLimit': 0.7, r'SMImprovePreferences': {r'SIQualityCollapseLimit': 0.85, r'SIQualityIterations': 5}
})
workflow.TaskObject['Improve Surface Mesh'].Execute()

# %%
# 几何描述与边界层设置
workflow.TaskObject['Describe Geometry'].Arguments.set_state({
    r'NonConformal': r'No', r'SetupType': r'The geometry consists of only fluid regions with no voids'
})
workflow.TaskObject['Describe Geometry'].Execute()
workflow.TaskObject['Update Boundaries'].Execute()
workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Add Boundary Layers'].Arguments.set_state({
    r'BLControlName': r'last-ratio_1',
    r'OffsetMethodType': r'last-ratio',
    r'NumberOfLayers': boundary_layer_layers,
    r'FirstHeight': boundary_layer_first_height,
    r'FaceScope': {
        r'GrowOn': r'selected-labels'
    },
    r'BlLabelList': car_walls
})
workflow.TaskObject['Add Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

# %%
# 生成体网格
workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({r'VolumeFill': r'poly-hexcore'})
workflow.TaskObject['Generate the Volume Mesh'].Execute()

# %%
# 插入体网格优化任务
workflow.TaskObject['Generate the Volume Mesh'].InsertNextTask(CommandName=r'ImproveVolumeMesh')
workflow.TaskObject['Improve Volume Mesh'].Arguments.set_state({
    r'CellQualityLimit': 0.8,
    r'QualityMethod': r'Skewness',
    r'VMImprovePreferences': {
        r'ShowVMImprovePreferences': False,
        r'VIQualityIterations': 5,
        r'VIQualityMinAngle': 0,
        r'VIgnoreFeature': r'yes'
    }
})

# 执行体网格优化
workflow.TaskObject['Improve Volume Mesh'].Execute()

# %%
# =============================================================================
# 2. 切换至求解器
# =============================================================================
print("切换至求解器模式...")
solver = meshing.switch_to_solver()
viscous = solver.settings.setup.models.viscous
viscous.model = "k-epsilon" # 选择 k-epsilon 湍流模型
viscous.k_epsilon_model = "realizable" # 选择 realizable k-epsilon 模型
viscous.near_wall_treatment.wall_treatment = "scalable-wall-functions" # 选择可扩展壁面函数

# %%
#网格统计
# --- 1. 单元数量 ---
solver.settings.setup.named_expressions['cell_count'] = {
    "definition": "Count(['fluid'])"
}

# --- 2. 正交质量 ---
solver.settings.setup.named_expressions['mini_OrthogonalQuality'] = {
    "definition": "Minimum(OrthogonalQuality,['fluid'])"
}

# %%
# =============================================================================
# 3. 物理模型与边界条件设置
# =============================================================================
# 定义速度参数 (通过 Fluent Expressions)
solver.settings.setup.named_expressions['u_in'] = {"definition": "33.33 [m/s]"}

# %%
# 3.1 入口 (Inlet)
solver.settings.setup.boundary_conditions.velocity_inlet['inlet'] = {
    "momentum": {
        "velocity_specification_method": "Magnitude, Normal to Boundary",
        "velocity": "u_in"
    },
    "turbulence": {
        "turbulent_specification": "Intensity and Hydraulic Diameter",
        "turbulent_intensity": 0.019353,
        "hydraulic_diameter": 9.5637
    }
}

# %%
# 3.2 出口 (Outlet)
solver.settings.setup.boundary_conditions.pressure_outlet['outlet'] = {
    "turbulence": {
        "turbulent_specification": "Intensity and Hydraulic Diameter",
        "backflow_hydraulic_diameter": 9.5637
    }
}

# %%
# 3.3 侧面和顶面
for wall_name in ['side', 'top']:
    bc = solver.setup.boundary_conditions.wall[wall_name]
    bc.momentum.shear_condition = "Specified Shear"
    bc.momentum.shear_stress[0].value = 0.0
    bc.momentum.shear_stress[1].value = 0.0
    bc.momentum.shear_stress[2].value = 0.0


# %%
# 3.4 地面 (Moving Wall)
solver.setup.boundary_conditions.wall['ground'].momentum.set_state({
    "wall_motion": "Moving Wall",
    "speed": {"option": "value", "value": 'u_in'},
    "direction": [1.0, 0.0, 0.0]
})

# %%
#=============================================================================
# 4. 参考值与监测报告设置
# =============================================================================

# 1. 设置参考值
solver.setup.reference_values.compute(from_zone_name="inlet", from_zone_type="velocity-inlet")
solver.setup.reference_values.area = 0.928
solver.setup.reference_values.length = 4.165

# %%
# 定义一个列表，用于收集所有需要 compute 的 report definition 名称
report_names = ["cd", "cdf", "cdp"]

# 4.1 设定全局车身的阻力报告
solver.settings.solution.report_definitions.drag['cd'] = {
    "force_vector": [1, 0, 0],
    "zones": car_walls[:14], 
    "average_over": 50,
}

car_walls_expr = "['" + "', '".join(car_walls[:14]) + "']"
cdf_def = f"AreaInt(WallShearStressVector.x, {car_walls_expr}) / (0.5 * 1.225 [kg/m^3] * 0.928 [m^2] * u_in**2)"
solver.settings.setup.named_expressions['cdf'] = {"definition": cdf_def}
solver.settings.solution.report_definitions.single_valued_expression['cdf'] = {
    "definition": "cdf", "average_over": 50
}

solver.settings.setup.named_expressions['cdp'] = {"definition": "cd - cdf"}
solver.settings.solution.report_definitions.single_valued_expression['cdp'] = {
    "definition": "cdp", "average_over": 50
}

# 4.2 循环设定各个具体部件的阻力报告
part_walls = car_walls[:14]

for wall in part_walls:
    # 提取部件名称用于变量命名
    part_name = wall.replace("wall_", "")
    
    # a. 部件总阻力 (cd_part)
    cd_name = f"cd_{part_name}"
    solver.settings.solution.report_definitions.drag[cd_name] = {
        "force_vector": [1, 0, 0],
        "zones": [wall],
        "average_over": 50
    }
    report_names.append(cd_name)
    
    # b. 部件摩擦阻力 (cdf_part)
    cdf_name = f"cdf_{part_name}"
    part_cdf_def = f"AreaInt(WallShearStressVector.x, ['{wall}']) / (0.5 * 1.225 [kg/m^3] * 0.928 [m^2] * u_in**2)"
    solver.settings.setup.named_expressions[cdf_name] = {"definition": part_cdf_def}
    solver.settings.solution.report_definitions.single_valued_expression[cdf_name] = {
        "definition": cdf_name,
        "average_over": 50
    }
    report_names.append(cdf_name)
    
    # c. 部件压差阻力 (cdp_part)
    cdp_name = f"cdp_{part_name}"
    part_cdp_def = f"{cd_name} - {cdf_name}"
    solver.settings.setup.named_expressions[cdp_name] = {"definition": part_cdp_def}
    solver.settings.solution.report_definitions.single_valued_expression[cdp_name] = {
        "definition": cdp_name,
        "average_over": 50
    }
    report_names.append(cdp_name)

# %%
# 开启报告输出和参数化
solver.settings.solution.monitor.report_plots['drag_plot'] = {
    "report_defs": ["cd", "cdf", "cdp"], 
    "print": True 
}

# %%
# 将全局残差收敛标准设置为 "none"
solver.settings.solution.monitor.residual.options.criterion_type = "none"

# %%
# =============================================================================
# 5. 初始化与计算
# =============================================================================
solver.settings.solution.initialization.initialization_type = "hybrid"
solver.settings.solution.initialization.hybrid_initialize()
solver.settings.solution.run_calculation.iter_count = 500
solver.settings.solution.run_calculation.calculate()

# %%
""" CASE_DATA_DIR = os.path.join(SCRIPT_DIR, "Case&Data")
os.makedirs(CASE_DATA_DIR, exist_ok=True)
# 同步加上 number 和 pitch
dp_name = f"DP_{number}_a{a_val}_lam{lam}_pitch{pitch}_kv{k_v}"
case_filename = f"{dp_name}.cas.h5"
case_data_path = os.path.join(CASE_DATA_DIR, case_filename).replace("\\", "/")
solver.settings.file.write(file_name=case_data_path, file_type="case-data")
print(f"Case 和 Data 文件已成功保存至: {case_data_path}") """

# %%
# %%
# =============================================================================
# 6. 可视化结果
# =============================================================================
session = solver
session.results.graphics.contour.clear(); session.results.scene.clear()

# %%
# ---------- 1. 动态创建独立结果文件夹 ----------
dp_folder_name = f"DP_{number}_a{a_val}_lam{lam}_pitch{pitch}_kv{k_v}"
VIS_DIR = os.path.join(SCRIPT_DIR, "Visualizations", dp_folder_name)
os.makedirs(VIS_DIR, exist_ok=True)

# ---------- 2. TUI 全局显示设置 ----------
session.tui.display.set.picture.use_window_resolution("no")
session.tui.display.set.picture.x_resolution(2560) # 分辨率
session.tui.display.set.picture.y_resolution(1440)
session.tui.display.set.colors.graphics_color_theme("white") # 设置背景为白色
session.scheme.eval("(cxsetvar 'scale/font \"name=arial,size=0.04wru\")") # 设置字体为 Arial 
session.results.graphics.windows.scale.font_size = 3 # 设置字体大小
session.tui.display.set.windows.axes.visible("no") # 关闭 XYZ 坐标轴

# ---------- 3. 读取视角文件 ----------
VIEW_FILE_Z = os.path.join(SCRIPT_DIR, "Dependencies", "view", "view-z0.vw").replace("\\", "/")
VIEW_FILE_Y = os.path.join(SCRIPT_DIR, "Dependencies", "view", "view-y0.vw").replace("\\", "/")

session.tui.display.set.mirror_zones("symmetry")
session.results.graphics.views.read_views(filename=VIEW_FILE_Z)
session.results.graphics.views.read_views(filename=VIEW_FILE_Y)

# %%
# ---------- 4. 创建车身网格对象 ----------
session.results.graphics.mesh["car_body_mesh"] = {
    "surfaces_list": car_walls
}
m_obj = session.results.graphics.mesh["car_body_mesh"]
m_obj.options.faces = True
m_obj.options.edges = False

# %%
# ---------- 5. 创建截面 ----------
z_planes = [
    {"name": "z_0mm",         "value": 0.0},
    {"name": "z_minus_320mm", "value": -0.32}, 
    {"name": "z_minus_640mm", "value": -0.64},
]

y_planes = [
    {"name": "y_50mm",        "value": 0.05},
    {"name": "y_minus_458mm", "value": -0.458},
    {"name": "y_minus_765mm", "value": -0.765},
]

VIEW_NAME_Z = "view-z0" 
VIEW_NAME_Y = "view-y0"

# %%

# ---------- 6. 循环创建Z截面压力云图对象 ----------
for plane in z_planes:
    contour_name = f"pressure_{plane['name']}"
    raw_filename = os.path.join(VIS_DIR, f"{contour_name}.png")
    filename = raw_filename.replace("\\", "/")
    
    # 1. 创建截面
    session.results.surfaces.iso_surface[plane["name"]] = {
        "field": "z-coordinate",
        "iso_values": [plane["value"]]
    }
    
    # 2. 初始化云图
    session.results.graphics.contour[contour_name] = {
        "field": "pressure",
        "surfaces_list": [plane["name"]],
        "range_option": {
            "option": "auto-range-off",
            "auto_range_off": {
                "minimum": -1000.0, # 根据预估的压力范围设置固定量程
                "maximum": 500.0
            }
        }
    }
    
    # 3. 云图对象显示设置
    c_obj = session.results.graphics.contour[contour_name]
    c_obj.coloring.option = "banded"     # 使用离散色带
    c_obj.color_map.user_skip = 1          # 色阶条跳过第一阶
    c_obj.color_map.format = "%0.0f"     # 显示整数压力值
    c_obj.color_map.position = 0  # 色阶条位置（底部）
    c_obj.color_map.size = 20        # 色阶条阶数
    c_obj.color_map.length = 0.8   # 色阶条长度
    c_obj.color_map.width = 5      # 色阶条宽度
   

# %%
 # ---------- 7. 循环创建Y截面 - 湍动能云图对象 ----------
for plane in y_planes:
    contour_name = f"tke_{plane['name']}"
    
    # 1. 创建截面
    session.results.surfaces.iso_surface[plane["name"]] = {
        "field": "y-coordinate",
        "iso_values": [plane["value"]]
    }
    
    # 2. 初始化云图 (turb-kinetic-energy)
    session.results.graphics.contour[contour_name] = {
        "field": "turb-kinetic-energy",
        "surfaces_list": [plane["name"]],
        "range_option": {
            "option": "auto-range-off",
            "auto_range_off": {
                "minimum": 0.0,
                "maximum": 70.0
            }
        }
    }
    
    # 3. 云图对象显示设置
    c_obj = session.results.graphics.contour[contour_name]
    c_obj.coloring.option = "banded"     
    c_obj.color_map.user_skip = 1          
    c_obj.color_map.format = "%0.0f" 
    c_obj.color_map.position = 0  
    c_obj.color_map.size = 20        
    c_obj.color_map.length = 0.8   
    c_obj.color_map.width = 4


# %%
# ---------- 8. 循环建立 Scene 场景并出图 (Z截面 - 压力)----------
for plane in z_planes:
    contour_name = f"pressure_{plane['name']}"
    scene_name = f"scene_{plane['name']}"
    raw_filename = os.path.join(VIS_DIR, f"{contour_name}.png")
    filename = raw_filename.replace("\\", "/")
    session.results.scene[scene_name] = {}
    my_scene = session.results.scene[scene_name]
    my_scene.graphics_objects["car_body_mesh"] = {}
    my_scene.graphics_objects[contour_name] = {}
    # my_scene.graphics_objects["car_body_mesh"].transparency = 90
    my_scene.display()
    session.tui.display.views.restore_view(VIEW_NAME_Z)
    session.tui.display.save_picture(filename)
  

# %%
  
# ---------- 9. 循环建立 Scene 场景并出图 (Y截面 - 湍动能) ----------
for plane in y_planes:
    contour_name = f"tke_{plane['name']}"
    scene_name = f"scene_{plane['name']}"
    raw_filename = os.path.join(VIS_DIR, f"{contour_name}.png")
    filename = raw_filename.replace("\\", "/")
    session.results.scene[scene_name] = {}
    my_scene = session.results.scene[scene_name]
    my_scene.graphics_objects["car_body_mesh"] = {}
    my_scene.graphics_objects[contour_name] = {}
    my_scene.display()
    session.tui.display.views.restore_view(VIEW_NAME_Y)
    session.tui.display.save_picture(filename)

# %%
# =============================================================================
# 7. 提取结果并写入 results.out 和 历史存档
# =============================================================================
import csv

print("开始提取计算结果...")

# 1. 使用 compute() 一次性获取所有（全局 + 部件）的监测值
reports = solver.settings.solution.report_definitions.compute(report_defs=report_names)

# 安全解析函数
def get_res(data, name):
    if isinstance(data, dict):
        val = data.get(name, [9999.0])
        return val[0] if isinstance(val, list) else val
    elif isinstance(data, list):
        for item in data:
            if name in item:
                val = item[name]
                return val[0] if isinstance(val, list) else val
    return 9999.0

# 2. 汇总所有数据到一个字典中
results_data = {}
for name in report_names:
    results_data[name] = get_res(reports, name)

# 加入网格统计信息
results_data['cell_count'] = solver.settings.setup.named_expressions['cell_count'].get_value()
results_data['mini_OrthogonalQuality'] = solver.settings.setup.named_expressions['mini_OrthogonalQuality'].get_value()

# 3. 覆盖写入实时的 results.out (供优化软件读取)
with open(RESULTS_PATH, 'w') as f:
    for key, value in results_data.items():
        f.write(f"{key} = {value}\n")

# 4. 建立当前 DP 的独立存档文件夹
# 文件夹命名中加入 pitch
dp_folder_name = f"DP_{number}_a{a_val}_lam{lam}_pitch{pitch}_kv{k_v}"
ARCHIVE_DIR = os.path.join(SCRIPT_DIR, "DataArchive", dp_folder_name)
os.makedirs(ARCHIVE_DIR, exist_ok=True)

# 详细数据以 CSV 格式保存，CSV文件名同时带上 number 和 pitch 方便检索
archive_file = os.path.join(ARCHIVE_DIR, f"drag_results_num{number}_pitch{pitch}.csv")
with open(archive_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(["Parameter", "Value"])
    for key, value in results_data.items():
        writer.writerow([key, value])

print(f"结果提取成功，已写入实时文件: {RESULTS_PATH}")
print(f"当前 DP 结果已存档至: {archive_file}")

# %%
print("计算完成，退出 Fluent...")
solver.exit()


