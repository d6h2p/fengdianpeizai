import json
import os
import ezdxf
from ezdxf import colors
from ezdxf.enums import TextEntityAlignment


def draw_ship_base_2d(msp, ship_env):
    """绘制船舶基础2D底图（边界、中心线、刻度、干涉区）"""
    hb = ship_env.get('hold_boundary', {'x_min': 0, 'x_max': 100, 'y_min': 0, 'y_max': 23})
    x_min, x_max = hb.get('x_min', 0), hb.get('x_max', 100)
    y_min, y_max = hb.get('y_min', 0), hb.get('y_max', 23)
    y_center = (y_min + y_max) / 2

    # 1. 绘制外边界
    p1, p2, p3, p4 = (x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)
    msp.add_lwpolyline([p1, p2, p3, p4, p1], dxfattribs={'color': colors.BLACK})

    # 2. 绘制中心线与刻度
    msp.add_line((x_min - 5, y_center), (x_max + 5, y_center), dxfattribs={'color': colors.BLACK, 'linetype': 'CENTER'})
    for x_mark in range(int(x_min), int(x_max) + 5, 5):
        msp.add_line((x_mark, y_center - 0.2), (x_mark, y_center + 0.2), dxfattribs={'color': colors.BLACK})
        msp.add_text(str(x_mark), dxfattribs={'height': 0.4, 'color': colors.BLACK}).set_placement(
            (x_mark, y_center - 0.6), align=TextEntityAlignment.MIDDLE_CENTER)

    # 3. 绘制舱壁分割线
    for hold in ship_env.get('holds', []):
        x_range = hold.get('x_range', [0, 0])
        if len(x_range) >= 2:
            hx_max = x_range[1]
            msp.add_line((hx_max, y_min), (hx_max, y_max), dxfattribs={'color': colors.BLACK})

    # 4. 绘制干涉障碍物 (红色线框)
    for obs in ship_env.get('obstacles', []):
        box = obs.get('box', {})
        ox_min, ox_max = box.get('x_min', 0), box.get('x_max', 0)
        oy_min, oy_max = box.get('y_min', 0), box.get('y_max', 0)

        op1, op2 = (ox_min, oy_min), (ox_max, oy_min)
        op3, op4 = (ox_max, oy_max), (ox_min, oy_max)
        msp.add_lwpolyline([op1, op2, op3, op4, op1], dxfattribs={'color': colors.RED})

        obs_cx, obs_cy = (ox_min + ox_max) / 2, (oy_min + oy_max) / 2
        msp.add_text(obs.get('id', 'OBS'), dxfattribs={'height': 0.6, 'color': colors.RED}).set_placement(
            (obs_cx, obs_cy), align=TextEntityAlignment.MIDDLE_CENTER)


def generate_layer_cad(layer_z, layer_data, ship_env, output_dir):
    """生成特定高度层的2D图纸"""
    doc = ezdxf.new('R2010', setup=True)
    msp = doc.modelspace()
    draw_ship_base_2d(msp, ship_env)

    # ================= 1. 绘制旁通板 (处于底层) =================
    for bp in layer_data.get('bypass', []):
        x_min, x_max = bp.get('x_min', 0), bp.get('x_max', 0)
        y_min, y_max = bp.get('y_min', 0), bp.get('y_max', 0)

        bp_color = colors.BLUE  # 使用蓝色表示旁通板支撑结构

        # 绘制旁通板矩形外框
        p1, p2, p3, p4 = (x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)
        msp.add_lwpolyline([p1, p2, p3, p4, p1], dxfattribs={'color': bp_color})

        # 画交叉对角线 (工程图中表示支撑面/铺板面的标准画法)
        msp.add_line((x_min, y_min), (x_max, y_max), dxfattribs={'color': bp_color})
        msp.add_line((x_min, y_max), (x_max, y_min), dxfattribs={'color': bp_color})

        # 标注旁通板名称
        cx, cy = (x_min + x_max) / 2, (y_min + y_max) / 2
        msp.add_text(bp.get('id', 'Bypass_Plate'), dxfattribs={'height': 0.6, 'color': bp_color}).set_placement(
            (cx, cy - 1.5), align=TextEntityAlignment.MIDDLE_CENTER)

    # ================= 2. 绘制货物 (处于顶层) =================
    for item in layer_data.get('cargo', []):
        cx, cy = item.get('x', 0), item.get('y', 0)
        l, w, h = item.get('length', 10), item.get('width', 4), item.get('height', 4)

        act_l = item.get('actual_length', l)
        act_w = item.get('actual_width', w)
        act_h = item.get('actual_height', h)

        item_type = item.get('type', 'unknown')
        item_id = item.get('id', 'Unknown_ID')
        weight = item.get('weight', 0)

        if item.get('direction', 1) == 1:
            dx, dy = l / 2, w / 2
        else:
            dx, dy = w / 2, l / 2

        if item_type == 'nacelle':
            c_color = colors.RED
        elif item_type == 'tower':
            c_color = colors.BLUE
        else:
            c_color = colors.CYAN

        p1, p2 = (cx - dx, cy - dy), (cx + dx, cy - dy)
        p3, p4 = (cx + dx, cy + dy), (cx - dx, cy + dy)
        msp.add_lwpolyline([p1, p2, p3, p4, p1], dxfattribs={'color': c_color})

        dim_str = f"L×B×H={act_l}×{act_w}×{act_h}m"
        weight_str = f"Weight={weight}t"
        text_height = min(0.5, dy * 0.4)

        msp.add_text(item_id, dxfattribs={'height': text_height, 'color': c_color}).set_placement(
            (cx, cy + text_height * 1.5), align=TextEntityAlignment.MIDDLE_CENTER)
        msp.add_text(dim_str, dxfattribs={'height': text_height, 'color': c_color}).set_placement((cx, cy),
                                                                                                  align=TextEntityAlignment.MIDDLE_CENTER)
        msp.add_text(weight_str, dxfattribs={'height': text_height, 'color': c_color}).set_placement(
            (cx, cy - text_height * 1.5), align=TextEntityAlignment.MIDDLE_CENTER)

    filename = f"Plan_Z_{layer_z:.1f}m.dxf"
    filepath = os.path.join(output_dir, filename)
    doc.saveas(filepath)
    return filepath


def generate_cad_from_data(env_file_path, algo_output_path, output_dir="outputs"):
    os.makedirs(output_dir, exist_ok=True)

    try:
        with open(env_file_path, 'r', encoding='utf-8') as f:
            ship_env = json.load(f)
        with open(algo_output_path, 'r', encoding='utf-8') as f:
            algo_data = json.load(f)
    except json.JSONDecodeError:
        raise ValueError("JSON 文件格式损坏")

    if isinstance(algo_data, list):
        placed_items = algo_data
        bypass_plates = []
    elif isinstance(algo_data, dict):
        placed_items = algo_data.get('cargo_items', [])
        bypass_plates = algo_data.get('bypass_plates', [])
    else:
        raise ValueError("算法输出数据格式错误,必须是一个列表。")

    # 按 Z 轴高度分组，将该层的 货物 和 旁通板 装入同一个字典
    layers = {}

    # 归档货物
    for item in placed_items:
        z = item.get('z', 0.0)
        if z not in layers:
            layers[z] = {'cargo': [], 'bypass': []}
        layers[z]['cargo'].append(item)

    # 归档旁通板
    for bp in bypass_plates:
        z = bp.get('z', 4.5)
        if z not in layers:
            layers[z] = {'cargo': [], 'bypass': []}
        layers[z]['bypass'].append(bp)

    generated_files = []
    for z_level, layer_data in layers.items():
        # 如果是 Z=0.0m 的舱底，不需要画旁通板
        filepath = generate_layer_cad(z_level, layer_data, ship_env, output_dir)
        generated_files.append(filepath)

    return generated_files