import pulp
import pandas as pd

def solve_feed(target_protein, total_weight):
    # Load data
    df = pd.read_csv('ingredients.csv')
    
    # Define the Problem
    prob = pulp.LpProblem("Feed_Optimization", pulp.LpMinimize)
    
    # Create Variables (How many KG of each)
    ingredient_vars = pulp.LpVariable.dicts("Units", df.Ingredient, lowBound=0)
    
    # Objective: Minimize Cost
    prob += pulp.lpSum([ingredient_vars[i] * df.loc[df.Ingredient == i, 'Cost_per_kg'].values[0] for i in df.Ingredient])
    
    # Constraint 1: Total Weight
    prob += pulp.lpSum([ingredient_vars[i] for i in df.Ingredient]) == total_weight
    
    # Constraint 2: Minimum Protein
    prob += pulp.lpSum([ingredient_vars[i] * df.loc[df.Ingredient == i, 'Protein_Content'].values[0] for i in df.Ingredient]) >= (target_protein / 100) * total_weight
    
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    
    if pulp.LpStatus[prob.status] == 'Optimal':
        return {i: ingredient_vars[i].varValue for i in df.Ingredient}, pulp.value(prob.objective)
    return None, None
    