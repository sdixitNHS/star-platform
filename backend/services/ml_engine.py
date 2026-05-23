import re
import difflib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.multioutput import MultiOutputClassifier
from services.helpers import clean_column_names


def _clean_prediction_value(val):
    """
    Strip HubSpot template artefacts from a predicted label.

    The TCP_Final_Master_2025.csv sometimes stores *unresolved* HubSpot
    personalisation tokens as the actual column values, e.g.:

      'TCP Categorization Question **DO NOT ALTER**${custom18} - Lifestage
       ${custom19} - Economic Status${custom20} - Family Category Highly
       Affluent Traditional Retiree TCP Categorization Question ...'

    This function removes those boilerplate prefixes / tokens and returns
    only the meaningful tail — e.g. 'Family Category Highly Affluent
    Traditional Retiree'.

    For Builder Name the same pattern can appear; for clean values the
    string is returned unchanged.
    """
    if not isinstance(val, str):
        return val

    # Remove placeholder tokens: ${...}, $(...), $[...]
    cleaned = re.sub(r'\$[\{\(\[][^}\)\]]*[\}\)\]]', '', val)

    # Remove the "TCP Categorization Question **DO NOT ALTER**" boilerplate
    # (appears once or multiple times in the string)
    cleaned = re.sub(
        r'TCP Categorization Question\s*\*\*DO NOT ALTER\*\*',
        '',
        cleaned,
        flags=re.IGNORECASE
    )

    # Remove leading separators / noise left after stripping tokens
    # e.g. " - Lifestage - Economic Status - "
    cleaned = re.sub(r'^[\s\-–—]+', '', cleaned)
    cleaned = re.sub(r'\s+-\s+Lifestage\s*', ' ', cleaned)
    cleaned = re.sub(r'\s+-\s+Economic Status\s*', ' ', cleaned)

    # Collapse runs of whitespace
    cleaned = re.sub(r'\s{2,}', ' ', cleaned).strip()

    # If the string repeats (model sometimes doubles predictions in the label),
    # take only the first half when the value is an exact self-repetition.
    half = len(cleaned) // 2
    if half > 0 and cleaned[:half].strip() == cleaned[half:].strip():
        cleaned = cleaned[:half].strip()

    # Final de-dupe: if "Name: 0, dtype: object" crept in (Series.__str__),
    # strip that suffix too.
    cleaned = re.sub(r'\s*Name:\s*\d+,\s*dtype:\s*object\s*$', '', cleaned).strip()

    return cleaned if cleaned else val

def train_model():
    """Train ML models on TCP data"""
    try:
        tcp_df = pd.read_csv("data/TCP_Final_Master_2025.csv", low_memory=False)
    except FileNotFoundError:
        print("ERROR:", "TCP_Final_Master_2025.csv not found!")
        return None
    
    tcp_df = clean_column_names(tcp_df)
    
    # Find columns by keyword search
    feature_cols = []
    for c in tcp_df.columns:
        if 'current age' in c.lower() and 'select' in c.lower():
            feature_cols.append(c)
        elif 'total approximate annual household income' in c.lower() and 'select' in c.lower():
            feature_cols.append(c)
        elif 'how many children live in your household' in c.lower() and 'select' in c.lower():
            feature_cols.append(c)
        elif 'best describes your current status' in c.lower() and 'select' in c.lower():
            feature_cols.append(c)
    
    # Find TCP column
    tcp_col = None
    for c in tcp_df.columns:
        if 'tcp categorization question' in c.lower() and 'v2' not in c.lower():
            tcp_col = c
            break
    
    target_cols = [
        tcp_col if tcp_col else 'TCP Categorization Question v2 **DO NOT ALTER**', 
        'Builder Name',
        'Community',
        'Division'
    ]
    
    feature_cols = [c for c in feature_cols if c in tcp_df.columns]
    target_cols = [c for c in target_cols if c in tcp_df.columns]
    
    X = tcp_df[feature_cols].copy()
    y = tcp_df[target_cols].copy()
    
    # Drop rows with NaN in targets
    mask = y.notna().all(axis=1)
    X = X[mask]
    y = y[mask]
    
    # Drop rows with all NaN in features
    mask = X.notna().any(axis=1)
    X = X[mask]
    y = y[mask]
    
    # Preprocessing
    categorical_features = X.select_dtypes(include=['object']).columns.tolist()
    numeric_features = X.select_dtypes(include=['int64', 'float64']).columns.tolist()
    
    preprocessor = SimpleImputer(strategy='most_frequent')
    X_imputed = pd.DataFrame(preprocessor.fit_transform(X), columns=X.columns)
    
    encoder = None
    if categorical_features:
        encoder = OneHotEncoder(handle_unknown='ignore', sparse_output=False)
        encoded_cats = encoder.fit_transform(X_imputed[categorical_features])
        encoded_cat_df = pd.DataFrame(encoded_cats, columns=encoder.get_feature_names_out(categorical_features))
        X_processed = pd.concat([X_imputed[numeric_features].reset_index(drop=True), encoded_cat_df.reset_index(drop=True)], axis=1)
    else:
        X_processed = X_imputed
    
    # Capture the known TCP classes before training (these are the strict allowed values)
    known_tcp_classes = sorted(
        y[target_cols[0]].dropna().unique().tolist()
    ) if target_cols else []

    # Train model
    rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    model = MultiOutputClassifier(rf)
    model.fit(X_processed, y)

    return model, preprocessor, encoder, feature_cols, target_cols, numeric_features, categorical_features, known_tcp_classes

def _snap_to_known_tcp(value: str, known_classes: list) -> str:
    """Return the closest known TCP class; falls back to value if no match found."""
    if not known_classes or not isinstance(value, str):
        return value
    if value in known_classes:
        return value
    matches = difflib.get_close_matches(value, known_classes, n=1, cutoff=0.4)
    return matches[0] if matches else value


def predict_leads(model, leads_df, preprocessor, encoder, feature_cols, target_cols, numeric_features, categorical_features, known_tcp_classes=None):
    """Apply trained model to new leads"""
    X_new = leads_df[feature_cols].copy()

    # ── Sanitize: convert pandas NA sentinels → np.nan so sklearn doesn't crash ──
    # pd.NA (used by nullable dtypes) causes 'boolean value of NA is ambiguous'
    # inside sklearn's _get_mask. Force all columns to plain object dtype first,
    # then replace every remaining NA/None with float np.nan.
    for col in X_new.columns:
        if hasattr(X_new[col].dtype, 'numpy_dtype'):          # StringDtype, Int64Dtype…
            X_new[col] = X_new[col].astype(object)
    X_new = X_new.where(X_new.notna(), other=np.nan)
    # Final safety net: explicit fillna for any stragglers
    X_new = X_new.fillna(np.nan)

    X_imputed = pd.DataFrame(preprocessor.transform(X_new), columns=X_new.columns)

    
    if categorical_features:
        encoded_cats = encoder.transform(X_imputed[categorical_features])
        encoded_cat_df = pd.DataFrame(encoded_cats, columns=encoder.get_feature_names_out(categorical_features))
        X_processed = pd.concat([X_imputed[numeric_features].reset_index(drop=True), encoded_cat_df.reset_index(drop=True)], axis=1)
    else:
        X_processed = X_imputed
    
    predictions = model.predict(X_processed)
    pred_df = pd.DataFrame(predictions, columns=target_cols)

    # ── Strip raw HubSpot template tokens from every predicted label ──────────
    for col in pred_df.columns:
        if pred_df[col].dtype == object:
            pred_df[col] = pred_df[col].apply(_clean_prediction_value)

    # ── Enforce strict TCP classes: snap to nearest known class ───────────────
    tcp_pred_col = next((c for c in pred_df.columns if 'tcp categorization question' in c.lower()), None)
    if tcp_pred_col and known_tcp_classes:
        pred_df[tcp_pred_col] = pred_df[tcp_pred_col].apply(
            lambda v: _snap_to_known_tcp(v, known_tcp_classes)
        )


    if 'Builder Name' in target_cols:
        builder_idx = target_cols.index('Builder Name')
        try:
            # predict_proba returns a list of arrays, one for each target
            probas = model.predict_proba(X_processed)
            builder_probas_all = probas[builder_idx] # Shape: (N_samples, N_classes)
            
            # The classes for this specific estimator — clean any HubSpot tokens
            builder_classes = [
                _clean_prediction_value(c) for c in model.estimators_[builder_idx].classes_
            ]
            
            num_choices = min(3, len(builder_classes))
            
            # Initialize columns
            for i in range(3):
                pred_df[f'Builder_Choice_{i+1}'] = "N/A"
                
            for row_idx in range(len(pred_df)):
                row_probas = builder_probas_all[row_idx]
                top_3_indices = row_probas.argsort()[-num_choices:][::-1]
                
                for i in range(num_choices):
                    pred_df.at[row_idx, f'Builder_Choice_{i+1}'] = builder_classes[top_3_indices[i]]
                
        except Exception as e:
            # Fallback if probability extraction fails safely
            print("WARN:", f"Could not extract multi-builder probabilities: {e}")
            top_builder = pred_df['Builder Name']
            pred_df['Builder_Choice_1'] = top_builder
            pred_df['Builder_Choice_2'] = "N/A"
            pred_df['Builder_Choice_3'] = "N/A"
    
    return pred_df
