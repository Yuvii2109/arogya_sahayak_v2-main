# In ui.py

import gradio as gr
import requests
import json
# Note: The user's original code had a potential issue with image handling.
# I've imported 'io' and 'PIL.Image' to handle the image file in memory,
# which is a better practice than saving a temporary file. This is a minor
# but important correction for stability.
from PIL import Image
import io

# The URL of our running FastAPI backend
API_URL = "http://127.0.0.1:8000/intake"

def process_inputs(text_input, audio_file, image_file):
    """
    This function takes inputs from the Gradio interface, sends them to the FastAPI
    backend, and returns the formatted response.
    """
    files = {}
    if audio_file is not None:
        files["audio_file"] = open(audio_file, "rb")
    if image_file is not None:
        # Save PIL image to a bytes buffer instead of a temporary file
        byte_arr = io.BytesIO()
        image_file.save(byte_arr, format='PNG')
        byte_arr.seek(0) # Rewind the buffer to the beginning
        files["image_file"] = ("temp_image.png", byte_arr, "image/png")

    data = {}
    if text_input:
        data["text_input"] = text_input

    try:
        # Make the POST request to the FastAPI backend
        response = requests.post(API_URL, files=files, data=data)
        response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)
        
        # Format the JSON response for clean display
        result = response.json()
        
        # Create a user-friendly markdown output with enhanced styling
        output_markdown = f"""
        <div style="text-align: center; padding: 20px; background: linear-gradient(135deg, rgba(22, 163, 74, 0.3) 0%, rgba(20, 201, 151, 0.3) 100%); border: 1px solid #22c55e; border-radius: 10px; color: #22c55e; margin: 20px 0;">
            <h2 style="margin: 0; font-size: 24px;">✅ Query Processed Successfully!</h2>
        </div>
        
        <div style="background: rgba(30, 41, 59, 0.6); backdrop-filter: blur(5px); color: #cbd5e1; padding: 15px; border-radius: 8px; margin: 15px 0; border-left: 4px solid #3b82f6;">
            <h3 style="margin: 0 0 10px 0; color: #60a5fa;">📋 Database Record</h3>
            <p style="margin: 0; font-family: monospace; background: #0f172a; color: #cbd5e1; padding: 8px; border-radius: 4px;">
                <strong>Record ID:</strong> {result['database_record_id']}
            </p>
        </div>
        
        <div style="background: rgba(30, 41, 59, 0.6); backdrop-filter: blur(5px); color: #cbd5e1; padding: 15px; border-radius: 8px; margin: 15px 0; border-left: 4px solid #facc15;">
            <h3 style="margin: 0 0 10px 0; color: #fde047;">🎯 AI Classification</h3>
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="background: #3b82f6; color: white; padding: 5px 10px; border-radius: 15px; font-weight: bold;">
                    {result['problem_category']}
                </span>
                <span style="background: #16a34a; color: white; padding: 5px 10px; border-radius: 15px; font-weight: bold;">
                    {result['category_confidence']:.1%} confidence
                </span>
            </div>
        </div>

        <div style="background: rgba(30, 41, 59, 0.6); backdrop-filter: blur(5px); color: #cbd5e1; padding: 15px; border-radius: 8px; margin: 15px 0; border-left: 4px solid #2dd4bf;">
            <h3 style="margin: 0 0 15px 0; color: #5eead4;">🔍 Extracted Symptoms & Entities</h3>
        """
        
        if result['extracted_symptoms']:
            output_markdown += "<div style='display: flex; flex-wrap: wrap; gap: 8px;'>"
            for entity in result['extracted_symptoms']:
                output_markdown += f"""
                <span style="background: #14b8a6; color: white; padding: 6px 12px; border-radius: 20px; font-size: 14px; margin: 2px;">
                    <strong>{entity['word']}</strong> <small>({entity['entity_group']})</small>
                </span>
                """
            output_markdown += "</div>"
        else:
            output_markdown += """
            <div style="text-align: center; color: #64748b; font-style: italic; padding: 20px;">
                <p style="margin: 0;">🔍 No specific medical entities were extracted from the input.</p>
                <p style="margin: 5px 0 0 0; font-size: 14px;">This could mean the input was general or the AI needs more specific medical terms.</p>
            </div>
            """
        
        output_markdown += "</div>"
        
        # Add full text section
        output_markdown += f"""
        <div style="background: rgba(30, 41, 59, 0.6); backdrop-filter: blur(5px); color: #cbd5e1; padding: 15px; border-radius: 8px; margin: 15px 0; border-left: 4px solid #94a3b8;">
            <h3 style="margin: 0 0 10px 0; color: #a1a1aa;">📄 Full Processed Text</h3>
            <p style="margin: 0; background: #0f172a; color: #cbd5e1; padding: 10px; border-radius: 4px; font-family: monospace; font-size: 14px; line-height: 1.4; white-space: pre-wrap;">
                {result['full_text']}
            </p>
        </div>
        """

        return output_markdown

    except requests.exceptions.RequestException as e:
        return f"""<div style="padding:20px; border-radius:8px; border:1px solid #ef4444; background:rgba(239, 68, 68, 0.1); color:#f87171;"><h2>❌ Error</h2><p>Could not connect to the API backend. Please ensure the server is running.</p><p style="font-family:monospace; font-size:12px; opacity:0.8;">{e}</p></div>"""
    except Exception as e:
        return f"""<div style="padding:20px; border-radius:8px; border:1px solid #ef4444; background:rgba(239, 68, 68, 0.1); color:#f87171;"><h2>❌ An Unexpected Error Occurred</h2><p style="font-family:monospace; font-size:12px; opacity:0.8;">{e}</p></div>"""


# Define the Gradio interface with enhanced styling
iface = gr.Interface(
    fn=process_inputs,
    inputs=[
        gr.Textbox(
            lines=5, 
            label="📝 Describe your symptoms in text (Supports English, Hindi, and Punjabi)",
            placeholder="Enter your symptoms here... (e.g., 'I have a fever and headache')"
        ),
        gr.Audio(
            type="filepath", 
            label="🎤 Record or upload your symptoms (Click to record or upload an audio file)"
        ),
        gr.Image(
            type="pil", 
            label="📄 Upload a prescription or medical image (Upload documents, prescriptions, or medical images)"
        )
    ],
    outputs=gr.HTML(label="📊 AI Analysis Results"),
    title="🩺 Arogya Sahayak v2 - Intelligent Patient Intake",
    description="""
    <div style="text-align: center; padding: 20px; background: linear-gradient(135deg, rgba(59, 130, 246, 0.15) 0%, rgba(124, 58, 237, 0.15) 100%); border-radius: 10px; color: white; margin-bottom: 20px; border: 1px solid rgba(100, 116, 139, 0.5);">
        <h2 style="margin: 0; font-size: 24px; color: #e5e7eb;">🏥 Welcome to Arogya Sahayak v2</h2>
        <p style="margin: 10px 0 0 0; font-size: 16px; opacity: 0.9; color: #94a3b8;">
            Your intelligent health assistant powered by AI. Describe your symptoms through text, voice, or images, 
            and get instant medical category classification and symptom extraction.
        </p>
    </div>
    <div style="text-align: center; margin: 20px 0;">
        <p style="font-size: 14px; color: #64748b;">
            💡 <strong>Tip:</strong> You can use any combination of inputs - text, audio, or images. 
            The AI will process all provided information together.
        </p>
    </div>
    """,
    allow_flagging="never",
    theme=gr.themes.Soft(
        primary_hue="blue",
        secondary_hue="gray",
        neutral_hue="slate"
    ),
    css="""
    .gradio-container {
        max-width: 1000px !important;
        margin: 0 auto !important;
    }
    html, body {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%) !important;
        color: #e5e7eb !important;
    }
    .gradio-container, .block, .wrap, .tabs, .tabitem, .gr-panel, .gr-box, .gr-group, .gradio-interface, .gr-button, .container {
        background-color: transparent !important;
    }
    .input-section, .output-section, .panel, .gallery, .component {
        background: rgba(17, 24, 39, 0.6) !important;
        border-radius: 12px !important;
        border: 1px solid rgba(148, 163, 184, 0.25) !important;
        backdrop-filter: saturate(120%) blur(6px);
    }
    textarea, input, .gr-textbox, .gr-text, .gr-file, .gr-image, .gr-audio, .gr-button {
        color: #e5e7eb !important;
        background-color: rgba(30, 41, 59, 0.6) !important;
        border-color: rgba(148, 163, 184, 0.25) !important;
    }
    .gr-button.gr-button-primary {
      background: #2563eb !important;
    }
    .gr-button.gr-button-primary:hover {
        background-color: #3b82f6 !important;
    }
    h2, h3, h4, p, label, .label, .prose, .markdown-body, .gr-markdown {
        color: inherit !important; /* Inherit color from parent to allow overrides */
    }
    /* FIX FOR LIGHT CARDS IN DARK MODE - This section is no longer needed as colors are set in python */
    .output-section p[style*='background: white'] {}
    .output-section div[style*='#e2e3e5'] {}

    /* --- FIXED LIGHT MODE --- */
    @media (prefers-color-scheme: light) {
        html, body {
            background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%) !important;
            color: #020617 !important;
        }
        .input-section, .output-section, .panel, .gallery, .component {
            background: rgba(255, 255, 255, 0.8) !important;
            border-color: #cbd5e1 !important;
        }
        textarea, input, .gr-textbox, .gr-text, .gr-file, .gr-image, .gr-audio {
            background-color: #f8fafc !important;
            color: #020617 !important;
            border-color: #cbd5e1 !important;
        }
        .gr-button.gr-button-primary {
            background: #3b82f6 !important;
            color: white !important;
        }
    }
    """
)

# Launch the UI
if __name__ == "__main__":
    iface.launch()