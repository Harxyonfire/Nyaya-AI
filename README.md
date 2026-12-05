# Nyaya AI Android APK Starter

## Features
- Kivy Android app with Chat, Law Search, Guides and Settings screens
- Gemini API chat (API key entered at runtime, held in memory only)
- Local keyword retrieval from JSON records
- Legal information disclaimer

## Important limitations
- Educational prototype only; not legal advice.
- Included dataset is limited official-resource guidance, not a comprehensive collection of statutes.
- Keyword search only; no embeddings/FAISS/RAG yet.
- No PDF analyzer, OCR, login, persistent history or Kannada support.
- The app sends questions and retrieved text to Google's Gemini API. Do not enter confidential data.
- Never hardcode a shared API key in the APK. A production application should call a secure backend proxy.

## Fastest APK build with GitHub Actions
1. Create a GitHub account and a new repository named `nyaya-ai-apk`.
2. Upload all project files and folders, including `.github/workflows/build-apk.yml`.
3. Use `main` as the default branch.
4. Open the repository's Actions tab.
5. Select **Build Nyaya AI APK** and press **Run workflow** (or push a commit to main).
6. Wait for the build to finish. Open the completed run.
7. Under Artifacts, download `Nyaya-AI-Android-APK`.
8. Extract the artifact ZIP; it contains the APK.
9. Transfer the APK to your Android phone and install it. Allow installation from that source if Android asks.

First build downloads Android SDK/NDK and can take several minutes. If it fails, open the workflow log and inspect the final error.

## Local Windows build
Buildozer does not build APKs directly on Windows. It requires Linux/macOS or WSL2. For a two-day deadline, GitHub Actions is the recommended build route.
Official guide: https://buildozer.readthedocs.io/en/latest/installation/

## Test on laptop
Install Python 3.11 or 3.12, then:
`pip install kivy requests`
`python main.py`

## Gemini setup
Create an API key at https://aistudio.google.com/app/apikey and enter it inside the app's Settings screen.
Current model in main.py: `gemini-3.8-flash`. If your AI Studio project does not have access, change `MODEL_NAME` to a currently enabled Flash model.

## Project structure
NyayaAI/
- main.py
- buildozer.spec
- data/legal_data.json
- .github/workflows/build-apk.yml
