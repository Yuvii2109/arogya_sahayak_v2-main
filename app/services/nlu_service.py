"""NLU services with lazy initialization and safe fallbacks."""

from typing import Optional

ner_pipeline = None  # type: ignore
classifier_pipeline = None  # type: ignore


def _get_ner_pipeline():
    global ner_pipeline
    if ner_pipeline is None:
        try:
            from transformers import pipeline
            ner_pipeline = pipeline(
                "ner",
                model="d4data/biomedical-ner-all",
                tokenizer="d4data/biomedical-ner-all",
                aggregation_strategy="simple",
                device_map="auto" if False else None,  # keep CPU by default
            )
        except Exception:
            ner_pipeline = None
    return ner_pipeline


def _get_classifier_pipeline():
    global classifier_pipeline
    if classifier_pipeline is None:
        try:
            from transformers import pipeline
            classifier_pipeline = pipeline(
                "zero-shot-classification",
                # Use a smaller model to reduce download/startup time
                model="typeform/distilbert-base-uncased-mnli",
                device_map="auto" if False else None,  # keep CPU by default
            )
        except Exception:
            classifier_pipeline = None
    return classifier_pipeline

def extract_entities(text: str) -> list:
    """Extracts biomedical entities from text."""
    if not text.strip():
        return []
    ner = _get_ner_pipeline()
    if ner is None:
        return []
    entities = ner(text)
    # Convert numpy types to Python native types for JSON serialization
    for entity in entities:
        if 'score' in entity:
            entity['score'] = float(entity['score'])
    return entities

def classify_problem(text: str) -> dict:
    """Classifies the problem text into predefined categories."""
    if not text.strip():
        return {"label": "unknown", "score": 0.0}
        
    candidate_labels = [
        "dermatology (skin issue)",
        "influenza (flu, cold, fever)",
        "inflammatory (body pain, joint pain, swelling)",
        "gastrointestinal (stomach issue, digestion)",
        "respiratory (breathing issue, cough)",
        "general inquiry"
    ]
    
    clf = _get_classifier_pipeline()
    if clf is None:
        return {"label": "unknown", "score": 0.0}
    result = clf(text, candidate_labels)
    # The top result is the first in the list
    # Convert numpy types to Python native types for JSON serialization
    return {"label": result['labels'][0], "score": float(result['scores'][0])}
