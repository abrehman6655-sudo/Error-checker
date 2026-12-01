# AI Government Form Error Checker

Streamlit + CrewAI (single agent) + Groq (`openai/gpt-oss-120b`) + DuckDuckGo search.
Upload an image/PDF -> text extraction (PyMuPDF / Tesseract OCR) -> JSON rule pre-check -> AI report.

## Deploy on Streamlit Community Cloud (no local setup needed)
1. Upload all files of this project to a GitHub repository (keep the folder structure).
2. Go to https://share.streamlit.io -> **Create app** -> pick your repo, branch, and main file `app.py`.
3. Open **Advanced settings**:
   - Python version: **3.12**
   - Secrets: paste `GROQ_API_KEY = "gsk_your_key_here"`
4. Click **Deploy**. (`packages.txt` installs Tesseract automatically.)

To change the key later: App -> Settings -> Secrets.
