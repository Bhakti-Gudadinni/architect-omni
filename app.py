import streamlit as st
import folium
from streamlit_folium import st_folium
from ortools.constraint_solver import routing_enums_pb2, pywrapcp
import pandas as pd
import numpy as np
import random
import math
from datetime import datetime, timedelta

# --- 1. DESIGN SYSTEM: MEDICAL TACTICAL ---
st.set_page_config(page_title="Architect | Omni v7.0", layout="wide")

def inject_styles(is_secure):
    bg, text, card, accent = ("#0a192f", "#e6f1ff", "#112240", "#64ffda") if is_secure else ("#f0f4f8", "#102a43", "#ffffff", "#0044cc")
    st.markdown(f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono&family=Manrope:wght@800&family=Inter:wght@400;600&display=swap');
        .stApp {{ background-color: {bg}; color: {text}; font-family: 'Inter', sans-serif; transition: 0.5s; }}
        .creative-card {{ background: {card}; padding: 20px; border-radius: 12px; border-left: 5px solid {accent}; margin-bottom: 20px; color: {text}; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        .status-stable {{ color: #64ffda; font-weight: bold; }}
        .status-spoiled {{ color: #ff4b4b; font-weight: bold; font-family: 'JetBrains Mono'; }}
        .signal-bar {{ height: 8px; background: #33475b; border-radius: 4px; overflow: hidden; margin-top: 10px; }}
        .signal-fill {{ height: 100%; background: {accent}; transition: width 1s; }}
        h1, h2, h3 {{ color: {accent}; font-family: 'Manrope'; }}
        .stButton>button {{ background: {accent}; color: #0a192f; font-weight: bold; border-radius: 4px; width: 100%; }}
        </style>
    """, unsafe_allow_html=True)

# --- 2. OMNI-MEDICAL CONTEXT ---
def get_unified_context():
    return {
        "locations": {
            "Davangere (Base)": {"coords": [14.4644, 75.9218], "vuln": 0.1, "temp": 2.1, "ip": "192.168.1.1"},
            "Hubli (Clinic)": {"coords": [15.3647, 75.1240], "vuln": 0.8, "temp": 2.4, "ip": "172.16.0.42"},
            "Shimoga (Hospital)": {"coords": [13.9299, 75.5681], "vuln": 0.2, "temp": 2.2, "ip": "10.0.0.15"},
            "Chitradurga (Clinic)": {"coords": [14.2251, 76.3980], "vuln": 0.9, "temp": 2.8, "ip": "192.168.1.105"},
            "Harihar (Center)": {"coords": [14.5130, 75.8051], "vuln": 0.1, "temp": 2.0, "ip": "172.16.0.12"},
            "Haveri (Rural Hub)": {"coords": [14.7932, 75.3995], "vuln": 0.6, "temp": 2.5, "ip": "10.0.8.4"}
        },
        "drivers": [
            {"name": "Arjun Rao", "img": "https://api.dicebear.com/7.x/avataaars/svg?seed=Arjun"},
            {"name": "Suman K.", "img": "https://api.dicebear.com/7.x/avataaars/svg?seed=Suman"},
            {"name": "Vikram Singh", "img": "https://api.dicebear.com/7.x/avataaars/svg?seed=Vikram"}
        ]
    }

# --- 3. THE INTELLIGENT OPTIMIZATION ENGINE ---
def solve_omni_intelligent_vrp(city_names, weight, avoid_risk):
    ctx = get_unified_context()
    coords = [ctx["locations"][name]["coords"] for name in city_names]
    manager = pywrapcp.RoutingIndexManager(len(coords), 3, 0)
    routing = pywrapcp.RoutingModel(manager)
    
    def multi_objective_cost(f, t):
        from_n, to_n = manager.IndexToNode(f), manager.IndexToNode(t)
        city_to = city_names[to_n]
        dist = math.sqrt((coords[from_n][0]-coords[to_n][0])*2 + (coords[from_n][1]-coords[to_n][1])*2) * 100000
        # DYNAMIC CONSTRAINT: High vulnerability zones cost 5x more when Risk-Aversion is ON
        security_penalty = 150000 if (ctx["locations"][city_to]["vuln"] > 0.7 and avoid_risk) else 0
        return int(dist + security_penalty)

    transit_idx = routing.RegisterTransitCallback(multi_objective_cost)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)
    
    search_p = pywrapcp.DefaultRoutingSearchParameters()
    search_p.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search_p.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_p.time_limit.seconds = 1
    
    solution = routing.SolveWithParameters(search_p)
    if not solution: return None

    fleet_results = []
    start_time = datetime.now()
    
    for v in range(3):
        index = routing.Start(v)
        route = {"id": f"OMNI-{v+1}", "driver": ctx["drivers"][v], "path": [], "metrics": {"dist": 0, "risk_incidents": 0, "total_delay": 0}}
        current_time = start_time
        
        while not routing.IsEnd(index):
            node_idx = manager.IndexToNode(index)
            name = city_names[node_idx]
            loc = ctx["locations"][name]
            
            # EDGE INTELLIGENCE: Sensor Integrity Check (MITM Attack Detection)
            is_attacked = loc["vuln"] > 0.75
            reported_temp = loc["temp"]
            actual_temp = reported_temp + (random.uniform(5, 12) if is_attacked else 0)
            
            # Physics: Terrain Difficulty based on lat/long variance
            terrain_diff = abs(coords[node_idx][0] - coords[node_idx-1][0]) * 10 if node_idx > 0 else 1
            drain_rate = (0.12 + (weight * 0.00008)) * terrain_diff
            
            delay = random.randint(10, 25) if loc["vuln"] > 0.5 else 2
            route["metrics"]["total_delay"] += delay
            arrival = current_time + timedelta(minutes=delay)
            
            route["path"].append({
                "name": name, "coord": loc["coords"], "vuln": loc["vuln"],
                "ip": loc["ip"], "rssi": random.randint(-80, -40), "eta": arrival.strftime("%H:%M"),
                "reported_temp": reported_temp, "actual_temp": round(actual_temp, 2),
                "integrity": "CRITICAL" if is_attacked else "SECURE",
                "status": "SPOILED" if actual_temp > 8.0 else "STABLE"
            })
            
            if is_attacked: route["metrics"]["risk_incidents"] += 1
            current_time = arrival
            prev = index
            index = solution.Value(routing.NextVar(index))
            route["metrics"]["dist"] += routing.GetArcCostForVehicle(prev, index, v) / 1000
            
        route["battery"] = max(0, round(100 - (route["metrics"]["dist"] * drain_rate), 1))
        fleet_results.append(route)
        
    return fleet_results

# --- 4. UI CONSTRUCTION ---
if 'fleet_res' not in st.session_state: st.session_state.fleet_res = None

with st.sidebar:
    st.title("ARCHITECT OMNI v7")
    mode = st.radio("Navigation", ["System Health", "Tactical Map", "Forensic Ledger"])
    st.markdown("---")
    sec_on = st.toggle("🛡️ Active IDS (Intrusion Detection)", value=True)
    inject_styles(sec_on)
    
    risk_on = st.toggle("⚠️ Risk-Aversion Protocol", value=True)
    nodes = list(get_unified_context()["locations"].keys())
    selected = st.multiselect("Active Nodes", nodes, default=nodes)
    payload = st.slider("Vaccine Payload (Units)", 100, 5000, 1000)
    
    if st.button("🚀 INITIATE MISSION"):
        st.session_state.fleet_res = solve_omni_intelligent_vrp(selected, payload, risk_on)

# --- 5. DASHBOARD VIEWS ---
if st.session_state.fleet_res:
    res = st.session_state.fleet_res

    if mode == "System Health":
        st.subheader("🛰️ Global System Integrity")
        total_risk = sum(r['metrics']['risk_incidents'] for r in res)
        avg_battery = np.mean([r['battery'] for r in res])
        
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Active Fleet", "3 Vehicles", "Operational")
        m2.metric("Intrusion Attempts", total_risk, "- Attacks" if total_risk > 0 else "None", delta_color="inverse")
        m3.metric("Avg Battery", f"{avg_battery:.1f}%")
        m4.metric("Network Uptime", "99.98%", "Stable")

        # Emergency Alerts Section
        for r in res:
            if r['metrics']['risk_incidents'] > 0:
                st.error(f"🚨 SECURITY BREACH: {r['id']} detected a MITM attack. Sensors spoofed at critical nodes.")
            if r['battery'] < 20:
                st.warning(f"🔋 LOW POWER: {r['id']} battery below safety threshold for return trip.")

        st.divider()
        cols = st.columns(3)
        for i, r in enumerate(res):
            with cols[i]:
                avg_rssi = np.mean([p["rssi"] for p in r["path"]])
                is_spoiled = any(p["status"] == "SPOILED" for p in r["path"])
                st.markdown(f"""
                <div class="creative-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <img src="{r['driver']['img']}" width="40" style="border-radius:50%;">
                        <span style="font-size:10px; font-weight:bold; color:{'#ff4b4b' if is_spoiled else '#64ffda'}">
                            {"COMPROMISED" if is_spoiled else "STABLE"}
                        </span>
                    </div>
                    <h4>{r['id']}</h4>
                    <p style="font-size:11px; opacity:0.7;">{r['driver']['name']} • RSSI: {avg_rssi:.0f}dBm</p>
                    <div class="signal-bar"><div class="signal-fill" style="width:{100+avg_rssi}%"></div></div>
                    <div style="display:flex; gap:15px; margin-top:15px; font-size:12px;">
                        <div><p style="margin:0; opacity:0.6;">BATT</p><b>{r['battery']}%</b></div>
                        <div><p style="margin:0; opacity:0.6;">DIST</p><b>{r['metrics']['dist']:.1f}km</b></div>
                        <div><p style="margin:0; opacity:0.6;">DELAY</p><b>{r['metrics']['total_delay']}m</b></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    elif mode == "Tactical Map":
        st.subheader("Spatial Intelligence: Thermal Mapping")
        m = folium.Map(location=[14.4644, 75.9218], zoom_start=8, tiles="cartodbpositron")
        for r in res:
            path_coords = [p["coord"] for p in r["path"]]
            folium.PolyLine(path_coords, color="#64ffda" if not sec_on else "#1a73e8", weight=4).add_to(m)
            for p in r["path"]:
                color = 'red' if p["status"] == "SPOILED" else 'blue'
                folium.CircleMarker(p["coord"], radius=8, color=color, fill=True, 
                                    popup=f"{p['name']} | Actual: {p['actual_temp']}°C").add_to(m)
        st_folium(m, width=1100, height=500)

    elif mode == "Forensic Ledger":
        st.subheader("Unified System Audit & Security Log")
        audit_data = []
        for r in res:
            for p in r["path"]:
                audit_data.append({
                    "Vehicle": r["id"], "Node": p["name"], "IP": p["ip"],
                    "Reported Temp": f"{p['reported_temp']}°C", "Actual Temp": f"{p['actual_temp']}°C",
                    "Integrity": p["integrity"], "Status": p["status"], "ETA": p["eta"]
                })
        st.dataframe(pd.DataFrame(audit_data), use_container_width=True)

else:
    st.info("System Standby. Execute Mission to begin fleet deployment.")