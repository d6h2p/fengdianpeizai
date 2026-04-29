import streamlit as st
import pandas as pd
import os
import json
import time
import traceback
from json_to_cad import generate_cad_from_data

# ================= 页面基础设置 =================
st.set_page_config(page_title="风电智能配载", page_icon="🚢", layout="wide")
st.title("🚢 风电智能配载与 CAD 生成系统")

if 'generated_dxfs' not in st.session_state:
    st.session_state.generated_dxfs = []

col_input, col_result = st.columns([5, 5], gap="large")

# ---------------------------------------------------------
# 左侧：全表单化数据输入控制台
# ---------------------------------------------------------
with col_input:
    st.header("📁 数据输入与坐标配置")
    st.markdown("---")

    # === 1. 船舶静态参数 ===
    st.subheader("1. 船舶静态参数[cite: 2]")

    st.markdown("**1.1 全局装载边界 (Hold Boundary)**[cite: 2]")
    c1, c2, c3 = st.columns(3)
    x_max = c1.number_input("X轴长 (m)", value=84.35, step=1.0)
    y_max = c2.number_input("Y轴宽 (m)", value=23.0, step=1.0)
    z_max = c3.number_input("Z轴高 (m)", value=15.0, step=1.0)

    st.markdown("**1.2 舱室划分 (Holds)**[cite: 2]")
    holds_df = pd.DataFrame([
        {"id": "CH1", "x_min": 0.0, "x_max": 18.55, "type": "tapered_bow"},
        {"id": "CH2", "x_min": 18.55, "x_max": 43.75, "type": "rectangular"}
    ])
    edited_holds = st.data_editor(holds_df, num_rows="dynamic", use_container_width=True, height=120)

    st.markdown("**1.3 干涉区与障碍物 (Obstacles)**[cite: 2]")
    obs_df = pd.DataFrame([
        {"id": "Hold_1_Port", "x_min": 0.0, "x_max": 18.55, "y_min": 0.0, "y_max": 6.5, "z_min": 0.0, "z_max": 15.0},
        {"id": "Waist_Pit_FWD", "x_min": 42.0, "x_max": 46.5, "y_min": 0.0, "y_max": 4.5, "z_min": 6.0, "z_max": 15.0}
    ])
    edited_obs = st.data_editor(obs_df, num_rows="dynamic", use_container_width=True, height=120)

    st.markdown("---")

    # === 2. 航次货物清单 ===
    st.subheader("2. 航次货物清单[cite: 1]")
    st.caption("您可以单独修改货物的尺寸属性[cite: 1]")
    cargo_df = pd.DataFrame([
        {"set_id": "WTG_001", "id": "WTG_001_Nacelle", "type": "nacelle", "desc": "主机舱", "length": 12.5,
         "width": 4.2, "height": 4.5, "weight": 135.0},
        {"set_id": "WTG_001", "id": "WTG_001_Tower_Bot", "type": "tower", "desc": "底段塔筒", "length": 25.0,
         "width": 5.0, "height": 5.0, "weight": 85.0}
    ])
    edited_cargo = st.data_editor(
        cargo_df,
        num_rows="dynamic",
        column_config={"type": st.column_config.SelectboxColumn("类型", options=["nacelle", "tower", "blade", "hub"],
                                                                required=True)},
        use_container_width=True,
        height=150
    )

    # ================= 新增：运行配载算法按钮 =================
    st.write("")  # 增加一点视觉留白
    if st.button("⚙️ 运行智能配载算法 (AI Solver)", type="primary", use_container_width=True):
        with st.spinner("正在执行三维空间排样与碰撞检测，请稍候..."):
            # 这里是预留给您真实后台算法的接口位置
            # 您可以将 edited_holds, edited_obs, edited_cargo 转换为 JSON 传给您的求解器
            time.sleep(1.5)  # 模拟算法计算耗时
            st.success("✅ 算法求解完毕！结果已同步至下方表单，请核对。")
    # =======================================================

    st.markdown("---")

    # === 3. 算法输出结果 (空间坐标) ===
    st.subheader("3. 算法输出结果 (空间坐标)[cite: 3]")
    st.caption("算法计算得出的货物三维坐标与旁通板铺设方案。支持人工微调修正。[cite: 3]")

    st.markdown("**3.1 货物摆放坐标**[cite: 3]")
    algo_cargo_df = pd.DataFrame([
        {"id": "Blade_A1", "type": "blade", "x": 40.0, "y": 11.5, "z": 4.5, "direction": 1, "actual_length": 76.0,
         "length": 76.5, "actual_width": 3.5, "width": 3.6, "actual_height": 3.8, "height": 3.9, "weight": 22.0},
        {"id": "Nacelle_01", "type": "nacelle", "x": 40.0, "y": 11.5, "z": 9.0, "direction": 1, "actual_length": 12.5,
         "length": 13.0, "actual_width": 4.2, "width": 4.3, "actual_height": 4.5, "height": 4.6, "weight": 135.0}
    ])
    edited_algo_cargo = st.data_editor(
        algo_cargo_df,
        num_rows="dynamic",
        column_order=['id', 'type', 'x', 'y', 'z', 'direction', 'actual_length', 'actual_width', 'actual_height',
                      'weight'],
        column_config={"type": st.column_config.SelectboxColumn("类型", options=["nacelle", "tower", "blade", "hub"],
                                                                required=True)},
        use_container_width=True,
        height=180
    )

    st.markdown("**3.2 旁通板铺设方案**[cite: 3]")
    algo_bypass_df = pd.DataFrame([
        {"id": "Low_Slot_08", "z": 4.5, "x_min": 37.49, "x_max": 42.18, "y_min": 0.0, "y_max": 23.0},
        {"id": "Low_Slot_09", "z": 4.5, "x_min": 50.0, "x_max": 70.0, "y_min": 0.0, "y_max": 23.0}
    ])
    edited_algo_bypass = st.data_editor(
        algo_bypass_df,
        num_rows="dynamic",
        use_container_width=True,
        height=120
    )

# ---------------------------------------------------------
# 右侧：图纸生成与导出工作台
# ---------------------------------------------------------
with col_result:
    st.write("")
    st.write("")
    st.header("📊 图纸生成与导出")
    st.markdown("---")

    if st.button("🚀 根据左侧坐标一键生成 CAD 图纸", type="primary", use_container_width=True):
        os.makedirs("temp", exist_ok=True)
        env_path, algo_path = "temp/env.json", "temp/algo.json"
        output_dir = "temp/dxf_outputs"

        # 1. 组装最新的左侧环境数据
        current_env = {
            "hold_boundary": {"x_min": 0.0, "x_max": x_max, "y_min": 0.0, "y_max": y_max, "z_min": 0.0, "z_max": z_max},
            "holds": [{"id": row['id'], "x_range": [row['x_min'], row['x_max']], "type": row['type']} for _, row in
                      edited_holds.iterrows()],
            "obstacles": [{"id": row['id'], "box": {"x_min": row['x_min'], "x_max": row['x_max'], "y_min": row['y_min'],
                                                    "y_max": row['y_max'], "z_min": row['z_min'],
                                                    "z_max": row['z_max']}} for _, row in edited_obs.iterrows()]
        }
        with open(env_path, "w", encoding="utf-8") as f:
            json.dump(current_env, f)

        # 2. 组装最新的算法结果坐标与旁通板数据[cite: 3]
        current_algo = {
            "cargo_items": edited_algo_cargo.to_dict('records'),
            "bypass_plates": edited_algo_bypass.to_dict('records')
        }
        with open(algo_path, "w", encoding="utf-8") as f:
            json.dump(current_algo, f)

        # 3. 调用画图引擎并缓存结果
        try:
            generated_files = generate_cad_from_data(env_path, algo_path, output_dir)
            dxf_cache = []
            for file_path in generated_files:
                file_name = os.path.basename(file_path)
                with open(file_path, "rb") as f:
                    dxf_cache.append({"name": file_name, "data": f.read()})
            st.session_state.generated_dxfs = dxf_cache
        except Exception as e:
            st.error("❌ 图纸生成失败！请检查左侧表单数据是否合规。")
            st.code(traceback.format_exc(), language="python")

    # === 生成完毕后的下载区域 ===
    if st.session_state.generated_dxfs:
        st.success(f"✅ 图纸生成完毕！共计 {len(st.session_state.generated_dxfs)} 张分层图纸。")

        cols = st.columns(min(len(st.session_state.generated_dxfs), 3))
        for i, dxf_file in enumerate(st.session_state.generated_dxfs):
            with cols[i % len(cols)]:
                st.download_button(
                    label=f"📐 下载 {dxf_file['name']}",
                    data=dxf_file['data'],
                    file_name=dxf_file['name'],
                    mime="application/dxf",
                    use_container_width=True
                )
    else:
        st.info("💡 请在左侧完善参数和结果坐标后，点击上方【生成 CAD 图纸】。")