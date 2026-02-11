
import joblib
import pandas as pd
import numpy as np

try:
    print("Loading model...")
    model = joblib.load('ids_random_forest_model.joblib')
    print(f"Type: {type(model)}")
    print(f"Params: {model.get_params()}")
    
    if hasattr(model, 'n_features_in_'):
        print(f"Expected features: {model.n_features_in_}")
    
    if hasattr(model, 'feature_names_in_'):
        print(f"Feature names: {list(model.feature_names_in_)}")
        
    if hasattr(model, 'classes_'):
        print(f"Classes: {model.classes_}")

except Exception as e:
    print(f"Error: {e}")
