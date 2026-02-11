"""
Script para verificar las features de los modelos
"""
from joblib import load

# Cargar modelos
try:
    model = load('ids_random_forest_model.joblib')
    model_name = "RANDOM FOREST"
except Exception as e:
    print(f"Error cargando RF: {e}")
    model = None
    model_name = "NONE"

try:
    scaler = load('scaler.joblib')
except:
    scaler = None

print("=" * 60)
print(f"INFORMACIÓN DE LOS MODELOS ({model_name})")
print("=" * 60)

if scaler:
    print(f"\n SCALER:")
    if hasattr(scaler, 'feature_names_in_'):
        print(f"  - Features esperadas: {len(scaler.feature_names_in_)}")
        print(f"  - Nombres: {list(scaler.feature_names_in_)}")
    else:
        print("  - No tiene attributo feature_names_in_")

print(f"\n MODELO ({model_name}):")
if model:
    if hasattr(model, 'feature_names_in_'):
        print(f"  - Features esperadas: {model.feature_names_in_}") # RF usually has this
        print(f"  - Cantidad: {len(model.feature_names_in_)}")
    elif hasattr(model, 'n_features_in_'):
        print(f"  - Features esperadas (cantidad): {model.n_features_in_}")
        
    if hasattr(model, 'classes_'):
        print(f"  - Clases: {model.classes_}")

print("\n" + "=" * 60)
if model and scaler and hasattr(model, 'n_features_in_') and hasattr(scaler, 'feature_names_in_'):
    if len(scaler.feature_names_in_) != model.n_features_in_:
        print(" PROBLEMA DETECTADO:")
        print(f"   Scaler espera {len(scaler.feature_names_in_)} features")
        print(f"   Modelo espera {model.n_features_in_} features")
        print("\n   NOTA: El sistema ahora usa 'Zero-Padding' para manejar esto automáticamente.")
    else:
        print(" Los modelos son compatibles en número de features.")
print("=" * 60)
