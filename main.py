import streamlit as st
import pulp
import pandas as pd

# 1. Animal Requirement Database
# Target Protein and Energy based on typical Nigerian standards
REQUIREMENTS = {
    "Broiler": {
        "Starter (0-3 wks)": {"cp": 23.0, "me": 3000},
        "Grower (3-6 wks)": {"cp": 20.0, "me": 3100},
        "Finisher (6+ wks)": {"cp": 18.0, "me": 3200},
    },
    "Layers": {
        "Chick Mash": {"cp": 20.0, "me": 2800},
        "Grower Mash": {"cp": 16.0, "me": 2700},
        "Layer Mash (Egg Production)": {"cp": 17.5, "me": 2750},
    }
}

# 2. Ingredient Database (Updated from your image)
def get_ingredient_data():
    data = {
        "Ingredient": ["Sorghum", "Soybean Meal", "GNC", "PKC", "Wheat Offal", "Fish Meal", "Rice Bran", "Bone Meal", "Limestone", "Premix/Salt"],
        "Cost": [450, 1200, 900, 400, 350, 1600, 300, 200, 150, 5000],
        "Protein": [10.0, 44.0, 45.0, 18.0, 15.0, 60.0, 12.0, 0.0, 0.0, 0.0],
        "Energy": [3250, 2230, 2650, 2100, 1800, 2800, 2400, 0, 0, 0],
        "Type": ["Energy", "Protein", "Protein", "Protein", "Energy", "Protein", "Energy", "Mineral", "Mineral", "Additive"]
    }
    return pd.DataFrame(data)

# 3. Enhanced Solver
def solve_advanced_feed(df, target_cp, target_me, total_kg):
    prob = pulp.LpProblem("Least_Cost_Feed", pulp.LpMinimize)
    vars = pulp.LpVariable.dicts("Ing", df.Ingredient, lowBound=0)
    
    # Objective: Minimize Cost
    prob += pulp.lpSum([vars[i] * df.loc[df.Ingredient == i, 'Cost'].values[0] for i in df.Ingredient])
    
    # Constraints
    prob += pulp.lpSum([vars[i] for i in df.Ingredient]) == total_kg # Total weight
    
    # Nutrient Constraints
    prob += pulp.lpSum([vars[i] * (df.loc[df.Ingredient == i, 'Protein'].values[0]/100) for i in df.Ingredient]) >= (target_cp/100) * total_kg
    prob += pulp.lpSum([vars[i] * df.loc[df.Ingredient == i, 'Energy'].values[0] for i in df.Ingredient]) >= target_me * total_kg
    
    # Inclusion Rules (Ensuring it's not JUST two ingredients)
    # Force at least 0.5% Premix/Salt
    prob += vars["Premix/Salt"] >= 0.005 * total_kg
    # Force at least 2% Minerals
    prob += vars["Bone Meal"] + vars["Limestone"] >= 0.02 * total_kg
    
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    
    if pulp.LpStatus[prob.status] == 'Optimal':
        return {i: vars[i].varValue for i in df.Ingredient}, pulp.value(prob.objective)
    return None, None

# --- UI Setup ---
st.set_page_config(page_title="Pro-Feed Nigeria", layout="wide")
st.title("Prototype vers. 1 - Ahmadouu")

# Sidebar Selections
st.sidebar.header("Animal Profile")
species = st.sidebar.selectbox("Select Animal Type", list(REQUIREMENTS.keys()))
stage = st.sidebar.selectbox("Select Growth Stage", list(REQUIREMENTS[species].keys()))

target_vals = REQUIREMENTS[species][stage]
batch_size = st.sidebar.number_input("Batch Size (kg)", value=100)

st.sidebar.markdown(f"**Target CP:** {target_vals['cp']}%")
st.sidebar.markdown(f"**Target Energy:** {target_vals['me']} kcal/kg")

df = get_ingredient_data()

# Main Screen
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"Optimal Formulation for {species} ({stage})")
    if st.button("Generate Balanced Recipe"):
        recipe, cost = solve_advanced_feed(df, target_vals['cp'], target_vals['me'], batch_size)
        
        if recipe:
            st.success(f"Formulation Successful! Cost: ₦{cost:,.2f} per {batch_size}kg")
            res_df = pd.DataFrame([{"Ingredient": k, "KG": round(v, 2), "% of Mix": round((v/batch_size)*100, 2)} for k, v in recipe.items() if v > 0.01])
            st.table(res_df)
        else:
            st.error("Constraint Error: Current ingredients cannot meet this animal's nutrient requirements at this weight.")

with col2:
    st.subheader("Market Prices (Edit)")
    # This allows you to change prices on the fly
    for idx, row in df.iterrows():
        df.at[idx, 'Cost'] = st.number_input(f"{row['Ingredient']} (₦/kg)", value=float(row['Cost']), key=row['Ingredient'])